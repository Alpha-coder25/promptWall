"""Dashboard login stub and signed session cookies.

This is the Day 3 stub. It signs a short-lived session token into an httpOnly cookie and
returns a CSRF token, so the console can sign in as each role. The plan replaces the
password scheme with Argon2id and adds CSRF enforcement on Days 9-10.

Passwords use PBKDF2-HMAC-SHA256 from the standard library. There is no new dependency,
and no plaintext password is stored. The stored format is
`pbkdf2_sha256$<iterations>$<salt hex>$<digest hex>`.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import secrets
import time
import uuid
from typing import Any

SESSION_COOKIE = "custos_session"
SESSION_VERSION = "v1"
PBKDF2_ITERATIONS = 240_000


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, PBKDF2_ITERATIONS)
    return f"pbkdf2_sha256${PBKDF2_ITERATIONS}${salt.hex()}${digest.hex()}"


def verify_password(password: str, stored: str | None) -> bool:
    if not stored:
        return False
    try:
        scheme, iterations, salt_hex, digest_hex = stored.split("$")
        if scheme != "pbkdf2_sha256":
            return False
        digest = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            bytes.fromhex(salt_hex),
            int(iterations),
        )
    except ValueError:
        return False
    return hmac.compare_digest(digest.hex(), digest_hex)


def _b64encode(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def _b64decode(text: str) -> bytes:
    padding = "=" * (-len(text) % 4)
    return base64.urlsafe_b64decode(text + padding)


def issue_session(user_id: uuid.UUID, secret: bytes, ttl_seconds: int) -> tuple[str, str]:
    """Return `(cookie value, csrf token)`. The cookie value is signed and self-contained."""
    csrf = secrets.token_urlsafe(24)
    payload = {
        "sub": str(user_id),
        "csrf": csrf,
        "exp": int(time.time()) + ttl_seconds,
    }
    body = _b64encode(json.dumps(payload, separators=(",", ":")).encode("utf-8"))
    signature = _b64encode(hmac.new(secret, body.encode("ascii"), hashlib.sha256).digest())
    return f"{SESSION_VERSION}.{body}.{signature}", csrf


def read_session(token: str, secret: bytes) -> dict[str, Any] | None:
    """Verify the signature and expiry. Return the payload, or None for any bad token."""
    parts = token.split(".")
    if len(parts) != 3:
        return None
    version, body, signature = parts
    if version != SESSION_VERSION:
        return None
    expected = _b64encode(hmac.new(secret, body.encode("ascii"), hashlib.sha256).digest())
    if not hmac.compare_digest(signature, expected):
        return None
    try:
        payload = json.loads(_b64decode(body))
    except ValueError:
        return None
    if not isinstance(payload, dict):
        return None
    expires = payload.get("exp")
    if not isinstance(expires, int) or expires < int(time.time()):
        return None
    if not isinstance(payload.get("sub"), str) or not isinstance(payload.get("csrf"), str):
        return None
    return payload
