import httpx
import pytest

from briefready import llm


@pytest.fixture
def groq_only(monkeypatch):
    for k in ["GEMINI_API_KEY", "ANTHROPIC_API_KEY", "OLLAMA_BASE_URL", "GROQ_MODEL", "LANGFUSE_PUBLIC_KEY"]:
        monkeypatch.delenv(k, raising=False)
    monkeypatch.setenv("GROQ_API_KEY", "test-key")


def reply(status, content='{"items": []}'):
    return httpx.Response(status, json={"choices": [{"message": {"content": content}}]}, request=httpx.Request("POST", "http://x"))


def test_a_rate_limited_model_hands_over_to_the_next(groq_only, monkeypatch):
    tried = []

    def post(url, json, **kw):
        tried.append(json["model"])
        return reply(429) if len(tried) == 1 else reply(200)

    monkeypatch.setattr(llm.httpx, "post", post)
    data, name = llm.chat_json("s", "u")
    assert data == {"items": []} and name == "groq"
    assert tried == llm.GROQ_MODELS.split(",")[:2]


def test_every_model_failing_is_reported_so_the_pipeline_uses_rules(groq_only, monkeypatch):
    monkeypatch.setattr(llm.httpx, "post", lambda url, **kw: reply(429))
    with pytest.raises(RuntimeError, match="all AI providers failed"):
        llm.chat_json("s", "u")

def test_slow_models_stop_at_the_time_budget(groq_only, monkeypatch):
    clock = [0.0]
    waits = []

    def stalled(url, timeout, **kw):
        waits.append(timeout.read)
        clock[0] += timeout.read
        raise httpx.ReadTimeout("stalled")

    monkeypatch.setattr(llm.time, "monotonic", lambda: clock[0])
    monkeypatch.setattr(llm.httpx, "post", stalled)
    with pytest.raises(RuntimeError, match="out of time"):
        llm.chat_json("s", "u", 12)
    assert sum(waits) <= 12 and len(waits) == 2


def test_a_stalled_ai_still_gives_a_rules_brief(groq_only, monkeypatch):
    from briefready.pipeline import analyze

    def stalled(url, **kw):
        raise httpx.ReadTimeout("stalled")

    monkeypatch.setattr(llm.httpx, "post", stalled)
    monkeypatch.delenv("BRIEFREADY_DISABLE_AI", raising=False)
    r = analyze("Website for my cafe. Budget Rs 25,000.")
    assert r.meta.mode == "rules" and r.counts.confirmed >= 1
