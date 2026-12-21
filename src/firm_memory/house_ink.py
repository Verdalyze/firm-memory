"""Learn one ink from local PowerPoint title placeholders or a unique theme accent."""
from pathlib import Path
import re
import xml.etree.ElementTree as ET
from zipfile import BadZipFile, ZipFile
from zlib import error as ZlibError

from .office import A, P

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


def _read(package):
    titles, accents, seen = set(), set(), set()
    total = 0
    for part in package.infolist():
        if not _PART.fullmatch(part.filename):
            continue
        total += part.file_size
        if part.filename in seen or part.file_size > _LIMIT or total > 8*_LIMIT:
            raise ValueError
        seen.add(part.filename)
        # Parse only UTF-8 local slide/theme parts. Never resolve package relationships.
        xml = package.read(part).decode('utf-8-sig')
        if '<!DOCTYPE' in xml or '\0' in xml:
            raise ValueError
        root = ET.fromstring(xml)
        if part.filename.startswith('ppt/theme/'):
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


def primary(path: Path) -> str:
    """Return uppercase RRGGBB. Decline unsupported or ambiguous inputs without echoing content."""
    try:
        if path.suffix.lower() != '.pptx' or path.stat().st_size > 64*_LIMIT:
            raise ValueError
        with ZipFile(path) as package:
            return _read(package)
    except (OSError, ValueError, BadZipFile, ET.ParseError, LookupError, EOFError, RuntimeError, ZlibError):
        raise ValueError('Cannot determine a unique title color or theme accent from this PPTX.') from None
