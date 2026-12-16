"""Extractors for the Round 3 domain packs: mobile app, branding, content, dashboard.

Same contract as extract.py: every finding carries exact offsets, so its quote is true by
construction. These fields only count inside their own pack (see ``PACK_ONLY``): "link my
Instagram" on a website request must not become a social-media platform decision.
"""

from __future__ import annotations

import re

from .models import Label

I = re.IGNORECASE  # noqa: E741

PACK_ONLY = {
    "store_publishing", "backend_admin", "offline_mode",
    "brand_name", "colour_palette", "logo_variants", "brand_applications", "usage_rights",
    "channels", "posting_frequency", "content_specs", "brand_voice", "approval_turnaround", "contract_term",
    "data_sources", "kpis", "refresh_frequency", "dashboard_access",
}

_N = r"\d+|one|two|three|four|five|six|seven|eight|ten|twelve|fifteen|twenty|thirty"
_NUMW = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "ten": 10,
         "twelve": 12, "fifteen": 15, "twenty": 20, "thirty": 30}
_COLOURS = (r"navy|gold(?:en)?|maroon|red|blue|green|black|white|grey|gray|yellow|orange|pink|purple|violet|brown|beige|"
            r"cream|teal|turquoise|silver|olive|mustard|peach|lavender|saffron|sky\s+blue|dark\s+blue|light\s+blue|"
            r"pastel(?:\s+\w+)?|neon\s+\w+")
_JOIN = r"(?:\s*(?:,|and|&|aur|\+|or)\s*)"
_POST_NOUN = r"posts?|reels?|videos?|articles?|blogs?|blog\s+posts?|stories|carousels?|shorts|newsletters?|tweets?|uploads?"


def _cap(s: str) -> str:
    s = re.sub(r"\s+", " ", s.strip())
    return s[:1].upper() + s[1:]


def _num(w: str) -> str:
    return str(_NUMW.get(w.casefold(), w))


def _f(field, value, start, end, label=Label.CONFIRMED, reason="", could=None):
    from .extract import Finding

    return Finding(field, value, start, end, label, reason, list(could or []))


def _sentences(text: str) -> list[tuple[int, int]]:
    spans, pos = [], 0
    for m in re.finditer(r"[.!?।]+(?=\s|$)|\n+", text):
        if m.start() > pos:
            spans.append((pos, m.start()))
        pos = m.end()
    if pos < len(text):
        spans.append((pos, len(text)))
    return spans


# ---------------------------------------------------------------- content & social media
_CHANNELS = re.compile(r"\b(instagram|insta|facebook|fb|linkedin|youtube|twitter|threads|pinterest|whatsapp\s+channel|"
                       r"google\s+business(?:\s+profile)?|medium|substack)\b", I)
_CHANNEL_NAME = {"insta": "Instagram", "fb": "Facebook", "linkedin": "LinkedIn", "youtube": "YouTube"}
_FREQ_COUNT = re.compile(
    rf"(?<![\d,.₹$])\b(?:(?:around|about|roughly|at\s+least)\s+)?({_N})\s+(?:({_POST_NOUN})\s+)?(?:(?:a|per|every|each|in\s+a)\s+)(week|month|day)\b", I)
_FREQ_TIMES = re.compile(r"\b((?:once|twice|thrice|(?:\d+|three|four|five)\s+times)\s+(?:a|per|every)\s+(?:week|month|day))\b", I)
_FREQ_WORD = re.compile(rf"\b(?:(daily|weekly|monthly|fortnightly|every\s+(?:day|week|month|other\s+day))\s+(?:{_POST_NOUN}|content|uploads?|posting)\b|"
                        rf"(?:{_POST_NOUN}|content|posting|upload\w*|post)\b[^.]{{0,40}}?\b(daily|weekly|monthly|every\s+(?:day|week|month)))", I)
_FREQ_VAGUE = re.compile(r"\b(post\s+regularly|regular(?:ly)?\s+posts?|consistent(?:ly)?\s+posting|post\s+consistently|post\s+often|frequent\s+posts?)\b", I)
_SPECS = re.compile(r"\b(\d{2,5}\s*(?:-|to)?\s*(?:\d{2,5}\s*)?words?(?:\s+each)?|\d{1,3}\s*(?:-|to)?\s*(?:\d{1,3}\s*)?(?:sec(?:ond)?s?|s)\s+(?:reels?|videos?|shorts)|"
                    r"(?:1080\s*[x×]\s*1080|1080\s*[x×]\s*1920|9:16|16:9|4:5|1:1)|carousels?|stories)\b", I)
_TONE_WORDS = r"fun|casual|friendly|professional|formal|playful|witty|warm|premium|youthful|serious|informative|simple|humorous|quirky|bold|elegant"
_VOICE = re.compile(
    rf"\b(?:tone|voice|language)\s+(?:should\s+be\s+|must\s+be\s+|is\s+|:\s*|to\s+be\s+)?((?:{_TONE_WORDS})(?:{_JOIN}(?:{_TONE_WORDS}))*)\b|"
    rf"\b((?:{_TONE_WORDS})(?:{_JOIN}(?:{_TONE_WORDS}))*)\s+(?:tone|voice)\b|"
    r"\b(?:content|posts?|captions?|articles?)\b[^.]{0,30}?\bin\s+((?:english|hindi|hinglish|marathi|tamil|telugu|bengali|gujarati)(?:\s*(?:and|&|,)\s*(?:english|hindi|hinglish|marathi))?)\b", I)
_APPROVAL = re.compile(rf"\b(?:approve|approval|sign\s+off|review)\w*\b[^.]{{0,30}}?\bwithin\s+({_N})\s+(hours?|days?|working\s+days?)\b|"
                       rf"\bapproval\s+(?:time|turnaround)\s+(?:is\s+|of\s+)?({_N})\s+(hours?|days?)\b", I)
_TERM = re.compile(rf"\b(?:for\s+(?:the\s+)?(?:first\s+)?({_N})\s+months?|({_N})[-\s]months?\s+(?:retainer|contract|plan|engagement|trial))\b", I)
_START = re.compile(r"\bstart(?:ing)?\s+(?:from\s+)?(january|february|march|april|may|june|july|august|september|october|november|december|"
                    r"next\s+(?:week|month)|this\s+month|\d{1,2}(?:st|nd|rd|th)?\s+\w+)\b", I)


def find_content(text: str) -> list:
    out = []
    names: list[re.Match] = list(_CHANNELS.finditer(text))
    if names:
        for m in names:
            raw = m.group(1).casefold()
            out.append(_f("channels", _CHANNEL_NAME.get(raw, _cap(raw.title() if " " in raw else raw)), m.start(), m.end()))
    for m in _FREQ_COUNT.finditer(text):
        before = text[max(0, m.start() - 6) : m.start()].casefold()
        if re.search(r"(?:rs\.?|₹|inr|\$)\s*$", before):
            continue  # "Rs 12,000 a month" is a price
        noun = m.group(2)
        sent = next((text[a:b] for a, b in _sentences(text) if a <= m.start() < b), "")
        if not noun and not re.search(rf"\b(?:{_POST_NOUN}|content|instagram|linkedin|facebook|youtube)\b", sent, I):
            continue
        out.append(_f("posting_frequency", f"{_num(m.group(1))} {(noun or 'posts').lower()} per {m.group(3).lower()}", m.start(), m.end()))
    for m in _FREQ_TIMES.finditer(text):
        out.append(_f("posting_frequency", _cap(m.group(1)), m.start(), m.end()))
    for m in _FREQ_WORD.finditer(text):
        word = m.group(1) or m.group(2)
        out.append(_f("posting_frequency", _cap(word), m.start(), m.end()))
    for m in _FREQ_VAGUE.finditer(text):
        out.append(_f("posting_frequency", _cap(m.group(1)), m.start(), m.end(), Label.UNCLEAR,
                      '"Regularly" can mean daily or once a month; the price depends on the number.',
                      ["3 posts a week", "Daily", "12 posts a month"]))
    for m in _SPECS.finditer(text):
        out.append(_f("content_specs", _cap(m.group(1)), m.start(), m.end()))
    for m in _VOICE.finditer(text):
        v = m.group(1) or m.group(2) or m.group(3)
        out.append(_f("brand_voice", _cap(v), m.start(), m.end()))
    for m in _APPROVAL.finditer(text):
        n, unit = (m.group(1), m.group(2)) if m.group(1) else (m.group(3), m.group(4))
        out.append(_f("approval_turnaround", f"Approval within {_num(n)} {unit.lower()}", m.start(), m.end()))
    for m in _TERM.finditer(text):
        n = m.group(1) or m.group(2)
        k = _num(n)
        out.append(_f("contract_term", f"{k} month{'s' if k != '1' else ''}", m.start(), m.end()))
    for m in _START.finditer(text):
        out.append(_f("contract_term", "Start: " + _cap(m.group(1)), m.start(), m.end()))
    return out


# ---------------------------------------------------------------- dashboards & reports
_SOURCES = re.compile(r"\b(excel(?:\s+sheets?|\s+files?)?|google\s+sheets?|tally(?:\s+prime)?|busy\s+software|vyapar|zoho(?:\s+books)?|quickbooks|"
                      r"sap|erp|crm|my\s?sql|postgres(?:ql)?|sql(?:\s+server)?|mongo(?:db)?|csv(?:\s+files?)?|"
                      r"(?:our\s+)?pos(?:\s+system)?|shopify|woocommerce|google\s+analytics|api)\b", I)
_KPI = re.compile(r"\b(revenue|sales|profits?|margins?|footfall|orders?|top\s+(?:selling\s+)?products|inventory|stock|conversions?|"
                  r"collections?|fee\s+collection|dues|outstanding|expenses?|attendance|leads|rider\s+locations?|deliveries)\b", I)
_KPI_CTX = re.compile(r"\b(?:show|shows|showing|track|see|view|monitor|display|dashboard|report|reports|graphs?|charts?|kpis?|numbers|analy[sz]e)\b", I)
_REFRESH = re.compile(r"\b(?:(real[-\s]?time|live)\b|(?:update[sd]?|refresh(?:ed|es)?|sync(?:ed)?)\s+(?:every\s+)?(daily|weekly|monthly|hourly|day|week|month|hour)\b|"
                      r"(daily|weekly|monthly|hourly)\s+(?:sales|reports?|updates?|refresh|numbers|figures|data|collection))", I)
_ACCESS = re.compile(
    r"\bonly\s+(?:the\s+)?((?:owner|admin|management|managers?|me|partners?|principal|director|accounts\s+team)(?:\s+and\s+(?:the\s+)?(?:\w+\s+)?(?:owner|managers?|partners?|admin))?)\b[^.]{0,30}?\b(?:should|can|will|must)\s+(?:see|view|access)|"
    r"\b((?:owner|managers?|team|staff|principal|partners?|accountant)(?:\s+and\s+(?:the\s+)?(?:\w+\s+)?(?:owner|managers?|team|staff|principal|partners?))?)\s+(?:should|will|can|must)\s+(?:be\s+able\s+to\s+)?(?:see|view|access)\b", I)


def find_dashboard(text: str) -> list:
    out = []
    for m in _SOURCES.finditer(text):
        raw = m.group(1)
        if raw.casefold() == "api" and not re.search(r"\b(?:data|from|pull|connect)\b", text[max(0, m.start() - 30) : m.end() + 30], I):
            continue
        out.append(_f("data_sources", _cap(raw), m.start(), m.end()))
    for s, e in _sentences(text):
        sent = text[s:e]
        if not _KPI_CTX.search(sent):
            continue
        for m in _KPI.finditer(sent):
            out.append(_f("kpis", _cap(m.group(1)), s + m.start(), s + m.end()))
    for m in _REFRESH.finditer(text):
        v = m.group(1) or m.group(2) or m.group(3)
        v = {"day": "daily", "week": "weekly", "month": "monthly", "hour": "hourly", "live": "real-time"}.get(v.casefold(), v)
        out.append(_f("refresh_frequency", _cap(re.sub(r"real\s+time", "real-time", v, flags=I)), m.start(), m.end()))
    for m in _ACCESS.finditer(text):
        who = m.group(1) or m.group(2)
        out.append(_f("dashboard_access", ("Only " if m.group(1) else "") + who.lower() + " can see it", m.start(), m.end()))
    return out


# ---------------------------------------------------------------- mobile apps
_STORE = re.compile(r"\b((?:publish|upload|put|launch|list|release)\w*\s+(?:it\s+|the\s+app\s+)?(?:on|to|in)\s+(?:the\s+)?(?:google\s+)?(?:play\s*store|app\s*store|google\s+play)"
                    r"(?:\s+under\s+(?:our|my|the\s+client'?s?)\s+(?:own\s+)?(?:name|account))?|"
                    r"(?:our|my|your|client'?s?)\s+(?:own\s+)?(?:developer\s+)?(?:play\s*store|app\s*store|google\s+play)\s+account)\b", I)
_BACKEND = re.compile(r"\b((?:i|we)(?:'ll|\s+will|\s+want\s+to|\s+should\s+be\s+able\s+to)\s+(?:update|manage|add|change)\s+(?:\w+\s+){0,3}?(?:from|through|via|using|in)\s+"
                      r"(?:an?\s+|the\s+)?(?:admin\s+panel|admin|backend|back\s?end|google\s+sheets?|excel|cms|dashboard)|admin\s+panel|back\s?-?end\s+panel)\b", I)
_OFFLINE = re.compile(r"\b((?:work|works|working|run|runs|usable|open)\s+(?:even\s+)?(?:with|on|in|without)\s+(?:a\s+)?(?:weak|poor|low|slow|bad|no)?\s*"
                      r"(?:internet|network|signal|connectivity)|offline(?:\s+mode)?|without\s+internet)\b", I)


def find_app(text: str) -> list:
    out = []
    for m in _STORE.finditer(text):
        out.append(_f("store_publishing", _cap(m.group(1)), m.start(), m.end()))
    for m in _BACKEND.finditer(text):
        out.append(_f("backend_admin", _cap(m.group(1)), m.start(), m.end()))
    for m in _OFFLINE.finditer(text):
        out.append(_f("offline_mode", _cap(m.group(1)), m.start(), m.end()))
    return out


# ---------------------------------------------------------------- branding
_NAME = re.compile(r"\b(?:called|named|name\s+is|brand\s+name\s+is|brand\s+is)\s+[\"“']?((?-i:[A-Z][\w&'.-]*)(?:\s+(?-i:[A-Z&][\w&'.-]*)){0,3})", I)
_COLOUR = re.compile(
    rf"\b(?:colou?rs?|palette|shades?|theme)\b[^.]{{0,25}}?\b((?:{_COLOURS})(?:{_JOIN}(?:{_COLOURS}))*)\b|"
    rf"\b((?:{_COLOURS})(?:{_JOIN}(?:{_COLOURS}))*)\s+(?:colou?rs?|palette|theme|shades?)\b|"
    r"(#[0-9a-f]{6}\b|#[0-9a-f]{3}\b)|"
    rf"\b(?:logo|design|branding|brand|it|everything)\b[^.]{{0,12}}?\bin\s+((?:{_COLOURS})(?:{_JOIN}(?:{_COLOURS}))*)\b", I)
_VARIANT = re.compile(r"\b((?:an?\s+)?icon(?:\s+version)?|favicon|app\s+icon|monogram|black[\s-]and[\s-]white(?:\s+(?:version|logo))?|"
                      r"mono(?:chrome)?(?:\s+version)?|horizontal(?:\s+(?:version|logo))?|vertical\s+version|stacked\s+version|logo\s+variants?)\b", I)
_APPLY = re.compile(r"\b(cups?|boxes|packaging|pouches|labels?|signboards?|sign\s+boards?|shop\s+board|letterheads?|uniforms?|t-?shirts?|stickers?|"
                    r"menu\s+cards?|visiting\s+cards?|business\s+cards?|banners?|vehicles?|bags?|envelopes?|stationery|merchandise)\b", I)
_RIGHTS = re.compile(r"\b(full\s+copyright|copyright|full\s+rights|all\s+rights|ownership|own\s+(?:the\s+)?(?:full\s+)?(?:copyright|design|logo|rights)|"
                     r"(?:all\s+)?(?:the\s+)?source\s+files|editable\s+files|open\s+files|trademark(?:\s+registration)?)\b", I)
_LOGO_CTX = re.compile(r"\b(?:logo|brand|branding|identity|design)\b", I)


def find_branding(text: str) -> list:
    out = []
    for m in _NAME.finditer(text):
        # the name ends at the sentence end: "called Kala Ghar. Logo in teal" is "Kala Ghar"
        name = re.split(r"[.!?,;]\s", m.group(1) + " ")[0].rstrip(" .,")
        if name:
            out.append(_f("brand_name", name, m.start(), m.start(1) + len(name)))
    for m in _COLOUR.finditer(text):
        v = m.group(1) or m.group(2) or m.group(3) or m.group(4)
        out.append(_f("colour_palette", _cap(re.sub(r"\s+aur\s+", " and ", v, flags=I)), m.start(), m.end()))
    branding = bool(_LOGO_CTX.search(text))
    for s, e in _sentences(text):
        sent = text[s:e]
        if _LOGO_CTX.search(sent):  # "icon" is a common word: only a logo sentence makes it a logo version
            for m in _VARIANT.finditer(sent):
                out.append(_f("logo_variants", _cap(m.group(1)), s + m.start(), s + m.end()))
        if not branding:
            continue
        uses = list(_APPLY.finditer(sent))  # "put it on our bags": "it" is the logo from an earlier sentence
        if uses:
            names = []
            for u in uses:
                n = u.group(1).lower()
                if n not in names:
                    names.append(n)
            out.append(_f("brand_applications", "Used on: " + ", ".join(names), s + uses[0].start(), s + uses[-1].end()))
    for m in _RIGHTS.finditer(text):
        out.append(_f("usage_rights", _cap(m.group(1)), m.start(), m.end()))
    return out


def find_domain(text: str) -> list:
    return find_content(text) + find_dashboard(text) + find_app(text) + find_branding(text)
