"""V08b. Check necessary page evidence. No lexical match authorizes a financial claim."""
import re
import unicodedata

AXES = ("scope", "measure", "period", "basis", "label")
PATTERNS = {
    "@quarter": r"\b(?:q[1-4](?:[0-9]{2,4}|[fe])?|[1-4]q(?:[0-9]{2,4})?|quarter|quarterly)\b",
    "@year": r"\b(?:20[0-9]{2}|fy(?:[0-9]{2}|20[0-9]{2}))\b",
    "@percent": r"%|\b(?:percent|percentage|per cent)\b",
}


def _norm(text):
    return re.sub(r"[^a-z0-9%$€]+", " ", unicodedata.normalize("NFKC", text).casefold()).strip()


def check(text, groups, *, issue=None):
    """Return per-axis counts without storing phrases. An empty axis imposes no check."""
    if set(groups) != set(AXES) or not any(groups.values()):
        raise ValueError("expected a nonempty five-axis specification")
    if issue is not None and not re.fullmatch(r"20\d{2}Q[1-4]", issue):
        raise ValueError("expected a fiscal edition")
    page = _norm(text)

    def hit(alias):
        if not isinstance(alias, str) or not _norm(alias):
            raise ValueError("invalid alias")
        if alias.startswith("@"):
            if alias not in PATTERNS:
                raise ValueError("unrecognized marker")
            if issue and alias == "@quarter":
                y, q = issue.split("Q")
                return bool(re.search(rf"\b(?:q{q}|{q}q) ?(?:{y}|{y[-2:]})\b", page))
            return bool(re.search(PATTERNS[alias], page))
        return f" {_norm(alias)} " in f" {page} "

    result = {}
    for axis in AXES:
        required = groups[axis]
        if not isinstance(required, list) or any(not isinstance(a, list) or not a for a in required):
            raise ValueError("expected groups of alternatives")
        # Validate even the alternatives after a hit.
        matched = sum(any([hit(alias) for alias in aliases]) for aliases in required)
        result[axis] = {"required": len(required), "matched": matched}
    return result


def qualifies(report, *, omit=None):
    groups = [report[axis] for axis in AXES if axis != omit]
    return any(g["required"] for g in groups) and all(g["required"] == g["matched"] for g in groups)


def screen(reports, ranking=None, *, omit=None):
    """Return a page to inspect, or abstain. No second-choice substitution."""
    if ranking is None:
        matches = [p for p, r in reports.items() if qualifies(r, omit=omit)]
        return matches[0] if len(matches) == 1 else None
    if not ranking["pages"] or ranking["tie"]:
        return None
    page = ranking["pages"][0]
    return page if page in reports and qualifies(reports[page], omit=omit) else None
