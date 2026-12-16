"""'My usual questions': the freelancer's own questions, asked on every brief of a project type."""

from fastapi.testclient import TestClient

from briefready.app import app
from briefready.graph import BundledGraph, with_custom
from briefready.models import CustomQuestion, Label, QuestionRef
from briefready.pipeline import analyze
from briefready.reply import apply_reply

GST = CustomQuestion(key="u-gst-invoice", project_type="website", label="GST invoice",
                     question="Do you need a GST invoice for this work?", impact=4, keywords=["GST", "invoice"])
FONTS = CustomQuestion(key="u-brand-fonts", project_type="branding", label="Brand fonts",
                       question="Will you share your brand fonts, or should I pick them?", keywords=["font"])
ANY = CustomQuestion(key="u-call-time", project_type="any", label="Best time to call",
                     question="What is the best time to call you?")
REQ = "Need a 5 page website for my bakery, budget 30k, by 20 Jan."


def g():
    return with_custom(BundledGraph(), [GST, FONTS, ANY])


def test_asked_for_its_own_project_type_only():
    r = analyze(REQ, graph=g())
    fields = [q.field for q in r.questions]
    assert "u-gst-invoice" in fields and "u-call-time" in fields
    assert "u-brand-fonts" not in fields
    q = next(q for q in r.questions if q.field == "u-gst-invoice")
    assert q.text["friendly"] == "Do you need a GST invoice for this work?"
    assert any(i.field == "u-gst-invoice" and i.label is Label.MISSING for i in r.items)


def test_a_mention_is_unclear_never_confirmed():
    text = REQ + " We will need a proper GST bill."
    r = analyze(text, graph=g())
    item = next(i for i in r.items if i.field == "u-gst-invoice")
    assert item.label is Label.UNCLEAR
    assert text[item.quote.start : item.quote.end] == item.quote.text == "GST"


def test_the_clients_answer_confirms_it_with_a_quote():
    graph = g()
    r = analyze(REQ, graph=graph)
    refs = [QuestionRef(field=q.field, text=q.text["friendly"]) for q in r.questions]
    n = next(k for k, q in enumerate(r.questions, 1) if q.field == "u-gst-invoice")
    reply = f"{n}. Yes, GST invoice needed"
    r2 = apply_reply(r.request, r.meta.project_type, r.items, [], reply, refs, graph=graph)
    item = next(i for i in r2.items if i.field == "u-gst-invoice")
    assert item.label is Label.CONFIRMED and item.quote is not None and item.quote.doc == 1
    assert "## Your usual questions" in r2.brief.markdown and "GST invoice:" in r2.brief.markdown


def test_without_custom_questions_nothing_changes():
    assert with_custom(BundledGraph(), []).__class__ is BundledGraph


def test_api_accepts_usual_questions_and_validates_them():
    c = TestClient(app)
    r = c.post("/analyze", json={"text": REQ, "custom": [GST.model_dump()]})
    assert r.status_code == 200
    assert any(q["field"] == "u-gst-invoice" for q in r.json()["questions"])
    bad = c.post("/analyze", json={"text": REQ, "custom": [{**GST.model_dump(), "key": "goal"}]})
    assert bad.status_code == 422  # a usual question cannot overwrite a built-in decision
