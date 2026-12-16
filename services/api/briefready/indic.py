"""Hindi and Marathi (Devanagari) understanding for the rules engine.

How the quote guarantee survives a second script:

* ``to_ascii_digits`` maps the Devanagari digits ०-९ one-to-one onto 0-9, so the
  "shadow" text has exactly the same length and offsets as the original. Every
  extractor runs on the shadow, and every quote is still cut from the original,
  in the client's own script.
* Python's ``\\w`` and ``\\b`` treat Devanagari vowel signs and the virama as
  non-word characters, so ``\\b`` would split "चाहिए" into pieces. All patterns
  here use explicit Devanagari-aware boundaries (``_L`` / ``_R``) instead.
* Unicode NFC splits letters with a nukta (ज़ -> ज + ़), and people type both
  "हफ्ते" and "हफ़्ते". Word lists go through ``_w()``, which makes the nukta
  optional and accepts either nasal mark (ं / ँ).

Values are written in plain English with ASCII digits ("₹20,000", "Within 2 weeks"),
because the brief is in English; quotes stay in Hindi or Marathi.
"""

from __future__ import annotations

import re
import unicodedata

from .models import Label

DEV = "ऀ-ॿ"
# word characters for boundaries: the Devanagari block minus the danda "।" and double danda "॥",
# which are punctuation (the Hindi full stop), not part of a word
DEV_WORD = "ऀ-ॣ०-ॿ"
_L = rf"(?<![\w{DEV_WORD}])"
_R = rf"(?![\w{DEV_WORD}])"
DEV_CHAR = re.compile(rf"[{DEV}]")
_DIGITS = str.maketrans("०१२३४५६७८९", "0123456789")
NUKTA = "़"
_NUKTA_BASES = "कखगजडढफयर"


def has_devanagari(text: str) -> bool:
    return bool(DEV_CHAR.search(text))


def to_ascii_digits(text: str) -> str:
    """Same length, same offsets: only the ten Devanagari digits change."""
    return text.translate(_DIGITS)


def _w(word: str) -> str:
    """Regex for one Devanagari word or phrase: nukta optional, ं/ँ interchangeable, flexible spaces."""
    word = unicodedata.normalize("NFC", word).replace(NUKTA, "")
    out = []
    for ch in word:
        if ch in "ंँ":
            out.append("[ंँ]")
        elif ch == " ":
            out.append(r"\s+")
        else:
            out.append(re.escape(ch))
            if ch in _NUKTA_BASES:
                out.append(NUKTA + "?")
    return "".join(out)


def _alt(*words: str) -> str:
    ws = sorted({w for w in words if w}, key=len, reverse=True)  # longest first
    return "(?:" + "|".join(_w(w) for w in ws) + ")"


def _rx(pattern: str) -> re.Pattern[str]:
    return re.compile(pattern, re.IGNORECASE)


# Marathi glues postpositions onto the noun ("बेकरीसाठी", "बुकिंगसह"); Hindi plural/oblique endings too.
_SUF = "(?:" + "|".join(_w(s) for s in ["साठी", "सह", "ला", "ची", "चा", "चे", "च्या", "मध्ये", "ने", "त", "ं", "ें", "ों"]) + ")?"

# ---------------------------------------------------------------- numbers
NUMWORDS: dict[str, float] = {
    # Hindi
    "एक": 1, "डेढ़": 1.5, "दो": 2, "ढाई": 2.5, "तीन": 3, "चार": 4, "पांच": 5, "पाँच": 5, "छह": 6, "छः": 6, "छे": 6,
    "सात": 7, "आठ": 8, "नौ": 9, "दस": 10, "बारह": 12, "पंद्रह": 15, "बीस": 20, "पच्चीस": 25, "तीस": 30,
    "चालीस": 40, "पचास": 50, "साठ": 60, "सत्तर": 70, "अस्सी": 80, "नब्बे": 90, "सौ": 100,
    # Marathi (including the oblique "एका" = one)
    "एका": 1, "दोन": 2, "पाच": 5, "सहा": 6, "नऊ": 9, "दहा": 10, "बारा": 12, "पंधरा": 15, "वीस": 20,
    "पंचवीस": 25, "चाळीस": 40, "पन्नास": 50, "साठ ": 60,
}
_NUMWORD_KEYS = {unicodedata.normalize("NFC", k).replace(NUKTA, "").strip(): v for k, v in NUMWORDS.items()}
NUMW = _alt(*[k.strip() for k in NUMWORDS])
NUM = r"\d{1,3}(?:,\d{2,3})+(?:\.\d+)?|\d+(?:\.\d+)?"


def _numval(s: str) -> float | None:
    s = s.strip()
    t = s.replace(",", "")
    try:
        return float(t)
    except ValueError:
        return _NUMWORD_KEYS.get(unicodedata.normalize("NFC", s).replace(NUKTA, ""))


def _fmt_num(n: float) -> str:
    return str(int(n)) if float(n).is_integer() else f"{n:g}"


def inr(amount: float) -> str:
    """Indian grouping: 1250000 -> ₹12,50,000."""
    n = int(round(amount))
    s = str(n)
    if len(s) <= 3:
        return "₹" + s
    head, tail = s[:-3], s[-3:]
    groups = []
    while len(head) > 2:
        groups.insert(0, head[-2:])
        head = head[:-2]
    if head:
        groups.insert(0, head)
    return "₹" + ",".join(groups) + "," + tail


# ---------------------------------------------------------------- shared bits
NEG_AFTER = _rx(
    _L + _alt("नहीं", "नही", "नहि", "मत", "नको", "नकोय", "नाही", "नाहीं", "बिलकुल नहीं") + _R
    + r"|(?<![a-z])(?:nahi|nahin|nai|mat)(?![a-z])"
)
NEG_BEFORE = _rx(_L + _alt("बिना", "बगैर", "बिगर") + _R)
HEDGE_DV = _rx(_L + _alt("शायद", "हो सके तो", "हो सके", "बाद में", "आगे चलकर", "कदाचित", "नंतर", "पुढे", "जरूरत पड़ी तो") + _R)
# a clause ends at sentence punctuation (including the danda), a comma or a joining word
CLAUSE_END = _rx(r"[.!?;।॥\n]|,\s*|" + _L + _alt("लेकिन", "पर", "पण", "मगर", "बस") + _R + r"|\bbut\b")


def clause_after(text: str, end: int, limit: int = 32) -> str:
    seg = text[end : end + limit]
    m = CLAUSE_END.search(seg)
    return seg[: m.start()] if m else seg


def clause_before(text: str, start: int, limit: int = 32) -> tuple[int, str]:
    lo = max(0, start - limit)
    seg = text[lo:start]
    last = None
    for m in CLAUSE_END.finditer(seg):
        last = m
    if last:
        lo += last.end()
        seg = text[lo:start]
    return lo, seg


def negated_after(text: str, end: int) -> int | None:
    """End offset of a Hindi/Marathi negation that follows a mention in the same clause ("पेमेंट नहीं चाहिए")."""
    seg = clause_after(text, end)
    m = NEG_AFTER.search(seg)
    if not m:
        return None
    # "X नहीं, Y चाहिए" style contrasts are handled by the clause cut; also stop at a new noun clause marker
    stop = re.search(_L + _alt("चाहिए", "हवे", "हवा", "हवी", "पाहिजे") + _R + r".*?" + _L + _alt("नहीं", "नको") + _R, seg)
    if stop and stop.start() < m.start() and seg[: stop.start()].strip():
        return None
    tail = re.match(r"\s*(?:" + _alt("चाहिए", "है", "हैं", "होना", "होगा", "होगी", "हवे", "हवा", "हवी", "पाहिजे", "चालेल") + r")?", seg[m.end():])
    return end + m.end() + (tail.end() if tail else 0)


def negated_before(text: str, start: int) -> int | None:
    lo, seg = clause_before(text, start, 18)
    m = NEG_BEFORE.search(seg)
    return lo + m.start() if m else None


def hedged(text: str, start: int, end: int) -> tuple[int, int] | None:
    """Widen a finding to include a Hindi/Marathi hedge in the same clause ("शायद बाद में ब्लॉग")."""
    lo, seg = clause_before(text, start)
    m = HEDGE_DV.search(seg)
    if m:
        return lo + m.start(), end
    after = clause_after(text, end, 24)
    m = HEDGE_DV.search(after)
    if m:
        return start, end + m.end()
    return None


# ---------------------------------------------------------------- findings (same shape as extract.Finding)
def _finding(field, value, start, end, label=Label.CONFIRMED, reason="", could_mean=None):
    from .extract import Finding

    return Finding(field, value, start, end, label, reason, list(could_mean or []))


# ---------------------------------------------------------------- budget
_CUR_BEFORE = r"(?:₹|" + _w("रु") + r"\.?|" + _w("रू") + r"\.?)"
_CUR_WORD = _alt("रुपये", "रुपए", "रूपये", "रुपया", "रुपयांचे", "रुपयांत", "रु", "रू")
_UNIT = {"हजार": 1_000, "हज़ार": 1_000, "लाख": 100_000, "करोड़": 10_000_000, "करोड": 10_000_000}


def _norm(word: str) -> str:
    return unicodedata.normalize("NFC", word).replace(NUKTA, "")


_UNIT_LOOKUP = {_norm(k): v for k, v in _UNIT.items()}
_UNIT_RX = _alt(*_UNIT)
_BUDGET_CTX = _rx(_L + _alt("बजट", "बजेट", "खर्च", "खर्चा", "खर्चे", "कीमत", "दाम", "रेट", "पैसे", "पैसा", "फीस", "रुपये", "रुपए") + _R
                  + r"|budget|price|cost|₹")
_AMT = rf"(?:{NUM}|{NUMW})"
_MONEY_DV = _rx(
    rf"{_L}(?:(?:{_alt('लगभग', 'करीब', 'तकरीबन', 'तक़रीबन', 'अंदाजे', 'साधारण')})\s+)?"
    rf"(?:{_CUR_BEFORE}\s*)?({_AMT})(?:\s*(?:-|–|से|ते)\s*({_AMT}))?\s*({_UNIT_RX})?(?:\s*({_CUR_WORD}))?"
    rf"(?:\s+({_alt('तक', 'पर्यंत')}))?{_R}"
)
_MONTHLY = _rx(_alt("महीने का", "महीने के", "हर महीने", "प्रति माह", "प्रति महीना", "महिन्याला", "दर महिन्याला", "मासिक") + r"|per month|monthly|/month")
_BUDGET_OPEN_DV = _rx(
    _L + _alt("बजट", "बजेट") + r"[^.!?।\n]{0,14}?" + _alt("तय नहीं", "फिक्स नहीं", "फाइनल नहीं", "पता नहीं", "ठरलेले नाही", "ठरले नाही", "नक्की नाही") + _R
)


def find_budget(text: str) -> list:
    out = []
    for m in _MONEY_DV.finditer(text):
        a, b, unit, curword = m.group(1), m.group(2), m.group(3), m.group(4)
        cur_before = re.match(rf"(?:\S+\s+)?{_CUR_BEFORE}", m.group(0))
        if not (unit or curword or cur_before):
            continue  # a bare number is not money
        sent_lo = max(text.rfind(c, 0, m.start()) for c in ".!?।\n") + 1
        sent_hi = min([i for i in (text.find(c, m.end()) for c in ".!?।\n") if i != -1] or [len(text)])
        sentence = text[sent_lo:sent_hi]
        if not (curword or cur_before) and not _BUDGET_CTX.search(sentence):
            continue  # "बीस हज़ार छात्र" is a count, not a budget
        if cur_before and not (unit or curword) and not DEV_CHAR.search(m.group(0)):
            continue  # a plain "₹20,000" is already found by the English rule on the shadow text
        mult = _UNIT_LOOKUP.get(_norm(unit), 1) if unit else 1
        va, vb = _numval(a), _numval(b) if b else None
        if va is None:
            continue
        value = inr(va * mult) + (f"–{inr(vb * mult)}" if vb else "")
        pre = text[m.start() : m.start() + 12]
        if re.match(_alt("लगभग", "करीब", "तकरीबन", "अंदाजे"), pre):
            value = "About " + value
        if m.group(5):
            value = "Up to " + value
        if _MONTHLY.search(sentence):
            value += " per month"
        out.append(_finding("budget", value, m.start(), m.end()))
    for m in _BUDGET_OPEN_DV.finditer(text):
        out.append(_finding("budget", "Budget not fixed yet", m.start(), m.end(), Label.UNCLEAR,
                            "The client hasn't set a budget yet, so the scope can't be sized against it.",
                            ["Under ₹15k", "₹15k–₹40k", "Above ₹40k"]))
    return out


# ---------------------------------------------------------------- deadline
_DUR_UNIT = {
    "days": ["दिन", "दिनों", "दिवस", "दिवसांत", "दिवसात", "दिवसांमध्ये"],
    "weeks": ["हफ्ते", "हफ्तों", "हफ़्ते", "हफ़्तों", "हफ्ता", "सप्ताह", "आठवडा", "आठवड्यात", "आठवड्यांत", "आठवड्यांमध्ये", "आठवडे"],
    "months": ["महीने", "महीनों", "महीना", "माह", "महिना", "महिन्यात", "महिन्यांत", "महिन्यांमध्ये", "महिने"],
}
_DUR_LOOKUP = {unicodedata.normalize("NFC", w).replace(NUKTA, ""): u for u, ws in _DUR_UNIT.items() for w in ws}
_DUR_RX = _alt(*[w for ws in _DUR_UNIT.values() for w in ws])
_WITHIN = _alt("में", "के अंदर", "के अन्दर", "के भीतर", "तक", "भर में", "के बीच")
_DEADLINE_DUR = _rx(rf"{_L}(?:{_alt('अगले')}\s+)?({_AMT})\s*({_DUR_RX})(?:\s*({_WITHIN}))?{_R}")
_HI_MONTHS = {
    "जनवरी": "January", "फ़रवरी": "February", "फरवरी": "February", "मार्च": "March", "अप्रैल": "April", "एप्रिल": "April",
    "मई": "May", "मे": "May", "जून": "June", "जुलाई": "July", "जुलै": "July", "अगस्त": "August", "ऑगस्ट": "August",
    "सितंबर": "September", "सितम्बर": "September", "सप्टेंबर": "September", "अक्टूबर": "October", "ऑक्टोबर": "October",
    "नवंबर": "November", "नवम्बर": "November", "नोव्हेंबर": "November", "दिसंबर": "December", "दिसम्बर": "December", "डिसेंबर": "December",
}
_MONTH_LOOKUP = {unicodedata.normalize("NFC", k).replace(NUKTA, ""): v for k, v in _HI_MONTHS.items()}
_MONTH_RX = _alt(*_HI_MONTHS)
_BY = _alt("तक", "से पहले", "के पहले", "पहले", "पर्यंत", "च्या आधी", "आधी", "पूर्वी", "पर्यंतच")
_FESTIVALS = {
    "दिवाली": "Diwali", "दीवाली": "Diwali", "दिवाळी": "Diwali", "होली": "Holi", "ईद": "Eid", "क्रिसमस": "Christmas",
    "नए साल": "New Year", "नवीन वर्ष": "New Year", "नवरात्रि": "Navratri", "नवरात्री": "Navratri",
    "गणेश चतुर्थी": "Ganesh Chaturthi", "गणपती": "Ganpati", "दशहरा": "Dussehra", "दसरा": "Dussehra",
    "रक्षाबंधन": "Raksha Bandhan", "पोंगल": "Pongal", "ओणम": "Onam",
}
_FEST_LOOKUP = {unicodedata.normalize("NFC", k).replace(NUKTA, ""): v for k, v in _FESTIVALS.items()}
_DEADLINE_DATE = _rx(rf"{_L}(\d{{1,2}})\s*({_MONTH_RX})(?:\s+(\d{{4}}))?\s*({_BY}){_R}")
_DEADLINE_FEST = _rx(rf"{_L}({_alt(*_FESTIVALS)})(?:\s*{_alt('के', 'की', 'च्या')})?\s*({_BY}){_R}")
_DEADLINE_NEXT = _rx(
    rf"{_L}({_alt('अगले', 'इस', 'पुढच्या', 'पुढील', 'या')})\s+({_alt('हफ्ते', 'हफ़्ते', 'सप्ताह', 'महीने', 'आठवड्यात', 'आठवड्या', 'महिन्यात', 'महिन्या')})"
    rf"(?:\s*({_alt('तक', 'के अंत तक', 'के आखिर तक', 'पर्यंत', 'में')}))?{_R}"
)
# mixed script: "next week तक", "15 January तक", "monday तक"
_DEADLINE_MIXED = _rx(
    r"(?<![a-z])((?:next|this)\s+(?:week|month|monday|tuesday|wednesday|thursday|friday|saturday|sunday)|"
    r"\d{1,2}(?:st|nd|rd|th)?\s+(?:jan|feb|mar|apr|may|jun|jul|aug|sep|sept|oct|nov|dec)[a-z]*|"
    r"(?:monday|tuesday|wednesday|thursday|friday|saturday|sunday)|end\s+of\s+(?:the\s+)?(?:week|month))"
    rf"\s+({_alt('तक', 'से पहले', 'के पहले', 'पर्यंत')}|tak|se\s+pehle|se\s+pahle){_R}"
)
_DEADLINE_OPEN_DV = _rx(
    _L + _alt("कोई जल्दी नहीं", "जल्दी नहीं है", "डेडलाइन तय नहीं", "तारीख तय नहीं", "टाइम की कोई टेंशन नहीं", "घाई नाही") + _R
)


def _date_hint(phrase: str) -> str:
    from .extract import _date_hint as en_hint

    return en_hint("by " + phrase)


def find_deadline(text: str) -> list:
    out = []
    for m in _DEADLINE_DUR.finditer(text):
        n = _numval(m.group(1))
        unit = _DUR_LOOKUP.get(unicodedata.normalize("NFC", m.group(2)).replace(NUKTA, ""))
        if n is None or not unit:
            continue
        # a duration needs "में/तक/within", or a Marathi locative form ("आठवड्यात"), or "अगले"
        locative = m.group(2).endswith(("त", "ांत")) or m.group(3) or m.group(0).startswith(("अगले",))
        if not locative:
            continue
        singular = unit[:-1] if n == 1 else unit
        out.append(_finding("deadline", f"Within {_fmt_num(n)} {singular}", m.start(), m.end()))
    for m in _DEADLINE_DATE.finditer(text):
        month = _MONTH_LOOKUP.get(unicodedata.normalize("NFC", m.group(2)).replace(NUKTA, ""), m.group(2))
        phrase = f"{int(m.group(1))} {month}" + (f" {m.group(3)}" if m.group(3) else "")
        before = "Before" if re.search(_alt("पहले", "आधी", "पूर्वी"), m.group(4)) else "By"
        out.append(_finding("deadline", f"{before} {phrase}", m.start(), m.end(), reason=_date_hint(phrase)))
    for m in _DEADLINE_FEST.finditer(text):
        fest = _FEST_LOOKUP.get(unicodedata.normalize("NFC", m.group(1)).replace(NUKTA, ""), m.group(1))
        before = "Before" if re.search(_alt("पहले", "आधी", "पूर्वी"), m.group(2)) else "By"
        out.append(_finding("deadline", f"{before} {fest}", m.start(), m.end(), reason=_date_hint(fest)))
    for m in _DEADLINE_NEXT.finditer(text):
        which = "next" if re.match(_alt("अगले", "पुढच्या", "पुढील"), m.group(1)) else "this"
        unit = "month" if re.search(_alt("महीने", "महिन्या", "महिन्यात"), m.group(2)) else "week"
        if not m.group(3) and which == "this":
            continue  # "इस महीने" alone may just be when they are writing
        out.append(_finding("deadline", f"By {which} {unit}", m.start(), m.end(), reason=_date_hint(f"{which} {unit}")))
    for m in _DEADLINE_MIXED.finditer(text):
        out.append(_finding("deadline", "By " + re.sub(r"\s+", " ", m.group(1)), m.start(), m.end(), reason=_date_hint(m.group(1))))
    for m in _DEADLINE_OPEN_DV.finditer(text):
        out.append(_finding("deadline", "No fixed deadline", m.start(), m.end(), Label.UNCLEAR,
                            "No date is fixed, so the work can't be scheduled or priced.",
                            ["Within 2 weeks", "Within 1 month", "A specific launch date"]))
    return out


# ---------------------------------------------------------------- pages
_PAGES = {
    "Home": ["होम", "होमपेज", "मुख्य पेज", "मुखपृष्ठ"],
    "About": ["हमारे बारे में", "अबाउट", "अबाउट अस", "आमच्याबद्दल", "आमच्या बद्दल", "परिचय"],
    "Menu": ["मेनू", "मेन्यू", "मेनु"],
    "Contact": ["संपर्क", "कॉन्टैक्ट", "कांटेक्ट", "कॉन्टॅक्ट"],
    "Services": ["सेवाएँ", "सेवाएं", "सेवा", "सर्विसेज़", "सर्विसेस", "सर्विस"],
    "Gallery": ["गैलरी", "गॅलरी", "फोटो गैलरी"],
    "Blog": ["ब्लॉग"],
    "Products": ["प्रोडक्ट्स", "उत्पाद", "उत्पादने"],
    "Pricing": ["प्राइसिंग", "रेट लिस्ट", "दरपत्रक"],
    "FAQ": ["एफएक्यू", "सवाल जवाब", "प्रश्नोत्तर"],
    "Team": ["टीम"],
    "Booking": ["बुकिंग पेज"],
}
_PAGE_LOOKUP = {unicodedata.normalize("NFC", w).replace(NUKTA, ""): k for k, ws in _PAGES.items() for w in ws}
_PAGE_NAME = _rx(_L + "(" + _alt(*[w for ws in _PAGES.values() for w in ws]) + ")" + _SUF + _R)
_PAGE_WORD = _rx(_L + _alt("पेज", "पेजेस", "पेजेज़", "पृष्ठ", "पान", "पाने", "सेक्शन", "टैब") + _SUF + _R + r"|(?<![a-z])pages?(?![a-z])")
_PAGE_COUNT = _rx(rf"{_L}({_AMT})\s*{_alt('पेज', 'पेजेस', 'पेजेज़', 'पृष्ठ', 'पानी', 'पाने')}{_SUF}{_R}")


def _sentences(text: str) -> list[tuple[int, int]]:
    spans, pos = [], 0
    for m in re.finditer(r"[.!?।॥]+|\n+", text):
        if m.start() > pos:
            spans.append((pos, m.start()))
        pos = m.end()
    if pos < len(text):
        spans.append((pos, len(text)))
    return spans


def find_pages(text: str) -> list:
    out = []
    for m in _PAGE_COUNT.finditer(text):
        n = _numval(m.group(1))
        if n and n == int(n) and 0 < n < 200:
            out.append(_finding("pages", f"{int(n)} page{'s' if n > 1 else ''}", m.start(), m.end()))
    for s, e in _sentences(text):
        sent = text[s:e]
        if not _PAGE_WORD.search(sent):
            continue
        names = list(_PAGE_NAME.finditer(sent))
        # "संपर्क फॉर्म" is a feature, not a page
        names = [n for n in names if not re.match(r"\s*" + _alt("फॉर्म", "फार्म", "नंबर", "बटन", "जानकारी"), sent[n.end():])]
        if not names:
            continue
        labels: list[str] = []
        for n in names:
            lab = _PAGE_LOOKUP.get(unicodedata.normalize("NFC", n.group(1)).replace(NUKTA, ""))
            if lab and lab not in labels:
                labels.append(lab)
        if labels:
            out.append(_finding("pages", "Pages: " + ", ".join(labels), s + names[0].start(), s + names[-1].end()))
    return out


# ---------------------------------------------------------------- features (names match extract.FEATURES exactly)
FEATURES_DV: list[tuple[str, list[str]]] = [
    ("Online ordering", ["ऑनलाइन ऑर्डर", "ऑनलाईन ऑर्डर", "ऑर्डर लेना", "ऑर्डर ले", "ऑर्डर आए", "ऑर्डर आएँ", "ऑर्डर आएं", "ऑर्डर आ सकें",
                         "ऑर्डर कर सकें", "ऑर्डर बुक", "ऑर्डर घेता", "ऑर्डर देता", "ऑर्डर वाली"]),
    ("Table / appointment booking", ["अपॉइंटमेंट", "अपॉईंटमेंट", "अपॉइंटमेंट्स", "बुकिंग", "टेबल बुक", "स्लॉट बुक", "बुक कर सकें", "बुक करू शकतील"]),
    ("Online payments", ["ऑनलाइन पेमेंट", "पेमेंट गेटवे", "पेमेंट", "भुगतान", "पैसे ऑनलाइन", "पेमेंट्स"]),
    ("User login / accounts", ["लॉगिन", "लॉग इन", "लॉगइन", "साइन अप", "रजिस्ट्रेशन", "अकाउंट"]),
    ("Contact / enquiry form", ["संपर्क फॉर्म", "कॉन्टैक्ट फॉर्म", "इंक्वायरी फॉर्म", "एनक्वायरी फॉर्म", "पूछताछ फॉर्म", "चौकशी फॉर्म"]),
    ("WhatsApp chat button", ["व्हाट्सएप", "व्हाट्सऐप", "वॉट्सऐप", "वाट्सएप", "व्हॉट्सॲप", "व्हाट्सअप", "व्हॉट्सअ‍ॅप", "व्हाट्सॲप"]),
    ("Google Maps / location", ["गूगल मैप", "मैप", "नक्शा", "लोकेशन", "नकाशा"]),
    ("Photo gallery", ["फोटो गैलरी", "गैलरी", "गॅलरी"]),
    ("Blog", ["ब्लॉग"]),
    ("Online store / cart", ["ऑनलाइन स्टोर", "ऑनलाइन दुकान", "ऑनलाइन शॉप", "कार्ट", "ई-कॉमर्स", "ईकॉमर्स"]),
    ("Admin panel", ["एडमिन पैनल", "एडमिन पॅनल", "एडमिन डैशबोर्ड"]),
    ("Reviews / testimonials", ["रिव्यू", "रिव्यूज़", "समीक्षा", "टेस्टिमोनियल"]),
    ("Push notifications", ["नोटिफिकेशन", "नोटिफिकेशन्स", "सूचना भेज"]),
    ("Delivery tracking", ["ऑर्डर ट्रैकिंग", "डिलीवरी ट्रैकिंग", "ट्रैक कर सकें"]),
]
_FEATURES_DV = [(name, _rx(_L + "(?:" + _alt(*ws) + ")" + _SUF + _R)) for name, ws in FEATURES_DV]
_LANGS = _alt("हिंदी", "हिन्दी", "इंग्लिश", "अंग्रेजी", "अंग्रेज़ी", "मराठी", "गुजराती", "तमिल", "बंगाली")
_MULTILANG = _rx(rf"{_L}{_LANGS}\s*(?:{_alt('और', 'व', 'आणि', 'एवं')}|,|\+|&)\s*{_LANGS}{_R}")


def find_features(text: str) -> list:
    out = []
    for name, rx in _FEATURES_DV:
        wanted = excluded = False
        for m in rx.finditer(text):
            neg_end = negated_after(text, m.end())
            neg_start = negated_before(text, m.start())
            if neg_end is not None or neg_start is not None:
                if not excluded:
                    out.append(_finding("features", f"Not needed: {name.lower()}", neg_start if neg_start is not None else m.start(),
                                        neg_end if neg_end is not None else m.end(),
                                        reason="The client excluded this, which narrows the scope."))
                excluded = True
            elif not wanted:
                out.append(_finding("features", name, m.start(), m.end()))
                wanted = True
    for m in _MULTILANG.finditer(text):
        out.append(_finding("features", "Multiple languages", m.start(), m.end()))
    return out


def apply_negation_after(text: str, findings: list) -> None:
    """Hindi puts the negation after the thing ("UPI नहीं चाहिए"); fix English-rule features found on the shadow text."""
    for f in findings:
        if f.field != "features" or f.label is not Label.CONFIRMED or f.value.startswith("Not needed"):
            continue
        end = negated_after(text, f.end)
        if end is not None:
            f.value = f"Not needed: {f.value.lower()}"
            f.end = end
            f.reason = "The client excluded this, which narrows the scope."


# ---------------------------------------------------------------- platform, scope, formats
_ANDROID = _alt("एंड्रॉइड", "एंड्रॉयड", "एंड्राइड", "अँड्रॉइड", "एंड्रोइड")
_IOS = _alt("आईफोन", "आयफोन", "आईओएस", "आयओएस", "एप्पल")
_PLATFORM_DV = _rx(rf"{_L}(?:({_ANDROID})|({_IOS})|android|ios|iphone)(?:\s*(?:{_alt('और', 'व', 'आणि')}|,|&|\+)\s*(?:({_ANDROID})|({_IOS})|android|ios|iphone))?"
                   rf"(?:\s*{_alt('दोनों', 'दोन्ही')})?{_R}")
_SCOPE_UNITS = {
    "posts": ["पोस्ट", "पोस्ट्स", "पोस्टें"], "reels": ["रील", "रील्स", "रीलें"], "videos": ["वीडियो", "व्हिडिओ"],
    "stories": ["स्टोरी", "स्टोरीज़", "स्टोरीज"], "posters": ["पोस्टर", "पोस्टर्स"], "banners": ["बैनर", "बॅनर"],
    "articles": ["आर्टिकल", "लेख"], "logos": ["लोगो"], "designs": ["डिज़ाइन", "डिजाइन", "डिझाईन"],
    "screens": ["स्क्रीन"], "products": ["प्रोडक्ट", "प्रोडक्ट्स"],
}
_SCOPE_LOOKUP = {unicodedata.normalize("NFC", w).replace(NUKTA, ""): u for u, ws in _SCOPE_UNITS.items() for w in ws}
_SCOPE_DV = _rx(rf"{_L}({NUM}|{NUMW})\s*({_alt(*[w for ws in _SCOPE_UNITS.values() for w in ws])}){_R}")


def find_misc(text: str) -> list:
    out = []
    for m in _PLATFORM_DV.finditer(text):
        g = m.group(0)
        if not DEV_CHAR.search(g):
            continue  # pure Latin "android" is handled by the English rules
        names = []
        if m.group(1) or m.group(3) or re.search("android", g, re.I):
            names.append("Android")
        if m.group(2) or m.group(4) or re.search("ios|iphone", g, re.I):
            names.append("iOS")
        out.append(_finding("platform", " and ".join(names), m.start(), m.end()))
    for m in _SCOPE_DV.finditer(text):
        n = _numval(m.group(1))
        unit = _SCOPE_LOOKUP.get(unicodedata.normalize("NFC", m.group(2)).replace(NUKTA, ""))
        if n is None or not unit:
            continue
        label = unit if n != 1 else unit.rstrip("s")
        out.append(_finding("scope", f"{_fmt_num(n)} {label}", m.start(), m.end()))
    return out


# ---------------------------------------------------------------- people: who approves, who provides content, revisions
_ROLES = {
    "पापा": "Father", "पिताजी": "Father", "पिता जी": "Father", "बाबा": "Father", "मम्मी": "Mother", "माँ": "Mother", "आई": "Mother",
    "भाई": "Brother", "भैया": "Brother", "भाऊ": "Brother", "बहन": "Sister", "दीदी": "Sister", "पति": "Husband", "पत्नी": "Wife",
    "पार्टनर": "Partner", "बॉस": "Boss", "मैनेजर": "Manager", "मालिक": "Owner", "डायरेक्टर": "Director", "प्रिंसिपल": "Principal",
    "टीम": "Team", "कमेटी": "Committee", "समिती": "Committee", "सर": "Sir",
}
_ROLE_LOOKUP = {unicodedata.normalize("NFC", k).replace(NUKTA, ""): v for k, v in _ROLES.items()}
_ROLE_RX = _alt(*_ROLES)
_MY = _alt("मेरे", "मेरी", "मेरा", "हमारे", "हमारी", "हमारा", "माझे", "माझा", "माझी", "आमचे", "आमचा", "आमची")
_APPROVE_VERB = _alt("देखेंगे", "देखेगा", "देखेगी", "अप्रूव करेंगे", "अप्रूव करेगा", "अप्रूव करेगी", "फाइनल करेंगे", "फाइनल करेगा",
                     "तय करेंगे", "फैसला करेंगे", "फैसला लेंगे", "देंगे", "देगा", "देगी", "ठरवतील", "ठरवेल", "मंजूर करतील", "बघतील")
_APPROVER_DV = [
    _rx(rf"{_L}(?:{_alt('फाइनल', 'अंतिम')}\s+)?{_alt('अप्रूवल', 'मंजूरी', 'मंज़ूरी', 'फैसला', 'निर्णय', 'अप्रूव्हल')}[^.!?।\n]{{0,24}}?{_MY}\s+({_ROLE_RX})\s+{_APPROVE_VERB}{_R}"),
    _rx(rf"{_L}{_MY}\s+({_ROLE_RX})\s+(?:{_alt('ही', 'च')}\s+)?(?:{_alt('फाइनल', 'अंतिम')}\s+)?(?:{_alt('अप्रूवल', 'फैसला', 'मंजूरी')}\s+)?{_APPROVE_VERB}{_R}"),
]
_PROVIDE_ITEMS = {"content": ["कंटेंट", "कंटेन्ट", "मजकूर", "टेक्स्ट"], "photos": ["फोटो", "फ़ोटो", "फोटोज़", "तस्वीरें", "तस्वीर", "फोटोस"],
                  "logo": ["लोगो"], "menu": ["मेनू"], "details": ["जानकारी", "माहिती", "डिटेल्स"]}
_PROVIDE_LOOKUP = {unicodedata.normalize("NFC", w).replace(NUKTA, ""): k for k, ws in _PROVIDE_ITEMS.items() for w in ws}
_PROVIDE_ITEM_RX = _alt(*[w for ws in _PROVIDE_ITEMS.values() for w in ws])
_PROVIDE_DV = _rx(
    rf"{_L}((?:{_PROVIDE_ITEM_RX})(?:\s*(?:{_alt('और', 'व', 'आणि')}|,)\s*(?:{_PROVIDE_ITEM_RX}))*)\s+"
    rf"(?:{_alt('मैं', 'हम', 'मी', 'आम्ही')}\s+)?(?:{_alt('खुद', 'स्वतः')}\s+)?"
    rf"{_alt('दूँगा', 'दूंगा', 'दूँगी', 'दूंगी', 'देंगे', 'दे दूँगा', 'दे देंगे', 'भेज दूँगा', 'भेज दूंगा', 'भेजेंगे', 'भेज देंगे', 'देईन', 'देऊ', 'पाठवतो', 'पाठवू', 'प्रोवाइड करेंगे')}{_R}"
)
_REVISIONS_DV = _rx(rf"{_L}({_AMT})\s*(?:{_alt('बार', 'वेळा', 'राउंड')}\s+)?(?:{_alt('का', 'के', 'की')}\s+)?{_alt('बदलाव', 'बदल', 'चेंज', 'चेंजेस', 'रिविज़न', 'रिवीजन', 'रिव्हिजन', 'करेक्शन')}{_R}")
_DOMAIN_HAS = _rx(rf"{_L}({_alt('डोमेन', 'होस्टिंग', 'डोमेन और होस्टिंग', 'डोमेन आणि होस्टिंग')})[^.!?।\n]{{0,22}}?{_alt('पहले से', 'आधीच', 'already')}[^.!?।\n]{{0,10}}?{_alt('है', 'हैं', 'आहे')}{_R}"
                  rf"|{_L}({_alt('डोमेन', 'होस्टिंग')})\s+{_alt('हमारे पास', 'मेरे पास', 'आमच्याकडे', 'माझ्याकडे')}\s+(?:{_alt('पहले से', 'आधीच')}\s+)?{_alt('है', 'हैं', 'आहे')}{_R}")
_DOMAIN_NEED = _rx(rf"{_L}({_alt('डोमेन', 'होस्टिंग')})\s+(?:{_alt('भी', 'पण')}\s+)?{_alt('चाहिए', 'लेना है', 'खरीदना है', 'हवे', 'पाहिजे', 'लेना होगा')}{_R}")


def find_people(text: str) -> list:
    out = []
    for rx in _APPROVER_DV:
        for m in rx.finditer(text):
            role = _ROLE_LOOKUP.get(unicodedata.normalize("NFC", m.group(1)).replace(NUKTA, ""), m.group(1))
            out.append(_finding("approver", f"{role} approves", m.start(), m.end()))
    for m in _PROVIDE_DV.finditer(text):
        parts = re.split(r"\s*(?:,|" + _alt("और", "व", "आणि") + r")\s*", m.group(1))
        names = []
        for p in parts:
            k = _PROVIDE_LOOKUP.get(unicodedata.normalize("NFC", p.strip()).replace(NUKTA, ""))
            if k and k not in names:
                names.append(k)
        if names:
            out.append(_finding("content", "Client provides " + " and ".join(names), m.start(), m.end()))
    for m in _REVISIONS_DV.finditer(text):
        n = _numval(m.group(1))
        if n and n == int(n) and n < 50:
            out.append(_finding("revisions", f"{int(n)} revision{'s' if n > 1 else ''}", m.start(), m.end()))
    for m in _DOMAIN_HAS.finditer(text):
        what = (m.group(1) or m.group(2) or "")
        thing = "domain and hosting" if re.search(_w("होस्टिंग"), what) and re.search(_w("डोमेन"), what) else (
            "hosting" if re.search(_w("होस्टिंग"), what) else "domain")
        out.append(_finding("domain_hosting", f"Client already has {thing}", m.start(), m.end()))
    for m in _DOMAIN_NEED.finditer(text):
        thing = "hosting" if re.search(_w("होस्टिंग"), m.group(1)) else "domain"
        out.append(_finding("domain_hosting", f"Needs {thing} set up", m.start(), m.end()))
    return out


# ---------------------------------------------------------------- audience (the client's business)
_BIZ = {
    "दुकान": "Shop", "कपड़ों की दुकान": "Clothing shop", "मिठाई की दुकान": "Sweet shop", "किराना दुकान": "Grocery shop",
    "रेस्टोरेंट": "Restaurant", "रेस्टॉरंट": "Restaurant", "होटल": "Hotel", "ढाबा": "Dhaba", "कैफ़े": "Cafe", "कैफे": "Cafe", "कॅफे": "Cafe",
    "बेकरी": "Bakery", "सैलून": "Salon", "सलून": "Salon", "पार्लर": "Parlour", "ब्यूटी पार्लर": "Beauty parlour",
    "कोचिंग": "Coaching", "कोचिंग सेंटर": "Coaching centre", "क्लासेस": "Classes", "ट्यूशन": "Tuition classes",
    "क्लिनिक": "Clinic", "दवाखाना": "Clinic", "दवाखान्या": "Clinic", "अस्पताल": "Hospital", "हॉस्पिटल": "Hospital",
    "स्कूल": "School", "शाळा": "School", "कॉलेज": "College", "जिम": "Gym", "कंपनी": "Company", "स्टार्टअप": "Startup",
    "बुटीक": "Boutique", "ज्वेलरी शॉप": "Jewellery shop", "फार्मेसी": "Pharmacy", "मेडिकल स्टोर": "Medical store",
    "ट्रैवल एजेंसी": "Travel agency", "एनजीओ": "NGO", "संस्था": "Organisation", "गैराज": "Garage", "स्टूडियो": "Studio",
}
_BIZ_LOOKUP = {unicodedata.normalize("NFC", k).replace(NUKTA, ""): v for k, v in _BIZ.items()}
_BIZ_RX = _alt(*_BIZ)
_OWN = _alt("मेरी", "मेरे", "मेरा", "हमारी", "हमारे", "हमारा", "अपनी", "अपने", "अपना", "माझ्या", "माझी", "माझा", "आमच्या", "आमची", "आमचा")
_FOR = _alt("के लिए", "का", "की", "के", "वाले", "वाली", "है", "साठी", "चे", "ची", "चा", "च्या")
_AUDIENCE_DV = _rx(rf"{_L}{_OWN}\s+(?:\S+\s+){{0,2}}?({_BIZ_RX})(?:\s*{_FOR}|{_alt('साठी', 'ला')}){_R}")


def find_audience(text: str) -> list:
    out = []
    for m in _AUDIENCE_DV.finditer(text):
        biz = _BIZ_LOOKUP.get(unicodedata.normalize("NFC", m.group(1)).replace(NUKTA, ""), m.group(1))
        out.append(_finding("audience", biz, m.start(), m.end()))
    return out


def find_indic(text: str) -> list:
    """All Devanagari findings for one (shadow) text. Cheap no-op for text without Devanagari."""
    if not has_devanagari(text):
        return []
    return find_budget(text) + find_deadline(text) + find_pages(text) + find_features(text) + find_misc(text) + find_people(text) + find_audience(text)
