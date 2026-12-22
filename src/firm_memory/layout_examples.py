"""Reviewed public layout observations. Source ledger in docs/research/layout-examples.md."""

import json

from .reference_firms import FIRMS

# Public IDs allow local audit without sending publisher names, document text or financial data.
EXAMPLES = [
    (
        "Lincoln International",
        "peer_table",
        "wide",
        {
            "id": "R01",
            "page_pt": [960, 540],
            "heading_pt": 28,
            "heading_face": "Garamond Bold",
            "left_pt": 18,
            "column_heading_pt": 9,
            "data_pt": 8,
            "pitch_pt": 20.3,
            "layout": "Group periods under shared metric headings. Use thin horizontal rules and one tinted summary row.",
            "check": "Keep the sample count next to each peer group. Identify the statistic used for the summary.",
        },
    ),
    (
        "William Blair",
        "peer_table",
        "portrait",
        {
            "id": "R02",
            "page_pt": [612, 792],
            "heading_pt": 10,
            "heading_face": "Source Sans Pro Bold",
            "left_pt": 41,
            "column_heading_pt": 8,
            "data_pt": 8,
            "pitch_pt": 11.7,
            "layout": "Repeat a segment stub above each peer group and close each group with separate mean and median rows.",
            "check": "Align historical and forecast periods separately. Calculate summaries from that segment alone.",
        },
    ),
    (
        "William Blair",
        "precedents",
        "portrait",
        {
            "id": "R03",
            "page_pt": [612, 792],
            "data_pt": 8,
            "pitch_pt": 15,
            "layout": "Give the target and buyer columns more row depth than the trading table. Reserve a narrow final column for verified mandates.",
            "check": "Leave mandate status unspecified unless documented. Keep announcement and closing dates distinct.",
        },
    ),
    (
        "Lincoln International",
        "market_overview",
        "wide",
        {
            "id": "R04",
            "page_pt": [960, 540],
            "method_width_fraction": 0.18,
            "row_break_pt": 278,
            "layout": "Place index methodology in a left column. Align a movers table, quarterly return bars, rebased time series and valuation bars in a 2 by 2 grid.",
            "check": "Use the same constituent population and rebase date. The source font could not be verified.",
        },
    ),
    (
        "Piper Sandler",
        "rank_history",
        "letter_landscape",
        {
            "id": "R05",
            "page_pt": [792, 612],
            "heading_pt": 24,
            "heading_face": "Times New Roman Bold",
            "left_pt": 43,
            "split_pt": 483,
            "data_pt": 10,
            "year_pt": 8,
            "layout": "Put volume inside each bar and rank above it. Align the current ranking table on the right. Connect the highlighted row to a separate historical comparison row.",
            "check": "Label any trailing period explicitly. Confirm population and ranking basis before comparing positions.",
        },
    ),
    (
        "Evercore",
        "market_overview",
        "letter_landscape",
        {
            "id": "R06",
            "page_pt": [792, 612],
            "heading_pt": 21,
            "heading_face": "Verdana Bold",
            "left_pt": 43.2,
            "panel_heading_pt": 9,
            "unit_pt": 6,
            "column_starts_pt": [37.3, 409.2],
            "layout": "Pair a stacked volume history with paired category bars. Put geographic distribution and vintage composition below on the same grid.",
            "check": "Print a denominator on each exhibit. Use a map only for geographic data and a ring only for exhaustive shares.",
        },
    ),
    (
        "Evercore",
        "market_drivers",
        "letter_landscape",
        {
            "id": "R07",
            "page_pt": [792, 612],
            "heading_pt": 21,
            "heading_face": "Verdana Bold",
            "left_pt": 43.2,
            "panel_heading_pt": 11,
            "layout": "Use about two thirds of the page for adjacent beginning balances and stacked period volumes. Explain drivers by segment in the remaining column.",
            "check": "Do not stack a balance with a period flow. Anchor the growth calculation to the indicated series and dates.",
        },
    ),
    (
        "Lazard",
        "scenario_ranges",
        "a4_landscape",
        {
            "id": "R08",
            "page_pt": [842.04, 595.32],
            "heading_pt": 22,
            "heading_face": "EB Garamond Regular",
            "left_pt": 38.3,
            "layout": "Align two ranges per category on one numeric scale. Label endpoints directly. Use a hatched extension for a separate conditional case and diamonds for point estimates.",
            "check": "Define the condition and distinguish it from the base range. Omit unsupported cases.",
        },
    ),
    (
        "Lazard",
        "financing_sensitivity",
        "a4_landscape",
        {
            "id": "R09",
            "page_pt": [842.04, 595.32],
            "heading_pt": 22,
            "heading_face": "EB Garamond Regular",
            "left_pt": 38.3,
            "layout": "Align each scenario column with the cost of capital, equity and debt inputs beneath the plot. Use inline labels and outline the current scenario through the input rows.",
            "check": "Recalculate each scenario using consistent financing assumptions. Stagger coincident values or use a table.",
        },
    ),
    (
        "Deutsche Bank",
        "liquidity",
        "wide",
        {
            "id": "R10",
            "page_pt": [960, 540],
            "heading_pt": 22,
            "left_pt": 34,
            "panel_heading_pt": 20,
            "layout": "Use three aligned columns. In each, place a thin trend strip above a larger comparison. Put composition in the middle and period-end ratios on the sides.",
            "check": "Label absolute headroom and ratio units separately. Tie the composition to its dated total.",
        },
    ),
    (
        "JPMorgan",
        "financial_results",
        "letter_landscape",
        {
            "id": "R11",
            "page_pt": [792, 612],
            "heading_pt": 22,
            "heading_face": "Arial Regular",
            "left_pt": 37.4,
            "data_pt": 9.8,
            "layout": "Use about three fifths of the body for the income statement with period movements. Stack the explanation and a business line reconciliation on the right.",
            "check": "Distinguish reported numbers from period changes. Reconcile any adjusted basis to reported results.",
        },
    ),
    (
        "Perella Weinberg Partners",
        "financial_results",
        "wide",
        {
            "id": "R12",
            "page_pt": [1088.04, 612],
            "layout": "Group quarterly, year-to-date and trailing results by column beside a shaded label column. Separate the point-in-time balance sheet in a horizontal strip below.",
            "check": "State the balance sheet date. Do not add overlapping periods or imply that a point-in-time amount is a flow.",
        },
    ),
    (
        "Evercore",
        "sector_coverage",
        "standard",
        {
            "id": "R13",
            "page_pt": [720, 540],
            "heading_pt": 18,
            "heading_face": "Calibri Bold",
            "left_pt": 16.6,
            "layout": "Show the former categories on the left. Split each into corresponding subcategories on the right using consistent colors. Put explicit totals below.",
            "check": "Use this for classification changes only. The rectangle areas carry no financial magnitude.",
        },
    ),
    (
        "Perella Weinberg Partners",
        "capital_bridge",
        "wide",
        {
            "id": "R14",
            "page_pt": [1088.04, 612],
            "layout": "Use stacked closing balances at dated intervals. Float each signed movement from the preceding level and put the reported total above each balance. Label categories below.",
            "check": "Reconcile changes to reported totals and check the component sums separately. Flag rounding differences. Keep interim dates explicit.",
        },
    ),
    (
        "Barclays",
        "segment_mix",
        "letter_landscape",
        {
            "id": "R15",
            "layout": "Arrange metrics in rows and periods in columns. Distinguish a pro forma period by shading. Keep a single segment order for mix, growth and margins. Label small slices outside the ring.",
            "check": "Verify the denominator for every share independently of the center total. Reconcile allocations and flag differences between the schedule and chart. Never count a pro forma alternative as another year.",
        },
    ),
    (
        "Citi",
        "valuation_updates",
        "wide",
        {
            "id": "R16",
            "layout": "Align earlier and later valuation ranges by method on the same scale. Label each date’s price and offer on vertical rules. Keep crossings visible through bars. Explain changed assumptions beside each row.",
            "check": "Separate committee dates from market observation dates. Verify endpoints, medians and benchmark positions by method and date. Distinguish unchanged reference ranges from updated valuation methods.",
        },
    ),
    (
        "JPMorgan",
        "forecast_comparison",
        "wide",
        {
            "id": "R17",
            "layout": "Pair management and consensus columns by period. Align two rows of growth, margin or conversion rates directly below each plot. Keep the case order across metrics.",
            "typography": "Regular upright sentence-case title. Use small bold capitals for metric headings and reserve italic text for the basis line and supporting rates.",
            "check": "Verify the denominator and accounting basis of each rate. Distinguish equal rounded amounts from equal underlying estimates.",
        },
    ),
    (
        "Moelis",
        "unit_economics",
        "letter_landscape",
        {
            "id": "R18",
            "layout": "Show the margin history against the proposed assumption above a peer comparison of profit per unit. Group periods by company and place each growth rate above its group.",
            "typography": "Bold upright title. Keep any existing sector label subordinate and italic. Use compact period labels under each group.",
            "check": "Separate actuals, interim figures and budget. Exclude the interim period from full-year compound growth. Tie each company mark to its own series.",
        },
    ),
    (
        "William Blair",
        "peer_multiples",
        "wide",
        {
            "id": "R19",
            "layout": "Stack trailing and forward multiples in matching peer order. Mark the median across peers only. Group the target's unaffected, current and offer multiples separately by available forecast case.",
            "typography": "Bold upright title and short metric headings above fine rules. Label each bar directly and keep basis notes keyed to the corresponding group.",
            "check": "Recalculate the median for each period without the target. Preserve distinct management and consensus denominators and omit unsupported cases.",
        },
    ),
]

SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "properties": {
        "role": {"type": "string", "enum": sorted({r for _, r, _, _ in EXAMPLES})},
        "canvas": {"type": "string", "enum": sorted({c for _, _, c, _ in EXAMPLES})},
    },
}


def lookup(args):
    for key, value in args.items():
        if key not in SCHEMA["properties"] or value not in SCHEMA["properties"][key]["enum"]:
            raise ValueError("Unknown layout filter")
    matches = [
        dict(example, role=role, canvas=canvas)
        for firm, role, canvas, example in EXAMPLES
        if firm in FIRMS and args.get("role", role) == role and args.get("canvas", canvas) == canvas
    ]
    return json.dumps(
        {
            "use": "Optional public design references. Follow approved house rules first. Measurements use the source page in points. Check fit on export.",
            "examples": matches,
        }
    )
