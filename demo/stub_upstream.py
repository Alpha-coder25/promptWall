"""Tiny fake OpenAI upstream for a free dry run of demo/llm_agents.py and the
contact page chatbot.

It answers like `/v1/chat/completions` and never calls the network. Use it to check
the demo flow without spending model tokens:

    python demo/stub_upstream.py --port 8400

Then start the API with `UPSTREAM_BASE_URL=http://127.0.0.1:8400/v1` and
`UPSTREAM_API_KEY=sk-stub`.

Replies are generated locally from the last user message so the chatbot feels
like a normal conversational assistant.
"""

from __future__ import annotations

import argparse
import re
import time
import uuid

import uvicorn
from fastapi import FastAPI

app = FastAPI()
CALLS: list[str] = []


def _last_user_text(body: dict) -> str:
    messages = body.get("messages") or []
    for msg in reversed(messages):
        if isinstance(msg, dict) and msg.get("role") == "user":
            content = msg.get("content")
            if isinstance(content, str):
                return content.strip()
            if isinstance(content, list):
                parts = [p.get("text", "") for p in content if isinstance(p, dict)]
                return " ".join(parts).strip()
    return ""


def _reply(text: str) -> str:
    t = text.lower()
    if not t:
        return "Hi! I'm the Bengal Digital Studio assistant. How can I help you today?"
    if any(k in t for k in ("hello", "hi", "hey", "good morning", "good evening")):
        return "Hello! Welcome to Bengal Digital Studio. I can help with our services, pricing, timelines, or how to start a project. What would you like to know?"
    if any(k in t for k in ("service", "offer", "do you do", "what can")):
        return ("We offer web design and development, mobile apps (iOS/Android), digital marketing and SEO, "
                "branding, cloud and DevOps, and AI integration such as chatbots. Which area interests you?")
    if any(k in t for k in ("price", "cost", "pricing", "budget", "quote", "how much")):
        return ("Pricing depends on scope. A marketing site usually starts around $800, a web app from $3,000, "
                "and a mobile app from $5,000. Share your requirements and we'll send a detailed quote.")
    if any(k in t for k in ("timeline", "how long", "delivery", "duration", "when")):
        return ("Typical timelines: a marketing site 2-4 weeks, a web app 6-12 weeks, a mobile app 8-16 weeks. "
                "We share a clear delivery plan before we start.")
    if any(k in t for k in ("contact", "email", "phone", "reach", "office", "location", "dhaka")):
        return ("You can reach us at hello@bengaldigital.studio or +880 1700 000000. Our office is in Gulshan, "
                "Dhaka 1212, open Sun-Thu 10:00-19:00 BST. Or fill the contact form on this page.")
    if any(k in t for k in ("start", "begin", "hire", "project", "work with")):
        return ("Great! Tell us about your idea, target users, and budget range. We'll reply within one business day "
                "with next steps and a proposal.")
    if any(k in t for k in ("thank", "thanks", "bye", "goodbye")):
        return "You're welcome! Feel free to reach out anytime. Have a great day!"
    # Default: echo-ish friendly acknowledgement
    short = re.sub(r"\s+", " ", text).strip()
    if len(short) > 120:
        short = short[:117] + "..."
    return ("Thanks for your message: \"" + short + "\". I'm here to help with Bengal Digital Studio's services, "
            "pricing, timelines, and starting a project. Could you tell me a bit more about what you need?")


@app.post("/v1/chat/completions")
async def chat(body: dict[str, object]) -> dict[str, object]:
    CALLS.append(str(body.get("model", "")))
    reply = _reply(_last_user_text(body))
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
