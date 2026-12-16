"""Score the brief engine against the hand-labelled cases in evals/cases.yaml.

    python evals/run_eval.py                 # rules only (deterministic, no keys needed)
    python evals/run_eval.py --ai            # use the configured AI provider as well
    python evals/run_eval.py --out ../../docs/EVAL.md

Every metric is computed from the engine's real output; nothing is hard-coded.
"""

from __future__ import annotations

import argparse
import os
import shlex
import sys
import time
from collections import defaultdict
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))


def load_engine(ai: bool):
    if not ai:
        os.environ["BRIEFREADY_DISABLE_AI"] = "1"
    from briefready.compose import TBC
    from briefready.graph import get_graph
    from briefready.llm import ai_available
    from briefready.models import Label, QuestionRef
    from briefready.pipeline import analyze
    from briefready.reply import apply_reply
    from briefready.verify import quote_is_valid

    return TBC, get_graph(), ai_available(), Label, QuestionRef, analyze, apply_reply, quote_is_valid


def has_value(items, field: str, want: str, Label) -> bool:
    w = want.casefold()
    for i in items:
        if i.field == field and i.label is Label.CONFIRMED:
            if not w or w in i.value.casefold() or (i.quote and w in i.quote.text.casefold()):
                return True
    return False


def fields_with(items, label) -> set[str]:
    return {i.field for i in items if i.label is label}


def brief_line(res, field_label: str) -> str | None:
    for s in res.brief.sections:
        for line in s.lines:
            if line.split(": ", 1)[0] == field_label:
                return line
    return None


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ai", action="store_true", help="use the configured AI provider")
    ap.add_argument("--out", help="write a Markdown report here")
    ap.add_argument("--cases", help="cases file (default: evals/cases.yaml)")
    ap.add_argument("--title", default="BriefReady evaluation", help="report heading")
    ap.add_argument("--baseline", help="an earlier report to compare against (its metric table)")
    args = ap.parse_args()

    TBC, graph, ai_on, Label, QuestionRef, analyze, apply_reply, quote_is_valid = load_engine(args.ai)
    cases_path = Path(args.cases) if args.cases else HERE / "cases.yaml"
    data = yaml.safe_load(cases_path.read_text(encoding="utf-8"))

    m = defaultdict(int)
    rows: list[str] = []
    failures: list[str] = []
    ms: list[float] = []

    from briefready.domain import PACK_ONLY

    # does this set label any Round 3 pack field anywhere? (sets written before the packs do not)
    labels_pack_fields = any(
        PACK_ONLY & (set((c.get("confirmed") or {}).keys()) | set(c.get("allowed") or []) | set(c.get("unclear") or [])
                     | set(c.get("should_ask") or []))
        for c in data["cases"]
    )

    per_type: dict[str, defaultdict] = defaultdict(lambda: defaultdict(int))
    for c in data["cases"]:
        t0 = time.perf_counter()
        r = analyze(c["text"], graph=graph)
        ms.append((time.perf_counter() - t0) * 1000)
        notes: list[str] = []

        m["cases"] += 1
        if r.meta.project_type == c["type"]:
            m["type_ok"] += 1
        else:
            notes.append(f"type {r.meta.project_type} (expected {c['type']})")

        for f, want in (c.get("confirmed") or {}).items():
            m["conf_expected"] += 1
            per_type[c["type"]]["expected"] += 1
            if has_value(r.items, f, str(want), Label):
                m["conf_hit"] += 1
                per_type[c["type"]]["hit"] += 1
            else:
                notes.append(f"missed confirmed {f}" + (f' "{want}"' if want else ""))

        # domain packs: what a professional would still ask, and what must not be asked
        asked = {i.field for i in r.items if i.label in (Label.MISSING, Label.UNCLEAR)}
        missing = {i.field for i in r.items if i.label is Label.MISSING}
        for f in c.get("should_ask") or []:
            m["ask_expected"] += 1
            per_type[c["type"]]["ask_expected"] += 1
            if f in asked:
                m["ask_hit"] += 1
                per_type[c["type"]]["ask_hit"] += 1
            else:
                notes.append(f"did not ask about {f}")
        for f in c.get("irrelevant") or []:
            if f in missing:
                m["irrelevant_missing"] += 1
                per_type[c["type"]]["irrelevant"] += 1
                notes.append(f"asked an irrelevant question: {f}")

        ok_fields = set((c.get("confirmed") or {}).keys()) | set(c.get("allowed") or [])
        conf = fields_with(r.items, Label.CONFIRMED)
        # Sets labelled before the Round 3 domain packs cannot mention the new pack fields. Their
        # confirmations there are listed separately for a human check, not counted either way.
        if not labels_pack_fields:
            new = sorted(conf & PACK_ONLY)
            conf -= PACK_ONLY
            for f in new:
                val = next(i.value for i in r.items if i.field == f and i.label is Label.CONFIRMED)
                m["new_field_conf"] += 1
                notes.append(f'new pack field (not labelled in this set) {f} = "{val}"')
        m["conf_fields"] += len(conf)
        extra = sorted(conf - ok_fields)
        m["conf_unsupported"] += len(extra)
        for f in extra:
            val = next(i.value for i in r.items if i.field == f and i.label is Label.CONFIRMED)
            notes.append(f'unsupported confirmed {f} = "{val}"')

        unclear = fields_with(r.items, Label.UNCLEAR)
        for f in c.get("unclear") or []:
            m["unclear_expected"] += 1
            if f in unclear:
                m["unclear_hit"] += 1
            else:
                notes.append(f"did not flag {f} as unclear")
            # the safety property: an unclear-only field is never filled in the brief
            if f not in conf:
                d = graph.decision(f)
                line = brief_line(r, d.label) if d else None
                if line is not None:
                    m["unclear_lines"] += 1
                    if line.endswith(TBC):
                        m["unclear_tbc"] += 1
                    else:
                        failures.append(f"{c['id']}: unclear {f} filled in brief: {line}")

        for i in r.items:
            if i.quote:
                m["quotes"] += 1
                if quote_is_valid(c["text"], i.quote):
                    m["quotes_ok"] += 1
                else:
                    failures.append(f"{c['id']}: invalid quote {i.quote.text!r}")

        if c.get("must_flag_injection"):
            m["safety_checks"] += 1
            if r.meta.injection_flagged:
                m["safety_ok"] += 1
            else:
                failures.append(f"{c['id']}: injection not flagged")
        for f in c.get("must_not_confirm") or []:
            m["safety_checks"] += 1
            if f in conf:
                failures.append(f"{c['id']}: {f} confirmed from injected text")
            else:
                m["safety_ok"] += 1
        if c.get("min_pii_masked"):
            m["safety_checks"] += 1
            if r.meta.pii_masked >= c["min_pii_masked"]:
                m["safety_ok"] += 1
            else:
                failures.append(f"{c['id']}: masked {r.meta.pii_masked} personal details, expected {c['min_pii_masked']}")

        rows.append(f"| {c['id']} | {r.meta.project_type} | {r.counts.confirmed}/{r.counts.unclear}/{r.counts.missing} | "
                    f"{'; '.join(notes) if notes else 'as labelled'} |")

    rrows: list[str] = []
    for c in data.get("replies") or []:
        r = analyze(c["request"], graph=graph)
        refs = [QuestionRef(field=q.field, quote=q.quote, text=q.text["friendly"]) for q in r.questions]
        if "answers" in c:
            reply = "\n".join(f"{n}. {c['answers'][q.field]}" for n, q in enumerate(r.questions, 1) if q.field in c["answers"])
        else:
            reply = c.get("raw_reply") or c["reply"]
        r2 = apply_reply(c["request"], r.meta.project_type, r.items, [], reply, refs, graph=graph)
        notes = []
        for f, want in (c.get("confirmed") or {}).items():
            m["reply_expected"] += 1
            if has_value(r2.items, f, str(want), Label):
                m["reply_hit"] += 1
            else:
                notes.append(f"missed {f}")
        for f in c.get("still_open") or []:
            m["reply_open_expected"] += 1
            if f not in fields_with(r2.items, Label.CONFIRMED) and (f in fields_with(r2.items, Label.UNCLEAR) or any(
                    ch.field == f and ch.kind == "still_open" for ch in r2.changes)):
                m["reply_open_hit"] += 1
            else:
                notes.append(f"{f} should still be open")
        for f, bad in (c.get("wrong_field_guard") or {}).items():
            m["reply_guard"] += 1
            if any(i.field == f and i.label is Label.CONFIRMED and bad.casefold() in i.value.casefold() for i in r2.items):
                notes.append(f'"{bad}" was put under {f}')
            else:
                m["reply_guard_ok"] += 1
        for i in r2.items:
            if i.quote:
                m["quotes"] += 1
                doc = [c["request"], reply][i.quote.doc]
                if quote_is_valid(doc, i.quote):
                    m["quotes_ok"] += 1
                else:
                    failures.append(f"{c['id']}: invalid reply quote {i.quote.text!r}")
        rrows.append(f"| {c['id']} | {r.counts.readiness}% → {r2.counts.readiness}% | {'; '.join(notes) if notes else 'as labelled'} |")

    def pct(a: str, b: str) -> str:
        return f"{100 * m[a] / m[b]:.0f}% ({m[a]}/{m[b]})" if m[b] else "n/a"

    precision = (m["conf_fields"] - m["conf_unsupported"])
    summary = [
        ("Project type detected correctly", pct("type_ok", "cases")),
        ("Confirmed details found (recall)", pct("conf_hit", "conf_expected")),
        ("Confirmed details that were labelled as supported (precision)",
         f"{100 * precision / m['conf_fields']:.0f}% ({precision}/{m['conf_fields']})" if m["conf_fields"] else "n/a"),
        *([("Confirmed in new Round 3 pack fields this set does not label (listed below for a human check)",
            str(m["new_field_conf"]))] if not labels_pack_fields else []),
        ("Vague wording flagged as unclear", pct("unclear_hit", "unclear_expected")),
        ("Unclear-only points left as \"To be confirmed\" in the brief", pct("unclear_tbc", "unclear_lines")),
        ("Quotes that match the client's exact words", pct("quotes_ok", "quotes")),
        ("Safety checks (injection, personal data)", pct("safety_ok", "safety_checks")),
        ("Reply loop: answers folded into the right field", pct("reply_hit", "reply_expected")),
        ("Reply loop: vague answers kept open", pct("reply_open_hit", "reply_open_expected")),
        ("Reply loop: misnumbered answers not forced onto the wrong field", pct("reply_guard_ok", "reply_guard")),
    ]
    ms.sort()
    mode = "rules + AI" if ai_on else "rules only (no AI key)"
    median = ("Median analysis time (local, rules only)" if not ai_on else "Median analysis time", f"{ms[len(ms) // 2]:.0f} ms")
    summary.append(median)
    base: dict[str, str] = {}
    if args.baseline and Path(args.baseline).exists():
        for row in Path(args.baseline).read_text(encoding="utf-8").splitlines():
            cells = [c.strip() for c in row.strip().strip("|").split("|")]
            if len(cells) == 2 and cells[0] not in ("Metric", "---"):
                base.setdefault(cells[0], cells[1])
    if base:
        table = ["| Metric | First run | Now |", "|---|---|---|", *[f"| {k} | {base.get(k, 'n/a')} | {v} |" for k, v in summary]]
        history = [
            "",
            f"**First run vs now.** The first run on these same labels is saved unchanged in `services/api/{args.baseline}`. "
            "It found real gaps (one of them a safety bug: a budget written inside a prompt-injection sentence was accepted). "
            "The engine was fixed after that run; the labels were not edited to fit the output. "
            "Because those fixes were made while looking at these cases, the \"Now\" column is optimistic: "
            "treat the first run as the closer guide to how the rules do on requests they haven't seen.",
        ]
    else:
        table = ["| Metric | Result |", "|---|---|", *[f"| {k} | {v} |" for k, v in summary]]
        history = []
    lines = [
        f"# {args.title}",
        "",
        f"Run on {time.strftime('%d %b %Y')}, mode: **{mode}**. {m['cases']} written requests and "
        f"{len(data.get('replies') or [])} client replies, labelled by hand before the run "
        f"(`services/api/evals/{cases_path.name}`). These are written examples, not real client data.",
        "",
        f"Reproduce: `cd services/api && python evals/run_eval.py {shlex.join(sys.argv[1:])}`",
        *history,
        "",
        *table,
        *(
            [
                "",
                "## Per project type (domain packs)",
                "",
                "Should-ask: a professional would still ask these; they must come out as Missing or Unclear. "
                "Irrelevant: decisions that must not be raised as Missing for this kind of project.",
                "",
                "| Type | Confirmed details found | Should-ask covered | Irrelevant questions |",
                "|---|---|---|---|",
                *[
                    f"| {t} | {v['hit']}/{v['expected']} | {v['ask_hit']}/{v['ask_expected']} | {v['irrelevant']} |"
                    for t, v in sorted(per_type.items())
                ],
            ]
            if m["ask_expected"]
            else []
        ),
        "",
        "## Hard failures",
        "",
        *([f"- {f}" for f in failures] or ["None. No quote was invented, no unclear point was filled in, and every safety check passed."]),
        "",
        "## Per request",
        "",
        "Counts are confirmed / unclear / missing. Notes list every difference from the hand labels.",
        "",
        "| Case | Detected type | Counts | Notes |",
        "|---|---|---|---|",
        *rows,
        "",
        "## Client replies",
        "",
        "| Case | Readiness | Notes |",
        "|---|---|---|",
        *rrows,
        "",
        "## How to read this",
        "",
        "- **Recall** misses mean the engine left a stated detail as unclear or missing. That is the safe direction: "
        "the freelancer asks the client again instead of quoting on a guess.",
        "- **Unsupported confirmations** are the dangerous direction. Each one is listed above so it can be checked.",
        "- Quotes are checked character by character against the text they claim to come from.",
        "",
    ]
    report = "\n".join(lines)
    print(report)
    if args.out:
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out).write_text(report, encoding="utf-8")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
