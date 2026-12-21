"""Build a local blind review from public R exhibits and the four saved H25-GPT blocks."""
import base64
import hashlib
import html
import io
import json
import random
import re
from pathlib import Path

ROOT = Path("corpus/bench/h25-chatgpt")
OUT = Path("corpus/research/judgepilot")


def cues(raw):
    body = re.sub(r"(?s)<(style|script).*?</\1>", " ", raw)
    text = " ".join(html.unescape(re.sub("<[^>]+>", " ", body)).split())
    supplied = re.search(r"\b(supplied|provided materials|provided summary|provided excerpt|provided information)\b", text, re.I)
    blanks = re.findall(r"\b(ND|N\.D\.?|not provided|not disclosed)\b", text, re.I)
    return bool(supplied), len(blanks) >= 3


def samples():
    folders = [ROOT / "bench/runs" / p.read_text().strip() for p in sorted(ROOT.glob("[0-3]-*/run.txt"))]
    assert len(folders) == 4
    groups = {}
    refs = {}
    for tid in Path("corpus/bench/set-r.txt").read_text().splitlines():
        task = json.loads(Path(f"corpus/bench/tasks/{tid}.json").read_text())
        groups.setdefault(task["accession"], []).append(folders[0] / (tid + ".jpg"))
        refs[tid] = ROOT / task["slide"]
    seen = set()
    for seed, pool, count in [(81, groups, 6), (82, {}, 4)]:
        if seed == 82:
            for folder in folders:
                flags = []
                for path in sorted(folder.glob("*.jpg")):
                    flags.append(cues(path.with_suffix(".html").read_text()))
                    if not any(flags[-1]) and path.stem not in seen:
                        pool.setdefault(path.stem[:20], []).append(path)
                print(folder.name, len(flags), sum(a for a,b in flags), sum(b for a,b in flags))
        rng = random.Random(seed)
        slides = [rng.choice(batch) for batch in pool.values()]
        rng.shuffle(slides)
        for i, path in enumerate(slides):
            seen.add(path.stem)
            yield (path if i < count else refs[path.stem]), ("G" if i < count else "F")


def build():
    from PIL import Image
    OUT.mkdir(parents=True, exist_ok=True)
    pages, key = [], {}
    for path, label in samples():
        with Image.open(path) as image:
            buf = io.BytesIO()
            image.convert("RGB").resize((1152, round(image.height*1152/image.width))).save(buf, "PNG")
        data = buf.getvalue()
        token = hashlib.sha256(data).hexdigest()[:12]
        key[token] = [label, path.name]
        pages.append([token, base64.b64encode(data).decode()])
    assert len(key) == 21
    random.SystemRandom().shuffle(pages)
    template = Path(__file__).with_name("research_review.html").read_text()
    (OUT / "Review.html").write_text(template.replace("/*ITEMS*/", json.dumps(pages)))
    (OUT / "answer-key.json").write_text(json.dumps(key, indent=2))


if __name__ == "__main__":
    build()
