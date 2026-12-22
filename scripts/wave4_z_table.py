"""Wave 4 Z: per-filing table micro-style (docs/research/protocols/Z-table-style.md).

    env -u VIRTUAL_ENV PYTHONPATH=src:scripts FONTCONFIG_FILE=/opt/homebrew/etc/fonts/fonts.conf \
      uv run python scripts/wave4_z_table.py dev            # development pages only
    ... agree                                               # attribute agreement on the 20 evaluation pages
    ... render before|after [KEY ...]                       # wave 4 Q's 20 pages, Q's after arm +- extracted fields
    ... compare                                             # layout distance before/after
    ... sheet [KEY ...]                                     # real | before | after
"""
import copy
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from statistics import median

from firm_memory import style_extract as se

CORPUS = Path("<workspace>/Firm_Memory_Verdalyze/corpus")
OUT = Path("<workspace>/firm-memory-wave4-z")
QOUT = Path("<workspace>/firm-memory-wave4-q")
LABELS = json.loads((Path(__file__).parent / "wave4_z_labels.json").read_text())
EXTRA = {
    "HL": "0001104659-26-120740/tm2628180d1_ex99-cii/tm2628180d1_ex99-ciiimg011",
    "CIBC": "0001213900-26-123393/ea031294901ex99-civ/ea031294901_ex99-c6img38",
    "BARC": "0001213900-26-114469/ea030984401ex99-c2/ea030984401_ex99-c2img13",
    "PJT": "0001193125-26-067535/d95008dex99cii/g95008ex99_c2p27g1",
    "LE": "0001104659-26-134396/tm2630555d2_ex16-cxxi/tm2630555d2_ex16-cxxiimg020",
    "JEF": "0001213900-26-123393/ea031294901ex99-cviii/ea031294901_ex99-c10img5",
}
DEV = ["0001104659-26-134396/tm2630555d2_ex16-cxix", "0001104659-26-120740/tm2628180d1_ex99-cvii",
       "0001104659-25-125664/tm2534188d1_ex99-cii", "0001193125-25-230454/d10665dex99c1",
       "0001213900-26-123393/ea031294901ex99-cvii", "0001193125-26-377697/d75849dex99cviii"]


def meta(jpg):
    try:
        d = json.loads(Path(jpg).with_suffix(".json").read_text())
    except (OSError, ValueError):
        return {}
    return d if isinstance(d, dict) else {}


def is_table(jpg):
    return "table" in str(meta(jpg).get("chart_types", "")).lower()


def norm_bank(b):
    return "".join(c for c in (b or "").lower() if c.isalpha())[:6]


def page_of(key):
    if key in EXTRA:
        return CORPUS / "edgar" / (EXTRA[key] + ".jpg")
    import wave4_q_teardown as q
    return q.real(key)


def fit_pages(target, n=6):
    """Up to n other table pages of the target's book, evenly spaced; other books of the accession and bank if
    fewer than 3. Never the target."""
    target = Path(target)
    own = sorted(p for p in target.parent.glob("*.jpg") if p != target and is_table(p))
    pool = own
    if len(own) < 3:
        bank = norm_bank(meta(target).get("bank"))
        pool = sorted(p for p in target.parent.parent.glob("*/*.jpg")
                      if p != target and is_table(p) and norm_bank(meta(p).get("bank")) == bank)
    return pool[::max(1, len(pool) // n)][:n]


def measured(jpg):
    """measure_table of one page, cached beside the outputs."""
    jpg = Path(jpg)
    cache = OUT / "measures" / (jpg.parent.name + "__" + jpg.stem + ".json")
    if cache.exists():
        return json.loads(cache.read_text())
    m = se.measure_table(jpg)
    cache.parent.mkdir(parents=True, exist_ok=True)
    cache.write_text(json.dumps(m))
    return m


def profile_for(target):
    fits = fit_pages(target)
    ms = [measured(p) for p in fits]
    return se.extract_table(ms, [meta(p).get("text") or "" for p in fits]), fits


KEYS = ["header_fill", "header_rule", "rows", "body_fill", "bold_rows", "italic_rows", "indent", "full_width"]
yn = lambda v: "yes" if v else "no"


def as_labels(lab):
    """Extractor labels in the hand-label vocabulary (A1..A8, N1, N2)."""
    out = [lab.get("header_fill"), lab.get("header_rule"), lab.get("rows")]
    out += [None if lab.get(k) is None else yn(lab[k]) for k in KEYS[3:]]
    out += [lab.get("negative"), lab.get("dollar")]
    return out


def dev():
    for d in DEV:
        pages = sorted(p for p in (CORPUS / "edgar" / d).glob("*.jpg") if is_table(p))
        pages = pages[::max(1, len(pages) // 6)][:6]
        with ProcessPoolExecutor(6) as ex:
            ms = list(ex.map(measured, pages))
        for p, m in zip(pages, ms):
            if not m.get("tables"):
                print(p.stem, "no table")
                continue
            mn = m["main"]
            print(p.stem, m["tables"], as_labels({**m}), "w", m["width"], "eff", mn["header_rule_eff"],
                  "fillc", mn["header_fill_color"], mn["body_fill_color"])
        prof = se.extract_table(ms, [meta(p).get("text") or "" for p in pages])
        print("PROFILE", d, json.dumps(prof["table"]), prof["numbers"], prof["confidence"], "\n")


if __name__ == "__main__":
    cmd, args = sys.argv[1], sys.argv[2:]
    if cmd == "dev":
        dev()
