"""A fictional boutique's deck history for `firm-memory demo`. Every firm, company and person here is invented.

The house taste the history teaches, version by version, in every deliverable:
v2 topic titles become action titles and "Key takeaways" boxes go; v3 source footnotes are added;
v4 multiples are written "8.5x", money "€410m" and dates "Mar-2026".
Each matter also has a Word board memo, whose partner edits arrive as tracked changes, and an Excel
valuation model, whose multiples the partner reformats as 0.0"x" after a threaded comment.
"""
import tempfile
from pathlib import Path

from .ingest import _check_store
from .ooxml_write import make_docx, make_xlsx
from .pptx_write import make_pptx

FIRM = "Kestrel Lane Advisory"
ELENA, HUGO, TOMAS, PRIYA = "Elena Varga", "Hugo Lindqvist", "Tomas Brandt", "Priya Okafor"
ROLES = {ELENA: "partner", HUGO: "partner", TOMAS: "associate", PRIYA: "associate"}

MATTERS = [  # (folder, partner, associate, month of v1, facts)
    ("Project Falcon", ELENA, TOMAS, 3, {
        "target": "Halden Robotics", "ebitda": 52, "lo": 8.0, "hi": 9.5,
        "peers": [("Brennick Automation", 9.1), ("Ostrava Motion", 8.4), ("Calloway Systems", 10.2)],
        "deals": [("June", 2025, "Merrow Capital", "Taskline Robotics", 9.8),
                  ("November", 2024, "Vantor Industrial", "Pellis Drives", 8.7)]}),
    ("Project Heron", HUGO, PRIYA, 6, {
        "target": "Corvane Foods", "ebitda": 38, "lo": 7.0, "hi": 8.5,
        "peers": [("Ashgrove Pantry", 7.9), ("Delmore Kitchens", 8.6), ("Riverside Larder", 7.2)],
        "deals": [("April", 2025, "Northwick Partners", "Bramble Bakeries", 8.1),
                  ("September", 2024, "Solent Foods", "Greywater Dairy", 7.4)]}),
    ("Project Osprey", ELENA, PRIYA, 9, {
        "target": "Tessaly Software", "ebitda": 24, "lo": 12.0, "hi": 14.5,
        "peers": [("Quillon Data", 13.8), ("Farrowby Cloud", 12.6), ("Lumen Ridge", 15.1)],
        "deals": [("February", 2025, "Hartwell Equity", "Codexa Labs", 14.2),
                  ("October", 2024, "Pinemoor Capital", "Arclight Ledger", 12.9)]}),
]
# (deliverable, house-taste stage per version); a stage is (action titles, takeaways gone, footnotes, house format)
DELIVERABLES = {"Project Falcon": [("Board Deck", 4), ("Bidder Update", 3)],
                "Project Heron": [("Board Deck", 4)], "Project Osprey": [("Board Deck", 4)]}
STAGES = {4: [0, 1, 2, 3], 3: [0, 1, 3]}
MONTHS = "January February March April May June July August September October November December".split()


def names() -> list[str]:
    """Every invented client, target and counterparty name, for the anonymiser's names file."""
    out = []
    for folder, _, _, _, f in MATTERS:
        out += [folder.split()[-1], f["target"], *(p for p, _ in f["peers"]), *(x for d in f["deals"] for x in d[2:4])]
    return out


def _slides(f: dict, stage: int, month: int) -> list[dict]:
    house = stage >= 3
    x = lambda m: f"{m:.1f}x" if house else f"{m:.1f} x"
    eur = lambda n: f"€{n:,.0f}m" if house else f"€ {n:,.0f} m"
    day = lambda mon, yr: f"{mon[:3]}-{yr}" if house else f"{mon} {yr}"
    asof = day(MONTHS[month - 1], 2026)
    t = lambda topic, action: action if stage >= 1 else topic
    take = (lambda s: [] if stage >= 1 else [f"Key takeaways: {s}"])
    foot = (lambda s: [f"Source: {s}; as of {asof}"] if stage >= 2 else [])
    med = sorted(m for _, m in f["peers"])[1]
    return [
        {"title": t("Valuation summary", f"Both valuation methods are pointing to the same range for {f['target']}"),
         "body": [f"LTM EBITDA of {eur(f['ebitda'])} to {day('December', 2025)}",
                  f"Enterprise value of {eur(f['ebitda'] * f['lo'])} to {eur(f['ebitda'] * f['hi'])}",
                  f"Implied multiple of {x(f['lo'])} to {x(f['hi'])} LTM EBITDA",
                  *take("the valuation looks robust across both methodologies and we believe the range is "
                        "defensible in front of the board and in front of bidders"),
                  *foot("management accounts, company filings")]},
        {"title": t("Trading comparables", "Listed peers are trading close to the top of our proposed range"),
         "body": [*(f"{p}: EV/EBITDA {x(m)}" for p, m in f["peers"]), f"Peer median: {x(med)}",
                  *foot("company filings, broker consensus")]},
        {"title": t("Precedent transactions", "Recent sector deals are supporting a full control premium"),
         "body": [*(f"{day(mo, yr)}: {a} acquired {b} at {x(m)}" for mo, yr, a, b, m in f["deals"]),
                  *take("precedent multiples support our range and show strong appetite from both "
                        "trade buyers and financial sponsors in the sector"),
                  *foot("press releases, deal announcements")]},
        {"title": t("Process timeline", "Process is on track for signing within the next five months"),
         "body": [f"{p}: {day(MONTHS[(month + k) % 12], 2026 + (month + k) // 12)}"
                  for k, p in enumerate(("Information memorandum sent", "First-round bids due",
                                         "Management presentations", "Final bids and signing"), 1)]},
    ]


def _comments(stage: int, partner: str, associate: str, date: str, reply: str) -> list[dict]:
    """The partner's review of this version and the associate's reply, on the slides the next version changes."""
    ask = {0: [(1, "Titles should say what the slide proves. Make them action titles, and drop the takeaways box."),
               (3, "Lose the Key takeaways box, the title should carry the message.")],
           1: [(2, "Every number needs a source and an as-of date under it."),
               (3, "Add the source line here too.")],
           2: [(1, "House style: 8.5x not 8.5 x, money as €410m, dates as Mar-2026."),
               (4, "Dates in our format please (Mar-2026).")]}.get(stage, [])
    done = {0: "Done, rewritten as action titles and takeaways removed.", 1: "Done, footnote added.",
            2: "Done, reformatted throughout."}.get(stage)
    ini = lambda n: "".join(w[0] for w in n.split())
    return [{"slide": s, "author": partner, "initials": ini(partner), "text": text, "date": date, "status": "resolved",
             "replies": [{"author": associate, "initials": ini(associate), "text": done, "date": reply}]}
            for s, text in ask]


def _memo(path, f, partner, associate, month, v):
    """v1: the associate's draft. v2: the partner's tracked changes (house number format, a source line)."""
    who = {"author": partner, "date": f"2026-{month:02d}-20T10:00:00Z"}
    mult = f"Implied multiple of {f['lo']:.1f}x to {f['hi']:.1f}x LTM EBITDA"
    paras = [{"text": "Valuation", "style": "Heading1"},
             f"The proposed range values {f['target']} on {len(f['peers'])} listed peers and two precedent deals.",
             {"text": "", "del": mult.replace("x ", " x ").replace("x LTM", " x LTM"), "ins": mult, **who} if v > 1
             else mult.replace("x ", " x ").replace("x LTM", " x LTM"),
             {"text": "Recommendation", "style": "Heading1"},
             "We recommend the board authorises a sale process on this basis."]
    if v > 1:
        paras.append({"text": "", "ins": "Source: management accounts, company filings", **who})
    props = {"creator": associate, "last_modified_by": partner if v > 1 else associate,
             "modified": f"2026-{month:02d}-{18 + 2 * v:02d}T17:00:00Z"}
    make_docx(path, paras, props)


def _model(path, f, partner, associate, month, v):
    """v1: plain 0.0 multiples. v2: after the partner's threaded comment, multiples shown as 0.0"x"."""
    rows = [["Company", "EV/EBITDA"], *([p, m] for p, m in f["peers"])]
    code = '0.0"x"' if v > 1 else "0.0"
    th = [] if v > 1 else [{"sheet": 1, "ref": "B2", "author": partner, "date": f"2026-{month:02d}-21T09:00:00Z",
                            "text": "Show multiples as 8.5x, our house format.", "done": True,
                            "replies": [{"author": associate, "date": f"2026-{month:02d}-21T15:00:00Z", "text": "Done, reformatted."}]}]
    props = {"creator": associate, "last_modified_by": associate, "modified": f"2026-{month:02d}-{19 + 3 * v:02d}T17:00:00Z"}
    make_xlsx(path, [{"name": "Comps", "rows": rows, "formats": {f"B{r}": code for r in range(2, len(rows) + 1)}}],
              props, threads=th)


def build(out: Path | None = None) -> Path:
    """Write the decks under OUT/decks and return that folder. OUT must be new or empty and outside the repo."""
    out = Path(tempfile.mkdtemp(prefix="firm-memory-demo-")) if out is None else _check_store(Path(out))
    if out.exists() and (not out.is_dir() or any(out.iterdir())):
        raise ValueError(f"{out} is not empty; pick a new folder")
    decks = out / "decks"
    for folder, partner, associate, month, f in MATTERS:
        (decks / folder).mkdir(parents=True)
        for deliverable, n in DELIVERABLES[folder]:
            stages = STAGES[n]
            for v, stage in enumerate(stages, 1):
                day = 2 + 7 * v  # one version a week, reviewed the day before the next one
                props = {"creator": associate, "last_modified_by": associate,
                         "modified": f"2026-{month:02d}-{day:02d}T17:00:00Z"}
                cm = _comments(stage, partner, associate, f"2026-{month:02d}-{day + 5:02d}T09:00:00Z",
                               f"2026-{month:02d}-{day + 6:02d}T15:00:00Z") if v < n else []
                make_pptx(decks / folder / f"{folder} {deliverable} v{v}.pptx", _slides(f, stage, month), props,
                          cm, modern_comments=True)
        for v in (1, 2):
            _memo(decks / folder / f"{folder} Board memo v{v}.docx", f, partner, associate, month, v)
            _model(decks / folder / f"{folder} Valuation model v{v}.xlsx", f, partner, associate, month, v)
    return decks
