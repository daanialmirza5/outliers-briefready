"""FastAPI service for the brief engine."""

from __future__ import annotations

import json
import os
import time
from collections import defaultdict, deque
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from . import __version__
from .graph import get_graph, with_custom
from .llm import ai_available, providers
from .models import AnalyzeRequest, AnalyzeResponse, RecomposeRequest, ReplyRequest
from .pipeline import analyze, recompose
from .reply import apply_reply
from .scope import ScopeCheckRequest, ScopeCheckResponse, check_scope

DATA = Path(__file__).resolve().parent.parent / "data"

app = FastAPI(
    title="BriefReady API",
    version=__version__,
    description="Turns a vague client request into an evidence-backed brief: Confirmed / Unclear / Missing, "
    "a deliverables checklist and ranked client questions. Every quote is verified against the original text.",
)

origins = [o.strip() for o in os.getenv("ALLOWED_ORIGINS", "*").split(",") if o.strip()]
app.add_middleware(CORSMiddleware, allow_origins=origins, allow_methods=["GET", "POST"], allow_headers=["*"])

# Simple in-memory rate limit per IP (per serverless instance): 30 requests / minute.
_WINDOW, _LIMIT = 60.0, int(os.getenv("RATE_LIMIT_PER_MIN", "30"))
_hits: dict[str, deque[float]] = defaultdict(deque)


@app.middleware("http")
async def rate_limit(request: Request, call_next):
    if request.method == "POST":
        ip = (request.headers.get("x-forwarded-for") or (request.client.host if request.client else "?")).split(",")[0].strip()
        now = time.time()
        q = _hits[ip]
        while q and now - q[0] > _WINDOW:
            q.popleft()
        if len(q) >= _LIMIT:
            return JSONResponse({"detail": "Too many requests. Please wait a minute and try again."}, status_code=429)
        q.append(now)
    return await call_next(request)


@app.get("/health")
def health() -> dict:
    g = get_graph()
    return {
        "status": "ok",
        "version": __version__,
        "mode": "ai" if ai_available() else "rules",
        "ai_providers": [p.name for p in providers()],
        "graph_source": g.source,
    }


@app.post("/analyze", response_model=AnalyzeResponse)
def analyze_endpoint(req: AnalyzeRequest) -> AnalyzeResponse:
    if not req.text.strip():
        raise HTTPException(422, "Please paste a client request first.")
    return analyze(req.text, req.project_type, graph=with_custom(get_graph(), req.custom))


@app.post("/recompose", response_model=AnalyzeResponse)
def recompose_endpoint(req: RecomposeRequest) -> AnalyzeResponse:
    return recompose(req.request, req.project_type, req.items, graph=with_custom(get_graph(), req.custom), replies=req.replies)


@app.post("/reply", response_model=AnalyzeResponse)
def reply_endpoint(req: ReplyRequest) -> AnalyzeResponse:
    """The client answered: fold the reply into the findings and return the updated brief plus what changed."""
    return apply_reply(req.request, req.project_type, req.items, req.replies, req.reply, req.questions,
                       graph=with_custom(get_graph(), req.custom))


@app.post("/scope-check", response_model=ScopeCheckResponse)
def scope_check_endpoint(req: ScopeCheckRequest) -> ScopeCheckResponse:
    """The brief is agreed and the client sent something new: what is new work, what changed, what was already agreed."""
    if not req.message.strip():
        raise HTTPException(422, "Paste the client's new message first.")
    return check_scope(req.request, req.project_type, req.items, req.message, replies=req.replies, agreed_on=req.agreed_on)


@app.get("/samples")
def samples() -> list[dict]:
    return json.loads((DATA / "samples.json").read_text(encoding="utf-8"))


@app.get("/graph/{project_type}")
def graph_view(project_type: str) -> dict:
    g = get_graph()
    t = g.project_type(project_type)
    return {
        "project_type": t.key,
        "label": t.label,
        "source": g.source,
        "decisions": [
            {"key": d.key, "label": d.label, "why": d.why, "impact": d.impact, "depends_on": list(d.depends_on),
             "blocks": list(d.blocks), "deliverable": d.deliverable}
            for d in g.pack(t.key)
        ],
    }
