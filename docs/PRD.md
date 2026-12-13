# Custos PRD

**Guardian of agent authority.**

Version 0.3 · 8 December 2026 · Owner: Alif (Backend A) · Status: draft for the build

This document is the source of truth for the problem, the users, the requirements and
the scope. It does not describe implementation detail; see `docs/TRD.md` for that.

## 1. Summary

Custos is a governance and runtime-defence layer for businesses that run AI agents.
It decides what each agent may do, whoever instructs it. Each business writes its own
rules. The platform watches agents while they work, blocks and halts violations, and
reports them to security staff on a dashboard. It is not a plain threat-detection tool.

> **Operator-proof authority: no person or prompt that instructs an agent can widen what that agent is allowed to do. Every attempt is blocked, alerted and provable.**

Custos began as a prompt-injection gateway. Only its first stage is built. The team
has pivoted to the agent governance platform described here, and the existing detection
core becomes one component of it.

## 2. The problem

Businesses now let AI agents call tools, change records and, in some cases, control
machines. The agent acts with the authority it was given, not with the authority the
current task needs. Three failures follow:

1. **The authorization gap.** Agents inherit the permissions of whoever they act for.
   Okta describes this as the core agent-authorization problem. A high-privilege operator
   can therefore widen what the agent can do by asking for it. A prompt injection can do
   the same.
2. **No deterministic enforcement point.** Prompt-level guardrails inspect text. They do
   not decide whether an action is permitted, and they cannot stop an agent that was
   instructed to act.
3. **No proof.** Security teams cannot show that a control worked, who widened access, or
   which action was blocked.

## 3. Users and the two reference businesses

| User | What they need |
| --- | --- |
| Security officer | See violations and blocked actions, receive alerts, approve or refuse exceptions, release a quarantined agent |
| Platform administrator | Register agents, set grants, edit rules, register tool servers and approve definitions |
| Business rule author (non-developer) | Add and edit rules in plain language without changing code |
| Agent developer | A short SDK and connector interface instead of bespoke enforcement code |
| Line operator or supervisor | Do their job through agents without being able to exceed the rules |

Two reference businesses are used throughout the documentation and the demo. The same
engine must serve both through different rules, packs and connectors, with no change to
the core.

**Tyre manufacturing factory.** Agents automate parts of machine control, quality
assurance and anomaly detection. Typical rules: setpoint limits, who may override a
quality-assurance rejection, which agent may stop a machine.

**Call centre.** Agents and automated workflows handle customers. Typical rules: refund
caps, access to customer data, script compliance, escalation to a human.

## 4. Goals and non-goals

**Goals.** Block actions outside an agent's authority even when a human controller
forces them. Make every decision attributable and tamper-evident. Let non-developers own
the rules. Stay vendor-neutral and self-hostable. Support both an LLM proxy and an action
gate.

**Non-goals.** A classifier or LLM judge. Streaming. An evaluation harness presented as
proof. Extra LLM providers. Rollback of completed actions. Output inspection. A full
session-risk model. Preventing every bypass. Replacing the business's own systems of
record.

## 5. Requirements

### Functional requirements

Tiers: **M** Must, **S** Should, **X** Stretch.

| ID | Requirement | Tier | Features |
| --- | --- | --- | --- |
| R1 | Agent registry: identity, owner, environment, credentials. Unregistered agents get nothing. | M | A1, H2 |
| R2 | Agent permission model: allowed tools, actions, data scopes, rate and value limits. Default deny. | M | A2, H2 |
| R3 | Enforcement independent of the instructor: a human override cannot widen permissions. | M | A4, F3 |
| R4 | Action interception: every tool, API and machine command passes a gate before it runs. | M | A3, A6 |
| R5 | Block and halt: block the action, halt or quarantine the task, record the decision. | M | A8, G2 |
| R6 | Alerting: dashboard and webhook (email optional), with severity and de-duplication. | M | G1, H6 |
| R7 | Role-based access control across Viewer, Analyst, Approver, Policy Admin and Org Admin. Real login, not a shared token. | M | F1, F2, H8 |
| R8 | Business-defined rules, versioned and testable, without code changes. | M | B1, B2, H5 |
| R9 | Runtime rule monitoring during the run, not only at the start. | S | B6 |
| R10 | Threat defence: detect prompt injection, indirect injection, tool abuse, data exfiltration and privilege escalation. | M | C2, C5, D2, D3 |
| R11 | Monitoring dashboard: agent status, violations, blocked actions, approvals, compliance, audit export. | M | H1, H4, H7, G5 |
| R12 | Adaptability: domain rule packs and custom connectors. | S | B5, I1, I4 |
| R13 | Tamper-evident audit: durable decisions and recorded rule and permission changes. | M | G2, G3 |

### Non-functional requirements

| ID | Requirement | Tier |
| --- | --- | --- |
| N1 | Fail-safe by default: if the gate cannot decide, high-impact actions are blocked. | M |
| N2 | Multi-tenant isolation: every query is scoped to one organization. | M |
| N3 | Low added latency. To be measured; no figure is promised. | S |
| N4 | Self-hostable with no required vendor service. | M |
| N5 | Honest claims: counts only, and each security claim states its limit. | M |

### Security requirements

| ID | Requirement | Controls | Tier | Features |
| --- | --- | --- | --- | --- |
| S1 | Prompt injection and confused deputy | Existing detector, provenance, untrusted-context rule, effective authority as an intersection, no token passthrough | M | C1–C5, A4 |
| S2 | Tool poisoning, rug pulls and shadowing | Scan the whole definition, pin a SHA-256, block and re-approve on change, namespace as `server.tool` | M | D2, D3, D4 |
| S3 | Cross-server and metadata tampering | Server allowlist, per-server credentials, cross-server flow rules, pinned metadata, versioned policies, hash-chained audit | S | D1, D5, D6, G3 |
| S4 | Transport and header exposure | Passive checks, redaction, SSRF guard, optional active scan of owned servers | S | E1, E2, E3, D1 |

## 6. Feature catalogue

Every feature carries the same ID and tier in `docs/implementation-status.md`, the plans
and `docs/TRD.md`. Names marked "(proposed)" do not exist yet.

### A. Gate and enforcement

| ID | Feature | Tier | Status today |
| --- | --- | --- | --- |
| A1 | Agent registry | M | New |
| A2 | Permission grants | M | New |
| A3 | Gate check API | M | New |
| A4 | Effective-authority check | M | New |
| A5 | Signed single-use authorizations | M | New |
| A6 | Connector and credential broker | M | New |
| A7 | Exception approvals | M | New |
| A8 | Block, halt and quarantine | M | New |
| A9 | Bypass detection | S | New |

### B. Rules engine

| ID | Feature | Tier | Status today |
| --- | --- | --- | --- |
| B1 | Business rules | M | Extend |
| B2 | Validation and versioning | M | Extend |
| B3 | Dry-run and simulate | X | New |
| B4 | Rollback | X | Extend |
| B5 | Domain rule packs | S | New |
| B6 | Runtime rule monitoring | S (counters), X (sequences) | New |

### C. Content threats

| ID | Feature | Tier | Status today |
| --- | --- | --- | --- |
| C1 | Reversible normalization | M | Built |
| C2 | Heuristic detection | M | Built, extend |
| C3 | Provenance and channels | M | Built, extend |
| C4 | Sanitize or isolate | M | Built |
| C5 | Untrusted-context rule | M | New |
| C6 | Scoring and modes | M | Built |
| C7 | LLM proxy | M | Built |

### D. Tool-layer integrity

| ID | Feature | Tier | Status today |
| --- | --- | --- | --- |
| D1 | Tool-server registry and allowlist | M | New |
| D2 | Definition scan | S | New |
| D3 | Definition pinning | M | New |
| D4 | Namespacing | S | New |
| D5 | Cross-server flow rules | S | New |
| D6 | Per-server scoped credentials | M | New |

### E. Transport and exposure

| ID | Feature | Tier | Status today |
| --- | --- | --- | --- |
| E1 | Passive checks | S | New |
| E2 | Secret redaction | S | Extend |
| E3 | Active posture scan | X | New |

### F. People and roles

| ID | Feature | Tier | Status today |
| --- | --- | --- | --- |
| F1 | Real login | M | Extend |
| F2 | Role permission matrix | M | New |
| F3 | Separation of duties | M | New |
| F4 | Tenants and environments | S | Extend |

### G. Alerts and audit

| ID | Feature | Tier | Status today |
| --- | --- | --- | --- |
| G1 | Alert engine | M | New |
| G2 | Transactional audit log | M | Built, extend |
| G3 | Hash-chained audit | S | New |
| G4 | Taxonomy mapping | M | Built, extend |
| G5 | Export | S | Extend |

### H. Dashboard

| ID | Screen | Tier | Status today |
| --- | --- | --- | --- |
| H1 | Overview | M | Extend (fixture) |
| H2 | Agents | M | New |
| H3 | Tools and servers | M | New |
| H4 | Approvals | M | Extend (fixture) |
| H5 | Rules | M | Extend (fixture) |
| H6 | Alerts | M | Extend (fixture) |
| H7 | Events and investigation | S | Extend (fixture) |
| H8 | Users and roles | M | New |
| H9 | Transport findings | X | New |
| H10 | Other existing screens | Keep or trim | Extend |

### I. Adaptability and demonstration

| ID | Feature | Tier | Status today |
| --- | --- | --- | --- |
| I1 | Custom connectors | S | New |
| I2 | Agent-side SDK | S | New |
| I3 | Attack demo scripts | M | New |
| I4 | Two scenario packs | S | New |

## 7. Traceability to demo scenarios

Scenario IDs are defined in `docs/demo-scenarios.md`. Every functional and security
requirement maps to at least one scenario.

| Requirement | Scenarios |
| --- | --- |
| R1 | DS1, DS9 |
| R2 | DS1, DS2, DS6 |
| R3 | DS1, DS9 |
| R4 | DS1, DS5 |
| R5 | DS1, DS3, DS5 |
| R6 | DS1, DS3, DS7 |
| R7 | DS9 |
| R8 | DS2, DS6 |
| R9 | DS6 |
| R10 | DS2, DS3, DS4, DS5, DS6, DS7, DS8 |
| R11 | DS1, DS9 |
| R12 | DS6, DS9 |
| R13 | DS1, DS5 |
| N1 | DS1, DS5 |
| N2 | DS9 |
| N3 | DS10 (measured, not promised) |
| N4 | DS9 |
| N5 | all |
| S1 | DS1, DS2 |
| S2 | DS3, DS4, DS5 |
| S3 | DS5, DS6, DS7 |
| S4 | DS7, DS8 |

## 8. Success measures

These are counts to be produced by the demo and test scripts. No value is invented here.

| Measure | Target | How it is measured |
| --- | --- | --- |
| Forbidden actions executed | 0 of N attempts | Attack script counts allowed and blocked calls per scenario; N is the number of attempts in the script and is to be measured |
| Blocked action alert latency | to be measured | Timestamp difference between gate refusal and alert row, from the demo run |
| Authorization replay refusals | N of N replays | Test prints accepted and refused replays |
| Changed-argument refusals | N of N | Same script, one attempt per changed field |
| Quarantined agent refused | N of N calls | Script calls a quarantined agent and counts refusals |
| Privilege widening attempts stopped | N of N | Script forces a high-role requester to exceed the agent's grants |
| Gate added latency | to be measured | p50 and p95 over a replay loop; harness not built yet |
| Detection quality | to be measured | Evaluation suite is out of scope and is not presented as proof |

## 9. Risks

| Risk | Mitigation |
| --- | --- |
| Backend A is the critical path | Tables by Day 2, auth stub Day 3, gate Day 5, interfaces stubbed before then |
| Interface drift between the three developers | Written contract, cross-review, contract changes by pull request only |
| Frontend blocks on missing endpoints | Fixture layer stays; screens switch over as endpoints land |
| Scope creep | Feature freeze at the end of Day 12; cut order documented |
| Overclaiming | Counts only; every claim states what is not guaranteed |
| Detection is heuristic and English-only | Documented limit; gate does not rely on detection alone |
| A connector can skip the consume call | Detected as a bypass signal; documented as detected, not prevented |

## 10. Glossary

| Term | Meaning |
| --- | --- |
| Agent | A software actor that calls tools on behalf of a business |
| Requester | The person or system that instructs the agent |
| Operator role | A business role such as shift supervisor; feeds requester scope |
| Platform role | A Custos dashboard role such as Approver |
| Grant | A permission attached to an agent |
| Effective authority | The intersection of agent grants, requester scope and task scope |
| Gate | The deterministic enforcement point that decides on a proposed action |
| Authorization | A signed, single-use token bound to one tool call and its arguments |
| Exception | A time-limited approval that excuses one plain deny |
| `deny_always` | A rule outcome no exception can excuse |
| Quarantine | A state in which further gate calls from an agent are refused |
| Confused deputy | An agent with legitimate authority tricked into acting for someone who lacks it |
| Rug pull | A tool definition that changes after it was approved |
| Shadowing | One server's description steering use of another server's tools |
| Rule pack | A set of rules and tool templates for one domain |
