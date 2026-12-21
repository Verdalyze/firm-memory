"""Pure parsers for SEC EDGAR index pages and board-book exhibits."""
import re
from dataclasses import dataclass

FORMS = {"SC 13E3", "SC 13E3/A"}
ARCHIVES = "https://www.sec.gov/Archives/edgar/data"


@dataclass(frozen=True)
class Filing:
    form: str
    company: str
    cik: str
    date: str
    accession: str


def parse_form_idx(text: str) -> list[Filing]:
    """Rows of a quarterly form.idx whose form is a Schedule 13E-3 (original or amended)."""
    out = []
    for line in text.splitlines():
        cols = re.split(r"\s{2,}", line.strip())
        if len(cols) < 5 or cols[0] not in FORMS:
            continue
        m = re.match(r"edgar/data/(\d+)/([\d-]+)\.txt$", cols[-1])
        if m:
            out.append(Filing(cols[0], cols[1], m.group(1), cols[-2], m.group(2)))
    return out


def filing_base_url(f: Filing) -> str:
    return f"{ARCHIVES}/{f.cik}/{f.accession.replace('-', '')}"


def parse_filing_index(html: str) -> list[tuple[str, str]]:
    """(filename, type) of every exhibit row whose type is a (c) exhibit: banker reports and decks."""
    rows = re.findall(r'<td scope="row"><a href="([^"]+)">[^<]*</a></td>\s*<td scope="row">([^<]*)</td>', html, re.S)
    return [(href.rsplit("/", 1)[-1], t.strip()) for href, t in rows
            if re.search(r"\(c\)|99\.?c|^EX-16\.C[IVXLCDM]+$", t.strip(), re.I)]


def parse_subject(html: str) -> tuple[str, str] | None:
    """(name, CIK) of the subject company in a filing index header; a 13E-3 is also listed under each filer."""
    m = re.search(r'companyName">([^<]*?)\s*\(Subject\).*?CIK=0*(\d+)', html, re.S)
    return (m.group(1).strip(), m.group(2)) if m else None


def parse_exhibit_images(html: str) -> list[str]:
    """Slide image sources in document order; empty for text-only exhibits such as opinion letters."""
    return [s for s in re.findall(r'<img[^>]*?src="([^"]+)"', html, re.I)
            if re.search(r"\.(jpe?g|png|gif)$", s, re.I)]
