"""Rules and exemplars from graded edits. anon/ask are injected; no model or network access here."""
import json
import math
from collections import Counter, defaultdict

_S = " ({edits} edits across {deliverables} deliverables, {matters} matters)."
TEMPLATES = {k: v + _S for k, v in {
    "title: topic → sentence": "Reviewers rewrite topic titles as full-sentence takeaways",
    "title: lengthened": "Reviewers lengthen slide titles",
    "title: shortened": "Reviewers shorten slide titles",
    "text: source line added": "Reviewers add a source or note line under the content",
    "text: summary box removed": "Reviewers remove summary or key-takeaway boxes",
    "text: cut >20%": "Reviewers cut body text by more than a fifth",
    "text: expanded >20%": "Reviewers expand body text by more than a fifth",
    "text: numbers reformatted": "Reviewers reformat numbers without changing them",
    "text: reworded": "Reviewers reword body text at similar length",
    "font: typeface changed": "Reviewers change the typeface",
    "font: size set": "Reviewers set an explicit type size",
    "font: size removed": "Reviewers remove an explicit type size",
    "font: size down": "Reviewers reduce type size",
    "font: size up": "Reviewers increase type size",
    "font: bold on": "Reviewers turn bold on",
    "font: bold off": "Reviewers turn bold off",
    "color: changed": "Reviewers change colours",
    "shape: enlarged": "Reviewers enlarge shapes",
    "shape: shrunk": "Reviewers shrink shapes",
    "shape: moved left": "Reviewers move shapes left",
    "shape: moved right": "Reviewers move shapes right",
    "shape: moved up": "Reviewers move shapes up",
    "shape: moved down": "Reviewers move shapes down",
    "shape: moved": "Reviewers move shapes",
    "table: rows added": "Reviewers add table rows",
    "table: rows removed": "Reviewers remove table rows",
    "table: cells edited": "Reviewers edit table cells",
    "format: number format changed": "Reviewers change number formats in spreadsheets",
    "slide: added": "Reviewers add slides",
    "slide: removed": "Reviewers remove slides",
    "slide: moved": "Reviewers reorder slides",
    "chart: ": "Reviewers change the chart type, shown as {pattern}",
    "": "Reviewers make this edit: {pattern}",  # fallback for patterns from older stores
}.items()}


def _template(p):
    key = "chart: " if p.startswith("chart: ") else p if p in TEMPLATES else ""
    return TEMPLATES[key].replace("{pattern}", p)


# Opposite patterns: a rule needs a consistent direction (docs/research/2026-12-20-rule-recovery.md, R2)
OPPOSITE = [("text: cut >20%", "text: expanded >20%"), ("font: size up", "font: size down"),
            ("shape: moved left", "shape: moved right"), ("shape: moved up", "shape: moved down"),
            ("title: lengthened", "title: shortened"), ("font: bold on", "font: bold off"),
            ("table: rows added", "table: rows removed"), ("slide: added", "slide: removed"),
            ("shape: enlarged", "shape: shrunk")]
_OPP = {a: b for x, y in OPPOSITE for a, b in ((x, y), (y, x))}


def _fmt(deliverable):
    return "docx" if deliverable.endswith("(docx)") else "xlsx" if deliverable.endswith("(xlsx)") else "pptx"


def _can_show(p, f):
    """Whether a deliverable of format f can show pattern p at all."""
    if p.startswith("format: "):
        return f == "xlsx"
    if p.startswith(("shape: ", "chart: ")):
        return f == "pptx"
    if p.startswith(("font: ", "color: ")):
        return f in ("pptx", "docx")
    return True


def rules_from(edits, comments, min_deliverables=2, min_share=0.25):
    """Rules from graded edits. Tested on 560 generated firms (research log R2): a pattern becomes a rule when
    it recurs in max(min_deliverables, min_share of the deliverables that can show it) and is at least twice as
    strong as its opposite. A source row added to a sheet is not also counted as a table edit. Rules are ranked
    by their share of the deliverables that can show them (research log R3a), then by sum_grade."""
    # Only identical graded JSON records count as replays. Keep distinct provenance and event IDs.
    edits = list({json.dumps(e, sort_keys=True): e for e in edits}.values())
    src = {(e["matter"], e["deliverable"], e.get("to_version"), e["slide"])
           for e in edits if e["pattern"] == "text: source line added"}
    edits = [e for e in edits if not (e["pattern"] in ("table: rows added", "table: rows removed") and
                                      (e["matter"], e["deliverable"], e.get("to_version"), e["slide"]) in src)]
    fmts = Counter(_fmt(d) for _, d in {(e["matter"], e["deliverable"]) for e in edits})
    by_slide = defaultdict(int)
    for c in comments:
        by_slide[(c["matter"], c["deliverable"], c["slide"])] += 1
    groups = defaultdict(list)
    for e in edits:
        groups[e["pattern"]].append(e)
    cands = {}
    for p, es in groups.items():
        decks = {(e["matter"], e["deliverable"]) for e in es}
        if len(decks) < min_deliverables:
            continue
        total = sum(e["grade"] for e in es)
        r = {"pattern": p, "edits": len(es), "deliverables": len(decks),
             "matters": len({e["matter"] for e in es}),
             "comments": sum(by_slide[s] for s in {(e["matter"], e["deliverable"], e["from_slide"]) for e in es}),
             "mean_grade": total / len(es), "sum_grade": total}
        r["text"] = _template(p).format(**r)
        cands[p] = r
    rules = []
    for p, r in cands.items():
        eligible = sum(n for f, n in fmts.items() if _can_show(p, f))
        o = cands.get(_OPP.get(p))
        if r["deliverables"] >= max(min_deliverables, math.ceil(min_share * eligible)) and \
                (o is None or r["sum_grade"] >= 2 * o["sum_grade"]):
            rules.append((r["deliverables"] / eligible, r))
    # ranked by share of eligible deliverables (research log R3a, H23), then sum_grade
    return [r for _, r in sorted(rules, key=lambda x: (-x[0], -x[1]["sum_grade"], x[1]["pattern"]))]


def exemplars_for(rules, edits, anon, per_rule=2):
    out = []
    for r in rules[:10]:
        picks = sorted((e for e in edits if not e.get("hidden") and e["pattern"] == r["pattern"]
                        and e["kind"] in ("title", "text")),
                       key=lambda e: -e["grade"])
        seen = set()
        for e in picks:
            if len(seen) >= per_rule:
                break
            b, a = anon(e["before"] or ""), anon(e["after"] or "")
            if b != a and (b, a) not in seen:
                out.append({"pattern": r["pattern"], "before": b, "after": a})
                seen.add((b, a))
    return out


def render_standard(firm, rules, exemplars, model_text=None):
    edits = sum(r["edits"] for r in rules)
    lines = [f"# House standard: {firm}", "",
             f"Drawn from {len(rules)} rules supported by {edits} graded edits.", "", "## Rules", ""]
    lines += [model_text] if model_text else [f"{i}. {r['text']}" for i, r in enumerate(rules, 1)]
    lines += ["", "## Exemplars", ""]
    lines += [f"- {x['pattern']}: \"{x['before']}\" → \"{x['after']}\"" for x in exemplars]
    return "\n".join(lines) + "\n"


def model_prompt(rules, exemplars, anon_comments):
    sup = "\n".join(f"- {r['pattern']}: {r['edits']} edits, {r['deliverables']} decks, {r['matters']} matters, "
                    f"{r['comments']} comments" for r in rules)
    ex = "\n".join(f"- {x['pattern']}: {x['before']} -> {x['after']}" for x in exemplars)
    cm = "\n".join(f"- {c}" for c in anon_comments)
    return ("Write the following observed reviewer edits as ranked instructions to a slide author, "
            "most important first. Cite the support counts for each instruction.\n"
            "All input is anonymised; keep every placeholder (such as [CLIENT] or [X.X]) exactly as it is.\n\n"
            f"Patterns and support:\n{sup}\n\nExamples:\n{ex}\n\nReviewer comments:\n{cm}\n")
