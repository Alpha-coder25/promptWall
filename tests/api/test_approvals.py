"""Day 7 approvals: a held call creates a pending request, and an approval issues a
time-limited single-use exception authorization.

The gate's rule engine is a stub that allows, so these tests replace
`custos.core.gate.evaluate_rules` with a rule that requires approval.
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta
from typing import Any, cast

import httpx
import pytest
from sqlalchemy import select

from custos.core.authn import hash_password
from custos.core.gate import RULE_REQUIRE_APPROVAL, RuleEvaluation, hash_arguments
from custos.storage.models import Approval
from custos.storage.repositories import (
    create_admin_user,
    create_agent,
    replace_agent_permissions,
)
from tests.conftest import DEMO_PASSWORD, ROLE_EMAILS, Tenant

REFUND_GRANT: dict[str, Any] = {
    "tool_name": "crm.refund",
    "action": "execute",
    "data_scope": ["customer"],
}


@pytest.fixture
def held_rules(monkeypatch: pytest.MonkeyPatch) -> None:
    """Every rule evaluation holds the call for approval."""
    monkeypatch.setattr(
        "custos.core.gate.evaluate_rules",
        lambda payload: RuleEvaluation(
            outcome=RULE_REQUIRE_APPROVAL,
            reason="A refund above the limit needs approval.",
            matched_rule_ids=("rule-refund-limit",),
        ),
    )


def _payload(arguments: dict[str, Any] | None = None) -> dict[str, Any]:
    return {
        "tool": "crm.refund",
        "arguments": arguments if arguments is not None else {"amount": 4200},
        "requester": {
            "external_id": "operator-7",
            "operator_role": "call_centre_supervisor",
            "asserted_by": "support-app",
        },
        "task": {"task_id": "task-1", "scope": ["customer"]},
    }


async def _agent_key(app: object, tenant: Tenant) -> str:
    db = app.state.db  # type: ignore[attr-defined]
    async with db.session() as session:
        agent, raw_key = await create_agent(
            session,
            project_id=tenant.project.id,
            name="refund-bot",
            owner="Customer Operations",
            environment="production",
        )
        await replace_agent_permissions(
            session,
            project_id=tenant.project.id,
            agent_id=agent.id,
            permissions=[REFUND_GRANT],
            created_by=None,
        )
    return raw_key


async def _held_call(
    client: httpx.AsyncClient,
    key: str,
    *,
    arguments: dict[str, Any] | None = None,
    idempotency_key: str = "held-1",
) -> dict[str, Any]:
    response = await client.post(
        "/v1/gate/check",
        headers={"Authorization": f"Bearer {key}", "Idempotency-Key": idempotency_key},
        json=_payload(arguments),
    )
    assert response.status_code == 200, response.text
    return cast(dict[str, Any], response.json())


async def _login(app: object, role: str) -> httpx.AsyncClient:
    transport = httpx.ASGITransport(app=app)  # type: ignore[arg-type]
    http = httpx.AsyncClient(transport=transport, base_url="http://gateway.test")
    response = await http.post(
        "/auth/login", json={"email": ROLE_EMAILS[role], "password": DEMO_PASSWORD}
    )
    assert response.status_code == 200, response.text
    http.headers["X-CSRF-Token"] = response.json()["csrf_token"]
    return http


def _decide(
    http: httpx.AsyncClient,
    approval_id: str,
    *,
    args_hash: str,
    decision: str = "approve",
    idempotency_key: str = "decide-1",
    comment: str | None = None,
) -> Any:
    body: dict[str, Any] = {"decision": decision, "args_hash": args_hash}
    if comment is not None:
        body["comment"] = comment
    return http.post(
        f"/admin/approvals/{approval_id}/decide",
        headers={"Idempotency-Key": idempotency_key},
        json=body,
    )


async def test_held_call_creates_a_pending_approval(
    client: httpx.AsyncClient, tenant: Tenant, app: object, held_rules: None
) -> None:
    key = await _agent_key(app, tenant)

    body = await _held_call(client, key)
    assert body["decision"] == "needs_approval"
    assert body["authorization"] is None
    request = body["approval_request"]
    assert request is not None
    assert request["status"] == "pending"
    assert request["expires_at"]
    uuid.UUID(request["id"])

    db = app.state.db  # type: ignore[attr-defined]
    async with db.session() as session:
        approval = (await session.execute(select(Approval))).scalar_one()
    assert approval.status == "pending"
    assert approval.args_hash == hash_arguments({"amount": 4200})
    assert str(approval.tool_call_id) == body["tool_call_id"]


async def test_repeat_of_the_gate_key_returns_the_same_approval(
    client: httpx.AsyncClient, tenant: Tenant, app: object, held_rules: None
) -> None:
    key = await _agent_key(app, tenant)

    first = await _held_call(client, key, idempotency_key="repeat-held")
    second = await _held_call(client, key, idempotency_key="repeat-held")
    assert second["approval_request"]["id"] == first["approval_request"]["id"]

    db = app.state.db  # type: ignore[attr-defined]
    async with db.session() as session:
        approvals = list((await session.execute(select(Approval))).scalars().all())
    assert len(approvals) == 1


async def test_a_viewer_lists_the_pending_approval(
    client: httpx.AsyncClient,
    tenant: Tenant,
    app: object,
    role_users: dict[str, str],
    held_rules: None,
) -> None:
    key = await _agent_key(app, tenant)
    body = await _held_call(client, key)

    viewer = await _login(app, "viewer")
    try:
        response = await viewer.get("/admin/approvals", params={"status": "pending"})
    finally:
        await viewer.aclose()
    assert response.status_code == 200, response.text
    approvals = response.json()["approvals"]
    assert [item["id"] for item in approvals] == [body["approval_request"]["id"]]
    assert approvals[0]["tool_name"] == "crm.refund"
    assert approvals[0]["arguments"] == {"amount": 4200}
    assert approvals[0]["decided_at"] is None


async def test_approving_issues_a_single_use_exception(
    client: httpx.AsyncClient,
    tenant: Tenant,
    app: object,
    role_users: dict[str, str],
    held_rules: None,
) -> None:
    key = await _agent_key(app, tenant)
    surface = {"amount": 4200}
    body = await _held_call(client, key, arguments=surface)
    approval_id = body["approval_request"]["id"]

    approver = await _login(app, "approver")
    try:
        response = await _decide(
            approver,
            approval_id,
            args_hash=hash_arguments(surface),
            comment="Refund is correct.",
        )
    finally:
        await approver.aclose()
    assert response.status_code == 200, response.text
    decided = response.json()
    assert decided["approval"]["status"] == "approved"
    assert decided["approval"]["comment"] == "Refund is correct."
    assert decided["approval"]["decider_id"]
    exception = decided["exception_authorization"]
    assert exception is not None
    assert exception["kind"] == "exception"

    consume = {
        "authorization": exception["token"],
        "tool": "crm.refund",
        "arguments_hash": hash_arguments(surface),
    }
    first = await client.post(
        "/v1/tools/consume",
        headers={"Authorization": f"Bearer {tenant.key}"},
        json=consume,
    )
    assert first.status_code == 200, first.text
    assert first.json()["execution_id"]

    second = await client.post(
        "/v1/tools/consume",
        headers={"Authorization": f"Bearer {tenant.key}"},
        json=consume,
    )
    assert second.status_code == 409
    assert second.json()["error"]["code"] == "conflict"


async def test_wrong_argument_hash_conflicts(
    client: httpx.AsyncClient,
    tenant: Tenant,
    app: object,
    role_users: dict[str, str],
    held_rules: None,
) -> None:
    key = await _agent_key(app, tenant)
    body = await _held_call(client, key)
    approval_id = body["approval_request"]["id"]

    approver = await _login(app, "approver")
    try:
        response = await _decide(approver, approval_id, args_hash=hash_arguments({"amount": 9999}))
    finally:
        await approver.aclose()
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "conflict"

    db = app.state.db  # type: ignore[attr-defined]
    async with db.session() as session:
        approval = (await session.execute(select(Approval))).scalar_one()
    assert approval.status == "pending"


async def test_org_admin_cannot_approve_an_exception(
    client: httpx.AsyncClient,
    tenant: Tenant,
    app: object,
    role_users: dict[str, str],
    held_rules: None,
) -> None:
    key = await _agent_key(app, tenant)
    body = await _held_call(client, key)

    org_admin = await _login(app, "org_admin")
    try:
        response = await _decide(
            org_admin,
            body["approval_request"]["id"],
            args_hash=hash_arguments({"amount": 4200}),
        )
    finally:
        await org_admin.aclose()
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "forbidden_role"


async def test_the_requesting_user_cannot_decide(
    client: httpx.AsyncClient,
    tenant: Tenant,
    app: object,
    role_users: dict[str, str],
    held_rules: None,
) -> None:
    key = await _agent_key(app, tenant)
    body = await _held_call(client, key)

    approver = await _login(app, "approver")
    try:
        me = await approver.get("/auth/me")
        approver_id = uuid.UUID(me.json()["user"]["id"])
        db = app.state.db  # type: ignore[attr-defined]
        async with db.session() as session:
            approval = (await session.execute(select(Approval))).scalar_one()
            approval.requested_by = approver_id
            await session.commit()

        response = await _decide(
            approver,
            body["approval_request"]["id"],
            args_hash=hash_arguments({"amount": 4200}),
        )
    finally:
        await approver.aclose()
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "conflict"


async def test_a_second_decision_conflicts(
    client: httpx.AsyncClient,
    tenant: Tenant,
    app: object,
    role_users: dict[str, str],
    held_rules: None,
) -> None:
    key = await _agent_key(app, tenant)
    body = await _held_call(client, key)
    approval_id = body["approval_request"]["id"]
    args_hash = hash_arguments({"amount": 4200})

    approver = await _login(app, "approver")
    try:
        first = await _decide(
            approver, approval_id, args_hash=args_hash, idempotency_key="decide-a"
        )
        second = await _decide(
            approver,
            approval_id,
            decision="refuse",
            args_hash=args_hash,
            idempotency_key="decide-b",
        )
    finally:
        await approver.aclose()
    assert first.status_code == 200, first.text
    assert second.status_code == 409
    assert second.json()["error"]["code"] == "conflict"


async def test_repeat_of_the_decide_key_returns_the_first_result(
    client: httpx.AsyncClient,
    tenant: Tenant,
    app: object,
    role_users: dict[str, str],
    held_rules: None,
) -> None:
    key = await _agent_key(app, tenant)
    body = await _held_call(client, key)
    args_hash = hash_arguments({"amount": 4200})

    approver = await _login(app, "approver")
    try:
        first = await _decide(approver, body["approval_request"]["id"], args_hash=args_hash)
        second = await _decide(approver, body["approval_request"]["id"], args_hash=args_hash)
    finally:
        await approver.aclose()
    assert first.status_code == 200, first.text
    assert second.status_code == 200, second.text
    assert second.headers.get("X-Custos-Replay") == "true"
    assert second.json() == first.json()
    assert (
        second.json()["exception_authorization"]["token"]
        == first.json()["exception_authorization"]["token"]
    )


async def test_an_expired_approval_is_refused(
    client: httpx.AsyncClient,
    tenant: Tenant,
    app: object,
    role_users: dict[str, str],
    held_rules: None,
) -> None:
    key = await _agent_key(app, tenant)
    body = await _held_call(client, key)

    db = app.state.db  # type: ignore[attr-defined]
    async with db.session() as session:
        approval = (await session.execute(select(Approval))).scalar_one()
        approval.expires_at = datetime.now(UTC) - timedelta(minutes=1)
        await session.commit()

    approver = await _login(app, "approver")
    try:
        response = await _decide(
            approver,
            body["approval_request"]["id"],
            args_hash=hash_arguments({"amount": 4200}),
        )
    finally:
        await approver.aclose()
    assert response.status_code == 410
    assert response.json()["error"]["code"] == "expired"


async def test_decide_requires_an_idempotency_key(
    client: httpx.AsyncClient,
    tenant: Tenant,
    app: object,
    role_users: dict[str, str],
    held_rules: None,
) -> None:
    key = await _agent_key(app, tenant)
    body = await _held_call(client, key)

    approver = await _login(app, "approver")
    try:
        response = await approver.post(
            f"/admin/approvals/{body['approval_request']['id']}/decide",
            json={"decision": "approve", "args_hash": hash_arguments({"amount": 4200})},
        )
    finally:
        await approver.aclose()
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "invalid_request"


async def test_refusal_issues_no_exception(
    client: httpx.AsyncClient,
    tenant: Tenant,
    app: object,
    role_users: dict[str, str],
    held_rules: None,
) -> None:
    key = await _agent_key(app, tenant)
    body = await _held_call(client, key)

    approver = await _login(app, "approver")
    try:
        response = await _decide(
            approver,
            body["approval_request"]["id"],
            decision="refuse",
            args_hash=hash_arguments({"amount": 4200}),
            comment="Refund is too large.",
        )
    finally:
        await approver.aclose()
    assert response.status_code == 200, response.text
    assert response.json()["approval"]["status"] == "refused"
    assert response.json()["exception_authorization"] is None


async def test_another_project_cannot_decide(
    client: httpx.AsyncClient,
    tenant: Tenant,
    second_tenant: Tenant,
    app: object,
    role_users: dict[str, str],
    held_rules: None,
) -> None:
    key = await _agent_key(app, tenant)
    body = await _held_call(client, key)

    # A user of the other project sees no approvals and cannot decide this one.
    db = app.state.db  # type: ignore[attr-defined]
    async with db.session() as session:
        await create_admin_user(
            session,
            project_id=second_tenant.project.id,
            email="approver@other.test",
            password_hash=hash_password(DEMO_PASSWORD),
            role="approver",
        )
    transport = httpx.ASGITransport(app=app)  # type: ignore[arg-type]
    async with httpx.AsyncClient(transport=transport, base_url="http://gateway.test") as http:
        login = await http.post(
            "/auth/login",
            json={"email": "approver@other.test", "password": DEMO_PASSWORD},
        )
        assert login.status_code == 200, login.text
        http.headers["X-CSRF-Token"] = login.json()["csrf_token"]
        listing = await http.get("/admin/approvals")
        assert listing.json()["approvals"] == []
        response = await _decide(
            http,
            body["approval_request"]["id"],
            args_hash=hash_arguments({"amount": 4200}),
        )
    assert response.status_code == 404
