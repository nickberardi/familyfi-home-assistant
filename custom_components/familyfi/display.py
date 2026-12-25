"""What a group card says: its badge, its status line and its Blocked switch.

FamilyFi draws them (`GET /groups?include=status`, from API 2.2.0), so Home Assistant shows exactly
what the FamilyFi app shows. Blocked means what the card's badge means: the group is in the state its
Block button puts it in, so a group whose Block button default (say Streaming TV) blocks it is
Blocked, though it still has the internet. An older FamilyFi sends no status: the switch then follows
its access state, and Repairs asks for an update.
"""

from __future__ import annotations

from typing import Any


def card(group: dict[str, Any]) -> dict[str, Any] | None:
    """The card's status, as FamilyFi sent it."""
    return group.get("status")


def block_switch_on(group: dict[str, Any]) -> bool:
    """Whether the group's Blocked switch is on: exactly when its card's badge reads Blocked."""
    status = card(group)
    if status is not None:
        return bool(status.get("blocked"))
    return group.get("access") in ("paused", "blocked")


BADGES = ["blocked", "unblocked", "limited", "online"]


def badge(group: dict[str, Any]) -> str | None:
    """The card's badge: blocked, unblocked, limited or online; None for one a newer FamilyFi adds.

    Limited: a rule other than the Block button default blocks part of the group now. The Blocked
    switch stays off then, as it follows Blocked alone.
    """
    status = card(group)
    if status is not None:
        value = status.get("badge", "online")
        return value if value in BADGES else None
    return "blocked" if block_switch_on(group) else "online"


def status_line(group: dict[str, Any]) -> str | None:
    """The line under the card's name."""
    status = card(group)
    return status.get("line") if status else None


def block_calls(group: dict[str, Any]) -> dict[str, tuple[str, dict[str, Any]]]:
    """What turning the Blocked switch on sends, as FamilyFi says (`status.block`): `new` from 3.0, `old` on 2.x.

    It puts a Block button default lifted for the group back, or ends a break in its block, so the group
    reads Blocked again; otherwise, and on a FamilyFi that doesn't say, it blocks all internet.
    """
    group_path = f"/api/v1/groups/{group['id']}"
    block = (card(group) or {}).get("block") or {}
    if block.get("run") == "resume":
        return {"new": (f"{group_path}/resume", {"of": "unblock"}), "old": (f"{group_path}/unblock/end", {})}
    if block.get("run") == "resumeRule" and block.get("ruleId"):
        rule_id = block["ruleId"]
        return {"new": (f"{group_path}/resume", {"ruleId": rule_id}), "old": (f"{group_path}/rules/{rule_id}/resume", {})}
    return {"new": (f"{group_path}/block", {}), "old": (f"{group_path}/rules/internet/pause", {})}


def unblock(group: dict[str, Any]) -> dict[str, Any] | None:
    """What the card's Unblock button sends now on a 2.x FamilyFi, or None while it shows no Unblock.

    From 3.0 FamilyFi works that out itself when it is told the answer.
    """
    status = card(group)
    return status.get("unblock") if status else None


def rule_statuses(group: dict[str, Any]) -> list[dict[str, Any]]:
    """Each category, app or website rule covering the group, by its own name, and whether it blocks now; empty from an older FamilyFi."""
    status = card(group)
    return list(status.get("rules") or []) if status else []
