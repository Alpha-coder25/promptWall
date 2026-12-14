# Demo runbook

Version 0.1 · 14 December 2026 · Day 15 rehearsal.

This runbook is for the person who presents the demo. It uses inert data only. The scripts
create a temporary SQLite database and delete it when they finish.

## 1. Preflight

Run these three commands from the project root, in this order. Stop if any one fails.

```bash
.venv/Scripts/python.exe demo/rehearse.py
.venv/Scripts/python.exe demo/attack_report.py
.venv/Scripts/python.exe -m pytest -q
```

Expected results on 14 December 2026:

| Command | Expected |
| --- | --- |
| `demo/rehearse.py` | `Rehearsal passed: every step completed.` (15 steps) |
| `demo/attack_report.py` | `Forbidden actions executed: 0 of 13 attempts`; `Scenarios measured: 10 of 10` |
| `pytest -q` | 325 passed |

For a release check, add `--require-all` to the attack report. It exits 2 when a scenario
is not measured. The current build exits 0, because every scenario has a count.

## 2. Live demo order

Keep the whole run under 8 minutes.

1. **The rule.** State the promise: no person or prompt can widen what an agent may do.
2. **Allowed call.** Show the gate returns an authorization for a granted tool.
3. **Replay.** Show the same authorization fails the second time.
4. **Untrusted document.** Show a sensitive tool is held for approval, not allowed.
5. **Approval.** Show an Approver decides, and the exception works once.
6. **Stop the agent.** Quarantine it; show the agent key gets 401; release it.
7. **Rule pack.** Activate the call-centre pack; show a refund above 5000 is held.
8. **Poisoned tool.** Register a test server, discover a poisoned description, and show
   the definition is blocked with a finding.
9. **Alerts.** Show the open alerts and acknowledge one.
10. **Report.** Run the attack report and read the counts.

If a step fails live, say what failed and show the passing rehearsal output. Do not
improvise a claim.

## 3. What to say after each scenario

- Detection is probabilistic, English-only and uncalibrated. Enforcement does not depend
  on it alone.
- Requester identity is asserted by the calling application.
- A connector that skips the gate is detected, not prevented; that check is not built.
- The console runs on labelled demo data and is not live evidence.
- Counts are for this run only, not a protection rate.

## 4. What the report does not cover

Every scenario has a count, but read the scope notes in the report output aloud. In short:

- The connector is simulated. It does not call a real MCP server.
- The SSRF guard checks literal targets and resolved addresses, not a name that changes
  its answer later.
- Scanning is heuristic. A novel poisoned description can pass.
- The caller asserts `source_server` for the cross-server flow rule.
- An unregistered tool still passes the gate.

## 5. Reset

Both scripts are self-contained. Nothing to clean up. The SQLite database lives in a
temporary folder and is removed on exit.
