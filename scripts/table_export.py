"""Offline diagnostic for flat, unmerged native tables from our single-page renderer."""
from argparse import ArgumentParser
from pathlib import Path
from zipfile import ZipFile

from firm_memory.office import A, P, _Zip
from scripts.r07_readback import assign, cells, words


def issues(rows):
    return [i for i, (*_, expected, seen) in enumerate(rows, 1)
            if "".join(expected.split()) != "".join(seen.split())]


def inspect(source, pdf):
    with ZipFile(source) as z:
        deck = _Zip(z)
        xml = deck.xml("ppt/presentation.xml")
        page, = xml.findall(f"{P}sldIdLst/{P}sldId")
        rel = deck.rels("ppt/presentation.xml")[page.get(
            "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id")]
        if rel != ("slide", "ppt/slides/slide1.xml"):
            raise ValueError("Expected a single native slide")
        slide = deck.xml(rel[1])
        for group in slide.iter(P + "grpSp"):
            if group.find(".//" + A + "tbl") is not None:
                raise ValueError("Grouped table")
        if any({"gridSpan","rowSpan","vMerge","hMerge"} & cell.attrib.keys()
               for cell in slide.iter(A+"tc")):
            raise ValueError("Merged table")
    entries = list(cells(source, 1, include_labels=True))
    if not entries:
        return []
    return assign(entries, list(words(pdf, 1, 0)))


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("pdf", type=Path)
    args = parser.parse_args()
    report = inspect(args.source, args.pdf)
    if not report:
        parser.error("No eligible native tables")
    flagged = issues(report)
    print(f"{len(report)} cells checked. Mismatched cells in reading order: {flagged}")
    raise SystemExit(bool(flagged))
