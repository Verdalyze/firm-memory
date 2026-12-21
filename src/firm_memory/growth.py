"""Compare printed annual growth to rounded, positive annual endpoints."""
from fractions import Fraction
import re
from xml.etree.ElementTree import ParseError
from zipfile import BadZipFile

from .office import read_pptx


def _printed(token):
    if len(token)>40 or not re.fullmatch(r"(?:[0-9]+|[0-9]{1,3}(?:,[0-9]{3})+)(?:\.[0-9]+)?", token):
        raise ValueError("Expected decimal amounts with optional grouped thousands")
    center = Fraction(token.replace(",", ""))
    return center, Fraction(1, 2 * 10**len(token.partition(".")[2]))


def compare(start, end, rate, periods):
    if type(periods) is not int or not 1 <= periods <= 50:
        raise ValueError("Expected one to fifty annual intervals")
    if start[:1] in ("$", "€", "£") and start[:1] == end[:1]:
        start, end = start[1:], end[1:]
    a, da = _printed(start)
    b, db = _printed(end)
    match = re.fullmatch(r"([+-]?)([0-9]+(?:\.[0-9]+)?)%", rate)
    if rate.startswith("(") and rate.endswith("%)"):
        match = re.fullmatch(r"(-)([0-9]+(?:\.[0-9]+)?)%", "-"+rate[1:-1])
    if not match or min(a,b)<=0:
        raise ValueError("Expected positive endpoints and a percentage")
    r, dr = _printed(match[2])
    factor = 1 + (-r if match[1]=="-" else r)/100
    if factor <= 0:
        raise ValueError("Growth must exceed minus 100 percent")
    # Compare ratios by compounding the printed rate interval. This avoids rounding a root.
    low = max(0, factor-dr/100)**periods
    high = (factor+dr/100)**periods
    if low <= b/a <= high:
        return "consistent"
    if low <= (b+db)/(a-da) and high >= (b-db)/(a+da):
        return "rounding possible"
    return "conflict"


def years(start, end):
    pattern = r"(?:FY ?)?((?:19|20)[0-9]{2})[AEB]?( .*)?"
    a,b = (re.fullmatch(pattern, v) for v in (start,end))
    if not a or not b or a[2]!=b[2] or not 1 <= int(b[1])-int(a[1]) <= 50:
        raise ValueError("Select comparable annual headers such as 2023A and 2025A")
    return int(b[1])-int(a[1])


def check(path, start, end, rate):
    periods = years(start,end)
    if len({start,end,rate})!=3:
        raise ValueError("Choose three distinct columns")
    try:
        slides = read_pptx(path)["slides"]
    except (OSError, BadZipFile, ParseError, KeyError, ValueError, RuntimeError, IndexError):
        raise ValueError("Cannot read the local PowerPoint") from None
    matches = []
    for number,slide in enumerate(slides,1):
        for index,table in enumerate(slide["tables"],1):
            if not table:
                continue
            header = table[0]
            if not all(header.count(v)==1 for v in (start,end,rate)):
                continue
            columns = [header.index(v) for v in (start,end,rate)]
            for i,row in enumerate(table[1:],1):
                try:
                    result = compare(*(row[c].strip() for c in columns), periods)
                except (ValueError,IndexError):
                    result = "unreadable"
                matches.append((number,index,i,result))
    if not matches:
        raise ValueError("No table rows with those three unique headers")
    return matches
