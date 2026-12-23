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
from . import fit as ft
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


def span(ref_feats, floor_feats, scale=fd.SCALE, version=1):
    """Ceiling: median distance of each reference to the others. Floor: median distance of other banks' pages to
    the references. version: fidelity style distance (2 = wave 4 X's v2)."""
    others = lambda i: ref_feats[:i] + ref_feats[i + 1:]
    return {"ceiling": _median(fd.set_distance(r, others(i), scale, version) for i, r in enumerate(ref_feats)),
            "floor": _median(fd.set_distance(f, ref_feats, scale, version) for f in floor_feats)}


TEARDOWN = {"body": 0.6, "notes": 0.5, "header_lines": 3}  # wave 4 Q: chosen on the 12 dev pages of the teardown
MAX_GAP = 0.15  # tallest empty band a rendered page may show (share of page height)


def teardown(profile, auto=True, subtotal_fill=None):
    """`profile` with the wave 4 Q teardown fixes switched on, as profile fields the renderer reads
    (docs/research/2026-12-23-wave4-q-teardown.md). Body and notes type may shrink to 60% and 50% of the house size
    before a page "does not fit" (real dense pages run that far under the house's usual type); column headers may
    wrap to 3 lines; table rows may stretch up to 3 em each to fill the page (`body.justify`) where the profile
    names no limit. `auto` (a profile measured by style_extract): the body runs down to this page's own notes, not
    to the median notes top of the reference pages; notes are set no larger than 0.8 of the body type and shrink
    before they take more than 11% of the page height.
    `subtotal_fill`: a tint behind subtotal rows, for houses that band their averages."""
    p = json.loads(json.dumps(profile))
    p["fit"] = {**TEARDOWN, **({"frame": "notes"} if auto else {}), **(p.get("fit") or {})}
    if not p["body"].get("justify"):
        p["body"]["justify"] = 3.0
    if auto:
        p["notes"]["size"] = min(p["notes"]["size"], 0.8 * p["body"]["size"])
        p["notes"].setdefault("max_h", 0.11)  # notes shrink before they take a sixth of the page from the body
    if subtotal_fill:
        p["table"] = {**(p.get("table") or {}), "subtotal_fill": subtotal_fill}
    return p


# wave 4 W: the fit model at measured values (docs/research/2026-12-23-wave4-w-fit.md)
CALIB = {"headroom": 1.02, "air": "type", "tight": 1.0, "continue": True, "mixed": 0.7}


def calibrate(profile, **measured):
    """`profile` with the wave 4 W calibrated fit switched on (profile field `fit.calib`, read by the renderer):
    text widths from each face's own regular and bold advance tables with 2% headroom (not regular x 1.08 for bold
    and 5% on everything); the fixed allowances round panels scaled to the type (body pt / 9, at most 1); table
    lines set at the house row pitch when it is under 1.2 em, down to 1.0 em; a table under a table with the same
    columns continues it under one header, and a side column's panels stack; the longest table keeps the largest type the page allows while the other
    panel rows may be set down to 0.7 of it (measured on a Moelis DCF: 0.72).
    `measured`: values read from a real page of the house, e.g. pad (cell side padding, em), cell_lines (1: no
    wrapped cell), panels (most panels on a page)."""
    p = json.loads(json.dumps(profile))
    p["fit"] = {**(p.get("fit") or {}), "calib": {**CALIB, **measured}}
    return p


def variants(task, refs, k, ask, *, out, pack=None, proxy_text=None, floor=None, scale=fd.SCALE, score_refs=None,
             forbid=(), render_png=True, spec=None, fit=False, teardown_fixes=False, max_gap=None, fidelity_version=1):
    """k ranked variants of `task` in the house of `refs`. `ask(prompt) -> str` is the model. `floor`: feature
    dicts of other banks' real pages (style % is left out without it). `score_refs`: real pages of the same filing
    to score against (default `refs`). `forbid`: names that must not appear on the slide (real banks). `spec`: a
    checked spec from an earlier run, reused instead of asking again. `fit` (opt-in, wave 3 L): state the house's
    content budget as hard limits, tidy the source line and subtitle, and send measured failures (rows over, empty
    band, thin table, price role or date) back for up to two repairs; adds "attempts" (problems per attempt).
    `teardown_fixes` (opt-in, wave 4 Q): draw in `teardown(profile)`. `max_gap` (opt-in, e.g. MAX_GAP): drop a
    variant whose rendered page shows an empty band taller than that share of the page height (compose's band rule
    reads shape boxes, so a tall box with little in it passes; this reads the pixels). `fidelity_version` (opt-in, 2 =
    wave 4 X): the style % that scores and ranks the variants.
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
    if teardown_fixes:
        profile = teardown(profile)
    capacity = int((profile["notes"]["bottom"] - profile.get("content_top", 0.15)) / (b["size"] * b["row_pitch"]))

    no_subtitle = "This profile has no subtitle slot. Move any substantive qualifications into the body or notes and set subtitle to an empty string."

    def probe(spec):
        probs = [f"do not name {n} anywhere on the slide; it is prepared by {FIRM}: {t!r}"
                 for t in sm._strings(spec.get("slides", [])) for n in forbid
                 if re.search(rf"(?<!\w){re.escape(n)}(?!\w)", t, re.I)]  # "UBS" is not in "subsequent"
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
    attempts, trials = [], {}
    if fit:
        b = ft.budget(profile, size)
        pack = (pack or "") + "\n\n" + ft.limits_text(b)
        facts = sm.v2_facts(task, proxy_text)
        tidy = lambda sp: dict(sp, slides=[ft.tidy(sl, profile, b) for sl in sp.get("slides") or []])
        plain = probe

        def probe(spec):
            spec = tidy(spec)
            if not spec.get("slides"):
                return plain(spec)
            sl = spec["slides"][0]
            probs = (ft.over(sl, b) + ft.thin(sl, task.get("slide_type", "")) + sm.role_warnings(spec, facts)
                     + ft.date_warnings(spec, facts))
            # the measured limits say more than the renderer's error, so that error is left out when they fire
            probs += [p if not p.startswith("the renderer cannot draw") else ft.explain(sl, b, p)
                      for p in plain(spec) if not (probs and p.startswith("the renderer cannot draw"))]
            if probs:
                return probs
            picked, probs = ft.trial(sl, profile, size, b, k=k)
            trials[json.dumps(sl, sort_keys=True)] = picked
            return probs
    if spec is None:
        spec, probs = sm.make_spec(task, pack, ask, FIRM, version=2, proxy_text=proxy_text, probe=probe,
                                   tries=3 if fit else 2, history=attempts)
    else:
        probs = sm.check(spec, sm.v2_facts(task, proxy_text)) or probe(spec)
    if fit and spec.get("slides"):
        spec = tidy(spec)
    (out / "spec.json").write_text(json.dumps(spec, indent=1))
    res = {"profile": profile, "spec": spec, "problems": probs, "pool": 0, "rejected": {}, "variants": [],
           "attempts": attempts}
    if probs:
        return res
    slide = spec["slides"][0]
    deck = dict(spec.get("deck") or {}, firm=FIRM)
    picked = trials.get(json.dumps(slide, sort_keys=True)) or cp.compose(slide, style=profile, size=size, k=k, min_diff=cp.DISTINCT)
    res.update(pool=picked["pool"], rejected=picked["rejected"])
    numbers = sum(len(sm.numbers_in(t)) for t in sm._strings([slide]))
    if render_png:
        ref_f = [fd.features(r) for r in (score_refs or refs)]
        fc = span(ref_f, floor, scale, fidelity_version) if floor else None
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
                if max_gap is not None and f["gap"] > max_gap:
                    res["rejected"]["empty-band"] = res["rejected"].get("empty-band", 0) + 1
                    continue
                d = fd.set_distance(f, ref_f, scale, fidelity_version)
                # Tied anchors are undefined. Reversed anchors reward a worse match.
                calibrated = fc and fc["floor"] > fc["ceiling"]
                v.update(png=png, gap=f["gap"], dark=f["dark"], distance=d,
                         style_pct=round(fd.progress(d, fc["ceiling"], fc["floor"]), 1) if calibrated else None)
        except (ValueError, RuntimeError, subprocess.SubprocessError) as e:  # a render error drops the variant
            res["rejected"]["render"] = res["rejected"].get("render", 0) + 1
            res.setdefault("render_errors", []).append(str(e)[:200])
            continue
        v["pptx"] = pptx
        # shortcut: equal weight on relative style progress (unbounded) and compose score; neither ranks well alone (swarm B review)
        v["rank_key"] = round((v.get("style_pct") or 0) / 100 + p["score"], 4)
        res["variants"].append(v)
    res["variants"].sort(key=lambda v: -v["rank_key"])
    if render_png and fc:
        res["template"] = fc
    return res
