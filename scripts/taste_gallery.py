"""Build a local-only blind review from a trusted manifest and PNG/JPEG files."""
import argparse
import base64
import json
import random
from pathlib import Path

from firm_memory.taste_evidence import compare


def _relative(path):
    if Path(path).is_absolute():
        raise ValueError("Image paths must be relative to the manifest")
    return Path(path)


def _embed(path):
    raw = path.read_bytes()
    if raw.startswith(b"\x89PNG\r\n\x1a\n"):
        kind = "png"
    elif raw.startswith(b"\xff\xd8\xff"):
        kind = "jpeg"
    else:
        raise ValueError("Expected a PNG or JPEG image")
    return f"data:image/{kind};base64," + base64.b64encode(raw).decode("ascii")


def build(manifest, seed, history=()):
    doc = json.loads(manifest.read_text(encoding="utf8"))
    rng = random.Random(seed)
    pairs = doc["pairs"]
    if not isinstance(pairs, list) or not pairs:
        raise ValueError("At least one pair is required")
    rng.shuffle(pairs)
    displays = []
    suggestions = 0
    for pair in pairs:
        scope = dict(firm=doc["firm"], reviewer=doc["reviewer"],
                     **{k: pair[k] for k in ("task", "deal", "content", "left", "right")})
        # Validate scope, but never prime reviewers with earlier advice.
        suggestions += compare(history, **scope)["choice"] != "tie"
        a, b = _relative(pair["image_A"]), _relative(pair["image_B"])
        if rng.getrandbits(1):
            scope["left"], scope["right"] = scope["right"], scope["left"]
            a, b = b, a
        displays.append(dict(**scope, image_A=_embed(manifest.parent/a),
                             image_B=_embed(manifest.parent/b)))
    if history:
        print(f"Prior evidence covers {suggestions} of {len(pairs)} comparisons")
    return HTML.replace("__PAIRS__", json.dumps(displays).replace("<", "\\u003c"))


HTML = r"""<!doctype html>
<html lang="en"><meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; img-src data:; connect-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Slide review</title>
<style>
*{box-sizing:border-box}
body{margin:0;background:#f3f5f5;color:#162f39;font:16px/1.45 system-ui,sans-serif}
main{max-width:2100px;margin:auto;padding:2.5vw}
header,nav,section,.actions{display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap}
h1{font:normal clamp(23px,2.4vw,42px) Georgia,serif;margin:0}
p{margin:8px 0 16px;color:#48606b}
button,input{border:1px solid #a3b3ba;background:white;border-radius:4px;font:inherit;color:inherit;padding:9px 17px}
button{cursor:pointer}button:hover{border-color:#065b60}button:disabled{opacity:.45;cursor:default}
button[aria-pressed=true],#save{background:#07555a;color:white;border-color:#07555a}
:focus-visible{outline:3px solid #cf732e;outline-offset:3px}
#views{display:grid;grid-template-columns:1fr 1fr;gap:1.3vw;align-items:start;margin:8px 0 24px}
.view{display:block;padding:0;border:0;background:none;cursor:zoom-in;text-align:left;font-weight:600}
.view img{width:100%;display:block;margin-top:9px;box-shadow:0 2px 7px #17353a24}
section{border-top:1px solid #abbec2;padding:20px 0}
label{display:flex;align-items:center;gap:12px;flex:1;min-width:260px}
input{min-width:0;flex:1}
dialog{border:0;padding:0;max-width:99vw;max-height:98vh;background:white}
dialog img{max-width:98vw;max-height:90vh;display:block}
dialog::backdrop{background:#102e39e8}
@media(max-width:760px){#views{grid-template-columns:1fr}main{padding:16px}}
</style>
<main><header><h1>Which layout needs fewer edits?</h1><strong id="progress" aria-live="polite"></strong></header>
<p>Compare legibility, arrangement and use of space. Select a slide to enlarge it. Choose a tie if neither has an advantage.</p>
<div id="views">
<button class="view" onclick="zoom('A')">A<img id="A" alt="First slide"></button>
<button class="view" onclick="zoom('B')">B<img id="B" alt="Second slide"></button>
</div>
<section>
<div class="actions"><button id="voteA" onclick="choose('A')">Prefer A</button>
<button id="votetie" onclick="choose('tie')">Tie</button>
<button id="voteB" onclick="choose('B')">Prefer B</button></div>
<label>Reason<input id="reason" maxlength="240" placeholder="Optional. What would you change?" autocomplete="off"></label>
<button id="both" onclick="markBoth()">Both need work</button>
</section>
<nav><div class="actions"><button id="prev" onclick="move(-1)">Previous</button><span id="position"></span>
<button id="next" onclick="move(1)">Next</button></div>
<button id="save" onclick="save()">Download votes</button></nav>
<p>Only answered pairs enter the JSON file. Download before closing or refreshing. Keep this page and your votes private.</p>
</main>
<dialog id="detail"><button onclick="byId('detail').close()">Close</button><img id="large" alt="Enlarged slide"></dialog>
<script type="application/json" id="pairs">__PAIRS__</script>
<script>
const byId=id=>document.getElementById(id);
const pairs=JSON.parse(byId("pairs").textContent);
const answers=pairs.map(()=>null), reasons=pairs.map(()=>""), both=pairs.map(()=>false);
let index=0;
function statusLine(){
 const count=answers.filter(Boolean).length;
 byId("progress").textContent=count+" of "+pairs.length+" reviewed";
 byId("save").disabled=!count;
 for(const key of ["A","B","tie"]) byId("vote"+key).setAttribute("aria-pressed",String(answers[index]===key));
 byId("both").setAttribute("aria-pressed",String(both[index]));
}
function move(step){
 index=Math.max(0,Math.min(pairs.length-1,index+step));
 for(const side of ["A","B"]) byId(side).src=pairs[index]["image_"+side];
 byId("reason").value=reasons[index];
 byId("position").textContent="Pair "+(index+1)+" of "+pairs.length;
 byId("prev").disabled=index===0;
 byId("next").disabled=index===pairs.length-1;
 statusLine();
}
function zoom(side){byId("large").src=byId(side).src;byId("detail").showModal()}
function choose(key){answers[index]=answers[index]===key?null:key;statusLine()}
function markBoth(){both[index]=!both[index];statusLine()}
byId("reason").oninput=()=>{reasons[index]=byId("reason").value};
function save(){
 const votes=[];
 pairs.forEach(({image_A,image_B,...scope},i)=>{
  if(answers[i]) votes.push({...scope,source:"human",choice:answers[i],reason:reasons[i],both_need_work:both[i]});
 });
 const link=document.createElement("a");
 link.href=URL.createObjectURL(new Blob([JSON.stringify(votes,null,2)],{type:"application/json"}));
 link.download="slide-votes.json";
 link.click();
 setTimeout(()=>URL.revokeObjectURL(link.href),500);
}
move(0);
</script></html>"""


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--seed", type=int, default=20261222)
    parser.add_argument("--history", type=Path, help="Optional trusted prior votes. Reports coverage only.")
    args = parser.parse_args()
    history = json.loads(args.history.read_text(encoding="utf8")) if args.history else ()
    html = build(args.manifest, args.seed, history)
    with args.output.open("x", encoding="utf8") as stream:
        stream.write(html)
