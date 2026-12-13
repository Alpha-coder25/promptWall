# Custos build plan

**Guardian of agent authority.**

Version 0.3 · 8 December 2026 · 15 working days · Day 1 is the day the team starts.

There are four team members. Three write code: **Backend A** (product owner, Alif),
**Backend B**, **Frontend**. The fourth does not write code.

Rough effort estimates for Must and Should items only: Backend A about 13 days, Backend B
about 14 days, Frontend about 13 days. These are rough estimates, not commitments.

> **Operator-proof authority: no person or prompt that instructs an agent can widen what that agent is allowed to do. Every attempt is blocked, alerted and provable.**

## 1. What is already built

Only the Week 1 prompt-injection proxy exists: normalization, heuristics, scoring,
decisions, project keys, a transactional audit log and a fixture-only React console.
`docs/implementation-status.md` is the verified list. Everything else in this plan is new
or an extension.

## 2. Milestones

| Milestone | Day | Pass condition |
| --- | --- | --- |
| Contract frozen and schema designed | 1 | OpenAPI draft merged; table list signed off |
| Gate and rules connected | 4 | A gate call is decided by B's real evaluator and recorded |
| Approvals and pinning live | 7 | A rug pull is blocked and creates a re-approval request |
| Feature freeze | 12 | No feature work after this day; integration and tests only |
| Attack tests pass | 14 | One command prints counts; forbidden actions executed: 0 |
| Demo ready | 15 | Rehearsal runs start to finish |

**Day 1 complete, 8 December 2026.** The OpenAPI contract is frozen in `docs/openapi.yaml`
and the table list is signed off in `docs/schema.md`. `tests/contract/test_openapi_contract.py`
checks the built operations against the application route table. Day 2 implements
`0002_admin_roles` and `0003_governance_schema`.

## 3. Text timeline

```text
Day  1  2  3  4  5  6  7  8  9 10 11 12 | 13 14 15
     |  |  |  |  |  |  |  |  |  |  |  |    |  |  |
     contract  gate rules  authz approvals login  freeze  integration/demo
     tables    stub  real   +consume +pin   +RBAC
     |        |     |      |        |       |
     |        |     |      |        |       +-- feature freeze (end Day 12)
     |        |     |      |        +---------- approvals and pinning live (Day 7)
     |        |     +------+------------------- gate and rules connected (Day 4)
     +--------+-------------------------------- contract and tables (Day 1-2)
```

## 4. Interfaces between developers

| Interface | Provided by | Used by | Ready by |
| --- | --- | --- | --- |
| OpenAPI contract for gate, agents, approvals, rules, tools, alerts, auth | A and B together | Frontend | Day 1 (changes by pull request) |
| `require_role(...)` dependency and a dev login stub | A | B, Frontend | Day 3 stub, Day 10 real login |
| `rules.evaluate(ctx)` returns action, reasons, matched rule IDs | B | A (the gate) | Day 1 stub that allows, Day 4 real |
| `alerts.raise_alert(severity, type, ref)` | B | A, B | Day 4 stub, Day 12 final |
| `POST /v1/tools/consume` | A | B (connectors) | Day 6 |
| `tool_integrity.verify(server, tool, definition_hash)` returns ok, changed or unknown | B | A (the gate) | Day 6 |
| `approvals.create_request(...)` | A | B (rug-pull re-approval) | Day 7 |

Until an interface's real version lands, its owner ships a stub that returns a safe
default. No developer waits idle for another.

## 5. Working rules

- Backend A owns `storage/models.py`, all new tables and migrations on Days 1–2, and
  `core/pipeline.py`. After Day 2, one migration per pull request, rebased first, so there
  is never more than one migration head.
- Every pull request gets one review from another developer.
- A 15-minute sync each day. Feature freeze is the end of Day 12. Days 13–15 are
  integration, tests and demo only.
- The frontend builds on the existing fixture layer in `frontend/src/lib/api.ts` and
  switches each screen to live data as endpoints land.

## 6. The fourth team member

Work that does not need code: the plain-language rule packs for the factory and the call
centre (handed to Backend B for YAML by Day 12); the demo script with expected counts; a
hand test sheet from Day 13; draft README and limitations text; the pitch built from
`docs/competitive-analysis.md`; timed rehearsals on Days 14 and 15.

## 7. Risks and mitigations

| Risk | Mitigation |
| --- | --- |
| Backend A is the critical path | Tables Day 2, auth stub Day 3, gate Day 5, stubs for everything else until then |
| Interface drift | Written interfaces, cross-review, contract changes by pull request only |
| Frontend waits on endpoints | Fixture layer stays; screens switch over as endpoints land |
| Scope creep | Feature freeze end of Day 12; documented cut order |
| Overclaiming | Counts only; honest wording; limits repeated after each demo scenario |
| Detection is heuristic and English-only | Documented; enforcement does not depend on detection alone |
| A connector can bypass the gate | Bypass signal and alert; documented as detected, not prevented |
| One migration head breaks | One migration per pull request, rebased before review |

## 8. Cut order

If the team is behind, cut in this order and record the cut:

1. Bypass signal (keep a count).
2. Untrusted-context rule (keep a flag).
3. Hash-chained audit.
4. Passive transport checks (keep redaction).
5. Cross-server flow rules (keep shadowing).
6. Exposure list (keep a plain list).
7. Events detail polish.

Never cut the gate, effective authority, authorizations, approvals, the role matrix, real
login, the rules engine, the SSRF guard, definition pinning, the connectors, the Agents,
Rules, Tools or Approvals screens, or the attack report.
