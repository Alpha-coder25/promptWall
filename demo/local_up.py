"""Start the full local Custos demo stack with one command.

    python demo/local_up.py            # start on the current demo database
    python demo/local_up.py --reset    # wipe the demo database, seed it again, start

Starts four local processes: the simulated CRM (8100), the simulated mail
service (8101), the alert webhook receiver (8300) and the Custos API with the
console (8000). Press Ctrl+C to stop all of them.
"""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
import time
import urllib.request
from contextlib import ExitStack
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PY = sys.executable
LOGS = ROOT / "demo" / "logs"
DB_URL = "sqlite+aiosqlite:///./demo/live.db"


def run_step(args: list[str]) -> None:
    env = {**os.environ, "DATABASE_URL": DB_URL}
    done = subprocess.run(args, cwd=ROOT, env=env)
    if done.returncode != 0:
        raise SystemExit(f"Command failed: {' '.join(args)}")


def reset() -> None:
    for name in ("demo/live.db", "demo/.demo-keys.json"):
        (ROOT / name).unlink(missing_ok=True)
    run_step([PY, "-m", "alembic", "upgrade", "head"])
    run_step(
        [
            PY,
            "-m",
            "custos.bootstrap",
            "--email",
            "admin@demo.test",
            "--password",
            "custos-demo-password",
        ]
    )
    run_step([PY, "demo/seed_live.py"])


def services() -> list[tuple[str, list[str], dict[str, str], str]]:
    api_env = {
        "ALLOW_PRIVATE_TOOL_SERVERS": "true",
        "TOOL_TRANSPORT": "http",
        "ALERT_WEBHOOK_URL": "http://127.0.0.1:8300/hook",
        "CUSTOS_TOOL_CREDENTIAL_CRM_MAIN": "crm-secret-token",
        "CUSTOS_TOOL_CREDENTIAL_MAIL_MAIN": "mail-secret-token",
    }
    return [
        (
            "crm",
            [PY, "-m", "demo.services.app", "--service", "crm", "--port", "8100"],
            {"CRM_TOKEN": "crm-secret-token", "MAIL_TOKEN": "mail-secret-token"},
            "http://127.0.0.1:8100/state",
        ),
        (
            "mail",
            [PY, "-m", "demo.services.app", "--service", "mail", "--port", "8101"],
            {"MAIL_TOKEN": "mail-secret-token"},
            "http://127.0.0.1:8101/outbox",
        ),
        (
            "hook",
            [PY, "-m", "demo.services.app", "--service", "hook", "--port", "8300"],
            {},
            "http://127.0.0.1:8300/events",
        ),
        (
            "api",
            [PY, "-m", "uvicorn", "custos.main:app", "--host", "127.0.0.1", "--port", "8000"],
            api_env,
            "http://127.0.0.1:8000/healthz",
        ),
    ]


def wait_up(url: str, proc: subprocess.Popen[bytes], name: str, timeout: float = 40.0) -> None:
    deadline = time.time() + timeout
    while time.time() < deadline:
        if proc.poll() is not None:
            print(f"FAIL  {name} stopped early. See demo/logs/{name}.log")
            raise SystemExit(1)
        try:
            with urllib.request.urlopen(url, timeout=2) as response:
                if response.status < 500:
                    return
        except Exception:  # noqa: BLE001 - the service may still be starting
            time.sleep(0.5)
    print(f"FAIL  {name} did not answer {url} in {timeout:.0f}s. See demo/logs/{name}.log")
    raise SystemExit(1)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reset", action="store_true", help="wipe and seed the demo database")
    args = parser.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(line_buffering=True)

    LOGS.mkdir(parents=True, exist_ok=True)
    if args.reset:
        print("Resetting the demo database ...")
        reset()

    procs: dict[str, subprocess.Popen[bytes]] = {}
    try:
        with ExitStack() as stack:
            for name, cmd, extra_env, url in services():
                log = stack.enter_context(open(LOGS / f"{name}.log", "wb"))
                env = {**os.environ, **extra_env}
                procs[name] = subprocess.Popen(
                    cmd, cwd=ROOT, env=env, stdout=log, stderr=subprocess.STDOUT
                )
                wait_up(url, procs[name], name)

            print()
            print("Custos is up locally.")
            print("  Console:   http://127.0.0.1:8000/console")
            print("  Live page: http://127.0.0.1:8000/live")
            print("  API docs:  http://127.0.0.1:8000/docs")
            print("  Health:    http://127.0.0.1:8000/healthz")
            print("  Logins:    policy@demo.test | approver@demo.test | analyst@demo.test")
            print("  Password:  custos-demo-password")
            print(
                "  CRM state: http://127.0.0.1:8100/state      "
                "Mail outbox: http://127.0.0.1:8101/outbox"
            )
            print()
            print("Run the agents in a second terminal:")
            print("  python demo/workflow.py      # scripted 3-agent run, no model key needed")
            print("  python demo/llm_agents.py    # 3 real model calls through free.ai")
            print()
            print("Press Ctrl+C to stop all services.")
            while all(proc.poll() is None for proc in procs.values()):
                time.sleep(0.5)
            print("A service stopped. See demo/logs/ for the reason.")
    except KeyboardInterrupt:
        print("\nStopping ...")
    finally:
        for proc in procs.values():
            if proc.poll() is None:
                proc.terminate()
        for proc in procs.values():
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()


if __name__ == "__main__":
    main()
