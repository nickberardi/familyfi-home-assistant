"""The phone blueprints' words, which copy FamilyFi's own alerts (familyfi `src/lib/alert-copy.ts`)."""

from pathlib import Path
from types import SimpleNamespace

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.helpers.template import Template
from homeassistant.util.yaml import loader

ASK = Path(__file__).parent.parent / "blueprints/automation/familyfi/ask.yaml"


@pytest.mark.parametrize(
    ("ask", "title", "message"),
    [
        (
            {"about": "rule", "from": "Emma", "rule": "Bedtime", "minutes": 30},
            "Emma asked for 30 more minutes",
            "Yes lifts all of Bedtime for Emma.",
        ),
        (
            {"about": "rule", "from": "Emma", "rule": "Bedtime", "minutes": 60, "thing": "Den TV"},
            "Emma asked for 1 more hour on Den TV",
            "Yes lifts all of Bedtime on Den TV.",
        ),
        (
            {"about": "rule", "from": "Emma", "rule": "Bedtime", "minutes": 90},
            "Emma asked for 1 hour 30 minutes more",
            "Yes lifts all of Bedtime for Emma.",
        ),
        (
            {"about": "rule", "rule": "Bedtime", "minutes": 120},
            "Your child asked for 2 more hours",
            "Yes lifts all of Bedtime for your child.",
        ),
        ({"about": "rule", "from": "Emma"}, "Emma asked for more time", "Open FamilyFi to answer."),
        (
            {"about": "pause", "from": "Emma", "minutes": 60},
            "Emma asked to be unblocked for 1 hour",
            "Yes unblocks Emma.",
        ),
        (
            {"about": "pause", "from": "Emma", "thing": "Den TV"},
            "Emma asked to unblock Den TV",
            "Yes unblocks Den TV.",
        ),
        (
            {"about": "pause", "from": "Emma", "minutes": 30, "device": "Emma's iPad"},
            "Emma asked to unblock Emma's iPad",
            "Yes unblocks Emma's iPad.",
        ),
    ],
)
async def test_ask_says_what_a_yes_does(hass: HomeAssistant, ask: dict, title: str, message: str) -> None:
    variables = await hass.async_add_executor_job(loader.load_yaml, str(ASK))
    templates = variables["actions"][0]["variables"]
    values = {"trigger": SimpleNamespace(to_state=SimpleNamespace(attributes=ask))}
    for name in ("who", "them", "thing", "device", "rule", "length", "asked", "title", "message"):
        values[name] = Template(templates[name], hass).async_render(values, parse_result=False)
    assert (values["title"], values["message"]) == (title, message)


@pytest.mark.parametrize(("device", "titles"), [("", ["30 minutes", "1 hour", "Not now"]), ("Emma's iPad", ["Unblock", "Not now"])])
async def test_ask_about_one_device_offers_no_length(hass: HomeAssistant, device: str, titles: list[str]) -> None:
    """A yes ends that device's block, so its notification offers Unblock and never a length."""
    actions = (await hass.async_add_executor_job(loader.load_yaml, str(ASK)))["actions"][1]["data"]["actions"]
    shown = Template(actions, hass).async_render({"device": device, "yes_30": "Y30", "yes_60": "Y60", "not_now": "NO"})
    assert [action["title"] for action in shown] == titles
    assert (shown[0]["action"], shown[-1]["action"]) == ("Y30", "NO")


@pytest.mark.parametrize(
    ("notified", "state", "now", "closed"),
    [
        ("Emma's iPad", "on", "Emma's iPad", False),
        ("Emma's iPad", "on", "one device", False),
        ("Emma's iPad", "on", None, True),
        # Home Assistant hands a name of digits on as a number.
        (360, "on", "360", False),
        (360, "on", None, True),
        ("", "on", None, False),
        ("", "on", "Emma's iPad", True),
        ("Emma's iPad", "off", None, True),
        ("Emma's iPad", "unavailable", None, False),
    ],
)
async def test_a_notification_closes_once_its_ask_is_about_something_else(
    hass: HomeAssistant, notified: str | int, state: str, now: str | None, closed: bool
) -> None:
    """Unblock on a notification about one device never answers for the whole group, and the other way round."""
    actions = (await hass.async_add_executor_job(loader.load_yaml, str(ASK)))["actions"]
    # An entity that is off or unavailable carries no attributes.
    hass.states.async_set("binary_sensor.ask", state, {"device": now} if state == "on" else {})
    values = {"ask_waiting": "binary_sensor.ask", "device": notified}
    assert Template(actions[2]["wait_for_trigger"][-1]["value_template"], hass).async_render(values) is closed
    if state == "on":
        # A tap that arrives first is checked again before it is sent.
        tapped = {**values, "wait": {"trigger": {"platform": "event"}}}
        assert Template(actions[3]["choose"][0]["conditions"], hass).async_render(tapped) is closed
