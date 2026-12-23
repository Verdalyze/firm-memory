"""AN protocol (docs/research/protocols/AN-evidence-annotation.md): draw 6 position-stratified internal pages per book
and count each page's words in the filer's hidden text layer. Usage: python scripts/an_sample.py EDGAR_DIR OUT_DIR"""
import csv
import hashlib
import html
import random
import re
import sys
from pathlib import Path

BOOKS = [  # split, adviser, accession, exhibit folder
    ("dev", "Goldman Sachs", "0001104659-26-043531", "tm2611660d2_ex99-cv"),
    ("dev", "Moelis", "0001140361-26-045394", "ny20083135x2_exc7"),
    ("dev", "Centerview", "0001104659-26-134396", "tm2630555d2_ex16-cxiv"),
    ("dev", "Rothschild & Co", "0001140361-26-014631", "ny20068726x2_excii"),
    ("dev", "Barclays", "0001213900-26-114469", "ea030984401ex99-c2"),
    ("dev", "Jefferies", "0001213900-26-123393", "ea031294901ex99-cviii"),
    ("held-out", "Houlihan Lokey", "0001104659-26-120740", "tm2628180d1_ex99-ciii"),
    ("held-out", "Morgan Stanley", "0001104659-26-120740", "tm2628180d1_ex99-cvii"),
    ("held-out", "PJT Partners", "0001193125-26-067535", "d95008dex99ciii"),
    ("held-out", "KBW", "0001140361-26-034886", "ny20080231x2_ex-c12"),
    ("held-out", "Perella Weinberg", "0001140361-26-039675", "ny20082659x2_ex99-c6"),
    ("held-out", "William Blair", "0001193125-26-377697", "d75849dex99cviii"),
]
STRATA = 6


def pages(exhibit: Path):
    """(image name, hidden text) per page, in document order: the text after each <img> up to the next one."""
    t = (exhibit / "exhibit.htm").read_text(errors="ignore")
    parts = re.split(r'<img[^>]+src="([^"]+)"', t, flags=re.I)
    return [(parts[i], re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", parts[i + 1]))).strip())
            for i in range(1, len(parts), 2)]


def strata(n_internal, k=STRATA):
    """Equal-width position strata over internal page indices 0..n_internal-1."""
    return [list(range(round(s * n_internal / k), round((s + 1) * n_internal / k))) for s in range(k)]


def main(edgar, out):
    rng = random.Random(20261223)
    out.mkdir(parents=True, exist_ok=True)
    rows = []
    for split, adviser, acc, ex in BOOKS:
        pg = pages(edgar / acc / ex)
        internal = pg[1:-1]
        for s, idx in enumerate(strata(len(internal))):
            i = rng.choice(idx)
            img, txt = internal[i]
            rows.append({"page_id": f"{ex}-p{i + 2}", "split": split, "adviser": adviser, "accession": acc, "exhibit": ex,
                         "page": i + 2, "pages": len(pg), "stratum": s + 1, "image": img, "tokens": len(txt.split())})
            (out / "text").mkdir(exist_ok=True)
            (out / "text" / f"{ex}-p{i + 2}.txt").write_text(txt)
    with open(out / "sample.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print(len(rows), "pages; sample.csv sha256", hashlib.sha256((out / "sample.csv").read_bytes()).hexdigest())


if __name__ == "__main__":
    assert strata(10) == [[0, 1], [2], [3, 4], [5, 6], [7], [8, 9]] and sum(map(len, strata(76))) == 76
    main(Path(sys.argv[1]), Path(sys.argv[2]))
