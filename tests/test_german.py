"""What a Home Assistant set to German shows: the setup steps, the entities, an action's form and refusal, a repair, and the app's options."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
import yaml

from homeassistant.config_entries import SOURCE_HASSIO, SOURCE_USER
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers import device_registry as dr, issue_registry as ir, translation

from custom_components.familyfi.const import CONF_FROM_APP, DOMAIN

from conftest import Household, card, group, pairing_code, setup, shown
from test_config_flow import announcement, supervisor_with

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "familyfi"
INTEGRATION = ROOT / "custom_components/familyfi"


@pytest.fixture(autouse=True)
async def in_german(hass: HomeAssistant) -> None:
    await hass.config.async_update(language="de", country="DE")


async def words(hass: HomeAssistant, category: str) -> dict[str, str]:
    """The texts Home Assistant's screens read for the integration."""
    found = await translation.async_get_translations(hass, hass.config.language, category, {DOMAIN})
    return {key.removeprefix(f"component.{DOMAIN}.{category}."): text for key, text in found.items()}


async def screen(hass: HomeAssistant, result: dict[str, Any]) -> tuple[str, str, list[str]]:
    """A setup step as it is drawn: its title, its text and its errors."""
    config = await words(hass, "config")
    step = f"step.{result['step_id']}"
    text = config[f"{step}.description"].format(**(result["description_placeholders"] or {}))
    return config[f"{step}.title"], text, [config[f"error.{error}"] for error in (result["errors"] or {}).values()]


async def test_pasting_a_code(hass: HomeAssistant, familyfi: Household) -> None:
    flow = await hass.config_entries.flow.async_init(DOMAIN, context={"source": SOURCE_USER})
    title, text, errors = await screen(hass, flow)
    assert title == "FamilyFi verbinden"
    assert text.startswith("Öffne in FamilyFi die Seite „Gerät koppeln“.")
    assert errors == []
    result = await hass.config_entries.flow.async_configure(flow["flow_id"], {"pairing_code": "kein Code"})
    assert (await screen(hass, result))[2] == ["Das ist kein Kopplungscode von FamilyFi. Kopiere den ganzen Code aus „Home Assistant verbinden“."]
    result = await hass.config_entries.flow.async_configure(flow["flow_id"], {"pairing_code": pairing_code()})
    assert result["title"] == "The Household"


async def test_setting_up_the_app(hass: HomeAssistant, familyfi: Household) -> None:
    flow = await hass.config_entries.flow.async_init(DOMAIN, context={"source": SOURCE_HASSIO}, data=announcement(None))
    title, text, _ = await screen(hass, flow)
    assert title == "FamilyFi für Home Assistant verbinden"
    assert text.startswith("Home Assistant hat The Household in FamilyFi für Home Assistant gefunden.")
    with supervisor_with(None):
        result = await hass.config_entries.flow.async_configure(flow["flow_id"], {})
    assert "„Benutzeroberfläche öffnen“" in (await screen(hass, result))[1]


async def test_connecting_again_and_a_new_address(hass: HomeAssistant, familyfi: Household, entry) -> None:
    title, text, _ = await screen(hass, await entry.start_reauth_flow(hass))
    assert title == "FamilyFi neu verbinden"
    assert text.startswith("Home Assistant ist nicht mehr mit FamilyFi verbunden.")
    assert (await screen(hass, await entry.start_reconfigure_flow(hass)))[0] == "Adresse von FamilyFi"
    hass.config_entries.async_update_entry(entry, data={**entry.data, CONF_FROM_APP: True})
    for flow in hass.config_entries.flow.async_progress():
        hass.config_entries.flow.async_abort(flow["flow_id"])
    assert "mit The Household in FamilyFi für Home Assistant verbunden" in (await screen(hass, await entry.start_reauth_flow(hass)))[1]


async def test_a_group_and_the_server(hass: HomeAssistant, familyfi: Household, entry) -> None:
    ask = {"id": "ask-1", "about": "pause", "state": "waiting", "at": "2026-11-29T01:00:00.000Z"}
    rules = [{"id": "r-social", "name": "Social", "blocking": True}]
    familyfi.groups = [group("g-abby", "Abby", ask=ask, status=card("blocked", line="Until 6:00 PM by Nick", internet=True, rules=rules))]
    familyfi.rules += [
        {"id": "dns", "name": "Lock DNS", "builtIn": "dns", "enabled": True},
        {"id": "geo", "name": "x", "builtIn": "countries", "enabled": True},
    ]
    familyfi.german = {"Until 6:00 PM by Nick": "Bis 18:00, von Nick"}
    await setup(hass, entry)

    # The update takes its name from Home Assistant's own words for its kind, and the household's switch keeps the rule's name.
    assert {state.name for state in hass.states.async_all() if state.domain != "update"} == {
        "Abby Blockiert",
        "Abby Status",
        "Abby Anfrage wartet",
        "Abby Anfrage",
        "Abby Internet blockiert",
        "Abby Social blockiert",
        "The Household Bedtime",
        "The Household DNS-Schutz",
        "The Household Länder blockieren",
        "The Household Hinweise im Check-up",
        "The Household Check-up starten",
    }
    status = next(state for state in hass.states.async_all("sensor") if state.name == "Abby Status")
    assert translation.async_translate_state(hass, status.state, "sensor", DOMAIN, "status", None) == "Blockiert"
    assert status.attributes["status_line"] == "Bis 18:00, von Nick"
    devices = dr.async_entries_for_config_entry(dr.async_get(hass), entry.entry_id)
    assert {device.name: device.model for device in devices} == {"The Household": "FamilyFi-Server", "Abby": "Person"}


async def test_every_actions_form(hass: HomeAssistant, familyfi: Household, entry) -> None:
    await setup(hass, entry)
    forms = yaml.safe_load((INTEGRATION / "services.yaml").read_text(encoding="utf-8"))
    assert forms.keys() == hass.services.async_services()[DOMAIN].keys()
    texts = await words(hass, "services")
    assert {name: texts[f"{name}.name"] for name in forms} == {
        "pause": "Pausieren",
        "extend": "Mehr Zeit",
        "resume": "Fortsetzen",
        "unblock": "Freigeben",
        "allow_rule": "Regel vorübergehend aufheben",
        "answer_ask": "Anfrage mit Ja beantworten",
        "decline_ask": "Mit „Nicht jetzt“ antworten",
    }
    labels = {texts[f"{name}.fields.{field}.name"] for name, form in forms.items() for field in form.get("fields", {})}
    assert labels == {"Für", "Bis", "Minuten", "Regel", "Anfrage"}


async def test_a_refused_action(hass: HomeAssistant, familyfi: Household, entry) -> None:
    await setup(hass, entry)
    switch = next(state.entity_id for state in hass.states.async_all("switch") if state.name == "Abby Blockiert")
    with pytest.raises(ServiceValidationError) as nobody:
        await hass.services.async_call(DOMAIN, "answer_ask", {"entity_id": switch}, blocking=True)
    assert await shown(hass, nobody.value) == "Für Abby wartet gerade keine Anfrage auf eine Antwort."
    familyfi.answers[("POST", "/api/v1/groups/g-abby/rules/internet/extend")] = (409, {"error": {"code": "not_paused", "message": "Not paused."}})
    with pytest.raises(HomeAssistantError) as refused:
        await hass.services.async_call(DOMAIN, "extend", {"entity_id": switch, "minutes": 5}, blocking=True)
    assert await shown(hass, refused.value) == "Diese Gruppe ist nicht pausiert."


async def test_repairs(hass: HomeAssistant, familyfi: Household, entry) -> None:
    familyfi.checkup = {"findings": [{"id": "f1", "check": "gateway", "kind": "problem", "message": {"text": "Can't reach your gateway"}}]}
    familyfi.german = {"Can't reach your gateway": "Dein Gateway ist nicht erreichbar"}
    familyfi.api_version = "2.1.0"
    await setup(hass, entry)
    texts = await words(hass, "issues")

    def repair(issue_id: str) -> tuple[str, str]:
        issue = ir.async_get(hass).async_get_issue(DOMAIN, issue_id)
        title, text = (texts[f"{issue.translation_key}.{part}"].format(**issue.translation_placeholders) for part in ("title", "description"))
        return title, text

    title, text = repair(f"checkup_{entry.entry_id}_f1")
    assert title == "Dein Gateway ist nicht erreichbar"
    assert text.startswith("Der Check-up von FamilyFi hat das in deinem Netzwerk gefunden.")
    title, text = repair(f"update_familyfi_{entry.entry_id}")
    assert title == "FamilyFi aktualisieren"
    assert text.startswith("Dieses FamilyFi hat die Version 2.1.0. Home Assistant braucht 2.2.0 oder neuer")


def test_the_apps_options() -> None:
    config, german = (yaml.safe_load((APP / file).read_text(encoding="utf-8")) for file in ("config.yaml", "translations/de.yaml"))
    assert german["network"].keys() == config["ports"].keys()
    assert german["network"]["7001/tcp"] == "Die Website von FamilyFi"
