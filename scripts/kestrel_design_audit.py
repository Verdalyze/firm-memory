"""Compare trusted local Kestrel PPTX files. Run with original.pptx [revision.pptx].

Exploratory structural counts, never a style or authorship verdict. Page 1 is
the cover. Slide-local native charts, tables, pictures and groups are counted
as exhibits. Excludes text placeholders, master furniture and ordinary drawing
shapes. Groups count once without inferring what's inside. Ignores rotation,
z-order and visual treatments such as heat map fills. Coordinates are
normalized to slide size. Layout names and slide text stay local.
"""
import argparse
from collections import Counter, defaultdict
from itertools import combinations
import json
import posixpath
import xml.etree.ElementTree as ET
from zipfile import ZipFile

RID = '{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id'


def relationships(z, part):
    folder, name = posixpath.split(part)
    root = ET.fromstring(z.read(posixpath.join(folder, '_rels', name + '.rels')))
    return {r.get('Id'): posixpath.normpath(posixpath.join(folder, r.attrib['Target'])).lstrip('/')
            for r in root if r.get('TargetMode') != 'External'}


def chart_type(z, part):
    area = ET.fromstring(z.read(part)).find('.//{*}plotArea')
    kinds = []
    for obj in area:
        name = obj.tag.split('}')[-1]
        if not name.endswith('Chart'):
            continue
        orient = obj.find('{*}barDir')
        mode = obj.find('{*}grouping')
        kind = orient.get('val') if orient is not None else name[:-5]
        kinds.append(kind + ('-' + mode.get('val') if mode is not None else ''))
    return '+'.join(kinds) or 'unknown'


def read(z):
    part = 'ppt/presentation.xml'
    deck = ET.fromstring(z.read(part))
    size = deck.find('{*}sldSz')
    w, h = int(size.get('cx')), int(size.get('cy'))
    links = relationships(z, part)
    pages = {}
    for n, item in enumerate(deck.find('{*}sldIdLst'), 1):
        if n == 1:
            continue
        slide = links[item.attrib[RID]]
        rel = relationships(z, slide)
        root = ET.fromstring(z.read(slide))
        if root.get('show') in ('0', 'false'):
            continue
        objects = []
        for obj in root.find('.//{*}spTree'):
            tag = obj.tag.split('}')[-1]
            if tag not in ('graphicFrame', 'pic', 'grpSp'):
                continue
            chart = obj.find('.//{*}chart')
            if tag == 'grpSp':
                kind = 'group'
            elif tag == 'pic':
                kind = 'picture'
            elif obj.find('.//{*}tbl') is not None:
                kind = 'table'
            elif chart is not None:
                kind = 'chart:' + chart_type(z, rel[chart.attrib[RID]])
            else:
                kind = 'other'
            transform = obj.find('.//{*}xfrm')
            if transform is None:
                raise ValueError(f'Page {n} requires inherited exhibit geometry')
            pos, size = transform.find('{*}off'), transform.find('{*}ext')
            box = (int(pos.get('x'))/w, int(pos.get('y'))/h,
                   int(size.get('cx'))/w, int(size.get('cy'))/h)
            objects.append((kind, box))
        pages[n] = objects
    return pages


def overlap(a, b):
    x, y, w, h = a
    i, j, u, v = b
    common = max(0, min(x+w, i+u)-max(x, i)) * max(0, min(y+h, j+v)-max(y, j))
    union = w*h + u*v - common
    return common/union if union else 0


def repeats(a, b, threshold):
    """Every exhibit must have a unique same-family match above the IoU cutoff."""
    if not a or len(a) != len(b):
        return False
    options = [[j for j,(other,rect) in enumerate(b)
                if kind.split(':')[0] == other.split(':')[0] and overlap(box, rect) >= threshold]
               for kind,box in a]
    assigned = {}

    def match(i, seen):
        for j in options[i]:
            if j in seen:
                continue
            seen.add(j)
            if j not in assigned or match(assigned[j], seen):
                assigned[j] = i
                return True
        return False

    return all(match(i, set()) for i in range(len(a)))


def panel(kind, box):
    x, _, width, _ = box
    column = 'wide' if width >= .65 else 'left' if x + width/2 < .5 else 'right'
    return column + '-' + kind.split(':')[0]


def runs(ids):
    result = []
    for n in ids:
        if not result or n != result[-1][-1]+1:
            result.append([])
        result[-1].append(n)
    return [row for row in result if len(row) >= 2]


def audit(path):
    with ZipFile(path) as z:
        pages = read(z)
    objects = Counter(k for row in pages.values() for k, _ in row)
    patterns = defaultdict(list)
    usage = defaultdict(list)
    for n, row in pages.items():
        key = ' + '.join(sorted(panel(k, b) for k, b in row)) or 'no counted exhibits'
        patterns[key].append(n)
        families = {k.split(':')[0] for k, _ in row}
        for family in sorted(families):
            usage[family].append(n)
        if 'table' in families and 'chart' in families:
            usage['chart and table'].append(n)
        if any(panel(k,b) == 'wide-table' for k,b in row):
            usage['wide table'].append(n)
    pairs = {str(t): [(i,j) for i,j in combinations(pages,2) if repeats(pages[i],pages[j],t)]
             for t in (.70,.80,.90)}
    return dict(body_pages=len(pages), objects=objects, page_counts={k:len(v) for k,v in usage.items()},
                repeated_pairs={t:len(rows) for t,rows in pairs.items()},
                consecutive={k:runs(v) for k,v in usage.items()}, column_patterns=patterns,
                same_exhibit_boxes_by_min_iou=pairs)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('files', nargs='+')
    args = parser.parse_args()
    print(json.dumps([audit(path) for path in args.files]))
