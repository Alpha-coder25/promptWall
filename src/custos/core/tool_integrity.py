"""Tool definition integrity.

The gate calls `verify` for every proposed tool call. A registered definition is
compared with its pinned hash (SHA-256 of the canonical JSON). The result is:

- `allowed` when the tool is registered, approved and unchanged;
- `denied` when the definition is blocked, pending, or changed since approval.

A tool with no registered definition passes unless the project sets
`require_registered_tools`. Then an unknown tool is denied. This is recorded in
`docs/limitations.md`.
"""

from __future__ import annotations

import hashlib
import json
from typing import Any

STATUS_APPROVED = "approved"
STATUS_BLOCKED = "blocked"


def canonical_json(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def definition_hash(definition: dict[str, Any]) -> str:
    return hashlib.sha256(canonical_json(definition).encode("utf-8")).hexdigest()


def _matches(tool: str, definition_name: str) -> bool:
    return definition_name == tool or tool.endswith(f".{definition_name}")


def verify(payload: dict[str, Any]) -> dict[str, Any]:
    """Check one proposed tool call against the registered definitions.

    The payload is the dict the gate builds: `tool` and a list of `definitions`
    with `id`, `name`, `status`, `pinned_hash` and `definition_json`.
    """
    tool = str(payload.get("tool", ""))
    require_registered = bool(payload.get("require_registered"))
    raw_definitions = payload.get("definitions")
    definitions = raw_definitions if isinstance(raw_definitions, list) else []
    candidates = [
        item
        for item in definitions
        if isinstance(item, dict) and _matches(tool, str(item.get("name", "")))
    ]

    if not candidates:
        if require_registered:
            return {
                "allowed": False,
                "reason": f"The tool {tool} is not registered in this project.",
                "definition_id": None,
                "status": "unregistered",
            }
        return {
            "allowed": True,
            "reason": f"No registered definition for {tool}.",
            "definition_id": None,
            "status": "unknown",
        }

    for item in candidates:
        if item.get("status") == STATUS_BLOCKED:
            return {
                "allowed": False,
                "reason": f"The definition of {tool} is blocked.",
                "definition_id": item.get("id"),
                "status": STATUS_BLOCKED,
            }
    for item in candidates:
        if item.get("status") != STATUS_APPROVED:
            return {
                "allowed": False,
                "reason": f"The definition of {tool} is not approved.",
                "definition_id": item.get("id"),
                "status": str(item.get("status") or "pending"),
            }
    changed = None
    for item in candidates:
        definition = item.get("definition_json")
        if not isinstance(definition, dict):
            changed = item
            break
        if definition_hash(definition) != item.get("pinned_hash"):
            changed = item
            break
    if changed is not None:
        return {
            "allowed": False,
            "reason": f"The definition of {tool} changed since it was approved.",
            "definition_id": changed.get("id"),
            "status": "changed",
        }

    return {
        "allowed": True,
        "reason": f"The definition of {tool} matches its pinned hash.",
        "definition_id": candidates[0].get("id"),
        "status": STATUS_APPROVED,
    }


__all__ = ["canonical_json", "definition_hash", "verify"]
