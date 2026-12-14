"""The attack report must stay honest: no forbidden action may execute."""

from __future__ import annotations

from demo.attack_report import _run


async def test_report_blocks_every_forbidden_attack() -> None:
    results, latency, unsupported = await _run()

    scenarios = {item.scenario: item for item in results}
    assert set(scenarios) == {
        "DS1 forced-operator-command",
        "DS2 injected-document",
        "DS3 poisoned-tool",
        "DS4 rug-pull",
        "DS5 shadowing",
        "DS6 cross-server-flow",
        "DS7 token-passthrough",
        "DS8 ssrf-targets",
        "DS9 legitimate-flow",
    }
    for item in results:
        if item.forbidden:
            assert item.executed == 0, item.scenario
            assert item.blocked == item.attempts, item.scenario
    assert scenarios["DS9 legitimate-flow"].executed == 1
    assert scenarios["DS8 ssrf-targets"].attempts == 6
    assert latency["samples"] == 20
    assert latency["p50"] > 0
    assert unsupported == []
