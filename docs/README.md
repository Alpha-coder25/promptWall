# Custos documentation

**Guardian of agent authority.**

Version 0.3 · 8 December 2026. This index is the entry point. The repository `README.md`
is the short front page and links here.

## Reading order

1. `../README.md` — what Custos is and its current state.
2. `PRD.md` — problem, users, requirements and scope.
3. `implementation-status.md` — what is Built, Extend or New, with evidence.
4. `TRD.md` — architecture, trust model, data model and failure behaviour.
5. `rules-spec.md` — rule grammar and worked examples.
6. `api-contract.md` and `openapi.yaml` — the frozen endpoints, fields, errors, roles and
   idempotency.
7. `schema.md` — the signed Day 1 table list and migrations.
8. `threat-model.md` — S1–S4, OWASP MCP mapping and platform threats.
9. `demo-scenarios.md` — the two businesses and every demo scenario.
10. `PLAN.md` and `plans/` — the 15-day plan and per-developer plans.
11. `limitations.md` — every known limit.
12. `competitive-analysis.md` — market positioning, as of December 2026.
13. `open-questions.md` — assumptions and decisions the team must take.
14. `archive/` — superseded documents, kept for history.

## Source of truth

| Question | Document |
| --- | --- |
| What are we building and why? | `PRD.md` |
| Does this feature exist? | `implementation-status.md` |
| How does it work? | `TRD.md` |
| How do I write a rule? | `rules-spec.md` |
| What does the API return? | `api-contract.md`, `openapi.yaml` |
| What tables and columns exist? | `schema.md` |
| What threat does this control address? | `threat-model.md` |
| What does the demo show? | `demo-scenarios.md` |
| Who builds what, and when? | `PLAN.md`, `plans/` |
| What is not guaranteed? | `limitations.md` |
| How do we position it? | `competitive-analysis.md` |
| What is still undecided? | `open-questions.md` |

## Document list

| Path | Purpose |
| --- | --- |
| `PRD.md` | Product requirements, version 0.3 |
| `TRD.md` | Technical design and data model |
| `implementation-status.md` | Verified status for every feature ID A1–I4 |
| `rules-spec.md` | Rule grammar, operators, precedence, versioning, packs |
| `api-contract.md` | Frozen API contract (version 1.0) |
| `openapi.yaml` | Frozen OpenAPI 3.0.3 contract, checked against the app |
| `schema.md` | Signed column-level table list and migration plan |
| `threat-model.md` | Security requirements, controls, residual risk and tests |
| `competitive-analysis.md` | Sampled market review and positioning |
| `demo-scenarios.md` | Two businesses, ten scenarios, count report format |
| `PLAN.md` | Schedule, interfaces, milestones, risks, cut order |
| `plans/backend-a.md` | Gate, authority and identity |
| `plans/backend-b.md` | Rules, tool integrity, connectors and alerts |
| `plans/frontend.md` | Console wiring and new screens |
| `limitations.md` | Current and planned limits |
| `open-questions.md` | Assumptions, conflicts and pending decisions |
| `archive/` | Superseded documents and stale artifacts |

## Conventions

- IDs are stable: requirements R1–R13, non-functional N1–N5, security S1–S4, features
  A1–I4, demo scenarios DS1–DS10, platform threats P1–P11.
- Tiers are M (Must), S (Should), X (Stretch).
- Status is Built, Extend or New, and every Built claim cites a file.
- Names marked "(proposed)" do not exist in the code yet.
- The tagline is "Guardian of agent authority." and appears with the name in `README.md`,
  `PRD.md`, `PLAN.md` and this index.
- The selling point appears verbatim in `README.md`, `PRD.md`, `PLAN.md` and
  `competitive-analysis.md`.
- No protection percentage or latency figure is claimed anywhere. Counts are to be
  measured by the demo scripts.

## Archived documents

These files were written before the project was renamed from PromptWall to Custos, which
is why their filenames and contents keep the old name. They are history, not current
documentation.

`archive/promptwall-prd-trd-v0.2.md`, `archive/promptwall-build-prompts.md`,
`archive/promptwall_er_diagram_v2.html` and `archive/promptwall_architecture_v2.png`
describe the earlier prompt-injection gateway. They are stale. Do not use them as a
description of the current product or schema. The PNG cannot carry a banner; this note is
its superseded marker.
