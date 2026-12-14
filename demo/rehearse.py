#!/usr/bin/env python
"""Walk the demo path end to end and print a pass or fail checklist.

Run it from the project root:

    .venv/Scripts/python.exe demo/rehearse.py

It uses a temporary SQLite database, seeded demo users and inert data. Exit code 0 means
every step passed. Exit code 1 means a step failed; the checklist says which one.
"""

from __future__ import annotations

import asyncio
import logging
import os
import sys
import tempfile
import uuid
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_POLICY = (ROOT / "configs" / "default_policy.yaml").read_text(encoding="utf-8")

os.environ.setdefault("DATABASE_URL", "sqlite+aiosqlite:///./_rehearse_placeholder.db")
os.environ.setdefault("UPSTREAM_BASE_URL", "https://upstream.test/v1")
os.environ.setdefault("UPSTREAM_API_KEY", "sk-test-placeholder")
os.environ.setdefault("ADMIN_TOKEN", "admin-token-for-rehearsal")

import httpx  # noqa: E402
from pydantic import SecretStr  # noqa: E402

from custos.core.authn import hash_password  # noqa: E402
from custos.core.config import Settings  # noqa: E402
from custos.core.gate import hash_arguments  # noqa: E402
from custos.detection.taxonomy import load_taxonomy, seed_taxonomy  # noqa: E402
from custos.main import create_app  # noqa: E402
from custos.providers.base import CircuitBreaker  # noqa: E402
from custos.providers.openai_compat import OpenAICompatProvider  # noqa: E402
from custos.storage.db import Database  # noqa: E402
from custos.storage.repositories import (  # noqa: E402
    create_admin_user,
    create_project,
)

DEMO_PASSWORD = "custos-demo-password"
ROLE_EMAILS = {
    "viewer": "viewer@demo.test",
    "analyst": "analyst@demo.test",
    "approver": "approver@demo.test",
    "policy_admin": "policy-admin@demo.test",
}

GRANT = {"tool": "crm.refund", "action": "execute", "data_scope": ["customer"]}


def _gate_body(*, untrusted: bool) -> dict[str, Any]:
    return {
        "tool": "crm.refund",
        "arguments": {"amount": 4200},
        "requester": {
            "external_id": "operator-7",
            "operator_role": "call_centre_supervisor",
            "asserted_by": "support-app",
        },
        "task": {"task_id": "task-1", "scope": ["customer"]},
        "context": {"data_scope": [], "untrusted_content": untrusted},
    }


class Checklist:
    def __init__(self) -> None:
        self.failures = 0

    def check(self, name: str, passed: bool, detail: str = "") -> None:
        mark = "ok  " if passed else "FAIL"
        suffix = f"  ({detail})" if detail else ""
        print(f"[{mark}] {name}{suffix}")
        if not passed:
            self.failures += 1


async def _sign_in(transport: httpx.ASGITransport, role: str) -> httpx.AsyncClient:
    http = httpx.AsyncClient(transport=transport, base_url="http://gateway.test")
    response = await http.post(
        "/auth/login", json={"email": ROLE_EMAILS[role], "password": DEMO_PASSWORD}
    )
    response.raise_for_status()
    http.headers["X-CSRF-Token"] = response.json()["csrf_token"]
    return http


async def _gate(
    client: httpx.AsyncClient,
    key: str,
    *,
    untrusted: bool = False,
    idempotency_key: str,
) -> httpx.Response:
    return await client.post(
        "/v1/gate/check",
        headers={"Authorization": f"Bearer {key}", "Idempotency-Key": idempotency_key},
        json=_gate_body(untrusted=untrusted),
    )


async def _run(checklist: Checklist) -> None:
    with tempfile.TemporaryDirectory(prefix="custos-rehearsal-") as folder:
        database_url = f"sqlite+aiosqlite:///{(Path(folder) / 'rehearsal.db').as_posix()}"
        settings = Settings(
            database_url=database_url,
            upstream_base_url="https://upstream.test/v1",
            upstream_api_key=SecretStr("sk-test-upstream-secret"),
            admin_token=SecretStr("admin-token-for-rehearsal"),
            log_level="CRITICAL",
            env="dev",
            config_dir=ROOT / "configs",
            auto_create_schema=False,
        )
        application = create_app(settings)
        db = Database(settings.database_url)
        await db.create_schema()
        application.state.settings = settings
        application.state.db = db
        application.state.provider = OpenAICompatProvider(
            base_url=settings.upstream_base_url,
            api_key=settings.upstream_api_key.get_secret_value(),
            breaker=CircuitBreaker(5, 30.0),
        )
        transport = httpx.ASGITransport(app=application)

        try:
            async with db.session() as session:
                await seed_taxonomy(session, load_taxonomy(settings.taxonomy_path))
                project, project_key, _policy = await create_project(
                    session,
                    name="rehearsal",
                    mode="balanced",
                    fail_mode="closed",
                    pinned_system_prompt_hash=None,
                    store_raw_text=False,
                    retention_days=30,
                    policy_yaml=DEFAULT_POLICY,
                )
                for role, email in ROLE_EMAILS.items():
                    await create_admin_user(
                        session,
                        project_id=project.id,
                        email=email,
                        password_hash=hash_password(DEMO_PASSWORD),
                        role=role,
                    )

            async with httpx.AsyncClient(
                transport=transport, base_url="http://gateway.test"
            ) as plain:
                health = await plain.get("/healthz")
                checklist.check("Health endpoint", health.status_code == 200)

                policy = await _sign_in(transport, "policy_admin")
                try:
                    created = await policy.post(
                        "/admin/agents",
                        json={
                            "name": "rehearsal-bot",
                            "owner": "Customer Operations",
                            "environment": "production",
                        },
                    )
                    checklist.check(
                        "Create an agent", created.status_code == 201, str(created.status_code)
                    )
                    agent_id = created.json()["agent"]["id"]
                    agent_key = created.json()["api_key"]

                    granted = await policy.put(
                        f"/admin/agents/{agent_id}/permissions",
                        json={"permissions": [GRANT]},
                    )
                    checklist.check(
                        "Grant crm.refund", granted.status_code == 200, str(granted.status_code)
                    )
                finally:
                    await policy.aclose()

                allowed = await _gate(plain, agent_key, idempotency_key="rehearsal-allow")
                allowed_body = allowed.json()
                checklist.check(
                    "Allowed call returns an authorization",
                    allowed.status_code == 200
                    and allowed_body["decision"] == "allow"
                    and allowed_body["authorization"] is not None,
                )

                consume = await plain.post(
                    "/v1/tools/consume",
                    headers={"Authorization": f"Bearer {project_key}"},
                    json={
                        "authorization": allowed_body["authorization"]["token"],
                        "tool": "crm.refund",
                        "arguments_hash": hash_arguments({"amount": 4200}),
                    },
                )
                checklist.check(
                    "Consume the authorization", consume.status_code == 200, consume.text[:80]
                )
                replay = await plain.post(
                    "/v1/tools/consume",
                    headers={"Authorization": f"Bearer {project_key}"},
                    json={
                        "authorization": allowed_body["authorization"]["token"],
                        "tool": "crm.refund",
                        "arguments_hash": hash_arguments({"amount": 4200}),
                    },
                )
                checklist.check("Refuse the replay", replay.status_code == 409)

                held = await _gate(
                    plain, agent_key, untrusted=True, idempotency_key="rehearsal-held"
                )
                held_body = held.json()
                checklist.check(
                    "Hold a sensitive call after untrusted content",
                    held_body["decision"] == "needs_approval"
                    and held_body["approval_request"] is not None,
                    held_body["decision"],
                )
                approval_id = held_body["approval_request"]["id"]

                approver = await _sign_in(transport, "approver")
                try:
                    decided = await approver.post(
                        f"/admin/approvals/{approval_id}/decide",
                        headers={"Idempotency-Key": "rehearsal-decide"},
                        json={
                            "decision": "approve",
                            "args_hash": hash_arguments({"amount": 4200}),
                            "comment": "Rehearsal approval.",
                        },
                    )
                    checklist.check(
                        "Approver decides the request",
                        decided.status_code == 200,
                        decided.text[:80],
                    )
                    exception = decided.json()["exception_authorization"]

                    exception_consume = await plain.post(
                        "/v1/tools/consume",
                        headers={"Authorization": f"Bearer {project_key}"},
                        json={
                            "authorization": exception["token"],
                            "tool": "crm.refund",
                            "arguments_hash": hash_arguments({"amount": 4200}),
                        },
                    )
                    checklist.check(
                        "Consume the exception once", exception_consume.status_code == 200
                    )

                    quarantined = await approver.post(
                        f"/admin/agents/{agent_id}/quarantine",
                        json={"reason": "Rehearsal quarantine."},
                        headers={"Idempotency-Key": f"rehearsal-q-{uuid.uuid4()}"},
                    )
                    checklist.check(
                        "Quarantine the agent",
                        quarantined.status_code == 200,
                        quarantined.text[:80],
                    )
                finally:
                    await approver.aclose()

                refused = await _gate(plain, agent_key, idempotency_key="rehearsal-refused")
                checklist.check("Refuse a quarantined agent key", refused.status_code == 401)

                approver = await _sign_in(transport, "approver")
                try:
                    released = await approver.post(
                        f"/admin/agents/{agent_id}/release",
                        json={"reason": "Rehearsal release."},
                        headers={"Idempotency-Key": f"rehearsal-r-{uuid.uuid4()}"},
                    )
                    checklist.check(
                        "Release the agent", released.status_code == 200, released.text[:80]
                    )
                finally:
                    await approver.aclose()

                allowed_again = await _gate(
                    plain, agent_key, idempotency_key="rehearsal-allow-again"
                )
                checklist.check(
                    "Allow the agent again", allowed_again.json().get("decision") == "allow"
                )

                viewer = await _sign_in(transport, "viewer")
                try:
                    alerts = await viewer.get("/admin/alerts")
                    checklist.check(
                        "List the alerts",
                        alerts.status_code == 200 and len(alerts.json()["alerts"]) >= 2,
                    )
                    first_alert = alerts.json()["alerts"][0]["id"]
                finally:
                    await viewer.aclose()

                analyst = await _sign_in(transport, "analyst")
                try:
                    acknowledged = await analyst.post(f"/admin/alerts/{first_alert}/acknowledge")
                    checklist.check(
                        "Acknowledge an alert",
                        acknowledged.status_code == 200
                        and acknowledged.json()["alert"]["status"] == "acknowledged",
                    )
                finally:
                    await analyst.aclose()
        finally:
            await application.state.provider.aclose()
            await db.close()


def main() -> int:
    logging.getLogger("httpx").setLevel(logging.WARNING)
    print("Custos demo rehearsal")
    print("Counts are for this run only, not a protection rate.")
    print()
    checklist = Checklist()
    asyncio.run(_run(checklist))
    print()
    if checklist.failures:
        print(f"Rehearsal failed: {checklist.failures} step(s) did not pass.")
        return 1
    print("Rehearsal passed: every step completed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
