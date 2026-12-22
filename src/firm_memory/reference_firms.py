"""Public design sources only. See docs/research/reference-firms.md for selection."""

import re

# The first 20 follow the 2025 Mergermarket global value table.
FIRMS = {
    "Goldman Sachs": (
        "Goldman Sachs & Co",
        "Goldman Sachs & Co LLC",
        "Goldman Sachs International",
    ),
    "JPMorgan": ("J.P. Morgan", "JP Morgan Securities", "JPM"),
    "Morgan Stanley": ("Morgan Stanley & Co LLC", "Morgan Stanley & Co"),
    "BofA Securities": ("Bank of America", "BofA", "Bank of America Merrill Lynch"),
    "Citi": ("Citigroup", "Citigroup Global Markets Inc"),
    "Evercore": ("Evercore Inc", "Evercore ISI", "Evercore Group LLC"),
    "Barclays": ("Barclays Capital Inc",),
    "Centerview Partners": ("Centerview", "Centerview Partners LLC"),
    "Wells Fargo": ("Wells Fargo Securities",),
    "Jefferies": ("Jefferies LLC",),
    "UBS": ("UBS Securities LLC",),
    "Lazard": ("Lazard Freres & Co LLC", "Lazard Ltd"),
    "Deutsche Bank": ("Deutsche Bank Securities Inc",),
    "RBC Capital Markets": ("RBC",),
    "Rothschild & Co": ("Rothschild",),
    "Moelis": ("Moelis & Co", "Moelis & Company", "Moelis & Company LLC"),
    "Nomura": ("Nomura Securities",),
    "Allen & Company": ("Allen & Co", "Allen & Co LLC", "Allen & Company LLC"),
    "BNP Paribas": (),
    "PJT Partners": ("PJT", "PJT Partners Inc", "PJT Partners LP"),
    "Houlihan Lokey": ("Houlihan Lokey Capital Inc",),
    "Lincoln International": ("Lincoln International LLC",),
    "William Blair": ("William Blair & Company", "William Blair & Co"),
    "Piper Sandler": ("Piper Sandler & Co",),
    "Raymond James": ("Raymond James & Associates", "Raymond James Financial Inc"),
    "Stifel / KBW": (
        "Stifel",
        "KBW",
        "Keefe, Bruyette & Woods",
        "Keefe, Bruyette & Woods (A Stifel Company)",
        "Keefe, Bruyette & Woods (KBW), a Stifel company",
    ),
    "Guggenheim Securities": ("Guggenheim", "Guggenheim Securities LLC"),
    "Macquarie": ("Macquarie Capital", "Macquarie Group Limited", "Macquarie Group"),
    "Qatalyst Partners": ("Qatalyst", "Qatalyst Group", "Qatalyst Group LP"),
    "Perella Weinberg Partners": ("Perella Weinberg", "PWP"),
}


def _key(label):
    return re.sub(r"[.\s]+", "", label.casefold())


_NAMES = {
    _key(name): firm for firm, aliases in FIRMS.items() for name in (firm, *aliases)
}


def identify(label: str | None) -> set[str]:
    """Resolve entire credits. A single unidentified co-adviser excludes the page."""
    if not label:
        return set()
    if name := _NAMES.get(_key(label)):
        return {name}
    # Try whole names before treating punctuation inside a name as a separator.
    for sep in re.finditer(r"[,;/]|\s+(?:and|&)\s+", label, re.IGNORECASE):
        left = _NAMES.get(_key(label[: sep.start()]))
        if left and (right := identify(label[sep.end() :])):
            return {left, *right}
    return set()
