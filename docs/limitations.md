# Known limitations

Checked against the code on **13 December 2026**. This file is the source of truth for
limits. Do not describe any item here as protected, complete or guaranteed.

## 1. What is not built

- **The action gate exists as an API, not as an interceptor.** `POST /v1/gate/check`,
  signed authorizations and `POST /v1/tools/consume` are built, but a model can still
  request a tool call and the application can run it without calling the gate.
- **Connectors, approvals and quarantine.** No connector broker, no approval rows and no
  agent quarantine route yet.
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
- **Alerts and webhooks.** No alert table, route or delivery.
- **Tool-server registry, pinning and scanning.** The tables exist and the gate compares
  a registered definition with its pinned hash, but there is no outbound fetch, no SSRF
  guard, no scan and no route to register a server or approve a definition.
- **Business-defined rules.** Policy YAML supports mode, refusal text, placeholder and
  thresholds only.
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
- **Tool metadata is not scanned yet.** There is no `tool_metadata` channel. A poisoned
  tool description is not inspected.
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
- **No retention job.** `retention_days` is stored and never enforced.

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
  is a finding, not a proof.
- **Hash pinning does not catch changed server code.** An unchanged definition can front
  changed behaviour.
- **Requester identity is asserted by the calling application.** Custos does not prove
  it unless the caller signs it. Effective authority limits the damage but does not remove
  the risk.
- **An unregistered tool is not blocked.** The gate blocks a registered definition whose
  hash differs from its pinned hash and marks that definition `blocked`. When no
  `tool_definitions` row matches the tool, the local stub passes: registry-wide blocking
  needs Backend B's `core.tool_integrity.verify`. Step 2 (registered and approved server)
  is therefore not enforced yet.
- **The authorization lifetime is a local default.** Normal authorizations live five
  minutes (`core/authorizations.py::NORMAL_TTL`) until `docs/open-questions.md` fixes the
  value. Exception authorizations exist in the model but no route issues one.
- **A consume is not idempotent, by design.** A connector that loses the response to a
  successful consume cannot replay it: the token is already `consumed`, so the retry
  returns 409. The connector must treat 409 after a lost response as success.
- **`execution_id` is not stored.** `POST /v1/tools/consume` returns a fresh UUID, but
  nothing stores it until `POST /v1/tools/report` is built.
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
- **The rule-activation check has no route yet.** `core.separation.check_rule_activation`
  is tested and ready, but `POST /admin/rules/{version}/activate` belongs to Backend B
  and is still proposed.
- **Bypass is detected, not prevented.** A connector that skips the consume call can act;
  the platform raises an alert afterwards.
- **No output inspection.** Model responses are not checked for secrets, canaries, PII or
  URLs.
- **Annotations are hints.** `readOnlyHint` and similar fields do not set risk classes;
  Custos's own rules do.
- **Cross-server flow matching is string or hash based.** Encoded or transformed data can
  pass.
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
