# Backend A plan — gate, authority and identity

Owner: Alif (product owner). Features: A1–A5, A7–A9, C5, F1–F3.

Rough estimate: about 13 working days for Must and Should items. This is a rough
estimate, not a commitment.

## 1. Files owned (proposed)

`core/gate.py`, `core/authority.py`, `core/authorizations.py`, `core/rbac.py`,
`api/routes_gate.py`, `api/routes_agents.py`, `api/routes_approvals.py`,
`api/routes_auth.py`, `storage/models.py`, `storage/migrations/`, `core/pipeline.py`.

## 2. What I hand to others, and when

| Handoff | To | Day |
| --- | --- | --- |
| Table list and migration | B, Frontend | 2 |
| Dev login stub and `require_role(...)` | B, Frontend | 3 |
| Gate API and decision fields | Frontend | 5 |
| `POST /v1/tools/consume` | B (connectors) | 6 |
| `approvals.create_request(...)` and decide endpoint | B (rug pull), Frontend | 7 |
| Real login and role matrix | B, Frontend | 10 |
| Quarantine and release endpoints | Frontend | 11 |

## 3. What I depend on

| Dependency | From | Ready |
| --- | --- | --- |
| `rules.evaluate(ctx)` stub that allows | B | Day 1 |
| Real `rules.evaluate(context)` | B | Day 4 |
| `alerts.raise_alert(...)` stub | B | Day 4 |
| `tool_integrity.verify(...)` | B | Day 6 |

The gate calls a local stub for rule evaluation until Day 4 and for definition verification
until Day 6. No day waits on another developer.

## 4. Day table

The "Done when" column is the definition of done for each row.

| Day | Task | Done when |
| --- | --- | --- |
| 1 | Contract session with B and Frontend. Freeze the OpenAPI for gate, agents, approvals, auth. Design all new tables with B. | Contract written; table list signed off |
| 2 | Models and one migration for every table, for both backends. Include migration `0002_admin_roles`: map `viewer`/`admin`, add `project_id`, `password_hash` and `status`, and disable legacy rows. Seed demo agents and one user per role, including an Approver. | Migration runs on PostgreSQL and SQLite; legacy admin rows are `disabled`; one user per role can sign in after the login stub |
| 3 | Login stub and `require_role`. Agent registry and permission grants. | Frontend can sign in as each role; an agent with grants can be created |
| 4–5 | Gate API, default deny, effective authority, call B's `rules.evaluate` stub, record the call and decision in one transaction. | Tests: ungranted tool denied; high-role requester cannot widen the agent; narrower task scope blocks a granted tool |
| 6 | Signed single-use authorizations and `POST /v1/tools/consume`. Replace the local definition-verification stub with B's `tool_integrity.verify`. | Replay, changed arguments and expired token refused; a changed definition hash blocks at the gate |
| 7 | Approvals: create, list, decide; bound to the argument hash; issue a time-limited single-use authorization. Expose `approvals.create_request`. | B's rug-pull request creates a pending approval |
| 8 | Separation of duties checks. | Tests prove both refusals |
| 9–10 | Real login: Argon2id passwords via `argon2-cffi` (no stdlib Argon2), httpOnly session cookie, CSRF protection. Role matrix on every admin endpoint. Bootstrap CLI creates the first project and Org Admin; `ALLOW_LEGACY_ADMIN_TOKEN` defaults to false and is dev-only. Seed a separate Approver for the demo. | Role-by-endpoint test table passes; bootstrap refuses when an active user exists; the legacy token is rejected outside `ENV=dev` |
| 11 | Quarantine and release; bypass signal; alerts through B's `raise_alert`. | Violating agent is quarantined and refused until released |
| 12 | Untrusted-context rule. **Feature freeze.** | Sensitive tool held after an injected document, allowed without one |
| 13–14 | Attack suite with counts: forced operator command, replay, argument change, privilege widening, separation-of-duties breach, quarantined agent. One command prints results. | Report prints counts; integration bugs fixed |
| 15 | Buffer; limitations; demo rehearsal. | Demo runs start to finish |

## 5. Tests expected

| Day | Test file (proposed) | Assertions |
| --- | --- | --- |
| 2 | `tests/migrations/test_schema.py` | Migration up and down on SQLite; table and index names match `models.py`; `viewer`/`admin` map to `viewer`/`org_admin`; legacy rows are `disabled` |
| 3 | `tests/api/test_agents.py` | Create agent; grant tool; unregistered agent gets 401 |
| 4–5 | `tests/security/test_gate_authority.py` | Ungranted tool denied; high-role requester cannot widen; narrow task scope blocks a granted tool |
| 6 | `tests/security/test_authorizations.py` | Replay refused; changed arguments refused; expired refused; one-shot consume |
| 7 | `tests/api/test_approvals.py` | Pending request created; hash mismatch 409; approval issues a single-use exception |
| 8 | `tests/security/test_separation_of_duties.py` | Requester cannot self-approve; rule author cannot activate own rule |
| 9–10 | `tests/security/test_rbac.py` | Role-by-endpoint matrix; bootstrap creates one Org Admin and refuses a second run; legacy token rejected outside dev; last Org Admin cannot be demoted or disabled |
| 11 | `tests/security/test_quarantine.py` | Quarantined agent refused until release; release audited |
| 12 | `tests/security/test_untrusted_context.py` | Sensitive tool held after untrusted content; allowed without it |
| 13–14 | `tests/security/test_attack_counts.py` | Report runs; forbidden actions executed is 0 |

The existing suite must keep passing: 146 tests on 8 December 2026.

## 6. Cut order if behind

1. Bypass signal — keep a count in the report.
2. Untrusted-context rule — keep the flag.

Never cut the gate, effective authority, authorizations, approvals or the role matrix.

## 7. Stretch

A containment drill that runs the scripted violations and writes a signed pass or fail
report.
