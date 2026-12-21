"""Check a single native landscape against the reviewed CSV and authorized marks."""
from itertools import groupby
from zipfile import ZipFile, BadZipFile
from xml.etree.ElementTree import ParseError

from . import landscape, marks
from .office import A, P, R, _Zip, _geom, _paras


def _text(node):
    return " ".join(" ".join(_paras(node)).split())


def _match(value, actual):
    return " ".join(value.split()) == actual


def _inspect(package, fields, rows, others, logos):
    z = _Zip(package)
    path = "ppt/slides/slide1.xml"
    slide_id, = z.xml("ppt/presentation.xml").findall(f"{P}sldIdLst/{P}sldId")
    if z.rels("ppt/presentation.xml")[slide_id.get(R+"id")][1]!=path:
        raise ValueError
    tree = z.xml(path).find(f"{P}cSld/{P}spTree")
    table, = tree.findall(P+"graphicFrame")
    tr = table.findall(f".//{A}tr")
    if len(tr)!=len(rows)+1:
        return ["row count"]
    issues=[]
    geom = _geom(table)
    y = geom['y']
    edges = []
    for i,record in enumerate(tr):
        expected = fields if not i else [rows[i-1][f] for f in fields]
        cells = record.findall(A+'tc')
        if len(cells)!=len(fields):
            issues.append(f"row {i} column count")
        for j,(value,cell) in enumerate(zip(expected,cells),1):
            if not _match(value,_text(cell)):
                issues.append(f"row {i} column {j}" if i else f"header column {j}")
        y += int(record.get('h'))
        edges.append(y)
    def named(label):
        return [n for n in tree.findall(P+'sp') if n.find('.//'+P+'cNvPr').get('name')==label]
    def center(n):
        g=_geom(n)
        return g['y']+g['h']/2
    sources = ', '.join(dict.fromkeys(r['source'] for r in rows+others))
    source, = named('Source')
    if not (_text(source)+' ').startswith('Source '+' '.join(sources.split())+' '):
        issues.append("source")
    groups = sorted(named('Group'),key=center)
    expected_groups = [(name,len(list(g))) for name,g in groupby(rows,key=lambda r:r['group'])]
    if len(groups)!=len(expected_groups):
        issues.append("group count")
    i=0
    for node,(value,count) in zip(groups,expected_groups):
        if not _match(value,_text(node)) or not edges[i]<center(node)<edges[i+count]:
            issues.append(f"group at row {i+1}")
        i+=count
    nodes = named('Company')+tree.findall(P+'pic')
    rels = z.rels(path)
    if len(nodes)!=len(rows)+len(others):
        issues.append("identity count")
    def identity(row,node):
        if not logos or not row.get('asset_id'):
            return node.tag==P+'sp' and _match(row['name'],_text(node))
        if node.tag!=P+'pic':
            return False
        link = node.find('.//'+A+'blip').get(R+'embed')
        kind,target = rels[link]
        data = marks.resolve(logos,row['asset_id'])
        return (kind=='image' and target.startswith('ppt/media/') and
                package.getinfo(target).file_size==len(data) and package.read(target)==data)
    for i,row in enumerate(rows):
        candidates = [n for n in nodes if edges[i]<center(n)<edges[i+1]]
        if len(candidates)!=1 or _geom(candidates[0])['x']>=geom['x'] or not identity(row,candidates[0]):
            issues.append(f"identity row {i+1}")
    tail = sorted((n for n in nodes if center(n)>edges[-1]),key=lambda n:_geom(n)['x'])
    if len(tail)!=len(others) or any(not identity(r,n) for r,n in zip(others,tail)):
        issues.append("identity other")
    return issues


def check(source, pptx, logos=None):
    fields, rows, others = landscape._read(source)
    try:
        with ZipFile(pptx) as package:
            return _inspect(package,fields,rows,others,logos)
    except (BadZipFile,ParseError,IndexError,KeyError,TypeError,AttributeError,RuntimeError,ValueError):
        raise ValueError("Cannot verify the original single-slide layout or assets") from None
