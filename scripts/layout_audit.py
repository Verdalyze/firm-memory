"""Offline H26–29 audit. Requires Pillow and Chrome. Run from the repository root."""
import html
import json
import os
import random
import re
import subprocess
import tempfile
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean
from PIL import Image

ROOT = Path("corpus/bench")
GPT = ROOT / "h25-chatgpt/bench/runs" / (ROOT / "h25-chatgpt/0-html/run.txt").read_text().strip()
ARCHIVE = [ROOT / "runs" / ("sonnet-xbank-v3b-20261220" + t)
           for t in ["011552", "020614", "041114", "050511"]]
CHROME = os.environ.get("CHROME", "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")

# Only the outer document runs code. Frames hold static, network-disabled slide content.
AUDIT = """<script>
window.onload=()=>{
 const output=Array.from(document.querySelectorAll('iframe'),frame=>{
  const d=frame.contentDocument;
  function measure(){
  const nodes=d.createTreeWalker(d.body,4);
  const rects=[], crop=[], hits=[];
  while(nodes.nextNode()){
   const n=nodes.currentNode, p=n.parentElement;
   if(!n.data.trim()||p.closest('svg,style,script')||d.defaultView.getComputedStyle(p).visibility!=='visible')continue;
   const range=d.createRange();range.selectNodeContents(n);
   for(const r of range.getClientRects()){
    if(!r.width||!r.height)continue;
    const name=n.data.trim().slice(0,42);
    if(r.left< -2||r.top< -2||r.right>+frame.width+2||r.bottom>+frame.height+2)crop.push(name);
    for(const [m,b,t] of rects){
     if(m===n)continue;
     const w=Math.min(r.right,b.right)-Math.max(r.left,b.left),h=Math.min(r.bottom,b.bottom)-Math.max(r.top,b.top);
     if(w>=4&&h>=4&&w*h>=0.25*Math.min(r.width*r.height,b.width*b.height))hits.push([t,name]);
    }
    rects.push([n,r,name]);
   }
  }
  return {crop,hits,lines:rects.length,characters:d.body.innerText.replace(/\\s/g,'').length};
  }
  const original=measure();
  if(!original.lines||(!original.crop.length&&!original.hits.length))return original;
  const elements=Array.from(d.querySelectorAll('td,th,.notes,.footnotes,.foot,.source,.sources,.note'));
  const styles=elements.map(el=>{
   const s=d.defaultView.getComputedStyle(el);
   return [el.style.cssText,parseFloat(s.paddingTop),parseFloat(s.paddingBottom),parseFloat(s.marginTop),parseFloat(s.fontSize)];
  });
  original.pass=[];
  for(const mode of [1,2,3,4,5]){
   elements.forEach((el,i)=>{
    const [css,a,b,m,f]=styles[i];
    el.style.cssText=css;
    if(el.matches('td,th')){
     if(mode&4)el.style.cssText+=';height:auto!important';
     if(mode&1)el.style.cssText+=';padding-top:'+a*.55+'px!important;padding-bottom:'+b*.55+'px!important';
    }else if(mode&2) el.style.cssText+=';margin-top:'+Math.max(0,m*.45)+'px!important;line-height:'+f*1.12+'px!important';
   });
   const result=measure();
   if(!result.crop.length&&!result.hits.length&&result.characters===original.characters&&result.lines>=original.lines)original.pass.push(mode);
  }
  return original;
 });
 document.body.textContent=JSON.stringify(output);
}
</script>"""


def inspect(slides):
    frames = []
    for text, width, height in slides:
        policy = """<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; img-src data:">"""
        text = re.sub(r"(?i)<!doctype[^>]*>", "", text)
        src = html.escape("<!doctype html>" + policy + text)
        frames.append(f'<iframe sandbox="allow-same-origin" width="{width}" height="{height}" srcdoc="{src}"></iframe>')
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp, "audit.html")
        path.write_text('<!doctype html><meta charset="utf-8"><body>' + "".join(frames) + AUDIT)
        out = subprocess.check_output([CHROME, "--headless", "--hide-scrollbars", "--dump-dom",
                                       "--user-data-dir=" + tmp, path.as_uri()], stderr=subprocess.PIPE,
                                      timeout=120, text=True)
        result = json.loads(html.unescape(out.split("<body>", 1)[1].split("</body>")[0]))
        assert len(result) == len(slides)
        return result


def band(path):
    with Image.open(path) as im:
        pixels = im.convert("L").resize((200, 150)).tobytes()
    streak = 0
    for i in range(0, 12000, 200):
        streak = streak + 1 if sum(p < 125 for p in pixels[i:i+200]) >= 140 else 0
        if streak >= 3:
            return True
    return False


def audit(folder):
    ids = json.loads((folder / "run.json").read_text())["tasks"]
    slides = []
    for tid in ids:
        with Image.open(folder / (tid + ".png")) as im:
            slides.append(((folder / (tid + ".html")).read_text(), *im.size))
    rows = {}
    for tid, data in zip(ids, inspect(slides)):
        t = json.loads((ROOT / "tasks" / (tid + ".json")).read_text())
        rows[tid] = dict(data, deal=t["accession"], kind=t["slide_type"],
                         real=band(Path("corpus") / t["slide"]), candidate=band(folder / (tid + ".jpg")))
    return rows


def warning(row):
    return bool(row["crop"] or row["hits"])


def effects(runs):
    deals = defaultdict(list)
    for tid, row in runs[0].items():
        deals[row["deal"]].append(mean(r[tid]["candidate"] - r[tid]["real"] for r in runs))
    vals = list(map(mean, deals.values()))
    rng = random.Random(0)
    sims = sorted(mean(rng.choices(vals, k=len(vals))) for _ in range(5000))
    return len(vals), [round(v, 3) for v in (mean(vals), sims[125], sims[4874])]


def judgments(folder):
    lines = (folder / "judgements.jsonl").read_text().splitlines()
    return {(d["task"], d["kind"], d["subject"], d["order"]): d["result"] for d in map(json.loads, lines)}


def main():
    assert [warning(x) for x in inspect([(tag, 300, 100) for tag in
        ["safe", '<p style="position:absolute;top:95px">crop</p>',
         '<b style="position:absolute">one</b><b style="position:absolute">two</b>']])] == [False, True, True]
    runs = []
    for folder in [GPT, *ARCHIVE]:
        rows = audit(folder)
        runs.append(rows)
        print(folder.name, len(rows), sum(map(warning, rows.values())), "unmeasured", sum(not x["lines"] for x in rows.values()), "repairs", [sum(i in r.get("pass", []) for r in rows.values()) for i in (1,2,3,4,5)], sum(bool(r.get("pass")) for r in rows.values()), *[sum(bool(r[k]) for r in rows.values())
            for k in ("crop", "hits", "candidate", "real")])
    for block in [runs[:1], runs[1:3], runs[3:]]:
        print(effects(block))
    (ROOT / "layout-audit.json").write_text(json.dumps(runs))
    j = judgments(GPT)
    counts = Counter()
    for t, r in runs[0].items():
        flags = {f["category"] for f in j[t, "flaws", "candidate", None]["flaws"]}
        counts[warning(r), bool(flags & {"Occluded Content", "Content Overflow/Cut-off"})] += 1
    print(counts)
    print("pair order disagreements", sum(j[t,"pair",None,"CR"] != j[t,"pair",None,"RC"] for t in runs[0]))


if __name__ == "__main__":
    main()
