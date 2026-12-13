"""Passwords and signed session cookies.

Passwords use Argon2id from `argon2-cffi`, as `docs/TRD.md` requires. The stored value is
the standard PHC string (`$argon2id$v=19$m=...$salt$hash`). The Day 3 stub used
PBKDF2-HMAC-SHA256. `verify_password` still accepts those older rows, and
`password_needs_rehash` lets the login replace them with an Argon2id hash.

The session cookie is signed and self-contained, and it carries the CSRF token that the
console sends back on mutating requests.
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

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError, VerifyMismatchError

SESSION_COOKIE = "custos_session"
SESSION_VERSION = "v1"
PBKDF2_ITERATIONS = 240_000

# Library defaults: Argon2id, m=64 MiB, t=3, p=4.
_hasher = PasswordHasher()


def hash_password(password: str) -> str:
    return _hasher.hash(password)


def hash_password_pbkdf2(password: str) -> str:
    """Legacy Day 3 format `pbkdf2_sha256$<iterations>$<salt>$<digest>`.

    Use it only for old rows and their tests. New passwords go through `hash_password`.
    """
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, PBKDF2_ITERATIONS)
    return f"pbkdf2_sha256${PBKDF2_ITERATIONS}${salt.hex()}${digest.hex()}"


def password_needs_rehash(stored: str | None) -> bool:
    """True for a PBKDF2 row or an Argon2id hash with weaker parameters."""
    if not stored or not stored.startswith("$argon2"):
        return True
    return _hasher.check_needs_rehash(stored)


def _verify_argon2(password: str, stored: str) -> bool:
    try:
        return _hasher.verify(stored, password)
    except (VerifyMismatchError, VerificationError, InvalidHashError):
        return False


def _verify_pbkdf2(password: str, stored: str) -> bool:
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


def verify_password(password: str, stored: str | None) -> bool:
    if not stored:
        return False
    if stored.startswith("$argon2"):
        return _verify_argon2(password, stored)
    return _verify_pbkdf2(password, stored)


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
