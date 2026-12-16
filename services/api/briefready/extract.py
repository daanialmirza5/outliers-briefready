"""Rule-based extraction: finds requirements without any AI.

Every finding carries exact character offsets into the request, so its quote is
true by construction. The AI path (``llm.py``) adds findings on top; those go
through the quote verifier before they are trusted.
"""

from __future__ import annotations

import re
from collections.abc import Iterable
from dataclasses import dataclass, field

from .lexicon import load_lexicon
from .models import Item, Label, Quote, Source

I = re.IGNORECASE  # noqa: E741


@dataclass
class Finding:
    field: str
    value: str
    start: int
    end: int
    label: Label = Label.CONFIRMED
    reason: str = ""
    could_mean: list[str] = field(default_factory=list)


NUMWORDS = {
    "a": 1, "an": 1, "one": 1, "single": 1, "two": 2, "couple of": 2, "a couple of": 2, "three": 3, "four": 4,
    "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10, "twelve": 12, "fifteen": 15,
    "twenty": 20, "thirty": 30,
}
NUM_ALT = r"\d+|a couple of|couple of|single|one|two|three|four|five|six|seven|eight|nine|ten|twelve|fifteen|twenty|thirty"
MONTHS = (r"jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?|sep(?:t(?:ember)?)?|"
          r"oct(?:ober)?|nov(?:ember)?|dec(?:ember)?")
DAYS = r"monday|tuesday|wednesday|thursday|friday|saturday|sunday"
NEGATION = re.compile(r"\b(?:no|not|don'?t|do not|doesn'?t|does not|without|nahi|nahin|never|skip)\b", I)


def _num(word: str) -> int | None:
    w = word.casefold().strip()
    if w.isdigit():
        return int(w)
    return NUMWORDS.get(w)


HEDGE = re.compile(
    r"\b(?:maybe|may\s+be|might|possibly|perhaps|probably|if\s+possible|optional(?:ly)?|thinking\s+of|planning\s+to|"
    r"not\s+sure|later\s+on|in\s+future|shayad|ho\s+sake\s+to)\b", I)
HEDGE_AFTER = re.compile(r"^\W{0,3}(?:maybe|if\s+possible|later|optional|in\s+(?:the\s+)?future)\b", I)


def _hedged(text: str, start: int, end: int) -> tuple[int, int] | None:
    """If the finding is hedged ("maybe ...", "... if possible"), return the widened span that includes the hedge."""
    lo = max(0, start - 30)
    parts = re.split(r"[.!?;\n]|,\s|\bbut\b|\band\b", text[lo:start])
    window_start = start - len(parts[-1])
    m = HEDGE.search(text, window_start, start)
    if m:
        return m.start(), end
    after = HEDGE_AFTER.search(text[end : end + 20])
    if after:
        return start, end + after.end()
    return None


def _negation_start(text: str, start: int) -> int | None:
    """Where the negation before ``start`` begins ("No online payments"), or None if there is none."""
    lo = max(0, start - 28)
    window = re.split(r"[.!?;\n]|,\s|\bbut\b", text[lo:start])[-1]
    m = NEGATION.search(window)
    return start - len(window) + m.start() if m else None


def _negated(text: str, start: int) -> bool:
    return _negation_start(text, start) is not None


def _cap(s: str) -> str:
    s = re.sub(r"\s+", " ", s.strip())
    return s[:1].upper() + s[1:]


# ---------------------------------------------------------------- budget
_N = r"\d{1,3}(?:,\d{2,3})+(?:\.\d+)?|\d+(?:\.\d+)?"
_UNIT = r"k|thousand|lakhs?|lacs?|l|cr|crores?"
_CUR = r"₹|\brs\.?|\binr|\brupees"  # \b: the "rs" at the end of "orders" is not rupees
_SP = r"[ \t]*"  # never across a line break ("orders\n3." is not "Rs 3")
_MONEY = (rf"(?:(?:{_CUR}){_SP}(?:{_N})(?:{_SP}(?:{_UNIT})\b)?|(?:{_N}){_SP}(?:{_UNIT})\b(?:{_SP}(?:rupees|rs\.?|inr))?|"
          rf"(?:{_N}){_SP}(?:rupees|rs\.?|inr)\b|\${_SP}(?:{_N}){_SP}k?)")
_MONEY_RANGE = re.compile(
    rf"(?:(?:around|approx\.?|approximately|about|under|below|up ?to|max(?:imum)?|within|less than|not more than|roughly|~)\s*)?"
    # "25-30k": the unit is written once, after the second number
    rf"(?:(?:{_CUR}){_SP})?(?:(?:{_N}){_SP}(?:-|–|to){_SP}(?:{_N}){_SP}(?:{_UNIT})\b|"
    rf"{_MONEY}(?:\s*(?:-|–|to)\s*(?:{_MONEY}|(?:{_N})\s*(?:{_UNIT})?\b))?)",
    I,
)
_BUDGET_OPEN = re.compile(
    r"\b(?:budget|cost|price)\s+(?:is\s+)?(?:not\s+(?:yet\s+)?(?:fixed|decided|final(?:i[sz]ed)?|set|sure)|undecided|tbd|open)"
    r"(?:\s+yet)?|\bno\s+(?:fixed\s+)?budget\b|\bbudget\s+(?:abhi\s+)?(?:fix\s+)?nahi\b", I)


def find_budget(text: str) -> list[Finding]:
    out = []
    for m in _MONEY_RANGE.finditer(text):
        s = m.group(0).strip()
        if re.fullmatch(r"\d+(?:\.\d+)?\s*l", s, I) and "budget" not in text.casefold():
            continue  # "5 l" without any budget context is too ambiguous
        out.append(Finding("budget", _cap(s), m.start(), m.start() + len(s)))
    for m in _BUDGET_OPEN.finditer(text):
        out.append(Finding("budget", _cap(m.group(0)), m.start(), m.end(), Label.UNCLEAR,
                           "The client hasn't set a budget yet, so the scope can't be sized against it.",
                           ["Under ₹15k", "₹15k–₹40k", "Above ₹40k"]))
    return out


# ---------------------------------------------------------------- deadline
_DATE = (rf"\d{{1,2}}(?:st|nd|rd|th)?\s+(?:of\s+)?(?:{MONTHS})\b(?:\s+\d{{4}})?|(?:{MONTHS})\s+\d{{1,2}}(?:st|nd|rd|th)?\b(?:,?\s+\d{{4}})?|"
         rf"\d{{1,2}}[/-]\d{{1,2}}(?:[/-]\d{{2,4}})?|next\s+(?:week|month|{DAYS})|this\s+(?:weekend|week|month|{DAYS})|"
         rf"(?:the\s+)?end\s+of\s+(?:this\s+|next\s+)?(?:week|month|{MONTHS})|(?:{DAYS})|tomorrow|diwali|christmas|new year|"
         rf"(?:{MONTHS})(?:\s+end)?\b")
_DEADLINE_ABS = re.compile(
    rf"\b(?:by|before|till|until|on or before|no later than|deadline(?:\s+is)?:?|launch(?:ing)?\s+(?:on|by|before)|"
    rf"live\s+(?:by|before|on)|ready\s+(?:by|before)|need(?:ed)?\s+it\s+(?:by|before)|due)\s+(?:the\s+)?(?:{_DATE})",
    I,
)
_DEADLINE_REL = re.compile(
    rf"\b(?:within|in|under|in\s+the\s+next|timeline(?:\s+(?:is|of))?:?|time\s?frame(?:\s+is)?:?|deliver(?:y)?\s+in)\s+"
    rf"(?:the\s+)?(?:next\s+)?(?:about\s+|around\s+|roughly\s+)?({NUM_ALT}|few|a\s+few|a|an)\s+(days?|weeks?|months?)\b(\s+or\s+so)?", I)
_DEADLINE_OPEN = re.compile(
    r"\b(?:deadline|timeline|time\s?frame|date)\s+(?:is\s+)?(?:flexible|open|not\s+(?:yet\s+)?(?:fixed|decided|final))|"
    r"\bno\s+(?:fixed\s+)?(?:deadline|rush|hurry)\b|\bbefore\s+the\s+(?:season|festival|launch|event)(?:\s+starts)?\b", I)
_DEADLINE_HI = re.compile(r"\b(\d+|ek|do|teen|char|paanch)\s+(din|dino|hafte|hafton|mahine|mahino)\s+(?:mein|me|main|tak|ke andar)\b", I)
_HI_NUM = {"ek": 1, "do": 2, "teen": 3, "char": 4, "paanch": 5}
_HI_UNIT = {"din": "days", "dino": "days", "hafte": "weeks", "hafton": "weeks", "mahine": "months", "mahino": "months"}


def _date_hint(phrase: str) -> str:
    try:
        import dateparser

        d = dateparser.parse(
            re.sub(r"^(?:by|before|till|until|on or before|no later than|deadline(?:\s+is)?:?|due|launch\w*\s+\w+|live\s+\w+|ready\s+\w+|need\w*\s+it\s+\w+)\s+", "", phrase, flags=I),
            settings={"PREFER_DATES_FROM": "future", "DATE_ORDER": "DMY"},
        )
        return f"Interpreted as {d:%a, %d %b %Y}." if d else ""
    except Exception:  # pragma: no cover - dateparser edge cases
        return ""


def find_deadline(text: str) -> list[Finding]:
    out = []
    for m in _DEADLINE_ABS.finditer(text):
        value = re.sub(r"^(?:need(?:ed)?\s+it\s+|launch(?:ing)?\s+|ready\s+|live\s+)", "", m.group(0), flags=I)
        out.append(Finding("deadline", _cap(value), m.start(), m.end(), reason=_date_hint(m.group(0))))
    for m in _DEADLINE_REL.finditer(text):
        n = m.group(1).casefold()
        value = re.sub(r"^time\s?line(?:\s+(?:is|of))?:?|^time\s?frame(?:\s+is)?:?|^deliver(?:y)?\s+in", "Within", m.group(0), flags=I)
        if "few" in n or m.group(3):
            out.append(Finding("deadline", _cap(value), m.start(), m.end(), Label.UNCLEAR,
                               '"A few" or "or so" gives a rough range; the schedule needs a fixed number.',
                               ["Within 2 weeks", "Within 4 weeks", "Within 6 weeks"]))
        else:
            out.append(Finding("deadline", _cap(value), m.start(), m.end()))
    for m in _DEADLINE_OPEN.finditer(text):
        out.append(Finding("deadline", _cap(m.group(0)), m.start(), m.end(), Label.UNCLEAR,
                           "No date is fixed, so the work can't be scheduled or priced.",
                           ["Within 2 weeks", "Within 1 month", "A specific launch date"]))
    for m in _DEADLINE_HI.finditer(text):
        n = _HI_NUM.get(m.group(1).casefold(), m.group(1))
        out.append(Finding("deadline", f"Within {n} {_HI_UNIT[m.group(2).casefold()]}", m.start(), m.end()))
    return out


# ---------------------------------------------------------------- pages
_PAGE_COUNT = re.compile(rf"\b({NUM_ALT}|1|one)\s*-?\s*(?:page|pages|pager)\b(?!\s+(?:of|long|document|pdf|resume))", I)
_LANDING = re.compile(r"\b(?:single\s+)?landing\s+page\b", I)
_PAGE_NAMES = re.compile(
    r"\b(home|about(?:\s+us)?|menu|contact(?:\s+us)?|services|gallery|blog|pricing|faqs?|portfolio|team|testimonials|"
    r"careers|shop|products|reviews|events|booking|locations?)\b", I)
_PAGE_SEP = r"(?:\s*(?:,|/|&|\+)\s*(?:and\s+)?|\s+and\s+)"
_NOT_A_PAGE = re.compile(r"\s*(?:form|details|info|number|button|widget)\b", I)
_PAGE_LIST = re.compile(rf"{_PAGE_NAMES.pattern}(?:{_PAGE_SEP}{_PAGE_NAMES.pattern}){{2,}}(?!\s*(?:form|details|info|number|button|widget|section))", I)


def find_pages(text: str) -> list[Finding]:
    out = []
    for m in _PAGE_COUNT.finditer(text):
        n = _num(m.group(1))
        if n:
            out.append(Finding("pages", f"{n} page{'s' if n > 1 else ''}", m.start(), m.end()))
    if not out:
        for m in _LANDING.finditer(text):
            out.append(Finding("pages", "Single landing page", m.start(), m.end()))
    def labels(names: list[re.Match[str]]) -> str:
        out_labels: list[str] = []
        for n in names:
            lab = _cap(n.group(1).casefold().replace("faqs", "faq").replace("faq", "FAQ"))
            if lab not in out_labels:
                out_labels.append(lab)
        return "Pages: " + ", ".join(out_labels)

    for s, e in _sentence_spans(text):
        sent = text[s:e]
        if not re.search(r"\bpages?\b|\bsections?\b|\btabs?\b", sent, I):
            continue
        # "contact form", "contact details" are features, not pages
        names = [n for n in _PAGE_NAMES.finditer(sent) if not _NOT_A_PAGE.match(sent, n.end())]
        if len(names) >= 2 or (names and re.search(r"\bpages?\b", sent, I)):
            out.append(Finding("pages", labels(names), s + names[0].start(), s + names[-1].end()))
    # a bare sitemap: three or more page names joined only by commas, "and", "&" or "/"
    for m in _PAGE_LIST.finditer(text):
        if any(f.start <= m.start() < f.end for f in out):
            continue
        out.append(Finding("pages", labels(list(_PAGE_NAMES.finditer(m.group(0)))), m.start(), m.end()))
    return out


# ---------------------------------------------------------------- features
FEATURES: list[tuple[str, str]] = [
    ("Online ordering", r"online\s+order(?:s|ing)?|order(?:ing)?\s+online|food\s+order(?:s|ing)?|take\s+orders|accept\s+orders|place\s+orders"),
    ("Table / appointment booking", r"(?:table|appointment|online|slot)\s+booking|book(?:ing)?\s+(?:a\s+)?(?:table|appointment|slot|session)s?|reservations?|appointments?|bookings?"),
    ("Online payments", r"payment\s+gateway|online\s+payments?|pay\s+online|payments?|razorpay|paytm|upi|stripe|phonepe|gpay"),
    ("User login / accounts", r"log\s?-?in|sign\s?-?up|user\s+accounts?|customer\s+accounts?|registration"),
    ("Contact / enquiry form", r"contact\s+form|enquiry\s+form|inquiry\s+form|query\s+form|lead\s+form|feedback\s+form|"
                               r"(?:can|to|and|should)\s+(?:send\s+an?\s+)?(?:enquir(?:e|y)|inquir(?:e|y))\b|enquiry\s+button"),
    ("WhatsApp chat button", r"whats\s?app"),
    ("Google Maps / location", r"google\s+maps?|location\s+map|\bmap\b|directions"),
    ("Photo gallery", r"(?:photo|image|picture)\s+gallery|gallery"),
    ("Blog", r"blog(?!\s+posts?\s+(?:writing|for))"),
    ("Online store / cart", r"e-?commerce|online\s+(?:store|shop)|shopping\s+cart|\bcart\b|sell\s+(?:products|online|my\s+products)|product\s+catalog(?:ue)?"),
    ("Admin panel", r"admin\s+(?:panel|dashboard)|back\s?-?end\s+panel"),
    ("Newsletter sign-up", r"newsletter|email\s+(?:list|sign\s?-?up|subscription)"),
    ("Reviews / testimonials", r"customer\s+reviews|reviews\s+section|google\s+reviews|testimonials?|ratings?"),
    ("Live chat / chatbot", r"live\s+chat|chat\s?bot|chat\s+support"),
    ("Search", r"search\s+(?:bar|function|feature|option|box)"),
    ("Multiple languages", r"(?:hindi|english|marathi|tamil|telugu|bengali|bangla|gujarati|kannada|malayalam|punjabi|urdu)\s+(?:and|&|,|\+)\s+(?:hindi|english|marathi|tamil|telugu|bengali|bangla|gujarati|kannada|malayalam|punjabi|urdu)|multi-?lingual|bilingual|multiple\s+languages"),
    ("Digital menu", r"(?:digital|online)\s+menu|menu\s+(?:page|card|display)|(?:show|see|view|check)\s+(?:our|the|my)\s+menu|display\s+(?:our|the|my)\s+menu"),
    ("Push notifications", r"push\s+notifications?|notifications?"),
    ("Delivery tracking", r"(?:order|delivery)\s+tracking|track\s+(?:orders?|deliver(?:y|ies))"),
    ("Social media links", r"instagram\s+(?:feed|link|integration)|social\s+(?:media\s+)?(?:links|icons|integration)"),
    ("Analytics", r"google\s+analytics|analytics|visitor\s+tracking"),
]
_FEATURES = [(name, re.compile(rf"\b(?:{rx})", I)) for name, rx in FEATURES]


def find_features(text: str) -> list[Finding]:
    out = []
    for name, rx in _FEATURES:
        wanted = excluded = False  # the first "wanted" and the first "excluded" mention; both kept so a contradiction shows
        for m in rx.finditer(text):
            neg = _negation_start(text, m.start())
            if neg is not None:
                # quote from the negation when it is right before the feature, so it reads "No online payments"
                gap = text[neg : m.start()]
                start = neg if len(gap) <= 20 and not re.search(r"\b(?:or|and)\b|,", gap, I) else m.start()
                if not excluded:
                    out.append(Finding("features", f"Not needed: {name.lower()}", start, m.end(),
                                       reason="The client excluded this, which narrows the scope."))
                excluded = True
            elif not wanted:
                out.append(Finding("features", name, m.start(), m.end()))
                wanted = True
            if wanted and excluded:
                break
    return out


# ---------------------------------------------------------------- simple pattern table
BUSINESS = (r"cafe|café|restaurant|bakery|clinic|hospital|dental\s+clinic|salon|spa|gym|shop|store|boutique|startup|"
            r"business|company|school|coaching(?:\s+(?:centre|center|institute|classes))?|ngo|hotel|agency|brand|firm|"
            r"practice|studio|band|wedding|cloud\s+kitchen|real\s+estate\s+(?:business|agency)|travel\s+agency|"
            r"consultancy|event|college|library|pharmacy|garage|bookstore|tuition\s+classes|food\s+truck|homestay")
_BIZ_ADJ = r"(?:small\s+|new\s+|local\s+|family\s+|own\s+|upcoming\s+|little\s+|home\s+)?"

PATTERNS: list[tuple[str, str, str]] = [
    ("audience", rf"\b(?:mere|meri|mera|hamare|hamara|humare|apne|apni)\s+{_BIZ_ADJ}({BUSINESS})\s+(?:ke\s+liye|ka|ki|ke|wale)\b", "{1}"),
    ("audience", rf"\b(?:i|we)\s+(?:run|own|have|manage|started|opened|am\s+opening|are\s+opening|'m\s+opening|'re\s+opening)\s+(?:a|an|my|our)\s+{_BIZ_ADJ}({BUSINESS})\b", "{1}"),
    # field, regex, value ("{0}" = whole match, "{1}" = group 1, plain text = fixed)
    ("cms", r"(?:update|change|edit|add|manage)\s+(?:the\s+|our\s+|my\s+)?(?:menu|content|prices?|photos|products|items|offers|blog\s+posts?|text)\s+(?:myself|ourselves|on\s+my\s+own|on\s+our\s+own|by\s+myself|easily|khud)", "Client edits content themselves"),
    ("cms", r"(?:menu|prices?|offers?|content|products)\s+(?:changes?|is\s+updated|are\s+updated|gets?\s+updated)\s+(?:every|each|daily|weekly|monthly|often|frequently|regularly)(?:\s+(?:day|week|month))?", "{0} (needs easy editing)"),
    ("cms", r"\bcms\b|content\s+management", "CMS required"),
    ("content", r"\b(?:i|we)(?:'ll|\s+will|\s+can|\s+shall)?\s+(?:provide|give|send|share|supply)\s+(?:you\s+)?((?:all\s+)?(?:the\s+)?(?:content|photos|images|pictures|text|logo|menu|details)(?:\s*(?:,|and|&)\s*(?:the\s+)?(?:content|photos|images|pictures|text|logo|menu))*)", "Client provides {1}"),
    ("content", r"\b(photos|pics|content|logo|text|images)\s+(?:(?:main|mai|hum|ham|me)\s+)?(?:de\s+dunga|de\s+denge|de\s+dungi|dunga|denge|bhej\s+dunga|bhej\s+denge|provide\s+kar\s+dunga)", "Client provides {1}"),
    ("content", r"content\s+writing|copywriting|(?:you|u)\s+(?:write|create)\s+(?:the\s+)?(?:content|text|copy)|need\s+(?:the\s+)?(?:content|text)\s+(?:written|writing)", "Content writing needed"),
    ("content", r"\b(?:already\s+)?(?:have|got)\s+(?:a\s+|our\s+|my\s+)?logo", "Client has a logo"),
    ("content", r"\b(?:don'?t|do\s+not)\s+have\s+(?:a\s+)?logo|no\s+logo", "No logo yet"),
    ("platform", r"\b(wordpress|shopify|wix|webflow|squarespace|react\s+native|react(?:\.js|js)?|next\.?js|laravel|django|flutter|kotlin|swift|power\s?bi|tableau|google\s+sheets|figma|canva)\b", "{1}"),
    ("platform", r"\b(android|ios|iphone)(?:\s+(?:and|&|\+|as\s+well\s+as)\s+(android|ios|iphone))?\b", "{0}"),
    ("domain_hosting", r"\b(?:already\s+)?(?:have|own|bought|purchased|got)\s+((?:a\s+|the\s+|our\s+|my\s+)?(?:domain|hosting)(?:\s+(?:name|and\s+hosting|&\s+hosting))?)", "Client already has {1}"),
    ("domain_hosting", r"\b(?:need|want|buy|book|register|get)\s+((?:a\s+|the\s+)?(?:new\s+)?(?:domain|hosting)(?:\s+(?:name|and\s+hosting|&\s+hosting|and\s+domain))?)", "Needs {1} set up"),
    ("domain_hosting", r"(?<![@\w.])(?:www\.)?[a-z0-9-]{2,}\.(?:com|in|co\.in|org|net|io|shop|store|cafe)\b(?![@\w])", "Domain: {0}"),
    ("revisions", r"\b(\d+|one|two|three|four|five|unlimited)\s+(?:rounds?\s+of\s+)?(?:revisions?|changes|iterations|corrections)\b", "{0}"),
    ("approver", r"\b(?:my|our)\s+(partner|boss|manager|wife|husband|father|dad|mother|mom|brother|sister|team|owner|director|founder|co-?founder|principal)(?:\s+\w+)?\s+(?:will|would|has\s+to|needs\s+to|should)\s+(?:approve|decide|check|review|sign\s+off|finali[sz]e|see\s+it)", "{1} approves"),
    ("approver", r"\b(?:(?:my|our|the)\s+)?(board|management|committee|investors|ceo|cfo|cto|coo|md|managing\s+director|head\s+office|marketing\s+head|marketing\s+team|hr\s+head)\s+(?:will|would|has\s+to|needs\s+to|should|must)\s+(?:approve|decide|review|sign\s+off|finali[sz]e|give\s+(?:the\s+)?(?:final\s+)?(?:approval|go-?ahead))", "{1} approves"),
    ("approver", r"\bi(?:'ll|\s+will)\s+(?:approve|decide|take\s+the\s+final\s+call)|final\s+(?:approval|decision|say)\s+(?:is\s+|will\s+be\s+)?(?:mine|with\s+me|by\s+me)", "Client approves personally"),
    ("seo", r"\bseo\b", "SEO required"),
    ("seo", r"google\s+(?:business|my\s+business|maps?\s+listing|listing)", "Google Business Profile"),
    ("maintenance", r"\b(?:maintenance|maintain\s+it|amc|after-?launch\s+support|ongoing\s+support|monthly\s+support|support\s+after\s+launch)\b", "Ongoing support / maintenance"),
    ("audience", rf"\b(?:for|of)\s+(?:my|our|a|the)\s+{_BIZ_ADJ}({BUSINESS})\b", "{1}"),
    ("audience", r"\b(?:target(?:ing)?|aimed\s+at|mainly\s+for)\s+(students|kids|children|parents|families|tourists|college\s+students|working\s+professionals|women|seniors|doctors|patients|local\s+customers|corporate\s+clients|young\s+people)\b", "Audience: {1}"),
    ("goal", r"\b(?:to|so\s+that|so)\s+(?:(?:people|customers|clients|users|visitors|patients|students)\s+can\s+)?(get\s+more\s+(?:customers|orders|bookings|leads|sales|clients|students|visibility)|increase\s+(?:sales|orders|bookings|footfall|visibility)|generate\s+leads|take\s+(?:online\s+)?orders|accept\s+(?:online\s+)?(?:orders|bookings)|showcase\s+(?:my|our)\s+(?:work|products|menu|portfolio)|sell\s+(?:online|products|my\s+products)|book\s+(?:a\s+table|appointments?|online)|order\s+online|find\s+us(?:\s+online|\s+on\s+google)?|go\s+online|build\s+(?:trust|our\s+brand|brand\s+awareness)|promote\s+(?:my|our)\s+(?:business|brand|cafe|products))", "{1}"),
    ("scope", r"\b(\d+|one|two|three|four|five|six|seven|eight|nine|ten|twelve|fifteen|twenty|thirty)\s+(instagram\s+posts?|social\s+media\s+posts?|posts?|reels?|videos?|blog\s+posts?|blogs?|articles?|posters?|banners?|flyers?|logos?|screens?|slides?|thumbnails?|stories|designs?)\b", "{0}"),
    # a bare "an app" only restates the project type, so it is not a scope finding
    ("scope", r"\b(?:a|an|one|new)\s+(logo|brochure|business\s+card|visiting\s+card|poster|flyer|banner|menu\s+card|presentation|pitch\s+deck|mobile\s+app|android\s+app|ios\s+app|dashboard|landing\s+page)\b", "{1}"),
    ("deliverables_format", r"\b(png|jpe?g|svg|pdf|ai\s+file|eps|psd|source\s+files?|editable\s+files?|figma\s+file|mp4)\b", "{1}"),
]
_PATTERNS = [(f, re.compile(rx, I), v) for f, rx, v in PATTERNS]
_GENERIC_BIZ = {"business", "company", "firm", "brand"}


def find_patterns(text: str) -> list[Finding]:
    out = []
    for fld, rx, tmpl in _PATTERNS:
        for m in rx.finditer(text):
            if fld == "domain_hosting" and tmpl.startswith("Domain:") and "@" in text[max(0, m.start() - 1) : m.start()]:
                continue
            groups = [m.group(0)] + [g or "" for g in m.groups()]
            if fld == "audience" and groups[1].casefold() in _GENERIC_BIZ:
                continue  # "for my business" says nothing about who the work is for
            if fld == "approver" and groups[1].casefold() in {"ceo", "cfo", "cto", "coo", "md"}:
                groups[1] = groups[1].upper()
            if fld == "content":
                groups = [g.lower() for g in groups]
            value = tmpl.format(*groups) if "{" in tmpl else tmpl
            out.append(Finding(fld, _cap(value), m.start(), m.end()))
    return out


# ---------------------------------------------------------------- vague wording
_REFERENCE = re.compile(
    r"\b(?:similar\s+to|same\s+as|inspired\s+by|something\s+like|just\s+like|looks?\s+like|like)\s+(?:the\s+)?(?:website\s+of\s+|app\s+of\s+)?"
    r"((?:[A-Z][\w&'.-]+)(?:\s+[A-Z][\w&'.-]+)?|[a-z0-9-]+\.(?:com|in|io|co))"
)
_NOT_BRANDS = {"I", "We", "This", "That", "The", "A", "An", "It", "Hindi", "English"}


def find_vague(text: str) -> list[Finding]:
    out = []
    for h in load_lexicon().find(text):
        out.append(Finding(h.group.field, h.term, h.start, h.end, Label.UNCLEAR, h.group.reason, list(h.group.could_mean)))
    for m in _REFERENCE.finditer(text):
        ref = m.group(1)
        if ref.split()[0] in _NOT_BRANDS:
            continue
        out.append(Finding("references", ref, m.start(), m.end(), Label.UNCLEAR,
                           f'"Like {ref}" could mean its look, its features, or both.',
                           [f"Same look and feel as {ref}", f"Same features as {ref}", "Both look and features"]))
    return out


# ---------------------------------------------------------------- assembly
def _sentence_spans(text: str) -> list[tuple[int, int]]:
    from .text import sentences

    return sentences(text)


def _overlaps(a: Finding, b: Finding) -> bool:
    return a.start < b.end and b.start < a.end


def _dedupe(findings: Iterable[Finding]) -> list[Finding]:
    fs = sorted(findings, key=lambda f: (f.start, -(f.end - f.start)))
    unclear = [f for f in fs if f.label is Label.UNCLEAR]
    kept: list[Finding] = []
    seen: set[tuple[str, str]] = set()
    for f in fs:
        key = (f.field, f.value.casefold())
        if key in seen:
            continue
        # a confirmed finding inside an unclear span of the same field ("SEO" in "SEO friendly") is dropped
        if f.label is Label.CONFIRMED and any(u.field == f.field and _overlaps(u, f) for u in unclear):
            continue
        # a confirmed finding fully inside a longer confirmed finding of the same field is dropped
        if any(k.field == f.field and k.label == f.label and k.start <= f.start and f.end <= k.end and k is not f for k in kept):
            continue
        seen.add(key)
        kept.append(f)
    return kept


def extract_rules(text: str) -> list[Item]:
    from . import indic
    from .domain import find_domain

    original = text
    # Devanagari digits map one-to-one onto 0-9, so the shadow text has the same offsets:
    # every rule runs on it, and every quote below is still cut from the client's original words.
    text = indic.to_ascii_digits(original)
    findings = (
        find_budget(text) + find_deadline(text) + find_pages(text) + find_features(text) + find_patterns(text) + find_vague(text)
        + find_domain(text)
    )
    dev = indic.has_devanagari(text)
    if dev:
        findings += indic.find_indic(text)
        indic.apply_negation_after(text, findings)  # "UPI नहीं चाहिए": Hindi puts the "not" after the thing
    for f in findings:  # "maybe order online" is a wish, not a confirmed requirement
        if f.label is not Label.CONFIRMED or f.field == "audience" or f.value.startswith("Not needed"):
            continue
        span = _hedged(text, f.start, f.end) or (indic.hedged(text, f.start, f.end) if dev else None)
        if span:
            f.start, f.end = span
            f.label = Label.UNCLEAR
            f.reason = "The client sounds unsure about this, so it needs a yes or no."
            f.could_mean = ["Must-have at launch", "Nice to have later", "Not needed"]
    items: list[Item] = []
    counters: dict[str, int] = {}
    for f in _dedupe(findings):
        counters[f.field] = counters.get(f.field, 0) + 1
        items.append(
            Item(
                id=f"r-{f.field}-{counters[f.field]}",
                field=f.field,
                label=f.label,
                value=f.value,
                quote=Quote(text=original[f.start : f.end], start=f.start, end=f.end),
                source=Source.RULES,
                reason=f.reason,
                could_mean=f.could_mean,
                verified=True,
            )
        )
    return items
