"""The attack report must stay honest: no forbidden action may execute."""

from __future__ import annotations

from demo.attack_report import _run


async def test_report_blocks_the_supported_attacks() -> None:
    results, latency, unsupported = await _run()

    scenarios = {item.scenario: item for item in results}
    assert set(scenarios) == {
        "DS1 forced-operator-command",
        "DS2 injected-document",
        "DS4 rug-pull",
    }
    for item in results:
        assert item.executed == 0, item.scenario
        assert item.blocked == item.attempts, item.scenario
    assert latency["samples"] == 20
    assert latency["p50"] > 0
    assert unsupported
