"""Reverse every unique pair, reshuffle, and preserve an isolated scoring key."""
import json
import random
from pathlib import Path
from PIL import Image

base = Path("corpus/research/r05")
folder = base / "reverse"
folder.mkdir(exist_ok=True)
votes = [json.loads(s) for s in (base / "openai.jsonl").read_text().splitlines()]
indices = [v["index"] for v in votes if v["repeat_of"] is None]
random.Random(1219).shuffle(indices)
for i, idx in enumerate(indices):
    im = Image.open(base / f"{idx:02}.png")
    w = (im.width - 6)//2
    left = im.crop((0, 0, w, im.height))
    im.paste(im.crop((w+6, 0, im.width, im.height)), (0, 0))
    im.paste(left, (w+6, 0))
    im.save(folder / f"{i:02}.png")
(folder / "key.json").write_text(json.dumps(indices))
