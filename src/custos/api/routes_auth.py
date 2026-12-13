"""Dashboard auth.

`POST /auth/login` sets an httpOnly session cookie and returns a CSRF token. Passwords
are Argon2id. A row with an older PBKDF2 hash is replaced at the next successful login.
Mutating requests that carry the cookie must repeat the token in `X-CSRF-Token`;
`logout` is one of them.
"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, Request
from fastapi.responses import JSONResponse

from custos.api.auth import current_user, require_csrf, session_key
from custos.api.helpers import error_response
from custos.api.schemas import LoginRequest
from custos.core.authn import (
    SESSION_COOKIE,
    hash_password,
    issue_session,
    password_needs_rehash,
    read_session,
    verify_password,
)
from custos.core.config import Settings
from custos.storage.repositories import get_admin_user, get_admin_user_by_email

router = APIRouter(prefix="/auth", tags=["auth"])


def user_out(user: Any) -> dict[str, Any]:
    return {
        "id": str(user.id),
        "project_id": str(user.project_id),
        "email": user.email,
        "role": user.role,
        "status": user.status,
        "created_at": user.created_at.isoformat(),
    }


def _set_session_cookie(
    response: JSONResponse, token: str, settings: Settings, max_age: int
) -> None:
    response.set_cookie(
        SESSION_COOKIE,
        token,
        max_age=max_age,
        httponly=True,
        samesite="strict",
        secure=not settings.is_dev,
        path="/",
    )


@router.post("/login")
async def login(payload: LoginRequest, request: Request) -> JSONResponse:
    settings: Settings = request.app.state.settings
    db = request.app.state.db
    async with db.session() as session:
        user = await get_admin_user_by_email(session, payload.email)
        if user is None or not verify_password(payload.password, user.password_hash):
            # One generic response for an unknown email and a bad password.
            return error_response(
                401, "Invalid credentials.", "invalid_api_key", "authentication_error"
            )
        if user.status != "active":
            return error_response(
                403, "This account cannot sign in.", "forbidden_role", "permission_error"
            )
        if password_needs_rehash(user.password_hash):
            user.password_hash = hash_password(payload.password)
            await session.commit()
        body = user_out(user)
        user_id = user.id

    token, csrf = issue_session(user_id, session_key(settings), settings.session_ttl_seconds)
    response = JSONResponse({"user": body, "csrf_token": csrf})
    _set_session_cookie(response, token, settings, settings.session_ttl_seconds)
    return response


@router.post("/logout", dependencies=[Depends(require_csrf)])
async def logout(request: Request) -> JSONResponse:
    response = JSONResponse({"ok": True})
    response.delete_cookie(SESSION_COOKIE, path="/")
    return response


@router.get("/me")
async def me(request: Request) -> JSONResponse:
    user = await current_user(request)
    settings: Settings = request.app.state.settings
    token = request.cookies.get(SESSION_COOKIE) or ""
    payload = read_session(token, session_key(settings))
    csrf = payload["csrf"] if payload else ""

    db = request.app.state.db
    async with db.session() as session:
        row = await get_admin_user(session, user.id)
        if row is None:
            return error_response(
                401, "Invalid credentials.", "invalid_api_key", "authentication_error"
            )
        body = user_out(row)
    return JSONResponse({"user": body, "csrf_token": csrf})
