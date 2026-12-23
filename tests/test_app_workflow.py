"""The App workflow: which FamilyFi releases the app may run, and how its version PR is opened."""

from __future__ import annotations

import os
from pathlib import Path
import subprocess

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
WORKFLOW = ROOT / ".github" / "workflows" / "app.yml"
DIGEST = "sha256:" + "a" * 64


def version_step() -> str:
    steps = yaml.safe_load(WORKFLOW.read_text())["jobs"]["image"]["steps"]
    return next(step["run"] for step in steps if step.get("name") == "Version")


def run(tmp_path: Path, tag: str) -> subprocess.CompletedProcess[str]:
    env_file = tmp_path / "env"
    env_file.touch()
    return subprocess.run(
        ["bash", "-e", "-c", version_step()],
        env={"TAG": tag, "DIGEST": DIGEST, "APP_IMAGE": "ghcr.io/x/y", "GITHUB_ENV": str(env_file), "PATH": "/usr/bin:/bin"},
        capture_output=True,
        text=True,
        check=False,
    )


@pytest.mark.parametrize("tag", ["v2.2.0", "v2.2.6", "v2.4.0", "v2.10.0", "v3.0.1"])
def test_full_release_lines_pass(tmp_path: Path, tag: str) -> None:
    result = run(tmp_path, tag)
    assert result.returncode == 0, result.stdout
    assert f"VERSION={tag[1:]}" in (tmp_path / "env").read_text()


@pytest.mark.parametrize("tag", ["v2.3.0", "v2.3.1", "v2.5.2", "v3.1.0"])
def test_odd_minors_are_pre_releases_the_app_never_runs(tmp_path: Path, tag: str) -> None:
    result = run(tmp_path, tag)
    assert result.returncode != 0
    assert "pre-release line (odd minor)" in result.stdout


def test_releases_before_2_2_are_refused(tmp_path: Path) -> None:
    assert run(tmp_path, "v2.0.0").returncode != 0


def open_pr(tmp_path: Path, api: str) -> tuple[subprocess.CompletedProcess[str], str]:
    """Run the end of the version step, from the PR's body on, with `api` in place of GitHub."""
    steps = yaml.safe_load(WORKFLOW.read_text())["jobs"]["version"]["steps"]
    script = next(step["run"] for step in steps if step.get("name") == "Open a PR raising the app to the release")
    ending = script[script.index("body=") :]
    summary = tmp_path / "summary"
    summary.touch()
    setup = f"version=2.4.1; branch=app/2.4.1; pulls=pulls; api() {{ cat > /dev/null; {api}; }}\n"
    result = subprocess.run(
        ["bash", "-e", "-c", setup + ending],
        env={"GITHUB_STEP_SUMMARY": str(summary), "PATH": os.environ["PATH"]},
        capture_output=True,
        text=True,
        check=False,
    )
    return result, summary.read_text()


def test_the_version_pr_is_left_for_the_operator_to_merge(tmp_path: Path) -> None:
    result, summary = open_pr(tmp_path, """echo '{"html_url": "https://example.test/pull/1"}'""")
    assert result.returncode == 0, result.stdout
    assert "https://example.test/pull/1 for the operator to merge" in summary
    assert "AutoMerge" not in WORKFLOW.read_text()


@pytest.mark.parametrize("api", ["return 22", "echo '{}'"])
def test_a_version_pr_that_does_not_open_fails_the_job(tmp_path: Path, api: str) -> None:
    result, _ = open_pr(tmp_path, api)
    assert result.returncode != 0
    assert "::error::Could not open the PR from app/2.4.1" in result.stdout
