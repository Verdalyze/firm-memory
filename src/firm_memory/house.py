"""Template to varied slides in one call: a task and 3-5 page images of the target filing in, k ranked native
variants out (docs/research/2026-12-23-wave2-g-pipeline.md).

1. style_extract measures a house profile from the reference pages (never a hand profile).
2. The model writes one spec v2 (spec.make_spec, version 2, proxy projections in the facts); the repair round also
   sees a trial render in that profile and any real bank's name on the slide.
3. compose enumerates arrangements of that content, drops those that fail its hard rules, and picks up to k
   diverse ones.
4. Each pick is rendered in the profile, exported to PNG and scored: style % of the way from the floor (other
   banks' pages) to the ceiling (the references against each other), the tallest empty band, and numbers shown.
"""
import json
import re
import subprocess
from pathlib import Path

from . import compose as cp
from . import fidelity as fd
from . import render_pptx as rp
from . import spec as sm
from . import style_extract as se

FIRM = "Kestrel Lane Advisory"


def size_of(img) -> tuple[int, int]:
    out = subprocess.run(["sips", "-g", "pixelWidth", "-g", "pixelHeight", str(img)], capture_output=True,
                         text=True, check=True).stdout
    return tuple(int(x) for x in re.findall(r"pixel(?:Width|Height): (\d+)", out))


def _median(xs):
    xs = sorted(xs)
    return xs[len(xs) // 2]


def span(ref_feats, floor_feats, scale=fd.SCALE):
    """Ceiling: median distance of each reference to the others. Floor: median distance of other banks' pages to
    the references."""
    others = lambda i: ref_feats[:i] + ref_feats[i + 1:]
    return {"ceiling": _median(fd.set_distance(r, others(i), scale) for i, r in enumerate(ref_feats)),
            "floor": _median(fd.set_distance(f, ref_feats, scale) for f in floor_feats)}


def variants(task, refs, k, ask, *, out, pack=None, proxy_text=None, floor=None, scale=fd.SCALE, score_refs=None,
             forbid=(), render_png=True, spec=None):
    """k ranked variants of `task` in the house of `refs`. `ask(prompt) -> str` is the model. `floor`: feature
    dicts of other banks' real pages (style % is left out without it). `score_refs`: real pages of the same filing
    to score against (default `refs`). `forbid`: names that must not appear on the slide (real banks). `spec`: a
    checked spec from an earlier run, reused instead of asking again.
    Returns {"profile", "spec", "problems", "pool", "rejected", "variants": [best first]}."""
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    size = size_of(refs[0])
    profile = se.renderable(se.extract(refs, slug="auto"), base="neutral")

    b = profile["body"]
    # A chart fill can be much lighter than the text it sits behind.
    accent = profile["palette"].get("accent")
    if not profile.get("panel_title") and accent and se._lum(se._rgb(accent)) >= 170:
        profile["panel_title"] = {"size": b["size"], "color": profile["palette"].get("text", "101010")}
        profile["from_base"].append("panel_title")
    capacity = int((profile["notes"]["bottom"] - profile.get("content_top", 0.15)) / (b["size"] * b["row_pitch"]))

    no_subtitle = "This profile has no subtitle slot. Move any substantive qualifications into the body or notes and set subtitle to an empty string."

    def probe(spec):
        probs = [f"do not name {n} anywhere on the slide; it is prepared by {FIRM}: {t!r}"
                 for t in sm._strings(spec.get("slides", [])) for n in forbid if n.lower() in t.lower()]
        if not spec.get("slides"):
            return ["Provide a slide in the slides list."]
        if not profile.get("subtitle") and any(str(sl.get("subtitle") or "").strip() for sl in spec["slides"]):
            probs.append(no_subtitle)
        try:
            rp.render(dict(spec, deck=dict(spec.get("deck") or {}, firm=FIRM)), out / "probe.pptx", size,
                      style=profile)
        except (ValueError, KeyError, TypeError) as e:
            probs.append(f"the renderer cannot draw this spec: {str(e)[:200]}; shorten that text or remove content "
                         f"(this house's type fits about {capacity} lines of table or text from the top of the content "
                         "to the notes, headers and panel titles included)")
        return probs

    if not profile.get("subtitle"):
        pack = (pack or "") + "\n\n" + no_subtitle
    if forbid:  # said up front, so the repair round is not spent on it
        pack = (pack or "") + (f"\n\nNever write the name of a real bank or adviser ({', '.join(forbid)}) on the "
                               f"slide; it is prepared by {FIRM}. Cite the company's proxy statement instead.")
    if spec is None:
        spec, probs = sm.make_spec(task, pack, ask, FIRM, version=2, proxy_text=proxy_text, probe=probe)
    else:
        probs = sm.check(spec, sm.v2_facts(task, proxy_text)) or probe(spec)
    (out / "spec.json").write_text(json.dumps(spec, indent=1))
    res = {"profile": profile, "spec": spec, "problems": probs, "pool": 0, "rejected": {}, "variants": []}
    if probs:
        return res
    slide = spec["slides"][0]
    deck = dict(spec.get("deck") or {}, firm=FIRM)
    picked = cp.compose(slide, style=profile, size=size, k=k)
    res.update(pool=picked["pool"], rejected=picked["rejected"])
    numbers = sum(len(sm.numbers_in(t)) for t in sm._strings([slide]))
    if render_png:
        ref_f = [fd.features(r) for r in (score_refs or refs)]
        fc = span(ref_f, floor, scale) if floor else None
    for i, p in enumerate(picked["picked"], 1):
        v = {"family": p["family"], "compose_score": p["score"], "slide": p["slide"], "numbers": numbers}
        pptx = out / f"variant{i}.pptx"
        try:
            rp.render({"spec": 2, "deck": deck, "slides": [p["slide"]], "receipts": spec.get("receipts") or []},
                      pptx, size, style=profile, **p["opts"])
            if render_png:
                png = rp.to_png(pptx, out, width=size[0])[0]
                png = png.rename(out / f"variant{i}.png")
                f = fd.features(png)
                d = fd.set_distance(f, ref_f, scale)
                v.update(png=png, gap=f["gap"], dark=f["dark"], distance=d,
                         style_pct=round(fd.progress(d, fc["ceiling"], fc["floor"]), 1) if fc else None)
        except (ValueError, RuntimeError, subprocess.SubprocessError) as e:  # a render error drops the variant
            res["rejected"]["render"] = res["rejected"].get("render", 0) + 1
            res.setdefault("render_errors", []).append(str(e)[:200])
            continue
        v["pptx"] = pptx
        # shortcut: equal weight on style % (0-1 scale) and compose score; neither ranks well alone (swarm B review)
        v["rank_key"] = round((v.get("style_pct") or 0) / 100 + p["score"], 4)
        res["variants"].append(v)
    res["variants"].sort(key=lambda v: -v["rank_key"])
    if render_png and fc:
        res["template"] = fc
    return res
