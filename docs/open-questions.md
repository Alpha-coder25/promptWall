# Open questions and assumptions

Version 0.3 · 8 December 2026. Each item has a recommended default so work can continue.
Decisions are for Alif (product owner) unless stated.

## 1. Assumptions made in this rewrite

1. Feature IDs, tiers and statuses were taken from the team brief and re-checked against
   the code. Where the code disagreed, the code won and the difference is listed below.
2. "Built" means the implementing code was opened and read on 8 December 2026, not that a
   test proves the behaviour.
3. Day numbers are relative to the team's start. No calendar dates were invented.
4. Rule values in examples are illustrative. They are not business limits.
5. The demo counts are placeholders. The script reports measured values.
6. The console is described as fixture-only because no `api.ts` function calls the network.
7. The archived PNG cannot carry a banner, so `docs/README.md` names it as superseded.
8. No example files were added under `docs/examples/`; the rules spec carries its examples
   inline.
9. The old architecture image and ER diagram describe the old product and are archived as
   stale. The current ER diagram is in `docs/TRD.md`.
10. No source, test, config or frontend source file was edited. Changes are documentation
    only, left uncommitted on branch `docs/agent-action-gate-rewrite`.

## 2. Code and design conflicts found

| # | Conflict | Code today | Target | Recommended default |
| --- | --- | --- | --- | --- |
| C2 | Sessions table | Exists but no repository or route uses it | Task scope and per-session counters | Repurpose for task sessions and counters (B6); do not build a risk model |
| C3 | Policy `mode` | Policy YAML stores `mode`, but `projects.mode` drives decisions | One source of truth | Make policy YAML authoritative and migrate the project column to a default, or drop `mode` from YAML; recommend policy YAML authoritative |
| C4 | Trust level vocabulary | Backend writes `untrusted_external`; frontend type says `untrusted` | One vocabulary | Use backend values and fix the frontend union |
| C5 | Label source vocabulary | Backend writes `default` or `app`; frontend type says `application` | One vocabulary | Use `default`/`app`; fix the frontend union |
| C6 | Health payload | Backend returns `{status, database, version}`; frontend README expected `{status, db}` with no version | One payload | Keep backend names; update the console `health()` type |
| C7 | Sidebar | Sessions and Evaluation are still listed | Hidden from the menu | Remove them in the Frontend H10 task; do not delete the routes yet |
| C8 | Dashboard claim | The old README said the dashboard was not built, but a 13-screen console exists | Accurate description | Describe it as a fixture-only console, as the new README does |
| C9 | ER diagram artifact | `promptwall_er_diagram_v2.html` and the architecture PNG show the old schema | Current schema | Kept in `docs/archive/` and marked stale; current diagram is Mermaid in the TRD |
| C10 | Events export | CSV export exists only in the browser on fixtures | Server export (G5) | Keep the browser export for the demo; add `/admin/export` on the backend |
| C11 | `GET /admin/events` | Returns flat rows, no messages or detections | Detail endpoint for the console | Add `GET /admin/events/{id}` on Day 11 per the API contract |

### Resolved: C1 — role-model migration

**Decision (8 December 2026): extend `admin_users` in place. Do not add a parallel
identity table.** The migration is `0002_admin_roles` (proposed) and runs on Day 2. The
full target schema is in `docs/TRD.md` §7.1.

| Column | Change | Rule |
| --- | --- | --- |
| `project_id` | Add UUID, nullable | FK `projects.id`, `ON DELETE RESTRICT`; required whenever `status` is not `disabled`; indexed |
| `password_hash` | Add String(255), nullable | Argon2id encoded string; required when `status='active'`; null only for `invited` or `disabled` |
| `status` | Add String(20), not null, default `invited` | One of `invited`, `active`, `disabled` |
| `role` | Replace the check | One of `viewer`, `analyst`, `approver`, `policy_admin`, `org_admin` |
| `email` | Keep | Stored lowercase; remains globally unique. One project per email is a documented MVP limit |
| `created_at` | Keep | No change |

**Wire values.** The database and API use lowercase snake_case: `viewer`, `analyst`,
`approver`, `policy_admin`, `org_admin`. The console displays title case. No endpoint
aliases one to the other.

**Migration steps, in order:**

1. Add `project_id`, `password_hash` and `status` as nullable or defaulted columns.
2. Map `role`: `viewer` → `viewer`; `admin` → `org_admin`.
3. Set every existing row to `status='disabled'` with `project_id` null. Old rows have no
   password, so they cannot log in. They are kept, not deleted.
4. Drop the `viewer`/`admin` check and add the five-role check, then the status check.
5. Add `status='disabled' OR project_id IS NOT NULL` and
   `status<>'active' OR password_hash IS NOT NULL`. Add indexes on `(project_id, role)`
   and `(project_id, status)`.
6. Downgrade is lossy and documented: `org_admin` → `admin`; `analyst`, `approver` and
   `policy_admin` → `viewer`; the three new columns are dropped.

**Bootstrap.** A one-time CLI command, not an HTTP endpoint:
`python -m custos.bootstrap --email <email> --project-name <name>` (proposed). It
requires `BOOTSTRAP_TOKEN`, takes the password from a prompt or a secret environment
variable, and refuses if any `admin_users` row is already `active`. It creates the first
project and one `org_admin`, or attaches to an existing project with `--project-id`,
writes an audit row, and never prints the password or hash. It does not seed other roles.
The demo seed creates an Approver separately, because the Org Admin cannot approve
exceptions.

**Legacy token.** `ALLOW_LEGACY_ADMIN_TOKEN` defaults to false. It may be true only when
`ENV=dev`; any other configuration fails startup. The code path is removed on Day 10.

**Scope limits.** Project is the organization unit, so a role is scoped per project.
Environment-scoped roles wait for F4 (Should), which adds environment labels. Until then
a project role covers every environment in that project, and rules and agent grants still
limit actions. Recorded in `docs/limitations.md` §5.

**Alternatives rejected.** Dropping `admin_users` loses history and breaks the documented
F1 extension. Keeping `viewer`/`admin` and mapping at the API cannot express separation of
duties. A `user_memberships` table would allow one email in several projects, but it
diverges from the brief's single `admin_users` extension and is deferred.

## 3. Rename question

The brief requires keeping the name **Custos** for this task. The old PRD said "rename
freely". The name is kept everywhere.

Question: does the team want a product name that reflects governance rather than a wall?
Recommended default: keep Custos for the hackathon and record a rename as post-event
work. Renaming now would break links, the branch name and the console title for no
functional gain.

## 4. Decisions needed before or during Day 1

| # | Question | Recommended default |
| --- | --- | --- |
| Q1 | Authorization lifetimes | Measure connector round-trip first. Normal: short, minutes-scale. Exception: bounded by the approval expiry. Do not publish a number until measured |
| Q2 | Signing algorithm | HMAC-SHA256 per project for the MVP; Ed25519 only if a developer is ahead |
| Q3 | Requester identity assertion | Accept a plain asserted identity in the MVP and document the limit; add an optional signed assertion header if time allows |
| Q4 | Rule packs: files or database | Database as the runtime source, YAML files as seeds and review artifacts |
| Q5 | Definition storage | Store the canonical definition and its hash; redact secret-looking values before storage |
| Q6 | Environment labels | Add an `environment` column to projects and agents rather than a new tenant level |
| Q7 | Quarantine scope | Quarantine the agent, not the whole project; a release requires an Approver |
| Q8 | Bypass signal window | Report unconsumed authorizations after expiry plus a short grace period; measure the grace value |
| Q9 | Alert webhook format | Flat JSON with severity, type, reference and a link; retry with exponential backoff |
| Q10 | Retention enforcement | Out of scope for the 15 days; keep `retention_days` stored and document it as unenforced |
| Q11 | Idempotency storage | One table keyed by tenant and key, with the stored response; prune after the measured window |
| Q12 | Frontend route names | `/agents`, `/tools`, `/users`, `/login`; keep `/policies` as the Rules screen path to avoid churn |
| Q13 | Admin token deprecation | Off by default. Allowed only when `ENV=dev` and `ALLOW_LEGACY_ADMIN_TOKEN=true`; any other combination fails startup. Remove the code path on Day 10, after the bootstrap creates the first Org Admin |
| Q14 | Tool metadata channel | Add `tool_metadata` as the lowest-trust channel (B, Day 9); no ranking above `tool_output` |
| Q15 | OWASP MCP list version | Pin the list used in `docs/threat-model.md` and re-check IDs when the page changes |

## 5. Items that need a measurement, not a decision

| Item | How it will be measured |
| --- | --- |
| Forbidden actions executed | `demo/attack_report.py` (proposed) per scenario |
| Gate added latency | Replay loop, p50 and p95 with sample size |
| Detection quality | Out of scope; no claim until a harness exists |
| Authorization lifetimes | Connector round-trip timing |
| Alert delivery delay | Gate refusal timestamp to alert row timestamp |

## 6. Unverified items

| Item | Why |
| --- | --- |
| Docker Compose start-up | Not run in this documentation task |
| `demo/week1_smoke.py` | Exists but was not run |
| Frontend typecheck and build | Not run in this documentation task |
| Postgres migration run | Tests use SQLite; Postgres was not started |
| Live deployment | Existing Vercel URL was not opened |
| Rule pack values | Illustrative, not approved by a business |
