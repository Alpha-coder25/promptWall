# Custos

**Guardian of agent authority.**

Custos is a self-hostable governance and runtime-defence layer for businesses that run
AI agents. It decides what each agent may do, whoever instructs it, using rules the business
writes itself. It watches agents while they work, blocks and halts violations, and reports
them to security staff on a dashboard. It is not a plain threat-detection tool.

Today the repository contains an OpenAI-compatible prompt-injection proxy with a durable
audit trail, an agent registry with permission grants, dashboard login with the role matrix,
the action gate with effective authority, signed single-use authorizations, exception
approvals, agent quarantine and release, and a basic alert list. The React console still
runs on labelled fixture data. Rules, tool pinning, connectors and alert delivery are
specified in `docs/` and not built yet. `docs/implementation-status.md` is the verified list.

> **Operator-proof authority: no person or prompt that instructs an agent can widen what that agent is allowed to do. Every attempt is blocked, alerted and provable.**

## Two reference businesses

The same engine must serve both through different rules, rule packs and connectors, with no
change to the core.

- **Tyre manufacturing factory.** Agents automate machine control, quality assurance and
  anomaly detection. Rules cover setpoint limits, who may override a QA rejection, and
  which agent may stop a machine.
- **Call centre.** Agents and workflows handle customers. Rules cover refund caps, access to
  customer data, script compliance and escalation to a human.

## Status

| Area | State | Where |
| --- | --- | --- |
| Prompt-injection proxy, normalization, heuristics, scoring, decisions | **Built** | `src/custos/` |
| Transactional audit log for proxy requests | **Built** | `core/pipeline.py` |
| Project keys, revocation and tenant isolation | **Built** | `api/auth.py`, `tests/security/` |
| Taxonomy mapping to ATLAS, OWASP and NIST | **Built** | `configs/taxonomy/` |
| React security console on fixture data (12 screens) | **Extend** | `frontend/` |
| Agent registry and permission grants | **Built** | `src/custos/api/routes_agents.py` |
| Action gate, effective authority and idempotent decisions | **Built** | `core/gate.py`, `core/authority.py` |
| Signed single-use authorizations | **Built** | `core/authorizations.py`, `api/routes_tools.py` |
| Exception approvals | **Built** | `core/approvals.py`, `api/routes_approvals.py` |
| Separation of duties | **Built** | `core/separation.py` |
| Argon2id login and one-time bootstrap | **Built** | `core/authn.py`, `bootstrap.py` |
| Role matrix on every admin route, CSRF, user roles | **Built** | `api/auth.py`, `api/routes_admin.py`, `tests/security/test_rbac.py` |
| Agent quarantine and release | **Built** | `api/routes_agents.py`, `core/alerts.py` |
| Untrusted-content rule at the gate | **Built** | `core/untrusted_context.py`, `core/gate.py` |
| Alert list and acknowledgement | **Built**, extend | `api/routes_alerts.py`, `core/alerts.py` |
| Alert webhooks and email delivery | **New** | planned |
| Business rules engine and domain packs | **New** | planned |
| Tool-server registry, definition pinning and scanning | **New** | planned |
| Login stub and role dependency | **Extend** | `core/authn.py`, `core/rbac.py` |
| Attack report for the built scenarios | **Built**, extend | `demo/attack_report.py` |
| End-to-end demo rehearsal | **Built** | `demo/rehearse.py` |
| Agent SDK and connectors | **New** | planned |

The full feature table with IDs and evidence is in `docs/implementation-status.md`.

## Architecture summary

An agent calls `POST /v1/gate/check` before it acts. The gate authenticates the agent,
checks the tool server and its pinned definition, then computes effective authority as the
intersection of the agent's grants, the requester's scope and the task scope. The rules
engine decides allow, deny, deny_always or require_approval. An allowed call receives a
signed, single-use authorization that a connector must burn before running the tool. A held
call creates a pending approval bound to the argument hash; an Approver can then issue a
time-limited exception authorization. A violation blocks the action, can quarantine the
agent and raises an alert. Every decision is recorded.

The existing LLM proxy stays in front of model calls: it inspects prompts, records a
decision before forwarding, and will set the untrusted-context flag the gate reads. Detection
scores content; enforcement decides what is permitted. They are separate modules.

The design, trust model and data model are in `docs/TRD.md`. The API contract is
`docs/api-contract.md`.

## Quickstart

Local development, from the repository root:

```bash
python -m venv .venv
. .venv/bin/activate            # Windows Git Bash: . .venv/Scripts/activate
pip install -e ".[dev]"

export DATABASE_URL="sqlite+aiosqlite:///./custos.db"
export UPSTREAM_BASE_URL="https://api.openai.com/v1"
export UPSTREAM_API_KEY="sk-..."
export ADMIN_TOKEN="local-admin-token"

alembic upgrade head
python -m custos.seed          # demo users (one per role) and two agents
python -m custos.bootstrap --email you@example.com   # first Org Admin, once
uvicorn custos.main:app --reload
```

Run the checks:

```bash
ruff check . && ruff format --check . && mypy && pytest
```

What was actually verified on 14 December 2026: the test suite was run in the existing
virtual environment and reported **274 passed in 95.94s** on SQLite, and `ruff check`
and `mypy src/custos` passed. The attack report was run and reported 0 of 3 forbidden
actions executed; it measures 4 of 10 scenarios. The rehearsal passed all 15 steps. The
Docker Compose stack was not started, so `docker compose up --build` is **not yet verified**.

The OpenAI-compatible proxy, `POST /v1/gate/check` and `POST /v1/tools/consume` are the
request paths today.
Create a project with the admin token to get a key, then point an OpenAI client at `/v1`.
Create an agent with `POST /admin/agents`, grant it tools, and call the gate with the agent
key and send an `Idempotency-Key` header: the gate requires it, so a retry gets the first
decision and a changed request with the same key gets 409. An allowed call returns a
signed authorization; present it to `POST /v1/tools/consume` with the project key, and it
burns once. `GET /healthz` reports API status and database connectivity.

## Repository layout

```text
src/custos/
  api/         proxy and admin routes, auth, schemas
  core/        config, context, channels, policy, pipeline, scoring, decision,
               gate, authority, authorizations, authn, rbac
  detection/   normalize, heuristics, sanitizer, taxonomy
  providers/   OpenAI-compatible adapter with a circuit breaker
  storage/     models, repositories, migrations
  telemetry/   structured JSON logging
configs/       default policy and taxonomy map
tests/         unit, integration, evasion, compatibility, security
demo/          week1_smoke.py, attack_report.py, rehearse.py
frontend/      React console (fixture data)
docs/          PRD, TRD, plans, threat model, status and limits
```

Planned, marked (proposed): `core/rules.py`, `core/toolintegrity/`,
`core/netguard.py`, `connectors/`, `packs/` and `sdk/`.

## Honest limits

- Heuristic detection is English-only, keyword-based and uncalibrated. No protection rate is
  claimed.
- The gate cannot stop an application that does not call it. The gateway does not call the
  gate for model responses today.
- Poisoning scanning will be probabilistic, and hash pinning will not catch changed server
  code.
- Requester identity is asserted by the calling application.
- Bypass will be detected, not prevented.
- No output inspection, no classifier, no streaming.
- The console is fixture-only, has no API client or login screen, and must not be presented
  as live evidence. The app labels its demo data.

See `docs/limitations.md` for the complete list, including current code gaps such as the
shared admin token and the unused `sessions` table.

## Documentation

- `docs/README.md` — index and reading order
- `docs/PRD.md` — problem, users, requirements R1–R13, N1–N5, S1–S4
- `docs/TRD.md` — architecture, trust model, data model, failure behaviour
- `docs/implementation-status.md` — what is Built, Extend or New, with evidence
- `docs/rules-spec.md` — rule grammar and examples
- `docs/api-contract.md` and `docs/openapi.yaml` — the frozen endpoint contract
- `docs/schema.md` — the signed table list and migration plan
- `docs/threat-model.md` — S1–S4, OWASP MCP mapping and platform threats
- `docs/demo-scenarios.md` — two businesses and the attack scenarios
- `docs/demo-runbook.md` — preflight, live order and what to say
- `docs/PLAN.md` and `docs/plans/` — 15-day plan and per-developer plans
- `docs/limitations.md` — every known limit
- `docs/competitive-analysis.md` — positioning, as of December 2026
- `docs/open-questions.md` — assumptions and pending decisions
- `docs/archive/` — superseded documents, kept for history

## License

MIT. See [LICENSE](LICENSE).
