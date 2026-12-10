from hypothesis import given
from hypothesis import strategies as st

from briefready.models import Quote
from briefready.verify import quote_is_valid, verify_quote

REQ = "Hi! Need a modern website for my cafe   quickly. Budget is flexible, around ₹40k.\nWe want “online ordering”."


def test_exact_match_keeps_offsets():
    q = verify_quote(REQ, "modern website for my cafe")
    assert q is not None and quote_is_valid(REQ, q)
    assert q.text == "modern website for my cafe"


def test_normalised_match_handles_case_whitespace_and_smart_quotes():
    q = verify_quote(REQ, 'MY CAFE quickly')
    assert q is not None and quote_is_valid(REQ, q)
    assert q.text == "my cafe   quickly"
    q2 = verify_quote(REQ, 'want "online ordering"')
    assert q2 is not None and quote_is_valid(REQ, q2)


def test_fuzzy_reanchors_small_typo():
    q = verify_quote(REQ, "Budget is flexibel, around")
    assert q is not None and quote_is_valid(REQ, q)
    assert "Budget is flexible" in q.text


def test_invented_quote_is_rejected():
    assert verify_quote(REQ, "we need a mobile app with login") is None
    assert verify_quote(REQ, "deadline is 15 January") is None


def test_short_or_empty_rejected():
    assert verify_quote(REQ, "") is None
    assert verify_quote(REQ, "x") is None


@given(st.text(min_size=1, max_size=200), st.data())
def test_any_returned_quote_is_a_real_span(text, data):
    """Property: whatever we ask for, a returned quote is always an exact span."""
    if len(text) > 2:
        a = data.draw(st.integers(0, len(text) - 1))
        b = data.draw(st.integers(a + 1, len(text)))
        cand = text[a:b]
    else:
        cand = data.draw(st.text(max_size=20))
    q = verify_quote(text, cand)
    if q is not None:
        assert isinstance(q, Quote)
        assert quote_is_valid(text, q)
