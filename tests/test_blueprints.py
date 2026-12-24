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
    ],
)
async def test_ask_says_what_a_yes_does(hass: HomeAssistant, ask: dict, title: str, message: str) -> None:
    variables = await hass.async_add_executor_job(loader.load_yaml, str(ASK))
    templates = variables["actions"][0]["variables"]
    values = {"trigger": SimpleNamespace(to_state=SimpleNamespace(attributes=ask))}
    for name in ("who", "them", "thing", "rule", "length", "asked", "title", "message"):
        values[name] = Template(templates[name], hass).async_render(values, parse_result=False)
    assert (values["title"], values["message"]) == (title, message)
