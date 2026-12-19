import pytest

from briefready import ai_extract


@pytest.mark.parametrize(
    "value, kept",
    [
        ("Website for cafe", False),
        ("Create a website for a cafe", False),
        ("website for clothing store", False),
        ("Need a logo for a bakery", False),
        ("New mobile app", False),
        ("More orders from nearby offices", True),
        ("Help customers find the shop on Google", True),
        ("Increase table bookings on weekends", True),
        ("Sell cakes online", True),
    ],
)
def test_restating_the_job_is_not_a_business_goal(graph, monkeypatch, value, kept):
    text = "Need this for my cafe soon"
    item = {"field": "goal", "label": "confirmed", "value": value, "quote": "Need this for my cafe"}
    monkeypatch.setattr(ai_extract, "chat_json", lambda s, u, b: ({"items": [item]}, "test"))
    items, rejected, _ = ai_extract.ai_extract(text, text, {}, graph, "website")
    assert bool(items) is kept and not rejected