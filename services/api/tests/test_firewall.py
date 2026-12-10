"""Property test for the assumption firewall.

Whatever mix of items the pipeline produces, a value that is not a verified
Confirmed item must never appear as a fact in the brief.
"""

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from briefready.compose import compose_brief, confirmed_only
from briefready.models import ConfirmedItem, Item, Label, Quote

FIELDS = ["goal", "audience", "pages", "features", "content", "design_style", "budget", "deadline", "revisions", "approver"]
REQUEST = "x" * 400


@st.composite
def items(draw):
    n = draw(st.integers(0, 14))
    out = []
    for k in range(n):
        label = draw(st.sampled_from(list(Label)))
        verified = draw(st.booleans())
        has_quote = draw(st.booleans())
        start = draw(st.integers(0, 390))
        out.append(
            Item(
                id=f"i{k}",
                field=draw(st.sampled_from(FIELDS)),
                label=label,
                value=f"SENTINEL{k}VALUE",
                quote=Quote(text=REQUEST[start : start + 5], start=start, end=start + 5) if has_quote else None,
                verified=verified,
            )
        )
    return out


@settings(max_examples=300, deadline=None)
@given(items())
def test_only_verified_confirmed_values_reach_the_brief(graph, its):
    brief = compose_brief(confirmed_only(its), graph, "website", REQUEST)
    body = "\n".join(line for s in brief.sections for line in s.lines) + brief.title
    for it in its:
        allowed = it.label is Label.CONFIRMED and it.verified and it.quote is not None
        if allowed:
            assert it.value in body
        else:
            assert it.value not in body


def test_confirmed_item_refuses_unclear_and_unverified():
    q = Quote(text="abc", start=0, end=3)
    with pytest.raises(ValueError):
        ConfirmedItem.from_item(Item(id="1", field="budget", label=Label.UNCLEAR, value="cheap", quote=q, verified=True))
    with pytest.raises(ValueError):
        ConfirmedItem.from_item(Item(id="2", field="budget", label=Label.CONFIRMED, value="₹5k", quote=q, verified=False))


def test_compose_rejects_raw_items(graph):
    raw = Item(id="1", field="budget", label=Label.UNCLEAR, value="cheap")
    with pytest.raises(TypeError):
        compose_brief([raw], graph, "website", REQUEST)  # type: ignore[list-item]
