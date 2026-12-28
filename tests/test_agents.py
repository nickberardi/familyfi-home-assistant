"""The agent setup AGENTS.md describes: one reviewer for Claude and Codex, and the agent guard hook.

Claude reads the reviewer from `.claude/agents/reviewer.md` and Codex from
`.codex/agents/reviewer.toml`; the two must give the same instructions, or one tool's review quietly
checks less. `scripts/agent-guard.py` (a copy of familyfi's) blocks merges, turning on
auto-merge, pushes to `main` and plain force-pushes, and lets an agent's own branch and tags through.
"""

from __future__ import annotations

import json
from pathlib import Path
import re
import subprocess
import sys

import pytest

ROOT = Path(__file__).resolve().parents[1]
GUARD = ROOT / "scripts" / "agent-guard.py"


def test_claude_and_codex_get_the_same_reviewer() -> None:
    claude = (ROOT / ".claude/agents/reviewer.md").read_text()
    frontmatter, body = re.match(r"^---\n(.*?)\n---\n(.*)$", claude, re.S).groups()
    codex = (ROOT / ".codex/agents/reviewer.toml").read_text()
    instructions = re.search(r'^developer_instructions = """\n(.*?)"""$', codex, re.S | re.M).group(1)
    for key in ("name", "description"):
        claude_value = re.search(rf"^{key}: (.*)$", frontmatter, re.M).group(1)
        assert re.search(rf'^{key} = "(.*)"$', codex, re.M).group(1) == claude_value
    assert instructions.strip() == body.strip()
    assert "Never edit" in body
    assert re.search(r"^tools: Read, Grep, Glob, Bash$", frontmatter, re.M)


def run_guard(tool: str, command: str) -> int:
    event = json.dumps({"tool_name": tool, "tool_input": {"command": command}, "cwd": str(ROOT)})
    return subprocess.run([sys.executable, "-I", str(GUARD)], input=event, text=True, capture_output=True).returncode


@pytest.mark.parametrize(
    "command",
    [
        "git push origin main",
        "git push origin HEAD:main",
        "git push --force origin claude/x",
        "gh pr merge 3 --rebase",
        "gh api -X PUT repos/nickberardi/familyfi-home-assistant/pulls/3/merge",
        "git status\ngit push origin main",
        "git status\ngh pr merge 3 --rebase",
        "git push \\\n  origin main",
        "git push --repo=origin HEAD:main",
        "gh -R nickberardi/familyfi-home-assistant pr merge 3 --rebase",
        "git push origin --branches",
        "git commit -F - <<'EOF' && git push origin main\nA commit message\nEOF",
        'bash -c "git push origin main"',
        "timeout 60 git push origin main",
        "gh api graphql -f query='mutation { mergePullRequest(input: {}) { clientMutationId } }'",
        "gh pr merge 3 --auto --rebase",
        "gh api -X PUT repos/nickberardi/familyfi-home-assistant/pulls/3/ccr/auto_merge -f merge_method=rebase",
        "gh -R nickberardi/familyfi-home-assistant pr merge 3 --auto --rebase",
        "gh pr -R nickberardi/familyfi-home-assistant merge 3 --auto",
        "for n in 1 2; do gh pr merge $n --auto; done",
        "until gh pr merge 3; do sleep 5; done",
        "bash -lc 'gh pr merge 3'",
        "gh pr edit 3 --add-label rules_approved",
        "gh api repos/nickberardi/familyfi-home-assistant/issues/3/labels -f 'labels[]=rules_approved'",
    ],
)
def test_guard_blocks(command: str) -> None:
    assert run_guard("Bash", command) == 2


@pytest.mark.parametrize(
    "command",
    [
        "git push -u origin claude/x",
        "git push --force-with-lease origin claude/x",
        "ruff check",
        "git status\ngit push -u origin claude/x",
        "git push origin --tags",
        "git commit -F - <<'EOF'\nguard: git push origin main\nEOF",
        "gh pr edit 3 --add-label bug",
    ],
)
def test_guard_allows(command: str) -> None:
    assert run_guard("Bash", command) == 0


@pytest.mark.parametrize(("enabled", "status"), [(True, 2), (False, 0)])
def test_guard_lets_a_tool_only_turn_auto_merge_off(enabled: bool, status: int) -> None:
    event = json.dumps({"tool_name": "mcp__ccd_pr__set_auto_merge", "tool_input": {"enabled": enabled}, "cwd": str(ROOT)})
    result = subprocess.run([sys.executable, "-I", str(GUARD)], input=event, text=True, capture_output=True)
    assert result.returncode == status


def test_guard_blocks_a_github_merge_tool_and_runs_from_both_tools() -> None:
    assert run_guard("mcp__github__merge_pull_request", "") == 2
    claude = json.loads((ROOT / ".claude/settings.json").read_text())
    assert claude["hooks"]["PreToolUse"][0]["hooks"][0]["onFailure"] == "block"
    for settings in (ROOT / ".claude/settings.json", ROOT / ".codex/hooks.json"):
        assert "scripts/agent-guard.py" in settings.read_text()
        assert "auto_merge" in settings.read_text()


def test_locked_files_check_runs_from_main() -> None:
    """The check that holds the agent rules must not be one a pull request can edit for itself."""
    workflow = (ROOT / ".github/workflows/locked-files.yml").read_text()
    assert "\n  pull_request_target:\n" in workflow
    assert "ref:" not in workflow
    assert (ROOT / ".github/locked-files.mjs").exists()
