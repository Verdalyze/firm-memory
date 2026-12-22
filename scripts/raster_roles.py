"""Open-reference revision retrieval. Only public SEC packets in a local research cache."""

import json
import os
import re
import subprocess
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path

from scripts.reference_book import prepare
from scripts.role_transfer import match, threshold

ROOT = Path("corpus/research/role-raster")
BOOKS = {
    "p": ("0001213900-26-114469/ea030984401ex99-c", ("2", "3")),
    "u": ("0001193125-26-362085/d75151dex9916c", ("xxiii", "xxv")),
}
# Later image position -> comparable earlier exhibit. Ignore dividers and boilerplate.
KEY = {
    "p": {
        4: None,
        **{n: n - 1 for n in [*range(5, 10), *range(11, 15), *range(16, 24)]},
        24: None,
        25: 23,
        **{n: n - 2 for n in range(27, 35)},
    },
    "u": {4: 4, 5: 5, 6: None, **{n: n for n in range(8, 13)}, **{n: n + 1 for n in range(14, 22)}},
}


def tokens(s):
    return set(re.findall(r"[a-z]+&[a-z]+|[a-z]{3,}", s.lower()))


def basis(words):
    return words & {"excluding", "relative", "operational", "valuation"}


def jaccard(a, b):
    return len(a & b) / (len(a | b) or 1)


def choose(pool, policy, floors):
    if policy == "basis":
        pool = {k: v for k, v in pool.items() if v[3]}
        policy = "both"
    title, body = [match([(k, v[i]) for k, v in pool.items()], floor) for i, floor in enumerate(floors)]
    if policy == "title":
        return title
    if policy == "body":
        return body
    if policy == "both":
        return title if title == body else None
    if policy == "filed":
        return match([(k, v[2]) for k, v in pool.items()], floors[1])
    raise ValueError(policy)


def ocr(pair):
    i, path = pair
    subprocess.run(
        ["tesseract", str(path), str(ROOT / str(i)), "--psm", "11", "tsv"],
        env={**os.environ, "OMP_THREAD_LIMIT": "1"},
        check=True,
        stderr=subprocess.DEVNULL,
    )


def load():
    ROOT.mkdir(exist_ok=True, parents=True)
    paths = []
    pages = {}
    for group, (base, suffixes) in BOOKS.items():
        for issue, suffix in enumerate(suffixes):
            folder = Path("corpus/edgar") / (base + suffix)
            packet = prepare(folder / "exhibit.htm", [1])
            (ROOT / f"{group}{issue}.json").write_text(json.dumps(packet))
            for p in packet["pages"]:
                path = folder / p["image"]
                if sha256(path.read_bytes()).hexdigest() != p["sha256"]:
                    raise ValueError(path)
                pages[group, issue, p["number"]] = p
                paths.append(path)
    manifest = ROOT / "ocr-map.json"
    hashes = [p["sha256"] for p in pages.values()]
    if not manifest.exists() or json.loads(manifest.read_text()) != hashes:
        with ThreadPoolExecutor(4) as pool:
            list(pool.map(ocr, enumerate(paths)))
        manifest.write_text(json.dumps(hashes))
    for i, p in enumerate(pages.values()):
        lines = [r.split("\t") for r in (ROOT / f"{i}.tsv").read_text().splitlines()[1:]]
        height = int(lines[0][9])
        words = [(int(r[7]) / height, int(r[9]) / height, r[-1]) for r in lines if r[0] == "5"]
        p["features"] = [
            tokens(" ".join(t for y, h, t in words if 0.04 < y < 0.14 and h > 0.016)),
            tokens(" ".join(t for y, h, t in words if 0.2 < y < 0.88)),
            tokens(p["text"]),
        ]
    return pages


def mutual(matrix, n, floors, omit=None, policy="both"):
    candidate = choose({j: s for j, s in matrix[n].items() if j != omit}, policy, floors)
    if candidate is None:
        return None
    reverse = choose({k: row[candidate] for k, row in matrix.items()}, policy, floors)
    return candidate if reverse == n else None


def run():
    rows = json.loads(Path("corpus/research/design-history/role-scores.json").read_text())
    cal = [v for r in rows if r["series"] == "fixed" for v in r["cases"]["absent"].values()]
    floors = [threshold([v[i] for v in cal]) for i in (0, 3)]
    pages = load()
    results = []
    dropout = []
    for group, key in KEY.items():
        matrix = {
            n: {
                j: [jaccard(a, b) for a, b in zip(query["features"], p["features"], strict=True)]
                + [basis(query["features"][0]) == basis(p["features"][0])]
                for (g, i, j), p in pages.items()
                if g == group and i == 0
            }
            for (series, issue, n), query in pages.items()
            if series == group and issue == 1
        }
        for policy in (
            "title",
            "body",
            "filed",
            "both",
            "mutual_both",
            "mutual_filed",
            "mutual_body",
            "mutual_title",
            "basis",
            "mutual_basis",
        ):
            good = wrong = absent = 0
            for n, target in key.items():
                if policy.startswith("mutual_"):
                    channel = policy.removeprefix("mutual_")
                    pick = mutual(matrix, n, floors, policy=channel)
                    miss = mutual(matrix, n, floors, omit=target, policy=channel)
                else:
                    pick = choose(matrix[n], policy, floors)
                    miss = choose({j: v for j, v in matrix[n].items() if j != target}, policy, floors)
                if policy.startswith("mutual_"):
                    vulnerable = [
                        k
                        for k in matrix
                        if k != n
                        and mutual(
                            {q: v for q, v in matrix.items() if q != k},
                            n,
                            floors,
                            omit=target,
                            policy=channel,
                        )
                        is not None
                    ]
                    dropout.append([group, policy, n, miss, vulnerable])
                good += pick is not None and pick == target
                wrong += pick is not None and pick != target
                absent += miss is not None
                results.append([group, policy, n, target, pick, miss])
            print(group, policy, len(key), good, wrong, absent)
    (ROOT / "dropout.json").write_text(json.dumps(dropout))
    (ROOT / "results.json").write_text(json.dumps(results))


if __name__ == "__main__":
    run()
