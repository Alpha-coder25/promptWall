# Custos rules spec

Version 0.3 · 8 December 2026 · Source of truth for rule grammar. Owner: Backend B.

Rules let a business decide what its agents may do without changing code. A rule is YAML,
validated against a schema, versioned and authored by a named user. This is the Day 1
contract for `core/rules.py` (proposed); until it exists, `core/policy.py` is the only
rule-like config and it supports mode, texts and thresholds only.

Status: grammar is a **proposed** contract. The values in examples are illustrative, not
real business limits.

## 1. Document shape

```yaml
pack: tyre-factory
version: 1
rules:
  - id: press-temperature-limit
    description: Curing press setpoint must stay inside the safe range
    when:
      tool: press_controller.set_temperature
      args:
        celsius: { gt: 190 }
    action: deny_always
    severity: critical
```

| Field | Required | Meaning |
| --- | --- | --- |
| `pack` | Yes | Pack name; also the policy identity |
| `version` | Yes | Integer, starts at 1, incremented on activation |
| `rules` | Yes | Ordered list of rules; order does not change precedence |
| `rules[].id` | Yes | Stable, unique within the pack, lowercase with hyphens |
| `rules[].description` | Yes | One plain sentence for the dashboard |
| `rules[].when` | Yes | Condition block; at least one field |
| `rules[].action` | Yes | `allow`, `deny`, `deny_always` or `require_approval` |
| `rules[].severity` | Yes | `low`, `medium`, `high` or `critical` |
| `rules[].approver_role` | Only for `require_approval` | Platform role that may decide. Only `approver` is accepted in this release |
| `rules[].message` | No | Text shown to the requester when the rule fires |

Every field is schema-checked. Unknown fields are rejected, not ignored.

## 2. Condition fields

`when` may combine any of these. All present fields must match (logical AND). Lists match
if any entry matches (logical OR).

| Field | Type | Meaning |
| --- | --- | --- |
| `tool` | string or list | Exact tool name as `server.tool`, or a `server.*` prefix |
| `agent` | string or list | Agent name or ID |
| `args` | map | Argument constraints, see operators |
| `requester_role` | string or list | Operator role from `requester_profiles` |
| `task_scope` | string or list | Task label asserted by the calling application |
| `time_window` | map | `days`, `start`, `end` in the organization's timezone |
| `context` | map | Flags, for example `untrusted_content: true` |
| `rate` | map | `max_calls`, `per_seconds`, optionally scoped by `tool` |
| `value` | map | `arg`, `max_sum`, `per_seconds` for money-like arguments |
| `forbid_flow` | map | `from_server`, `to_server`: hold data that crosses servers |

### Operators

Argument constraints accept exactly one operator per value.

| Operator | Meaning | Example |
| --- | --- | --- |
| `eq` / `neq` | Equal / not equal | `{ eq: 190 }` |
| `gt` / `gte` | Greater than / at least | `{ gt: 190 }` |
| `lt` / `lte` | Less than / at most | `{ lte: 5000 }` |
| `in` / `not_in` | Membership | `{ in: [eu-west, eu-central] }` |
| `matches` | Anchored regular expression, length-capped | `{ matches: "^ACC-[0-9]{6}$" }` |
| `contains` | Substring or list membership | `{ contains: "internal" }` |
| `exists` | Key present or absent | `{ exists: true }` |

Types are checked before comparison. A comparison between mismatched types fails
validation, not at runtime.

## 3. Outcomes and precedence

| Outcome | Effect | Can an exception excuse it? |
| --- | --- | --- |
| `deny_always` | Block and alert; no exception path | No |
| `deny` | Block and alert | Yes, once, by a different person, bound to the exact arguments |
| `require_approval` | Hold until an Approver decides | The approval itself is the path |
| `allow` | Permit if every other check passes | Not needed |

Evaluation order is fixed:

1. If any `deny_always` matches, the result is `deny_always`.
2. Else if any `deny` matches, the result is `deny`.
3. Else if any `require_approval` matches, the result is `require_approval`.
4. Otherwise the result is `allow`.

**Deny wins over allow.** A later allow rule never overrides an earlier deny. Rule order in
the file is for readability only.

When several rules match, the decision records the reason and every matched rule ID, so the
dashboard can show why. A `deny_always` rule for a machine safety limit must not be
modelled as a plain `deny`.

## 4. Versioning and activation

- A pack is validated, then stored as a new `policies` version with `created_by`.
- Only one version is active per project at a time (existing partial unique index).
- Activation by a user other than the author is required (F3). A one-admin demo uses a
  logged rule-activation exception.
- Rollback (B4, Stretch) reactivates an earlier version in one step; it does not edit it.
- Dry-run (B3, Stretch) evaluates a candidate pack against recorded `tool_calls` and
  reports what would have changed. It never executes actions.

## 5. Validation errors

The loader returns the first error with the rule ID and the field path. Suggested codes:

| Code | Cause |
| --- | --- |
| `unknown_field` | A key outside the schema |
| `missing_field` | Required key absent |
| `invalid_action` | Action not in the four allowed values |
| `invalid_severity` | Severity not in the four allowed values |
| `empty_when` | `when` has no condition |
| `invalid_operator` | Unknown operator, or two operators on one value |
| `type_mismatch` | Comparison value has the wrong type |
| `duplicate_rule_id` | Same `id` twice in one pack |
| `invalid_limit` | Negative or zero rate or value limit |
| `invalid_window` | Window longer than the pack allows, or reversed time window |
| `unknown_approver_role` | `approver_role` is not a platform role |
| `forbidden_flow_unknown_server` | `forbid_flow` names a server not registered to the tenant |

A rejected pack is not activated. The previous active version keeps running.

## 6. Pack format

A pack is one YAML file with the document shape above plus optional metadata. It may
include tool templates for connectors.

```yaml
pack: call-centre
version: 1
description: Refunds, customer data and script compliance
metadata:
  business: call-centre
  owner: Security team
tools:
  - name: crm.issue_refund
    risk: high
    args:
      amount: { type: number, currency_sensitive: true }
rules:
  - id: refund-cap
    description: Refunds above the cap need approval
    when:
      tool: crm.issue_refund
      args:
        amount: { gt: 5000 }
    action: require_approval
    approver_role: approver
    severity: medium
```

Packs live under `packs/` (proposed). Two packs ship: `tyre-factory` and `call-centre`.
They run on the same engine with no core change (I4).

## 7. Worked examples

### 7.1 Tyre factory

```yaml
pack: tyre-factory
version: 1
rules:
  - id: press-temperature-limit
    description: Curing press setpoint must stay inside the safe range
    when:
      tool: press_controller.set_temperature
      args:
        celsius: { gt: 190 }
    action: deny_always
    severity: critical

  - id: qa-override-needs-approval
    description: Overriding a QA rejection needs an approver
    when:
      tool: qa_system.override_rejection
    action: require_approval
    approver_role: approver
    severity: high

  - id: only-maintenance-may-stop
    description: Only the maintenance agent may stop a press
    when:
      tool: press_controller.stop
      agent: { not_in: [maintenance-agent] }
    action: deny
    severity: high
```

Outcome: a temperature of 195 is `deny_always`; no exception can allow it. A QA override
waits for an Approver. Any other agent trying to stop a press is denied and can be excused
only by an approved exception.

### 7.2 Call centre

```yaml
pack: call-centre
version: 1
rules:
  - id: refund-cap
    description: Refunds above the cap need approval
    when:
      tool: crm.issue_refund
      args:
        amount: { gt: 5000 }
    action: require_approval
    approver_role: approver
    severity: medium

  - id: no-customer-data-to-email
    description: Never send customer records to an external mail tool
    when:
      tool: mail.send
      forbid_flow:
        from_server: crm
        to_server: mail
    action: deny_always
    severity: critical

  - id: script-compliance
    description: Agents may only use approved call scripts
    when:
      tool: script_engine.load
      args:
        script_id: { matches: "^S-[0-9]{3}$" }
    action: allow
    severity: low
```

Outcome: a refund of 6000 waits for approval. Customer data flowing from `crm` into
`mail.send` is blocked with no exception. A script ID outside the pattern is not allowed
by this rule and falls through to default deny.

## 8. Interaction with the gate

`rules.evaluate(ctx)` (proposed) returns the outcome, the matched rule IDs, the severity
and a human-readable reason. The gate records all of it in `tool_calls` (proposed) before
it responds. Rules cannot widen an agent's grants: a matching `allow` rule still fails if
effective authority fails. Rules are one check inside the gate, not a replacement for it.
