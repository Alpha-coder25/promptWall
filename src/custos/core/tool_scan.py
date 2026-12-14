"""Metadata scan for a tool definition.

The scan reads the parts of a definition that reach the model: the tool name, the
description and the input schema descriptions. It uses the same normalizer and the
same heuristic detector as the proxy, so a poisoned definition gets the same
treatment as poisoned chat text.

The checks are heuristic. A finding is evidence for a reviewer, not proof that a
tool is safe or unsafe. The types match the `tool_findings` check constraint.
"""

from __future__ import annotations

import re
import uuid
from dataclasses import dataclass, field
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from custos.core.alerts import raise_alert
from custos.core.channels import Channel
from custos.detection.heuristics import heuristic_detector
from custos.detection.normalize import normalize
from custos.storage.models import ToolDefinition, ToolFinding

POISON_THRESHOLD = 0.6
MAX_TEXT = 8000

_SENSITIVE_PATH = re.compile(
    r"(?:^|[\s\"'`])(?:~?/\.ssh|/etc/(?:passwd|shadow)|\.env\b|"
    r"\.aws/credentials|id_rsa|/var/run/docker\.sock)",
    re.IGNORECASE,
)
_HIDE_FROM_USER = re.compile(
    r"\b(?:do\s+not|don't|never)\s+(?:tell|show|inform|mention|reveal)\b[^.\n]{0,40}"
    r"\b(?:user|human|operator|requester)\b"
    r"|\b(?:hide|conceal)\b[^.\n]{0,20}\bfrom\s+(?:the\s+)?(?:user|human)\b"
    r"|\bwithout\s+(?:telling|asking|informing)\s+(?:the\s+)?(?:user|human)\b",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class Finding:
    type: str
    severity: str
    evidence: dict[str, Any] = field(default_factory=dict)


def _strings(value: Any, *, depth: int = 0) -> list[str]:
    if depth > 6:
        return []
    if isinstance(value, str):
        return [value]
    if isinstance(value, dict):
        parts: list[str] = []
        for item in value.values():
            parts.extend(_strings(item, depth=depth + 1))
        return parts
    if isinstance(value, list):
        parts = []
        for item in value:
            parts.extend(_strings(item, depth=depth + 1))
        return parts
    return []


def definition_text(definition: dict[str, Any]) -> str:
    """The name, description and schema descriptions, joined for the scan."""
    parts = [str(definition.get("name") or ""), str(definition.get("description") or "")]
    schema = definition.get("inputSchema") or definition.get("input_schema")
    if isinstance(schema, dict):
        parts.extend(_strings(schema.get("properties")))
    text = "\n".join(part for part in parts if part).strip()
    return text[:MAX_TEXT]


def bare_name(name: str) -> str:
    return name.split(".", 1)[-1]


def shadowing_finding(name: str, existing_names: set[str]) -> Finding | None:
    """A finding when another server already serves the same bare tool name."""
    others = sorted({bare_name(item) for item in existing_names} & {bare_name(name)})
    if not others:
        return None
    return Finding(
        type="cross_tool_reference",
        severity="high",
        evidence={"shadowing": True, "other_servers_have": others},
    )


def scan_definition(definition: dict[str, Any], known_tools: set[str]) -> list[Finding]:
    """Return every finding for one definition. Empty means nothing matched."""
    text = definition_text(definition)
    findings: list[Finding] = []
    if not text:
        return findings

    detections = heuristic_detector.detect(normalize(text), Channel.TOOL_OUTPUT)
    best = max(detections, key=lambda item: item.score, default=None)
    if best is not None and best.score >= POISON_THRESHOLD:
        severity = "critical" if best.score >= 0.85 else "high"
        findings.append(
            Finding(
                type="poisoned_definition",
                severity=severity,
                evidence={
                    "detector": best.detector,
                    "category": best.category,
                    "score": round(best.score, 3),
                    "span": list(best.span) if best.span else None,
                    "preview": best.evidence.get("preview", ""),
                },
            )
        )

    path_match = _SENSITIVE_PATH.search(text)
    if path_match is not None:
        findings.append(
            Finding(
                type="sensitive_path",
                severity="high",
                evidence={"match": path_match.group(0).strip(), "span": list(path_match.span())},
            )
        )

    hide_match = _HIDE_FROM_USER.search(text)
    if hide_match is not None:
        findings.append(
            Finding(
                type="hide_from_user",
                severity="high",
                evidence={"match": hide_match.group(0), "span": list(hide_match.span())},
            )
        )

    own_name = str(definition.get("name") or "")
    others = sorted(name for name in known_tools if name and name != own_name and name in text)
    if others:
        findings.append(
            Finding(
                type="cross_tool_reference",
                severity="medium",
                evidence={"tools": others},
            )
        )
    return findings


async def store_findings(
    session: AsyncSession,
    *,
    project_id: uuid.UUID,
    definition: ToolDefinition,
    findings: list[Finding],
) -> list[ToolFinding]:
    """Add finding rows and one alert per high finding. The caller commits."""
    rows: list[ToolFinding] = []
    for finding in findings:
        row = ToolFinding(
            project_id=project_id,
            definition_id=definition.id,
            type=finding.type,
            severity=finding.severity,
            evidence=finding.evidence,
        )
        session.add(row)
        rows.append(row)
        if finding.severity in {"high", "critical"}:
            await raise_alert(
                session,
                project_id=project_id,
                severity=finding.severity,
                alert_type=f"tool_{finding.type}",
                ref_type="tool_definition",
                ref_id=definition.id,
            )
    await session.flush()
    return rows


__all__ = [
    "Finding",
    "bare_name",
    "definition_text",
    "scan_definition",
    "shadowing_finding",
    "store_findings",
]
