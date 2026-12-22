"""Native Office readers. .pptx here (slides, runs, shapes, tables, charts, notes, comments, core props);
.docx and .xlsx in word.py and excel.py, returned in the same deck shape by read_office."""
import posixpath
import re
import xml.etree.ElementTree as ET
import zipfile

A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
P = "{http://schemas.openxmlformats.org/presentationml/2006/main}"
R = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
C = "{http://schemas.openxmlformats.org/drawingml/2006/chart}"
P188 = "{http://schemas.microsoft.com/office/powerpoint/2018/8/main}"
PR = "{http://schemas.openxmlformats.org/package/2006/relationships}"
CORE = {"cp": "http://schemas.openxmlformats.org/package/2006/metadata/core-properties",
        "dc": "http://purl.org/dc/elements/1.1/", "dcterms": "http://purl.org/dc/terms/"}


MAX_MEMBER = 50 * 1024 * 1024  # zip-bomb guard per member
_EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")


def who(v):
    """A person field as written, unless it holds an email address: account emails never leave the readers."""
    return None if v and _EMAIL.search(v) else v


class _Zip:
    def __init__(self, z):
        self.z = z

    def xml(self, name):
        if self.z.getinfo(name).file_size > MAX_MEMBER:
            raise ValueError(f"member too large: {name}")
        return ET.fromstring(self.z.read(name))

    def opt(self, name):
        try:
            return self.xml(name) if name in self.z.namelist() else None
        except ET.ParseError:
            return None

    def rels(self, part):
        """{rId: (type tail, resolved target path)} for a part; empty if it has no rels."""
        d, b = posixpath.split(part)
        root = self.opt(posixpath.join(d, "_rels", b + ".rels"))
        out = {}
        for r in root if root is not None else []:
            t = r.get("Target", "")
            tgt = t.lstrip("/") if t.startswith("/") else posixpath.normpath(posixpath.join(d, t))
            out[r.get("Id")] = (r.get("Type", "").rsplit("/", 1)[-1], tgt)
        return out


def _run(r, defaults=None):
    size = bold = color = font = None
    for pr in (defaults, r.find(A + "rPr")):
        if pr is None:
            continue
        if pr.get("sz"):
            size = int(pr.get("sz")) / 100
        if pr.get("b") is not None:
            bold = pr.get("b") in ("1", "true")
        clr = pr.find(f"{A}solidFill/{A}srgbClr")
        if clr is None:
            clr = pr.find(f"{A}solidFill/{A}schemeClr")
        if any(pr.find(A + fill) is not None for fill in
               ("solidFill", "noFill", "gradFill", "pattFill", "blipFill", "grpFill")):
            color = clr.get("val") if clr is not None else None
        lat = pr.find(A + "latin")
        if lat is not None:
            font = lat.get("typeface")
    return {"text": r.findtext(A + "t") or "", "size": size, "bold": bold, "color": color, "font": font}


def _frame_kind(gf):
    uri = gf.find(f"{A}graphic/{A}graphicData")
    uri = uri.get("uri", "") if uri is not None else ""
    return "table" if uri.endswith("/table") else "chart" if uri.endswith("/chart") else "other"


def _geom(el):
    off = el.find(f".//{A}off")
    ext = el.find(f".//{A}ext")
    g = lambda e, k: int(e.get(k)) if e is not None and e.get(k) else 0
    return {"x": g(off, "x"), "y": g(off, "y"), "w": g(ext, "cx"), "h": g(ext, "cy")}


def _paras(el):
    return ["".join(t.text or "" for t in p.iter(A + "t")) for p in el.iter(A + "p")]


def _slide(zf, index, part):
    root = zf.xml(part)
    rels = zf.rels(part)
    tree = root.find(f"{P}cSld/{P}spTree")
    s = {"index": index, "title": "", "runs": [], "shapes": [], "tables": [], "charts": [], "notes": "", "text": ""}
    if root.get("show", "1").strip().lower() in ("0", "false", "off"):
        s["hidden"] = True
    lines = []
    def visit(el):
        nonlocal lines
        tag = el.tag.removeprefix(P)
        if tag not in ("sp", "graphicFrame", "pic", "grpSp"):
            return
        nv = el.find(f".//{P}cNvPr")
        kind = {"sp": "text", "pic": "picture", "grpSp": "group"}.get(tag) or _frame_kind(el)
        sh = {"kind": kind, "name": nv.get("name", "") if nv is not None else "",
              "id": nv.get("id", "") if nv is not None else ""}
        sh.update(_geom(el))
        if tag == "sp":
            body = el.find(P + "txBody")
            runs = []
            for paragraph in el.iter(A + "p"):
                defaults = paragraph.find(f"{A}pPr/{A}defRPr")
                runs.extend(_run(r, defaults) for r in paragraph.iter(A + "r"))
            s["runs"] += runs
            text = _paras(body) if body is not None else []
            lines += [t for t in text if t]
            ph = el.find(f"{P}nvSpPr/{P}nvPr/{P}ph")
            if ph is not None and ph.get("type") in ("title", "ctrTitle"):
                s["title"] = "".join(r["text"] for r in runs)
            elif not runs:
                sh["kind"] = "other"
        elif kind == "table":
            rows = [[" ".join(t for t in _paras(tc) if t) for tc in tr.findall(A + "tc")]
                    for tr in el.iter(A + "tr")]
            s["tables"].append(rows)
            lines += [c for r in rows for c in r if c]
        elif kind == "chart":
            ch = el.find(f".//{C}chart")
            target = rels.get(ch.get(R + "id") if ch is not None else None)
            croot = zf.opt(target[1]) if target else None
            area = croot.find(f".//{C}plotArea") if croot is not None else None
            name = next((c.tag.removeprefix(C) for c in area if c.tag.endswith("Chart")), None) if area is not None else None
            if name:
                s["charts"].append(name)
        s["shapes"].append(sh)
        if tag == "grpSp":
            for child in el:
                visit(child)

    for el in tree if tree is not None else []:
        visit(el)
    for kind, tgt in rels.values():
        if kind == "notesSlide":
            n = zf.opt(tgt)
            s["notes"] = "\n".join(t for t in _paras(n) if t) if n is not None else ""
    s["text"] = "\n".join(lines)
    return s, rels


def _comments(zf, slide_no, rels, authors, modern):
    out = []
    for kind, tgt in rels.values():
        if kind != "comments":
            continue
        root = zf.opt(tgt)
        for cm in root if root is not None else []:
            if cm.tag == P + "cm":  # legacy
                name, ini = authors.get(cm.get("authorId"), ("", None))
                out.append({"slide": slide_no, "author": name, "initials": ini, "date": cm.get("dt"),
                            "text": cm.findtext(P + "text") or ""})
            elif cm.tag == P188 + "cm":  # modern: threaded replies carry the reason or the sign-off, so keep them
                for node, parent in [(cm, None)] + [(r, cm.get("id")) for r in cm.iterfind(f"{P188}replyLst/{P188}reply")]:
                    name, ini = modern.get(node.get("authorId"), ("", None))
                    body = node.find(P188 + "txBody")
                    out.append({"slide": slide_no, "author": name, "initials": ini, "date": node.get("created"),
                                "text": "\n".join(_paras(body)) if body is not None else "",
                                "reply_to": parent, "status": node.get("status")})
    return out


def read_pptx(path):
    try:
        with zipfile.ZipFile(path) as z:
            return _read(_Zip(z), str(path))
    except (zipfile.BadZipFile, zipfile.LargeZipFile, KeyError, ET.ParseError, OSError,
            NotImplementedError, RuntimeError, EOFError) as e:
        raise ValueError(f"not a readable .pptx: {path}: {e}") from e


def _read(zf, path):
    pres = zf.xml("ppt/presentation.xml")
    prels = zf.rels("ppt/presentation.xml")
    auth = zf.opt("ppt/commentAuthors.xml")
    authors = {a.get("id"): (who(a.get("name")) or "", who(a.get("initials")) or None) for a in auth} if auth is not None else {}
    mauth = zf.opt("ppt/authors.xml")
    modern = ({a.get("id"): (who(a.get("name")) or "", who(a.get("initials")) or None) for a in mauth}
              if mauth is not None else {})
    slides, comments = [], []
    for i, sid in enumerate(pres.findall(f"{P}sldIdLst/{P}sldId"), 1):
        s, rels = _slide(zf, i, prels[sid.get(R + "id")][1])
        slides.append(s)
        comments += _comments(zf, i, rels, authors, modern)
    props = _props(zf)
    return {"path": path, "kind": "pptx", "props": props, "slides": slides, "comments": comments}


def _props(zf):
    core = zf.opt("docProps/core.xml")
    g = lambda q: (core.findtext(q, namespaces=CORE) or None) if core is not None else None
    rev = g("cp:revision")
    return {"creator": who(g("dc:creator")), "last_modified_by": who(g("cp:lastModifiedBy")),
            "modified": g("dcterms:modified"), "revision": int(rev) if rev and rev.isdigit() else None}


SUFFIXES = (".pptx", ".docx", ".xlsx")


def read_office(path):
    """Any supported Office file in the deck shape; .docx adds "revisions" (tracked changes)."""
    from . import excel, word
    kind = str(path).lower().rsplit(".", 1)[-1]
    if kind == "pptx":
        return read_pptx(path)
    if kind not in ("docx", "xlsx"):
        raise ValueError(f"unsupported file type: {path}")
    try:
        with zipfile.ZipFile(path) as z:
            zf = _Zip(z)
            if kind == "docx":
                slides, comments, revisions = word.read(zf, str(path))
                extra = {"revisions": revisions}
            else:
                slides, comments = excel.read(zf, str(path))
                extra = {}
            return {"path": str(path), "kind": kind, "props": _props(zf), "slides": slides, "comments": comments, **extra}
    except (zipfile.BadZipFile, zipfile.LargeZipFile, KeyError, ET.ParseError, OSError, AttributeError,
            NotImplementedError, RuntimeError, EOFError) as e:
        raise ValueError(f"not a readable .{kind}: {path}: {e}") from e
