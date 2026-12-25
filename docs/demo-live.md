# Live demo: a multi-agent workflow

The local stack runs Custos against three real HTTP business services. Every tool
call either goes through the gate or is reported as a bypass.

## Start

One command starts and resets all four services:

```bash
python demo/local_up.py --reset
```

It wipes the demo database, seeds the users and agents, then starts the CRM, mail,
hook and API. It prints the URLs and logins. Press Ctrl+C to stop all services.

Or start each service by hand:

```bash
# 1. Database (SQLite file)
python -m alembic upgrade head
python -m custos.bootstrap --email admin@demo.test --password custos-demo-password
python demo/seed_live.py

# 2. Business services
CRM_TOKEN=crm-secret-token MAIL_TOKEN=mail-secret-token python -m demo.services.app --service crm --port 8100
MAIL_TOKEN=mail-secret-token python -m demo.services.app --service mail --port 8101
python -m demo.services.app --service hook --port 8300

# 3. Custos API
ALLOW_PRIVATE_TOOL_SERVERS=true TOOL_TRANSPORT=http \\
ALERT_WEBHOOK_URL=http://127.0.0.1:8300/hook \\
CUSTOS_TOOL_CREDENTIAL_CRM_MAIN=crm-secret-token \\
CUSTOS_TOOL_CREDENTIAL_MAIL_MAIN=mail-secret-token \\
python -m uvicorn custos.main:app --host 127.0.0.1 --port 8000
```

## Run

```bash
python demo/workflow.py
```

Expected: `Measured steps: 33 of 33 passed.` The CRM balance moves from 12000 to 4000,
one real refund row is created, no mail leaves the desk, and the bypass alert is
delivered to the webhook receiver.

## Console

- Read-only live page: http://127.0.0.1:8000/live
- React console (wired to the API): http://127.0.0.1:8000/console

Sign in as `policy@demo.test`, `approver@demo.test` or `analyst@demo.test`
(password `custos-demo-password`).

## Reset

Stop the processes, delete `demo/live.db` and `demo/.demo-keys.json`, then repeat
the start steps.

## Real model

Set `UPSTREAM_BASE_URL` and `UPSTREAM_API_KEY` in `.env` to a real OpenAI-compatible
endpoint. The workflow then also runs the proxy step and checks that the injected
ticket text is blocked or sanitized. Without the key, that step is skipped.

To have the three agents do their work with a real model through the Custos proxy:

```bash
# .env
UPSTREAM_BASE_URL=https://api.free.ai/v1
UPSTREAM_API_KEY=sk-free-...
DEMO_LLM_MODEL=auto
DEMO_TOKEN_BUDGET=25000

python demo/llm_agents.py
```

Get the free.ai key at https://free.ai/account/?tab=api. The key starts with
`sk-free-`. The script stops at once if the key is missing or has the wrong format.

`demo/llm_agents.py` makes three short model calls with `max_tokens` caps (intake
reads the poisoned ticket, refund-bot picks the tool arguments, mail-bot drafts the
reply). The script prints the tokens used for each call and stops before the budget.
One run uses about 1000 to 1500 tokens and 3 requests. The free.ai key allows 30,000
tokens a day, 60 requests a minute and 1000 requests a month, so this fits easily.
The blocked ticket call uses 0 upstream tokens. The key stays in `.env`; do not
share it.