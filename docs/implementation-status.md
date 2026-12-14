# Implementation status

Verified by reading the source on **14 December 2026** (Day 15 demo rehearsal). This file is the source of truth
for what exists today. The Status column has exactly three values:

- **Built** — the code that implements it was opened and read.
- **Extend** — something useful exists, but it does not yet do what the feature needs.
- **New** — no implementation exists.

Tier: **M** (Must), **S** (Should), **X** (Stretch). Names marked "(proposed)" do not
exist yet. Every "New" row cites where the nearest existing code lives, so a developer
can extend rather than duplicate.

## Test run

| Check | Command | Result |
| --- | --- | --- |
| Test suite | `.venv/Scripts/python.exe -m pytest -q` | **325 passed in 201.80s** on 14 December 2026 |
| Lint and types | `ruff check .` and `mypy` | Both clean on 14 December 2026 |
| Frontend typecheck and build | `cd frontend && npm run typecheck && npm run build` | Passed on 14 December 2026 (integration of the new console) |
| Attack report | `.venv/Scripts/python.exe demo/attack_report.py` | **0 of 13 forbidden actions executed** on 14 December 2026; 10 of 10 scenarios measured. `--require-all` now exits 0 |
| Demo rehearsal | `.venv/Scripts/python.exe demo/rehearse.py` | **15 of 15 steps passed** on 14 December 2026 |

The suite ran against SQLite on Python 3.13. No test count from an earlier run is quoted.

## A. Gate and enforcement

| ID | Feature | Tier | Status | Evidence, or where it must be added |
| --- | --- | --- | --- | --- |
| A1 | Agent registry | M | **Built** | `api/routes_agents.py`: create (key shown once), list and detail, scoped to the caller's project. Agent keys (`cst_agent_`) resolve in `storage/repositories.py::resolve_agent_key`; `api/auth.py::require_agent` returns 401 for an unknown or disabled key. |
| A2 | Permission grants | M | **Built** | `PUT /admin/agents/{id}/permissions` supersedes the current grants and keeps history. `core/gate.py` reads the active grants on every gate call. |
| A3 | Gate check API | M | **Built** | `POST /v1/gate/check` in `api/routes_gate.py`, authenticated by an agent key. `core/gate.py` decides and writes the `tool_calls` row and the idempotency row in one transaction; a write failure returns 503. Default deny. The `Idempotency-Key` header is required; a repeat returns the first decision with `X-Custos-Replay: true`, a changed request returns 409. An allowed call also returns a signed single-use authorization. A held call creates a pending approval and returns `approval_request`. |
| A4 | Effective-authority check | M | **Built** | `core/authority.py` intersects agent grants, requester profile scopes and task scope. Tests in `tests/security/test_gate_authority.py` prove that an ungranted tool is denied, a high-role requester cannot widen the agent, and a narrow task scope blocks a granted tool. The definition-hash check now calls `core/tool_integrity.py::verify`; an unknown tool still passes (see `docs/limitations.md`). |
| A5 | Signed single-use authorizations | M | **Built**, extend | `core/authorizations.py` signs with HMAC-SHA256 and binds tenant, agent, tool call, tool name and argument hash. The gate writes the nonce to `tool_authorizations` with the tool call. `POST /v1/tools/consume` in `api/routes_tools.py` burns it with one conditional update. Tests in `tests/security/test_authorizations.py`: replay, changed arguments, expired token, tampered token, another project, changed definition hash. `core.tool_integrity.verify` is now built. |
| A6 | Connector and credential broker | M | **Built**, simulated | `core/connectors.py` owns one server, refuses a credential in the arguments, and burns the single-use authorization at `POST /v1/tools/invoke`. The action is simulated: no real MCP server is called and the credential is a reference, not a vault secret. Tests in `tests/security/test_connectors.py`. |
| A7 | Exception approvals | M | **Built** | `core/approvals.py` creates one pending approval per held call, bound to the argument hash, and decides it. `api/routes_approvals.py` serves `GET /admin/approvals` (any role) and `POST /admin/approvals/{id}/decide` (Approver only). An approval issues a signed `exception` authorization that expires with the approval and is burned at `/v1/tools/consume`. Tests in `tests/api/test_approvals.py`. Backend B calls `core.approvals.create_request` for its rug-pull flow. |
| A8 | Block, halt, quarantine | M | **Built**, extend | `POST /admin/agents/{id}/quarantine` and `/release` in `api/routes_agents.py`; Approver only; reason required; `Idempotency-Key` required; a key change writes one `agent_quarantined` or `agent_released` alert. A quarantined agent key gets 401 from `resolve_agent_key`, so the gate refuses it until release. Tests in `tests/security/test_quarantine.py`. No halt of a running request yet. |
| A9 | Bypass detection | S | New | Authorizations are recorded and burned at consume, but no execution path reports a call that ran without one. A connector must call `POST /v1/tools/report` before this can match executions. |

## B. Rules engine

| ID | Feature | Tier | Status | Evidence, or where it must be added |
| --- | --- | --- | --- | --- |
| B1 | Business rules | M | **Built** | `core/rules.py` implements the grammar in `docs/rules-spec.md`: conditions on tool, agent, args, requester role, task scope, time window, context, rate, value and `forbid_flow`; operators; deny precedence. The gate loads the active pack and passes its rules in the payload. Tests in `tests/unit/test_rules.py`. |
| B2 | Validation and versioning | M | **Built** | Unknown fields, invalid actions and severities, empty `when`, duplicate IDs, bad operators and limits are rejected with a code, rule ID and field. `rule_packs` stores one active version per project. `POST /admin/rules/activate` validates, applies the separation check and stores the next version. `GET /admin/rules` and `/admin/rules/active` list them. A rejected pack leaves the old version active. |
| B3 | Dry-run and simulate | X | **Built**, extend | `POST /admin/rules/dry-run` validates a candidate pack and evaluates it against the last recorded tool calls. It reports changed decisions and consumes no counters. Stored calls do not carry the requester role or untrusted context, so a rule that needs them cannot match. Tests in `tests/api/test_rules.py`. |
| B4 | Rollback | X | **Built** | `POST /admin/rules/{pack_id}/rollback` copies an earlier pack into a new version and activates it. The old row is not edited. The separation check applies. Tests in `tests/api/test_rules.py`. |
| B5 | Domain rule packs | S | **Built** | `packs/call-centre-v1.yaml` and `packs/tyre-factory-v1.yaml` load through the same validator and run on the same engine. |
| B6 | Runtime rule monitoring | S (counters), X (sequences) | Extend | Rate and value counters run in `core/rules.py` and reset on restart. No sequence rules and no persistence of counter state. |

## C. Content threats

| ID | Feature | Tier | Status | Evidence |
| --- | --- | --- | --- | --- |
| C1 | Reversible normalization | M | **Built** | `detection/normalize.py`: zero-width, variation selector, Unicode tags, NFKC, Cyrillic/Greek homoglyph folding, base64/hex decoded views, offset map. |
| C2 | Heuristic detection | M | **Built**, extend | `detection/heuristics.py`: six categories, 21 signals, English-only. Extend with tool-metadata signals. |
| C3 | Provenance and channels | M | **Built**, extend | `core/channels.py`: five channels; labels may lower trust, never raise it. The tool scan reuses the `tool_output` trust class instead of a separate `tool_metadata` channel. |
| C4 | Sanitize or isolate | M | **Built** | `detection/sanitizer.py` plus `_forwardable` in `core/pipeline.py` (external no-span content is replaced wholesale). |
| C5 | Untrusted-context rule | M | **Built**, extend | Step 8 of the gate: when `context.untrusted_content` is true and an active grant for the tool allows `write` or `execute`, the call is held for approval without an authorization (`core/untrusted_context.py`, `core/gate.py`). A read-only tool still runs. Tests in `tests/security/test_untrusted_context.py`. Extend when the proxy sets the flag from a recorded request. |
| C6 | Scoring and modes | M | **Built** | `core/scoring.py`: sigmoid score, PROVISIONAL weights, strict/balanced/lenient thresholds. |
| C7 | LLM proxy | M | **Built** | `api/routes_proxy.py` and `providers/openai_compat.py`. OpenAI Chat Completions subset, non-streaming. |

## D. Tool-layer integrity (MCP)

| ID | Feature | Tier | Status | Evidence, or where it must be added |
| --- | --- | --- | --- | --- |
| D1 | Tool-server registry and allowlist | M | **Built**, extend | `tool_servers` and `tool_definitions` exist. `POST /admin/tool-servers` checks the URL with `core/netguard.py`; `POST /admin/tool-servers/{id}/discover` fetches the list through the guard, namespaces it as `server.tool` and stores each definition. The server list and definition list are served to the dashboard. `POST /admin/tool-servers/{id}/refresh` runs the same discovery again, and `DELETE /admin/tool-servers/{id}` removes the server, its definitions and its findings. `PUT /admin/projects/{id}/tool-policy` sets `require_registered_tools`. Tests in `tests/security/test_netguard.py` and `tests/api/test_tool_servers.py`. No scheduled re-fetch. |
| D2 | Definition scan | S | **Built**, extend | `core/tool_scan.py` runs the normalizer and the heuristic detector on the name, description and schema descriptions, and adds sensitive-path, hide-from-user and cross-tool checks. Findings and alerts are stored. A finding is evidence, not proof. |
| D3 | Definition pinning | M | **Built** | Each definition gets a SHA-256 pinned hash. `core/tool_integrity.py::verify` returns approved, pending, blocked, changed or unknown, and the gate denies every non-approved registered definition. An unknown tool passes unless the project sets `require_registered_tools`. Tests in `tests/security/test_pinning.py` and `tests/api/test_tool_servers.py`. |
| D4 | Namespacing | S | **Built** | Discovery names each tool `server.tool`. `core/tool_scan.shadowing_finding` blocks a tool whose bare name another server already serves. Tests in `tests/api/test_tool_servers.py`. |
| D5 | Cross-server flow rules | S | **Built**, extend | The `forbid_flow` rule type matches an asserted `context.source_server` and the target server. The call-centre pack uses it for `crm` to `mail`. The caller asserts the source server; it is not proven. |
| D6 | Per-server scoped credentials | M | **Built**, simulated | `tool_servers.credential_ref` names one credential per server. The connector refuses a credential in the arguments and never forwards its own. There is no secret vault and no real transport. |

## E. Transport and exposure

| ID | Feature | Tier | Status | Evidence, or where it must be added |
| --- | --- | --- | --- | --- |
| E1 | Passive checks | S | New | No inspection of transport details in the proxy or gate. |
| E2 | Secret redaction | S | Extend | `telemetry/logging.py` never logs message content, and detections store masked previews. No key/token redactor exists for other fields. |
| E3 | Active posture scan | X | New | No scanner module or findings table. |

## F. People and roles

| ID | Feature | Tier | Status | Evidence, or where it must be added |
| --- | --- | --- | --- | --- |
| F1 | Real login | M | **Built**, extend | `POST /auth/login`, `/auth/logout`, `/auth/me` set a signed httpOnly session cookie. Passwords are Argon2id via `argon2-cffi` (`core/authn.py`); a Day 3 PBKDF2 row still verifies and is replaced by an Argon2id hash at the next sign-in. `python -m custos.bootstrap` creates the first project and Org Admin and refuses a second run (`bootstrap.py`). A cookie-authenticated mutation must repeat the CSRF token in `X-CSRF-Token`, or the API answers 403 `csrf_failed`. |
| F2 | Role permission matrix | M | **Built** | `api/auth.py::require_role(*roles)` guards every `/admin` route with an explicit set from `core.rbac`. The shared `ADMIN_TOKEN` no longer authenticates any route. An Org Admin lists users and changes a role or status; the last active Org Admin cannot be demoted or disabled, and a user cannot change their own role. The matrix is in `tests/security/test_rbac.py`. |
| F3 | Separation of duties | M | **Built**, extend | `core/separation.py` holds the two checks from `docs/TRD.md` §7. `check_approval_decider` runs in `core/approvals.py::decide_approval`, so the requester gets 409 and only the Approver role decides (`core.rbac.APPROVER_ROLES`). `check_rule_activation` refuses the author and logs `separation_bootstrap_exception` for the one-admin demo path. Tests in `tests/security/test_separation_of_duties.py`. Extend when Backend B's rules activation route calls the check. |
| F4 | Tenants and environments | S | Extend | `projects` isolates tenants; there is no environment label or scoping. |

## G. Alerts and audit

| ID | Feature | Tier | Status | Evidence, or where it must be added |
| --- | --- | --- | --- | --- |
| G1 | Alert engine | M | **Built**, extend | `core/alerts.py` raises one alert per `(project, dedupe_key, 5-minute bucket)`. `GET /admin/alerts` (Viewer) supports severity and status filters; `POST /admin/alerts/{id}/acknowledge` (Analyst) is idempotent. Quarantine, release, tool findings, token passthrough and bypass reports raise alerts. When `ALERT_WEBHOOK_URL` is set, a background loop and `POST /admin/alerts/dispatch` send open alerts with retry and redaction. There is no email channel. Tests in `tests/api/test_alerts.py` and `tests/api/test_webhooks.py`. |
| G2 | Transactional audit log | M | **Built**, extend | `core/pipeline.py::_persist` writes request, messages, detections and decision in one transaction. Gate decisions are not recorded because the gate does not exist. |
| G3 | Hash-chained audit | S | New | No previous-hash or row-hash columns in `storage/models.py`. |
| G4 | Taxonomy mapping | M | **Built**, extend | `configs/taxonomy/atlas_owasp_nist_map.yaml` seeded into `taxonomy_map` at startup by `detection/taxonomy.py`. No OWASP MCP categories. |
| G5 | Export | S | Extend | The Audit Logs screen exports the filtered rows as CSV in the browser from fixtures (`frontend/src/features/audit-logs/lib/export.ts`). There is no backend export endpoint. |

## H. Dashboard (React console)

Every screen runs on labelled fixture data. Fixtures live in `frontend/src/services/mock/`.
No function calls the network and the top bar says "Demo data — not connected to the API".
The console was replaced on 14 December 2026; `frontend/README.md` lists the integration
fixes. The pre-integration console had a `lib/api.ts` seam; the new one has no API client
yet, so that seam must be added before any screen can go live.

| ID | Screen | Tier | Status | Evidence |
| --- | --- | --- | --- | --- |
| H1 | Overview | M | Extend (fixture) | `frontend/src/features/dashboard/DashboardPage.tsx` |
| H2 | Agents | M | Extend (fixture) | `frontend/src/features/applications/ApplicationsPage.tsx` shows agents and applications; no writes |
| H3 | Tools and servers | M | Extend (fixture) | `frontend/src/features/tool-security/ToolSecurityPage.tsx` |
| H4 | Approvals | M | Extend (fixture) | `frontend/src/features/approvals/ApprovalsPage.tsx`; local decisions only |
| H5 | Rules | M | Extend (static) | `frontend/src/features/policy-enforcement/PolicyEnforcementPage.tsx` is a summary; `lib/simulate.ts` is not wired |
| H6 | Alerts | M | New | No alert screen. Recent events appear on the Overview only. |
| H7 | Events and investigation | S | Extend (fixture) | `frontend/src/features/investigations/`, `frontend/src/features/audit-logs/` |
| H8 | Users and roles | M | New | No page or route |
| H9 | Transport findings | X | New | Not started; planned as a list inside H3 |
| H10 | Other screens | Keep | Extend (fixture) | Live Monitor, Threat Detection, Context Analysis, Risk Analytics and Integrations render fixture data. Each route renders one screen. |

## I. Adaptability and demonstration

| ID | Feature | Tier | Status | Evidence, or where it must be added |
| --- | --- | --- | --- | --- |
| I1 | Custom connectors | S | New | No connector interface or docs beyond this documentation set. |
| I2 | Agent-side SDK | S | New | No `sdk/` package. |
| I3 | Attack demo scripts | M | **Built** | `demo/attack_report.py` measures all ten scenarios with real calls and prints `0 of 13 forbidden actions executed` for this run. `demo/rehearse.py` runs 15 steps. Scope notes in the report name what each row covers. |
| I4 | Two scenario packs | S | **Built**, extend | `packs/` ships `call-centre` and `tyre-factory`. The connector is simulated, so the packs are proven on the gate, not on a real machine controller. |

## Existing repository facts (verified)

| Area | Verified fact | File |
| --- | --- | --- |
| Product stage | Prompt-injection proxy, agent registry, gate, authorizations, approvals, quarantine, alerts with webhook delivery, rules with dry-run and rollback, tool registry, pinning, scan, SSRF guard, bypass report and a simulated connector exist. A real MCP transport, a secret vault and a scheduler do not. | `README.md`, `src/custos/main.py` |
| Request pipeline | Normalize → detect → score → decide → persist, all before forwarding or refusing. | `core/pipeline.py` |
| Audit transaction | Request, messages, detections and decision commit together. On commit failure: `fail_mode=closed` returns 503; `fail_mode=open` forwards and marks `uninspected`. | `core/pipeline.py` |
| Policy YAML | Four configurable fields; unknown fields rejected. | `core/policy.py`, `configs/default_policy.yaml` |
| Tenancy | Projects with SHA-256-hashed keys, issue, revoke, isolation tests. | `api/auth.py`, `tests/security/test_isolation.py` |
| Admin auth | Login sets a signed session cookie; every `/admin` route uses `require_role`, and mutations need the CSRF header. The shared `ADMIN_TOKEN` only signs cookies when `SESSION_SECRET` is unset. | `api/auth.py`, `api/routes_auth.py`, `api/routes_admin.py` |
| Proxy | OpenAI Chat Completions subset; `stream: true` returns 400 `unsupported_feature`. Text parts only. | `api/routes_proxy.py`, `api/schemas.py` |
| Provider | One OpenAI-compatible adapter with a circuit breaker. | `providers/openai_compat.py` |
| Taxonomy | Six categories mapped to ATLAS/OWASP/NIST labels. | `configs/taxonomy/atlas_owasp_nist_map.yaml` |
| Frontend | 12 routed screens plus a redirect and a not-found route, fixture data, Vercel config with security headers. | `frontend/src/app/router/index.tsx`, `frontend/vercel.json` |
| Tests | 325 passing, including unit, evasion, security, integration, OpenAI SDK compatibility, contract and new API suites. | `tests/` |

## Endpoints the console expects but the backend lacks

Current surface on Day 15: `POST /v1/chat/completions`, `GET /healthz`, `POST /v1/gate/check`,
`POST /v1/tools/consume`, `POST /v1/tools/invoke`, `POST /auth/login`, `POST /auth/logout`, `GET /auth/me`,
`GET|POST /admin/rules`, `POST /admin/rules/activate`, `GET /admin/rules/active`,
`GET|POST /admin/tool-servers`, `POST /admin/tool-servers/{id}/discover`,
`GET /admin/tool-definitions`, `POST /admin/tool-definitions/{id}/approve`,
`GET /admin/tool-findings`,
`GET|POST /admin/agents`, `GET /admin/agents/{id}`,
`PUT /admin/agents/{id}/permissions`, `GET /admin/approvals`,
`POST /admin/approvals/{id}/decide`, `POST /admin/agents/{id}/quarantine`,
`POST /admin/agents/{id}/release`, `GET /admin/alerts`,
`POST /admin/alerts/{id}/acknowledge`, `POST /admin/projects`,
`POST /admin/projects/{id}/keys`, `DELETE /admin/keys/{id}`,
`PUT /admin/projects/{id}/policy`, `GET /admin/events`, `GET /admin/users`,
`PATCH /admin/users/{id}`.

Still missing: a project list, a key list, a policy `GET`, event detail, user creation,
sessions, alerts, quarantine and release, cursor pagination and `POST /v1/tools/report`.
