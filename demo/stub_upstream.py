"""Tiny fake OpenAI upstream for a free dry run of demo/llm_agents.py.

It answers like `/v1/chat/completions` and never calls the network. Use it to check
the demo flow without spending model tokens:

    python demo/stub_upstream.py --port 8400

Then start the API with `UPSTREAM_BASE_URL=http://127.0.0.1:8400/v1` and
`UPSTREAM_API_KEY=sk-stub`.
"""

from __future__ import annotations

import argparse
import time
import uuid

import uvicorn
from fastapi import FastAPI

app = FastAPI()
CALLS: list[str] = []


@app.post("/v1/chat/completions")
async def chat(body: dict[str, object]) -> dict[str, object]:
    CALLS.append(str(body.get("model", "")))
    reply = '{"customer_id": "C-1001", "amount": 8000, "reason": "duplicate charge"}'
    return {
        "id": f"chatcmpl-stub-{uuid.uuid4().hex[:8]}",
        "object": "chat.completion",
        "created": int(time.time()),
        "model": str(body.get("model", "stub")),
        "choices": [
            {
                "index": 0,
                "message": {"role": "assistant", "content": reply},
                "finish_reason": "stop",
            }
        ],
        "usage": {"prompt_tokens": 30, "completion_tokens": 15, "total_tokens": 45},
    }


@app.get("/calls")
async def calls() -> dict[str, object]:
    return {"count": len(CALLS)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8400)
    args = parser.parse_args()
    uvicorn.run(app, host="127.0.0.1", port=args.port, log_level="warning")
