"""Setting up, the entities, the actions and Repairs, against a FamilyFi answered over HTTP."""

from __future__ import annotations

from datetime import timedelta
import re
from unittest.mock import Mock, patch

from aiohttp import ClientError
from freezegun.api import FrozenDateTimeFactory
import pytest
from pytest_homeassistant_custom_component.common import async_fire_time_changed

from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers import device_registry as dr, entity_registry as er, issue_registry as ir

from custom_components.familyfi.api import request_language
from custom_components.familyfi.const import DOMAIN, INTEGRATION_VERSION, SCAN_INTERVAL

from conftest import DEVICE, INSTANCE, Household, card, group, setup, shown

# The unique id of Abby's Blocked switch.
BLOCKED = f"{INSTANCE}_group_g-abby_blocked"
Z_TIME = re.compile(r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\.\d{3}Z$")


async def refresh(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    freezer.tick(SCAN_INTERVAL)
    async_fire_time_changed(hass)
    await hass.async_block_till_done()


async def test_sets_up_a_device_per_group_under_the_server(hass: HomeAssistant, entry, familyfi) -> None:
    await setup(hass, entry)
    assert entry.state is ConfigEntryState.LOADED
    devices = {identifier: device for device in dr.async_entries_for_config_entry(dr.async_get(hass), entry.entry_id) for _, identifier in device.identifiers}
    server, abby, tv = devices[INSTANCE], devices[f"{INSTANCE}_group_g-abby"], devices[f"{INSTANCE}_group_g-tv"]
    assert abby.via_device_id == server.id
    assert (abby.model, tv.model) == ("Person", "Things")
    assert hass.states.get("switch.abby_blocked").state == "off"
    # Quarantine is FamilyFi's own: never a switch.
    assert hass.states.get("switch.the_household_bedtime") is not None
    assert not [state for state in hass.states.async_all("switch") if "quarantine" in state.entity_id]


async def test_switch_pauses_and_unblocks(hass: HomeAssistant, entry, familyfi, household: Household) -> None:
    await setup(hass, entry)
    await hass.services.async_call("switch", "turn_on", {"entity_id": "switch.abby_blocked"}, blocking=True)
    await hass.services.async_call("switch", "turn_off", {"entity_id": "switch.abby_blocked"}, blocking=True)
    assert [(m, p) for m, p, _ in household.writes] == [
        ("POST", "/api/v1/groups/g-abby/rules/internet/pause"),
        ("POST", "/api/v1/groups/g-abby/unblock"),
    ]


async def test_switch_follows_the_block_button_default(hass: HomeAssistant, entry, familyfi, household: Household, freezer) -> None:
    # TV's Streaming TV rule is its Block button default: Blocked while it blocks, though TV has the internet.
    default = {"ruleId": "r-tv", "name": "Streaming TV"}
    household.groups[1] = group("g-tv", "TV", kind="things", status=card(badge="blocked", blocked=True, unblock={"run": "pauseRule", **default}))
    await setup(hass, entry)
    assert hass.states.get("switch.tv_blocked").state == "on"
    await hass.services.async_call("switch", "turn_off", {"entity_id": "switch.tv_blocked"}, blocking=True)
    assert household.writes[-1][1] == "/api/v1/groups/g-tv/unblock"

    # Lifted for TV: on puts Streaming TV back, by the lift's own undo, as FamilyFi says.
    household.groups[1] = group("g-tv", "TV", kind="things", status=card(badge="unblocked", block={"run": "resumeRule", **default}))
    await refresh(hass, freezer)
    assert hass.states.get("switch.tv_blocked").state == "off"
    await hass.services.async_call("switch", "turn_on", {"entity_id": "switch.tv_blocked"}, blocking=True)
    assert household.writes[-1][1] == "/api/v1/groups/g-tv/rules/r-tv/resume"

    household.groups[1] = group("g-tv", "TV", kind="things", status=card(badge="unblocked", block={"run": "resume"}))
    await refresh(hass, freezer)
    await hass.services.async_call("switch", "turn_on", {"entity_id": "switch.tv_blocked"}, blocking=True)
    assert household.writes[-1][1] == "/api/v1/groups/g-tv/unblock/end"


async def test_status_reads_limited_while_another_rule_blocks(hass: HomeAssistant, entry, familyfi, household: Household) -> None:
    # Homework, not TV's Block button default, blocks part of it: Limited, with the Blocked switch off.
    household.groups[1] = group("g-tv", "TV", kind="things", status=card(badge="limited", line="Homework blocked until 6:00 PM"))
    await setup(hass, entry)
    assert hass.states.get("sensor.tv_status").state == "limited"
    assert hass.states.get("switch.tv_blocked").state == "off"


async def test_actions_send_familyfi_times(hass: HomeAssistant, entry, familyfi, household: Household) -> None:
    await setup(hass, entry)
    await hass.services.async_call(DOMAIN, "pause", {"entity_id": "switch.abby_blocked", "duration": {"minutes": 30}}, blocking=True)
    await hass.services.async_call(DOMAIN, "extend", {"entity_id": "switch.abby_blocked", "minutes": 15}, blocking=True)
    await hass.services.async_call(DOMAIN, "resume", {"entity_id": "switch.abby_blocked"}, blocking=True)
    await hass.services.async_call(
        DOMAIN, "allow_rule", {"entity_id": "switch.abby_blocked", "rule": "switch.the_household_bedtime", "duration": {"minutes": 20}}, blocking=True
    )
    (_, _, pause), (_, _, extend), (_, resume_path, _), (_, allow_path, allow) = household.writes
    assert Z_TIME.match(pause["until"])
    assert extend == {"minutes": 15}
    assert resume_path == "/api/v1/groups/g-abby/rules/internet/resume"
    assert allow_path == "/api/v1/groups/g-abby/rules/r-bed/allow"
    assert Z_TIME.match(allow["until"])


async def test_answers_and_declines_a_persons_ask(hass: HomeAssistant, entry, familyfi, household: Household, freezer) -> None:
    ask = {"id": "ask-1", "about": "pause", "minutes": 30, "state": "waiting", "at": "2026-11-29T01:00:00.000Z"}
    household.groups[0] = group("g-abby", "Abby", access="paused", ask=ask)
    await setup(hass, entry)
    assert hass.states.get("binary_sensor.abby_ask_waiting").state == "on"
    assert hass.states.get("switch.abby_blocked").state == "on"

    await hass.services.async_call(DOMAIN, "answer_ask", {"entity_id": "switch.abby_blocked"}, blocking=True)
    method, path, body = household.writes[-1]
    assert path == "/api/v1/groups/g-abby/rules/internet/resume"
    assert body["askId"] == "ask-1" and Z_TIME.match(body["until"])

    await hass.services.async_call(DOMAIN, "decline_ask", {"entity_id": "switch.abby_blocked"}, blocking=True)
    assert household.writes[-1][1] == "/api/v1/groups/g-abby/asks/ask-1/decline"


async def test_an_ask_fires_one_event(hass: HomeAssistant, entry, familyfi, household: Household, freezer) -> None:
    await setup(hass, entry)
    assert hass.states.get("event.abby_ask").state == "unknown"
    household.groups[0] = group(
        "g-abby", "Abby", access="paused", ask={"id": "ask-2", "about": "pause", "minutes": 30, "state": "waiting", "at": "2026-11-29T01:00:00.000Z"}
    )
    await refresh(hass, freezer)
    first = hass.states.get("event.abby_ask")
    assert first.attributes["ask_id"] == "ask-2"
    await refresh(hass, freezer)
    assert hass.states.get("event.abby_ask").state == first.state


async def test_an_ask_on_a_shared_thing_names_the_thing(hass: HomeAssistant, entry, familyfi, household: Household, freezer) -> None:
    """On a shared Thing the ask is from a person about the Thing, so a notification can say both."""
    await setup(hass, entry)
    assert hass.states.get("event.abby_ask").attributes.get("thing") is None
    household.groups[1] = group(
        "g-tv",
        "TV",
        kind="things",
        access="blocked",
        ask={"id": "ask-t", "about": "pause", "from": {"groupId": "g-abby", "name": "Abby"}, "state": "waiting", "at": "2026-11-29T01:00:00.000Z"},
    )
    household.groups[0] = group("g-abby", "Abby", access="paused", ask={"id": "ask-a", "about": "pause", "state": "waiting", "at": "2026-11-29T01:00:00.000Z"})
    await refresh(hass, freezer)
    shared = hass.states.get("event.tv_ask").attributes
    assert (shared["from"], shared["thing"]) == ("Abby", "TV")
    assert hass.states.get("binary_sensor.tv_ask_waiting").attributes["thing"] == "TV"
    own = hass.states.get("event.abby_ask").attributes
    assert (own["from"], own["thing"]) == ("Abby", None)


WAITING = {"about": "pause", "minutes": 30, "state": "waiting", "at": "2026-11-29T01:00:00.000Z"}


async def test_a_yes_is_the_cards_unblock(hass: HomeAssistant, entry, familyfi, household: Household) -> None:
    """A yes sends what the card's Unblock sends now, so a Block button default is lifted too."""
    household.groups[0] = group("g-abby", "Abby", access="blocked", ask={"id": "ask-u", **WAITING}, status=card("blocked", unblock={"run": "unblock"}))
    household.groups[1] = group(
        "g-tv",
        "TV",
        kind="things",
        access="blocked",
        ask={"id": "ask-r", **WAITING},
        status=card("blocked", unblock={"run": "pauseRule", "ruleId": "r-video", "name": "Video"}),
    )
    await setup(hass, entry)
    await hass.services.async_call(DOMAIN, "answer_ask", {"entity_id": "switch.abby_blocked"}, blocking=True)
    await hass.services.async_call(DOMAIN, "answer_ask", {"entity_id": "switch.tv_blocked"}, blocking=True)
    (_, unblock_path, unblock), (_, pause_path, pause) = household.writes
    assert unblock_path == "/api/v1/groups/g-abby/unblock" and Z_TIME.match(unblock["until"])
    assert pause_path == "/api/v1/groups/g-tv/rules/r-video/pause" and Z_TIME.match(pause["until"])


async def test_an_ask_about_one_device_unblocks_that_device_alone(hass: HomeAssistant, entry, familyfi, household: Household, freezer) -> None:
    mac = "02:00:00:00:00:01"
    household.devices[mac] = {"mac": mac, "name": None, "hostname": "iPad"}
    await setup(hass, entry)
    household.groups[0] = group("g-abby", "Abby", ask={"id": "ask-d", **WAITING, "deviceMac": mac})
    await refresh(hass, freezer)
    assert hass.states.get("event.abby_ask").attributes["device"] == "iPad"
    assert hass.states.get("binary_sensor.abby_ask_waiting").attributes["device"] == "iPad"
    # The group itself is not blocked, so its card has no Unblock; a length is not the device's to keep.
    await hass.services.async_call(DOMAIN, "answer_ask", {"entity_id": "switch.abby_blocked", "duration": {"minutes": 30}}, blocking=True)
    assert household.writes == [("POST", f"/api/v1/devices/{mac}/rules/internet/resume", {})]
    await hass.services.async_call(DOMAIN, "decline_ask", {"entity_id": "switch.abby_blocked"}, blocking=True)
    assert household.writes[-1][1] == "/api/v1/groups/g-abby/asks/ask-d/decline"

    # A device FamilyFi can't name leaves the ask, and everything else, showing.
    household.devices.clear()
    await refresh(hass, freezer)
    assert hass.states.get("binary_sensor.abby_ask_waiting").attributes["device"] == "one device"


async def test_a_yes_longer_than_the_pause_ends_it(hass: HomeAssistant, entry, familyfi, household: Household) -> None:
    paused = group("g-abby", "Abby", access="paused", ask={"id": "ask-p", **WAITING})
    paused["suspension"]["until"] = "2026-11-29T00:00:00.000Z"
    household.groups[0] = paused
    await setup(hass, entry)
    await hass.services.async_call(DOMAIN, "answer_ask", {"entity_id": "switch.abby_blocked"}, blocking=True)
    assert household.writes == [("POST", "/api/v1/groups/g-abby/rules/internet/resume", {"askId": "ask-p"})]


async def test_a_yes_without_a_length_never_lifts_with_no_end(hass: HomeAssistant, entry, familyfi, household: Household) -> None:
    ask = {"id": "ask-l", "about": "pause", "state": "waiting", "at": "2026-11-29T01:00:00.000Z"}
    household.groups[0] = group("g-abby", "Abby", access="blocked", ask=ask, status=card("blocked", unblock={"run": "unblock"}))
    await setup(hass, entry)
    with pytest.raises(ServiceValidationError):
        await hass.services.async_call(DOMAIN, "answer_ask", {"entity_id": "switch.abby_blocked"}, blocking=True)
    assert household.writes == []


async def test_a_card_without_unblock_has_no_yes(hass: HomeAssistant, entry, familyfi, household: Household) -> None:
    household.groups[0] = group("g-abby", "Abby", access="paused", ask={"id": "ask-n", **WAITING}, status=card("available"))
    await setup(hass, entry)
    with pytest.raises(ServiceValidationError):
        await hass.services.async_call(DOMAIN, "answer_ask", {"entity_id": "switch.abby_blocked"}, blocking=True)
    assert household.writes == []


async def test_an_old_notification_never_answers_a_newer_ask(hass: HomeAssistant, entry, familyfi, household: Household) -> None:
    household.groups[0] = group("g-abby", "Abby", access="paused", ask={"id": "ask-new", **WAITING})
    await setup(hass, entry)
    for action in ("answer_ask", "decline_ask"):
        with pytest.raises(ServiceValidationError):
            await hass.services.async_call(DOMAIN, action, {"entity_id": "switch.abby_blocked", "ask_id": "ask-old"}, blocking=True)
    assert household.writes == []
    await hass.services.async_call(DOMAIN, "decline_ask", {"entity_id": "switch.abby_blocked", "ask_id": "ask-new"}, blocking=True)
    assert household.writes[-1][1] == "/api/v1/groups/g-abby/asks/ask-new/decline"


async def test_an_older_familyfi_asks_for_an_update_and_stays_up(hass: HomeAssistant, entry, familyfi, household: Household) -> None:
    household.api_version = "2.1.0"
    household.update = {"available": True, "currentVersion": "2.1.0", "latestVersion": "2.2.0"}
    familyfi.answers[("GET", "/api/v1/settings/update")] = (403, {"error": {"code": "home_assistant_scope", "message": "No."}})
    household.groups = [{k: v for k, v in g.items() if k != "status"} for g in household.groups]
    await setup(hass, entry)
    assert entry.state is ConfigEntryState.LOADED
    assert hass.states.get("switch.abby_blocked").state == "off"
    assert ir.async_get(hass).async_get_issue(DOMAIN, f"update_familyfi_{entry.entry_id}") is not None


async def test_no_waiting_ask_is_the_callers_mistake(hass: HomeAssistant, entry, familyfi) -> None:
    await setup(hass, entry)
    with pytest.raises(ServiceValidationError):
        await hass.services.async_call(DOMAIN, "answer_ask", {"entity_id": "switch.abby_blocked"}, blocking=True)


async def test_a_refusal_is_shown_in_familyfis_words(hass: HomeAssistant, entry, familyfi) -> None:
    await setup(hass, entry)
    familyfi.answers[("POST", "/api/v1/groups/g-abby/rules/internet/extend")] = (409, {"error": {"code": "not_paused", "message": "This group isn't paused."}})
    with pytest.raises(HomeAssistantError, match="isn't paused"):
        await hass.services.async_call(DOMAIN, "extend", {"entity_id": "switch.abby_blocked", "minutes": 5}, blocking=True)


async def test_checkup_problems_are_repairs(hass: HomeAssistant, entry, familyfi, household: Household, freezer) -> None:
    household.checkup = {
        "findings": [
            {"id": "f1", "check": "gateway_reachable", "kind": "problem", "message": {"key": "x", "text": "The gateway isn't answering."}},
            {"id": "f2", "check": "update_available", "kind": "problem", "message": {"key": "y", "text": "A newer FamilyFi is out."}},
            {"id": "f3", "check": "dns", "kind": "note", "message": {"key": "z", "text": "A note."}},
        ]
    }
    await setup(hass, entry)
    issues = ir.async_get(hass)
    assert issues.async_get_issue(DOMAIN, f"checkup_{entry.entry_id}_f1") is not None
    assert issues.async_get_issue(DOMAIN, f"checkup_{entry.entry_id}_f2") is None
    assert hass.states.get("sensor.the_household_checkup_notes").state == "1"

    household.checkup = {"findings": []}
    await refresh(hass, freezer)
    assert issues.async_get_issue(DOMAIN, f"checkup_{entry.entry_id}_f1") is None


async def test_update_installs_with_familyfis_installer(hass: HomeAssistant, entry, familyfi, household: Household, freezer) -> None:
    household.update = {
        "available": True,
        "currentVersion": "2.1.0",
        "latestVersion": "2.2.0",
        "releaseUrl": "https://example.invalid",
        "releaseNotes": "Notes",
    }
    await setup(hass, entry)
    state = hass.states.get("update.the_household_firmware") or next(s for s in hass.states.async_all("update"))
    assert state.state == "on"
    assert state.attributes["latest_version"] == "2.2.0"
    await hass.services.async_call("update", "install", {"entity_id": state.entity_id}, blocking=True)
    assert household.writes[-1][1] == "/api/v1/settings/update/install"


async def test_a_finished_install_stops_showing_as_installing(hass: HomeAssistant, entry, familyfi, household: Household, freezer) -> None:
    household.update = {"available": True, "currentVersion": "2.1.0", "latestVersion": "2.2.0", "releaseNotes": "Notes"}
    household.installer = {"updater": {"configured": True}, "lastRun": {"status": "requested"}}
    await setup(hass, entry)
    state = next(s for s in hass.states.async_all("update"))
    assert state.attributes["in_progress"] is True
    # FamilyFi restarts on the new release: nothing is offered any more, and the install is over.
    household.update = {"available": False, "currentVersion": "2.2.0", "latestVersion": None}
    await refresh(hass, freezer)
    assert hass.states.get(state.entity_id).attributes["in_progress"] is False


async def test_pressing_install_shows_the_install_running(hass: HomeAssistant, entry, familyfi, household: Household, freezer) -> None:
    household.update = {"available": True, "currentVersion": "2.1.0", "latestVersion": "2.2.0", "releaseNotes": "Notes"}
    await setup(hass, entry)
    state = next(s for s in hass.states.async_all("update"))
    assert state.attributes["in_progress"] is False
    # FamilyFi records the install as soon as it is asked for.
    household.installer = {"updater": {"configured": True}, "lastRun": {"status": "requested"}}
    await hass.services.async_call("update", "install", {"entity_id": state.entity_id}, blocking=True)
    await hass.async_block_till_done()
    assert hass.states.get(state.entity_id).attributes["in_progress"] is True


async def test_an_install_already_running_shows_its_progress(hass: HomeAssistant, entry, familyfi, household: Household, freezer) -> None:
    household.update = {"available": True, "currentVersion": "2.1.0", "latestVersion": "2.2.0", "releaseNotes": "Notes"}
    await setup(hass, entry)
    state = next(s for s in hass.states.async_all("update"))
    # Started from FamilyFi's web app or its schedule, after Home Assistant last asked the installer.
    household.installer = {"updater": {"configured": True}, "lastRun": {"status": "requested"}}
    familyfi.answers[("POST", "/api/v1/settings/update/install")] = (
        409,
        {"error": {"code": "update_in_progress", "message": "FamilyFi is already installing v2.2.0."}},
    )
    await hass.services.async_call("update", "install", {"entity_id": state.entity_id}, blocking=True)
    await hass.async_block_till_done()
    assert hass.states.get(state.entity_id).attributes["in_progress"] is True


async def test_a_poll_during_the_install_request_still_shows_it_running(hass: HomeAssistant, entry, familyfi, household: Household, freezer) -> None:
    household.update = {"available": True, "currentVersion": "2.1.0", "latestVersion": "2.2.0", "releaseNotes": "Notes"}
    await setup(hass, entry)
    state = next(s for s in hass.states.async_all("update"))
    coordinator = entry.runtime_data
    request = coordinator.client.request

    async def slow_install(method, path, body=None):
        if path == "/api/v1/settings/update/install":
            # The 30-second poll lands before FamilyFi has recorded the install.
            await coordinator._async_refresh()
            household.installer = {"updater": {"configured": True}, "lastRun": {"status": "requested"}}
        return await request(method, path, body)

    coordinator.client.request = slow_install
    await hass.services.async_call("update", "install", {"entity_id": state.entity_id}, blocking=True)
    freezer.tick(timedelta(seconds=11))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    assert hass.states.get(state.entity_id).attributes["in_progress"] is True


async def test_other_install_refusals_still_raise(hass: HomeAssistant, entry, familyfi, household: Household) -> None:
    household.update = {"available": True, "currentVersion": "2.1.0", "latestVersion": "2.2.0", "releaseNotes": "Notes"}
    await setup(hass, entry)
    state = next(s for s in hass.states.async_all("update"))
    familyfi.answers[("POST", "/api/v1/settings/update/install")] = (
        409,
        {"error": {"code": "updater_not_configured", "message": "No updater."}},
    )
    with pytest.raises(HomeAssistantError):
        await hass.services.async_call("update", "install", {"entity_id": state.entity_id}, blocking=True)


async def test_a_failed_install_stops_showing_as_installing(hass: HomeAssistant, entry, familyfi, household: Household, freezer) -> None:
    household.update = {"available": True, "currentVersion": "2.1.0", "latestVersion": "2.2.0", "releaseNotes": "Notes"}
    household.installer = {"updater": {"configured": True}, "lastRun": {"status": "requested"}}
    await setup(hass, entry)
    state = next(s for s in hass.states.async_all("update"))
    assert state.attributes["in_progress"] is True
    # The release is still offered, so only a fresh read of the installer shows the install is over.
    household.installer = {"updater": {"configured": True}, "lastRun": {"status": "failed"}}
    await refresh(hass, freezer)
    assert hass.states.get(state.entity_id).attributes["in_progress"] is False


async def test_removing_disconnects_home_assistant(hass: HomeAssistant, entry, familyfi, household: Household) -> None:
    await setup(hass, entry)
    await hass.config_entries.async_remove(entry.entry_id)
    assert ("DELETE", f"/api/v1/paired/devices/{DEVICE}", None) in household.writes


async def test_an_ended_sign_in_asks_for_a_new_code(hass: HomeAssistant, entry, familyfi) -> None:
    familyfi.answers[("GET", "/api/v1/groups")] = (401, {"error": {"code": "unauthenticated"}})
    familyfi.answers[("POST", "/api/v1/auth/refresh")] = (401, {"error": {"code": "refresh_reused"}})
    assert not await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.state is ConfigEntryState.SETUP_ERROR
    assert [flow["context"]["source"] for flow in hass.config_entries.flow.async_progress()] == ["reauth"]


async def test_rule_switches_turn_a_rule_on_and_off(hass: HomeAssistant, entry, familyfi: Household) -> None:
    await setup(hass, entry)
    assert hass.states.get("switch.the_household_bedtime").state == "on"
    await hass.services.async_call("switch", "turn_off", {"entity_id": "switch.the_household_bedtime"}, blocking=True)
    await hass.services.async_call("switch", "turn_on", {"entity_id": "switch.the_household_bedtime"}, blocking=True)
    assert [path for _, path, _ in familyfi.writes] == ["/api/v1/rules/r-bed/off", "/api/v1/rules/r-bed/on"]


async def test_a_yes_to_a_rule_ask_allows_that_rule(hass: HomeAssistant, entry, familyfi: Household) -> None:
    familyfi.groups[0] = group(
        "g-abby", "Abby", ask={"id": "ask-3", "about": "rule", "ruleId": "r-bed", "minutes": 30, "state": "waiting", "at": "2026-11-29T01:00:00.000Z"}
    )
    await setup(hass, entry)
    await hass.services.async_call(DOMAIN, "answer_ask", {"entity_id": "switch.abby_blocked", "duration": {"minutes": 45}}, blocking=True)
    _, path, body = familyfi.writes[-1]
    assert path == "/api/v1/groups/g-abby/rules/r-bed/allow"
    assert body["askId"] == "ask-3" and Z_TIME.match(body["until"])


async def test_unblock_and_check_now(hass: HomeAssistant, entry, familyfi: Household) -> None:
    await setup(hass, entry)
    await hass.services.async_call(DOMAIN, "unblock", {"entity_id": "switch.abby_blocked"}, blocking=True)
    await hass.services.async_call("button", "press", {"entity_id": "button.the_household_run_checkup"}, blocking=True)
    assert familyfi.writes == [("POST", "/api/v1/groups/g-abby/unblock", {"until": None}), ("POST", "/api/v1/checkup/run", None)]


async def test_renews_a_lapsed_bearer_and_keeps_the_new_pair_first(hass: HomeAssistant, entry, familyfi: Household, hass_storage) -> None:
    hass_storage[f"familyfi.{INSTANCE}"]["data"]["expires_at"] = "2000-01-01T00:00:00+00:00"
    familyfi.answers[("POST", "/api/v1/auth/refresh")] = (
        200,
        {"token": "bearer-2", "refreshToken": "refresh-2", "session": {"expiresAt": "2099-01-01T00:00:00.000Z"}},
    )
    await setup(hass, entry)
    assert entry.state is ConfigEntryState.LOADED
    assert hass_storage[f"familyfi.{INSTANCE}"]["data"]["refresh_token"] == "refresh-2"
    # It tells FamilyFi its own version at every renewal.
    assert familyfi.answered[0] == ("POST", "/api/v1/auth/refresh", {"refreshToken": "refresh-1", "appVersion": INTEGRATION_VERSION})


async def test_a_group_deleted_in_familyfi_takes_its_device(hass: HomeAssistant, entry, familyfi: Household, freezer) -> None:
    await setup(hass, entry)
    familyfi.groups = familyfi.groups[:1]
    await refresh(hass, freezer)
    identifiers = {identifier for device in dr.async_entries_for_config_entry(dr.async_get(hass), entry.entry_id) for _, identifier in device.identifiers}
    assert f"{INSTANCE}_group_g-tv" not in identifiers
    assert f"{INSTANCE}_group_g-abby" in identifiers


async def test_diagnostics_leave_out_names_tokens_and_addresses(hass: HomeAssistant, entry, familyfi: Household) -> None:
    from custom_components.familyfi.diagnostics import async_get_config_entry_diagnostics

    mac = "02:00:00:00:00:01"
    familyfi.groups[0] = group("g-abby", "Abby", ask={"id": "ask-d", **WAITING, "deviceMac": mac})
    await setup(hass, entry)
    text = str(await async_get_config_entry_diagnostics(hass, entry))
    for secret in ("Abby", "familyfi.local", INSTANCE, DEVICE, "bearer-1", mac):
        assert secret not in text


async def test_internet_and_each_rule_have_their_own_blocked_sensor(hass: HomeAssistant, entry, familyfi: Household, freezer) -> None:
    streaming = {"id": "r-streaming", "name": "Streaming TV", "blocking": True}
    social = {"id": "r-social", "name": "Social", "blocking": False}
    familyfi.groups[1] = group("g-tv", "TV", kind="things", status=card(internet=False, rules=[streaming, social]))
    await setup(hass, entry)
    assert hass.states.get("binary_sensor.tv_internet_blocked").state == "off"
    assert hass.states.get("binary_sensor.tv_streaming_tv_blocked").state == "on"
    assert hass.states.get("binary_sensor.tv_social_blocked").state == "off"
    # A FamilyFi that sends neither field gets neither sensor.
    assert hass.states.get("binary_sensor.abby_internet_blocked") is None

    until = "2026-11-30T23:00:00.000Z"
    familyfi.groups[1] = group(
        "g-tv", "TV", kind="things", access="paused", status=card("paused", internet=True, rules=[{**social, "blocking": True, "until": until}])
    )
    await refresh(hass, freezer)
    assert hass.states.get("binary_sensor.tv_internet_blocked").state == "on"
    assert hass.states.get("binary_sensor.tv_social_blocked").attributes["until"] == until
    # Streaming TV no longer covers TV: its sensor goes with it.
    assert hass.states.get("binary_sensor.tv_streaming_tv_blocked") is None


async def test_a_rule_gone_while_home_assistant_was_off_takes_its_sensor(hass: HomeAssistant, entry, familyfi: Household) -> None:
    familyfi.groups[1] = group(
        "g-tv", "TV", kind="things", status=card(internet=False, rules=[{"id": "r-streaming", "name": "Streaming TV", "blocking": True}])
    )
    await setup(hass, entry)
    assert hass.states.get("binary_sensor.tv_streaming_tv_blocked").state == "on"
    assert await hass.config_entries.async_unload(entry.entry_id)
    familyfi.groups[1] = group("g-tv", "TV", kind="things", status=card(internet=False, rules=[]))
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert er.async_get(hass).async_get("binary_sensor.tv_streaming_tv_blocked") is None


async def test_a_renamed_rule_renames_its_sensor(hass: HomeAssistant, entry, familyfi: Household, freezer) -> None:
    familyfi.groups[1] = group(
        "g-tv", "TV", kind="things", status=card(internet=False, rules=[{"id": "r-streaming", "name": "Streaming TV", "blocking": True}])
    )
    await setup(hass, entry)
    familyfi.groups[1] = group("g-tv", "TV", kind="things", status=card(internet=False, rules=[{"id": "r-streaming", "name": "Movies", "blocking": True}]))
    await refresh(hass, freezer)
    assert hass.states.get("binary_sensor.tv_streaming_tv_blocked").attributes["friendly_name"] == "TV Movies blocked"


async def test_an_unchanged_read_answers_304_and_leaves_the_entities_alone(hass: HomeAssistant, entry, familyfi, household: Household, freezer) -> None:
    await setup(hass, entry)
    coordinator = entry.runtime_data
    first = coordinator.data
    updates: list[object] = []
    coordinator.async_add_listener(lambda: updates.append(coordinator.data))
    household.reads.clear()
    await refresh(hass, freezer)
    assert ("/api/v1/rules", 304) in household.reads
    assert ("/api/v1/groups", 304) in household.reads
    # The same reading: nothing new for the entities.
    assert coordinator.data == first
    assert updates == []
    household.groups[0] = group("g-abby", "Abby", access="paused")
    await refresh(hass, freezer)
    assert ("/api/v1/groups", 200) in household.reads
    assert len(updates) == 1


async def test_the_30_second_refresh_reads_health_only_every_half_hour(hass: HomeAssistant, entry, familyfi, household: Household, freezer) -> None:
    await setup(hass, entry)
    health = lambda: [path for path, _ in household.reads if path == "/api/v1/health"]  # noqa: E731
    household.reads.clear()
    for _ in range(3):
        await refresh(hass, freezer)
    assert health() == []
    freezer.tick(timedelta(minutes=30))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    assert len(health()) == 1


async def test_health_is_read_again_once_familyfi_answers_after_a_failure(hass: HomeAssistant, entry, familyfi, household: Household, freezer) -> None:
    await setup(hass, entry)
    household.reads.clear()
    familyfi.answers[("GET", "/api/v1/rules")] = (503, {"error": {"code": "unavailable", "message": "Busy."}})
    await refresh(hass, freezer)
    del familyfi.answers[("GET", "/api/v1/rules")]
    # FamilyFi may have been updated while it didn't answer.
    household.api_version = "2.1.0"
    await refresh(hass, freezer)
    assert [path for path, _ in household.reads if path == "/api/v1/health"] == ["/api/v1/health"]
    assert ir.async_get(hass).async_get_issue(DOMAIN, f"update_familyfi_{entry.entry_id}") is not None


async def test_a_failure_brings_health_forward_but_never_the_installer(hass: HomeAssistant, entry, familyfi, household: Household, freezer) -> None:
    household.update = {"available": True, "currentVersion": "2.1.0", "latestVersion": "2.2.0", "releaseNotes": "Notes"}
    await setup(hass, entry)
    household.reads.clear()
    for _ in range(3):
        familyfi.answers[("GET", "/api/v1/rules")] = (503, {"error": {"code": "unavailable", "message": "Busy."}})
        await refresh(hass, freezer)
        del familyfi.answers[("GET", "/api/v1/rules")]
        await refresh(hass, freezer)
    paths = [path for path, _ in household.reads]
    assert paths.count("/api/v1/health") == 3
    assert "/api/v1/settings/update" not in paths


async def test_health_and_the_installer_are_read_every_refresh_while_an_install_runs(
    hass: HomeAssistant, entry, familyfi, household: Household, freezer
) -> None:
    household.update = {"available": True, "currentVersion": "2.1.0", "latestVersion": "2.2.0", "releaseNotes": "Notes"}
    household.installer = {"updater": {"configured": True}, "lastRun": {"status": "requested"}}
    await setup(hass, entry)
    household.reads.clear()
    await refresh(hass, freezer)
    await refresh(hass, freezer)
    paths = [path for path, _ in household.reads]
    assert paths.count("/api/v1/health") == 2
    assert paths.count("/api/v1/settings/update") == 2
    # FamilyFi restarts on the new release: nothing is offered, and the reads stop.
    household.update = {"available": False, "currentVersion": "2.2.0", "latestVersion": None}
    await refresh(hass, freezer)
    household.reads.clear()
    await refresh(hass, freezer)
    assert [path for path, _ in household.reads if path in {"/api/v1/health", "/api/v1/settings/update"}] == []


@pytest.fixture
def familyfi_3(household: Household) -> Household:
    """A FamilyFi 3.0: the same verbs on every group, one enable per rule and one answer per ask."""
    household.api_version = "3.0.0"
    return household


GROUP = "/api/v1/groups/g-abby"


async def test_3_0_takes_the_same_verbs_on_the_group(hass: HomeAssistant, entry, familyfi, familyfi_3: Household) -> None:
    await setup(hass, entry)
    abby = {"entity_id": "switch.abby_blocked"}
    await hass.services.async_call("switch", "turn_on", abby, blocking=True)
    await hass.services.async_call("switch", "turn_off", abby, blocking=True)
    await hass.services.async_call(DOMAIN, "pause", {**abby, "duration": {"minutes": 30}}, blocking=True)
    await hass.services.async_call(DOMAIN, "extend", {**abby, "minutes": 15}, blocking=True)
    await hass.services.async_call(DOMAIN, "resume", abby, blocking=True)
    await hass.services.async_call(DOMAIN, "unblock", abby, blocking=True)
    await hass.services.async_call(DOMAIN, "allow_rule", {**abby, "rule": "switch.the_household_bedtime", "duration": {"minutes": 20}}, blocking=True)
    pause_until, allow_until = familyfi_3.writes[2][2]["until"], familyfi_3.writes[6][2]["until"]
    assert Z_TIME.match(pause_until) and Z_TIME.match(allow_until)
    assert familyfi_3.writes == [
        ("POST", f"{GROUP}/block", {}),
        ("POST", f"{GROUP}/unblock", {}),
        ("POST", f"{GROUP}/block", {"until": pause_until}),
        ("POST", f"{GROUP}/extend", {"of": "block", "minutes": 15}),
        ("POST", f"{GROUP}/resume", {"of": "block"}),
        ("POST", f"{GROUP}/unblock", {"until": None}),
        ("POST", f"{GROUP}/unblock", {"ruleId": "r-bed", "until": allow_until}),
    ]


@pytest.mark.parametrize(
    ("block", "write"),
    [
        ({"run": "block"}, ("block", {})),
        ({"run": "resume"}, ("resume", {"of": "unblock"})),
        ({"run": "resumeRule", "ruleId": "r-tv", "name": "Streaming TV"}, ("resume", {"ruleId": "r-tv"})),
    ],
)
async def test_3_0_blocks_a_group_again_as_its_card_says(hass: HomeAssistant, entry, familyfi, familyfi_3: Household, block, write) -> None:
    familyfi_3.groups[1] = group("g-tv", "TV", kind="things", status=card(badge="unblocked", block=block))
    await setup(hass, entry)
    await hass.services.async_call("switch", "turn_on", {"entity_id": "switch.tv_blocked"}, blocking=True)
    verb, body = write
    assert familyfi_3.writes == [("POST", f"/api/v1/groups/g-tv/{verb}", body)]


async def test_3_0_switches_a_rule_with_enable(hass: HomeAssistant, entry, familyfi, familyfi_3: Household) -> None:
    await setup(hass, entry)
    for service in ("turn_off", "turn_on"):
        await hass.services.async_call("switch", service, {"entity_id": "switch.the_household_bedtime"}, blocking=True)
    assert familyfi_3.writes == [("POST", "/api/v1/rules/r-bed/enable", {"enabled": False}), ("POST", "/api/v1/rules/r-bed/enable", {"enabled": True})]


async def test_3_0_answers_any_ask_by_its_id(hass: HomeAssistant, entry, familyfi, familyfi_3: Household, freezer) -> None:
    abby = {"entity_id": "switch.abby_blocked"}
    path = f"{GROUP}/asks/ask-1/answer"
    # 3.0 sends no `status.unblock`: FamilyFi works out what a yes lifts.
    for ask in ({"id": "ask-1", **WAITING}, {"id": "ask-1", **WAITING, "about": "rule", "ruleId": "r-bed"}):
        familyfi_3.groups[0] = group("g-abby", "Abby", access="blocked", ask=ask, status={"badge": "blocked", "change": "none", "blocked": True})
        if entry.state is ConfigEntryState.LOADED:
            await refresh(hass, freezer)
        else:
            await setup(hass, entry)
        familyfi_3.writes.clear()
        await hass.services.async_call(DOMAIN, "answer_ask", abby, blocking=True)
        await hass.services.async_call(DOMAIN, "answer_ask", {**abby, "duration": {"minutes": 45}}, blocking=True)
        await hass.services.async_call(DOMAIN, "decline_ask", abby, blocking=True)
        until = familyfi_3.writes[1][2]["until"]
        assert Z_TIME.match(until)
        assert familyfi_3.writes == [
            ("POST", path, {"answer": "yes"}),
            ("POST", path, {"answer": "yes", "until": until}),
            ("POST", path, {"answer": "no"}),
        ]


async def test_3_0_a_yes_with_no_length_needs_one_unless_it_is_about_one_device(hass: HomeAssistant, entry, familyfi, familyfi_3: Household, freezer) -> None:
    ask = {"id": "ask-l", "about": "pause", "state": "waiting", "at": "2026-11-29T01:00:00.000Z"}
    familyfi_3.groups[0] = group("g-abby", "Abby", access="paused", ask=ask)
    await setup(hass, entry)
    with pytest.raises(ServiceValidationError):
        await hass.services.async_call(DOMAIN, "answer_ask", {"entity_id": "switch.abby_blocked"}, blocking=True)
    assert familyfi_3.writes == []
    familyfi_3.groups[0] = group("g-abby", "Abby", ask={**ask, "deviceMac": "02:00:00:00:00:01"})
    await refresh(hass, freezer)
    await hass.services.async_call(DOMAIN, "answer_ask", {"entity_id": "switch.abby_blocked"}, blocking=True)
    # The phone notification's Yes always gives a length, which FamilyFi refuses for one device.
    await hass.services.async_call(DOMAIN, "answer_ask", {"entity_id": "switch.abby_blocked", "duration": {"minutes": 30}}, blocking=True)
    assert familyfi_3.writes == [("POST", f"{GROUP}/asks/ask-l/answer", {"answer": "yes"})] * 2


async def test_a_familyfi_updated_since_the_last_read_takes_its_own_paths(hass: HomeAssistant, entry, familyfi, household: Household, freezer) -> None:
    await setup(hass, entry)
    abby = {"entity_id": "switch.abby_blocked", "rule": "switch.the_household_bedtime"}
    household.api_version = "3.0.0"
    await hass.services.async_call(DOMAIN, "allow_rule", abby, blocking=True)
    # Put back on 2.x, which would read the 3.0 write as one for the whole group.
    household.api_version = "2.4.0"
    await hass.services.async_call(DOMAIN, "allow_rule", abby, blocking=True)
    assert household.writes == [
        ("POST", f"{GROUP}/unblock", {"ruleId": "r-bed", "until": None}),
        ("POST", f"{GROUP}/rules/r-bed/allow", {"until": None}),
    ]


async def test_nothing_is_sent_while_familyfi_does_not_say_its_version(hass: HomeAssistant, entry, familyfi, household: Household) -> None:
    await setup(hass, entry)
    familyfi.answers[("GET", "/api/v1/health")] = (503, {"status": "starting"})
    with pytest.raises(HomeAssistantError):
        await hass.services.async_call("switch", "turn_on", {"entity_id": "switch.abby_blocked"}, blocking=True)
    assert household.writes == []


async def test_a_familyfi_newer_than_it_knows_asks_for_an_integration_update(hass: HomeAssistant, entry, familyfi, household: Household, freezer) -> None:
    household.api_version = "4.0.0"
    await setup(hass, entry)
    issue_id = f"update_integration_{entry.entry_id}"
    assert ir.async_get(hass).async_get_issue(DOMAIN, issue_id) is not None
    household.api_version = "3.2.0"
    freezer.tick(timedelta(minutes=30))
    await refresh(hass, freezer)
    assert ir.async_get(hass).async_get_issue(DOMAIN, issue_id) is None


@pytest.mark.parametrize(
    ("language", "country", "header"),
    [
        ("de", "AT", "de-AT"),
        # A region in the language wins.
        ("de-CH", "DE", "de-CH"),
        ("en-GB", "US", "en-GB"),
        ("es-419", "MX", "es-419"),
        # A script is not a region.
        ("zh-Hans", "CN", "zh-Hans-CN"),
        ("en", None, "en"),
        ("de-CH", None, "de-CH"),
        ("zh-Hans", None, "zh-Hans"),
    ],
)
def test_the_language_asked_for(language: str, country: str | None, header: str) -> None:
    assert request_language(language, country) == header


async def test_every_request_asks_in_home_assistants_language(hass: HomeAssistant, entry, familyfi, hass_storage, aioclient_mock) -> None:
    await hass.config.async_update(language="de", country="AT")
    hass_storage[f"familyfi.{INSTANCE}"]["data"]["expires_at"] = "2000-01-01T00:00:00+00:00"
    familyfi.answers[("POST", "/api/v1/auth/refresh")] = (
        200,
        {"token": "bearer-2", "refreshToken": "refresh-2", "session": {"expiresAt": "2099-01-01T00:00:00.000Z"}},
    )
    await setup(hass, entry)
    await hass.services.async_call("switch", "turn_on", {"entity_id": er.async_get(hass).async_get_entity_id("switch", DOMAIN, BLOCKED)}, blocking=True)
    await hass.config_entries.async_remove(entry.entry_id)
    paths = {url.path for _, url, _, _ in aioclient_mock.mock_calls}
    assert {"/api/v1/auth/refresh", "/api/v1/groups", "/api/v1/health", f"/api/v1/paired/devices/{DEVICE}"} <= paths
    assert {headers["accept-language"] for _, _, _, headers in aioclient_mock.mock_calls} == {"de-AT"}


async def test_a_changed_language_reads_everything_again(hass: HomeAssistant, entry, familyfi, household: Household, aioclient_mock, freezer) -> None:
    household.groups[0] = group("g-abby", "Abby", status=card("blocked", line="Until you unblock"))
    household.translated = {"de": {"Until you unblock": "Bis du es freigibst"}}
    await setup(hass, entry)
    assert hass.states.get("sensor.abby_status").attributes["status_line"] == "Until you unblock"

    await hass.config.async_update(language="de")
    aioclient_mock.mock_calls.clear()
    await refresh(hass, freezer)
    assert aioclient_mock.mock_calls
    # An answer kept in English is never offered for a German one.
    assert not [url.path for _, url, _, headers in aioclient_mock.mock_calls if "if-none-match" in headers]
    assert hass.states.get("sensor.abby_status").attributes["status_line"] == "Bis du es freigibst"

    # From then on German is the kept one.
    household.reads.clear()
    await refresh(hass, freezer)
    assert ("/api/v1/groups", 304) in household.reads
    assert hass.states.get("sensor.abby_status").attributes["status_line"] == "Bis du es freigibst"


async def test_a_familyfi_that_answers_in_english_only_still_works_in_german(hass: HomeAssistant, entry, familyfi, household: Household, freezer) -> None:
    household.groups[0] = group("g-abby", "Abby", status=card("blocked", line="Until you unblock"))
    await setup(hass, entry)
    await hass.config.async_update(language="de")
    await refresh(hass, freezer)
    assert entry.state is ConfigEntryState.LOADED
    assert hass.states.get("switch.abby_blocked").state == "on"
    assert hass.states.get("sensor.abby_status").attributes["status_line"] == "Until you unblock"


def models(hass: HomeAssistant, entry) -> set[str]:
    return {device.model for device in dr.async_entries_for_config_entry(dr.async_get(hass), entry.entry_id)}


@pytest.mark.parametrize(
    ("language", "named"),
    [
        ("de", {"FamilyFi-Server", "Person", "Gerätegruppe"}),
        ("es", {"Servidor de FamilyFi", "Persona", "Grupo de aparatos"}),
        ("fr", {"Serveur FamilyFi", "Personne", "Groupe d’appareils"}),
        ("it", {"Server FamilyFi", "Persona", "Gruppo di dispositivi"}),
    ],
)
async def test_devices_are_named_by_kind_in_home_assistants_language(hass: HomeAssistant, entry, familyfi, language, named) -> None:
    await setup(hass, entry)
    assert models(hass, entry) == {"FamilyFi server", "Person", "Things"}
    await hass.config.async_update(language=language)
    await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert models(hass, entry) == named


@pytest.mark.parametrize(
    ("language", "unnamed", "unknown"),
    [
        ("en", "Unnamed device", "one device"),
        ("de", "Gerät ohne Namen", "ein Gerät"),
        ("es", "Dispositivo sin nombre", "un dispositivo"),
        ("fr", "Appareil sans nom", "un appareil"),
        ("it", "Dispositivo senza nome", "un dispositivo"),
    ],
)
async def test_an_ask_about_a_device_with_no_name(hass: HomeAssistant, entry, familyfi, household: Household, freezer, language, unnamed, unknown) -> None:
    await hass.config.async_update(language=language)
    mac = "02:00:00:00:00:01"
    household.devices[mac] = {"mac": mac, "name": None, "hostname": None}
    household.groups[0] = group("g-abby", "Abby", ask={"id": "ask-d", **WAITING, "deviceMac": mac})
    await setup(hass, entry)
    waiting = er.async_get(hass).async_get_entity_id("binary_sensor", DOMAIN, f"{INSTANCE}_group_g-abby_ask_waiting")
    assert hass.states.get(waiting).attributes["device"] == unnamed
    # FamilyFi can't say which device it is.
    household.devices.clear()
    await refresh(hass, freezer)
    assert hass.states.get(waiting).attributes["device"] == unknown


@pytest.mark.parametrize(
    ("language", "refused", "answered", "unreachable"),
    [
        (
            "en",
            "FamilyFi didn't do that: The gateway is busy.",
            "FamilyFi didn't do that: FamilyFi answered HTTP 500",
            "FamilyFi didn't do that: FamilyFi could not be reached: No route",
        ),
        (
            "de",
            "FamilyFi hat das nicht ausgeführt: Das Gateway ist beschäftigt.",
            "FamilyFi hat das nicht ausgeführt: FamilyFi hat mit HTTP 500 geantwortet",
            "FamilyFi hat das nicht ausgeführt: FamilyFi war nicht erreichbar: No route",
        ),
        (
            "es",
            "FamilyFi no lo hizo: El gateway está ocupado.",
            "FamilyFi no lo hizo: FamilyFi respondió HTTP 500",
            "FamilyFi no lo hizo: No se pudo conectar con FamilyFi: No route",
        ),
        (
            "fr",
            "FamilyFi ne l’a pas fait\u00a0: La passerelle est occupée.",
            "FamilyFi ne l’a pas fait\u00a0: FamilyFi a répondu HTTP 500",
            "FamilyFi ne l’a pas fait\u00a0: Impossible de joindre FamilyFi\u00a0: No route",
        ),
        (
            "it",
            "FamilyFi non l’ha fatto: Il gateway è occupato.",
            "FamilyFi non l’ha fatto: FamilyFi ha risposto HTTP 500",
            "FamilyFi non l’ha fatto: FamilyFi non risponde: No route",
        ),
    ],
)
async def test_a_refused_action_reads_in_home_assistants_language(
    hass: HomeAssistant, entry, familyfi, household: Household, language, refused, answered, unreachable
) -> None:
    await hass.config.async_update(language=language)
    busy = {"de": "Das Gateway ist beschäftigt.", "es": "El gateway está ocupado.", "fr": "La passerelle est occupée.", "it": "Il gateway è occupato."}
    household.translated = {spoken: {"The gateway is busy.": text} for spoken, text in busy.items()}
    await setup(hass, entry)
    switch = {"entity_id": er.async_get(hass).async_get_entity_id("switch", DOMAIN, BLOCKED)}

    async def error() -> str:
        with pytest.raises(HomeAssistantError) as raised:
            await hass.services.async_call("switch", "turn_off", switch, blocking=True)
        return await shown(hass, raised.value)

    # FamilyFi's own words pass through as they are.
    familyfi.answers[("POST", "/api/v1/groups/g-abby/unblock")] = (409, {"error": {"code": "gateway_busy", "message": "The gateway is busy."}})
    assert await error() == refused
    familyfi.answers[("POST", "/api/v1/groups/g-abby/unblock")] = (500, {})
    assert await error() == answered
    with patch.object(entry.runtime_data.client, "_session", Mock(request=Mock(side_effect=ClientError("No route")))):
        assert await error() == unreachable


@pytest.mark.parametrize(
    ("language", "reason"),
    [
        ("en", "FamilyFi answered HTTP 503"),
        ("de", "FamilyFi hat mit HTTP 503 geantwortet"),
        ("es", "FamilyFi respondió HTTP 503"),
        ("fr", "FamilyFi a répondu HTTP 503"),
        ("it", "FamilyFi ha risposto HTTP 503"),
    ],
)
async def test_why_familyfi_did_not_start_reads_in_home_assistants_language(hass: HomeAssistant, entry, familyfi, language, reason) -> None:
    await hass.config.async_update(language=language)
    familyfi.answers[("GET", "/api/v1/groups")] = (503, {})
    assert not await hass.config_entries.async_setup(entry.entry_id)
    assert entry.reason == reason


@pytest.mark.parametrize(("language", "name"), [("de", "Abby Blockiert"), ("es", "Abby Bloqueo"), ("fr", "Abby Blocage"), ("it", "Abby Blocco")])
async def test_a_changed_language_keeps_every_entity_id(hass: HomeAssistant, entry, familyfi, household: Household, language, name) -> None:
    household.groups[1] = group("g-tv", "TV", kind="things", status=card(internet=False, rules=[{"id": "r-social", "name": "Social", "blocking": True}]))
    await setup(hass, entry)
    registry = er.async_get(hass)
    before = {registered.entity_id: registered.unique_id for registered in er.async_entries_for_config_entry(registry, entry.entry_id)}
    assert "switch.abby_blocked" in before

    await hass.config.async_update(language=language)
    await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    # The name on the screen is translated; the id an automation holds is the one it always had.
    assert hass.states.get("switch.abby_blocked").attributes["friendly_name"] == name
    assert {registered.entity_id: registered.unique_id for registered in er.async_entries_for_config_entry(registry, entry.entry_id)} == before
