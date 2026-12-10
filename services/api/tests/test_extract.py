from briefready.extract import extract_rules
from briefready.models import Label
from briefready.verify import quote_is_valid


def by_field(items, field, label=None):
    return [i for i in items if i.field == field and (label is None or i.label == label)]


def test_cafe_example_from_problem_statement():
    text = "Need a modern website for my cafe quickly, budget is flexible"
    items = extract_rules(text)
    assert all(quote_is_valid(text, i.quote) for i in items)
    assert by_field(items, "audience", Label.CONFIRMED)[0].value == "Cafe"
    assert by_field(items, "design_style", Label.UNCLEAR)[0].quote.text == "modern"
    assert by_field(items, "deadline", Label.UNCLEAR)[0].quote.text == "quickly"
    assert by_field(items, "budget", Label.UNCLEAR)
    assert not by_field(items, "budget", Label.CONFIRMED)


def test_specific_details_are_confirmed():
    text = (
        "Hi, I run a bakery in Pune. We need a 5 page website with online ordering and a WhatsApp button. "
        "Budget around ₹35,000. We need it live by 20th January. I will provide the photos and logo. "
        "Please include 2 rounds of revisions. We already have a domain."
    )
    items = extract_rules(text)
    assert all(quote_is_valid(text, i.quote) for i in items)
    assert by_field(items, "pages", Label.CONFIRMED)[0].value == "5 pages"
    feats = {i.value for i in by_field(items, "features", Label.CONFIRMED)}
    assert {"Online ordering", "WhatsApp chat button"} <= feats
    assert "35,000" in by_field(items, "budget", Label.CONFIRMED)[0].value
    assert "20th January" in by_field(items, "deadline", Label.CONFIRMED)[0].value
    assert by_field(items, "content", Label.CONFIRMED)
    assert by_field(items, "revisions", Label.CONFIRMED)[0].value.startswith("2 rounds")
    assert by_field(items, "domain_hosting", Label.CONFIRMED)


def test_negated_feature_becomes_exclusion():
    text = "Simple site, no login needed, but we want a contact form."
    feats = {i.value for i in by_field(extract_rules(text), "features")}
    assert "Not needed: user login / accounts" in feats
    assert "Contact / enquiry form" in feats


def test_hinglish_request():
    text = "Bhai mere salon ke liye simple sa website chahiye, jaldi chahiye, 2 hafte mein ho jayega? budget kam hai"
    items = extract_rules(text)
    assert by_field(items, "design_style", Label.UNCLEAR)[0].quote.text.casefold() == "simple sa"
    assert by_field(items, "deadline", Label.CONFIRMED)[0].value == "Within 2 weeks"
    assert by_field(items, "deadline", Label.UNCLEAR)  # "jaldi chahiye"


def test_seo_friendly_is_unclear_not_confirmed():
    items = extract_rules("Website should be SEO friendly.")
    assert by_field(items, "seo", Label.UNCLEAR)
    assert not by_field(items, "seo", Label.CONFIRMED)


def test_reference_brand_is_unclear():
    items = extract_rules("I want an app like Zomato for my restaurant.")
    refs = by_field(items, "references", Label.UNCLEAR)
    assert refs and refs[0].value == "Zomato"


def test_relative_deadline_and_page_names():
    text = "Need Home, About, Menu and Contact pages within 3 weeks."
    items = extract_rules(text)
    assert by_field(items, "pages")[0].value == "Pages: Home, About, Menu, Contact"
    assert by_field(items, "deadline", Label.CONFIRMED)[0].value == "Within 3 weeks"


def test_budget_range_with_one_unit():
    items = extract_rules("Budget 25-30k. Need it before Diwali.")
    assert by_field(items, "budget", Label.CONFIRMED)[0].value == "25-30k"


def test_budget_not_fixed_is_unclear():
    items = extract_rules("Payment gateway needed. Budget not fixed yet.")
    assert by_field(items, "budget", Label.UNCLEAR)
    assert not by_field(items, "budget", Label.CONFIRMED)


def test_timeline_wording_is_a_deadline():
    items = extract_rules("Budget 2 lakh. Timeline 3 months.")
    assert by_field(items, "deadline", Label.CONFIRMED)[0].value == "Within 3 months"
    assert by_field(extract_rules("Deliver in 10 days."), "deadline", Label.CONFIRMED)[0].value == "Within 10 days"


def test_open_or_rough_deadlines_are_unclear():
    for text in ("Board will approve. Deadline is flexible.", "we need it maybe in a month or so",
                 "Need it in a month or so.", "We need it before the season starts."):
        items = extract_rules(text)
        assert by_field(items, "deadline", Label.UNCLEAR), text
        assert not by_field(items, "deadline", Label.CONFIRMED), text


def test_roles_that_sign_off():
    assert by_field(extract_rules("Our CFO will sign off."), "approver")[0].value == "CFO approves"
    assert by_field(extract_rules("Board will approve."), "approver")[0].value == "Board approves"


def test_enquire_is_an_enquiry_form():
    items = extract_rules("people can see our tour packages and enquire you know")
    assert "Contact / enquiry form" in {i.value for i in by_field(items, "features", Label.CONFIRMED)}


def test_generic_words_are_not_findings():
    items = extract_rules("Can you make something nice for my business? Looking for someone to make an app.")
    assert not by_field(items, "audience", Label.CONFIRMED)
    assert not by_field(items, "scope", Label.CONFIRMED)
