"""Score the scope-change guard against hand-labelled follow-up messages.

    python evals/run_scope_eval.py [--cases evals/scope-followups.yaml] [--out report.md]

Each agreed brief is analysed (rules only), every Confirmed point is treated as agreed (v1),
then each follow-up message is checked against it.

Scoring (decided before the first run):
- new_work precision: a new-work flag is correct when its field is one the label expects new work in
  (a message asking for Facebook *and* LinkedIn may be labelled with just one of them).
- new_work recall: every expected "field:words" must be matched by a new-work flag of that field whose
  value or quote contains the words.
- change / removal: recall by field (removal also by words); a change or removal on a message labelled
  with none counts as a false alarm.
- unclear_ask: recall on messages labelled `unclear_ask: true`.
- quotes: every flag must quote the message exactly (0 invented quotes).
"""

from __future__ import annotations

import argparse
import sys
import time
from collections import defaultdict
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

from briefready.graph import get_graph  # noqa: E402
from briefready.models import Label  # noqa: E402
from briefready.pipeline import analyze  # noqa: E402
from briefready.scope import check_scope  # noqa: E402
from briefready.verify import quote_is_valid  # noqa: E402


def _match(flags, field: str, words: str) -> bool:
    w = words.casefold()
    return any(f.field == field and (w in f.value.casefold() or w in f.quote.text.casefold()) for f in flags)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--cases", default=str(HERE / "scope-followups.yaml"))
    ap.add_argument("--out")
    args = ap.parse_args()
    data = yaml.safe_load(Path(args.cases).read_text(encoding="utf-8"))
    graph = get_graph()
    briefs = {b["id"]: analyze(b["request"], b.get("type"), graph=graph) for b in data["briefs"]}
    for b in data["briefs"]:
        r = briefs[b["id"]]
        if r.meta.project_type != b["type"]:
            print(f"note: brief {b['id']} classified {r.meta.project_type}, expected {b['type']}")

    m: dict[str, int] = defaultdict(int)
    rows = []
    for fu in data["followups"]:
        r = briefs[fu["brief"]]
        t0 = time.perf_counter()
        res = check_scope(r.request, r.meta.project_type, [i for i in r.items if i.label is Label.CONFIRMED], fu["message"], graph=graph)
        ms = (time.perf_counter() - t0) * 1000
        exp = fu["expect"]
        notes = []
        flags = res.flags
        for f in flags:
            m["quotes"] += 1
            if quote_is_valid(res.message, f.quote):
                m["quotes_ok"] += 1
            else:
                notes.append(f"INVENTED QUOTE {f.quote.text!r}")

        nw = [f for f in flags if f.kind == "new_work"]
        exp_nw = exp.get("new_work") or []
        nw_fields = {e.split(":", 1)[0] for e in exp_nw}
        m["nw_flags"] += len(nw)
        for f in nw:
            if f.field in nw_fields:
                m["nw_correct"] += 1
            else:
                notes.append(f'extra new work {f.field} = "{f.value}"')
        for e in exp_nw:
            field, words = e.split(":", 1)
            m["nw_expected"] += 1
            if _match(nw, field, words):
                m["nw_hit"] += 1
            else:
                notes.append(f"missed new work {e}")

        ch = [f for f in flags if f.kind == "change"]
        exp_ch = exp.get("change") or []
        for field in exp_ch:
            m["ch_expected"] += 1
            if any(f.field == field for f in ch):
                m["ch_hit"] += 1
            else:
                notes.append(f"missed change {field}")
        for f in ch:
            m["ch_flags"] += 1
            if f.field in exp_ch:
                m["ch_correct"] += 1
            else:
                notes.append(f'extra change {f.field} = "{f.value}"')

        rm = [f for f in flags if f.kind == "removal"]
        for e in exp.get("removal") or []:
            field, words = e.split(":", 1)
            m["rm_expected"] += 1
            if _match(rm, field, words):
                m["rm_hit"] += 1
            else:
                notes.append(f"missed removal {e}")
        if rm and not exp.get("removal"):
            m["rm_false"] += len(rm)
            notes.extend(f'extra removal {f.field} = "{f.value}"' for f in rm)

        if exp.get("unclear_ask"):
            m["ask_expected"] += 1
            if any(f.kind == "unclear_ask" for f in flags):
                m["ask_hit"] += 1
            else:
                notes.append("missed add-on ask")

        kinds = ", ".join(f"{f.kind}:{f.field or '-'}" for f in flags) or "no flags"
        rows.append(f"| {fu['id']} | {kinds} | {'; '.join(notes) if notes else 'as labelled'} | {ms:.0f} ms |")

    def pct(a: str, b: str) -> str:
        return f"{100 * m[a] / m[b]:.0f}% ({m[a]}/{m[b]})" if m[b] else "n/a"

    summary = [
        ("New-work flags that are right (precision)", pct("nw_correct", "nw_flags")),
        ("Expected new work found (recall)", pct("nw_hit", "nw_expected")),
        ("Changes to agreed points found", pct("ch_hit", "ch_expected")),
        ("Change flags that are right", pct("ch_correct", "ch_flags")),
        ("Removals found", pct("rm_hit", "rm_expected")),
        ("Removals flagged on messages with none", str(m["rm_false"])),
        ("Add-on asks (\"one small thing\") caught", pct("ask_hit", "ask_expected")),
        ("Flags that quote the message exactly", pct("quotes_ok", "quotes")),
    ]
    report = "\n".join([
        "# Scope-change guard: labelled follow-up messages",
        "",
        f"Run on {time.strftime('%d %b %Y')}, rules only. {len(data['briefs'])} agreed briefs, {len(data['followups'])} follow-up "
        f"messages (`services/api/evals/{Path(args.cases).name}`), written examples labelled by hand before the first run.",
        "",
        "| Metric | Result |",
        "|---|---|",
        *[f"| {k} | {v} |" for k, v in summary],
        "",
        "## Per message",
        "",
        "| Message | Flags | Notes | Time |",
        "|---|---|---|---|",
        *rows,
        "",
    ])
    print(report)
    if args.out:
        Path(args.out).write_text(report, encoding="utf-8")
    return 0 if m["quotes_ok"] == m["quotes"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
