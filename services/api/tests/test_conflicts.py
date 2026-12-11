from datetime import date

from briefready.conflicts import deadline_date, detect, money_range
from briefready.extract import extract_rules
from briefready.models import Label, QuestionRef, Source
from briefready.pipeline import analyze, recompose
from briefready.reply import apply_reply

TODAY = date(2026, 12, 12)


def refs(r):
    return [QuestionRef(field=q.field, quote=q.quote, text=q.text["friendly"]) for q in r.questions]


def conflicted(text: str):
    return [i for i in detect(extract_rules(text), [text], TODAY) if i.conflict]


def test_money_ranges():
    assert money_range("Rs 40,000") == (38_000, 42_000)
    assert money_range("25-30k") == (25_000, 30_000)
    assert money_range("Under 15k") == (0, 15_000)
    assert money_range("1 lakh") == (95_000, 105_000)
    assert money_range("$500") is None


def test_deadline_dates():
    assert deadline_date("Within 2 weeks", TODAY) == date(2026, 12, 26)
    assert deadline_date("By 20 January", TODAY) == date(2027, 1, 20)
    assert deadline_date("Next month", TODAY) is None  # too loose to call a clash


def test_two_budgets_are_a_contradiction():
    items = conflicted("Website for my salon. Budget is around 40k. Actually my budget is 1 lakh max.")
    assert {i.field for i in items} == {"budget"} and len(items) == 2
    assert all(i.label is Label.UNCLEAR for i in items)
    assert len({i.conflict for i in items}) == 1
    assert set(items[0].could_mean) == {i.value for i in items}


def test_two_deadlines_are_a_contradiction():
    items = conflicted("We need the site by 20 January. It must be live within 2 weeks.")
    assert {i.field for i in items} == {"deadline"} and len(items) == 2


def test_feature_wanted_and_excluded():
    items = conflicted("We want online ordering on the site. No online ordering for now though, just the menu.")
    assert {i.value for i in items} == {"Online ordering", "Not needed: online ordering"}


def test_page_count_smaller_than_list():
    items = conflicted("A 3 page website with Home, About, Menu, Gallery and Contact pages.")
    assert {i.field for i in items} == {"pages"}


def test_exclusion_quote_includes_the_negation():
    text = "We want online payments. No online payments for now though."
    assert [i.quote.text for i in extract_rules(text) if i.value.startswith("Not needed")] == ["No online payments"]
    both = [i for i in extract_rules("No login or online payments needed.") if i.field == "features"]
    assert {i.value for i in both} == {"Not needed: user login / accounts", "Not needed: online payments"}


def test_no_false_alarms():
    for text in [
        "Budget 40k for the site and 2k per month for maintenance.",  # a monthly fee is not a second budget
        "Budget Rs 40,000, around 40k is fine.",  # same amount twice
        "Logo design by 20 December, the website by 20 January.",  # a staged plan
        "5 pages: Home, About, Menu and Contact.",  # fewer names than the count is not a clash
        "Online ordering is a must. Payments online too.",
        "Home, About, Menu, Contact, Gallery etc. Around 4 pages.",
    ]:
        assert conflicted(text) == [], text


def test_conflict_keeps_both_values_out_of_the_brief_and_asks_first(graph):
    text = "Need a website for my cafe. Budget is 40k. Our budget is 1 lakh max."
    r = analyze(text, graph=graph)
    budget = [line for s in r.brief.sections for line in s.lines if line.startswith("Budget")]
    assert budget and "To be confirmed" in budget[0]
    assert r.questions[0].field == "budget" and "40k" in r.questions[0].text["friendly"] and "1 lakh" in r.questions[0].text["friendly"]
    assert [c.kind for c in r.conflicts] == ["contradiction"]
    assert "the client wrote" in r.conflicts[0].message


def test_user_choice_settles_the_conflict(graph):
    text = "Need a website for my cafe. Budget is 40k. Our budget is 1 lakh max."
    r = analyze(text, graph=graph)
    a, b = [i for i in r.items if i.conflict]
    items = [i.model_copy(update={"label": Label.CONFIRMED, "source": Source.USER, "value": b.value}) if i.id == a.id else i for i in r.items]
    r2 = recompose(text, r.meta.project_type, items, graph=graph)
    assert not r2.conflicts and not [i for i in r2.items if i.conflict]
    assert [i.value for i in r2.items if i.field == "budget"] == [b.value]
    # deleting one side instead leaves the other as the client's word
    r3 = recompose(text, r.meta.project_type, [i for i in r.items if i.id != a.id], graph=graph)
    left = [i for i in r3.items if i.field == "budget"]
    assert len(left) == 1 and left[0].label is Label.CONFIRMED and left[0].conflict is None


def test_client_reply_settles_the_conflict(graph):
    text = "Need a website for my cafe. We want online ordering. No online ordering for now though."
    r = analyze(text, graph=graph)
    assert r.questions[0].field == "features"
    r2 = apply_reply(text, r.meta.project_type, r.items, [], "1. Yes, online ordering at launch", refs(r), graph=graph)
    assert not [i for i in r2.items if i.conflict]
    assert "Online ordering" in [i.value for i in r2.items if i.field == "features" and i.label is Label.CONFIRMED]


def test_small_budget_with_heavy_features_is_a_risk(graph):
    r = analyze("Website for my bakery with online ordering and online payments. Budget is 8k.", graph=graph)
    risk = [c for c in r.conflicts if c.kind == "risk"]
    assert risk and "8k" in risk[0].message and "₹15k" in risk[0].message
    assert all(i.label is Label.CONFIRMED for i in r.items if i.field == "budget")  # advice only; the client's words stand
