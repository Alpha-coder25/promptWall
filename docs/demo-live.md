# Live demo: a multi-agent workflow

The local stack runs Custos against three real HTTP business services. Every tool
call either goes through the gate or is reported as a bypass.

## Start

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
EOF