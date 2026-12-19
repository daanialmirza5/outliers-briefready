"""Thin OpenAI-compatible client with provider fallback.

Gemini, Groq, Anthropic and Ollama all expose an OpenAI-compatible chat
endpoint, so one small client covers them without a heavy gateway library.
Providers are tried in order; the first that returns valid JSON wins. With no
provider configured the pipeline runs in rules-only mode.
"""

from __future__ import annotations

import json
import logging
import os
import re
import time
from dataclasses import dataclass

import httpx

log = logging.getLogger(__name__)
TIMEOUT = float(os.getenv("LLM_TIMEOUT", "10"))  # one model
BUDGET = float(os.getenv("LLM_BUDGET", "12"))  # all models together; the web app stops waiting after 28 s
GROQ_MODELS = "openai/gpt-oss-120b,qwen/qwen3.8-27b,openai/gpt-oss-20b"


@dataclass(frozen=True)
class Provider:
    name: str
    base_url: str
    model: str
    api_key: str


def providers() -> list[Provider]:
    out: list[Provider] = []
    if k := os.getenv("GEMINI_API_KEY"):
        out.append(Provider("gemini", "https://generativelanguage.googleapis.com/v1beta/openai", os.getenv("GEMINI_MODEL", "gemini-2.5-flash"), k))
    if k := os.getenv("GROQ_API_KEY"):
        # comma-separated: each model has its own free-tier quota, so a rate-limited one hands over to the next
        for model in os.getenv("GROQ_MODEL", GROQ_MODELS).split(","):
            out.append(Provider("groq", "https://api.groq.com/openai/v1", model.strip(), k))
    if k := os.getenv("ANTHROPIC_API_KEY"):
        out.append(Provider("anthropic", "https://api.anthropic.com/v1", os.getenv("ANTHROPIC_MODEL", "claude-haiku-4-5"), k))
    if base := os.getenv("OLLAMA_BASE_URL"):
        out.append(Provider("ollama", base.rstrip("/"), os.getenv("OLLAMA_MODEL", "llama3.1"), "ollama"))
    return out


def ai_available() -> bool:
    return bool(providers()) and os.getenv("BRIEFREADY_DISABLE_AI") != "1"


def _parse_json(text: str) -> dict:
    text = text.strip()
    fence = re.search(r"```(?:json)?\s*(.*?)```", text, re.S)
    if fence:
        text = fence.group(1)
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end < 0:
        raise ValueError("no JSON object in model output")
    return json.loads(text[start : end + 1])


def chat_json(system: str, user: str, budget: float = BUDGET) -> tuple[dict, str]:
    """Return (parsed JSON, provider name). Raises RuntimeError if all providers fail or the time budget runs out.

    The budget covers every model together, so slow providers end in a rules-only brief, not in an error page.
    """
    errors = []
    deadline = time.monotonic() + budget
    for p in providers():
        left = deadline - time.monotonic()
        if left < 1:
            errors.append("out of time")
            break
        try:
            body = {
                "model": p.model,
                "temperature": 0,
                "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
            }
            if p.name in ("gemini", "groq", "ollama"):
                body["response_format"] = {"type": "json_object"}
            r = httpx.post(
                f"{p.base_url}/chat/completions",
                headers={"Authorization": f"Bearer {p.api_key}", "Content-Type": "application/json"},
                json=body,
                timeout=httpx.Timeout(min(TIMEOUT, left), connect=min(3.0, left)),
            )
            r.raise_for_status()
            content = r.json()["choices"][0]["message"]["content"]
            _trace(p, system, user, content)
            return _parse_json(content), p.name
        except Exception as exc:  # try the next provider
            log.warning("provider %s failed: %s", p.name, exc)
            errors.append(f"{p.name}: {type(exc).__name__}")
    raise RuntimeError("all AI providers failed: " + ", ".join(errors) if errors else "no AI provider configured")


def _trace(p: Provider, system: str, user: str, output: str) -> None:
    """Send a trace to Langfuse when it is configured; never fail the request."""
    if not (os.getenv("LANGFUSE_PUBLIC_KEY") and os.getenv("LANGFUSE_SECRET_KEY")):
        return
    try:
        import base64
        import datetime as dt
        import uuid

        host = os.getenv("LANGFUSE_HOST", "https://cloud.langfuse.com").rstrip("/")
        auth = base64.b64encode(f"{os.environ['LANGFUSE_PUBLIC_KEY']}:{os.environ['LANGFUSE_SECRET_KEY']}".encode()).decode()
        now = dt.datetime.now(dt.UTC).isoformat()
        trace_id = str(uuid.uuid4())
        batch = [
            {"id": str(uuid.uuid4()), "type": "trace-create", "timestamp": now,
             "body": {"id": trace_id, "name": "briefready.extract", "metadata": {"provider": p.name}}},
            {"id": str(uuid.uuid4()), "type": "generation-create", "timestamp": now,
             "body": {"traceId": trace_id, "name": "extract", "model": p.model,
                      "input": [{"role": "system", "content": system}, {"role": "user", "content": user}],
                      "output": output}},
        ]
        httpx.post(f"{host}/api/public/ingestion", headers={"Authorization": f"Basic {auth}"}, json={"batch": batch}, timeout=3)
    except Exception as exc:  # pragma: no cover
        log.debug("langfuse trace skipped: %s", exc)
