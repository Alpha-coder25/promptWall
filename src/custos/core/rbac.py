"""Platform roles for the dashboard.

The matrix comes from `docs/TRD.md` section 7. Roles are explicit sets, not a
hierarchy, because an Org Admin can view everything but cannot approve exceptions.

Wire values are lowercase snake_case. `docs/TRD.md` section 7.1 fixes the five roles.
"""

from __future__ import annotations

from typing import Final

ROLES: Final[tuple[str, ...]] = (
    "viewer",
    "analyst",
    "approver",
    "policy_admin",
    "org_admin",
)

# Any signed-in role may read. The endpoint sets the exact set it accepts.
VIEW_ROLES: Final[tuple[str, ...]] = ROLES

# Acknowledge alerts, export audit.
ANALYST_ROLES: Final[tuple[str, ...]] = (
    "analyst",
    "approver",
    "policy_admin",
    "org_admin",
)

# Approve exceptions and tool definitions; release a quarantined agent.
APPROVER_ROLES: Final[tuple[str, ...]] = ("approver",)

# Create and edit agents and grants, rules, tool servers and keys.
POLICY_ADMIN_ROLES: Final[tuple[str, ...]] = ("policy_admin", "org_admin")

# Manage users and roles.
ORG_ADMIN_ROLES: Final[tuple[str, ...]] = ("org_admin",)


def is_valid_role(role: str) -> bool:
    return role in ROLES


def role_allows(role: str, allowed: tuple[str, ...]) -> bool:
    """True when `role` is in the explicit set. No implied hierarchy."""
    return role in allowed
