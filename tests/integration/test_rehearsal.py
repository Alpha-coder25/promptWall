"""The demo rehearsal must complete every step."""

from __future__ import annotations

from demo.rehearse import Checklist, _run


async def test_rehearsal_steps_pass() -> None:
    checklist = Checklist()
    await _run(checklist)
    assert checklist.failures == 0
