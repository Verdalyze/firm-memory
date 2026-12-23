"""firm-memory command line."""
import argparse
import hashlib
import json
import re
import os
import sys
import tempfile
from pathlib import Path

from . import anonymise as anon_mod, demo, export, generate, graph as graph_mod, ingest as ingest_mod, sync as sync_mod, judge, library, mcp, pack, page, proxy, report, serve, standard, tasks
from .harvest import RateLimitedFetcher, atomic_write, default_user_agent, harvest
from .reader import read_slides
from .firm_store import check_firm, permission_counts, validate_firm

ASK = None  # tests inject a fake model here; default is headless Claude, imported lazily


def _rows(store: Path, name: str) -> list[dict]:
    p = store / name
    return [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()] if p.is_file() else []


def _lines(p: Path | None) -> list[str]:
    return [l.strip() for l in p.read_text(encoding="utf-8").splitlines() if l.strip()] if p else []


def _names_digest(names: list[str], salt: str) -> str:
    # Keep the client list out of draft metadata while detecting accidental list changes.
    return hashlib.sha256(json.dumps([salt, sorted(set(names))]).encode()).hexdigest()


def _people(store: Path) -> list[str]:
    ds, cs, es = (_rows(store, n) for n in ("deliverables.jsonl", "comments.jsonl", "edits.jsonl"))
    found = {d["props"].get(k) for d in ds for k in ("creator", "last_modified_by")}
    found |= {c.get("author") for c in cs} | {e.get("author") for e in es}
    return sorted(x for x in found if x)


def _default_ask(model: str):
    def ask(prompt: str) -> str:
        from . import llm
        with tempfile.TemporaryDirectory() as cwd:
            return llm.ask(prompt, cwd=Path(cwd), model=model, tools="")
    return ask


def standard_draft(firm: str, store: Path, names_file=None, allow_file=None, model: str | None = None):
    check_firm(store, firm)
    names, allow, people = _lines(names_file), set(_lines(allow_file)), _people(store)
    salt = anon_mod.load_salt(store)
    spans: list[dict] = []

    def anon(t: str) -> str:
        out, sp = anon_mod.anonymise(t, names, people, allow, salt)
        spans.extend(sp)
        return out

    edits, comments = _rows(store, "edits.jsonl"), _rows(store, "comments.jsonl")
    rules = standard.rules_from(edits, comments)
    exemplars = standard.exemplars_for(rules, edits, anon)
    model = model or "none"
    if model != "none" and not names:
        raise ValueError("a model run needs --names")
    hashes = {s["hash"] for s in spans if s["hash"]}
    # Leak-check client-derived text only; tool text (firm name, headings, templates) may share words with people.
    if any(anon_mod.leak_check(x[k], names, people, hashes, salt) for x in exemplars for k in ("before", "after")):
        raise ValueError("draft failed the leak check; nothing written")
    model_text = None
    if model != "none":
        # Unlisted names can survive masking. Keep examples, comments and open-ended patterns local.
        known_rules = [r for r in rules if r["pattern"] in standard.TEMPLATES
                       and r["pattern"] not in ("", "chart: ")]
        prompt = standard.model_prompt(known_rules, [], [])
        if anon_mod.leak_check(prompt, names, people, hashes, salt):
            raise ValueError("model prompt failed the leak check; nothing sent")
        ask = ASK or _default_ask(model)
        reply = ask(prompt)
        if anon_mod.leak_check(reply, names, people, hashes, salt):
            raise ValueError("model reply failed the leak check; nothing written")
        model_text, sp = anon_mod.anonymise(reply, names, people, allow, salt, uncertain=False)
        spans.extend(sp)
    std = standard.render_standard(firm, rules, exemplars, model_text)
    jl = lambda rows: "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows)
    files = {"standard.md": std, "exemplars.jsonl": jl(exemplars),
             "redactions.jsonl": jl({"kind": s["kind"], "placeholder": s["placeholder"]} for s in spans if not s["hash"]),
             "uncertain.jsonl": jl({"placeholder": s["placeholder"], "hash": s["hash"]} for s in spans if s["hash"])}
    observed = {(row["matter"], row["deliverable"]) for row in edits}
    records = _rows(store, "deliverables.jsonl")
    inventory = {(row["matter"], row["deliverable"]) for row in records}
    duplicates = sum(1 for row in records if row.get("final") and row.get("duplicate_history"))
    coverage = [len(observed), len(inventory)] if inventory and observed <= inventory else None
    did, h = export.write_draft(store, files, {"firm": firm, "coverage": coverage,
                                               "duplicate_histories": duplicates, "rules": len(rules), "exemplars": len(exemplars),
                                               "model": model, "names": len(names), "allow": len(allow),
                                               "names_digest": _names_digest(names, salt) if names else None})
    d = store / "drafts" / did
    atomic_write(d / "review.html", export.review_html(d, export.last_export(store)).encode())
    return d / "review.html", h


def standard_approve(firm: str, store: Path, draft_id: str, hash: str, by: str, names_file=None) -> Path:
    check_firm(store, firm, bind=False)
    names, people, salt = _lines(names_file), _people(store), anon_mod.load_salt(store)
    d = export.draft_dir(store, draft_id)
    meta = json.loads((d / "draft.json").read_text()) if (d / "draft.json").is_file() else {}
    if meta.get("names") and not names:  # the names are client text, so they are never stored in the draft
        raise ValueError("this draft was built with --names; pass the same names file to approve")
    if meta.get("names_digest") and _names_digest(names, salt) != meta["names_digest"]:
        raise ValueError("the names list differs from the draft; restore it or create a new draft")
    unc = d / "uncertain.jsonl"
    hashes = {json.loads(l)["hash"] for l in unc.read_text().splitlines() if l.strip()} if unc.is_file() else set()
    # The firm's own name and the tool's heading are tool text, not client text: mask them before checking.
    words = lambda x: r"[\W_]+".join(map(re.escape, re.findall(r"\w+", x)))  # also matches the SKILL.md slug
    tool = re.compile("|".join(words(x) for x in (firm, "house standard") if x.strip()), re.I)
    leak = lambda t: anon_mod.leak_check(tool.sub(" ", t), names, people, hashes, salt)
    return export.approve(store, draft_id, hash, by, leak, firm)


def demo_run(out: Path | None = None) -> dict:
    """Build the fictional firm's decks, then ingest, draft (rules only, no model) and approve in a store beside them."""
    decks = demo.build(out)
    root, store = decks.parent, decks.parent / "store"  # never the user's ~/.firm-memory
    names = root / "names.txt"
    names.write_text("\n".join(demo.names()) + "\n", encoding="utf-8")
    summary = ingest_mod.ingest(decks, demo.FIRM, store, demo.ROLES)
    review, h = standard_draft(demo.FIRM, store, names, None, "none")
    export_dir = standard_approve(demo.FIRM, store, review.parent.name, h, "demo", names)
    rules = standard.rules_from(_rows(store, "edits.jsonl"), _rows(store, "comments.jsonl"))
    return {"decks": decks, "store": store, "summary": summary, "rules": rules, "review": review, "export": export_dir}


def main(argv: list[str] | None = None) -> None:
    p = argparse.ArgumentParser(prog="firm-memory")
    sub = p.add_subparsers(dest="cmd", required=True)
    h = sub.add_parser("harvest", help="download SEC board books (Schedule 13E-3 (c) exhibits)")
    h.add_argument("--years", type=int, nargs="+", default=[2025, 2026])
    r = sub.add_parser("read", help="turn slide images into JSON with headless Claude Haiku")
    r.add_argument("--workers", type=int, default=4)
    for s in (h, r):
        s.add_argument("--deals", type=int, default=None, help="only the newest N filings with board books")
        s.add_argument("--root", type=Path, default=Path("corpus"))
    px = sub.add_parser("proxy", help="download each deal's proxy statement")
    px.add_argument("--deals", type=int, default=None)
    t = sub.add_parser("task", help="make or approve benchmark tasks").add_subparsers(dest="task_cmd", required=True)
    tn = t.add_parser("new", help="make a task from a real slide and a proxy section")
    tn.add_argument("--slide", type=Path, required=True)
    tn.add_argument("--start", required=True)
    tn.add_argument("--end", required=True)
    ta = t.add_parser("approve", help="approve a task so its content scores count")
    ta.add_argument("id")
    b = sub.add_parser("bench", help="generate or judge a benchmark run").add_subparsers(dest="bench_cmd", required=True)
    br = b.add_parser("run", help="generate a candidate slide for every task")
    br.add_argument("--model", required=True)
    br.add_argument("--pack", type=Path, default=None)
    br.add_argument("--limit", type=int, default=None)
    br.add_argument("--tasks", type=Path, default=None, help="file of task ids, one per line (a frozen task set)")
    br.add_argument("--resume", default=None, help="continue a stopped run under its recorded model, pack and route")
    br.add_argument("--route", choices=["html", "native"], default="html",
                    help="html: the model writes the page; native: the model writes a spec, our renderer draws PowerPoint")
    bj = b.add_parser("judge", help="score a run with the automatic judge")
    bj.add_argument("run")
    bj.add_argument("--judge", default="sonnet")
    bc = b.add_parser("compare", help="effect of runs B over runs A (two-level bootstrap, docs/research)")
    bc.add_argument("--a", nargs="+", required=True)
    bc.add_argument("--b", nargs="+", required=True)
    bc.add_argument("--metrics", default="ai_candidate,content,content_cal,flaws_per100,pair")
    bc.add_argument("--judge", default="opus")
    bc.add_argument("--with-rejudge", action="store_true", help="average each run with its <run>-rejudge pass")
    bc.add_argument("--by-deal", action="store_true", help="also resample deals, not only tasks (Addendum K)")
    bpt = b.add_parser("perturb", help="make a control run from a run (figures, figures-consistent, office-css)")
    bpt.add_argument("run")
    bpt.add_argument("--kind", default="figures", choices=["figures", "figures-consistent", "office-css", "rejudge", "degrade", "palette-real", "palette-other"])
    bpt.add_argument("--seed", type=int, default=0)
    pk = sub.add_parser("pack", help="build the benchmark pack").add_subparsers(dest="pack_cmd", required=True)
    pb = pk.add_parser("build", help="learn a house standard from the read slides")
    pb.add_argument("--name", required=True)
    pb.add_argument("--model", default="opus")
    rp = sub.add_parser("report", help="print scores per model and judge agreement")
    jp = sub.add_parser("judge", help="serve the blind human judging page")
    jp.add_argument("--run", default=None, help="default: newest run")
    jp.add_argument("--port", type=int, default=8765)
    for s in (px, tn, ta, br, bj, bc, bpt, rp, jp, pb):
        s.add_argument("--root", type=Path, default=Path("corpus"))
    check = sub.add_parser("check-store", help="check local store identity, ownership and POSIX permissions without changes")
    check.add_argument("--firm", required=True)
    check.add_argument("--store", type=Path)
    ig = sub.add_parser("ingest", help="learn from a local folder of .pptx deliverables (local only)")
    ig.add_argument("folder", type=Path)
    ig.add_argument("--firm", required=True)
    ig.add_argument("--roles", type=Path, default=None, help="JSON file mapping person name to role")
    ig.add_argument("--store", type=Path, default=None)
    st = sub.add_parser("standard", help="draft, approve and list the anonymised house standard").add_subparsers(
        dest="std_cmd", required=True)
    sd = st.add_parser("draft", help="write an anonymised draft and its review page")
    sd.add_argument("--names", type=Path, default=None, help="file of client names and codenames, one per line")
    sd.add_argument("--allow", type=Path, default=None, help="file of capitalised words that are safe to keep")
    sd.add_argument("--model", choices=["sonnet", "none"], default="none",
                    help="default: local rules only. Selecting sonnet sends fixed edit categories and aggregate counts to an external model.")
    sa = st.add_parser("approve", help="approve a reviewed draft (hash-bound) and export it")
    sa.add_argument("draft_id")
    sa.add_argument("--hash", required=True)
    sa.add_argument("--by", required=True)
    sa.add_argument("--names", type=Path, default=None, help="the same names file used for the draft")
    sl = st.add_parser("list", help="list drafts and exports")
    for s_ in (sd, sa, sl):
        s_.add_argument("--firm", required=True)
        s_.add_argument("--store", type=Path, default=None)
    gr = sub.add_parser("graph", help="read-only SharePoint connector").add_subparsers(dest="graph_cmd", required=True)
    gs = gr.add_parser("sync", help="mirror every version of the .pptx files in a SharePoint folder")
    gs.add_argument("--firm", required=True)
    gs.add_argument("--tenant", default=os.environ.get("FIRM_MEMORY_TENANT"), help="or env FIRM_MEMORY_TENANT")
    gs.add_argument("--client-id", default=os.environ.get("FIRM_MEMORY_CLIENT_ID"), help="or env FIRM_MEMORY_CLIENT_ID")
    gs.add_argument("--site", required=True, help="HOST:/sites/NAME")
    gs.add_argument("--folder", required=True)
    gs.add_argument("--store", type=Path, default=None)
    gs.add_argument("--ingest", action="store_true", help="then learn from the mirrored files")
    sv = sub.add_parser("serve", help="serve the latest approved standard over stdio MCP")
    sv.add_argument("--firm", required=True)
    sv.add_argument("--rules-only", action="store_true",
                    help="serve only rules and work_brief with built-in rule text, omitting support counts, "
                         "examples and library tools. Reject model prose and custom rules.")
    sv.add_argument("--store", type=Path, default=None)
    sv.add_argument("--library", type=Path, default=None, help="visual library file from `library build`")
    lb = sub.add_parser("library", help="build the visual library").add_subparsers(dest="lib_cmd", required=True)
    review = lb.add_parser("review", help="prepare a local checklist of eligible public pages")
    review.add_argument("--root", type=Path, default=Path("corpus"))
    review.add_argument("--out", type=Path, required=True, help="new local JSONL file")
    lbb = lb.add_parser("build", help="build the visual library from the read public board books")
    lbb.add_argument("--root", type=Path, default=Path("corpus"))
    lbb.add_argument("--pack", type=Path, default=None)
    lbb.add_argument("--reviews", type=Path, help="reviewed checklist, requires --since and no pack")
    lbb.add_argument("--since", type=library._review_date, metavar="YYYY-MM-DD", help="earliest reviewed book date")
    lbb.add_argument("--as-of", type=library._review_date, metavar="YYYY-MM-DD", help="latest filing date for reviewed builds")
    lbb.add_argument("--out", type=Path, required=True)
    dm = sub.add_parser("demo", help="see what the kit learns from a fictional firm's decks (no model, no network)")
    dm.add_argument("--out", type=Path, default=None, help="new or empty folder (default: a new temp folder)")
    dk = sub.add_parser("deck", help="generate a 5-slide board deck for one harvested deal, timed (uses Claude)")
    dk.add_argument("--route", choices=["html", "native"], default="html",
                    help="html: the model writes each page (default); native: checked spec + PowerPoint renderer (H25)")
    dk.add_argument("accession")
    dk.add_argument("--start", required=True, help="first words of the proxy's financial-analysis section")
    dk.add_argument("--end", required=True, help="first words after that section")
    dk.add_argument("--pack", type=Path, default=None)
    dk.add_argument("--out", type=Path, required=True)
    dk.add_argument("--model", default="sonnet")
    dk.add_argument("--root", type=Path, default=Path("corpus"))
    pf = sub.add_parser("preflight", help="check a local PDF export and optional source PowerPoint")
    pf.add_argument("pdf", type=Path)
    pf.add_argument("--pptx", type=Path)
    pf.add_argument("--pages", type=int, help="expected number of visible pages")
    pf.add_argument("--font", action="append", default=[], help="required PDF font family, repeatable")
    pf.add_argument("--strict", action="store_true", help="also exit nonzero for review items")
    pipe = sub.add_parser("pipeline", help="render a reviewed pipeline with contract funnel and annual revenue coverage")
    pipe.add_argument("csv",type=Path)
    pipe.add_argument("--out",type=Path,required=True)
    for field in ("title","target","period","units","source"):
        pipe.add_argument("--"+field,required=True)
    pipe.add_argument("--note",default="")
    pipe.add_argument("--full-from",help="assume this stage and all following stages convert in full")
    visual = sub.add_parser("check-visuals", help="inventory native chart types, pictures, tables and likely funnel steps")
    visual.add_argument("pptx", type=Path)
    visual.add_argument("--mark-width", type=int, help="check landscape PNGs at this slide width in pixels")
    visual.add_argument("--slide", type=int, help="one-based slide number")
    visual.add_argument("--require", action="append", default=[], metavar="TYPE=COUNT",
                        help="minimum on the selected slide, for example doughnutChart=3")
    cl = sub.add_parser("check-landscape", help="verify the editable comparison against the reviewed CSV and marks")
    cl.add_argument("csv", type=Path)
    cl.add_argument("pptx", type=Path)
    cl.add_argument("--logos", type=Path, help="same approved local PNG directory used for generation")
    cg = sub.add_parser("check-growth", help="check CAGR in native PowerPoint tables using printed precision")
    cg.add_argument("pptx", type=Path)
    for field in ("start", "end", "rate"):
        cg.add_argument("--"+field, required=True, help="exact table column heading")
    ls = sub.add_parser("landscape", help="build an editable counterparty exhibit locally from CSV")
    ls.add_argument("csv", type=Path)
    ls.add_argument("--out", type=Path, required=True)
    ls.add_argument("--title", default="Potential strategic counterparties")
    ls.add_argument("--note", default="")
    ls.add_argument("--logos", type=Path, help="approved local PNG directory")
    ls.add_argument("--title-size-from", type=Path, help="scale up to three explicit content title sizes from a local PowerPoint")
    ls.add_argument("--style-from", type=Path, help="read only title or theme color from a local PowerPoint")
    a = p.parse_args(argv)
    if a.cmd == "preflight":
        from .preflight import preflight
        if a.pages is not None and a.pages < 1:
            p.error("--pages must be positive")
        result = preflight(a.pdf, a.pptx, pages=a.pages, fonts=tuple(a.font))
        print(json.dumps(result, indent=2))
        if result["status"] == "failed" or a.strict and result["status"] == "review":
            raise SystemExit(1)
        return
    if a.cmd == "pipeline":
        import csv
        from .pipeline import build
        try:
            build(a.csv,a.out,a.title,a.period,a.units,a.source,a.target,a.note,a.full_from)
        except FileExistsError:
            p.error("choose a new output file")
        except (OSError,UnicodeError,csv.Error):
            p.error("check the UTF-8 CSV and local file paths")
        except ValueError as exc:
            p.error("shorten text to fit the exhibit" if str(exc).startswith("text does not fit") else str(exc))
        return
    if a.cmd == "check-visuals":
        from .visual_review import inspect, missing, mark_resolution
        try:
            slides = inspect(a.pptx)
            if a.mark_width is not None:
                marks = mark_resolution(a.pptx, a.mark_width)
        except ValueError as exc:
            p.error(str(exc))
        if a.require and a.slide is None:
            p.error("select a slide for the reference check")
        if a.slide is not None and not 1 <= a.slide <= len(slides):
            p.error("select an existing slide")
        expected = {}
        for rule in a.require:
            m = re.fullmatch(r"([A-Za-z_]+)=([1-9][0-9]{0,5})", rule)
            if not m or m[1] in expected:
                p.error("specify each visual once as TYPE=COUNT")
            expected[m[1]] = int(m[2])
        review_needed = False
        for i,actual in enumerate(slides,1):
            if a.slide is None or i==a.slide:
                gap = missing(actual,expected)
                visual_result = dict(slide=i, observed=actual, shortfall=gap)
                if a.mark_width is not None:
                    visual_result["marks"] = [mark for mark in marks if mark["slide"] == i]
                    if any(mark["upscaled"] for mark in visual_result["marks"]):
                        print(f"Slide {i} enlarges a PNG beyond its native width.",file=sys.stderr)
                        review_needed = True
                print(json.dumps(visual_result))
                if actual.get("negative_points_at_risk"):
                    print(f"Slide {i} requires a signed bar check before LibreOffice PDF export.",file=sys.stderr)
                    review_needed = True
                if gap:
                    review_needed = True
        if review_needed:
            raise SystemExit(1)
        return
    if a.cmd == "check-landscape":
        from .screen_check import check
        try:
            differences = check(a.csv, a.pptx, a.logos)
        except (ValueError, OSError):
            p.error("check the source, single-slide landscape and logo directory")
        if differences:
            print("\n".join(differences))
            raise SystemExit(1)
        print("Table, company order, groups and source prefix match.")
        return
    if a.cmd == "check-growth":
        from .growth import check
        try:
            rows = check(a.pptx, a.start, a.end, a.rate)
        except ValueError as exc:
            p.error(str(exc))
        for slide, table, row, result in rows:
            print(f"slide {slide} table {table} row {row} {result}")
        if any(result != "consistent" for *_, result in rows):
            raise SystemExit(1)
        return
    if a.cmd == "landscape":
        from .landscape import build
        try:
            build(a.csv, a.out, a.title, a.note, a.logos, a.style_from, a.title_size_from)
        except FileExistsError:
            p.error("choose a new output file")
        except (OSError, UnicodeError):
            p.error("check the local CSV, logo and output paths")
        except ValueError as exc:
            p.error(str(exc))
        return
    if a.cmd == "deck":
        from .deck import build_deck
        r = build_deck(a.root, a.accession, a.start, a.end, a.pack.read_text() if a.pack else None, a.out, a.model,
                       route=a.route)
        print(f"deck: {r['pdf']}" + (f"\npowerpoint: {r['pptx']}" if "pptx" in r else "")
              + f"\nseconds per slide: {r['slides']}\ntotal: {r['total_seconds']} s")
        print(f"preflight {r['status']}  {r['preflight']}")
        if r["status"] == "failed":
            raise SystemExit(1)
        return
    if a.cmd == "demo":
        try:
            r = demo_run(a.out)
        except ValueError as e:
            raise SystemExit(f"error: {e}")
        s = r["summary"]
        print(f"{demo.FIRM} (a fictional firm): {s['deliverables']} deliverables in 3 matters, {s['versions']} versions")
        print(f"decks:   {r['decks']}")
        print(f"learned: {s['edits']} graded edits, {s['comments']} review comments and replies")
        print(f"\ntop rules ({len(r['rules'])}):")
        for i, x in enumerate(r["rules"][:6], 1):
            print(f"  {i}. {x['text']}")
        print(f"\nreview page: {r['review']}")
        print(f"export:      {r['export']}  (SKILL.md for Claude, instructions.md for ChatGPT/Copilot)")
        print(f"serve it:    firm-memory serve --firm \"{demo.FIRM}\" --store {r['store']}")
        print("The demo approves its own draft; with real decks a partner reads review.html first.")
        return
    if a.cmd in {"serve", "standard", "ingest", "graph"}:
        try:
            validate_firm(a.firm)
        except ValueError as e:
            raise SystemExit(f"error: {e}") from None
    if a.cmd == "check-store":
        store = (a.store or Path.home() / ".firm-memory" / a.firm).expanduser()
        try:
            counts = permission_counts(store, a.firm)
        except ValueError as e:
            raise SystemExit(f"error: {e}") from None
        except OSError:
            raise SystemExit("error: store check could not read all file metadata") from None
        print(" ".join(f"{key}={value}" for key, value in counts.items()))
        if any(counts.values()):
            raise SystemExit(1)
        print("Store identity and POSIX mode checks passed.")
        return
    if a.cmd == "serve":
        store = (a.store or Path.home() / ".firm-memory" / a.firm).expanduser()
        tools = serve.tools_for(store, a.library, firm=a.firm, rules_only=a.rules_only)
        mcp.Server("firm-memory", "0.6", tools).run(sys.stdin, sys.stdout)
        return
    if a.cmd == "library":
        try:
            if a.lib_cmd == "review":
                rows = list(library.review_candidates(a.root))
                a.out.parent.mkdir(parents=True, exist_ok=True)
                with a.out.open("x", encoding="utf-8") as stream:
                    for row in rows:
                        print(json.dumps(row), file=stream)
                print(f"{len(rows)} public pages pending review")
                return
            if a.as_of and not a.reviews:
                p.error("--as-of requires --reviews and --since")
            lib = library.build_library(a.root, a.pack, a.out, reviews=a.reviews, since=a.since, as_of=a.as_of)
        except FileExistsError:
            p.error("choose a new output file")
        except OSError:
            p.error("check the local library input and output files")
        except ValueError as e:
            raise SystemExit(f"error: {e}")
        print(f"{a.out}\n{len(lib['entries'])} slide types")
        return
    if a.cmd == "standard":
        store = (a.store or Path.home() / ".firm-memory" / a.firm).expanduser()
        try:
            if a.std_cmd == "draft":
                path, h = standard_draft(a.firm, store, a.names, a.allow, a.model)
                print(f"{path}\nhash: {h}")
            elif a.std_cmd == "approve":
                out = standard_approve(a.firm, store, a.draft_id, a.hash, a.by, a.names)
                print(out)
                note = export.truncation_note(out)
                if note:
                    print(note)
            else:
                check_firm(store, a.firm, bind=False)
                print("\n".join(export.listing(store)) or "nothing yet")
        except ValueError as e:
            raise SystemExit(f"error: {e}")
        return
    if a.cmd == "graph":
        try:
            if not (a.tenant and a.client_id):
                raise ValueError("--tenant and --client-id are required (or env FIRM_MEMORY_TENANT / FIRM_MEMORY_CLIENT_ID)")
            store = ingest_mod._check_store(a.store or Path.home() / ".firm-memory" / a.firm)  # before any login
            check_firm(store, a.firm)
            token = graph_mod.device_login(a.tenant, a.client_id, "Files.Read.All Sites.Read.All")
            s = sync_mod.sync(graph_mod.Graph(token), a.site, a.folder, store)
            print(", ".join(f"{s[k]} {k}" for k in ("matters", "files", "versions", "downloaded", "skipped")))
            if a.ingest:
                s = ingest_mod.ingest(store / "graph", a.firm, store, manifest=store / "graph-manifest.jsonl")
                print(f"{s['files']} files, {s['deliverables']} deliverables, {s['versions']} versions, "
                      f"{s['edits']} edits, {s['comments']} comments")
        except (ValueError, RuntimeError) as e:  # messages raised by our own code, no names in them
            raise SystemExit(f"error: {e}")
        except Exception as e:  # OS and library errors can carry paths or names: type only
            raise SystemExit(f"error: {type(e).__name__}")
        return
    if a.cmd == "ingest":
        roles = json.loads(a.roles.read_text()) if a.roles else None
        s = ingest_mod.ingest(a.folder, a.firm, a.store, roles)
        print(f"{s['files']} files, {s['deliverables']} deliverables, {s['versions']} versions, "
              f"{s['edits']} edits, {s['comments']} comments")
        for pat, n, g in s["top_patterns"]:
            print(f"{n:4d}  {g:.3f}  {pat}")
        return
    if a.cmd == "proxy":
        n = proxy.fetch_proxy(a.root, a.deals, RateLimitedFetcher(default_user_agent()))
        print(f"{n} proxy statements saved")
    elif a.cmd == "task":
        if a.task_cmd == "new":
            t = tasks.new_task(a.root, a.slide, a.start, a.end)
            lines = [l.strip() for l in t["facts"].splitlines() if l.strip()]
            print(t["id"])
            print(f"facts: {len(t['facts'])} chars\nfirst: {lines[0]}\nlast: {lines[-1]}" if lines else "facts: empty")
        else:
            tasks.approve(a.root, a.id)
            print(f"approved {a.id}")
    elif a.cmd == "bench":
        if a.bench_cmd == "run":
            print(generate.run_bench(a.root, a.model, a.pack, a.limit, task_ids=a.tasks, route=a.route, resume=a.resume))
        elif a.bench_cmd == "compare":
            from . import analysis
            real = analysis.real_met(a.root) if "content_cal" in a.metrics else {}  # docs/research H8

            def rows(run):
                passes = [run] + ([f"{run}-rejudge"] if a.with_rejudge else [])  # H7: average judge passes
                out = [analysis.per_task(a.root, p, a.judge) for p in passes]
                if real:
                    out = [analysis.calibrated(x, a.root, p, real, a.judge) for x, p in zip(out, passes)]
                return analysis.mean_rows(*out)
            ra, rb = [rows(r) for r in a.a], [rows(r) for r in a.b]
            from .tasks import load_tasks
            deals = {t["id"]: t.get("accession") for t in load_tasks(a.root)} if a.by_deal else None
            for m in a.metrics.split(","):
                h = analysis.hier_paired(ra, rb, m, clusters=deals)
                d = f" deals={h['deals']}" if deals else ""
                print(f"{m}: n={h['n']}{d} diff={h['mean_diff']:+.3f} CI [{h['ci'][0]:+.3f}, {h['ci'][1]:+.3f}]")
        elif a.bench_cmd == "perturb":
            from . import perturb
            print(perturb.perturb_run(a.root, a.run, kind=a.kind, seed=a.seed))
        else:
            print(f"{judge.judge_run(a.root, a.run, a.judge)} judgements written")
    elif a.cmd == "pack":
        md = pack.build_pack(a.root, a.name, a.model)
        removed = json.loads(md.with_suffix(".json").read_text())["removed_lines"]
        print(f"{md}\n{len(md.read_text().splitlines())} lines, {len(removed)} scrubbed")
    elif a.cmd == "report":
        print(report.format_table(report.summarise(a.root)))
        for k, v in report.agreement(a.root).items():
            print(f"{k}: {v}")
    elif a.cmd == "judge":
        runs = [d for d in (a.root / "bench/runs").glob("*") if d.is_dir()]
        if not (a.run or runs):
            print("no runs yet — run `firm-memory bench run` first")
            raise SystemExit(1)
        run = a.run or max(runs, key=lambda d: d.stat().st_mtime).name
        srv = page.make_server(a.root, run, port=a.port)
        print(f"judging {run} at http://127.0.0.1:{srv.server_address[1]} (Ctrl-C to stop)")
        try:
            srv.serve_forever()
        except KeyboardInterrupt:
            pass
        finally:
            srv.server_close()
    elif a.cmd == "harvest":
        n = harvest(a.years, a.deals, a.root, RateLimitedFetcher(default_user_agent()))
        print(f"{n} exhibits downloaded into {a.root / 'edgar'}")
    else:
        ok, failed = read_slides(a.root, a.deals, a.workers)
        print(f"{ok} slides read, {failed} failed")


if __name__ == "__main__":
    main()
