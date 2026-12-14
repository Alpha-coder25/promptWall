"""Step 8 of the enforcement order: untrusted content and sensitive tools.

When untrusted content entered the turn, a sensitive tool needs a human approval. A
read-only tool may still run. The calling application sets
`context.untrusted_content`; the proxy will set it for the gate once the request
link lands (Day 12 scope: the rule itself).

A tool is sensitive when the matching grant allows `write` or `execute`. A grant may
name the exact tool (`crm.refund`) or a `server.*` prefix (`crm.*`).
"""

from __future__ import annotations

from collections.abc import Iterable

SENSITIVE_ACTIONS = frozenset({"write", "execute"})
UNTRUSTED_CONTENT_REASON = "Untrusted content entered this turn; a sensitive tool needs approval."


def _grant_matches(tool: str, granted_tool: str) -> bool:
    if granted_tool == tool:
        return True
    if granted_tool.endswith(".*"):
        return tool.startswith(granted_tool[:-1])
    return False


def is_sensitive_tool(tool: str, grants: Iterable[tuple[str, str]]) -> bool:
    """True when an active grant for this tool allows write or execute.

    `grants` holds `(tool_name, action)` pairs.
    """
    return any(
        _grant_matches(tool, granted_tool) and action in SENSITIVE_ACTIONS
        for granted_tool, action in grants
    )


def requires_approval(
    untrusted_content: bool, tool: str, grants: Iterable[tuple[str, str]]
) -> bool:
    """Step 8: untrusted content plus a sensitive tool means a human decides."""
    return untrusted_content and is_sensitive_tool(tool, grants)
