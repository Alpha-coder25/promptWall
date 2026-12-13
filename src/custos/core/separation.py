"""Separation of duties, from `docs/TRD.md` section 7.

Three constraints matter here:

1. A requester cannot approve their own exception.
2. A rule version is activated by a different user than its author. A one-admin demo
   may use the documented bootstrap exception, and every use is logged.
3. The Org Admin cannot approve exceptions. The route's role dependency enforces it
   with `core.rbac.APPROVER_ROLES`.

`core.approvals.decide_approval` calls `check_approval_decider`. Backend B's rule
activation route calls `check_rule_activation` before it makes a version active.
"""

from __future__ import annotations

import uuid
from typing import Final

from custos.telemetry.logging import get_logger

SELF_APPROVAL: Final[str] = "self_approval"
SELF_ACTIVATION: Final[str] = "self_activation"

logger = get_logger("custos.separation")


class SeparationOfDutiesBreach(RuntimeError):
    """One actor tried to do both halves of a two-person action."""

    def __init__(self, reason: str, message: str) -> None:
        super().__init__(message)
        self.reason = reason


def check_approval_decider(*, requested_by: uuid.UUID | None, decider_id: uuid.UUID) -> None:
    """Raise when the requester is also the decider.

    A gate-created approval has no platform requester, so the check passes. The
    asserted operator is recorded on the tool call, not here.
    """
    if requested_by is not None and requested_by == decider_id:
        raise SeparationOfDutiesBreach(
            SELF_APPROVAL, "The requester cannot decide their own request."
        )


def check_rule_activation(
    *,
    author_id: uuid.UUID | None,
    activator_id: uuid.UUID,
    single_admin_exception: bool = False,
) -> None:
    """Raise when the author activates their own rule version.

    `single_admin_exception` is the documented demo path: one person holds every
    role. The caller must ask for it, and the use is logged with both ids.
    """
    if author_id is None or author_id != activator_id:
        return
    if single_admin_exception:
        logger.warning(
            "separation_bootstrap_exception",
            action="rule_activation",
            author_id=str(author_id),
            activator_id=str(activator_id),
        )
        return
    raise SeparationOfDutiesBreach(
        SELF_ACTIVATION, "A rule version must be activated by another user."
    )


__all__ = [
    "SELF_ACTIVATION",
    "SELF_APPROVAL",
    "SeparationOfDutiesBreach",
    "check_approval_decider",
    "check_rule_activation",
]
