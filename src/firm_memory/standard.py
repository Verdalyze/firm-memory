"""Rules and exemplars from graded edits. anon/ask are injected; no model or network access here."""
from collections import defaultdict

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


def rules_from(edits, comments, min_deliverables=2):
    by_slide = defaultdict(int)
    for c in comments:
        by_slide[(c["matter"], c["deliverable"], c["slide"])] += 1
    groups = defaultdict(list)
    for e in edits:
        groups[e["pattern"]].append(e)
    rules = []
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
        rules.append(r)
    return sorted(rules, key=lambda r: -r["sum_grade"])


def exemplars_for(rules, edits, anon, per_rule=2):
    out = []
    for r in rules[:10]:
        picks = sorted((e for e in edits if e["pattern"] == r["pattern"] and e["kind"] in ("title", "text")),
                       key=lambda e: -e["grade"])
        n = 0
        for e in picks:
            b, a = anon(e["before"] or ""), anon(e["after"] or "")
            if b != a and n < per_rule:
                out.append({"pattern": r["pattern"], "before": b, "after": a})
                n += 1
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
