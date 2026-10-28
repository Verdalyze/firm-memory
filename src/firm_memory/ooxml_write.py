"""Builds small valid .docx and .xlsx packages in code (test fixtures and `firm-memory demo`; no real firm files).

The comment parts follow what Word and Excel write (checked against MS-DOCX / MS-XLSX and real-world issues):
- Word threads live in commentsExtended.xml, keyed by the w14:paraId of each comment's last paragraph;
  a reply has a comment reference but no range of its own.
- Excel threads live in threadedComments, with persons in xl/persons/person.xml (whose userId is an
  account email), and a legacy placeholder note authored "tc={id}" per thread for older Excel versions.
"""
import zipfile
from pathlib import Path
from xml.sax.saxutils import escape as esc

from .pptx_write import RT, _rels

W = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'
W14 = 'xmlns:w14="http://schemas.microsoft.com/office/word/2010/wordml"'
W15 = 'xmlns:w15="http://schemas.microsoft.com/office/word/2012/wordml"'
X = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
TC = "http://schemas.microsoft.com/office/spreadsheetml/2018/threadedcomments"
CORE_REL = "http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties"


def _core(props):
    body = "".join(f"<{t}>{esc(str(props[k]))}</{t}>" for k, t in (
        ("creator", "dc:creator"), ("last_modified_by", "cp:lastModifiedBy"),
        ("modified", "dcterms:modified"), ("revision", "cp:revision")) if k in props)
    return ('<?xml version="1.0"?><cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" '
            f'xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:dcterms="http://purl.org/dc/terms/">{body}</cp:coreProperties>')


def _write(path, files, main_rel):
    files["_rels/.rels"] = _rels([("rId1", RT + "officeDocument", main_rel), ("rId2", CORE_REL, "docProps/core.xml")])
    files["[Content_Types].xml"] = ('<?xml version="1.0"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
                                    '<Default Extension="xml" ContentType="application/xml"/>'
                                    '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/></Types>')
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for name, data in files.items():
            z.writestr(name, data)
    return Path(path)


def _wr(text, d=None, deleted=False):
    d = d or {}
    pr = "".join([f'<w:sz w:val="{int(d["size"] * 2)}"/>' if d.get("size") else "",
                  '<w:b/>' if d.get("bold") else "", f'<w:color w:val="{d["color"]}"/>' if d.get("color") else "",
                  f'<w:rFonts w:ascii="{d["font"]}"/>' if d.get("font") else ""])
    tag = "w:delText" if deleted else "w:t"
    return f'<w:r>{"<w:rPr>" + pr + "</w:rPr>" if pr else ""}<{tag} xml:space="preserve">{esc(text)}</{tag}></w:r>'


def _wpara(p, marks=""):
    """p: str, or {"text", "style", "runs": [{"text", size...}], "del", "ins", "author", "date"}."""
    d = {"text": p} if isinstance(p, str) else p
    style = f'<w:pPr><w:pStyle w:val="{d["style"]}"/></w:pPr>' if d.get("style") else ""
    runs = "".join(_wr(r["text"], r) for r in d.get("runs", [])) or (_wr(d["text"]) if d.get("text") else "")
    who = f'w:author="{esc(d.get("author", ""))}" w:date="{d.get("date", "")}"'
    if d.get("del"):
        runs += f'<w:del w:id="9{len(runs)}" {who}>{_wr(d["del"], deleted=True)}</w:del>'
    if d.get("ins"):
        runs += f'<w:ins w:id="8{len(runs)}" {who}>{_wr(d["ins"])}</w:ins>'
    return f"<w:p>{style}{marks}{runs}</w:p>"


def make_docx(path, paras, props=None, comments=None, tables=None):
    """paras: list for _wpara. tables: {after paragraph index: rows}. comments: [{"para", "author", "initials",
    "date", "text", "done", "replies": [{"author", "date", "text"}]}] anchored on paragraph index `para`."""
    comments, tables = comments or [], tables or {}
    defs, ext, marks, cid = [], [], {}, 0
    for c in comments:
        root = cid
        for k, node in enumerate([c] + c.get("replies", [])):
            pid = f"{0x10000000 + cid:08X}"
            defs.append(f'<w:comment w:id="{cid}" w:author="{esc(node["author"])}" w:initials="{node.get("initials", "")}" '
                        f'w:date="{node.get("date", "")}"><w:p w14:paraId="{pid}">{_wr(node["text"])}</w:p></w:comment>')
            parent = f' w15:paraIdParent="{0x10000000 + root:08X}"' if k else ""
            ext.append(f'<w15:commentEx w15:paraId="{pid}"{parent} w15:done="{1 if (not k and c.get("done")) else 0}"/>')
            rng = f'<w:commentRangeStart w:id="{cid}"/>' if not k else ""  # replies are reference-only, as Word writes them
            marks[c["para"]] = marks.get(c["para"], "") + rng + f'<w:r><w:commentReference w:id="{cid}"/></w:r>'
            cid += 1
    body = []
    for i, p in enumerate(paras):
        body.append(_wpara(p, marks.get(i, "")))
        if i in tables:
            body.append("<w:tbl>" + "".join("<w:tr>" + "".join(f"<w:tc>{_wpara(c)}</w:tc>" for c in row) + "</w:tr>"
                                            for row in tables[i]) + "</w:tbl>")
    files = {"word/document.xml": f'<?xml version="1.0"?><w:document {W} {W14}><w:body>{"".join(body)}</w:body></w:document>',
             "word/styles.xml": (f'<?xml version="1.0"?><w:styles {W}>'
                                 + "".join(f'<w:style w:type="paragraph" w:styleId="Heading{n}"><w:name w:val="heading {n}"/>'
                                           f'<w:pPr><w:outlineLvl w:val="{n - 1}"/></w:pPr></w:style>' for n in (1, 2, 3))
                                 + '<w:style w:type="paragraph" w:styleId="Title"><w:name w:val="Title"/></w:style></w:styles>'),
             "docProps/core.xml": _core(props or {})}
    rels = [("rIdS", RT + "styles", "styles.xml")]
    if defs:
        files["word/comments.xml"] = f'<?xml version="1.0"?><w:comments {W} {W14}>{"".join(defs)}</w:comments>'
        files["word/commentsExtended.xml"] = f'<?xml version="1.0"?><w15:commentsEx {W15}>{"".join(ext)}</w15:commentsEx>'
        files["word/people.xml"] = (f'<?xml version="1.0"?><w15:people {W15}>' + "".join(
            f'<w15:person w15:author="{esc(c["author"])}"><w15:presenceInfo w15:providerId="AD" '
            f'w15:userId="{esc(c["author"]).replace(" ", ".").lower()}@example.com"/></w15:person>' for c in comments) + "</w15:people>")
        rels += [("rIdC", RT + "comments", "comments.xml"),
                 ("rIdE", "http://schemas.microsoft.com/office/2011/relationships/commentsExtended", "commentsExtended.xml"),
                 ("rIdP", "http://schemas.microsoft.com/office/2011/relationships/people", "people.xml")]
    files["word/_rels/document.xml.rels"] = _rels(rels)
    return _write(path, files, "word/document.xml")


def _col(n):
    s = ""
    while n:
        n, r = divmod(n - 1, 26)
        s = chr(65 + r) + s
    return s


def make_xlsx(path, sheets, props=None, notes=None, threads=None, replies_first=False):
    """sheets: [{"name", "rows": [[value, ...]], "formats": {"B2": '0.0"x"'}}]. Strings go to sharedStrings.
    notes: legacy [{"sheet", "ref", "author", "text"}]. threads: [{"sheet", "ref", "author", "date", "text", "done",
    "replies": [{"author", "date", "text"}]}]; replies_first writes replies before their root (valid, and seen in the wild)."""
    notes, threads = notes or [], threads or []
    strings, sst = {}, []
    codes = sorted({c for s in sheets for c in s.get("formats", {}).values()})
    fmt_id = {c: 164 + i for i, c in enumerate(codes)}
    xf = {c: i + 1 for i, c in enumerate(codes)}  # cellXfs[0] is General
    persons = {}
    files, wrels, wsheets = {}, [], []
    for n, s in enumerate(sheets, 1):
        rows = []
        for r, row in enumerate(s["rows"], 1):
            cells = []
            for c, v in enumerate(row, 1):
                if v is None:
                    continue
                ref = f"{_col(c)}{r}"
                st = f' s="{xf[s["formats"][ref]]}"' if ref in s.get("formats", {}) else ""
                if isinstance(v, str):
                    if v not in strings:
                        strings[v] = len(sst)
                        sst.append(v)
                    cells.append(f'<c r="{ref}" t="s"{st}><v>{strings[v]}</v></c>')
                else:
                    cells.append(f'<c r="{ref}"{st}><v>{v}</v></c>')
            rows.append(f'<row r="{r}">{"".join(cells)}</row>')
        files[f"xl/worksheets/sheet{n}.xml"] = f'<?xml version="1.0"?><worksheet xmlns="{X}"><sheetData>{"".join(rows)}</sheetData></worksheet>'
        srels = []
        mine = [t for t in threads if t["sheet"] == n]
        legacy = [x for x in notes if x["sheet"] == n]
        if mine:
            items = []
            for k, t in enumerate(mine):
                root = f"{{00000000-0000-0000-0000-{n:04d}{k:08d}}}"
                head = (f'<threadedComment ref="{t["ref"]}" dT="{t.get("date", "")}" personId="{{P{persons.setdefault(t["author"], len(persons))}}}" '
                        f'id="{root}"{" done=\"1\"" if t.get("done") else ""}><text>{esc(t["text"])}</text></threadedComment>')
                reps = [f'<threadedComment ref="{t["ref"]}" dT="{r.get("date", "")}" personId="{{P{persons.setdefault(r["author"], len(persons))}}}" '
                        f'id="{{R{n}-{k}-{j}}}" parentId="{root}"><text>{esc(r["text"])}</text></threadedComment>'
                        for j, r in enumerate(t.get("replies", []))]
                items += reps + [head] if replies_first else [head] + reps
                legacy.append({"ref": t["ref"], "author": f"tc={root}", "text": "[Threaded comment] " + t["text"]})
            files[f"xl/threadedComments/threadedComment{n}.xml"] = (
                f'<?xml version="1.0"?><ThreadedComments xmlns="{TC}" xmlns:x="{X}">{"".join(items)}</ThreadedComments>')
            srels.append(("rIdT", "http://schemas.microsoft.com/office/2017/10/relationships/threadedComment",
                          f"../threadedComments/threadedComment{n}.xml"))
        if legacy:
            authors = list(dict.fromkeys(x["author"] for x in legacy))
            files[f"xl/comments{n}.xml"] = (
                f'<?xml version="1.0"?><comments xmlns="{X}"><authors>{"".join(f"<author>{esc(a)}</author>" for a in authors)}</authors>'
                '<commentList>' + "".join(f'<comment ref="{x["ref"]}" authorId="{authors.index(x["author"])}"><text><r><t>'
                                          f'{esc(x["text"])}</t></r></text></comment>' for x in legacy) + '</commentList></comments>')
            srels.append(("rIdC", RT + "comments", f"../comments{n}.xml"))
        files[f"xl/worksheets/_rels/sheet{n}.xml.rels"] = _rels(srels)
        wsheets.append(f'<sheet name="{esc(s["name"])}" sheetId="{n}" r:id="rId{n}"/>')
        wrels.append((f"rId{n}", RT + "worksheet", f"worksheets/sheet{n}.xml"))
    if persons:
        files["xl/persons/person.xml"] = (f'<?xml version="1.0"?><personList xmlns="{TC}" xmlns:x="{X}">' + "".join(
            f'<person displayName="{esc(a)}" id="{{P{i}}}" userId="{esc(a).replace(" ", ".").lower()}@example.com" providerId="AD"/>'
            for a, i in persons.items()) + "</personList>")
        wrels.append(("rIdPer", "http://schemas.microsoft.com/office/2017/10/relationships/person", "persons/person.xml"))
    files["xl/sharedStrings.xml"] = (f'<?xml version="1.0"?><sst xmlns="{X}">'
                                     + "".join(f'<si><t xml:space="preserve">{esc(v)}</t></si>' for v in sst) + "</sst>")
    files["xl/styles.xml"] = (f'<?xml version="1.0"?><styleSheet xmlns="{X}"><numFmts>'
                              + "".join(f'<numFmt numFmtId="{fmt_id[c]}" formatCode="{esc(c, {chr(34): "&quot;"})}"/>' for c in codes)
                              + '</numFmts><cellXfs><xf numFmtId="0"/>' + "".join(f'<xf numFmtId="{fmt_id[c]}"/>' for c in codes)
                              + "</cellXfs></styleSheet>")
    wrels += [("rIdSS", RT + "sharedStrings", "sharedStrings.xml"), ("rIdSt", RT + "styles", "styles.xml")]
    files["xl/workbook.xml"] = (f'<?xml version="1.0"?><workbook xmlns="{X}" '
                                f'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><sheets>{"".join(wsheets)}</sheets></workbook>')
    files["xl/_rels/workbook.xml.rels"] = _rels(wrels)
    files["docProps/core.xml"] = _core(props or {})
    return _write(path, files, "xl/workbook.xml")
