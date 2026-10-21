"""Localhost page where humans judge blind pairs and guess which slides are AI-made."""
import json
import random
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from . import judge, report

_lock = threading.Lock()


def items(root: Path, run: str, seed: int) -> list[dict]:
    root, rng = Path(root), random.Random(seed)
    run_dir = root / "bench/runs" / run
    out = []
    for tid in json.loads((run_dir / "run.json").read_text())["tasks"]:
        cand = run_dir / f"{tid}.jpg"
        if not cand.exists():  # generation failed
            continue
        real = root / json.loads((root / f"bench/tasks/{tid}.json").read_text())["slide"]
        order = rng.choice(["CR", "RC"])
        a, b = (cand, real) if order == "CR" else (real, cand)
        out.append({"kind": "pair", "task": tid, "order": order, "A": a, "B": b})
        out += [{"kind": "ai", "task": tid, "subject": s, "S": p} for s, p in (("candidate", cand), ("real", real))]
    rng.shuffle(out)
    return [{"id": i, **it} for i, it in enumerate(out)]


def _result(item: dict, answer) -> dict:
    if item["kind"] == "pair":
        return {"verdict": judge.map_pair(answer, item["order"])}
    tells = [t.strip() for t in str(answer.get("tells", "")).splitlines() if t.strip()]
    return {"p_ai": min(100, max(0, float(answer["p_ai"]))) / 100, "tells": tells}


def make_server(root: Path, run: str, port: int = 8765, seed: int | None = None) -> ThreadingHTTPServer:
    root = Path(root)
    its = items(root, run, random.SystemRandom().randrange(2**32) if seed is None else seed)

    class H(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def send(self, code: int, body: bytes = b"", ctype: str = "text/plain"):
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            if self.path == "/":
                return self.send(200, PAGE.encode(), "text/html; charset=utf-8")
            if self.path == "/items" or self.path.startswith("/items?"):
                rater = parse_qs(urlsplit(self.path).query).get("rater", [""])[0]
                done = {(l["task"], l["kind"], l.get("order") or l.get("subject"))
                        for l in report.human_lines(root) if l["rater"] == rater and l["run"] == run}
                left = [i for i in its if (i["task"], i["kind"], i.get("order") or i.get("subject")) not in done]
                return self.send(200, json.dumps([{"id": i["id"], "kind": i["kind"]} for i in left]).encode(), "application/json")
            parts = self.path.split("/")
            if len(parts) == 4 and parts[1] == "img" and parts[2].isdigit() and int(parts[2]) < len(its):
                path = its[int(parts[2])].get(parts[3]) if parts[3] in ("A", "B", "S") else None
                if path and Path(path).is_file():
                    return self.send(200, Path(path).read_bytes(), "image/jpeg")
            self.send(404)

        def do_POST(self):
            if self.path != "/answer":
                return self.send(404)
            try:
                body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))))
                item = its[body["id"]] if body["id"] >= 0 else its[len(its)]  # reject negative ids
                line = {"rater": str(body["rater"]), "run": run, "task": item["task"], "kind": item["kind"],
                        "result": _result(item, body["answer"]), "at": time.strftime("%Y-%m-%dT%H:%M:%S")}
                line["order" if item["kind"] == "pair" else "subject"] = item.get("order") or item["subject"]
            except (ValueError, KeyError, TypeError, IndexError, AttributeError):
                return self.send(400)
            with _lock, (root / "bench/human.jsonl").open("a") as f:
                f.write(json.dumps(line) + "\n")
            self.send(200, b"{}", "application/json")

    return ThreadingHTTPServer(("127.0.0.1", port), H)


PAGE = """<!doctype html><meta charset=utf-8><title>Judge slides</title>
<style>body{font:16px sans-serif;max-width:1300px;margin:2em auto}img{max-width:100%;border:1px solid #ccc}
.row{display:flex;gap:1em}.row div{flex:1}button{font-size:1em;margin:.5em .5em 0 0;padding:.4em 1em}textarea{width:100%}</style>
<div id=app></div><script>
const app=document.getElementById('app');let items=[],n=0,rater='';
const post=(id,answer)=>{app.querySelectorAll('button').forEach(b=>b.disabled=true);return fetch('/answer',{method:'POST',body:JSON.stringify({rater,id,answer})}).then(()=>{n++;show()})};
function start(){app.innerHTML='<p>Your name: <input id=name> <button id=go>Start</button></p>';
 go.onclick=async()=>{rater=name.value.trim();if(!rater)return;items=await (await fetch('/items?rater='+encodeURIComponent(rater))).json();show()}}
function show(){if(n>=items.length){app.textContent='All done, thank you.';return}
 const it=items[n],h='<p>'+(n+1)+' / '+items.length+'</p>';
 if(it.kind=='pair'){app.innerHTML=h+'<p>Which slide is better?</p><div class=row><div>A<img src=/img/'+it.id+'/A></div><div>B<img src=/img/'+it.id+'/B></div></div>'+
  '<button data-a=A>A is better</button><button data-a=same>Same</button><button data-a=B>B is better</button>';
  app.querySelectorAll('button').forEach(b=>b.onclick=()=>post(it.id,b.dataset.a))}
 else{app.innerHTML=h+'<p>How likely is it that an AI made this slide?</p><img src=/img/'+it.id+'/S><p>0 <input id=p type=range min=0 max=100 value=50> 100 <span id=v>50</span></p>'+
  '<p>Tells (one per line):</p><textarea id=t rows=4></textarea><button id=ok>Next</button>';
  p.oninput=()=>v.textContent=p.value;ok.onclick=()=>post(it.id,{p_ai:+p.value,tells:t.value})}}
start();</script>"""
