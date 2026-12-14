# Known limitations

Checked against the code on **14 December 2026**. This file is the source of truth for
limits. Do not describe any item here as protected, complete or guaranteed.

## 1. What is not built

- **The action gate exists as an API, not as an interceptor.** `POST /v1/gate/check`,
  signed authorizations and `POST /v1/tools/consume` are built, but a model can still
  request a tool call and the application can run it without calling the gate.
- **The connector is simulated.** `core/connectors.py` and `POST /v1/tools/invoke` prove
  the server scope, the credential check and the single-use consume. They do not open a
  network connection, do not call a real MCP server and do not read a secret vault. The
  server's `credential_ref` is a name, not a secret store.
- **Real login, built with limits.** Passwords are Argon2id (`argon2-cffi`), and older
  PBKDF2 rows are replaced at the next sign-in. `python -m custos.bootstrap` creates the
  first project and Org Admin once. Every `/admin` route uses `require_role(...)`, and
  mutations need the `X-CSRF-Token` header. The shared `ADMIN_TOKEN` still signs session
  cookies when `SESSION_SECRET` is unset; set `SESSION_SECRET` in production.
- **No password reset or user invitation.** An Org Admin can list users and change a
  role or status, but cannot create a user or set a password. Only the bootstrap command
  sets the first password.
- **The bootstrap command needs migrated tables.** It refuses to run when an active user
  exists. Run `alembic upgrade head` first, and do not run it against a database that
  already has users.
- **Alert delivery, with limits.** A webhook URL and a retry count are settings. The
  background loop sends open alerts and records each attempt; `POST /admin/alerts/dispatch`
  sends on demand. The payload holds identifiers only. There is no email channel and no
  de-duplication across time windows. Two app processes can send the same alert, because
  the loop does not take a lease.
- **Tool-server registry, pinning and scanning, with limits.** A Policy Admin registers a
  server, and discovery fetches its tool list through the SSRF guard. Each definition is
  pinned and scanned, and an Approver approves it. A server can be refreshed on demand and
  deleted. There is no scheduled re-fetch and no real MCP handshake. A scan is heuristic.
- **Business-defined rules, with limits.** `core/rules.py` implements the grammar in
  `docs/rules-spec.md`. A dry run checks a candidate pack against recorded tool calls, and
  rollback creates a new active version. Rate and value counters live in memory and reset
  on restart. The version history is not hash-chained.
- **Classifiers, LLM judge, evaluation harness, streaming, output inspection, extra
  providers, session-risk model.** Out of scope or later.

## 2. Detection limits

- **Heuristics only.** Detection is keyword and pattern based. Paraphrase, novel wording
  and multi-turn setup can pass. The evasion suite covers character obfuscation, not
  semantic paraphrase.
- **English only.** Non-English injections are not covered.
- **Answer manipulation is not detected.** Content that only changes the substance of an
  answer usually contains no pattern.
- **Homoglyph folding is a fixed table.** Only Cyrillic and Greek lookalikes listed in
  `detection/normalize.py` are folded.
- **Base64 and hex decoding is heuristic.** Short or non-printable payloads produce no
  view.
- **Assistant text is scored like user text.** A compromised assistant message in history
  has the same weight as a user message.
- **Tool metadata is scanned with the text heuristics.** There is no separate
  `tool_metadata` channel or dedicated model. A poisoned description that uses new wording
  can pass. The scan reads the name, description and schema descriptions only.
- **Weights and thresholds are PROVISIONAL.** They are hand-chosen in
  `core/scoring.py` and are not a benchmark. No protection rate is claimed.
- **Detection quality is not measured.** There is no evaluation harness in scope, and no
  suite result is presented as proof.

## 3. Enforcement and decision limits

- **Sanitization is best-effort span removal.** Text the detector missed stays in the
  forwarded prompt.
- **External content with no sanitizable span is replaced wholesale.** A real isolation
  store does not exist.
- **The gateway cannot stop an app from acting on a response.** The whole of the current
  protection is the prompt decision.
- **Policy `mode` inside YAML is stored but not enforced.** The decision engine reads the
  project's `mode` column. Changing only `mode` in a policy version has no effect.
- **System messages are never rewritten and never block a request.** A mismatch with the
  pinned hash is recorded as `SYSTEM_PROMPT_MISMATCH`, but there is no alert channel.
- **Labels are trusted if they come from the authenticated app.** Trust can be lowered but
  not raised; a compromised application still controls the label.
- **Fail-open is marked but still forwards.** With `fail_mode=open` and a failed audit
  commit, the request is forwarded with `X-Custos-Inspected: uninspected`.
- **No rate limiting or quotas.** Flooding is bounded only by body and message limits.
- **Retention is a command, not a scheduled job.** `python -m custos.retention` counts
  proxy requests past each project's `retention_days`; `--apply` deletes them. Nothing
  runs it on a schedule. It keeps gate decisions, approvals, authorizations and alerts.

## 4. Audit and operational limits

- **One transaction, but no outbox.** If the process dies between commit and the upstream
  call, the record exists; if the commit fails, the configured fail mode applies.
- **No metrics endpoint.** `inspection_status` is in the database and headers; nothing
  watches the uninspected rate.
- **Admin API is one shared token.** Any holder can create projects, issue keys and rewrite
  policies.
- **Admin events are capped at 500 rows and are not paginated.** No detail endpoint.
- **Evidence previews mask all non-whitespace characters.** Operators see shape and
  offsets, not the triggering phrase, unless `store_raw_text` is on.
- **No key rotation grace period.** Revocation is immediate.
- **SQLite is for demo and tests only.** PostgreSQL is the intended deployment.

## 5. New limits for the planned platform

These apply once the new features exist. They must be repeated beside the matching claim.

- **Poisoning detection is probabilistic.** A novel poisoned definition can pass. Scanning
  is a finding, not a proof. The scan runs at discovery time, not on every fetch.
- **Hash pinning does not catch changed server code.** An unchanged definition can front
  changed behaviour.
- **Requester identity is asserted by the calling application.** Custos does not prove
  it unless the caller signs it. Effective authority limits the damage but does not remove
  the risk.
- **An unregistered tool passes by default.** `core/tool_integrity.verify` denies a
  registered definition that is blocked, pending or changed. When no `tool_definitions`
  row matches the tool, it returns `unknown` and the gate passes. A Policy Admin can set
  `require_registered_tools` on the project; then the gate denies an unregistered tool.
- **The authorization lifetime is a local default.** Normal authorizations live five
  minutes (`core/authorizations.py::NORMAL_TTL`) until `docs/open-questions.md` fixes the
  value. Exception authorizations exist in the model but no route issues one.
- **A shadow tool is blocked by bare name only.** A renamed tool, or one on a server with
  a different bare name, is not caught by the shadowing check.
- **A consume is not idempotent, by design.** A connector that loses the response to a
  successful consume cannot replay it: the token is already `consumed`, so the retry
  returns 409. The connector must treat 409 after a lost response as success.
- **Bypass detection is after the fact.** `POST /v1/tools/consume` stores its
  `execution_id`, and `POST /v1/tools/report` matches a reported execution to it. A report
  with no consumed authorization raises a critical alert. The platform cannot undo the
  action, and a connector that never reports is not seen.
- **The gate stores the idempotency row but nothing clears old rows.** A record expires
  after 24 hours and is replaced on the next call with the same key, but no job deletes
  expired rows from `idempotency_keys`.
- **`Idempotency-Key` is enforced on the gate only.** The agent create and permission
  routes accept the header and ignore it.
- **The untrusted-content flag is asserted by the calling application.** The gate now
  enforces it: untrusted content plus a write or execute grant is held for approval. The
  proxy does not set the flag automatically yet, so an application that sends `false`
  bypasses this rule.
- **Tool sensitivity is inferred from the grant action.** A `write` or `execute` grant is
  sensitive; a `read` grant is not. There is no per-tool sensitivity label yet.
- **Approvals expire after 30 minutes.** The lifetime is a local default, not a
  decision. Nothing notifies an Approver, and no job marks a stale row `expired` until
  someone tries to decide it.
- **An approval does not replay the held call.** The exception token lets the connector
  run the action; the agent must call the gate again for a new decision.
- **Self-approval is checked only when a platform user requested.** The gate creates its
  approvals with no platform requester, because the caller is an agent. The check in
  `core/separation.py` applies to approvals that name a user.
- **Rule activation needs a second person, or the logged demo exception.**
  `POST /admin/rules/activate` calls `core.separation.check_rule_activation`. The
  one-admin demo passes `single_admin_exception`, which logs the use. The author and the
  activator are the same signed-in user in this build, so the exception is the only
  single-user path.
- **Bypass is detected, not prevented.** A connector that skips the consume call can act;
  the platform raises an alert afterwards.
- **No output inspection.** Model responses are not checked for secrets, canaries, PII or
  URLs.
- **Annotations are hints.** `readOnlyHint` and similar fields do not set risk classes;
  Custos's own rules do.
- **Cross-server flow matching trusts the caller.** The `forbid_flow` rule compares the
  asserted `context.source_server` with the target server prefix. A caller that sends no
  source server, or a false one, is not caught. The check is label-based, not data-flow
  proof.
- **A full key compromise breaks authorization authenticity.** Rotatable key IDs reduce the
  window, not the impact.
- **No rollback of completed actions.** Out of scope.
- **Added latency is to be measured.** No target figure is promised.
- **Approvals can be slow.** A pending exception holds the action, and an expired one is
  refused.
- **The frontend is fixture-only today.** It has no API client, no login screen and no
  role-aware shell. The app marks its demo data in the top bar. No screen is wired to the
  backend yet.
- **One dashboard user belongs to one project.** Email is globally unique, so the same
  person cannot hold roles in two projects without a second email.
- **Environment-scoped roles are deferred.** A project role covers every environment until
  F4 adds environment labels. Rules and agent grants still limit individual actions.
- **Legacy admin rows cannot log in.** The role migration maps them to `disabled` because
  they have no password. A new Org Admin must be created through the bootstrap command
  (`python -m custos.bootstrap --email ...`).

## 6. Claims we do not make

- No "prevents all", "unbypassable", "100%", "guarantees protection", "first" or "only".
- No protection percentage, detection rate or latency figure.
- No claim that a kill switch is proven; the drill is Stretch.
- No claim that tool scanning finds every poisoned definition.
