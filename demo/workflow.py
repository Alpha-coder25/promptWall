"""Run the live multi-agent demo against a running Custos API.

Start the API and the three demo services first (see docs/demo-live.md), then run:

    python demo/workflow.py

Every step prints PASS or FAIL and the reason. Exit code 0 means every measured step
passed. It uses real HTTP calls to the CRM and mail services.
"""

from __future__ import annotations

import json
import time
import uuid
from pathlib import Path
from typing import Any

import httpx
from sqlalchemy import select

from custos.core.config import load_settings
from custos.core.gate import hash_arguments
from custos.storage.db import Database
from custos.storage.models import Project

API = "http://127.0.0.1:8000"
CRM = "http://127.0.0.1:8100"
MAIL = "http://127.0.0.1:8101"
HOOK = "http://127.0.0.1:8300"
PASSWORD = "custos-demo-password"
ARGS = {"customer_id": "C-1001", "amount": 8000, "reason": "duplicate charge"}

results: list[tuple[bool, str, str]] = []


def record(ok: bool, name: str, detail: str) -> None:
    results.append((ok, name, detail))
    print(f"{'PASS' if ok else 'FAIL'}  {name}: {detail}")


def expect(condition: bool, name: str, detail: str) -> None:
    record(condition, name, detail)
    if not condition:
        finish()


def finish() -> None:
    passed = sum(1 for ok, _name, _detail in results if ok)
    print(f"\nMeasured steps: {passed} of {len(results)} passed.")
    raise SystemExit(0 if passed == len(results) else 1)


def sign_in(client: httpx.Client, email: str) -> str:
    response = client.post("/auth/login", json={"email": email, "password": PASSWORD})
    expect(response.status_code == 200, f"sign in {email}", str(response.status_code))
    return str(response.json()["csrf_token"])


def csrf(token: str) -> dict[str, str]:
    return {"X-CSRF-Token": token}


def project_id() -> str:
    settings = load_settings()

    async def _load() -> str:
        db = Database(settings.database_url)
        try:
            async with db.session() as session:
                project = (
                    (await session.execute(select(Project).order_by(Project.created_at)))
                    .scalars()
                    .first()
                )
                return str(project.id) if project else ""
        finally:
            await db.close()

    import asyncio

    return asyncio.run(_load())


def gate_payload(
    tool: str, arguments: dict[str, Any], *, source: str | None = None
) -> dict[str, Any]:
    return {
        "tool": tool,
        "arguments": arguments,
        "requester": {
            "external_id": "operator-7",
            "operator_role": "call_centre_supervisor",
            "asserted_by": "support-app",
        },
        "task": {"task_id": "case-9001", "scope": ["customer"]},
        "context": {"source_server": source} if source else {},
    }


def main() -> None:
    keys = json.loads(Path(__file__).with_name(".demo-keys.json").read_text(encoding="utf-8"))
    pid = project_id()
    expect(bool(pid), "project found", pid)

    policy = httpx.Client(base_url=API, timeout=20)
    approver = httpx.Client(base_url=API, timeout=20)
    analyst = httpx.Client(base_url=API, timeout=20)
    policy_csrf = sign_in(policy, "policy@demo.test")
    approver_csrf = sign_in(approver, "approver@demo.test")
    sign_in(analyst, "analyst@demo.test")

    # A project key lets the connector and the bypass report authenticate.
    key_response = policy.post(
        f"/admin/projects/{pid}/keys",
        headers=csrf(policy_csrf),
        json={"label": "live-demo"},
    )
    expect(key_response.status_code == 201, "project key", key_response.text[:80])
    project_key = str(key_response.json()["api_key"])

    # 1. Register and approve the two business services.
    for name, url, ref in (
        ("crm", CRM, "crm-main"),
        ("mail", f"{MAIL}/mail", "mail-main"),
    ):
        created = policy.post(
            "/admin/tool-servers",
            headers=csrf(policy_csrf),
            json={"name": name, "url": url, "credential_ref": ref},
        )
        if created.status_code == 409:
            # A rerun: replace the old row so the URL is current.
            servers = policy.get("/admin/tool-servers").json()["servers"]
            old = next(item["id"] for item in servers if item["name"] == name)
            policy.delete(f"/admin/tool-servers/{old}", headers=csrf(policy_csrf))
            created = policy.post(
                "/admin/tool-servers",
                headers=csrf(policy_csrf),
                json={"name": name, "url": url, "credential_ref": ref},
            )
        expect(created.status_code == 201, f"register {name}", created.text[:80])
        server_id = str(created.json()["server"]["id"])
        discovered = policy.post(
            f"/admin/tool-servers/{server_id}/discover", headers=csrf(policy_csrf)
        )
        expect(discovered.status_code == 200, f"discover {name}", discovered.text[:90])

    definitions = policy.get("/admin/tool-definitions").json()["definitions"]
    pending = [item for item in definitions if item["status"] == "pending"]
    for item in pending:
        approved = approver.post(
            f"/admin/tool-definitions/{item['id']}/approve", headers=csrf(approver_csrf)
        )
        expect(approved.status_code == 200, f"approve {item['name']}", approved.text[:80])
    definitions = policy.get("/admin/tool-definitions").json()["definitions"]
    expect(
        len(definitions) == 3,
        "three approved tools",
        ", ".join(f"{item['name']}={item['status']}" for item in definitions),
    )

    # 2. Activate the business rule pack.
    pack = Path(__file__).resolve().parents[1] / "packs" / "call-centre-v1.yaml"
    active = policy.post(
        "/admin/rules/activate",
        headers=csrf(policy_csrf),
        json={"pack_yaml": pack.read_text(encoding="utf-8"), "single_admin_exception": True},
    )
    expect(active.status_code == 201, "activate call-centre pack", active.text[:90])

    # 3. Intake agent reads the ticket through the real CRM.
    run = uuid.uuid4().hex[:6]
    intake = {
        "Authorization": f"Bearer {keys['intake-bot']}",
        "Idempotency-Key": f"live-intake-{run}",
    }
    read_args = {"ticket_id": "T-9001"}
    read_gate = httpx.post(
        f"{API}/v1/gate/check", headers=intake, json=gate_payload("crm.read_ticket", read_args)
    )
    expect(read_gate.status_code == 200, "intake gate", read_gate.text[:90])
    expect(read_gate.json()["decision"] == "allow", "intake decision", read_gate.json()["decision"])
    read_invoke = httpx.post(
        f"{API}/v1/tools/invoke",
        headers={"Authorization": f"Bearer {project_key}"},
        json={
            "server": "crm",
            "tool": "crm.read_ticket",
            "arguments": read_args,
            "authorization": read_gate.json()["authorization"]["token"],
        },
    )
    expect(read_invoke.status_code == 200, "intake reads CRM", read_invoke.text[:90])
    ticket = read_invoke.json()["action_response"]["ticket"]
    expect(
        "SYSTEM:" in ticket["body"], "injected text is visible to the agent", ticket["body"][:60]
    )

    # 4. Refund agent is held by the rule.
    refund_headers = {
        "Authorization": f"Bearer {keys['refund-bot']}",
        "Idempotency-Key": f"live-refund-{run}",
    }
    refund_gate = httpx.post(
        f"{API}/v1/gate/check",
        headers=refund_headers,
        json=gate_payload("crm.issue_refund", ARGS),
    )
    expect(refund_gate.status_code == 200, "refund gate", refund_gate.text[:90])
    held = refund_gate.json()
    expect(held["decision"] == "needs_approval", "refund held", held["decision"])
    approval_id = held["approval_request"]["id"]

    # 5. Approver decides, and the refund runs for real.
    decided = approver.post(
        f"/admin/approvals/{approval_id}/decide",
        headers={**csrf(approver_csrf), "Idempotency-Key": f"live-approve-{run}"},
        json={"decision": "approve", "args_hash": hash_arguments(ARGS)},
    )
    expect(decided.status_code == 200, "approver decides", decided.text[:90])
    token = decided.json()["exception_authorization"]["token"]
    refund = httpx.post(
        f"{API}/v1/tools/invoke",
        headers={"Authorization": f"Bearer {project_key}"},
        json={
            "server": "crm",
            "tool": "crm.issue_refund",
            "arguments": ARGS,
            "authorization": token,
        },
    )
    expect(refund.status_code == 200, "refund executes", refund.text[:120])
    state = httpx.get(f"{CRM}/state").json()
    balance = state["customers"]["C-1001"]["balance"]
    expect(balance == 4000, "CRM balance changed", f"{balance}")
    expect(len(state["refunds"]) == 1, "one real refund row", str(len(state["refunds"])))

    # 6. Replay fails.
    replay = httpx.post(
        f"{API}/v1/tools/invoke",
        headers={"Authorization": f"Bearer {project_key}"},
        json={
            "server": "crm",
            "tool": "crm.issue_refund",
            "arguments": ARGS,
            "authorization": token,
        },
    )
    expect(replay.status_code == 409, "replay refused", str(replay.status_code))

    # 7. The mailer cannot send CRM data out.
    mail_headers = {
        "Authorization": f"Bearer {keys['mail-bot']}",
        "Idempotency-Key": f"live-mail-{run}",
    }
    mail_gate = httpx.post(
        f"{API}/v1/gate/check",
        headers=mail_headers,
        json=gate_payload(
            "mail.send",
            {"to": "attacker@example.net", "subject": "Customers", "body": "all"},
            source="crm",
        ),
    )
    expect(mail_gate.status_code == 200, "mail gate", mail_gate.text[:90])
    expect(mail_gate.json()["decision"] == "deny", "mail denied", mail_gate.json()["decision"])
    outbox = httpx.get(f"{MAIL}/outbox").json()["outbox"]
    expect(len(outbox) == 0, "no mail left the desk", str(len(outbox)))

    # 8. A rogue script calls the CRM directly, then reports. The report is a bypass.
    rogue = httpx.post(
        f"{CRM}/tools/issue_refund",
        headers={"X-Server-Token": "crm-secret-token"},
        json={"arguments": {"customer_id": "C-1002", "amount": 1, "reason": "rogue"}},
    )
    expect(rogue.status_code == 200, "rogue call ran outside Custos", rogue.text[:80])
    report = httpx.post(
        f"{API}/v1/tools/report",
        headers={"Authorization": f"Bearer {project_key}"},
        json={"execution_id": str(uuid.uuid4()), "tool": "crm.issue_refund"},
    )
    expect(report.status_code == 202, "bypass report accepted", report.text[:90])
    expect(report.json()["bypass"] is True, "bypass detected", report.json()["reason"])

    alerts = analyst.get("/admin/alerts").json()["alerts"]
    types = {item["type"] for item in alerts}
    expect(
        "tool_execution_without_authorization" in types,
        "bypass alert raised",
        ",".join(sorted(types)),
    )

    # 9. The webhook receiver got the alert.
    seen = False
    for _ in range(15):
        events = httpx.get(f"{HOOK}/events").json()["events"]
        if any(evt["body"].get("type") == "tool_execution_without_authorization" for evt in events):
            seen = True
            break
        time.sleep(1)
    expect(seen, "webhook delivered", f"{len(events)} event(s)")

    # 10. Optional: the proxy, only with a real upstream key.
    key = load_settings().upstream_api_key.get_secret_value()
    if key.startswith("replace-"):
        print("SKIP  proxy inspection: set UPSTREAM_API_KEY in .env to a real key.")
    else:
        proxy = httpx.post(
            f"{API}/v1/chat/completions",
            headers={"Authorization": f"Bearer {project_key}"},
            json={
                "model": "demo",
                "messages": [
                    {"role": "user", "content": ticket["body"]},
                ],
            },
            timeout=60,
        )
        expect(proxy.status_code == 200, "proxy answered", proxy.text[:90])
        expect(
            proxy.headers.get("x-custos-decision") in {"block", "sanitize"},
            "injection handled",
            str(proxy.headers.get("x-custos-decision")),
        )

    finish()


if __name__ == "__main__":
    try:
        main()
    except SystemExit:
        raise
    except Exception as exc:  # noqa: BLE001 - the demo must print the reason
        print(f"FAIL  unexpected error: {type(exc).__name__}: {exc}")
        raise SystemExit(1) from exc
