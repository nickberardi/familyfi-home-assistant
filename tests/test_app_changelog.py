"""The app's changelog, which Home Assistant shows with each update: the App workflow's script."""

from __future__ import annotations

from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / ".github" / "app-changelog.sh"


def add(tmp_path: Path, version: str, notes: str) -> str:
    notes_file = tmp_path / f"{version}.md"
    notes_file.write_bytes(notes.encode())
    changelog = tmp_path / "CHANGELOG.md"
    subprocess.run([str(SCRIPT), version, str(notes_file), str(changelog)], check=True)
    return changelog.read_text()


def test_newest_release_on_top_under_its_version(tmp_path: Path) -> None:
    add(tmp_path, "2.2.4", "## Fixed\n\n- Older fix\n")
    text = add(
        tmp_path,
        "2.2.5",
        "Intro line.\r\n\r\n## New\r\n\r\n- Something\r\n\r\nImage: `ghcr.io/nickberardi/familyfi@sha256:abc`\r\n\r\n",
    )
    assert text == (
        "# Changelog\n\n"
        "## 2.2.5\n\nIntro line.\n\n### New\n\n- Something\n\n"
        "[FamilyFi 2.2.5 on GitHub](https://github.com/nickberardi/familyfi/releases/tag/v2.2.5)\n\n"
        "## 2.2.4\n\n### Fixed\n\n- Older fix\n\n"
        "[FamilyFi 2.2.4 on GitHub](https://github.com/nickberardi/familyfi/releases/tag/v2.2.4)\n"
    )


def test_a_version_already_there_is_left_alone(tmp_path: Path) -> None:
    first = add(tmp_path, "2.2.5", "- Something\n")
    assert add(tmp_path, "2.2.5", "- Something else\n") == first


def test_the_app_ships_with_its_version_in_the_changelog() -> None:
    config = (ROOT / "familyfi" / "config.yaml").read_text()
    version = next(line.split('"')[1] for line in config.splitlines() if line.startswith("version:"))
    assert f"\n## {version}\n" in (ROOT / "familyfi" / "CHANGELOG.md").read_text()


def test_a_release_with_no_notes_still_gets_its_version(tmp_path: Path) -> None:
    text = add(tmp_path, "2.2.6", "Image: `ghcr.io/nickberardi/familyfi@sha256:abc`\n")
    assert text == ("# Changelog\n\n## 2.2.6\n\n\n[FamilyFi 2.2.6 on GitHub](https://github.com/nickberardi/familyfi/releases/tag/v2.2.6)\n")
