"""Local PDF preflight. Never put extracted text, filenames or tool messages in issues."""
import io
import math
import re
import subprocess
import unicodedata
import xml.etree.ElementTree as ET
from collections import Counter
from itertools import groupby
from pathlib import Path


def _run(tool, *args):
    return subprocess.run([tool, *args], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                          check=True, timeout=30).stdout


def _family(name):
    name = re.sub(r"^[A-Z]{6}\+", "", name)
    name = re.sub(r"-(?:Bd|BdIt|It|Lt|Md|Rg)$", "", name)
    name = re.sub(r"[^a-z0-9]", "", name.lower())
    name = re.sub(r"(?:ps)?(?:regular|bold|medium|light|semibold|italic|oblique|mt)+$", "", name)
    # Work Sans variable instances use PostScript names such as WorkSansRoman-Bold.
    return "worksans" if name == "worksansroman" else name


def _boxes(page):
    boxes = set()
    for i, word in enumerate(page.iterfind(".//{*}word")):
        if i >= 4096:
            return None
        if not (word.text or "").strip():
            continue
        x, y, r, b = (float(word.attrib[k]) for k in ("xMin", "yMin", "xMax", "yMax"))
        if not all(map(math.isfinite, (x, y, r, b))) or x >= r or y >= b:
            raise ValueError
        boxes.add((x, y, r, b, word.text))
    return boxes


def _collisions(boxes):
    # A shadow or double print can produce many overlaps. Escalate only if
    # one word intersects two other distinct labels, as in crowded chart ticks.
    active = []
    neighbor = {}
    severe = False
    count = partial = 0
    budget = 500_000
    for box in sorted(boxes, key=lambda b: (b[1], b[0], b[2:])):
        x, y, right, bottom, text = box
        active = [b for b in active if b[3] > y]
        budget -= len(active)
        if budget < 0:
            return count, partial, severe, False
        for other in active:
            left, top, end, base, token = other
            if min(right, end) - max(x, left) < .4 * min(right - x, end - left):
                continue
            height = min(bottom - y, base - top)
            overlap = min(bottom, base) - y
            if overlap >= .65 * height:
                count += 1
                if token != text:
                    if neighbor.setdefault(box, token) != token or neighbor.setdefault(other, text) != text:
                        severe = True
            elif overlap >= .5 * height:
                # Superscripts and invisible text also touch. Never build a cluster from these.
                partial += 1
        active.append(box)
    return count, partial, severe, True


def _blank_pages(path, count):
    # Limit each batch to 8 MiB of raw grayscale samples. Poppler concatenates
    # binary PGM images with no separator, so consume exactly width * height.
    for first in range(1, count + 1, 128):
        last = min(first + 127, count)
        try:
            stream = io.BytesIO(_run("pdftoppm", "-cropbox", "-gray", "-scale-to", "256",
                                     "-f", str(first), "-l", str(last), path))
            batch = []
            for _ in range(first, last + 1):
                if stream.readline() != b"P5\n":
                    raise ValueError
                w, h = map(int, stream.readline().split())
                if not (0 < w <= 256 and 0 < h <= 256) or stream.readline() != b"255\n":
                    raise ValueError
                pixels = stream.read(w * h)
                if len(pixels) != w * h:
                    raise ValueError
                batch.append(pixels.count(pixels[:1]) == len(pixels))
            if stream.read(1):
                raise ValueError
        except (OSError, subprocess.SubprocessError, ValueError):
            batch = [None] * (last - first + 1)
        yield from batch


def _tokens(text):
    text = unicodedata.normalize("NFKC", text).casefold().replace("−", "-").replace("\u00ad", "")
    return Counter(re.findall(r"[-+]?\d+(?:[.,]\d+)*[%‰]?|[^\W\d_]+|[$€£¥]", text))


def _tracked_words(boxes, tracking, lost):
    """Poppler can split a letter-spaced title. Require the original word and spacing on one line."""
    requested = {}
    for word, gap in tracking:
        if word.lower() in lost:
            requested.setdefault(word, []).append(gap)
    if not requested:
        return

    def line(box):
        x, y, right, bottom, text = box
        if len(text) == 1 and "A" <= text <= "Z":
            return y, bottom

    for key, group in groupby(sorted(boxes, key=lambda b: (b[1], b[0])), line):
        if key is None:
            continue
        run = list(group)
        word = "".join(b[4] for b in run)
        for gap in requested.get(word, ()):
            if all(abs(b[0] - a[2] - gap) <= .25 for a, b in zip(run, run[1:])):
                requested[word].remove(gap)
                yield word.lower()
                break


def check_render(pdf: Path, *, pages: int | None = None, fonts: tuple[str, ...] = (),
                 slide_text: tuple[str, ...] = (), inferred: tuple[str, ...] = (), tracking=(),
                 point_labels=()) -> dict:
    """Check native word geometry and requested PDF font families, not visual fidelity."""
    issues = []
    result = {"pages": None, "issues": issues}

    def flag(page, code, severity="error", **details):
        issues.append(dict(page=page, code=code, severity=severity, **details))

    path = str(pdf.absolute())
    try:
        raw = _run("pdftotext", "-cropbox", "-bbox", path, "-")
        # Poppler can write XML-forbidden C0 bytes from a PDF's text layer.
        raw, controls = re.subn(rb"[\x00-\x08\x0b\x0c\x0e-\x1f]", b" ", raw)
        doc = ET.fromstring(raw)
        if controls:
            flag(None, "text_controls", "review", count=controls)
        found = doc.findall(".//{*}page")
        if not found:
            raise ValueError
    except (OSError, subprocess.SubprocessError, ET.ParseError, ValueError):
        flag(None, "text_check_unavailable", "review")
        return result

    result["pages"] = len(found)
    if pages is not None and len(found) != pages:
        flag(None, "page_count", expected=pages, actual=len(found))
    for n, (page, blank) in enumerate(zip(found, _blank_pages(path, len(found)), strict=True), 1):
        if blank is None:
            flag(n, "blank_check_unavailable", "review")
        elif blank:
            flag(n, "blank_page")
        try:
            w, h = float(page.attrib["width"]), float(page.attrib["height"])
            if not all(math.isfinite(v) and v > 0 for v in (w, h)):
                raise ValueError
            boxes = _boxes(page)
        except (ValueError, KeyError):
            flag(n, "geometry_unavailable", "review")
            continue
        if boxes is None:
            flag(n, "geometry_limit", "review")
            continue
        if not boxes:
            if blank is False:
                flag(n, "no_native_text", "review")
            continue
        if n <= len(slide_text) or n <= len(point_labels):
            printed = " ".join(w.text or "" for w in page.iterfind(".//{*}word"))
            expected = _tokens(slide_text[n-1]) if n <= len(slide_text) else Counter()
            actual = _tokens(printed)
            if n <= len(tracking) and tracking[n-1]:
                for word in _tracked_words(boxes, tracking[n-1], expected - actual):
                    actual.subtract(word)
                    actual[word] += 1
            lost = expected - actual
            if lost:
                flag(n, "text_difference", "review", count=lost.total())
            if n <= len(point_labels) and point_labels[n-1]:
                # One occurrence cannot satisfy both an annotation and body copy.
                missing = _tokens(" ".join(point_labels[n-1])) - (actual - expected)
                if missing:
                    flag(n, "chart_label_difference", "review", count=missing.total())
        overflow = sum(x < -1 or y < -1 or r > w + 1 or b > h + 1 for x, y, r, b, _ in boxes)
        if overflow:
            # Some Poppler versions rotate word positions but retain the media dimensions.
            severity = "error"
            if w != h and all(x >= -1 and y >= -1 and r <= h + 1 and b <= w + 1
                              for x, y, r, b, _ in boxes):
                try:
                    info = _run("pdfinfo", "-f", str(n), "-l", str(n), path)
                    rotation = re.search(rb"rot:\s*(-?\d+)", info)
                    if not rotation or int(rotation[1]) % 180:
                        severity = "review"
                except (OSError, subprocess.SubprocessError, ValueError):
                    severity = "review"
            flag(n, "text_overflow", severity, count=overflow)
        collisions, partial, severe, complete = _collisions(boxes)
        if not complete:
            flag(n, "geometry_limit", "review")
        if collisions:
            flag(n, "text_overlap", "error" if severe else "review", count=collisions)
        elif partial:
            flag(n, "partial_text_overlap", "review", count=partial)
    if fonts or inferred:
        try:
            lines = _run("pdffonts", path).decode(errors="replace").splitlines()
            names = {_family(re.split(r"\s{2,}", line)[0]) for line in lines[2:] if line.strip()}
            if not names:
                raise ValueError
            for i, font in enumerate(fonts):
                if _family(font) not in names:
                    flag(None, "missing_font", index=i)
            missing = {_family(f) for f in inferred} - names - {_family(f) for f in fonts}
            if missing:
                flag(None, "substituted_font", "review", count=len(missing))
        except (OSError, subprocess.SubprocessError, ValueError):
            flag(None, "font_check_unavailable", "review")
    return result
