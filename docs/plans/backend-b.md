# Backend B plan — rules, tool integrity, connectors and alerts

Owner: Backend B. Features: B1, B2, B5, B6, D1–D6, A6, E1, E2, G1, G3, I1, I4.

Rough estimate: about 14 working days for Must and Should items. This is a rough
estimate, not a commitment.

**Build status (14 December 2026):** steps 1 to 8 of `docs/plans/backend-b-build.md`
are done for this repository: rules, packs, tool integrity, SSRF guard, registry,
scan, approval and a simulated connector. Not done: webhooks, dry-run, rollback,
real MCP transport, secret vault and a key list.

## 1. Files owned (proposed)

`core/rules.py`, `core/toolintegrity/`, `core/netguard.py`, `core/alerts.py`,
`connectors/`, `packs/`, `api/routes_rules.py`, `api/routes_tools.py`,
`api/routes_alerts.py`, and the `tool_metadata` addition to `core/channels.py`.

## 2. What I hand to others, and when

| Handoff | To | Day |
| --- | --- | --- |
| Rule grammar and `rules.evaluate` stub that allows | A, Frontend | 1 |
| Real evaluator wired into the gate | A | 4 |
| `alerts.raise_alert(...)` stub and alert list endpoint | A, Frontend | 4 |
| Server registry with SSRF guard | Frontend | 5 |
| `tool_integrity.verify(...)` and pinned hashes | A, Frontend | 6 |
| Connector interface and credential broker | A, Frontend | 8 |
| Poisoning findings and shadowing results | Frontend | 10 |
| Final alerts with webhook retry | A, Frontend | 12 |
| Factory and call-centre packs | Frontend, demo | 13 |

## 3. What I depend on

| Dependency | From | Ready |
| --- | --- | --- |
| Tables for tool servers, definitions, findings, alerts, approvals | A | Day 2 |
| `approvals.create_request(...)` | A | Day 7 |
| Gate decision fields for rule IDs and reasons | A | Day 5 |

Until Day 7 the rug-pull flow logs a re-approval request and queues it; it does not wait.

## 4. Day table

The "Done when" column is the definition of done for each row.

| Day | Task | Done when |
| --- | --- | --- |
| 1 | Contract session. Design the rule grammar. Agree `rules.evaluate(ctx)` with A and merge a stub that allows. | Grammar documented; stub merged |
| 2 | Rule schema validator (unknown fields rejected), loader, unit tests. Review A's tables. | Invalid rules rejected with a clear message |
| 3–4 | Evaluator: operators, deny-wins, rate and value counters per session, versioning. Wire into the gate. Alerts table, `raise_alert` stub and list endpoint. | Real evaluator live by Day 4; alerts stub available to A |
| 5 | Tool-server registry with SSRF guard on every fetch. Fetch tool lists. | Blocked targets refused; normal server registers |
| 6 | Canonicalize and pin each full definition with SHA-256. `tool_integrity.verify`. Connectors begin calling `/v1/tools/consume`. | Verify returns ok, changed or unknown correctly |
| 7 | Rug-pull flow: block, quarantine the tool, alert, create re-approval request through A's approvals. | A server that edits a description after approval is stopped |
| 8 | Connector framework and credential broker, per-server scoped credentials, no token passthrough. Two simulated connectors: tyre-factory machine controller and call-centre refunds and customer system. | A connector refuses to act without a valid authorization |
| 9 | Poisoning scan on the new `tool_metadata` channel using the existing normalizer and detector, plus cross-tool reference, sensitive-path and "hide from the user" checks. | A poisoned test tool is flagged with evidence |
| 10 | Namespacing as `server.tool`; shadowing check. | Shadowing test server blocked |
| 11 | Cross-server flow rules and a `forbid_flow` rule type. | Data from one server held when sent to another |
| 12 | Final alerts: severity, de-duplication, webhook with retry. Passive transport checks and secret redaction. **Feature freeze.** | Alerts reach the dashboard and a test webhook |
| 13 | Rule packs for the factory and call centre, drafted with the fourth member. Hash-chained audit if time allows. | Both packs load and change behaviour live |
| 14 | Tool-layer attack tests with counts: poisoned tool, rug pull, shadowing, cross-server flow, token passthrough attempt, SSRF targets. | Report prints counts for every scenario |
| 15 | Buffer; limitations; demo rehearsal. | Demo runs start to finish |

## 5. Tests expected

| Day | Test file (proposed) | Assertions |
| --- | --- | --- |
| 2 | `tests/unit/test_rules_schema.py` | Unknown field rejected; empty `when` rejected; duplicate ID rejected |
| 3–4 | `tests/unit/test_rules_eval.py` | Deny wins; `deny_always` beats every exception; counters and value limits; time window |
| 5 | `tests/security/test_netguard.py` | Private ranges, metadata address, `file://` and redirects refused |
| 6 | `tests/security/test_pinning.py` | ok, changed and unknown returned correctly |
| 7 | `tests/security/test_rug_pull.py` | Changed description blocked, quarantined and re-approval requested |
| 8 | `tests/security/test_connectors.py` | No valid authorization, no action; per-server credential used |
| 9 | `tests/security/test_poisoning.py` | Hidden instruction flagged with evidence span |
| 10 | `tests/security/test_shadowing.py` | Cross-tool reference blocked by default |
| 11 | `tests/security/test_flows.py` | `forbid_flow` holds cross-server data |
| 12 | `tests/api/test_alerts.py` | Severity, de-duplication, webhook retry, redaction |
| 13 | `tests/unit/test_packs.py` | Both packs validate and change a decision |

## 6. Cut order if behind

1. Hash-chained audit.
2. Passive transport checks — keep redaction.
3. Cross-server flow rules — keep shadowing.

Never cut the rules engine, the SSRF guard, definition pinning or the connectors.

## 7. Stretch

Dry-run and rollback for rules (B3, B4), the active transport scanner (E3), and rule
sequences (B6).
