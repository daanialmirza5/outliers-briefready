"""Scope-change guard: a follow-up message is checked against the agreed brief.

Examples written for these tests; the labelled set is evals/scope-followups.yaml.
"""

from fastapi.testclient import TestClient

from briefready.app import app
from briefready.models import Label
from briefready.pipeline import analyze
from briefready.scope import check_scope

AGREED = analyze(
    "We run a dental clinic in Nagpur. Need a 5 page website: home, services, team, gallery and contact. "
    "Patients should book appointments online. Budget Rs 40,000. Live by 10 February. 2 rounds of revisions."
)
OK = [i for i in AGREED.items if i.label is Label.CONFIRMED]


def check(msg: str):
    r = check_scope(AGREED.request, AGREED.meta.project_type, OK, msg, agreed_on="12 Dec")
    for f in r.flags:  # the firewall: every flag quotes the message exactly
        assert r.message[f.quote.start : f.quote.end] == f.quote.text
        assert f.quote.doc == r.doc == 1
    return r


def kinds(r) -> set[tuple[str, str]]:
    return {(f.kind, f.field) for f in r.flags}


def test_new_feature_is_new_work_with_the_clients_words():
    r = check("Could you also add a blog for dental tips?")
    assert ("new_work", "features") in kinds(r)
    assert any(f.kind == "unclear_ask" for f in r.flags)
    assert "blog" in r.draft["friendly"].lower() and "[extra cost]" in r.draft["friendly"]


def test_changed_value_shows_old_and_new():
    r = check("Change of plan, we now need it live by 25 January.")
    ch = next(f for f in r.flags if f.kind == "change")
    assert ch.field == "deadline" and ch.old_value == "By 10 February" and ch.value == "By 25 January"
    assert ch.old_quote and "10 February" in ch.old_quote


def test_something_already_agreed_is_reassurance_not_new_work():
    r = check("The appointment booking is the most important part for us.")
    assert kinds(r) == {("in_scope", "features")}
    assert "nothing changes" in r.draft["friendly"]


def test_dropping_an_agreed_page():
    r = check("Please remove the team page, we are only two doctors.")
    assert ("removal", "pages") in kinds(r) or ("removal", "scope") in kinds(r)
    assert not any(f.kind == "in_scope" for f in r.flags)


def test_new_page_outside_the_sitemap():
    r = check("We also want an FAQ page and a pricing page.")
    nw = [f for f in r.flags if f.kind == "new_work" and f.field == "pages"]
    assert nw and "Faq" in nw[0].value and "Pricing" in nw[0].value


def test_hindi_add_on_ask():
    r = check("बस एक छोटा सा बदलाव, होमपेज पर डॉक्टर की फोटो भी डाल दो।")
    assert any(f.kind == "unclear_ask" for f in r.flags)


def test_same_thing_by_another_name_is_not_new():
    a = analyze("Need a Power BI dashboard of monthly sales from our Excel sheet. Budget 20k.")
    ok = [i for i in a.items if i.label is Label.CONFIRMED]
    r = check_scope(a.request, a.meta.project_type, ok, "Which Excel columns do you need?")
    assert not any(f.kind == "new_work" for f in r.flags)


def test_api_scope_check():
    c = TestClient(app)
    body = {"request": AGREED.request, "project_type": AGREED.meta.project_type, "items": [i.model_dump() for i in OK],
            "message": "Can you also add WhatsApp chat on the site?"}
    res = c.post("/scope-check", json=body)
    assert res.status_code == 200
    j = res.json()
    assert j["summary"]["new_work"] >= 1 and set(j["draft"]) == {"friendly", "formal", "hinglish"}
