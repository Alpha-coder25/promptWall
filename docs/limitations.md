# Known limitations

Checked against the code on **8 December 2026**. This file is the source of truth for
limits. Do not describe any item here as protected, complete or guaranteed.

## 1. What is not built

- **The action gate.** The agent registry and permission grants exist (`/admin/agents`),
  but nothing intercepts a tool call. A model can still request a tool call and the
  application can still run it unchecked.
- **Signed authorizations, connectors, approvals and quarantine.** No enforcement path
  exists outside the LLM proxy.
- **Real login.** The Day 3 login stub signs a session cookie with PBKDF2 passwords, and
  `require_role(...)` guards the new agent routes. CSRF is not enforced, Argon2id and the
  full role matrix on the older admin routes are not in place, and those routes still use
  the shared `ADMIN_TOKEN`.
- **Alerts and webhooks.** No alert table, route or delivery.
- **Tool-server registry, pinning and scanning.** No outbound fetch, no SSRF guard, no
  definition hashes.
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
- **The gate allows without an authorization token yet.** `POST /v1/gate/check` returns
  a decision, but the signed single-use authorization lands on Day 6. A connector cannot
  be forced to present a token until then.
- **The gate does not check the tool server or the definition hash yet.** Those are steps
  2 and 3 of effective authority and need the tool registry from Day 6. Today the gate
  checks the agent status, the grant, the requester scope and the task scope only.
- **`Idempotency-Key` is not enforced on the gate.** A repeat call is decided again and
  writes a second `tool_calls` row.
- **The untrusted-content flag is recorded, not enforced.** The gate stores
  `context.untrusted_content` in the rule payload and ignores it until Day 12.
- **A held call has no approval row yet.** `needs_approval` is a valid decision, but
  `approval_request` is `null` until Day 7.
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
- **The frontend is fixture-only today.** Sessions and Evaluation are illustrative and must
  be hidden from the menu. No screen is wired to the backend yet.
- **One dashboard user belongs to one project.** Email is globally unique, so the same
  person cannot hold roles in two projects without a second email.
- **Environment-scoped roles are deferred.** A project role covers every environment until
  F4 adds environment labels. Rules and agent grants still limit individual actions.
- **Legacy admin rows cannot log in.** The role migration maps them to `disabled` because
  they have no password. A new Org Admin must be created through the bootstrap command.

## 6. Claims we do not make

- No "prevents all", "unbypassable", "100%", "guarantees protection", "first" or "only".
- No protection percentage, detection rate or latency figure.
- No claim that a kill switch is proven; the drill is Stretch.
- No claim that tool scanning finds every poisoned definition.
