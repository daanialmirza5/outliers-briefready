"""Round 3 domain packs: mobile app, branding, content and dashboard requests get their own decisions.

Example sentences written for these tests; the held-out set is evals/holdout-packs.yaml.
"""

from briefready.extract import extract_rules
from briefready.graph import BundledGraph
from briefready.models import Label
from briefready.pipeline import analyze

G = BundledGraph()


def confirmed(text: str, field: str) -> list[str]:
    out = []
    for i in extract_rules(text):
        assert text[i.quote.start : i.quote.end] == i.quote.text
        if i.field == field and i.label is Label.CONFIRMED:
            out.append(i.value)
    return out


def missing_fields(text: str) -> set[str]:
    return {i.field for i in analyze(text, graph=G).items if i.label is Label.MISSING}


def test_each_type_has_its_own_pack():
    for t in ("mobile_app", "branding", "content", "dashboard"):
        assert G.project_type(t).pack == t
    assert {"usage_rights", "logo_variants"} <= {d.key for d in G.pack("branding")}
    assert {"posting_frequency", "channels"} <= {d.key for d in G.pack("content")}
    assert {"data_sources", "kpis", "refresh_frequency"} <= {d.key for d in G.pack("dashboard")}
    assert {"store_publishing", "backend_admin"} <= {d.key for d in G.pack("mobile_app")}


def test_logo_request_asks_logo_questions_not_website_ones():
    gaps = missing_fields("Need a logo for my tea stall, budget 3000")
    assert {"usage_rights", "logo_variants", "colour_palette"} <= gaps
    assert not gaps & {"pages", "seo", "domain_hosting", "cms"}


def test_content_frequency_channels_and_term():
    t = "Manage our LinkedIn: 2 posts a week and one article a month, formal tone, Rs 9,000 per month for 3 months."
    assert "LinkedIn" in confirmed(t, "channels")
    assert "2 posts per week" in confirmed(t, "posting_frequency")
    assert "Formal" in confirmed(t, "brand_voice")
    assert "3 months" in confirmed(t, "contract_term")


def test_a_monthly_price_is_not_a_posting_frequency():
    assert confirmed("Instagram handling for Rs 12,000 a month", "posting_frequency") == []


def test_vague_posting_is_unclear():
    items = extract_rules("Need someone to post regularly on Instagram")
    assert any(i.field == "posting_frequency" and i.label is Label.UNCLEAR for i in items)


def test_dashboard_sources_kpis_refresh_access():
    t = "Build a dashboard from our Zoho Books and a CSV export. Show profit and dues, refreshed weekly. Only the partners should see it."
    assert {"Zoho Books", "CSV"} <= set(confirmed(t, "data_sources"))
    assert {"Profit", "Dues"} <= set(confirmed(t, "kpis"))
    assert "Weekly" in confirmed(t, "refresh_frequency")
    assert any(v.startswith("Only partners") for v in confirmed(t, "dashboard_access"))


def test_app_store_backend_offline():
    t = "Publish it on the App Store under our own account. We will update prices from an admin panel. It must work offline."
    assert confirmed(t, "store_publishing") and confirmed(t, "backend_admin") and confirmed(t, "offline_mode")


def test_branding_name_colours_variants_uses_rights():
    t = 'Our studio is called Kala Ghar. Logo in teal and mustard, with a favicon. Put it on our tote bags and stickers. We need the editable files.'
    assert "Kala Ghar" in confirmed(t, "brand_name")
    assert any("teal" in v.lower() for v in confirmed(t, "colour_palette"))
    assert "Favicon" in confirmed(t, "logo_variants")
    assert any("bags" in v and "stickers" in v for v in confirmed(t, "brand_applications"))
    assert "Editable files" in confirmed(t, "usage_rights")


def test_pack_fields_do_not_leak_into_other_packs():
    r = analyze("Website for my cafe with a link to our Instagram, 5 pages, budget 20k", graph=G)
    assert r.meta.project_type == "website"
    assert not any(i.field == "channels" for i in r.items)


def test_brief_places_the_new_fields():
    r = analyze("Need 3 reels a week on Instagram for my gym, fun tone, Rs 15,000 per month for 6 months.", graph=G)
    md = r.brief.markdown
    assert "How often" in md and "Platforms" in md and "Duration & start" in md
