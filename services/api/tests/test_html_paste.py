from briefready.pipeline import analyze
from briefready.text import clean_input
from briefready.verify import quote_is_valid

PLAIN = "Website for my bakery.\nBudget is Rs 25,000 & we need it live by 15 January.\nPages: Home, Menu, Contact."
HTML = (
    '<html><head><style>p{color:red}</style><title>Mail</title></head><body><div class="msg"><p>Website for my <b>bakery</b>.</p>'
    "<p>Budget is Rs&nbsp;25,000 &amp; we need it live by <span style=\"color:red\">15 January</span>.</p>"
    "<ul><li>Pages: Home, Menu, Contact.</li></ul></div><script>alert('budget 10 lakh')</script></body></html>"
)


def confirmed(r):
    return {(i.field, i.value) for i in r.items if i.label.value == "confirmed"}


def test_pasted_html_reads_like_the_plain_message(graph):
    html, plain = analyze(HTML, graph=graph), analyze(PLAIN, graph=graph)
    assert confirmed(html) == confirmed(plain) and len(confirmed(plain)) >= 4
    assert "<" not in html.request and "&nbsp;" not in html.request and "10 lakh" not in html.request
    assert all(quote_is_valid(html.request, i.quote) for i in html.items if i.quote)


def test_angle_brackets_that_are_not_html_are_kept():
    for text in ["Budget < 50k and > 20k", "5 pages <home, menu>", "a <3 for the old design", "Terms & conditions page, R&D blog; copy &copy later"]:
        assert clean_input(text) == text


def test_list_items_and_line_breaks_stay_separate():
    assert clean_input("<ul><li>Home</li><li>Menu</li></ul>Budget 20k<br/>Live by Diwali") == "Home\nMenu\nBudget 20k\nLive by Diwali"
