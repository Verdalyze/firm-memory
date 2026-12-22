"""Page-anatomy summary: real set-R pages vs generated candidates.

Reads corpus/research/anatomy/coding.jsonl (one record per coded page, keys per
docs/research/protocols/page-anatomy-codebook.md) and prints the tables used in
docs/research/2026-12-22-page-anatomy.md.

    python scripts/page_anatomy.py [path/to/coding.jsonl]
"""
import json
import statistics as st
import sys
from collections import defaultdict
from pathlib import Path

PATH = Path(sys.argv[1] if len(sys.argv) > 1 else "corpus/research/anatomy/coding.jsonl")
SOURCES = ["real", "claude_html", "gpt_native"]
BOOL = ["markers", "bar_end_labels", "alt_ranges", "implied_strip", "method_column",
        "sensitivity_grid", "grouped_headers", "summary_rows", "badges", "source_line", "subtitle"]
NUM = ["panels", "series_colours", "ref_lines", "table_rows", "callouts", "footnotes",
       "title_words", "numbers"]
# Visibility weight (how quickly a banker notices the element's absence), fixed before ranking.
# Branding is left out: candidates are unbranded or use a fictitious firm by design.
VIS = {"implied_strip": 3, "sensitivity_grid": 3, "method_column": 2, "alt_ranges": 2,
       "markers": 1, "badges": 1, "grouped_headers": 2, "summary_rows": 2, "callouts_any": 2,
       "ref_lines_any": 3, "dense_numbers": 3, "low_whitespace": 2, "multi_palette": 2,
       "chart_present": 3, "footnotes_4plus": 1,
       # slide-type-conditional items (share among pages of that type only)
       "dcf_cash_flow_build": 3, "dcf_sensitivity": 3, "ff_implied_strip": 3,
       "ff_alt_or_markers": 2, "precedent_chart": 2}


def load():
    rows = [json.loads(line) for line in PATH.read_text().splitlines() if line.strip()]
    for r in rows:
        r["chart_present"] = r["chart_types"] != ["none"]
        r["branding_logo"] = r["branding"] in ("logo", "logo+bar")
        r["dense_numbers"] = r["numbers"] > 60
        r["low_whitespace"] = r["whitespace"] == "low"
        r["multi_palette"] = r["palette"] == "multi"
        r["footnotes_4plus"] = r["footnotes"] >= 4
        r["callouts_any"] = r["callouts"] > 0
        r["ref_lines_any"] = r["ref_lines"] > 0
        t = r["slide_type"]
        # "build" = a year-by-year cash-flow table with real numbers (>100 numbers on page)
        r["dcf_cash_flow_build"] = (r["numbers"] > 100) if t == "DCF" else None
        r["dcf_sensitivity"] = r["sensitivity_grid"] if t == "DCF" else None
        r["ff_implied_strip"] = r["implied_strip"] if t == "football field" else None
        r["ff_alt_or_markers"] = (r["alt_ranges"] or r["markers"]) if t == "football field" else None
        r["precedent_chart"] = r["chart_present"] if t == "precedent transactions" else None
    return rows


def share(rs, k):
    rs = [r for r in rs if r[k] is not None]
    return sum(bool(r[k]) for r in rs) / len(rs) if rs else float("nan")


def main():
    rows = load()
    by = defaultdict(list)
    for r in rows:
        by[r["source"]].append(r)
    gpt_ids = {r["id"] for r in by["gpt_native"]}
    real_g = [r for r in by["real"] if r["id"] in gpt_ids]
    print("n:", {s: len(by[s]) for s in SOURCES}, "real∩gpt:", len(real_g))

    flags = BOOL + ["chart_present", "branding_logo", "dense_numbers", "low_whitespace",
                    "multi_palette", "footnotes_4plus", "callouts_any", "ref_lines_any"]
    print("\n## prevalence (share of pages)")
    print("| element | real | claude | real (gpt subset) | gpt |")
    for k in flags:
        print(f"| {k} | {share(by['real'], k):.0%} | {share(by['claude_html'], k):.0%} | "
              f"{share(real_g, k):.0%} | {share(by['gpt_native'], k):.0%} |")

    print("\n## density (median / mean)")
    print("| metric | real | claude | real (gpt subset) | gpt |")
    for k in NUM:
        f = lambda rs: f"{st.median(r[k] for r in rs):g} / {st.mean(r[k] for r in rs):.1f}"
        print(f"| {k} | {f(by['real'])} | {f(by['claude_html'])} | {f(real_g)} | {f(by['gpt_native'])} |")

    for k in ["layout", "min_text", "whitespace", "palette", "branding"]:
        print(f"\n## {k}")
        for s in SOURCES:
            c = defaultdict(int)
            for r in by[s]:
                c[r[k]] += 1
            print(s, dict(sorted(c.items(), key=lambda x: -x[1])))

    # paired per-task gaps on the same task (real minus candidate)
    print("\n## paired gap per task, real minus candidate (mean)")
    real = {r["id"]: r for r in by["real"]}
    for s in ["claude_html", "gpt_native"]:
        out = []
        for k in ["numbers", "footnotes", "panels", "table_rows", "ref_lines", "callouts"]:
            d = [real[r["id"]][k] - r[k] for r in by[s]]
            out.append(f"{k} {st.mean(d):+.1f}")
        print(s, "; ".join(out))

    print("\n## by slide_type: numbers median and key flags (real | claude | gpt)")
    types = sorted({r["slide_type"] for r in rows})
    for t in types:
        cells = []
        for s in SOURCES:
            rs = [r for r in by[s] if r["slide_type"] == t]
            if not rs:
                cells.append("-")
                continue
            cells.append(f"n={len(rs)} num={st.median(r['numbers'] for r in rs):g} "
                         f"impl={share(rs, 'implied_strip'):.0%} sens={share(rs, 'sensitivity_grid'):.0%} "
                         f"ref={share(rs, 'ref_lines_any'):.0%}")
        print(f"| {t} | " + " | ".join(cells) + " |")

    print("\n## by bank (real): numbers median, logo, palette, min_text, footnotes median")
    banks = defaultdict(list)
    for r in by["real"]:
        banks[r["bank"]].append(r)
    for b, rs in sorted(banks.items()):
        print(f"| {b} | n={len(rs)} | num={st.median(r['numbers'] for r in rs):g} | "
              f"brand={sorted({r['branding'] for r in rs})} | pal={sorted({r['palette'] for r in rs})} | "
              f"min={sorted({r['min_text'] for r in rs})} | fn={st.median(r['footnotes'] for r in rs):g} | "
              f"badges={share(rs, 'badges'):.0%} |")

    print("\n## ranked gaps: mean of (real - claude) and (real subset - gpt), x visibility")
    rank = []
    for k, w in VIS.items():
        gc = share(by["real"], k) - share(by["claude_html"], k)
        gg = share(real_g, k) - share(by["gpt_native"], k)
        g = (gc + gg) / 2
        rank.append((abs(g) * w, k, g, gc, gg))
    print("| element | real | claude | gpt | gap vs claude | gap vs gpt | score |")
    for score, k, g, gc, gg in sorted(rank, reverse=True):
        print(f"| {k} | {share(by['real'], k):.0%} | {share(by['claude_html'], k):.0%} | "
              f"{share(by['gpt_native'], k):.0%} | {gc:+.0%} | {gg:+.0%} | {score:.2f} |")


if __name__ == "__main__":
    main()
