"""Offline cross-issuer EDGAR retrieval study. Requires Pillow and NumPy."""
import hashlib
import itertools
import json
import re
from collections import Counter
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path("corpus/edgar")
OUT = Path("corpus/research/visual-retrieval")
GROUPS = ("color", "ink", "edge")


def bank_name(label):
    label = (label or "").strip().lower()
    if label.startswith("keefe, bruyette & woods"):
        return "kbw"
    if label.startswith("kroll, llc"):
        return "kroll"
    if label.startswith("bank of america ("):
        return "bofa securities"
    if label == "guidecap partners, llc":
        return "guidecap partners"
    if label == "goldman sachs & morgan stanley" or any(x in label for x in (",", ";", "/", " and ", " + ")):
        return ""
    for name, variants in {
        "moelis": ["moelis & company llc", "moelis & company"],
        "centerview partners": ["center view partners", "centerview partners llc"],
        "kroll": ["duff & phelps", "duff & phelps (kroll)", "duff & phelps opinions practice of kroll", "kroll (duff & phelps)"],
        "cibc": ["cibc world markets inc.", "cibc capital markets"],
        "goldman sachs": ["goldman sachs & co."],
        "guidecap partners": ["guidecap"],
        "leerink partners": ["leerink"],
        "citi": ["citi (citigroup global markets inc.)"],
        "bofa securities": ["bank of america"],
        "ardea partners": ["ardea"],
        "j.p. morgan": ["j.p.morgan"],
        "macquarie": ["macquarie capital", "macquarie group limited", "macquarie group"],
    }.items():
        if label in variants:
            return name
    return label


def records():
    manifest = {r["accession"]: r for r in map(json.loads, (ROOT / "manifest.jsonl").read_text().splitlines())}
    seen = set()
    for f in sorted(ROOT.glob("*/*/*.json")):
        meta = json.loads(f.read_text())
        bank = bank_name(meta.get("bank"))
        p = f.with_suffix(".jpg")
        if not bank or not p.exists():
            continue
        digest = hashlib.sha256(p.read_bytes()).digest()
        if digest in seen:
            continue
        seen.add(digest)
        info = manifest[f.parent.parent.name]
        company = re.sub("[^a-z0-9]", "", info["company"].lower())
        kind = " ".join((meta.get("slide_type") or "").lower().split())
        yield dict(file=str(p), bank=bank, kind=kind, company=company, cik=info["cik"])


def blocks(array):
    return array.reshape(12, 12, 16, 12).mean((1, 3)).ravel()


def features(im):
    small = im.resize((192, 144), Image.Resampling.LANCZOS)
    rgb = np.asarray(small, dtype=np.int32) // 32
    hist = np.bincount((rgb @ [64, 8, 1]).ravel(), minlength=512)
    hist[-1] = 0  # discard the paper
    gray = np.asarray(small.convert("L"), dtype=float)
    edge = np.concatenate([blocks(abs(g)) for g in np.gradient(gray)])
    return np.sqrt(hist), blocks(255 - gray), edge


def distances(rows):
    full, crop, hashes = [], [], []
    for r in rows:
        with Image.open(r["file"]) as f:
            im = f.convert("RGB")
        w, h = im.size
        tiny = np.asarray(im.convert("L").resize((9, 8)))
        hashes.append((tiny[:, 1:] > tiny[:, :-1]).ravel())
        full.append(features(im))
        crop.append(features(im.crop((round(.05*w), round(.15*h), round(.95*w), round(.85*h)))))
    return np.array(hashes), full, crop


def scores(features):
    for x in map(np.array, zip(*features)):
        y = x / np.maximum(1e-9, np.linalg.norm(x, axis=1, keepdims=True))
        yield y @ y.T


def measure(rows, hashes, descriptors):
    bank, kind, company, cik = [np.array([r[k] for r in rows]) for k in ("bank", "kind", "company", "cik")]
    components = list(scores(descriptors))
    out = []
    for i, row in enumerate(rows):
        valid = (company != company[i]) & (cik != cik[i])
        valid &= np.count_nonzero(hashes != hashes[i], axis=1) > 2
        same = bank == bank[i]
        if not (valid & same).any():
            continue
        joint = same & (kind == kind[i]) & (kind != "")
        result = {"i": i, "majority": Counter(bank[valid]).most_common(1)[0][0] == bank[i]}
        for n in range(1, 4):
            for subset in itertools.combinations(range(3), n):
                values = sum(components[k][i] for k in subset)
                rank = np.argsort(-values, kind="stable")
                rank = rank[valid[rank]]
                key = "+".join(GROUPS[k] for k in subset)
                result[key] = same[rank[0]]
        result["top5"] = same[rank[:5]].any()
        result["ref"] = int(rank[0])
        if (valid & joint).any():
            result["joint1"] = joint[rank[0]]
            result["joint5"] = joint[rank[:5]].any()
            typed = rank[kind[rank] == kind[i]]
            pool = bank[valid & (kind == kind[i])]
            result["typed_majority"] = Counter(pool).most_common(1)[0][0] == bank[i]
            result["unique_bank"] = len(set(pool)) == 1
            result["typed1"] = same[typed[0]]
            result["typed5"] = same[typed[:5]].any()
            result["typed_ref"] = int(typed[0])
        out.append(result)
    return out


def summarize(rows, results, typed):
    selected = [r for r in results if not typed or "typed1" in r]
    names = np.array([rows[r["i"]]["company"] for r in selected])
    keys = ["joint1", "joint5", "typed1", "typed5", "typed_majority", "unique_bank"] if typed else [
        "majority", *GROUPS, "color+ink", "color+edge", "ink+edge", "+".join(GROUPS), "top5"]
    matrix = np.array([[r[k] for k in keys] for r in selected])
    means = np.array([matrix[names == n].mean(axis=0) for n in np.unique(names)])
    print(len(selected), "pages", len(means), "issuers", len(set(rows[r["i"]]["bank"] for r in selected)), "banks")
    print(dict(zip(keys, means.mean(axis=0).round(4).tolist())))
    diff = means[:, 2] - means[:, 0] if typed else means[:, 7] - means[:, 1:4][:, means[:, 1:4].mean(axis=0).argmax()]
    boot = np.random.default_rng(0).choice(diff, (5000, len(diff))).mean(axis=1)
    print("delta", round(float(diff.mean()), 4), np.quantile(boot, [.025, .975]).round(4))


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    rows = list(records())
    print(len(rows), Counter(r["bank"] for r in rows))
    hashes, full, crop = distances(rows)
    for name, descriptors in (("full", full), ("crop", crop)):
        print(name)
        results = measure(rows, hashes, descriptors)
        for typed in (False, True):
            summarize(rows, results, typed)
        print("Exploratory subset without covers, dividers, disclaimers or agendas")
        body = [r for r in results if rows[r["i"]]["kind"] not in {"cover", "section divider", "disclaimer", "agenda"}]
        summarize(rows, body, True)
        (OUT / (name + ".json")).write_text(json.dumps(dict(rows=rows, results=results), default=bool))
