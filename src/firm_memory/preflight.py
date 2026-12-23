"""Read-only, local delivery checks. Reports contain counts and digests, never source text."""
import hashlib
import re
from pathlib import Path
from zipfile import ZipFile

from .chart_integrity import _Package, _UNREADABLE, _audit_charts, visible_slides
from .office import A, P
from .render_check import check_render


def _bodies(tree):
    for item in tree:
        flags = item.find("./*/" + P + "cNvPr")
        if flags is not None and flags.get("hidden", "").lower() in ("true", "1", "on"):
            continue
        if item.tag == P + "grpSp":
            yield from _bodies(item)
        elif item.tag == P + "sp":
            yield from item.findall(P + "txBody")
        elif item.tag == P + "graphicFrame":
            yield from item.iter(A + "tbl")


def _visible_text(pptx):
    slides, fonts, tracking = [], set(), []
    with ZipFile(pptx) as z:
        for _, _, tree in visible_slides(_Package(z, [256 * 1024 * 1024])):
            lines = []
            tracked = []
            for body in _bodies(tree):
                for para in body.iter(A + "p"):
                    lines.append("".join(t.text or "" for t in para.iter(A + "t")))
                    for run in para.findall(A + "r"):
                        props = run.find(A + "rPr")
                        word = run.findtext(A + "t") or ""
                        if props is not None and re.fullmatch("[A-Z]{4,48}", word):
                            spacing = props.get("spc", "")
                            if re.fullmatch(r"\d{1,6}", spacing) and int(spacing) >= 100:
                                tracked.append((word, int(spacing) / 100))
                        font = run.find(A + "rPr/" + A + "latin")
                        if font is not None and re.search("[A-Za-z]", word):
                            name = font.get("typeface", "").strip()
                            if name and not name.startswith("+"):
                                fonts.add(name)
            slides.append("\n".join(lines))
            tracking.append(tuple(tracked))
    return tuple(slides), tuple(sorted(fonts)), tuple(tracking)


def _digest(path, signature):
    try:
        if path.is_file():
            with path.open("rb") as f:
                if f.read(len(signature)) == signature:
                    f.seek(0)
                    return hashlib.file_digest(f, "sha256").hexdigest()
    except OSError:
        pass
    return None


def preflight(pdf: Path, pptx: Path | None = None, *, pages: int | None = None, fonts: tuple[str, ...] = ()) -> dict:
    """Run after export. A clear result applies only to the checks run on this file pair."""
    if pages is not None and pages < 1:
        raise ValueError("Expected page count must be positive")
    files = {"pdf": (Path(pdf), b"%PDF-")}
    if pptx is not None:
        files["pptx"] = (Path(pptx), b"PK")
    hashes = {k: _digest(*pair) for k, pair in files.items()}
    issues = [{"page": None, "code": f"invalid_{k}", "severity": "error"} for k in hashes if not hashes[k]]
    report = dict(schema=1, issues=issues, pages=None, visible_slides=None, charts=None, checked=None,
                  pdf_sha256=hashes["pdf"], pptx_sha256=hashes.get("pptx"))
    text = inferred = tracking = ()
    point_labels = []
    if hashes.get("pptx"):
        charts = _audit_charts(pptx, point_labels)
        report.update(charts=charts["charts"], checked=charts["checked"])
        issues.extend(charts["issues"])
        try:
            text, inferred, tracking = _visible_text(pptx)
            report["visible_slides"] = len(text)
            if not text or pages is not None and len(text) != pages:
                issues.append(dict(page=None, code="slide_count", severity="error", expected=pages, actual=len(text)))
            for n, words in enumerate(text, 1):
                if not words.strip():
                    issues.append(dict(page=n, code="no_slide_text", severity="review"))
        except _UNREADABLE:
            issues.append(dict(page=None, code="slide_text_unverified", severity="review"))
    report.update(required_fonts=len(fonts), inferred_fonts=len(inferred))
    if hashes["pdf"]:
        result = check_render(Path(pdf), pages=pages or len(text) or None, fonts=fonts,
                              slide_text=text, inferred=inferred, tracking=tracking, point_labels=point_labels)
        report["pages"] = result["pages"]
        issues.extend(result["issues"])
    if any(hashes[k] != _digest(*pair) for k, pair in files.items()):
        issues.append(dict(page=None, code="changed_input", severity="error"))
    report["status"] = "failed" if any(i["severity"] == "error" for i in issues) else "review" if issues else "clear"
    return report
