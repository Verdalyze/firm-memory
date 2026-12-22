"""Local two-revision stress test. Supply reviewed exhibit 7 data and assets."""

import json
import posixpath
import subprocess
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET
from zipfile import ZipFile

from firm_memory import marks
from scripts.r07_readback import words
from scripts.signed_peer_grid import render

# Exhibit 9, image 057. Input in company order, check independently in display order.
NEW = [
    [-1.6, 3.7, 15.5, 6.0, 3.2],
    [2.8, 4.7, 10.4, 9.6, 4.5],
    [29.7, 21.7, 42.1, 45.4, 28.6],
    [5.2, 4.2, 4.6, 17.2, 2.8],
]
KEY = [
    "(1.6%) 3.7% 15.5% 6.0% 3.2%",
    "2.8% 4.7% 10.4% 9.6% 4.5%",
    "29.7% 21.7% 45.4% 42.1% 28.6%",
    "5.2% 4.2% 17.2% 4.6% 2.8%",
]
SOURCE = (
    "Source: Moelis, Penske exhibit 9, p. 56. PAG management approved PTS projections on 10/10/2026. "
    "S&P Capital IQ as of 10/09/2026, company filings and materials, Thomson Reuters consensus estimates."
)
NOTE = (
    "Moelis used PTS projections received on 08/14/2026. Moelis did not receive revised 2026E gross revenue."
)


def variants(original):
    current = deepcopy(original)
    current.pop("status", None)
    current["source"] = SOURCE + " " + NOTE
    for panel, row in zip(current["panels"], NEW, strict=True):
        panel["values"] = dict(zip(("pts", "ryder", "herc", "united", "uhaul"), row, strict=True))
    yield "intact", current
    for i, panel in enumerate(original["panels"]):
        for key, value in panel["values"].items():
            if current["panels"][i]["values"][key] != value:
                stale = deepcopy(current)
                stale["panels"][i]["values"][key] = value
                yield f"stale-{i}-{key}", stale
    yield "missing-note", dict(current, source=SOURCE)
    yield "old-date", dict(current, source=current["source"].replace("10/09/2026", "08/21/2026"))
    yield "draft", dict(current, status=original["status"])
    swap = deepcopy(current)
    group = swap["panels"][2]["order"][2]
    group[:2] = group[1::-1]
    yield "swap", swap
    artwork = deepcopy(current)
    for a, b in [("herc", "united"), ("united", "herc")]:
        artwork["companies"][a]["asset_id"] = b
    yield "wrong-art", artwork
    yield "earlier", original


def check(tokens):
    panels = [[] for _ in KEY]
    content = []
    for x, y, t in tokens:
        content.append(t)
        if "%" in t:
            panels[int(x > 0.5) + 2 * int(y > 0.54)].append((x, t))
    flags = []
    for i, (panel, expected) in enumerate(zip(panels, KEY, strict=True)):
        if " ".join(t for x, t in sorted(panel)) != expected:
            flags.append(f"panel-{i}")
    body = " ".join(content)
    if "10/09/2026" not in body or "10/10/2026" not in body:
        flags.append("date")
    if NOTE not in body:
        flags.append("note")
    if "preliminary" in body.lower():
        flags.append("draft")
    return flags


def check_art(path, assets):
    """Compare picture bytes at each slide location, independent of shape names."""
    expected = ["ryder", "herc", "united", "uhaul"] * 2 + ["ryder", "united", "herc", "uhaul"] * 2
    ids = {marks.resolve(assets, key): key for key in set(expected)}
    found = []
    with ZipFile(path) as z:
        height = int(ET.fromstring(z.read("ppt/presentation.xml")).find("{*}sldSz").get("cy"))
        paths = {
            r.get("Id"): posixpath.normpath(posixpath.join("ppt/slides", r.get("Target")))
            for r in ET.fromstring(z.read("ppt/slides/_rels/slide1.xml.rels"))
        }
        for pic in ET.fromstring(z.read("ppt/slides/slide1.xml")).findall(".//{*}pic"):
            ref = pic.find(".//{*}blip").get(
                "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}embed"
            )
            offset = pic.find(".//{*}off")
            found.append(
                (int(offset.get("y")) > height * 0.6, int(offset.get("x")), ids.get(z.read(paths[ref]), "?"))
            )
    return [] if [key for _, _, key in sorted(found)] == expected else ["art"]


def run(folder, output):
    original = json.loads((folder / "psecond.json").read_text())
    out = folder / output
    out.mkdir(exist_ok=False)
    for name, spec in variants(original):
        with (out / f"{name}.pptx").open("xb") as fp:
            render(spec, folder / "plogos", fp)
    with TemporaryDirectory() as profile:
        subprocess.run(
            [
                "soffice",
                "-env:UserInstallation=" + Path(profile).as_uri(),
                "--headless",
                "--convert-to",
                "pdf",
                "--outdir",
                str(out),
                *sorted(out.glob("*.pptx")),
            ],
            check=True,
        )
    for path in sorted(out.glob("*.pptx")):
        print(path.stem, check(words(path, 1, 0)), check_art(path, folder / "plogos"))


if __name__ == "__main__":
    import sys

    run(Path(sys.argv[1]), sys.argv[2])
