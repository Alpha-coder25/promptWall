# Custos API contract

**Frozen at the Day 1 contract freeze.** Version 1.1 · 8 December 2026 · Owners: Backend A
and Backend B. This file is the source of truth for endpoint fields, errors, roles,
pagination and idempotency. It changes only by pull request, reviewed by the other backend.
The machine-readable copy is [`openapi.yaml`](openapi.yaml); the two must change together.

Sections marked **Built** match the code on 8 December 2026. Sections marked **Proposed**
do not exist yet and are the contract the developers build against. A proposed operation on
a path that already has a built operation is marked per operation, not per path.

The column-level schema that implements this contract is [`schema.md`](schema.md), signed
off on the same day.

Version 1.1 is the rename from PromptWall to Custos. Wire prefixes are now `X-Custos-*`
and the session cookie is `custos_session`; the sanitizer placeholder is
`[REMOVED BY CUSTOS]`. There are no other field changes.

## 1. Conventions

| Item | Rule |
| --- | --- |
| Base path | `/` for the proxy and health, `/admin` for management, `/v1` for gate and tools |
| Auth, built | `Authorization: Bearer <project key>` for `/v1/chat/completions`, and `Bearer <agent key>` for `/v1/gate/check` and `/v1/tools/consume` |
| Auth, built for every `/admin` route | httpOnly session cookie from `/auth/login`; `require_role(...)` with an explicit set from `core.rbac` |
| CSRF, built | A cookie-authenticated `POST`, `PUT`, `PATCH` or `DELETE` must send `X-CSRF-Token` with the value that `/auth/login` returned. A missing or wrong token gets 403 `csrf_failed`. Reads need no header, and project keys and agent keys are not cookies, so they are exempt |
| Shared `ADMIN_TOKEN` | It signs session cookies only when `SESSION_SECRET` is unset. It no longer authenticates any route |
| Role values | Lowercase snake_case on the wire: `viewer`, `analyst`, `approver`, `policy_admin`, `org_admin`. The console displays title case |
| Content type | `application/json`; policy updates carry YAML in a JSON string |
| Error body | `{"error": {"message": string, "type": string, "code": string}}` |
| Timestamps | ISO 8601 UTC |
| IDs | UUID strings |
| Pagination | `limit` and `cursor` (proposed). Built `/admin/events` accepts `limit` only, max 500, no cursor |
| Idempotency | Mutating gate, approval and rule endpoints accept `Idempotency-Key`. A repeat with the same key returns the first result |
| Request size | `/v1/chat/completions` rejects bodies above `MAX_REQUEST_BYTES` with 400 `request_too_large` |

## 2. Error codes

| HTTP | `code` | Meaning |
| --- | --- | --- |
| 400 | `invalid_request` | Schema validation failed; values are not echoed |
| 400 | `invalid_policy` | Policy YAML is malformed or has unknown fields |
| 400 | `unsupported_feature` | Streaming, image or audio content |
| 400 | `request_too_large` | Too many bytes or messages |
| 401 | `invalid_api_key` | Missing, invalid or revoked credentials |
| 403 | `forbidden_role` | Authenticated but the role may not perform the action |
| 404 | `not_found` | Resource does not exist in this tenant |
| 409 | `conflict` | Argument hash mismatch, already decided, or replay |
| 410 | `expired` | Authorization or approval expired |
| 422 | `rule_invalid` | Rule pack failed validation; fields listed |
| 429 | `rate_limited` | Gate or API rate limit exceeded |
| 500 | `internal_error` | Unhandled failure |
| 502 | `upstream_error` | Provider returned an error or non-JSON |
| 502 | `upstream_unavailable` | Provider could not be reached (built proxy behaviour) |
| 503 | `inspection_unavailable` | Audit commit failed and fail mode is closed |

## 3. Built endpoints

### 3.1 `POST /v1/chat/completions` — project key

Purpose: inspect messages, then forward or refuse. Non-streaming only.

Request fields (accepted): `model` (string, required), `messages` (array, at least 1),
`temperature`, `max_tokens`, `response_format`, `tools`, `tool_choice`. `stream: true`
returns 400 `unsupported_feature`. Message objects accept `role` (`system`, `user`,
`assistant`, `tool`), `content` (string or text parts) and an optional
`x_custos: {channel, source_id}` label.

Response: an OpenAI-style chat completion, or a refusal with HTTP 200 and
`finish_reason: content_filter`. Headers: `X-Custos-Request-Id`,
`X-Custos-Decision` (`allow`/`sanitize`/`block`), `X-Custos-Inspected`
(`inspected`/`degraded`/`uninspected`).

| Error | When |
| --- | --- |
| 400 `unsupported_feature` | Stream, image or audio part |
| 400 `request_too_large` | Byte or message limit |
| 401 `invalid_api_key` | Bad project key |
| 502 `upstream_error` / `upstream_unavailable` | Provider failure or unreachable |
| 503 `inspection_unavailable` | Audit commit failed, fail mode closed |

Pagination: none. Idempotency: not implemented; a retry is a new request.

### 3.2 `GET /healthz`

No auth. Returns `{status, database, version}`; 503 when the database is unavailable.

### 3.3 Admin endpoints — shared admin token

| Endpoint | Request | Response | Notes |
| --- | --- | --- | --- |
| `POST /admin/projects` | `name`, `mode` (`strict`/`balanced`/`lenient`), `fail_mode` (`open`/`closed`), `pinned_system_prompt_hash`, `store_raw_text`, `retention_days`, `policy_yaml` | 201 `{project, api_key, policy_version}` | Key shown once. Errors: 400 `invalid_policy` |
| `POST /admin/projects/{id}/keys` | `label` | 201 `{id, api_key, label}` | 404 `not_found` for an unknown project |
| `DELETE /admin/keys/{id}` | none | `{revoked, id}` | 404 `not_found` |
| `PUT /admin/projects/{id}/policy` | `policy_yaml` | `{policy_version, active, created_at}` | Deactivates the previous version. 400 `invalid_policy` |
| `GET /admin/events` | Query: `project_id`, `decision`, `start`, `end`, `limit` (1–500, default 50) | `{count, events[]}` | Flat rows; no messages, detections or detail endpoint. Not paginated |

Event row fields: `id`, `project_id`, `decision`, `inspection_status`, `final_score`,
`policy_version`, `latency_ms`, `content_hash`, `detector_versions`, `created_at`.

Gaps the console relies on: no project list, key list, policy `GET`, event detail, sessions,
approvals, alerts or cursor pagination. The new endpoints below close them.

## 4. Gate and tools (4.1 built on Day 4; 4.2 and 4.3 proposed)

### 4.1 `POST /v1/gate/check` — agent key

Called by the agent or SDK before acting. Idempotency: required; the same
`Idempotency-Key` returns the same decision and authorization.

Status: **built on Day 4, idempotency enforced on Day 5, authorization issued on
Day 6, approval request added on Day 7**. The route is
`api/routes_gate.py`; the decision, the record and the idempotency row are written in one
transaction by `core/gate.py`. The default decision is deny. The `Idempotency-Key` header
is required: a repeat of the same request returns the stored response with
`X-Custos-Replay: true` and writes no second `tool_calls` row; a changed request under the
same key returns 409 `conflict`; a record older than 24 hours is replaced.
Effective authority (`core/authority.py`) intersects the agent grants, the requester
profile scopes and the task scope. Rules go through `core/gate.py::evaluate_rules`,
which calls `core/rules.py` with the active pack's rules loaded from `rule_packs`; the
evaluator allows when no pack is active.
An allowed call returns `authorization: {token, kind, expires_at}`. The token is signed
with the project key and binds the tenant, the agent, the tool call, the tool name and
the argument hash. Its nonce is written to `tool_authorizations` with the tool call, so
a retry of the same `Idempotency-Key` returns the same token.
A held call (`needs_approval`) writes a pending `approvals` row in the same transaction,
bound to the argument hash, and returns `approval_request: {id, status, expires_at}`.
The definition-hash check (step 3 of `docs/TRD.md` §3) calls
`core.tool_integrity.verify`. It denies a registered definition that is blocked, pending
or changed, and marks a changed definition `blocked`. A tool with no definition row is
`unknown` and passes; registry-wide blocking is not enforced.
The `untrusted_content` flag holds a write or execute call for approval (step 8).

| Request field | Type | Required | Meaning |
| --- | --- | --- | --- |
| `tool` | string | Yes | `server.tool` |
| `arguments` | object | Yes | Exact arguments; canonicalized for hashing |
| `requester` | object | Yes | `{external_id, operator_role, asserted_by}` |
| `task` | object | Yes | `{task_id, scope}` |
| `context` | object | No | Flags: `untrusted_content`, `request_id`, `data_scope` (labels asserted by the caller; any label outside the grant denies) |

Response 200: `{decision, reason, tool_call_id, matched_rule_ids, authorization?,
approval_request?}`. `decision` is `allow`, `deny` or `needs_approval`.

| Error | When |
| --- | --- |
| 400 `invalid_request` | `Idempotency-Key` missing or longer than 200 characters |
| 401 `invalid_api_key` | Unknown or disabled agent |
| 403 `forbidden_role` | Requester scope does not cover the tool |
| 409 `conflict` | Changed request for the same idempotency key |
| 422 `rule_invalid` | A matching rule is broken (should not be active) |
| 503 `inspection_unavailable` | Cannot record the decision; fail closed |

Pagination: none.

### 4.2 `POST /v1/tools/consume` — connector credential

Burns an authorization atomically. Request: `{authorization, tool, arguments_hash}`.
Response 200: `{consumed_at, execution_id}`. Errors: 401 `invalid_api_key` for a bad or
unknown token, or a token from another project; 409 `conflict` for a replay, a changed
tool or changed arguments; 410 `expired`. Idempotency: the authorization nonce is the key;
a second consume is a replay and is refused.

Status: **built on Day 6** in `api/routes_tools.py` and `core/authorizations.py`. The
connector authenticates with its project key. The consume is one conditional update on
`status = 'issued'`, so two connectors that race on one token cannot both win. The
`execution_id` is a fresh UUID; the report route that stores it is still proposed.

### 4.3 `POST /v1/tools/report` — connector credential

Request: `{execution_id, tool_call_id, status, started_at, finished_at, output_hash?}`.
Response 202 `{recorded: true}`. An execution with no matching authorization raises a bypass
alert. Idempotency: `execution_id`.

### 4.4 `POST /v1/chat/completions` (existing)

Stays as built. In future it sets the untrusted-context flag the gate reads.

## 5. Auth (built on Day 3 as a stub)

`/auth/login`, `/auth/logout` and `/auth/me` exist. Passwords are PBKDF2 and the session
cookie is signed and passwords are Argon2id. Mutations must repeat the CSRF token in
`X-CSRF-Token`; `POST /auth/logout` is one of them.
The `x-custos-status` for these three operations in `openapi.yaml` is now `built`.

| Endpoint | Request | Response | Role |
| --- | --- | --- | --- |
| `POST /auth/login` | `{email, password}` | `{user}` plus httpOnly session cookie; CSRF token | none |
| `POST /auth/logout` | none | `{ok: true}` | any signed-in user |
| `GET /auth/me` | none | `{user: {id, project_id, email, role, status}, csrf_token}` | any signed-in user |

Errors: 401 `invalid_api_key` for bad credentials (same generic message, no user
enumeration), 403 `forbidden_role` when the account is not `active`, 429 `rate_limited`
after repeated failures.

**Bootstrap is not an endpoint.** The first Org Admin is created by
`python -m custos.bootstrap --email <email> --project-name <name>` (proposed). It
requires `BOOTSTRAP_TOKEN` and refuses while any user is `active`. See `docs/TRD.md` §7.1.

## 6. Agents (built on Day 3, except quarantine and release)

The list, create, detail and permission-replace operations exist and use `require_role`.
Quarantine and release stay proposed until Day 11. Cursor pagination and `Idempotency-Key`
are accepted but not enforced yet.

| Endpoint | Request | Response | Role |
| --- | --- | --- | --- |
| `GET /admin/agents` | Query: `environment`, `status`, `cursor`, `limit` | `{agents[], next_cursor}` | Viewer |
| `POST /admin/agents` | `{name, owner, environment}` | 201 `{agent, api_key}` (shown once) | Policy Admin |
| `GET /admin/agents/{id}` | none | `{agent, permissions[], recent_decisions[]}` | Viewer |
| `PUT /admin/agents/{id}/permissions` | `{permissions: [{tool, action, data_scope, rate_limit, value_limit}]}` | `{agent_id, permissions[]}` | Policy Admin |
| `POST /admin/agents/{id}/quarantine` | `{reason}` | `{status: "quarantined"}` | Approver |
| `POST /admin/agents/{id}/release` | `{reason}` | `{status: "active"}` | Approver |

Errors: 404 for another tenant's agent, 403 `forbidden_role`, 409 if already in that state.
Pagination: cursor. Idempotency: required on POST and PUT.

## 7. Approvals (built on Day 7)

| Endpoint | Request | Response | Role |
| --- | --- | --- | --- |
| `GET /admin/approvals` | Query: `status`, `cursor`, `limit` | `{approvals[], next_cursor}` | Viewer |
| `POST /admin/approvals/{id}/decide` | `decision` (`approve` or `refuse`), `args_hash`, `comment?` | `{approval, exception_authorization?}` | Approver |

Rules: the decider must differ from the requester when a platform user requested (409
otherwise); gate-created requests have no platform requester, and the asserted operator is
recorded on the tool call. `args_hash` must match the stored hash (409 `conflict`); an
expired approval returns 410; the Org Admin role cannot approve (403). Idempotency:
required on decide; a repeat returns the first result and the same exception token.

Status: **built on Day 7, separation of duties on Day 8** in `core/approvals.py` and
`api/routes_approvals.py`. One pending approval exists per `tool_call_id`, so a repeat of the gate key returns the same
request. An approval writes `approved`, `decider_id`, `decided_at` and the comment, and
returns `exception_authorization: {token, kind: "exception", expires_at}`. The token is
signed with the same key and binds the approval, the tool call and the argument hash. It
expires with the approval, so its lifetime is bounded. A refusal writes `refused` and
returns `exception_authorization: null`. Backend B calls
`core.approvals.create_request(...)` for its rug-pull re-approval flow; it does not commit,
so the caller keeps its own transaction. The approval lifetime is 30 minutes, a local
default until `docs/open-questions.md` Q1 fixes it.

| Error | When |
| --- | --- |
| 400 `invalid_request` | `Idempotency-Key` missing or longer than 200 characters |
| 403 `forbidden_role` | The role is not Approver, including Org Admin |
| 404 `not_found` | No approval with that id in the caller's project |
| 409 `conflict` | Wrong `args_hash`, already decided, or the requester deciding |
| 410 `expired` | The approval expired before the decision |

Pagination: `next_cursor` is always `null` today.

## 8. Users (proposed)

Users are scoped to the caller's project. The list never crosses a tenant boundary.

| Endpoint | Request | Response | Role |
| --- | --- | --- | --- |
| `GET /admin/users` | cursor, limit | `{users[], next_cursor}` | Org Admin |
| `POST /admin/users` | `{email, role, password}` | 201 `{user}` | Org Admin |
| `PATCH /admin/users/{id}` | `{role?, status?}` | `{user}` | Org Admin |

Rules: `role` is one of the five wire values; `POST` creates an `active` user in the
caller's project; `PATCH` accepts only `active` or `disabled` for `status` and may change
the role. A user cannot change their own role or disable themselves (409). The last active
Org Admin in a project cannot
be demoted or disabled (409). A duplicate email returns 409. `invited` is reserved for a
future invite flow and is not accepted by `POST` in this release. Idempotency: required on
create and patch.

## 9. Rules and packs (built)

| Endpoint | Request | Response | Role |
| --- | --- | --- | --- |
| `GET /admin/rules` | none | `{packs[]}` with `rule_ids` | Viewer |
| `POST /admin/rules/activate` | `{pack_yaml, single_admin_exception?}` | 201 `{pack}` | Policy Admin, not the author |
| `GET /admin/rules/active` | none | `{pack}` or `{pack: null}` | Viewer |

Errors: 400 `invalid_rule_pack` with the code, rule ID and field of the first problem.
Activation by the author returns 409 `self_activation` unless
`single_admin_exception` is true, which logs `separation_bootstrap_exception`. A rejected
pack leaves the current version active.

Stored packs live in `rule_packs`, one active version per project. The gate passes the
active rules to `core/rules.evaluate`. `packs/call-centre-v1.yaml` and
`packs/tyre-factory-v1.yaml` are the two shipped packs. `POST /admin/rules` (create only),
`GET /admin/rules/{version}`, `/admin/packs`, dry-run and rollback are still proposed.

## 10. Tool servers and definitions (built)

| Endpoint | Request | Response | Role |
| --- | --- | --- | --- |
| `GET /admin/tool-servers` | none | `{servers[]}` with definitions | Viewer |
| `POST /admin/tool-servers` | `{name, url, credential_ref}` | 201 `{server}` | Policy Admin |
| `POST /admin/tool-servers/{id}/discover` | none | `{server, definitions[]}` | Policy Admin |
| `GET /admin/tool-definitions` | none | `{definitions[]}` | Viewer |
| `POST /admin/tool-definitions/{id}/approve` | none | `{definition}` | Approver |
| `GET /admin/tool-findings` | none | `{findings[]}` | Viewer |

Registration checks the URL with `core/netguard`. It returns 400 `unsafe_target` for a
non-HTTP scheme, URL credentials, a blocked host, or a non-public resolved address.
Discovery fetches JSON under `{"tools": [{name, description, inputSchema}]}`, names each
as `server.tool`, pins the hash, scans the metadata and stores findings. A high finding or
a shadowing name stores the definition as `blocked`. Approve returns 409
`definition_blocked`, `definition_changed` or `open_finding` when the definition cannot be
approved. `GET /admin/tool-servers/{id}/definitions`, delete and a key list are still
proposed.

## 11. Alerts and the connector (built)

| Endpoint | Request | Response | Role |
| --- | --- | --- | --- |
| `GET /admin/alerts` | `severity`, `status`, cursor, limit | `{alerts[], next_cursor}` | Viewer |
| `POST /admin/alerts/{id}/acknowledge` | none | `{alert}` | Analyst |

Duplicate alerts are suppressed by `dedupe_key` and a five-minute window. Webhook and
email delivery are still proposed.

| Endpoint | Request | Response | Role |
| --- | --- | --- | --- |
| `POST /v1/tools/invoke` | `{server, tool, arguments, authorization}` | `{executed, server, tool, execution_id, consumed_at}` | Project key |

The connector owns one server, refuses a credential in the arguments with 403
`token_passthrough` and writes an alert, then consumes the authorization. A replay, a
changed argument hash or an expired token returns 401, 409 or 410. The action is
simulated; no real MCP server is called.

## 12. Events, export, projects and keys (extend)

| Endpoint | Request | Response | Role |
| --- | --- | --- | --- |
| `GET /admin/events` | existing filters plus `category`, `channel`, `severity`, `q`, cursor, limit | `{events[], next_cursor}` | Viewer |
| `GET /admin/events/{id}` | none | `{event, messages[], detections[], gate_decision?}` | Viewer |
| `GET /admin/export` | format (`csv`/`json`), same filters | file stream | Analyst |
| `GET /admin/projects` | cursor, limit | `{projects[], next_cursor}` | Viewer |
| `GET /admin/keys` | `project_id`, cursor, limit | `{keys[], next_cursor}` | Policy Admin |
| `GET /admin/projects/{id}/policy` | none | `{version, mode, thresholds, yaml, history[]}` | Viewer |

Export streams and is not idempotent. Key responses never include the secret after creation.

## 13. Contract freeze checklist

Status on 8 December 2026: **frozen and signed off**. The OpenAPI file is
[`openapi.yaml`](openapi.yaml) and `tests/contract/test_openapi_contract.py` fails if a
built operation drifts from it.

- [x] Every endpoint lists the role required, its errors and its idempotency behaviour.
- [x] Field names match `storage/models.py` where a table exists, and `docs/schema.md` for
  every new table.
- [x] No endpoint returns raw message content unless `store_raw_text` is enabled.
- [x] The OpenAPI file is committed on Day 1 and changes only with this document, by pull
  request, with the contract test updated.
- [x] Built operations in `openapi.yaml` equal the application's route table.
- [x] All local `$ref`s resolve; every operation has an `operationId`, a status and a role.

Changes after the freeze need a pull request reviewed by the other backend and a version
bump here. Schema changes additionally need a migration and a `docs/schema.md` bump.
