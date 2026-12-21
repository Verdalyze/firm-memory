"""Read local PowerPoint heading color and explicit point sizes."""
from pathlib import Path
import re
import xml.etree.ElementTree as ET
from zipfile import BadZipFile, ZipFile
from zlib import error as ZlibError

from .office import A, P, PR, R

_PART = re.compile(r'ppt/(?:slides/slide|theme/theme)[0-9]+\.xml')
_LIMIT = 4 * 1024 * 1024


def _rgb(fill):
    if len(fill) != 1 or len(fill[0]):
        raise ValueError
    color = fill[0]
    value = color.get('val', '')
    if color.tag == A+'schemeClr' and value == 'accent1':
        return 'accent1'
    if color.tag != A+'srgbClr' or not re.fullmatch('[a-fA-F0-9]{6}', value):
        raise ValueError
    return value.upper()


def _parts(package, pattern):
    seen = set()
    total = 0
    for part in package.infolist():
        if not pattern.fullmatch(part.filename):
            continue
        total += part.file_size
        if part.filename in seen or part.file_size > _LIMIT or total > 8*_LIMIT:
            raise ValueError
        seen.add(part.filename)
        yield part.filename, part


def _parse(package, part):
    # Parse bounded, allowlisted local parts only.
    xml = package.read(part).decode('utf-8-sig')
    if '<!DOCTYPE' in xml or '\0' in xml:
        raise ValueError
    return ET.fromstring(xml)


def _read(package):
    titles, accents = set(), set()
    for name, part in _parts(package, _PART):
        root = _parse(package, part)
        if name.startswith('ppt/theme/'):
            for accent in root.findall(f'{A}themeElements/{A}clrScheme/{A}accent1'):
                accents.add(_rgb(accent))
            continue
        if root.tag != P+'sld':
            raise ValueError
        for shape in root.iter(P+'sp'):
            ph = shape.find(f'{P}nvSpPr/{P}nvPr/{P}ph')
            if ph is None or ph.get('type') not in ('title', 'ctrTitle'):
                continue
            for props in ('rPr', 'defRPr'):
                for fill in shape.findall(f'{P}txBody//{A}{props}/{A}solidFill'):
                    titles.add(_rgb(fill))
    if not titles or 'accent1' in titles:
        if len(accents) != 1 or 'accent1' in accents:
            raise ValueError
        titles.discard('accent1')
        titles.update(accents)
    if len(titles) != 1:
        raise ValueError
    return titles.pop()


def _extract(path, reader, message):
    try:
        if path.suffix.lower() != '.pptx' or path.stat().st_size > 64*_LIMIT:
            raise ValueError
        with ZipFile(path) as package:
            return reader(package)
    except (OSError, ValueError, BadZipFile, ET.ParseError, LookupError, EOFError, RuntimeError, ZlibError, OverflowError):
        raise ValueError(message) from None


def primary(path: Path) -> str:
    """Return uppercase RRGGBB without echoing source text."""
    return _extract(path, _read, 'Cannot determine a unique title color or theme accent from this PPTX.')


_SIZE_PARTS = re.compile(r'ppt/(?:presentation\.xml|_rels/presentation\.xml\.rels|slides/slide[0-9]+\.xml)')


def _size(package, width, height):
    from math import sqrt
    from statistics import median

    parts = dict(_parts(package, _SIZE_PARTS))
    pres = _parse(package, parts['ppt/presentation.xml'])
    dims, = pres.findall(P+'sldSz')
    cx, cy = int(dims.attrib['cx']), int(dims.attrib['cy'])
    if min(cx, cy) <= 0:
        raise ValueError
    links = {}
    for rel in _parse(package, parts['ppt/_rels/presentation.xml.rels']).findall(PR+'Relationship'):
        if rel.get('Type') != R[1:-1]+'/slide':
            continue
        rid = rel.attrib['Id']
        if rid in links or rel.get('TargetMode','Internal') != 'Internal':
            raise ValueError
        target = rel.attrib['Target'].removeprefix('/ppt/')
        if not re.fullmatch(r'slides/slide[0-9]+\.xml', target):
            raise ValueError
        links[rid] = 'ppt/'+target
    sizes, seen = [], set()
    for ref in pres.findall(f'{P}sldIdLst/{P}sldId'):
        name = links[ref.attrib[R+'id']]
        if name in seen:
            raise ValueError
        seen.add(name)
        slide = _parse(package, parts[name])
        if slide.get('show') in ('0', 'false'):
            continue
        values = set()
        for shape in slide.iter(P+'sp'):
            ph = shape.find(f'{P}nvSpPr/{P}nvPr/{P}ph')
            if ph is None or ph.get('type') != 'title':
                continue
            for run in shape.findall(f'{P}txBody/{A}p/{A}r'):
                if (run.findtext(A+'t') or '').strip():
                    props = run.find(A+'rPr')
                    if props is None:
                        raise ValueError
                    values.add(int(props.attrib['sz']))
        if values:
            size, = values
            if not 100 <= size <= 40000:
                raise ValueError
            sizes.append(size)
            if len(sizes) == 3:
                break
    # Require an agreeing pair within one point when multiple pages are available.
    if not sizes or (len(sizes)>1 and min(abs(a-b) for i,a in enumerate(sizes) for b in sizes[:i]) > 100):
        raise ValueError
    return round(median(sizes)/50 * sqrt(width*height/(cx*cy))) / 2


def title_size(path: Path, width: int, height: int) -> float:
    """Scale the first three explicit content headings to the destination canvas in EMUs."""
    return _extract(path, lambda z: _size(z, width, height), 'Cannot determine a consistent explicit title size from this PPTX.')
