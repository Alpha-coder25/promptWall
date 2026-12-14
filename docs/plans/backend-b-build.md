# Backend B build plan for this session

This plan covers the Backend B features that this repository needs now, so the attack
report can measure DS3 and DS5 to DS9. It is a cut-down version of
`docs/plans/backend-b.md`, not a replacement for the 15-day plan.

## Goal

Measure every attack scenario in `demo/attack_report.py` with real code. Remove the six
"not measured" lines only when a feature enforces the scenario and a test proves it.

## Scope, in order

| Step | Work | Done when |
| --- | --- | --- |
| 1 | Rule engine `core/rules.py`: schema validation, operators, deny precedence, rate and value limits, `forbid_flow`. | A bad pack is rejected with a rule ID and field; a denied call records the rule IDs |
| 2 | `rule_packs` table, packs under `packs/`, `POST /admin/rules/activate` with separation of duties, gate loads the active pack. | Activating the call-centre pack changes a gate decision |
| 3 | `core/tool_integrity.py`: canonical hash compare for a registered tool; replaces the gate stub. | Returns ok, changed and blocked correctly |
| 4 | `core/netguard.py`: scheme, host, resolved address, metadata address and redirect checks. | A private, loopback, metadata or `file://` target is refused |
| 5 | Tool registry routes: register a server, discover its tools through the SSRF guard, scan the metadata, approve a definition. | A poisoned or shadow tool cannot run |
| 6 | `core/connectors.py`: consume the authorization, per-server credential, refuse token passthrough. | No authorization means no action; a passed-in token is refused |
| 7 | Attack report rows DS3, DS5, DS6, DS7, DS8 and DS9, each counted from a real call. | The report prints a count for every row |
| 8 | Tests for steps 1 to 6, docs and limits. | Full suite and mypy pass |

## Design decisions

- **Rules are data, not code.** `core/rules.py` is pure and takes the rule list in its
  payload. The gate loads the active pack from the database and passes it in. The
  evaluator never queries the database.
- **One active pack per project.** A new `rule_packs` row with `active` set replaces the
  old one in the same transaction.
- **Rate and value counters are in memory.** A restart resets them. This is a known
  limit, not a protection claim.
- **The connector is simulated.** It proves the authorization, credential and
  passthrough checks. It does not call a real MCP server.
- **An unregistered tool still passes the gate.** This keeps the existing behaviour and
  is recorded in `docs/limitations.md`. A registered definition that is blocked or
  changed is denied.
- **Scanning is heuristic.** A finding is evidence, not proof. A novel poisoned
  description can pass.

## Out of scope for this session

- Rule dry-run and rollback.
- Webhook delivery with retry.
- A real MCP transport and a secret vault.
- Cross-tenant flow history beyond the asserted `context.source_server`.
- Hash-chained rule audit.

## Test files

| Area | File |
| --- | --- |
| Rules schema and evaluation | `tests/unit/test_rules.py` |
| Rule activation and gate wiring | `tests/api/test_rules.py` |
| Tool integrity | `tests/security/test_pinning.py` |
| SSRF guard | `tests/security/test_netguard.py` |
| Registry, scan, approval | `tests/api/test_tool_servers.py` |
| Connector | `tests/security/test_connectors.py` |
| Report rows | `tests/integration/test_attack_report.py` |
