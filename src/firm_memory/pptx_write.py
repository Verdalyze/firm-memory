"""Builds small valid .pptx packages in code (test fixtures and `firm-memory demo`; no real firm files)."""
import zipfile
from pathlib import Path
from xml.sax.saxutils import escape as esc

NS = ('xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
      'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" '
      'xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main"')
RT = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/"
REL_NS = "http://schemas.openxmlformats.org/package/2006/relationships"


def _rels(items):
    body = "".join(f'<Relationship Id="{i}" Type="{t}" Target="{g}"/>' for i, t, g in items)
    return f'<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="{REL_NS}">{body}</Relationships>'


def _run(item):
    d = {"text": item} if isinstance(item, str) else item
    attrs = ""
    if d.get("size"):
        attrs += f' sz="{int(d["size"] * 100)}"'
    if d.get("bold") is not None:
        attrs += f' b="{int(bool(d["bold"]))}"'
    fill = ""
    if d.get("color"):
        c = d["color"]
        tag = "srgbClr" if len(c) == 6 and all(x in "0123456789ABCDEFabcdef" for x in c) else "schemeClr"
        fill = f'<a:solidFill><a:{tag} val="{c}"/></a:solidFill>'
    font = f'<a:latin typeface="{d["font"]}"/>' if d.get("font") else ""
    return f'<a:p><a:r><a:rPr lang="en-US"{attrs}>{fill}{font}</a:rPr><a:t>{esc(d["text"])}</a:t></a:r></a:p>'


def _xfrm(tag, x, y, w, h):
    return f'<{tag}><a:off x="{x}" y="{y}"/><a:ext cx="{w}" cy="{h}"/></{tag}>'


def _sp(i, name, ph, paras, x=0, y=0, w=100, h=100):
    nv = f'<p:nvPr><p:ph type="{ph}"/></p:nvPr>' if ph else "<p:nvPr/>"
    return (f'<p:sp><p:nvSpPr><p:cNvPr id="{i}" name="{name}"/><p:cNvSpPr/>{nv}</p:nvSpPr>'
            f'<p:spPr>{_xfrm("a:xfrm", x, y, w, h)}</p:spPr><p:txBody><a:bodyPr/>{paras}</p:txBody></p:sp>')


def _grp(g, i=70):
    kids = "".join(_sp(i + 1 + n, f"{g['name']} body {n}", None, _run(b), 0, 0, 10, 10) for n, b in enumerate(g.get("body", [])))
    if g.get("group"):
        kids += _grp(g["group"], i + 20)
    return (f'<p:grpSp><p:nvGrpSpPr><p:cNvPr id="{i}" name="{g["name"]}"/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr>'
            f'<p:grpSpPr>{_xfrm("a:xfrm", 0, 0, 50, 50)}</p:grpSpPr>{kids}</p:grpSp>')


def _slide(s, has_chart):
    shapes = [_sp(2, "Title", "title", _run(s.get("title", "")), 0, 0, 900, 100)]
    for n, b in enumerate(s.get("body", [])):
        shapes.append(_sp(10 + n, f"Body {n}", None, _run(b), 0, 200 + n * 100, 900, 90))
    for n, sh in enumerate(s.get("shapes") or []):
        shapes.append(_sp(30 + n, sh["name"], None, "<a:p/>", sh["x"], sh["y"], sh["w"], sh["h"]))
    if s.get("group"):
        shapes.append(_grp(s["group"]))
    if s.get("table"):
        rows = "".join("<a:tr h=\"10\">" + "".join(
            f'<a:tc><a:txBody><a:bodyPr/>{_run(c)}</a:txBody></a:tc>' for c in r) + "</a:tr>" for r in s["table"])
        shapes.append(
            '<p:graphicFrame><p:nvGraphicFramePr><p:cNvPr id="50" name="Table"/><p:cNvGraphicFramePr/><p:nvPr/>'
            f'</p:nvGraphicFramePr>{_xfrm("p:xfrm", 0, 500, 800, 200)}<a:graphic><a:graphicData '
            f'uri="http://schemas.openxmlformats.org/drawingml/2006/table"><a:tbl><a:tblPr/>{rows}</a:tbl>'
            '</a:graphicData></a:graphic></p:graphicFrame>')
    if has_chart:
        shapes.append(
            '<p:graphicFrame><p:nvGraphicFramePr><p:cNvPr id="60" name="Chart"/><p:cNvGraphicFramePr/><p:nvPr/>'
            f'</p:nvGraphicFramePr>{_xfrm("p:xfrm", 0, 700, 800, 300)}<a:graphic><a:graphicData '
            'uri="http://schemas.openxmlformats.org/drawingml/2006/chart"><c:chart '
            'xmlns:c="http://schemas.openxmlformats.org/drawingml/2006/chart" r:id="rIdChart"/>'
            '</a:graphicData></a:graphic></p:graphicFrame>')
    return (f'<?xml version="1.0" encoding="UTF-8"?><p:sld {NS}><p:cSld><p:spTree><p:nvGrpSpPr>'
            '<p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr><p:grpSpPr/>'
            f'{"".join(shapes)}</p:spTree></p:cSld></p:sld>')


def make_pptx(path, slides, props=None, comments=None, modern_comments=False):
    path = Path(path)
    props = props or {}
    comments = comments or []
    files = {}
    ids, prels = [], []
    authors = {}
    for n, s in enumerate(slides, 1):
        rels = []
        if s.get("chart"):
            rels.append(("rIdChart", RT + "chart", f"../charts/chart{n}.xml"))
            files[f"ppt/charts/chart{n}.xml"] = (
                '<?xml version="1.0"?><c:chartSpace xmlns:c="http://schemas.openxmlformats.org/drawingml/2006/chart">'
                f'<c:chart><c:plotArea><c:layout/><c:{s["chart"]}/></c:plotArea></c:chart></c:chartSpace>')
        if s.get("notes"):
            rels.append(("rIdNotes", RT + "notesSlide", f"../notesSlides/notesSlide{n}.xml"))
            files[f"ppt/notesSlides/notesSlide{n}.xml"] = (
                f'<?xml version="1.0"?><p:notes {NS}><p:cSld><p:spTree>'
                + _sp(2, "Notes", "body", _run(s["notes"])) + "</p:spTree></p:cSld></p:notes>")
        mine = [c for c in comments if c["slide"] == n]
        if mine:
            if modern_comments:  # a comment may carry "status" and "replies": [{"author", "text", "date"}]
                node = lambda tag, i, c, extra="", kids="": (
                    f'<p188:{tag} id="{{{i}}}" authorId="{{{authors.setdefault(c["author"], len(authors))}}}" '
                    f'created="{c.get("date") or ""}"{extra}><p188:txBody><a:bodyPr/>{_run(c["text"])}</p188:txBody>'
                    f'{kids}</p188:{tag}>')
                body = "".join(
                    node("cm", k, c, f' status="{c["status"]}"' if c.get("status") else "",
                         "<p188:replyLst>" + "".join(node("reply", f"{k}-{j}", r) for j, r in enumerate(c["replies"]))
                         + "</p188:replyLst>" if c.get("replies") else "")
                    for k, c in enumerate(mine))
                files[f"ppt/comments/modernComment_{n}.xml"] = (
                    f'<?xml version="1.0"?><p188:cmLst {NS} '
                    f'xmlns:p188="http://schemas.microsoft.com/office/powerpoint/2018/8/main">{body}</p188:cmLst>')
                rels.append(("rIdCm", "http://schemas.microsoft.com/office/2018/10/relationships/comments",
                             f"../comments/modernComment_{n}.xml"))
            else:
                body = "".join(
                    f'<p:cm authorId="{authors.setdefault(c["author"], len(authors))}" dt="{c.get("date") or ""}" idx="{k}">'
                    f'<p:text>{esc(c["text"])}</p:text></p:cm>' for k, c in enumerate(mine))
                files[f"ppt/comments/comment{n}.xml"] = f'<?xml version="1.0"?><p:cmLst {NS}>{body}</p:cmLst>'
                rels.append(("rIdCm", RT + "comments", f"../comments/comment{n}.xml"))
        files[f"ppt/slides/slide{n}.xml"] = _slide(s, bool(s.get("chart")))
        files[f"ppt/slides/_rels/slide{n}.xml.rels"] = _rels(rels)
        ids.append(f'<p:sldId id="{255 + n}" r:id="rId{n}"/>')
        prels.append((f"rId{n}", RT + "slide", f"slides/slide{n}.xml"))
    info = {}
    for c in comments + [r for c in comments for r in c.get("replies", [])]:
        info[c["author"]] = info.get(c["author"]) or c.get("initials")
    if authors and modern_comments:
        al = "".join(f'<p188:author id="{{{i}}}" name="{esc(a)}" initials="{info[a] or ""}"/>' for a, i in authors.items())
        files["ppt/authors.xml"] = (f'<?xml version="1.0"?><p188:authorLst '
                                    f'xmlns:p188="http://schemas.microsoft.com/office/powerpoint/2018/8/main">{al}</p188:authorLst>')
    elif authors:
        al = "".join(f'<p:cmAuthor id="{i}" name="{esc(a)}" initials="{info[a] or ""}" lastIdx="1" clrIdx="0"/>'
                     for a, i in authors.items())
        files["ppt/commentAuthors.xml"] = f'<?xml version="1.0"?><p:cmAuthorLst {NS}>{al}</p:cmAuthorLst>'
        prels.append(("rIdAuth", RT + "commentAuthors", "commentAuthors.xml"))
    files["ppt/presentation.xml"] = (f'<?xml version="1.0"?><p:presentation {NS}><p:sldIdLst>{"".join(ids)}'
                                     '</p:sldIdLst></p:presentation>')
    files["ppt/_rels/presentation.xml.rels"] = _rels(prels)
    files["_rels/.rels"] = _rels([("rId1", RT + "officeDocument", "ppt/presentation.xml"),
                                  ("rId2", "http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties",
                                   "docProps/core.xml")])
    core = "".join(f"<{t}>{esc(str(props[k]))}</{t}>" for k, t in (
        ("creator", "dc:creator"), ("last_modified_by", "cp:lastModifiedBy"),
        ("modified", "dcterms:modified"), ("revision", "cp:revision")) if k in props)
    files["docProps/core.xml"] = (
        '<?xml version="1.0"?><cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" '
        'xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:dcterms="http://purl.org/dc/terms/" '
        f'xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">{core}</cp:coreProperties>')
    files["[Content_Types].xml"] = (
        '<?xml version="1.0"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="xml" ContentType="application/xml"/>'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Override PartName="/ppt/presentation.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.presentation.main+xml"/>'
        '</Types>')
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for name, data in files.items():
            z.writestr(name, data)
    return path
