"""The frozen OpenAPI contract must not drift from the built application.

Day 1 freezes `docs/openapi.yaml`. Built operations are checked against the real route
table, so an endpoint added or renamed in code without a contract change fails here.
Proposed operations are checked for structural completeness only.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import pytest
import yaml

from custos.main import create_app

REPO_ROOT = Path(__file__).resolve().parents[2]
CONTRACT_PATH = REPO_ROOT / "docs" / "openapi.yaml"

HTTP_METHODS = {"get", "post", "put", "patch", "delete"}
FRAMEWORK_PATHS = {"/openapi.json", "/docs", "/docs/oauth2-redirect", "/redoc"}
CONTRACT_STATUSES = {"proposed", "built", "extend"}


@pytest.fixture(scope="module")
def contract() -> dict[str, Any]:
    loaded = yaml.safe_load(CONTRACT_PATH.read_text(encoding="utf-8"))
    assert isinstance(loaded, dict)
    return loaded


def _operations(contract: dict[str, Any]) -> list[tuple[str, str, dict[str, Any]]]:
    operations: list[tuple[str, str, dict[str, Any]]] = []
    for path, item in contract["paths"].items():
        for method, operation in item.items():
            if method in HTTP_METHODS:
                operations.append((path, method, operation))
    return operations


def _normalize(path: str) -> str:
    return re.sub(r"\{[^}]+\}", "{}", path.rstrip("/") or "/")


def _collect_refs(node: Any) -> list[str]:
    refs: list[str] = []
    if isinstance(node, dict):
        for key, value in node.items():
            if key == "$ref" and isinstance(value, str):
                refs.append(value)
            else:
                refs.extend(_collect_refs(value))
    elif isinstance(node, list):
        for item in node:
            refs.extend(_collect_refs(item))
    return refs


def _resolve(contract: dict[str, Any], ref: str) -> Any:
    assert ref.startswith("#/"), f"only local refs are allowed, found {ref}"
    node: Any = contract
    for part in ref[2:].split("/"):
        node = node[part]
    return node


def test_every_ref_resolves(contract: dict[str, Any]) -> None:
    for ref in _collect_refs(contract):
        assert _resolve(contract, ref) is not None


def test_operations_are_documented(contract: dict[str, Any]) -> None:
    operation_ids: list[str] = []
    for path, method, operation in _operations(contract):
        label = f"{method.upper()} {path}"
        assert operation.get("operationId"), f"{label} has no operationId"
        operation_ids.append(operation["operationId"])

        status = operation.get("x-custos-status")
        assert status in CONTRACT_STATUSES, f"{label} has an unknown status {status!r}"
        assert "x-custos-role" in operation, f"{label} has no x-custos-role"

        responses = operation.get("responses", {})
        assert any(code.startswith("2") for code in responses), f"{label} has no success"

        path_parameters = set(re.findall(r"\{([^}]+)\}", path))
        declared = {
            parameter["name"]
            for parameter in operation.get("parameters", [])
            if parameter.get("in") == "path"
        }
        declared |= {
            _resolve(contract, parameter["$ref"])["name"]
            for parameter in operation.get("parameters", [])
            if "$ref" in parameter
            and _resolve(contract, parameter["$ref"]).get("in") == "path"
        }
        assert path_parameters <= declared, f"{label} does not declare {path_parameters - declared}"

    duplicates = {item for item in operation_ids if operation_ids.count(item) > 1}
    assert not duplicates, f"duplicate operationIds: {sorted(duplicates)}"


def test_built_operations_match_the_application(contract: dict[str, Any]) -> None:
    app = create_app()
    runtime = {
        (_normalize(getattr(route, "path", "")), method.lower())
        for route in app.routes
        if getattr(route, "path", "").startswith("/")
        and getattr(route, "path", "") not in FRAMEWORK_PATHS
        for method in getattr(route, "methods", set())
        if method.lower() in HTTP_METHODS
    }
    documented = {
        (_normalize(path), method)
        for path, method, operation in _operations(contract)
        # `extend` is a built operation that gains fields, so it exists in the app.
        if operation["x-custos-status"] in {"built", "extend"}
    }
    assert documented == runtime, (
        "docs/openapi.yaml and the application disagree. "
        f"Only in contract: {sorted(documented - runtime)}. "
        f"Only in app: {sorted(runtime - documented)}."
    )
