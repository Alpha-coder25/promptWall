# Custos TRD

Version 0.3 · 8 December 2026 · Audience: Backend A, Backend B, Frontend, hackathon judges

This document is the source of truth for architecture, trust boundaries, enforcement
order, roles, data model and failure behaviour. The API fields live in
`docs/api-contract.md`; rule grammar lives in `docs/rules-spec.md`. Names marked
"(proposed)" do not exist in the repository yet.

> **Operator-proof authority: no person or prompt that instructs an agent can widen what that agent is allowed to do. Every attempt is blocked, alerted and provable.**

## 1. Request flow

```mermaid
flowchart TD
    A[Agent or workflow] -->|1 POST /v1/gate/check| B[Gate]
    B --> C[2 Authenticate agent key and load status]
    C -->|quarantined or unknown| DENY[Deny, alert]
    C --> D[3 Check server approval and pinned definition hash]
    D -->|mismatch or unregistered| DENY
    D --> E[4 Compute effective authority]
    E -->|outside grants, requester scope or task scope| DENY
    E --> F[5 rules.evaluate]
    F -->|deny or deny_always| DENY
    F -->|require_approval| APPROVAL[Create approval request]
    F -->|allow| G[6 Untrusted-context rule]
    G -->|sensitive tool with untrusted content| APPROVAL
    G -->|pass| H[7 Record tool_call and decision in one transaction]
    H --> ALLOW[Issue signed single-use authorization]
    ALLOW --> CONN[Connector presents authorization to /v1/tools/consume]
    CONN --> RUN[Action runs]
    RUN --> REPORT[Execution report to /v1/tools/report]
    APPROVAL --> DECIDE[An Approver decides]
    DECIDE -->|approve| EXC[Single-use exception authorization]
    DECIDE -->|refuse| DENY
    EXC --> CONN
    DENY --> ALERT[Alert and optional quarantine]

    LLM[LLM call] --> PROXY[Existing proxy]
    PROXY --> DET[Detection pipeline]
    DET --> FLAG[Sets untrusted-context flag]
    FLAG --> B
```

Numbered steps are fixed and deterministic. The first failure ends the decision and is
recorded with its reason.

## 2. Trust model

**Trusted:** the gate, the rules engine, the connectors, the database, the signing keys,
the dashboard backend.

**Untrusted:** the agent and its model output, anything a requester types, retrieved
documents, tool outputs, tool names, descriptions and schemas, and every third-party MCP
server.

Two consequences follow.

1. **Requester identity is asserted by the calling application.** Custos does not
   prove it unless the application signs the assertion. A forged high-privilege requester
   still cannot exceed the agent's own grants, because effective authority is an
   intersection. Document this as a limit in every security claim.
2. **Tool metadata is content.** A tool description is scanned like a document, never
   executed and never trusted.

**Two kinds of roles must never be confused.**

| Kind | Examples | What it controls |
| --- | --- | --- |
| Operator roles | Line operator, shift supervisor, call-centre supervisor | What the person instructing the agent may request; feeds requester scope |
| Platform roles | Viewer, Analyst, Approver, Policy Admin, Org Admin | Who may use the Custos dashboard and admin API |

Operator roles exist in business data (`requester_profiles` (proposed)). Platform roles
exist in `admin_users` and are enforced by RBAC. They are not interchangeable.

## 3. Effective authority

A call is allowed only if all of the following hold, in this order.

| Step | Check | Failure outcome |
| --- | --- | --- |
| 1 | Agent is registered and status is `active` | Deny |
| 2 | Tool server is registered and approved | Deny |
| 3 | Tool definition hash equals the pinned hash | Deny and quarantine the definition |
| 4 | Call is inside the agent's grants: tool, action, data scope, limits | Deny |
| 5 | Call is inside the requester's operator scope | Deny |
| 6 | Call is inside the task scope | Deny |
| 7 | `rules.evaluate` returns allow (not deny, deny_always or require_approval) | Deny or approval |
| 8 | When untrusted content entered this turn, the tool is not sensitive, or an approval exists | Deny or approval |

A **deny_always** rule, for example a machine safety limit, cannot be excused by any
exception. A plain **deny** can be excused only by a time-limited exception approved by
a different person. Exceptions never change the agent's grants.

If the gate cannot decide, it denies high-impact actions. Fail-open is allowed only per
low-risk read-only tool and must be explicit. Today no gate exists, so this section is
the contract to build, not a description of running code.

## 4. Signed single-use authorizations

An allowed call returns an authorization. The connector must present it to
`POST /v1/tools/consume` before acting. Consumption is atomic and one-shot.

| Field | Purpose |
| --- | --- |
| version, key_id | Format version and rotatable signing key |
| project_id, agent_id, tool_call_id | Binding to tenant, agent and decision |
| `server.tool` | Exact tool name |
| arguments_hash | SHA-256 of canonical JSON: sorted keys, no insignificant whitespace |
| nonce | Unique per issue; makes replay detectable |
| issued_at, expires_at | Lifetime |
| kind | `normal` or `exception` |
| approval_id | Present only for exceptions |
| signature | HMAC-SHA256 or Ed25519 with the project key |

A replay, a changed argument or an expired token is refused and recorded. The connector
reports what it executed to `POST /v1/tools/report`. An authorization issued but never
consumed, or an execution with no matching authorization, raises a bypass signal (A9).
Bypass is **detected, not prevented**, because a connector that never calls the gate can
still act outside it.

Proposed lifetimes: short for normal authorizations, longer for approved exceptions.
The exact values are an open question in `docs/open-questions.md`; they are not invented
here.

## 5. Tool-layer integrity

| Control | Behaviour |
| --- | --- |
| Registry and allowlist (D1) | Unregistered servers are blocked. Every fetch of a tool list passes an SSRF guard: no private ranges, no cloud-metadata addresses, no unsafe redirects, no non-HTTP schemes |
| Definition scan (D2) | Scans name, description, parameter names, schemas and annotations with the existing normalizer and detector; adds cross-tool reference, sensitive-path and "hide from the user" checks |
| Pinning (D3) | SHA-256 of the full approved definition, checked on every call. A mismatch blocks and quarantines the tool, alerts, and needs re-approval |
| Namespacing (D4) | Every tool is `server.tool`. A description that references another server's tools is flagged and blocked by default |
| Cross-server flow (D5) | Outputs are tagged by source server. A later call to another server whose arguments contain that data is held by a `forbid_flow` rule. MVP uses string or hash matching |
| Per-server credentials (D6) | Each server has its own narrow credential. Tokens not issued for the gate are rejected. No token is forwarded downstream |

Pinning detects a changed definition. It does **not** detect changed server code behind an
unchanged definition. Annotations such as `readOnlyHint` are hints only; Custos takes
risk classes from its own rules.

## 6. Transport and exposure checks

| ID | Check | Where |
| --- | --- | --- |
| E1 | Plain HTTP, credentials in URLs, forwarded `Authorization` headers, secrets in error text | Passive, on traffic through the gate and proxy |
| E2 | Strip tokens and keys before logging or display | `telemetry/logging.py` (extend) |
| E3 | Active scan of servers the organization registered and confirmed it owns: TLS and certificate, downgrade, localhost binding, Origin and Host validation, CORS, security headers, verbose errors; findings by severity | Scanner module (proposed) |

The active scan is Stretch. Scanning is probabilistic and results are findings, not
proofs of safety.

## 7. Platform roles and separation of duties

Draft matrix. Refine labels, keep the constraints.

| Action | Viewer | Analyst | Approver | Policy Admin | Org Admin |
| --- | --- | --- | --- | --- | --- |
| View events, agents, rules, alerts, tools | Yes | Yes | Yes | Yes | Yes |
| Acknowledge alerts, export audit | No | Yes | Yes | Yes | Yes |
| Approve or deny exceptions | No | No | Yes | No | No |
| Approve tool definitions, including re-approval after a change | No | No | Yes | No | No |
| Release a quarantined agent or tool | No | No | Yes | No | No |
| Create and edit agents and grants | No | No | No | Yes | Yes |
| Edit rules and activate a version | No | No | No | Yes | Yes |
| Register tool servers | No | No | No | Yes | Yes |
| Manage API keys | No | No | No | Yes | Yes |
| Manage users and roles | No | No | No | No | Yes |

**Separation of duties, required:**

1. A requester cannot approve their own exception.
2. A rule version is activated by a different user than its author. In a one-admin demo a
   documented bootstrap exception applies, and every use is logged.
3. The Org Admin cannot approve exceptions.
4. Only the one-time bootstrap command creates the first Org Admin and its project. The
   legacy shared token is off by default and rejected in any non-dev configuration.

### 7.1 Admin user schema and migration (C1 resolved)

**Decision, 8 December 2026:** extend `admin_users` in place. Do not add a parallel
identity table. Migration `0002_admin_roles` (proposed) runs on Day 2; Backend A owns it.

| Column | Type | Null | Rule |
| --- | --- | --- | --- |
| `id` | UUID | No | Primary key |
| `project_id` | UUID | Yes | FK `projects.id` `ON DELETE RESTRICT`; required when `status` is not `disabled`; indexed |
| `email` | String(320) | No | Stored lowercase; globally unique |
| `password_hash` | String(255) | Yes | Argon2id via `argon2-cffi` (new pinned dependency: there is no Argon2 in the standard library and hand-rolled password hashing is not acceptable); required when `status='active'` |
| `role` | String(20) | No | `viewer`, `analyst`, `approver`, `policy_admin`, `org_admin` |
| `status` | String(20) | No | `invited`, `active`, `disabled`; default `invited` |
| `created_at` | timestamptz | No | Existing column |

**Constraints and indexes:**

- `role` check over the five values, replacing the `viewer`/`admin` check.
- `status` check over the three values.
- `status = 'disabled' OR project_id IS NOT NULL`.
- `status <> 'active' OR password_hash IS NOT NULL`.
- Indexes on `(project_id, role)` and `(project_id, status)`.
- Unique `email` stays global. One email belongs to one project in the MVP.

**Wire values.** The database and API use lowercase snake_case. The console maps them to
title-case labels. No endpoint accepts both spellings.

**Migration order:**

1. Add `project_id`, `password_hash` and `status` as nullable or defaulted columns.
2. Map `role`: `viewer` → `viewer`; `admin` → `org_admin`.
3. Set every existing row to `disabled` and leave `project_id` null. Old rows have no
   password, so they cannot log in. Keep the rows; do not delete them.
4. Drop the old role check. Add the five-role check and the status check.
5. Add both conditional checks and both indexes. Validate constraints after backfill on
   PostgreSQL; use Alembic batch mode on SQLite.
6. Downgrade is lossy: `org_admin` → `admin`; `analyst`, `approver` and `policy_admin` →
   `viewer`; drop the three new columns.

**Bootstrap.** `python -m custos.bootstrap --email <email> --project-name <name>`
(proposed) is a CLI command, not an endpoint. It requires `BOOTSTRAP_TOKEN`, reads the
password from a prompt or a secret environment variable, and refuses if any row is already
`active`. It creates one project and one `org_admin`, writes an audit row, and never logs
the password or hash. On a database that already has a project, pass `--project-id`
instead; `--project-name` is for a fresh database. It does not seed other roles. The demo
seed creates an Approver separately, because the Org Admin cannot approve exceptions.

**Legacy token.** `ALLOW_LEGACY_ADMIN_TOKEN` defaults to false and may be true only when
`ENV=dev`. Any other combination fails startup. The token code path is removed on Day 10,
after the first Org Admin exists. `BOOTSTRAP_TOKEN`, `ALLOW_LEGACY_ADMIN_TOKEN` and `ENV`
are new settings; Backend A updates `.env.example` with the implementation.

**Scope.** A role is scoped to one project (the organization unit). Environment-scoped
roles wait for F4, which adds environment labels. Until then a project role covers every
environment in that project. Rules and agent grants still limit individual actions. This
limit is repeated in `docs/limitations.md` §5.

## 8. Data model

The signed Day 1 baseline with every column, type, default, constraint and migration
order is [`schema.md`](schema.md). This section keeps the rationale and the table list.

### 8.1 Existing tables (verified in `storage/models.py`)

`admin_users` is the one row shown at its §7.1 target, because the migration is decided.
Today it has only `id`, `email`, `role` (`viewer`/`admin`) and `created_at`.

| Table | Purpose | Key columns | Constraints and indexes | Retention |
| --- | --- | --- | --- | --- |
| `projects` | Tenant | `id`, `name`, `mode`, `fail_mode`, `pinned_system_prompt_hash`, `store_raw_text`, `retention_days`, `archived_at`, `created_at` | Checks on `mode` and `fail_mode` | Business-defined, `retention_days` stored but not enforced |
| `api_keys` | Hashed project keys | `id`, `project_id`, `key_hash`, `label`, `last_used_at`, `revoked_at`, `created_at` | Unique `key_hash`; FK `projects`; index `project_id` | Until revoked, then keep the row |
| `admin_users` | Dashboard users (existing, extend per §7.1) | `id`, `project_id`, `email`, `password_hash`, `role`, `status`, `created_at` | Unique `email`; FK `projects`; five-role and three-status checks; active requires project and password; indexes `(project_id, role)` and `(project_id, status)` | Account lifetime |
| `policies` | Versioned rule sets | `id`, `project_id`, `version`, `policy_yaml`, `active`, `created_by`, `created_at` | Unique `(project_id, version)`; one active per project (partial unique index) | Keep all versions |
| `sessions` | Proxy-side session record | `id`, `project_id`, `external_user_id`, `risk_score`, `status`, `started_at` | Status check `normal`/`watched`/`quarantined`; index `project_id` | Unused today; to be decided |
| `requests` | One proxy request | `id`, `project_id`, `session_id`, `decision`, `inspection_status`, `final_score`, `policy_version`, `detector_versions`, `latency_ms`, `content_hash`, `redacted_text`, `created_at` | Decision and inspection checks; index `(project_id, created_at)` and `session_id` | `retention_days`, not enforced |
| `request_messages` | Per-message provenance | `id`, `request_id`, `project_id`, `position`, `role`, `channel`, `trust_level`, `label_source`, `source_id`, `content_hash`, `normalization_flags` | Unique `(request_id, position)`; channel check; index `request_id`; cascade delete | Follows `requests` |
| `detections` | Category hits | `id`, `request_id`, `message_id`, `layer`, `category`, `score`, `evidence_span`, `detector_version` | Layer check; FK `taxonomy_map.category`; index `request_id`; cascade delete | Follows `requests` |
| `taxonomy_map` | Category to framework map | `category`, `atlas_id`, `owasp_id`, `nist_function` | Primary key `category` | Static config |

### 8.2 Proposed tables

| Table | Purpose | Key columns | Constraints and indexes | Retention |
| --- | --- | --- | --- | --- |
| `agents` (proposed) | Agent identity | `id`, `project_id`, `name`, `owner`, `environment`, `status`, `key_hash`, `created_at` | Unique `(project_id, name)`; status check `active`/`quarantined`/`disabled`; index `project_id` | Until disabled, keep for audit |
| `agent_permissions` (proposed) | Grants | `id`, `project_id`, `agent_id`, `tool_name`, `action`, `data_scope`, `rate_limit`, `value_limit`, `created_by`, `created_at`, `superseded_at` | Partial unique `(agent_id, tool_name, action)` where not superseded; FK `agents`; index `project_id` | Append-only; edit inserts and supersedes |
| `requester_profiles` (proposed) | Operator roles | `id`, `project_id`, `external_id`, `operator_role`, `scopes`, `created_at` | Unique `(project_id, external_id)`; index `project_id` | Account lifetime |
| `tool_calls` (proposed) | Every gate decision | `id`, `project_id`, `agent_id`, `requester_id`, `task_id`, `task_scope`, `tool_name`, `arguments_hash`, `arguments_json`, `decision`, `reason`, `matched_rule_ids`, `created_at`, `prev_hash`, `row_hash` | Index `(project_id, created_at)`, `(agent_id, created_at)`; FKs; hash chain from G3. No `authorization_id`: the link is `tool_authorizations.tool_call_id` | `retention_days`, enforced once a job exists |
| `tool_authorizations` (proposed) | Issued and consumed tokens | `id`, `project_id`, `tool_call_id`, `agent_id`, `arguments_hash`, `nonce`, `kind`, `approval_id`, `key_id`, `issued_at`, `expires_at`, `consumed_at`, `executed_at`, `status` | Unique `nonce`; unique `tool_call_id` for normal calls; index `(agent_id, status)` | Keep for audit |
| `approvals` (proposed) | Exception requests | `id`, `project_id`, `tool_call_id`, `requested_by`, `decider_id`, `status`, `args_hash`, `expires_at`, `created_at`, `decided_at`, `comment`, `prev_hash`, `row_hash` | Status check; `requested_by` is a nullable platform user (null for gate-created requests); conditional `requested_by <> decider_id`; unique `tool_call_id`; index `(project_id, status)` | Keep for audit |
| `tool_servers` (proposed) | Registered servers | `id`, `project_id`, `name`, `url`, `approval_state`, `credential_ref`, `created_at` | Unique `(project_id, name)`; approval check; index `project_id` | Keep |
| `tool_definitions` (proposed) | Pinned definitions | `id`, `project_id`, `server_id`, `name`, `definition_json`, `pinned_hash`, `status`, `approved_by`, `approved_at` | Unique `(server_id, name, pinned_hash)`; index `(project_id, status)` | Keep every approved version |
| `tool_findings` (proposed) | Poisoning and shadowing | `id`, `project_id`, `definition_id`, `type`, `severity`, `evidence`, `created_at` | Index `(project_id, created_at)`; severity check | `retention_days` |
| `alerts` (proposed) | Security notifications | `id`, `project_id`, `severity`, `type`, `ref_type`, `ref_id`, `dedupe_key`, `status`, `created_at`, `acknowledged_by`, `acknowledged_at` | Unique `(project_id, dedupe_key, window)`; index `(project_id, created_at)` | `retention_days` |
| `exposure_findings` (proposed, Stretch) | Active scan results | `id`, `project_id`, `server_id`, `check`, `severity`, `evidence`, `scanned_at` | Index `(server_id, scanned_at)` | `retention_days` |
| `idempotency_keys` (proposed) | Replay protection for mutating endpoints | `id`, `project_id`, `endpoint`, `key`, `request_hash`, `status_code`, `response_json`, `created_at`, `expires_at` | Unique `(project_id, endpoint, key)`; index `expires_at` | 24 hours, cleanup job later |

Every table carries `project_id`, and every query filters by it. For hash-chained audit
(G3), add `prev_hash` and `row_hash` to `requests`, `tool_calls` and `approvals`.

### 8.3 ER diagram

```mermaid
erDiagram
    PROJECTS ||--o{ API_KEYS : has
    PROJECTS ||--o{ POLICIES : has
    PROJECTS ||--o{ REQUESTS : records
    PROJECTS ||--o{ AGENTS : registers
    PROJECTS ||--o{ TOOL_SERVERS : registers
    PROJECTS ||--o{ ALERTS : raises
    PROJECTS ||--o{ REQUESTER_PROFILES : defines
    REQUEST_MESSAGES }o--|| REQUESTS : belongs_to
    DETECTIONS }o--|| REQUESTS : belongs_to
    DETECTIONS }o--|| REQUEST_MESSAGES : locates
    TAXONOMY_MAP ||--o{ DETECTIONS : classifies
    AGENTS ||--o{ AGENT_PERMISSIONS : granted
    AGENTS ||--o{ TOOL_CALLS : proposes
    AGENTS ||--o{ TOOL_AUTHORIZATIONS : receives
    TOOL_CALLS ||--o| TOOL_AUTHORIZATIONS : issues
    TOOL_CALLS ||--o| APPROVALS : requests
    TOOL_SERVERS ||--o{ TOOL_DEFINITIONS : serves
    TOOL_DEFINITIONS ||--o{ TOOL_FINDINGS : flagged
    TOOL_SERVERS ||--o{ EXPOSURE_FINDINGS : scanned
    ADMIN_USERS ||--o{ APPROVALS : decides

    PROJECTS {
        uuid id PK
        string name
        string mode
        string fail_mode
        int retention_days
    }
    AGENTS {
        uuid id PK
        uuid project_id FK
        string name
        string environment
        string status
    }
    AGENT_PERMISSIONS {
        uuid id PK
        uuid agent_id FK
        string tool_name
        string action
        string data_scope
    }
    TOOL_CALLS {
        uuid id PK
        uuid agent_id FK
        string tool_name
        string decision
        string reason
        string row_hash
    }
    TOOL_AUTHORIZATIONS {
        uuid id PK
        uuid tool_call_id FK
        string nonce
        string status
        datetime expires_at
    }
    APPROVALS {
        uuid id PK
        uuid tool_call_id FK
        string status
        datetime expires_at
    }
    TOOL_SERVERS {
        uuid id PK
        string name
        string approval_state
    }
    TOOL_DEFINITIONS {
        uuid id PK
        uuid server_id FK
        string name
        string pinned_hash
    }
    TOOL_FINDINGS {
        uuid id PK
        uuid definition_id FK
        string type
        string severity
    }
    ALERTS {
        uuid id PK
        string severity
        string dedupe_key
        string status
    }
    REQUESTS {
        uuid id PK
        string decision
        string content_hash
        datetime created_at
    }
```

The archived ER diagram and architecture image in `docs/archive/` describe the old
product and are stale. Do not use them.

## 9. Roles to code

- `require_role(...)` dependency (proposed) guards every admin route.
- `core/rbac.py` (proposed) holds the role-to-action map.
- `core/authority.py` (proposed) computes effective authority.
- `core/authorizations.py` (proposed) signs and verifies tokens.
- `core/rules.py` (proposed) evaluates rules.
- `core/toolintegrity/` (proposed) pins and verifies definitions.
- `core/netguard.py` (proposed) blocks unsafe fetch targets.

## 10. Failure behaviour

| Failure | Behaviour | Requirement |
| --- | --- | --- |
| Gate cannot decide (error, timeout, unknown rule) | Deny high-impact actions; record the reason | N1 |
| Audit commit fails with `fail_mode=closed` | Return 503; do not forward | G2 |
| Audit commit fails with `fail_mode=open` | Forward and mark `uninspected`; this is visible, not silent | G2 |
| Signing key missing or rotated | Refuse to issue; refuse unverifiable tokens | A5 |
| Connector unreachable | Authorization expires unconsumed; bypass signal | A9 |
| Webhook delivery fails | Retry with backoff; keep the alert in the dashboard | G1 |
| Clock skew | Reject outside the allowed skew; record it | A5 |
| Database unavailable | Admin API fails closed; gate refuses | N1 |
| Duplicate alert | De-duplicated by key and window | G1 |

## 11. Performance

Added latency of the gate is **to be measured**. The method: replay a fixed request set
through the gate with the database local, then report p50 and p95 added milliseconds and
the sample size. No target figure is promised. Detection weights are PROVISIONAL and are
not a benchmark.

## 12. API surface

The full field-level contract is `docs/api-contract.md`, frozen on Day 1 and mirrored by
`docs/openapi.yaml`. The endpoint groups are: gate and tools, auth, agents, approvals, users, rules
and packs, tool servers and definitions, alerts, events and export, projects and keys.
