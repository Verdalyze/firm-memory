"""Blind J replay. Only read pair assignments and original PNGs."""
import hashlib
import json
from pathlib import Path
from PIL import Image

base = Path("../firm-memory-wave2-j")
out = Path("corpus/research/r05")
pairs = Path("docs/research/wave2-j/pairs.json")
digest = hashlib.sha256(pairs.read_bytes())
assignments = {}
for i, pair in enumerate(json.loads(pairs.read_text())):
    key = f"{i:02}"
    assignments[key] = pair["id"]
    views = []
    for side in ["left", "right"]:
        path = base / (pair[side] + "-1.png")
        digest.update(path.read_bytes())
        page = Image.open(path).convert("RGB")
        page.thumbnail((800, 640))
        views.append(page)
    a, b = views
    assert a.size == b.size
    frame = Image.new("RGB", (2*a.width+6, a.height), "#888888")
    frame.paste(a)
    frame.paste(b, (a.width+6, 0))
    frame.save(out / (key + ".png"))
(out / "key.json").write_text(json.dumps(assignments))
print(digest.hexdigest(), len(assignments))
