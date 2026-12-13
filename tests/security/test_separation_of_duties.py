"""Day 8 separation of duties, from `docs/TRD.md` section 7.

Done when: tests prove both refusals. A requester cannot approve their own
exception, and a rule author cannot activate their own rule version. The Org Admin
also cannot approve, because only the Approver role is allowed.
"""

from __future__ import annotations

import uuid

import httpx
import pytest
from sqlalchemy import select

from custos.core import separation
from custos.core.authn import hash_password
from custos.core.gate import hash_arguments
from custos.core.rbac import APPROVER_ROLES, role_allows
from custos.core.separation import (
    SELF_ACTIVATION,
    SELF_APPROVAL,
    SeparationOfDutiesBreach,
    check_approval_decider,
    check_rule_activation,
)
from custos.storage.models import Approval
from custos.storage.repositories import create_admin_user
from tests.api.test_approvals import (
    _agent_key,
    _decide,
    _held_call,
    _login,
    held_rules,  # noqa: F401  (pytest fixture used by name)
)
from tests.conftest import DEMO_PASSWORD, Tenant

ARGS = {"amount": 4200}


def test_the_org_admin_role_cannot_approve() -> None:
    assert APPROVER_ROLES == ("approver",)
    assert role_allows("org_admin", APPROVER_ROLES) is False
    assert role_allows("policy_admin", APPROVER_ROLES) is False
    assert role_allows("approver", APPROVER_ROLES) is True


def test_a_requester_cannot_decide_their_own_request() -> None:
    actor = uuid.uuid4()
    with pytest.raises(SeparationOfDutiesBreach) as raised:
        check_approval_decider(requested_by=actor, decider_id=actor)
    assert raised.value.reason == SELF_APPROVAL


def test_a_different_user_may_decide() -> None:
    check_approval_decider(requested_by=uuid.uuid4(), decider_id=uuid.uuid4())
    check_approval_decider(requested_by=None, decider_id=uuid.uuid4())


def test_a_rule_author_cannot_activate_their_own_version() -> None:
    author = uuid.uuid4()
    with pytest.raises(SeparationOfDutiesBreach) as raised:
        check_rule_activation(author_id=author, activator_id=author)
    assert raised.value.reason == SELF_ACTIVATION


def test_another_user_may_activate_a_rule_version() -> None:
    check_rule_activation(author_id=uuid.uuid4(), activator_id=uuid.uuid4())
    check_rule_activation(author_id=None, activator_id=uuid.uuid4())


class _Recorder:
    """Collect the log calls that the module makes."""

    def __init__(self) -> None:
        self.calls: list[tuple[str, dict[str, object]]] = []

    def warning(self, event: str, **fields: object) -> None:
        self.calls.append((event, fields))


def test_the_single_admin_exception_is_logged(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    author = uuid.uuid4()
    recorder = _Recorder()
    monkeypatch.setattr(separation, "logger", recorder)

    check_rule_activation(author_id=author, activator_id=author, single_admin_exception=True)

    assert len(recorder.calls) == 1
    event, fields = recorder.calls[0]
    assert event == "separation_bootstrap_exception"
    assert fields["action"] == "rule_activation"
    assert fields["author_id"] == str(author)
    assert fields["activator_id"] == str(author)


async def test_the_route_refuses_self_approval(
    client: httpx.AsyncClient,
    tenant: Tenant,
    app: object,
    role_users: dict[str, str],
    held_rules: None,  # noqa: F811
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
            approver, body["approval_request"]["id"], args_hash=hash_arguments(ARGS)
        )
    finally:
        await approver.aclose()
    assert response.status_code == 409
    assert "own request" in response.json()["error"]["message"].lower()

    async with db.session() as session:
        approval = (await session.execute(select(Approval))).scalar_one()
    assert approval.status == "pending"


async def test_a_second_approver_may_decide(
    client: httpx.AsyncClient,
    tenant: Tenant,
    app: object,
    role_users: dict[str, str],
    held_rules: None,  # noqa: F811
) -> None:
    key = await _agent_key(app, tenant)
    body = await _held_call(client, key)

    db = app.state.db  # type: ignore[attr-defined]
    async with db.session() as session:
        await create_admin_user(
            session,
            project_id=tenant.project.id,
            email="second-approver@demo.test",
            password_hash=hash_password(DEMO_PASSWORD),
            role="approver",
        )
    transport = httpx.ASGITransport(app=app)  # type: ignore[arg-type]
    async with httpx.AsyncClient(transport=transport, base_url="http://gateway.test") as http:
        login = await http.post(
            "/auth/login",
            json={"email": "second-approver@demo.test", "password": DEMO_PASSWORD},
        )
        assert login.status_code == 200, login.text
        http.headers["X-CSRF-Token"] = login.json()["csrf_token"]
        me = await http.get("/auth/me")
        second_id = me.json()["user"]["id"]
        response = await _decide(
            http, body["approval_request"]["id"], args_hash=hash_arguments(ARGS)
        )
    assert response.status_code == 200, response.text
    assert response.json()["approval"]["decider_id"] == second_id
    assert response.json()["exception_authorization"]["kind"] == "exception"
