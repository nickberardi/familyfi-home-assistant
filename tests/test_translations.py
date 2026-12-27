"""Every translation says all of what the English says, and says it of the English as it is now.

`tests/translation_fingerprints.json` keeps, for each language, a fingerprint of the English each entry was
made from, so changed English fails here until its translation has been looked at. Record that with

    python tests/test_translations.py --accept de [keys]
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re
from typing import Any

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
# The integration's text and the app's, by the name their keys start with here.
FOLDERS = {
    "integration": (ROOT / "custom_components/familyfi/translations", ".json"),
    "app": (ROOT / "familyfi/translations", ".yaml"),
}
FINGERPRINTS = Path(__file__).with_name("translation_fingerprints.json")


def _flat(prefix: str, entry: Any) -> dict[str, Any]:
    if not isinstance(entry, dict):
        return {prefix: entry}
    return {key: text for name, value in entry.items() for key, text in _flat(f"{prefix}.{name}", value).items()}


def texts(language: str) -> dict[str, Any]:
    """A language's entries by key, such as `integration.issues.update_familyfi.title`; a file it lacks has none."""
    entries: dict[str, Any] = {}
    for name, (folder, suffix) in FOLDERS.items():
        file = folder / f"{language}{suffix}"
        if file.exists():
            # JSON is YAML too.
            entries |= _flat(name, yaml.safe_load(file.read_text(encoding="utf-8")) or {})
    return entries


def languages() -> list[str]:
    return sorted({file.stem for folder, suffix in FOLDERS.values() for file in folder.glob(f"*{suffix}")} - {"en"})


def fingerprint(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()[:12]


def recorded() -> dict[str, dict[str, str]]:
    return json.loads(FINGERPRINTS.read_text(encoding="utf-8")) if FINGERPRINTS.exists() else {}


def problems(language: str, english: dict[str, Any], translated: dict[str, Any], made_from: dict[str, str]) -> list[str]:
    """What is wrong with a translation, each with its language and key."""
    found = [f"{language} {key}: missing" for key in english.keys() - translated.keys()]
    found += [f"{language} {key}: not in English" for key in (translated.keys() | made_from.keys()) - english.keys()]
    for key in english.keys() & translated.keys():
        text = translated[key]
        if not isinstance(text, str) or not text.strip():
            found.append(f"{language} {key}: blank")
            continue
        wanted, has = (sorted(re.findall(r"{\w*}", each)) for each in (english[key], text))
        if wanted != has:
            found.append(f"{language} {key}: has {has}, English has {wanted}")
        if made_from.get(key) != fingerprint(english[key]):
            found.append(
                f"{language} {key}: English changed. Correct the translation if it needs it, then: python tests/{Path(__file__).name} --accept {language} {key}"
            )
    return sorted(found)


def accept(language: str, keys: list[str]) -> None:
    """Record that a language's entries, or those named, say what the English says now."""
    english, translated = texts("en"), texts(language)
    if unknown := [key for key in keys if key not in english or key not in translated]:
        raise SystemExit(f"Not in English and {language}: {', '.join(unknown)}")
    made_from = {key: value for key, value in recorded().get(language, {}).items() if key in english}
    made_from |= {key: fingerprint(english[key]) for key in keys or english.keys() & translated.keys()}
    everything = recorded() | {language: dict(sorted(made_from.items()))}
    FINGERPRINTS.write_text(json.dumps(dict(sorted(everything.items())), indent=2) + "\n", encoding="utf-8")


@pytest.mark.parametrize("language", languages())
def test_a_translation_is_whole(language: str) -> None:
    found = problems(language, texts("en"), texts(language), recorded().get(language, {}))
    assert not found, "\n".join(found)


def test_every_language_is_checked() -> None:
    """The check above runs for no language at all if the files move."""
    assert languages() == ["de", "es", "es-419", "fr", "it"]


def test_latin_american_spanish_is_the_spanish() -> None:
    """Home Assistant offers it as a language of its own and shows English, not Spanish, where it has no file."""
    assert texts("es-419") == texts("es")


def test_french_keeps_its_signs_on_the_line() -> None:
    """French puts a space that never breaks before ; ! ? and :, and inside « »."""
    loose = {key: text for key, text in texts("fr").items() if re.search(r"(?<!\u202f)[;!?]|(?<!\u00a0):(?!\d|//)|«(?!\u00a0)|(?<!\u00a0)»", text)}
    assert not loose


ENGLISH = {"app.a": "Hello {name}", "app.b": "Bye"}
MADE_FROM = {key: fingerprint(text) for key, text in ENGLISH.items()}


@pytest.mark.parametrize(
    ("translated", "made_from", "said"),
    [
        ({"app.a": "Hallo {name}", "app.b": "Tschüss"}, MADE_FROM, []),
        ({"app.a": "Hallo {name}"}, MADE_FROM, ["de app.b: missing"]),
        ({"app.a": "Hallo {name}", "app.b": "Tschüss", "app.c": "?"}, MADE_FROM, ["de app.c: not in English"]),
        ({"app.a": "Hallo {name}", "app.b": "Tschüss"}, {**MADE_FROM, "app.c": "0"}, ["de app.c: not in English"]),
        ({"app.a": "Hallo {name}", "app.b": " "}, MADE_FROM, ["de app.b: blank"]),
        ({"app.a": "Hallo {name}", "app.b": None}, MADE_FROM, ["de app.b: blank"]),
        ({"app.a": "Hallo {nome}", "app.b": "Tschüss"}, MADE_FROM, ["de app.a: has ['{nome}'], English has ['{name}']"]),
        ({"app.a": "Hallo {name}", "app.b": "Tschüss"}, {**MADE_FROM, "app.b": "0"}, ["de app.b: English changed"]),
        ({"app.a": "Hallo {name}", "app.b": "Tschüss"}, {}, ["de app.a: English changed", "de app.b: English changed"]),
    ],
)
def test_the_check_names_the_language_and_key(translated: dict[str, Any], made_from: dict[str, str], said: list[str]) -> None:
    found = problems("de", ENGLISH, translated, made_from)
    assert [problem.split(". Correct")[0] for problem in found] == said


def test_accept_records_only_the_keys_named(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    file = tmp_path / "fingerprints.json"
    monkeypatch.setitem(globals(), "FINGERPRINTS", file)
    key, other = "app.network.7001/tcp", "app.network.7002/tcp"
    file.write_text(json.dumps({"de": {key: "old", other: "old", "app.gone": "old"}}), encoding="utf-8")
    accept("de", [key])
    assert recorded() == {"de": {key: fingerprint(texts("en")[key]), other: "old"}}
    with pytest.raises(SystemExit, match="app.gone"):
        accept("de", ["app.gone"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Record that translations say what the English says now.")
    parser.add_argument("--accept", metavar="LANGUAGE", required=True)
    parser.add_argument("keys", nargs="*")
    arguments = parser.parse_args()
    accept(arguments.accept, arguments.keys)
