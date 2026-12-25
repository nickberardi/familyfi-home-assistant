"""Each group's Blocked switch, and an on/off switch for each rule."""

from __future__ import annotations

from datetime import timedelta
from typing import Any
from urllib.parse import quote

from homeassistant.components.switch import SwitchEntity
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.util import dt as dt_util

from .actions import post, simpler_api, write
from .api import wire_time
from .coordinator import FamilyFiConfigEntry, FamilyFiCoordinator
from .display import block_calls, block_switch_on, card, unblock
from .entity import FamilyFiEntity, FamilyFiGroupEntity

PARALLEL_UPDATES = 1

# Quarantine is switched only inside FamilyFi; from outside it can only be paused.
NOT_SWITCHABLE = {"quarantine"}


async def async_setup_entry(hass: HomeAssistant, entry: FamilyFiConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback) -> None:
    coordinator = entry.runtime_data
    groups: set[str] = set()
    rules: set[str] = set()

    @callback
    def add_new() -> None:
        new: list[SwitchEntity] = []
        for group_id in coordinator.data.groups.keys() - groups:
            groups.add(group_id)
            new.append(BlockedSwitch(coordinator, group_id))
        for rule_id, rule in coordinator.data.rules.items():
            if rule_id in rules or rule_id in NOT_SWITCHABLE:
                continue
            rules.add(rule_id)
            new.append(RuleSwitch(coordinator, rule_id, rule.get("builtIn")))
        if new:
            async_add_entities(new)

    add_new()
    entry.async_on_unload(coordinator.async_add_listener(add_new))


class BlockedSwitch(FamilyFiGroupEntity, SwitchEntity):
    """The group's Blocked switch, as FamilyFi's card badge: on while it reads Blocked.

    Off is the group's unblock, which lifts its Block button default too. On makes it Blocked again:
    it puts a lifted default back, or else blocks all internet (`block_calls`).
    """

    _attr_translation_key = "blocked"

    def __init__(self, coordinator: FamilyFiCoordinator, group_id: str) -> None:
        super().__init__(coordinator, group_id, "blocked")

    @property
    def is_on(self) -> bool:
        return block_switch_on(self.familyfi_group)

    @property
    def _path(self) -> str:
        return f"/api/v1/groups/{self.group_id}"

    async def async_turn_on(self, **kwargs: Any) -> None:
        await post(self.coordinator, **block_calls(self.familyfi_group))

    async def async_turn_off(self, **kwargs: Any) -> None:
        await write(self.coordinator, "POST", f"{self._path}/unblock", {})

    # Actions on the group, called through the Blocked switch (actions.py).
    async def async_pause(self, until: str | None) -> None:
        body = {"until": until}
        await post(self.coordinator, new=(f"{self._path}/block", body), old=(f"{self._path}/rules/internet/pause", body))

    async def async_extend(self, minutes: int) -> None:
        await post(
            self.coordinator,
            new=(f"{self._path}/extend", {"of": "block", "minutes": minutes}),
            old=(f"{self._path}/rules/internet/extend", {"minutes": minutes}),
        )

    async def async_resume(self) -> None:
        await post(self.coordinator, new=(f"{self._path}/resume", {"of": "block"}), old=(f"{self._path}/rules/internet/resume", {}))

    async def async_unblock(self, until: str | None) -> None:
        await write(self.coordinator, "POST", f"{self._path}/unblock", {"until": until})

    async def async_allow_rule(self, rule_id: str, until: str | None) -> None:
        await post(
            self.coordinator,
            new=(f"{self._path}/unblock", {"ruleId": rule_id, "until": until}),
            old=(f"{self._path}/rules/{rule_id}/allow", {"until": until}),
        )

    def waiting_ask(self, ask_id: str | None = None) -> dict[str, Any]:
        """The ask waiting now; with `ask_id`, only that one, so an old notification never answers a newer ask."""
        ask = self.familyfi_group.get("ask")
        if not ask or ask.get("state") != "waiting":
            if ask_id:
                raise ServiceValidationError(translation_domain="familyfi", translation_key="ask_closed")
            raise ServiceValidationError(
                translation_domain="familyfi", translation_key="no_waiting_ask", translation_placeholders={"group": self.familyfi_group["name"]}
            )
        if ask_id and ask.get("id") != ask_id:
            raise ServiceValidationError(translation_domain="familyfi", translation_key="ask_closed")
        return ask

    async def async_answer_ask(self, until: str | None, ask_id: str | None = None) -> None:
        """Yes, as a parent says it in the FamilyFi app.

        FamilyFi works out what the yes lifts, for the time given or else the time asked for. One about a
        single device ends that device's own block for good, so FamilyFi takes no time with it and none given
        here is sent; any other that names none needs one, as a yes from Home Assistant never lifts with no end.
        """
        ask = self.waiting_ask(ask_id)
        if not await simpler_api(self.coordinator):
            await self._answer_yes_before_3(ask, until)
            return
        if ask.get("deviceMac"):
            until = None
        elif until is None and ask.get("about") != "rule" and not ask.get("minutes"):
            raise ServiceValidationError(translation_domain="familyfi", translation_key="answer_needs_time")
        await write(self.coordinator, "POST", f"{self._path}/asks/{ask['id']}/answer", {"answer": "yes", **({"until": until} if until else {})})

    async def _answer_yes_before_3(self, ask: dict[str, Any], until: str | None) -> None:
        """Yes on a 2.x FamilyFi, which leaves working out what it lifts to the client.

        Time in a rule is that rule's allow with the ask. An ask to be unblocked is the card's own
        Unblock, as FamilyFi says it is now: a break in a pause that alone blocks (resume with the ask,
        until the time asked for), or the group's unblock, or its Block button rule paused for it,
        until then; FamilyFi answers the ask yes once nothing it is about blocks. An ask about one
        device blocked on its own ends that device's block, whatever the length, and leaves the group.
        """
        group_path = self._path
        if ask.get("about") == "rule":
            body: dict[str, Any] = {"askId": ask["id"]}
            if until:
                body["until"] = until
            await write(self.coordinator, "POST", f"{group_path}/rules/{ask['ruleId']}/allow", body)
            return
        if mac := ask.get("deviceMac"):
            await write(self.coordinator, "POST", f"/api/v1/devices/{quote(mac, safe='')}/rules/internet/resume", {})
            return
        if until is None and ask.get("minutes"):
            until = wire_time(dt_util.utcnow() + timedelta(minutes=ask["minutes"]))
        group = self.familyfi_group
        if card(group) is None:
            # FamilyFi before 2.2.0 says nothing of its card: a break in the pause, as before.
            if until is None:
                raise ServiceValidationError(translation_domain="familyfi", translation_key="answer_needs_time")
            await write(self.coordinator, "POST", f"{group_path}/rules/internet/resume", {"askId": ask["id"], "until": until})
            return
        action = unblock(group)
        if action is None:
            raise ServiceValidationError(translation_domain="familyfi", translation_key="nothing_to_unblock", translation_placeholders={"group": group["name"]})
        if action["run"] == "unblockNow":
            end = (group.get("suspension") or {}).get("until")
            # A break that would outlast the pause just ends it, as the FamilyFi app's Unblock does.
            if until is None or (end and dt_util.parse_datetime(until) >= dt_util.parse_datetime(end)):
                await write(self.coordinator, "POST", f"{group_path}/rules/internet/resume", {"askId": ask["id"]})
            else:
                await write(self.coordinator, "POST", f"{group_path}/rules/internet/resume", {"askId": ask["id"], "until": until})
        elif until is None:
            # The FamilyFi app asks how long here; a yes from Home Assistant never lifts with no end.
            raise ServiceValidationError(translation_domain="familyfi", translation_key="answer_needs_time")
        elif action["run"] == "pauseRule":
            await write(self.coordinator, "POST", f"{group_path}/rules/{action['ruleId']}/pause", {"until": until})
        else:
            await write(self.coordinator, "POST", f"{group_path}/unblock", {"until": until})

    async def async_decline_ask(self, ask_id: str | None = None) -> None:
        ask = self.waiting_ask(ask_id)
        path = f"{self._path}/asks/{ask['id']}"
        await post(self.coordinator, new=(f"{path}/answer", {"answer": "no"}), old=(f"{path}/decline", None))


class RuleSwitch(FamilyFiEntity, SwitchEntity):
    """A rule, on or off for every group it covers."""

    def __init__(self, coordinator: FamilyFiCoordinator, rule_id: str, built_in: str | None) -> None:
        super().__init__(coordinator, f"rule_{rule_id}")
        self.rule_id = rule_id
        if built_in:
            self._attr_translation_key = f"rule_{built_in}"
        else:
            self._attr_translation_key = "rule"

    @property
    def _rule(self) -> dict[str, Any] | None:
        return self.coordinator.data.rules.get(self.rule_id)

    @property
    def translation_placeholders(self) -> dict[str, str]:
        rule = self._rule
        return {"name": rule["name"] if rule else self.rule_id}

    @property
    def available(self) -> bool:
        return super().available and self._rule is not None

    @property
    def is_on(self) -> bool | None:
        rule = self._rule
        return bool(rule["enabled"]) if rule else None

    async def _switch(self, enabled: bool) -> None:
        path = f"/api/v1/rules/{self.rule_id}"
        await post(self.coordinator, new=(f"{path}/enable", {"enabled": enabled}), old=(f"{path}/{'on' if enabled else 'off'}", None))

    async def async_turn_on(self, **kwargs: Any) -> None:
        await self._switch(True)

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self._switch(False)
