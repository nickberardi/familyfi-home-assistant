"""Whether a person's ask is waiting on a group, and what blocks the group now: all internet, and each rule by its name."""

from __future__ import annotations

from typing import Any

from homeassistant.components.binary_sensor import BinarySensorEntity
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import CONF_INSTANCE_ID
from .coordinator import FamilyFiConfigEntry, FamilyFiCoordinator
from .display import card, rule_statuses
from .entity import FamilyFiGroupEntity

PARALLEL_UPDATES = 0


async def async_setup_entry(hass: HomeAssistant, entry: FamilyFiConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback) -> None:
    coordinator = entry.runtime_data
    groups: set[str] = set()
    internet: set[str] = set()
    rules: set[tuple[str, str]] = set()

    @callback
    def add_new() -> None:
        new: list[BinarySensorEntity] = [AskWaiting(coordinator, group_id) for group_id in coordinator.data.groups.keys() - groups]
        groups.update(coordinator.data.groups)
        current: set[tuple[str, str]] = set()
        for group_id, group in coordinator.data.groups.items():
            # A FamilyFi before these fields sends neither, and Home Assistant shows neither.
            if group_id not in internet and "internet" in (card(group) or {}):
                internet.add(group_id)
                new.append(InternetBlocked(coordinator, group_id))
            for rule in rule_statuses(group):
                current.add((group_id, rule["id"]))
                if (group_id, rule["id"]) not in rules:
                    rules.add((group_id, rule["id"]))
                    new.append(RuleBlocked(coordinator, group_id, rule["id"]))
        # A rule deleted, or no longer covering the group, takes its sensor with it, even one
        # left from before Home Assistant last started.
        rules.intersection_update(current)
        registry = er.async_get(hass)
        instance = entry.data[CONF_INSTANCE_ID]
        wanted = {f"{instance}_group_{group_id}_rule_{rule_id}_blocked" for group_id, rule_id in current}
        for registered in er.async_entries_for_config_entry(registry, entry.entry_id):
            unique_id = registered.unique_id
            rule_sensor = any(unique_id.startswith(f"{instance}_group_{group_id}_rule_") for group_id in coordinator.data.groups)
            if registered.domain == "binary_sensor" and rule_sensor and unique_id.endswith("_blocked") and unique_id not in wanted:
                registry.async_remove(registered.entity_id)
        if new:
            async_add_entities(new)

    add_new()
    entry.async_on_unload(coordinator.async_add_listener(add_new))


def waiting(group: dict[str, Any]) -> dict[str, Any] | None:
    ask = group.get("ask")
    return ask if ask and ask.get("state") == "waiting" else None


def ask_attributes(coordinator: FamilyFiCoordinator, group: dict[str, Any], ask: dict[str, Any]) -> dict[str, Any]:
    """What was asked, for a notification: who, about what, for how long, and until when it waits.

    On a shared Thing `from` is the person who asked and `thing` is the Thing, so a notification
    says what they asked to use; on a person's own group `thing` is None. `device` is the one device
    the ask is about, when only that device is blocked, and None when the ask is about the group.
    """
    rule = coordinator.data.rules.get(ask.get("ruleId") or "")
    mac = ask.get("deviceMac")
    asker = (ask.get("from") or {}).get("name")
    return {
        "ask_id": ask["id"],
        "about": ask.get("about"),
        "rule": rule["name"] if rule else None,
        "minutes": ask.get("minutes"),
        "from": asker or group["name"],
        "thing": group["name"] if asker else None,
        "device": coordinator.data.asked_devices.get(mac, "one device") if mac else None,
        "asked_at": ask.get("at"),
        "expires_at": ask.get("expiresAt"),
    }


class AskWaiting(FamilyFiGroupEntity, BinarySensorEntity):
    """On while a person's ask waits for an answer."""

    _attr_translation_key = "ask_waiting"

    def __init__(self, coordinator: FamilyFiCoordinator, group_id: str) -> None:
        super().__init__(coordinator, group_id, "ask_waiting")

    @property
    def is_on(self) -> bool:
        return waiting(self.familyfi_group) is not None

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        ask = waiting(self.familyfi_group)
        return ask_attributes(self.coordinator, self.familyfi_group, ask) if ask else None


class InternetBlocked(FamilyFiGroupEntity, BinarySensorEntity):
    """On while all internet is off for the group: a pause, or an internet rule's window. Never its Block button default."""

    _attr_translation_key = "internet_blocked"

    def __init__(self, coordinator: FamilyFiCoordinator, group_id: str) -> None:
        super().__init__(coordinator, group_id, "internet_blocked")

    @property
    def is_on(self) -> bool | None:
        value = (card(self.familyfi_group) or {}).get("internet")
        return None if value is None else bool(value)


class RuleBlocked(FamilyFiGroupEntity, BinarySensorEntity):
    """On while one of the group's category, app or website rules blocks it, named by the rule, never its categories."""

    _attr_translation_key = "rule_blocked"

    def __init__(self, coordinator: FamilyFiCoordinator, group_id: str, rule_id: str) -> None:
        super().__init__(coordinator, group_id, f"rule_{rule_id}_blocked")
        self.rule_id = rule_id
        self._attr_translation_placeholders = {"name": self._rule_name()}

    @property
    def _rule(self) -> dict[str, Any] | None:
        if self.group_id not in self.coordinator.data.groups:
            return None
        return next((rule for rule in rule_statuses(self.familyfi_group) if rule["id"] == self.rule_id), None)

    def _rule_name(self) -> str:
        rule = self._rule
        return rule["name"] if rule else self.rule_id

    @callback
    def _handle_coordinator_update(self) -> None:
        # A renamed rule renames its sensor: Home Assistant keeps an entity's name once worked out.
        name = self._rule_name()
        if self._rule is not None and name != self._attr_translation_placeholders["name"]:
            self._attr_translation_placeholders = {"name": name}
            self.__dict__.pop("name", None)
        super()._handle_coordinator_update()

    @property
    def available(self) -> bool:
        return super().available and self._rule is not None

    @property
    def is_on(self) -> bool | None:
        rule = self._rule
        return bool(rule["blocking"]) if rule else None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        rule = self._rule or {}
        return {"rule_id": self.rule_id, "until": rule.get("until")}
