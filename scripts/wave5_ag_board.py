"""Board 4 (docs/research/protocols/Board4-human.md): the real bank page beside our best render of the same content.
Pillow masks and resamples the images, so run with `uv run --with pillow`:

    env -u VIRTUAL_ENV PYTHONPATH=src:scripts FONTCONFIG_FILE=/opt/homebrew/etc/fonts/fonts.conf \
      uv run --with pillow python scripts/wave5_ag_board.py extras   # render the G/L candidates + gridded sheets to look at
    ... wave5_ag_board.py pairs                                      # masked pairs to look at, before the board
    ... wave5_ag_board.py build                                      # board-4/index.html, img/, and the key (mode 600)

Real pages carry bank marks: every output of this script stays outside the repository.
"""
import copy
import hashlib
import json
import os
import random
import sys
from pathlib import Path

import wave5_ag as ag
from firm_memory import compose as cp
from firm_memory import house
from firm_memory import render_pptx as rp

PAIRS = ag.ROOT / "firm-memory-human-pairs"
BOARD, KEY = PAIRS / "board-4", PAIRS / "board-4-key.json"
EXTRA = ag.OUT / "extra"
SEED = 20261229
GREY = (200, 200, 200)

# Marks on the real pages (fractions x0, y0, x1, y1), set by eye on gridded sheets: logos, wordmarks, bank and client
# names, confidentiality stamps, deal code names and page numbers. Our Kestrel logo and page number are boxed from the
# pptx shapes.
_GS = [(0.035, 0.05, 0.12, 0.17), (0.84, 0.05, 0.97, 0.135), (0.925, 0.92, 0.975, 0.985)]
_MS = [(0.045, 0.045, 0.185, 0.10), (0.045, 0.915, 0.16, 0.965, "real only"), (0.92, 0.915, 0.965, 0.965)]
_CITI = [(0.87, 0.92, 0.99, 0.995)]
_JPM = [(0.87, 0.025, 0.96, 0.07), (0.04, 0.93, 0.104, 0.995, "real only"), (0.94, 0.93, 0.975, 0.995)]  # ours starts its notes where J.P. Morgan prints its mark
_CV = [(0.72, 0.88, 0.885, 0.935), (0.905, 0.88, 0.94, 0.935)]
_MO = [(0.04, 0.93, 0.16, 0.995, "real only"), (0.84, 0.935, 0.965, 0.985, "real only")]  # our notes run there
MASKS = {
    "GS-FF": _GS, "GS-DCF": _GS, "GS-PREC": _GS, "MS-FF": _MS, "MS-DCF": _MS, "MS-PREC": _MS,
    "CITI-FF": _CITI, "CITI-DCF": _CITI, "CITI-PREM": _CITI, "JPM-FF": _JPM, "JPM-COMPS": _JPM, "JPM-DCF": _JPM,
    "CV-COMPS": _CV, "CV-DCF": _CV, "CV-PREC": [(0.635, 0.93, 0.99, 0.995)],
    "EV-PREM": [(0.86, 0.01, 0.97, 0.055), (0.04, 0.918, 0.155, 0.96), (0.47, 0.918, 0.53, 0.96), (0.83, 0.918, 0.97, 0.985)],
    "EV-DCF": [(0.67, 0.02, 0.96, 0.065), (0.04, 0.905, 0.155, 0.945), (0.47, 0.905, 0.53, 0.945), (0.83, 0.9, 0.97, 0.97)],
    "KR-COMPS": [(0.88, 0.93, 0.985, 0.985)], "MO-DCF": _MO, "MO-PREM": _MO + [(0.82, 0.0, 1.0, 0.06)],
}
MASKS_F = ag.OUT / "extra-masks.json"  # the G/L pages' boxes, set by eye after `extras`


# --- G / L candidates ---------------------------------------------------------------------------------------------
def _digest(p):
    return hashlib.sha1(Path(p).read_bytes()).hexdigest()


def candidates():
    """[(name, dir)] of wave 2 G / wave 3 L checked specs whose real page is not one of Q's 20 and not a duplicate,
    in the registered seeded order."""
    import wave4_q_teardown as q
    seen = {_digest(q.OUT / k / "real.jpg") for k in q.PAGES}
    out = []
    for root, tag in ((ag.ROOT / "firm-memory-wave2-g", "G"), (ag.ROOT / "firm-memory-wave3-l", "L")):
        for d in sorted(x for x in root.iterdir() if (x / "spec.json").exists() and (x / "profile.json").exists() and (x / "real.jpg").exists()):
            if not json.loads((d / "spec.json").read_text()).get("slides"):
                continue
            h = _digest(d / "real.jpg")
            if h in seen:
                continue
            seen.add(h)
            out.append((f"{tag}-{d.name}", d))
    random.Random(SEED).shuffle(out)
    return out


def _anchor(name):
    """House notes bottom for a G/L page (AE's rule, as ag.gnotes), cached."""
    f = ag.OUT / "glnotes.json"
    cache = json.loads(f.read_text()) if f.exists() else {}
    if name not in cache:
        import wave2_g_pipeline as g
        import wave3_l_fit as l
        import wave5_ae_notes_type as ae
        from statistics import median
        ae.OUT = ag.OUT
        tag, key = name.split("-", 1)
        t = g.task_of(key) if tag == "G" else l.task_of(key)
        blocks = [b for b in (ae.seed_block(r) for r in ae.ocr(g.references(t)[1]).values()) if b]
        cache[name] = round(median(b["bottom"] for b in blocks), 4) if len(blocks) >= 2 else None
        f.write_text(json.dumps(cache, indent=1))
    return cache[name]


def best_profile(name, d):
    p = house.calibrate(house.teardown(json.loads((d / "profile.json").read_text()), auto=True))
    b = _anchor(name)
    if b:
        p["fit"]["calib"]["notes"] = {"bottom": b}
    return p


BREAKS = ("squeeze", "type", "palette")


def broken(kind, slide, prof):
    """An attention-check page: ours deliberately broken."""
    sl, pr = copy.deepcopy(slide), copy.deepcopy(prof)
    if kind == "squeeze":
        sl["frame"] = {"body": [0.06, 0.2, 0.88, 0.3]}
    elif kind == "type":
        pr["body"]["size"] *= 0.55
        pr["title"]["size"] = pr["title"].get("size", pr["body"]["size"] * 2) * 1.6
    elif kind == "palette":
        garish = ["FF00FF", "00FF00", "FFFF00", "00FFFF"]
        pr["palette"] = {k: garish[i % 4] for i, k in enumerate(pr["palette"])}
    return sl, pr


def render_extra(name, d, kind=None):
    """Our best render of a G/L spec (kind: an attention break) -> (pptx, png) or None if it does not draw."""
    out = EXTRA / name
    out.mkdir(parents=True, exist_ok=True)
    spec = json.loads((d / "spec.json").read_text())
    size = house.size_of(d / "real.jpg")
    prof = best_profile(name, d)
    slide = spec["slides"][0]
    tag = kind or "best"
    if kind:
        slide, prof = broken(kind, slide, prof)
    else:
        b = cp.distribute(slide, prof, size, tighten=())
        if b and b["m"].get("error") is None:
            slide, prof = b["slide"], b["style"]
    deck = {"spec": 2, "deck": {"firm": house.FIRM}, "slides": [slide], "receipts": []}
    pptx = out / f"{tag}.pptx"
    for opts in ({}, {"column_fallback": True}, {"horizontal_bands": True}):
        try:
            rp.render(deck, pptx, size, style=prof, **opts)
            break
        except (ValueError, KeyError, TypeError, IndexError, ZeroDivisionError, AttributeError) as e:
            err = str(e)
    else:
        (out / f"{tag}.error").write_text(err)
        return None
    png = rp.to_png(pptx, out, width=size[0])[0]
    png = png.rename(out / f"{tag}.png")
    (out / f"{tag}.foreign.json").write_text(json.dumps(sorted(ag.foreign(ag._drawn_spec(pptx), spec["slides"]))))
    return pptx, png


def grid_sheet(paths, out, labels):
    from PIL import Image, ImageDraw
    ims = []
    for p, lab in zip(paths, labels):
        im = Image.open(p).convert("RGB")
        im = im.resize((1000, int(1000 * im.height / im.width)))
        dr = ImageDraw.Draw(im)
        for i in range(1, 20):
            c = (255, 0, 0) if i % 2 == 0 else (255, 170, 170)
            dr.line([(i * 50, 0), (i * 50, im.height)], fill=c)
            dr.line([(0, i * im.height / 20), (1000, i * im.height / 20)], fill=c)
        dr.text((5, 5), lab, fill=(0, 0, 255))
        ims.append(im)
    s = Image.new("RGB", (1000, sum(i.height + 10 for i in ims)), "white")
    y = 0
    for i in ims:
        s.paste(i, (0, y))
        y += i.height + 10
    s.save(out)


def extras(n=12):
    """Render the first n candidates in best, and gridded sheets (real | ours) to set masks and look."""
    rows = []
    for name, d in candidates()[:n]:
        r = render_extra(name, d)
        rows.append((name, str(d), bool(r)))
        print(name, d, "draws" if r else "does not draw", flush=True)
        if r:
            grid_sheet([d / "real.jpg", r[1]], EXTRA / f"grid-{name}.png", [name + " real", name + " ours"])
    (EXTRA / "candidates.json").write_text(json.dumps(rows, indent=1))


# --- masked pairs -------------------------------------------------------------------------------------------------
def our_boxes(pptx):
    """Our marks: the logo, page number and page bar, and any non-notes shape that prints the Kestrel name (a
    house footer)."""
    import re
    m = cp.read(pptx)
    out = []
    for sp in re.findall(r"<p:sp>.*?</p:sp>", m["xml"], re.S):
        name = re.search(r'name="([^"]*)"', sp).group(1)
        txt = " ".join(re.findall(r"<a:t>([^<]*)</a:t>", sp)).lower()
        if name.startswith(("Logo", "Page number", "Page bar")) or ("kestrel" in txt and not name.startswith("Notes")):
            x, y = map(int, re.search(r'<a:off x="(-?\d+)" y="(-?\d+)"/>', sp).groups())
            w, h = map(int, re.search(r'<a:ext cx="(\d+)" cy="(\d+)"/>', sp).groups())
            if name.startswith(("Logo", "Page")):
                out.append((x / m["W"], y / m["H"], (x + w) / m["W"], (y + h) / m["H"]))
            else:  # a footer box is page-wide; its name runs about 0.13 of the page. On ours only: the real page's own footer has its box
                out.append((x / m["W"], y / m["H"], min(x + w, x + 0.13 * m["W"]) / m["W"], (y + h) / m["H"], "ours only"))
    return out


def prepared(real, ours, real_boxes, our_box, out_real, out_ours):
    """Both images masked with grey boxes, resampled to one width (the real page's, at most 1400 px) and saved as
    JPEG quality 85."""
    from PIL import Image, ImageDraw
    r = Image.open(real).convert("RGB")
    o = Image.open(ours).convert("RGB")
    w = min(r.width, 1400)
    h = round(r.height * w / r.width)
    r, o = r.resize((w, h), Image.LANCZOS), o.resize((w, h), Image.LANCZOS)
    # the same boxes on both sides, so their shape gives nothing away; a box tagged "real only" would cover our text
    on_real = [b[:4] for b in real_boxes] + [b for b in our_box if len(b) == 4]
    on_ours = [b for b in real_boxes if len(b) == 4] + [b[:4] for b in our_box]
    for im, boxes in ((r, on_real), (o, on_ours)):
        dr = ImageDraw.Draw(im)
        for x0, y0, x1, y1 in boxes:
            pad = 0.004
            dr.rectangle([(x0 - pad) * w, (y0 - pad) * h, (x1 + pad) * w, (y1 + pad) * h], fill=GREY)
    r.save(out_real, quality=85)
    o.save(out_ours, quality=85)


def _items():
    """[(kind, key, real path, our png, our pptx, real boxes)] for base, extra and attention items."""
    import wave4_q_teardown as q
    excl = json.loads((ag.OUT / "exclusions.json").read_text()) if (ag.OUT / "exclusions.json").exists() else {}
    em = json.loads(MASKS_F.read_text()) if MASKS_F.exists() else {}
    items = []
    for k in q.PAGES:
        if k not in excl:
            items.append(("base", k, q.OUT / k / "real.jpg", ag.OUT / "pages" / k / "best.png", ag.OUT / "pages" / k / "best.pptx", MASKS[k]))
    sel = json.loads((ag.OUT / "extra-selected.json").read_text())  # {"extra": [...], "attention": [[name, break], ...]}
    dirs = dict(candidates())
    for name in sel["extra"]:
        items.append(("extra", name, dirs[name] / "real.jpg", EXTRA / name / "best.png", EXTRA / name / "best.pptx", em[name]))
    for name, kind in sel["attention"]:
        items.append(("attention", name, dirs[name] / "real.jpg", EXTRA / name / f"{kind}.png", EXTRA / name / f"{kind}.pptx", em[name]))
    return items


def pairs():
    """Masked real | ours pairs for the look check."""
    from PIL import Image
    d = ag.OUT / "pairs"
    d.mkdir(parents=True, exist_ok=True)
    for kind, key, real, png, pptx, boxes in _items():
        if not png.exists():
            print("missing", key, png)
            continue
        a, b = d / f"{key}-real.jpg", d / f"{key}-ours.jpg"
        prepared(real, png, boxes, our_boxes(pptx), a, b)
        ra, rb = Image.open(a), Image.open(b)
        s = Image.new("RGB", (ra.width * 2 + 20, ra.height), "white")
        s.paste(ra, (0, 0))
        s.paste(rb, (ra.width + 20, 0))
        s.save(d / f"pair-{kind}-{key}.jpg", quality=80)
        print(kind, key)


# --- the board ----------------------------------------------------------------------------------------------------
REASONS = ["Type and fonts", "Spacing and empty space", "Table style", "Rules and lines", "Colours", "Notes and source",
           "Density", "Alignment", "Other"]


def build():
    items = _items()
    rng = random.Random(SEED)
    base = [it for it in items if it[0] != "attention"]
    att = [it for it in items if it[0] == "attention"]
    order = base + att
    rng.shuffle(order)
    q_base = [it for it in order[:len(order) // 2] if it[0] == "base"]  # first half, so a repeat fits 8+ items later
    reps = rng.sample(q_base, 4)
    # a repeat goes at least 8 items after its first showing; place from the back
    seq = list(order)
    for it in reps:
        i = seq.index(it)
        j = rng.randint(min(i + 9, len(seq)), len(seq))
        seq.insert(j, ("repeat",) + it[1:])
    if any(seq.index(("repeat",) + it[1:]) - seq.index(it) < 9 for it in reps):
        raise SystemExit("repeat spacing rule broken; reseed")
    img = BOARD / "img"
    img.mkdir(parents=True, exist_ok=True)
    tmp = ag.OUT / "board-tmp"
    tmp.mkdir(exist_ok=True)
    key, Q = {"seed": SEED, "items": []}, []
    first_side = {}
    for n, (kind, k, real, png, pptx, boxes) in enumerate(seq, 1):
        prepared(real, png, boxes, our_boxes(pptx), tmp / "r.jpg", tmp / "o.jpg")
        if kind == "repeat":
            side = "R" if first_side[k] == "L" else "L"  # swapped
        else:
            side = rng.choice("LR")
            first_side[k] = side
        ids = rng.sample(range(100, 1000), 2)
        names = {"L": f"{ids[0]}.jpg", "R": f"{ids[1]}.jpg"}
        (tmp / "r.jpg").rename(img / names[side])
        (tmp / "o.jpg").rename(img / names["L" if side == "R" else "R"])
        Q.append({"q": n, "L": names["L"][:-4], "R": names["R"][:-4]})
        key["items"].append({"q": n, "kind": kind, "page": k, "real_side": side, "ours": str(png)})
    html = TEMPLATE.replace("__Q__", json.dumps(Q)).replace("__R__", json.dumps(REASONS))
    (BOARD / "index.html").write_text(html)
    KEY.write_text(json.dumps(key, indent=1))
    os.chmod(KEY, 0o600)
    print(len(Q), "items:", {t: sum(i["kind"] == t for i in key["items"]) for t in ("base", "extra", "repeat", "attention")})


TEMPLATE = """<!DOCTYPE html><html><head><meta charset="utf-8"><title>Pages 4: which is the bank's own page?</title>
<style>
body{font:15px -apple-system,Helvetica,Arial,sans-serif;margin:0;background:#f4f4f2;color:#1a1a1a}
header{position:sticky;top:0;background:#fff;border-bottom:1px solid #ddd;padding:8px 16px;display:flex;gap:18px;align-items:center;z-index:2;flex-wrap:wrap}
header b{font-size:17px} .prog{color:#666}
.pair{display:grid;grid-template-columns:1fr 1fr;gap:10px;padding:10px 16px}
.page{background:#fff;border:2px solid #ddd;border-radius:6px;padding:6px;text-align:center}
.page.real{border-color:#1a6fd1}
.page img{width:100%;display:block;border:1px solid #e3e3e3;cursor:zoom-in}
.lab{font-weight:600;margin:4px 0}
.row{display:flex;gap:6px;justify-content:center;align-items:center;margin-top:6px;flex-wrap:wrap}
button{font:inherit;padding:6px 11px;border:1px solid #bbb;border-radius:5px;background:#fff;cursor:pointer}
button.on{background:#1a6fd1;color:#fff;border-color:#1a6fd1}
.bar{padding:4px 16px 14px;display:flex;flex-direction:column;gap:8px}
.reasons{display:flex;flex-wrap:wrap;gap:5px} .reasons button{padding:3px 8px;font-size:13px}
textarea.note{font:inherit;width:100%;box-sizing:border-box;height:50px;padding:6px;border:1px solid #bbb;border-radius:5px}
.help{color:#666;font-size:13px}
textarea#out{width:100%;box-sizing:border-box;height:100px;font:12px monospace}
#zoom{display:none;position:fixed;inset:0;background:rgba(0,0,0,.85);z-index:9;overflow:auto;cursor:zoom-out}
#zoom img{display:block;margin:20px auto;max-width:96vw}
</style></head><body>
<header><b>Which is the bank's own page?</b><span class="prog" id="prog"></span>
<span class="help">Keys: A = left is real · D = right is real · ← → move · click a page to enlarge</span></header>
<div class="pair">
<div class="page" id="pL"><div class="lab">Left</div><img id="iL" alt="left page">
<div class="row"><button id="realL">This one is the bank's own page</button></div>
<div class="row"><span class="help">Send this page to a client as is?</span><span id="rL"></span></div></div>
<div class="page" id="pR"><div class="lab">Right</div><img id="iR" alt="right page">
<div class="row"><button id="realR">This one is the bank's own page</button></div>
<div class="row"><span class="help">Send this page to a client as is?</span><span id="rR"></span></div></div>
</div>
<div class="bar">
<div class="help">What gave it away (optional, any number):</div>
<div class="reasons" id="reasons"></div>
<textarea class="note" id="note" placeholder="Optional: a few words"></textarea>
<div class="row" style="justify-content:flex-start"><button id="prev">← Back</button><button id="next">Next →</button><button id="exp">Export answers</button></div>
<p class="help">Each pair shows the same content twice: once as the bank printed it, once redrawn by us in the bank's style. Pick the bank's own page (a guess is fine), then rate each page 1 (no) to 5 (yes, unchanged) for sending to a client as is. Grey boxes hide logos, names and page numbers on both sides. The figures come from public filings; no need to check the arithmetic. Answers save in this browser automatically. When done (or any time), click Export and paste the text back to Claude.</p>
<textarea id="out" style="display:none" readonly></textarea>
</div>
<div id="zoom"><img id="zimg" alt="page, enlarged"></div>
<script>
const Q=__Q__;const R=__R__;const K='fm-board4-v1';
let st=JSON.parse(localStorage.getItem(K)||'{}');let i=Math.min(+(st._i||0),Q.length-1);
const $=id=>document.getElementById(id);
R.forEach(r=>{const b=document.createElement('button');b.textContent=r;b.dataset.r=r;b.onclick=()=>{const a=cur();a.why=a.why||[];const j=a.why.indexOf(r);if(j<0)a.why.push(r);else a.why.splice(j,1);save();show()};$('reasons').appendChild(b)});
['L','R'].forEach(s=>{for(let v=1;v<=5;v++){const b=document.createElement('button');b.textContent=v;b.dataset.v=v;b.onclick=()=>{cur()['rate'+s]=v;save();show()};$('r'+s).appendChild(b)}});
function save(){st._i=i;localStorage.setItem(K,JSON.stringify(st))}
function cur(){return st[Q[i].q]||(st[Q[i].q]={})}
function done(x){const a=st[x.q];return a&&a.real&&a.rateL&&a.rateR}
function show(){const q=Q[i],a=cur();$('iL').src='img/'+q.L+'.jpg';$('iR').src='img/'+q.R+'.jpg';
['L','R'].forEach(s=>{$('real'+s).classList.toggle('on',a.real===s);$('p'+s).classList.toggle('real',a.real===s);
document.querySelectorAll('#r'+s+' button').forEach(b=>b.classList.toggle('on',+b.dataset.v===a['rate'+s]))});
document.querySelectorAll('#reasons button').forEach(b=>b.classList.toggle('on',(a.why||[]).includes(b.dataset.r)));
$('note').value=a.note||'';
$('prog').textContent=`Pair ${i+1} of ${Q.length} · ${Q.filter(done).length} complete`;save()}
function go(d){const j=i+d;if(j>=0&&j<Q.length){i=j;show();window.scrollTo(0,0)}}
function real(s){cur().real=s;save();show()}
$('realL').onclick=()=>real('L');$('realR').onclick=()=>real('R');
$('note').oninput=e=>{cur().note=e.target.value;save()};
$('prev').onclick=()=>go(-1);$('next').onclick=()=>go(1);
['iL','iR'].forEach(id=>$(id).onclick=()=>{$('zimg').src=$(id).src;$('zoom').style.display='block'});
$('zoom').onclick=()=>{$('zoom').style.display='none'};
$('exp').onclick=()=>{const o=Q.map(x=>Object.assign({q:x.q},st[x.q]||{}));$('out').style.display='block';$('out').value=JSON.stringify(o);$('out').select();try{navigator.clipboard.writeText($('out').value)}catch(e){}};
document.onkeydown=e=>{if(e.target.tagName==='TEXTAREA')return;const k=e.key.toLowerCase();
if(k==='a')real('L');else if(k==='d')real('R');
else if(e.key==='ArrowRight'||e.key==='Enter')go(1);else if(e.key==='ArrowLeft')go(-1);else if(e.key==='Escape')$('zoom').style.display='none'};
show();
</script></body></html>
"""

if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "extras":
        extras(*(int(a) for a in sys.argv[2:]))
    elif cmd == "attention":
        dirs = dict(candidates())
        for name, kind in json.loads((ag.OUT / "extra-selected.json").read_text())["attention"]:
            print(name, kind, render_extra(name, dirs[name], kind))
    elif cmd == "pairs":
        pairs()
    elif cmd == "build":
        build()
