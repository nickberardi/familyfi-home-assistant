"""Reads the household from FamilyFi every 30 seconds, and keeps Checkup's problems in Repairs."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
import logging
from typing import Any
from urllib.parse import quote

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers import issue_registry as ir
from homeassistant.helpers.translation import async_get_translations
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .api import FamilyFiAuthError, FamilyFiClient, FamilyFiError
from .const import DOMAIN, INSTALLER_INTERVAL, MIN_API_VERSION, NEWEST_API_MAJOR, SCAN_INTERVAL, SIMPLER_API_VERSION

_LOGGER = logging.getLogger(__name__)

type FamilyFiConfigEntry = ConfigEntry[FamilyFiCoordinator]

# The newer-release problem is the update entity's (or, in the Home Assistant app, the app's own update).
NOT_A_REPAIR = {"update_available"}


def _version(text: str) -> tuple[int, ...]:
    """A version such as 2.2.0, comparable; anything unreadable counts as oldest."""
    try:
        return tuple(int(part) for part in text.split("-", 1)[0].split("."))
    except ValueError:
        return (0,)


@dataclass
class FamilyFiData:
    """One read of the household."""

    groups: dict[str, dict[str, Any]]
    rules: dict[str, dict[str, Any]]
    household: dict[str, Any]
    checkup: dict[str, Any]
    health: dict[str, Any]
    installer: dict[str, Any] | None = None
    # The name of each device a waiting ask is about, by its MAC address.
    asked_devices: dict[str, str] = field(default_factory=dict)
    # Not compared: a refresh that read nothing new leaves the entities alone (always_update=False).
    read_at: datetime = field(default_factory=dt_util.utcnow, compare=False)

    @property
    def timezone(self) -> str:
        return self.household.get("timezone") or "UTC"

    def problems(self) -> list[dict[str, Any]]:
        """Checkup's open problems, as Repairs shows them."""
        return [
            finding
            for finding in self.checkup.get("findings", [])
            if finding.get("kind") == "problem" and not finding.get("dismissed") and finding.get("check") not in NOT_A_REPAIR
        ]

    def notes(self) -> list[dict[str, Any]]:
        """Checkup's notes that are not marked intended: things that may be on purpose."""
        return [finding for finding in self.checkup.get("findings", []) if finding.get("kind") == "note" and not finding.get("dismissed")]


class FamilyFiCoordinator(DataUpdateCoordinator[FamilyFiData]):
    """The household as FamilyFi last answered it."""

    config_entry: FamilyFiConfigEntry

    def __init__(self, hass: HomeAssistant, entry: FamilyFiConfigEntry, client: FamilyFiClient) -> None:
        super().__init__(hass, _LOGGER, config_entry=entry, name=DOMAIN, update_interval=SCAN_INTERVAL, always_update=False)
        self.client = client
        self.server_device_id: str | None = None
        # The words Home Assistant doesn't translate itself, from `common` in the translations, by key:
        # read at the start of every refresh, so they are there before the first entity or error.
        self.words: dict[str, str] = {}
        # FamilyFi's health and installer, read together and kept between refreshes (_health_due).
        self._health: dict[str, Any] | None = None
        self._installer: dict[str, Any] | None = None
        self._health_read: datetime | None = None
        # The installer keeps its own half-hour clock: a failed refresh brings health forward, never it.
        self._installer_read: datetime | None = None
        self._failed = False

    async def _read_words(self) -> dict[str, str]:
        texts = await async_get_translations(self.hass, self.hass.config.language, "common", {DOMAIN})
        return {key.rsplit(".", 1)[1]: text for key, text in texts.items()}

    def error_text(self, err: FamilyFiError) -> str:
        """An error in Home Assistant's language; FamilyFi's own words as it sent them."""
        return self.words[err.word].format(**err.values) if err.word else str(err)

    async def _async_update_data(self) -> FamilyFiData:
        self.words = await self._read_words()
        try:
            # Each group with its card as FamilyFi draws it (API 2.2.0; an older FamilyFi leaves it out).
            groups = (await self.client.request("GET", "/api/v1/groups?include=status"))["groups"]
            rules = (await self.client.request("GET", "/api/v1/rules"))["rules"]
            household = (await self.client.request("GET", "/api/v1/settings/household"))["household"]
            checkup = (await self.client.request("GET", "/api/v1/checkup"))["checkup"]
            asked_devices = await self._read_asked_devices(groups)
            if self._health_due():
                self._health = await self.client.health() or {}
                self._health_read = dt_util.utcnow()
                self._installer = await self._read_installer(self._health)
            health, installer = self._health or {}, self._installer
        except FamilyFiAuthError as err:
            self._failed = True
            raise ConfigEntryAuthFailed(self.error_text(err)) from err
        except FamilyFiError as err:
            self._failed = True
            raise UpdateFailed(self.error_text(err)) from err
        self._failed = False
        data = FamilyFiData(
            groups={group["id"]: group for group in groups},
            rules={rule["id"]: rule for rule in rules},
            household=household,
            checkup=checkup,
            health=health,
            installer=installer,
            asked_devices=asked_devices,
        )
        self._sync_repairs(data)
        self._sync_api_version(data)
        return data

    async def _read_asked_devices(self, groups: list[dict[str, Any]]) -> dict[str, str]:
        """The names of the devices that waiting asks are about, read only while one waits. One
        FamilyFi can't answer for is "one device", and its ask still shows."""
        names: dict[str, str] = {}
        for group in groups:
            ask = group.get("ask") or {}
            mac = ask.get("deviceMac")
            if not mac or ask.get("state") != "waiting":
                continue
            try:
                device = (await self.client.request("GET", f"/api/v1/devices/{quote(mac, safe='')}"))["device"]
            except FamilyFiAuthError:
                raise
            except FamilyFiError as err:
                _LOGGER.debug("FamilyFi did not name the device an ask is about: %s", err)
                names[mac] = self.words["one_device"]
                continue
            names[mac] = device.get("name") or device.get("hostname") or self.words["unnamed_device"]
        return names

    def _installing(self) -> bool:
        return ((self._installer or {}).get("lastRun") or {}).get("status") == "requested"

    def _health_due(self) -> bool:
        """Whether this refresh reads FamilyFi's health: at the first refresh, every half hour, on the
        first refresh that answers after one that failed, and at every refresh while an install runs."""
        if self._health is None or self._health_read is None or self._failed or self._installing():
            return True
        return dt_util.utcnow() - self._health_read >= INSTALLER_INTERVAL

    async def _read_installer(self, health: dict[str, Any]) -> dict[str, Any] | None:
        """Whether FamilyFi can install an update, read only while one is offered, and at most every half
        hour, except while an install is running: then at every refresh, so its end shows."""
        if not (health.get("update") or {}).get("available"):
            # Nothing to install: a finished install stops showing as running, and the next release is read afresh.
            self._installer_read = None
            return None
        now = dt_util.utcnow()
        if not (self._installing() or self._installer_read is None or now - self._installer_read >= INSTALLER_INTERVAL):
            return self._installer
        self._installer_read = now
        try:
            return await self.client.request("GET", "/api/v1/settings/update")
        except FamilyFiAuthError:
            raise
        except FamilyFiError as err:
            # Only the update entity's Install needs it, so if FamilyFi doesn't answer, the household's
            # entities stay up and Install stays hidden.
            _LOGGER.debug("FamilyFi did not say whether it can install updates: %s", err)
            return self._installer

    def refresh_installer_soon(self) -> None:
        """Read the health and installer again on the next refresh, around an install."""
        self._health_read = None
        self._installer_read = None

    async def async_simpler_api(self) -> bool:
        """Whether FamilyFi takes the 3.0 paths, read now, just before a write: FamilyFi may have been
        updated since the last refresh. A 2.x FamilyFi ignores a `ruleId` it doesn't know, so a rule's
        unblock sent to one would unblock the whole group."""
        health = await self.client.health() or {}
        if health.get("apiVersion") != (self._health or {}).get("apiVersion"):
            # The next refresh reads it for the entities and Repairs too.
            self._health_read = None
        return _version(str(health.get("apiVersion") or "0.0.0")) >= _version(SIMPLER_API_VERSION)

    def _sync_api_version(self, data: FamilyFiData) -> None:
        """A repair while FamilyFi is older than this integration needs, or newer than it knows."""
        version = str(data.health.get("apiVersion") or "0.0.0")
        self._sync_newer_familyfi(version)
        issue_id = f"update_familyfi_{self.config_entry.entry_id}"
        if _version(version) < _version(MIN_API_VERSION):
            ir.async_create_issue(
                self.hass,
                DOMAIN,
                issue_id,
                is_fixable=False,
                severity=ir.IssueSeverity.WARNING,
                translation_key="update_familyfi",
                translation_placeholders={"version": version, "needed": MIN_API_VERSION},
                data={"entry_id": self.config_entry.entry_id},
            )
        else:
            ir.async_delete_issue(self.hass, DOMAIN, issue_id)

    def _sync_newer_familyfi(self, version: str) -> None:
        issue_id = f"update_integration_{self.config_entry.entry_id}"
        if _version(version)[0] > NEWEST_API_MAJOR:
            ir.async_create_issue(
                self.hass,
                DOMAIN,
                issue_id,
                is_fixable=False,
                severity=ir.IssueSeverity.WARNING,
                translation_key="update_integration",
                translation_placeholders={"version": version},
                data={"entry_id": self.config_entry.entry_id},
            )
        else:
            ir.async_delete_issue(self.hass, DOMAIN, issue_id)

    def _sync_repairs(self, data: FamilyFiData) -> None:
        """One repair per open Checkup problem; a problem FamilyFi no longer finds takes its repair with it."""
        entry = self.config_entry
        current = set()
        for finding in data.problems():
            message = finding.get("message") or {}
            # Per entry, so two households' findings never share a repair.
            issue_id = f"checkup_{entry.entry_id}_{finding['id']}"
            current.add(issue_id)
            ir.async_create_issue(
                self.hass,
                DOMAIN,
                issue_id,
                is_fixable=False,
                severity=ir.IssueSeverity.WARNING,
                translation_key="checkup_problem",
                translation_placeholders={"title": message.get("text") or finding["check"], "url": f"{self.client.url}/checkup"},
                learn_more_url=f"{self.client.url}/checkup",
                data={"check": finding["check"], "entry_id": entry.entry_id},
            )
        registry = ir.async_get(self.hass)
        for (domain, issue_id), issue in list(registry.issues.items()):
            if domain == DOMAIN and issue_id.startswith("checkup_") and issue_id not in current and (issue.data or {}).get("entry_id") == entry.entry_id:
                ir.async_delete_issue(self.hass, DOMAIN, issue_id)
