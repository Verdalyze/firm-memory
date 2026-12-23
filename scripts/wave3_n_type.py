"""Wave 3 N: which typeface does each bank set its pages in? A small glyph-metric classifier, stdlib only.

Each sample is one line of known text cropped from a real page. The same text is set in every candidate face through
our own renderer and LibreOffice, and both images are measured the same way:

    wpc   line width / ascender height / characters   (width per character at a given height; tracking inflates it)
    xr    x-height / ascender height
    cover ink coverage inside the x-height band       (weight and letter width together)
    shape correlation of the two line images, both resampled to 24 px high and the real line's aspect ratio

The distance sums the four, each over its typical within-face noise. A face is named when the runner-up is at least
1.3x further away; otherwise the result is marked a guess. Candidates must be installed (or on FONTCONFIG_FILE).

    env -u VIRTUAL_ENV PYTHONPATH=src:scripts FONTCONFIG_FILE=<conf with the candidate dir> \
        uv run python scripts/wave3_n_type.py OUTDIR [--corpus <checkout>/corpus] [--wave2g <dir>]
"""
import json
import math
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

from firm_memory import render_pptx as rp
from _workspace import WORKSPACE

CORPUS = Path("corpus")
WAVE2G = Path(str(WORKSPACE) + "/firm-memory-wave2-g")
MS = "edgar/0001140361-25-035726/ny20055352x2_ex16-cii/ny20055352x2_ex16-ciislide9.jpg"
GS = "edgar/0001104659-26-043531/tm2611660d2_ex99-cxiii/tm2611660d2_ex99-cxiiiimg006.jpg"
JPM = "edgar/0001104659-26-063825/tm2611054d2_ex99-c3/tm2611054d2_ex99-c3img006.jpg"
CITI = "edgar/0001193125-26-362085/d75151dex9916cxxv/g75151ex16cxxvp14g1.jpg"

# bank, page (corpus-relative, or wave2g:<task>), box (x0, y0, x1, y1 px), text, bold, italic
SAMPLES = [
    ("Morgan Stanley", MS, (52, 92, 860, 130), "Summary of Valuation Analyses and Reference Statistics", 1, 0,
     (0, 50, 100, 150)),
    ("Goldman Sachs", GS, (172, 62, 645, 100), "Discounted Cash Flow Analysis", 1, 0),
    ("Goldman Sachs", GS, (172, 100, 880, 132), "($ in millions, except per share data) | Valuation as of 31-Dec-2025", 1, 0),
    ("J.P. Morgan", JPM, (58, 60, 805, 100), "Global tower sector \u2013 trading and operating metrics", 0, 0),
    ("J.P. Morgan", JPM, (58, 102, 530, 126), "Firm value, EBITDA and leverage are stated on post-IFRS basis", 0, 1),
    ("Citi", CITI, (22, 58, 1112, 98), "Ulysses Discounted Cash Flow Analysis Attributable to Class A Shareholders", 0, 0),
    ("Centerview", "wave2g:CV-FF", (60, 52, 450, 90), "Summary of Titan Valuation", 0, 0),
    ("Leerink", "wave2g:LE-DCF", (36, 42, 825, 85), "Preliminary Discounted Cash Flow Analysis \u2013 5-Year", 0, 0),
    ("Evercore", "wave2g:EV-DCF", (36, 50, 220, 74), "Financial Analysis", 1, 0),
    ("Evercore", "wave2g:EV-DCF", (36, 84, 470, 105), "Useful Life Discounted Cash Flow Analysis \u2013 Company Case", 1, 0),
    ("Moelis", "wave2g:MO-FF", (56, 36, 505, 75), "Summary of financial analysis", 1, 0),
    ("Macquarie", "wave2g:MQ-FF", (42, 72, 490, 115), "Summary of Financial Analyses", 0, 0),
    ("Kroll", "wave2g:KR-PREC", (62, 56, 350, 97), "Valuation Analysis", 1, 0),
    ("Kroll", "wave2g:KR-PREC", (62, 99, 435, 130), "Selected M&A Transactions Analysis", 0, 0),
]

# family -> class; open faces were fetched to a scratch dir (see the doc), system faces are macOS's own
CANDIDATES = {
    "Arial": "grotesque (Arial)", "Helvetica": "grotesque (Helvetica)", "Liberation Sans": "Arial-metric open",
    "Public Sans": "grotesque open", "Hanken Grotesk": "grotesque open", "Inter": "grotesque open",
    "Carlito": "Calibri-metric open", "Source Sans 3": "humanist (Frutiger/Myriad-like) open",
    "Hind": "humanist (Frutiger-like) open", "Istok Web": "humanist (Frutiger-like) open",
    "Open Sans": "humanist open", "Noto Sans": "humanist open", "Lato": "humanist open", "Nunito Sans": "humanist open", "Mulish": "humanist open",
    "Gill Sans": "humanist (Gill)", "Gillius ADF": "Gill-like open", "Cabin": "Gill-like open",
    "Futura": "geometric", "Avenir Next": "geometric", "Montserrat": "geometric wide open",
    "Work Sans": "grotesque wide open", "Manrope": "geometric open", "Red Hat Display": "geometric open",
    "Plus Jakarta Sans": "geometric open", "Figtree": "geometric open", "Outfit": "geometric open",
    "DM Sans": "geometric open", "Albert Sans": "geometric open", "Urbanist": "geometric open", "Sora": "geometric open",
    "Verdana": "humanist wide (LibreOffice fallback)", "Times New Roman": "serif", "Georgia": "serif",
    "Gelasio": "Georgia-metric open", "EB Garamond": "Garamond-like open",
}
NOISE = {"wpc": 0.035, "xr": 0.025, "cover": 0.25, "shape": 0.06}  # within-face spread; cover is mostly weight,
# and weight is chosen separately from the family, so it counts little


# --- images ---------------------------------------------------------------------------------------------------

def load(path):
    """Grey rows (0 = black) of any image sips reads, at native size."""
    path = Path(path)
    with tempfile.TemporaryDirectory() as td:
        out = Path(td) / "x.bmp"
        subprocess.run(["sips", "-s", "format", "bmp", str(path), "--out", str(out)], check=True, capture_output=True)
        data = out.read_bytes()
    off, = struct.unpack_from("<I", data, 10)
    w, h, _, bpp = struct.unpack_from("<iiHH", data, 18)
    n, stride = bpp // 8, (w * (bpp // 8) + 3) & ~3
    rows = []
    for y in range(abs(h)):
        r = data[off + y * stride: off + y * stride + w * n]
        rows.append([min(r[i], r[i + 1], r[i + 2]) for i in range(0, w * n, n)])  # min channel: coloured ink reads dark
    return rows if h < 0 else rows[::-1]


def ink_crop(rows, box):
    """Ink (0..1) inside box, tightened to the inked bounding box; background is the box's 90th percentile."""
    x0, y0, x1, y1 = box
    sub = [r[x0:x1] for r in rows[y0:y1]]
    flat = sorted(v for r in sub for v in r)
    bg, fg = flat[int(0.9 * len(flat))], flat[int(0.002 * len(flat))]
    span = max(bg - fg, 1)
    ink = [[min(max((bg - v) / span, 0.0), 1.0) for v in r] for r in sub]
    ys = [y for y, r in enumerate(ink) if max(r) > 0.35]
    xs = [x for x in range(len(ink[0])) if max(r[x] for r in ink) > 0.35]
    if not ys:
        raise ValueError(f"no ink in {box}")
    return [r[xs[0]:xs[-1] + 1] for r in ink[ys[0]:ys[-1] + 1]]


def _cross(prof, frac, rev=False):
    """First index (from the top, or from the bottom when rev) where prof reaches frac of its max, sub-pixel."""
    m = max(prof) * frac
    idx = range(len(prof) - 1, -1, -1) if rev else range(len(prof))
    prev = None
    for i in idx:
        if prof[i] >= m:
            if prev is None:
                return float(i)
            a, b = prof[prev], prof[i]
            t = (m - a) / (b - a) if b != a else 0
            return prev + t * (i - prev)
        prev = i
    return 0.0


def features(ink, text):
    h, w = len(ink), len(ink[0])
    prof = [sum(r) for r in ink]
    base = _cross(prof, 0.3, rev=True) + 0.5          # bottom of the x band (baseline)
    top = _cross(prof, 0.04) - 0.5                     # top of caps and ascenders
    xtop = _cross(prof, 0.55) - 0.5                    # top of the x band
    asc = max(base - top, 1.0)
    band = ink[max(int(round(xtop)), 0):max(int(round(base)), 1)]
    cover = sum(map(sum, band)) / max(len(band) * w, 1)
    n = len(text.replace(" ", "")) + 0.5 * text.count(" ")
    return {"wpc": w / asc / n, "xr": (base - xtop) / asc, "cover": cover, "asc_px": asc, "aspect": w / h,
            "img": ink, "words": len(text.split())}


def resample(img, ow, oh):
    h, w = len(img), len(img[0])
    out = []
    for j in range(oh):
        y0, y1 = j * h / oh, (j + 1) * h / oh
        row = []
        for i in range(ow):
            x0, x1 = i * w / ow, (i + 1) * w / ow
            s = c = 0.0
            for y in range(int(y0), min(int(math.ceil(y1)), h)):
                for x in range(int(x0), min(int(math.ceil(x1)), w)):
                    s += img[y][x]
                    c += 1
            row.append(s / c if c else 0.0)
        out.append(row)
    return out


def blur(img):
    """3x3 box blur: tolerance for the sub-pixel offsets between a JPEG page and a crisp render."""
    h, w = len(img), len(img[0])
    return [[sum(img[j][i] for j in range(max(y - 1, 0), min(y + 2, h)) for i in range(max(x - 1, 0), min(x + 2, w)))
             / ((min(y + 2, h) - max(y - 1, 0)) * (min(x + 2, w) - max(x - 1, 0))) for x in range(w)] for y in range(h)]


def corr(a, b):
    fa, fb = [v for r in a for v in r], [v for r in b for v in r]
    ma, mb = sum(fa) / len(fa), sum(fb) / len(fb)
    num = sum((x - ma) * (y - mb) for x, y in zip(fa, fb))
    den = math.sqrt(sum((x - ma) ** 2 for x in fa) * sum((y - mb) ** 2 for y in fb)) or 1
    return num / den


def words(img, k):
    """Split a line image at its k-1 widest blank column runs: one image per word."""
    w = len(img[0])
    blank = [max(r[x] for r in img) < 0.2 for x in range(w)]
    runs, x = [], 0
    while x < w:
        if blank[x]:
            e = x
            while e < w and blank[e]:
                e += 1
            runs.append((e - x, x, e))
            x = e
        else:
            x += 1
    cuts = sorted(sorted(runs, reverse=True)[:k - 1], key=lambda r: r[1])
    out, a = [], 0
    for _, x0, x1 in cuts:
        out.append([r[a:x0] for r in img])
        a = x1
    out.append([r[a:] for r in img])
    return [o for o in out if o and o[0]]


def word_lines(rows, k):
    """The k word images of a one-word-per-line render (row runs of ink, tightened)."""
    ink = [[min(max((255 - v) / 255, 0.0), 1.0) for v in r] for r in rows]
    prof = [max(r) > 0.35 for r in ink]
    runs, y = [], 0
    while y < len(prof):
        if prof[y]:
            e = y
            while e < len(prof) and prof[e]:
                e += 1
            runs.append((y, e))
            y = e
        else:
            y += 1
    out = []
    for a, b in runs[:k]:
        sub = ink[a:b]
        xs = [x for x in range(len(sub[0])) if max(r[x] for r in sub) > 0.35]
        out.append([r[xs[0]:xs[-1] + 1] for r in sub])
    return out


def shape(real, cand_words, k):
    """Mean word-image correlation (weighted by width), each word resampled to 24 px high and the real word's
    aspect: per-word alignment, so word spacing, kerning across words and small width errors do not accumulate."""
    rw, cw = words(real, k), cand_words
    if len(rw) != len(cw):
        return 0.0
    oh, tot, acc = 24, 0, 0.0
    for a, b in zip(rw, cw):
        ow = max(int(round(oh * len(a[0]) / len(a))), 4)
        acc += corr(blur(resample(a, ow, oh)), blur(resample(b, ow, oh))) * ow
        tot += ow
    return acc / tot


def distance(real, cand):
    s = shape(real["img"], cand["words_img"], real["words"])
    parts = {"wpc": abs(math.log(cand["wpc"] / real["wpc"])) / NOISE["wpc"],
             "xr": abs(cand["xr"] - real["xr"]) / NOISE["xr"],
             "cover": abs(math.log(max(cand["cover"], 1e-3) / max(real["cover"], 1e-3))) / NOISE["cover"],
             "shape": (1 - s) / NOISE["shape"]}
    return sum(parts.values()), parts


# --- candidate renders ----------------------------------------------------------------------------------------

def render_candidates(sample, fonts, out: Path, spc=0, per_word=False):
    """One slide per face with the sample's text on one line (at most 40 pt), letter-spaced by spc (1/100 pt);
    returns {face: png}."""
    text, bold, italic = sample[3:6]
    pt = min(40, round(600 / len(text)))               # one line in 12.9 in even for wide faces and tracking
    slides = []
    for f in fonts:
        s = rp._Slide(rp.H)
        run = rp._run(text, pt, bold=bold, italic=italic).replace('typeface="Arial"', f'typeface="{f}"')
        if spc:
            run = run.replace(' dirty="0"', f' spc="{spc}" dirty="0"')
        if per_word:  # one word per line: word images free of the renderer's word spacing and kerning across words
            wpt = min(40, 300 // len(text.split()))
            paras = [rp._p([rp._run(wd, wpt, bold=bold, italic=italic).replace('typeface="Arial"', f'typeface="{f}"')],
                           pt=wpt) for wd in text.split()]
            rp.shape(s, "t", 200000, 100000, 11800000, 6500000, paras=paras)
        else:
            rp.shape(s, "t", 200000, 2500000, 11800000, 1500000, paras=[rp._p([run], pt=pt)])
        slides.append(rp.slide_xml(s))
    pptx = out / f"cand{'w' if per_word else spc}.pptx"
    rp.write_package(slides, {}, rp.H, pptx)
    pngs = rp.to_png(pptx, out, width=2400)
    return dict(zip(fonts, pngs))


def pdf_faces(pptx: Path, out: Path):
    with tempfile.TemporaryDirectory() as td:
        subprocess.run([rp._soffice(), f"-env:UserInstallation={Path(td, 'p').as_uri()}", "--headless",
                        "--convert-to", "pdf", "--outdir", str(out), str(pptx)], capture_output=True, timeout=600)
    r = subprocess.run(["pdffonts", str(out / (pptx.stem + ".pdf"))], capture_output=True, text=True)
    return sorted({ln.split()[0].split("+")[-1] for ln in r.stdout.splitlines()[2:] if ln.strip()})


def page(p):
    return WAVE2G / p.split(":")[1] / "real.jpg" if p.startswith("wave2g:") else CORPUS / p


def run(out: Path):
    out.mkdir(parents=True, exist_ok=True)
    fonts = list(CANDIDATES)
    res, cache = [], {}
    for k, smp in enumerate(SAMPLES):
        bank, pg, box, text, bold, italic = smp[:6]
        real = features(ink_crop(load(page(pg)), box), text)
        d = out / f"s{k:02d}"
        d.mkdir(exist_ok=True)
        cached = [d / f"candw-{i}.png" for i in range(1, len(fonts) + 1)]
        wp = (dict(zip(fonts, cached)) if all(c.exists() for c in cached)
              else render_candidates(smp, fonts, d, per_word=True))
        word_imgs = {f: word_lines(load(p), len(text.split())) for f, p in wp.items()}
        best_of = {}
        for spc in (smp[6] if len(smp) > 6 else (0,)):  # tracked lines: each face takes its best spacing
            cached = [d / f"cand{spc}-{i}.png" for i in range(1, len(fonts) + 1)]
            pngs = (dict(zip(fonts, cached)) if all(c.exists() for c in cached)
                    else render_candidates(smp, fonts, d, spc))
            for f, png in pngs.items():
                rows = load(png)
                cand = features(ink_crop(rows, (0, 0, len(rows[0]), len(rows))), text)
                cand["words_img"] = word_imgs[f]
                dist, parts = distance(real, cand)
                feat = {k2: round(cand[k2], 3) for k2 in ("wpc", "xr", "cover")} | {"spc": spc}
                if f not in best_of or dist < best_of[f][0]:
                    best_of[f] = (dist, f, parts, feat)
        scored = list(best_of.values())
        scored.sort(key=lambda t: t[0])
        best, second = scored[0], scored[1]
        res.append({"bank": bank, "text": text, "bold": bold, "italic": italic,
                    "real": {k2: round(real[k2], 3) for k2 in ("wpc", "xr", "cover", "asc_px")},
                    "ranking": [{"face": f, "d": round(dd, 2), "parts": {a: round(b, 2) for a, b in p.items()},
                                 "feat": ft} for dd, f, p, ft in scored],
                    "margin": round(second[0] / max(best[0], 1e-6), 2)})
        print(f"{bank:15} {text[:38]:38} asc {real['asc_px']:5.1f}px  " +
              "  ".join(f"{f} {dd:.1f}" for dd, f, *_ in scored[:5]), flush=True)
    return res


# designs this classifier cannot tell apart at 12-25 px cap height count as one class
CLASS = {"Arial": "Arial/Helvetica", "Helvetica": "Arial/Helvetica", "Liberation Sans": "Arial/Helvetica",
         "Gill Sans": "Gill", "Gillius ADF": "Gill", "Cabin": "Gill"}


def by_bank(res):
    """Sum distances over a bank's samples. The best face's class (CLASS, else the face) is named when the best face
    of any other class is at least 1.3x further away; otherwise the call is a guess."""
    banks = {}
    for r in res:
        tot = banks.setdefault(r["bank"], {})
        for x in r["ranking"]:
            tot.setdefault(x["face"], []).append(x["d"])
    out = {}
    for b, tot in banks.items():
        full = sorted((sum(v), f) for f, v in tot.items())
        best = full[0]
        cls = CLASS.get(best[1], best[1])
        other = next(t for t in full if CLASS.get(t[1], t[1]) != cls)
        m = other[0] / max(best[0], 1e-6)
        out[b] = {"face": best[1], "class": cls, "d": round(best[0], 1), "runner_up": other[1], "d2": round(other[0], 1),
                  "margin": round(m, 2), "call": "identified" if m >= 1.3 else "guess",
                  "top5": [(f, round(d, 1)) for d, f in full[:5]]}
    return out


if __name__ == "__main__":
    args = sys.argv[1:]
    for flag, name in (("--corpus", "CORPUS"), ("--wave2g", "WAVE2G")):
        if flag in args:
            i = args.index(flag)
            globals()[name] = Path(args[i + 1])
            del args[i:i + 2]
    out = Path(args[0])
    res = json.loads((out / "type.json").read_text())["samples"] if "--rescore" in args else run(out)
    summary = by_bank(res)
    (out / "type.json").write_text(json.dumps({"samples": res, "banks": summary}, indent=1))
    for b, s in summary.items():
        print(f"{b:15} {s['class']:16} ({s['face']}) d {s['d']:5.1f}  other class {s['runner_up']:16} d {s['d2']:5.1f}"
              f"  x{s['margin']:.2f}  {s['call']}")


# --- advance widths straight from a font file (for render_pptx's width tables) ----------------------------------

def sfnt_metrics(path):
    """ASCII 32..126 advance widths (1/1000 em, rounded) and vertical metrics of a TrueType/OpenType file. Variable
    fonts give their default instance."""
    data = Path(path).read_bytes()
    n, = struct.unpack_from(">H", data, 4)
    tables = {data[12 + 16 * i:16 + 16 * i].decode("latin-1"): struct.unpack_from(">II", data, 20 + 16 * i)
              for i in range(n)}
    off = lambda t: tables[t][0]
    upm, = struct.unpack_from(">H", data, off("head") + 18)
    asc, desc, gap = struct.unpack_from(">hhh", data, off("hhea") + 4)
    nhm, = struct.unpack_from(">H", data, off("hhea") + 34)
    adv = [struct.unpack_from(">H", data, off("hmtx") + 4 * i)[0] for i in range(nhm)]
    o2 = off("OS/2")
    win_a, win_d = struct.unpack_from(">HH", data, o2 + 74)
    ver, = struct.unpack_from(">H", data, o2)
    cap = struct.unpack_from(">h", data, o2 + 88)[0] if ver >= 2 else None
    xh = struct.unpack_from(">h", data, o2 + 86)[0] if ver >= 2 else None
    # cmap: a format 4 (BMP) subtable
    c = off("cmap")
    nsub, = struct.unpack_from(">H", data, c + 2)
    glyph = {}
    for i in range(nsub):
        pid, eid, so = struct.unpack_from(">HHI", data, c + 4 + 8 * i)
        if struct.unpack_from(">H", data, c + so)[0] == 4 and (pid, eid) in ((3, 1), (0, 3), (0, 4)):
            s = c + so
            segx2, = struct.unpack_from(">H", data, s + 6)
            seg = segx2 // 2
            ends = struct.unpack_from(f">{seg}H", data, s + 14)
            starts = struct.unpack_from(f">{seg}H", data, s + 16 + segx2)
            deltas = struct.unpack_from(f">{seg}h", data, s + 16 + 2 * segx2)
            ro_at = s + 16 + 3 * segx2
            ros = struct.unpack_from(f">{seg}H", data, ro_at)
            for ch in range(32, 127):
                for k in range(seg):
                    if starts[k] <= ch <= ends[k]:
                        if ros[k] == 0:
                            glyph[ch] = (ch + deltas[k]) & 0xFFFF
                        else:
                            a = ro_at + 2 * k + ros[k] + 2 * (ch - starts[k])
                            g, = struct.unpack_from(">H", data, a)
                            glyph[ch] = (g + deltas[k]) & 0xFFFF if g else 0
                        break
            break
    w = lambda g: adv[min(g, nhm - 1)]
    return {"widths": [round(w(glyph.get(ch, 0)) * 1000 / upm) for ch in range(32, 127)],
            "hhea": [round(v * 1000 / upm) for v in (asc, desc, gap)], "win": [round(v * 1000 / upm) for v in (win_a, win_d)],
            "cap": round(cap * 1000 / upm) if cap else None, "x": round(xh * 1000 / upm) if xh else None}


# --- vertical metrics as LibreOffice draws them ----------------------------------------------------------------

def vertical(fonts, out: Path):
    """Per face: cap top below the text box top and line pitch, in em, at 100% spacing and at exactly LINE.
    Two lines of "HH" at 40 pt in a box at a known y on a 1600 px wide 16:9 slide."""
    out.mkdir(parents=True, exist_ok=True)
    slides = []
    y0, pt = 1000000, 40
    for f in fonts:
        for exact in (False, True):
            rp.__dict__["_EXACT"] = exact
            s = rp._Slide(rp.H)
            paras = [rp._p([rp._run("HH", pt).replace('typeface="Arial"', f'typeface="{f}"')], pt=pt) for _ in (0, 1)]
            rp.shape(s, "t", 1000000, y0, 3000000, 3000000, paras=paras)
            slides.append(rp.slide_xml(s))
    rp.__dict__["_EXACT"] = False
    pptx = out / "vert.pptx"
    rp.write_package(slides, {}, rp.H, pptx)
    pngs = rp.to_png(pptx, out, width=1600)
    px_per_em = pt * rp.PT / rp.W * 1600
    top_px = y0 / rp.W * 1600
    res = {}
    for k, f in enumerate(fonts):
        row = {}
        for j, exact in enumerate((False, True)):
            img = load(pngs[2 * k + j])
            ink = [sum(1 for v in r[:800] if v < 128) for r in img]
            runs, y = [], 0
            while y < len(ink):
                if ink[y]:
                    e = y
                    while e < len(ink) and ink[e]:
                        e += 1
                    runs.append((y, e))
                    y = e
                else:
                    y += 1
            (a, b), (c, _) = runs[0], runs[1]
            row["exact" if exact else "natural"] = {"asc": round((a - top_px) / px_per_em, 3),
                                                    "line": round((c - a) / px_per_em, 3)}
        res[f] = row
    return res
