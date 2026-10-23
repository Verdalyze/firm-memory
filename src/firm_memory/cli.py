"""firm-memory command line."""
import argparse
import json
from pathlib import Path

from . import generate, ingest as ingest_mod, judge, pack, page, proxy, report, tasks
from .harvest import RateLimitedFetcher, default_user_agent, harvest
from .reader import read_slides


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
    bj = b.add_parser("judge", help="score a run with the automatic judge")
    bj.add_argument("run")
    bj.add_argument("--judge", default="sonnet")
    pk = sub.add_parser("pack", help="build the benchmark pack").add_subparsers(dest="pack_cmd", required=True)
    pb = pk.add_parser("build", help="learn a house standard from the read slides")
    pb.add_argument("--name", required=True)
    pb.add_argument("--model", default="opus")
    rp = sub.add_parser("report", help="print scores per model and judge agreement")
    jp = sub.add_parser("judge", help="serve the blind human judging page")
    jp.add_argument("--run", default=None, help="default: newest run")
    jp.add_argument("--port", type=int, default=8765)
    for s in (px, tn, ta, br, bj, rp, jp, pb):
        s.add_argument("--root", type=Path, default=Path("corpus"))
    ig = sub.add_parser("ingest", help="learn from a local folder of .pptx deliverables (local only)")
    ig.add_argument("folder", type=Path)
    ig.add_argument("--firm", required=True)
    ig.add_argument("--roles", type=Path, default=None, help="JSON file mapping person name to role")
    ig.add_argument("--store", type=Path, default=None)
    a = p.parse_args(argv)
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
            print(generate.run_bench(a.root, a.model, a.pack, a.limit))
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
