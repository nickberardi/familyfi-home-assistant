"""What Home Assistant shows in each language: the setup steps, the entities, an action's form and refusal, a repair, and the app's options."""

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


N = "\u00a0"  # The space French keeps before a colon and inside « ».
# What each language says, by what the tests below look for.
SAID: dict[str, dict[str, Any]] = {
    "de": {
        "connect": "FamilyFi verbinden",
        "open_pair_device": "Öffne in FamilyFi die Seite „Gerät koppeln“.",
        "not_a_code": "Das ist kein Kopplungscode von FamilyFi. Kopiere den ganzen Code aus „Home Assistant verbinden“.",
        "connect_app": "FamilyFi für Home Assistant verbinden",
        "found": "Home Assistant hat The Household in FamilyFi für Home Assistant gefunden.",
        "open_web_ui": "„Benutzeroberfläche öffnen“",
        "again": "FamilyFi neu verbinden",
        "disconnected": "Home Assistant ist nicht mehr mit FamilyFi verbunden.",
        "address": "Adresse von FamilyFi",
        "app_disconnected": "Home Assistant ist nicht mehr mit The Household in FamilyFi für Home Assistant verbunden.",
        "names": {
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
        },
        "blocked_switch": "Abby Blockiert",
        "status": "Abby Status",
        "blocked": "Blockiert",
        "line": "Bis 18:00, von Nick",
        "models": {"The Household": "FamilyFi-Server", "Abby": "Person"},
        "actions": {
            "pause": "Pausieren",
            "extend": "Mehr Zeit",
            "resume": "Fortsetzen",
            "unblock": "Freigeben",
            "allow_rule": "Regel vorübergehend aufheben",
            "answer_ask": "Anfrage mit Ja beantworten",
            "decline_ask": "Mit „Nicht jetzt“ antworten",
        },
        "labels": {"Für", "Bis", "Minuten", "Regel", "Anfrage"},
        "nobody_waiting": "Für Abby wartet gerade keine Anfrage auf eine Antwort.",
        "not_paused": "Diese Gruppe ist nicht pausiert.",
        "gateway": "Dein Gateway ist nicht erreichbar",
        "checkup": "Der Check-up von FamilyFi hat das in deinem Netzwerk gefunden.",
        "update": "FamilyFi aktualisieren",
        "versions": "Dieses FamilyFi hat die Version 2.1.0. Home Assistant braucht 2.2.0 oder neuer",
        "website": "Die Website von FamilyFi",
    },
    "es": {
        "connect": "Conectar FamilyFi",
        "open_pair_device": "En FamilyFi, abre “Vincular dispositivo”.",
        "not_a_code": "Este no es un código de vinculación de FamilyFi. Copia el código completo de “Conectar Home Assistant”.",
        "connect_app": "Conectar FamilyFi para Home Assistant",
        "found": "Home Assistant encontró este hogar en FamilyFi para Home Assistant: The Household.",
        "open_web_ui": "“Open Web UI”",
        "again": "Conectar FamilyFi otra vez",
        "disconnected": "Home Assistant ya no está conectado a FamilyFi.",
        "address": "Dirección de FamilyFi",
        "app_disconnected": "Home Assistant ya no está conectado a este hogar en FamilyFi para Home Assistant: The Household.",
        "names": {
            "Abby Bloqueo",
            "Abby Estado",
            "Abby Petición en espera",
            "Abby Petición",
            "Abby Internet bloqueado",
            "Abby Bloqueo: Social",
            "The Household Bedtime",
            "The Household Protección de DNS",
            "The Household Bloquear países",
            "The Household Notas de la Revisión",
            "The Household Iniciar la Revisión",
        },
        "blocked_switch": "Abby Bloqueo",
        "status": "Abby Estado",
        "blocked": "Con bloqueo",
        "line": "Hasta las 18:00, por Nick",
        "models": {"The Household": "Servidor de FamilyFi", "Abby": "Persona"},
        "actions": {
            "pause": "Pausar",
            "extend": "Más tiempo",
            "resume": "Reanudar",
            "unblock": "Desbloquear",
            "allow_rule": "Levantar una regla",
            "answer_ask": "Decir que sí a una petición",
            "decline_ask": "Responder “Ahora no”",
        },
        "labels": {"Durante", "Hasta", "Minutos", "Regla", "Petición"},
        "nobody_waiting": "Ninguna petición espera respuesta para Abby.",
        "not_paused": "Este grupo no está en pausa.",
        "gateway": "No se puede conectar con tu gateway",
        "checkup": "La Revisión de FamilyFi encontró esto en tu red.",
        "update": "Actualizar FamilyFi",
        "versions": "Este FamilyFi tiene la versión 2.1.0. Home Assistant necesita la versión 2.2.0 o una más nueva",
        "website": "El sitio web de FamilyFi",
    },
    "fr": {
        "connect": "Connecter FamilyFi",
        "open_pair_device": f"Dans FamilyFi, ouvre la page «{N}Associer un appareil{N}».",
        "not_a_code": f"Ce n’est pas un code d’association FamilyFi. Copie le code entier affiché par «{N}Connecter Home Assistant{N}».",
        "connect_app": "Connecter FamilyFi pour Home Assistant",
        "found": f"Home Assistant a trouvé ce foyer dans FamilyFi pour Home Assistant{N}: The Household.",
        "open_web_ui": f"«{N}Ouvrir l’interface utilisateur web{N}»",
        "again": "Connecter à nouveau FamilyFi",
        "disconnected": "Home Assistant n’est plus connecté à FamilyFi.",
        "address": "Adresse de FamilyFi",
        "app_disconnected": f"Home Assistant n’est plus connecté à ce foyer dans FamilyFi pour Home Assistant{N}: The Household.",
        "names": {
            "Abby Blocage",
            "Abby État",
            "Abby Demande en attente",
            "Abby Demande",
            "Abby Internet bloqué",
            f"Abby Blocage{N}: Social",
            "The Household Bedtime",
            "The Household Protection DNS",
            "The Household Blocage par pays",
            "The Household Remarques du Check-up",
            "The Household Lancer le Check-up",
        },
        "blocked_switch": "Abby Blocage",
        "status": "Abby État",
        "blocked": "Blocage",
        "line": "Jusqu’à 18:00, par Nick",
        "models": {"The Household": "Serveur FamilyFi", "Abby": "Personne"},
        "actions": {
            "pause": "Mettre en pause",
            "extend": "Prolonger",
            "resume": "Reprendre",
            "unblock": "Débloquer",
            "allow_rule": "Suspendre une règle",
            "answer_ask": "Dire oui à une demande",
            "decline_ask": f"Répondre «{N}Pas maintenant{N}»",
        },
        "labels": {"Pendant", "Jusqu’à", "Minutes", "Règle", "Demande"},
        "nobody_waiting": "Aucune demande n’attend de réponse pour Abby.",
        "not_paused": "Ce groupe n’est pas en pause.",
        "gateway": "Impossible de joindre ta passerelle",
        "checkup": "Le Check-up de FamilyFi a trouvé ceci sur ton réseau.",
        "update": "Mettre à jour FamilyFi",
        "versions": "Ce FamilyFi est en version 2.1.0. Il faut la version 2.2.0 ou une version plus récente",
        "website": "Le site web de FamilyFi",
    },
    "it": {
        "connect": "Connetti FamilyFi",
        "open_pair_device": "In FamilyFi, apri “Abbina dispositivo”.",
        "not_a_code": "Questo non è un codice di abbinamento di FamilyFi. Copia tutto il codice di “Connetti Home Assistant”.",
        "connect_app": "Connetti FamilyFi per Home Assistant",
        "found": "Home Assistant ha trovato questa casa in FamilyFi per Home Assistant: The Household.",
        "open_web_ui": "“Apri interfaccia utente Web”",
        "again": "Connetti di nuovo FamilyFi",
        "disconnected": "Home Assistant non è più connesso a FamilyFi.",
        "address": "Indirizzo di FamilyFi",
        "app_disconnected": "Home Assistant non è più connesso a questa casa in FamilyFi per Home Assistant: The Household.",
        "names": {
            "Abby Blocco",
            "Abby Stato",
            "Abby Richiesta in attesa",
            "Abby Richiesta",
            "Abby Internet bloccato",
            "Abby Social: blocco",
            "The Household Bedtime",
            "The Household Protezione DNS",
            "The Household Blocco dei Paesi",
            "The Household Note del check-up",
            "The Household Avvia il check-up",
        },
        "blocked_switch": "Abby Blocco",
        "status": "Abby Stato",
        "blocked": "Blocco attivo",
        "line": "Fino alle 18:00, deciso da Nick",
        "models": {"The Household": "Server FamilyFi", "Abby": "Persona"},
        "actions": {
            "pause": "Metti in pausa",
            "extend": "Più tempo",
            "resume": "Riprendi",
            "unblock": "Sblocca",
            "allow_rule": "Sospendi una regola",
            "answer_ask": "Rispondi di sì a una richiesta",
            "decline_ask": "Rispondi “Non ora”",
        },
        "labels": {"Per", "Fino a", "Minuti", "Regola", "Richiesta"},
        "nobody_waiting": "Nessuna richiesta per Abby è in attesa di una risposta.",
        "not_paused": "Questo gruppo non è in pausa.",
        "gateway": "Il gateway non risponde",
        "checkup": "Il check-up di FamilyFi ha trovato questo nella tua rete.",
        "update": "Aggiorna FamilyFi",
        "versions": "Questo FamilyFi ha la versione 2.1.0. A Home Assistant serve la versione 2.2.0 o una più recente",
        "website": "Il sito web di FamilyFi",
    },
}


# A file of its own, with the same words: see test_translations.py.
SAID["es-419"] = SAID["es"]


@pytest.fixture(autouse=True, params=SAID)
async def language(request: pytest.FixtureRequest, hass: HomeAssistant) -> str:
    """Every test here runs once in each language."""
    await hass.config.async_update(language=request.param, country=request.param.upper())
    return request.param


@pytest.fixture
def said(language: str) -> dict[str, Any]:
    return SAID[language]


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


async def test_pasting_a_code(hass: HomeAssistant, familyfi: Household, said) -> None:
    flow = await hass.config_entries.flow.async_init(DOMAIN, context={"source": SOURCE_USER})
    title, text, errors = await screen(hass, flow)
    assert title == said["connect"]
    assert text.startswith(said["open_pair_device"])
    assert errors == []
    result = await hass.config_entries.flow.async_configure(flow["flow_id"], {"pairing_code": "kein Code"})
    assert (await screen(hass, result))[2] == [said["not_a_code"]]
    result = await hass.config_entries.flow.async_configure(flow["flow_id"], {"pairing_code": pairing_code()})
    assert result["title"] == "The Household"


async def test_setting_up_the_app(hass: HomeAssistant, familyfi: Household, said) -> None:
    flow = await hass.config_entries.flow.async_init(DOMAIN, context={"source": SOURCE_HASSIO}, data=announcement(None))
    title, text, _ = await screen(hass, flow)
    assert title == said["connect_app"]
    assert text.startswith(said["found"])
    with supervisor_with(None):
        result = await hass.config_entries.flow.async_configure(flow["flow_id"], {})
    assert said["open_web_ui"] in (await screen(hass, result))[1]


async def test_connecting_again_and_a_new_address(hass: HomeAssistant, familyfi: Household, entry, said) -> None:
    title, text, _ = await screen(hass, await entry.start_reauth_flow(hass))
    assert title == said["again"]
    assert text.startswith(said["disconnected"])
    assert (await screen(hass, await entry.start_reconfigure_flow(hass)))[0] == said["address"]
    hass.config_entries.async_update_entry(entry, data={**entry.data, CONF_FROM_APP: True})
    for flow in hass.config_entries.flow.async_progress():
        hass.config_entries.flow.async_abort(flow["flow_id"])
    assert said["app_disconnected"] in (await screen(hass, await entry.start_reauth_flow(hass)))[1]


async def test_a_group_and_the_server(hass: HomeAssistant, familyfi: Household, entry, language, said) -> None:
    ask = {"id": "ask-1", "about": "pause", "state": "waiting", "at": "2026-11-29T01:00:00.000Z"}
    rules = [{"id": "r-social", "name": "Social", "blocking": True}]
    familyfi.groups = [group("g-abby", "Abby", ask=ask, status=card("blocked", line="Until 6:00 PM by Nick", internet=True, rules=rules))]
    familyfi.rules += [
        {"id": "dns", "name": "Lock DNS", "builtIn": "dns", "enabled": True},
        {"id": "geo", "name": "x", "builtIn": "countries", "enabled": True},
    ]
    familyfi.translated = {language[:2]: {"Until 6:00 PM by Nick": said["line"]}}
    await setup(hass, entry)

    # The update takes its name from Home Assistant's own words for its kind, and the household's switch keeps the rule's name.
    assert {state.name for state in hass.states.async_all() if state.domain != "update"} == said["names"]
    status = next(state for state in hass.states.async_all("sensor") if state.name == said["status"])
    assert translation.async_translate_state(hass, status.state, "sensor", DOMAIN, "status", None) == said["blocked"]
    assert status.attributes["status_line"] == said["line"]
    devices = dr.async_entries_for_config_entry(dr.async_get(hass), entry.entry_id)
    assert {device.name: device.model for device in devices} == said["models"]


async def test_every_actions_form(hass: HomeAssistant, familyfi: Household, entry, said) -> None:
    await setup(hass, entry)
    forms = yaml.safe_load((INTEGRATION / "services.yaml").read_text(encoding="utf-8"))
    assert forms.keys() == hass.services.async_services()[DOMAIN].keys()
    texts = await words(hass, "services")
    assert {name: texts[f"{name}.name"] for name in forms} == said["actions"]
    labels = {texts[f"{name}.fields.{field}.name"] for name, form in forms.items() for field in form.get("fields", {})}
    assert labels == said["labels"]


async def test_a_refused_action(hass: HomeAssistant, familyfi: Household, entry, said) -> None:
    await setup(hass, entry)
    switch = next(state.entity_id for state in hass.states.async_all("switch") if state.name == said["blocked_switch"])
    with pytest.raises(ServiceValidationError) as nobody:
        await hass.services.async_call(DOMAIN, "answer_ask", {"entity_id": switch}, blocking=True)
    assert await shown(hass, nobody.value) == said["nobody_waiting"]
    familyfi.answers[("POST", "/api/v1/groups/g-abby/rules/internet/extend")] = (409, {"error": {"code": "not_paused", "message": "Not paused."}})
    with pytest.raises(HomeAssistantError) as refused:
        await hass.services.async_call(DOMAIN, "extend", {"entity_id": switch, "minutes": 5}, blocking=True)
    assert await shown(hass, refused.value) == said["not_paused"]


async def test_repairs(hass: HomeAssistant, familyfi: Household, entry, language, said) -> None:
    familyfi.checkup = {"findings": [{"id": "f1", "check": "gateway", "kind": "problem", "message": {"text": "Can't reach your gateway"}}]}
    familyfi.translated = {language[:2]: {"Can't reach your gateway": said["gateway"]}}
    familyfi.api_version = "2.1.0"
    await setup(hass, entry)
    texts = await words(hass, "issues")

    def repair(issue_id: str) -> tuple[str, str]:
        issue = ir.async_get(hass).async_get_issue(DOMAIN, issue_id)
        title, text = (texts[f"{issue.translation_key}.{part}"].format(**issue.translation_placeholders) for part in ("title", "description"))
        return title, text

    title, text = repair(f"checkup_{entry.entry_id}_f1")
    assert title == said["gateway"]
    assert text.startswith(said["checkup"])
    title, text = repair(f"update_familyfi_{entry.entry_id}")
    assert title == said["update"]
    assert text.startswith(said["versions"])


def test_the_apps_options(language: str, said) -> None:
    config, translated = (yaml.safe_load((APP / file).read_text(encoding="utf-8")) for file in ("config.yaml", f"translations/{language}.yaml"))
    assert translated["network"].keys() == config["ports"].keys()
    assert translated["network"]["7001/tcp"] == said["website"]
