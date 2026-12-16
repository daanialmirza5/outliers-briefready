"""Hindi and Marathi (Devanagari) requests: values in English, quotes in the client's own script.

These examples are written for the tests and are not the held-out set (evals/holdout-hindi.yaml).
"""

import pytest

from briefready import indic
from briefready.extract import extract_rules
from briefready.graph import BundledGraph, classify
from briefready.lexicon import load_lexicon
from briefready.models import Label


def found(text: str) -> dict[str, list[tuple[str, str, str]]]:
    out: dict[str, list[tuple[str, str, str]]] = {}
    for it in extract_rules(text):
        assert text[it.quote.start : it.quote.end] == it.quote.text  # quote is an exact span of the original
        out.setdefault(it.field, []).append((it.label.value, it.value, it.quote.text))
    return out


def values(text: str, field: str) -> list[str]:
    return [v for _, v, _ in found(text).get(field, [])]


def test_digit_shadow_keeps_offsets():
    s = "बजट ₹२०,००० है, १५ दिन में"
    shadow = indic.to_ascii_digits(s)
    assert len(shadow) == len(s) and shadow == "बजट ₹20,000 है, 15 दिन में"


def test_danda_ends_a_word():
    # "।" is the Hindi full stop; a word right before it must still match
    assert values("बजट लगभग 15 हज़ार।", "budget") == ["About ₹15,000"]


@pytest.mark.parametrize(
    "text,want",
    [
        ("हमारा बजट ₹३०,००० है", "₹30,000"),
        ("बजट पच्चीस हज़ार तक है", "Up to ₹25,000"),
        ("कीमत 1.5 लाख रुपये", "₹1,50,000"),
        ("बजट 20-30 हज़ार", "₹20,000–₹30,000"),
        ("महीने का बजट 8 हजार", "₹8,000 per month"),
        ("बजेट ४०,००० रुपये आहे", "₹40,000"),
    ],
)
def test_money(text, want):
    assert want in values(text, "budget")


def test_count_is_not_money():
    assert values("हमारे स्कूल में बीस हज़ार छात्र हैं", "budget") == []


def test_open_budget_is_unclear():
    f = found("अभी बजट तय नहीं है")
    assert ("unclear", "Budget not fixed yet", "बजट तय नहीं") in f["budget"]


@pytest.mark.parametrize(
    "text,want",
    [
        ("दस दिन में चाहिए", "Within 10 days"),
        ("एक महीने के अंदर", "Within 1 month"),
        ("चार आठवड्यात पूर्ण करा", "Within 4 weeks"),
        ("15 मार्च तक तैयार हो", "By 15 March"),
        ("होली से पहले लॉन्च करना है", "Before Holi"),
        ("अगले महीने तक", "By next month"),
        ("Website end of month तक chahiye", "By end of month"),
    ],
)
def test_deadlines(text, want):
    assert want in values(text, "deadline")


def test_hindi_negation_comes_after_the_feature():
    f = values("लॉगिन की ज़रूरत नहीं है, लेकिन बुकिंग चाहिए", "features")
    assert "Not needed: user login / accounts" in f and "Table / appointment booking" in f


def test_english_feature_then_hindi_negation():
    assert "Not needed: online payments" in values("UPI नहीं चाहिए", "features")


def test_hedge_makes_it_unclear():
    f = found("आगे चलकर ब्लॉग भी डाल सकते हैं")
    assert f["features"][0][0] == "unclear"


def test_pages_named_in_hindi():
    assert "Pages: Home, Services, Contact" in values("वेबसाइट में होम, सेवाएं और संपर्क पेज हों", "pages")
    assert "6 pages" in values("कुल छह पेज की साइट", "pages")


def test_marathi_suffix_glued_to_the_word():
    f = found("माझ्या सलूनसाठी वेबसाईट हवी, अपॉइंटमेंट बुकिंगसह")
    assert "Table / appointment booking" in [v for _, v, _ in f["features"]]


def test_people():
    assert "Partner approves" in values("डिज़ाइन हमारे पार्टनर फाइनल करेंगे", "approver")
    assert "Client provides photos and logo" in values("फोटो और लोगो हम भेज देंगे", "content")
    assert "2 revisions" in values("2 बार बदलाव चलेंगे", "revisions")


def test_platform_both():
    assert any("Android" in v and "iOS" in v for v in values("ऐप एंड्रॉइड और आईफोन दोनों पर चाहिए", "platform"))


def test_vague_hindi_words_and_spelling_variants():
    lex = load_lexicon()
    fields = {h.group.field for h in lex.find("जितनी जल्दी हो सके, ज्यादा खर्चा नहीं, कुछ आकर्षक सा")}
    assert {"deadline", "budget", "design_style"} <= fields


def test_classify_devanagari_and_negation():
    g = BundledGraph()
    assert classify("हमें एक वेबसाइट चाहिए", g) == "website"
    assert classify("ऐप नहीं चाहिए, सिर्फ़ वेबसाइट", g) == "website"
    assert classify("दुकान के लिए लोगो बनवाना है", g) == "branding"
    assert classify("Need a web app for bookings with an admin dashboard", g) == "website"


def test_mixed_script_request_end_to_end():
    from briefready.pipeline import analyze

    text = "मुझे अपने कैफ़े के लिए website चाहिए। Budget २५ हज़ार, दो हफ्ते में। मेनू, गैलरी और संपर्क पेज।"
    r = analyze(text)
    assert r.meta.project_type == "website"
    confirmed = {(i.field, i.value) for i in r.items if i.label is Label.CONFIRMED}
    assert ("budget", "₹25,000") in confirmed and ("deadline", "Within 2 weeks") in confirmed
    for i in r.items:
        if i.quote:
            assert text[i.quote.start : i.quote.end] == i.quote.text
