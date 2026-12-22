"""Exploratory audit of growth and cash conversion on ECLIPSE p14. Run from repo root."""

import hashlib
import json
import re
from pathlib import Path


def growth_check(start, end, periods, published):
    # Nearest $1m endpoints, nearest 0.1 percentage point printed CAGR.
    def pct(a, b):
        return 100 * ((b / a) ** (1 / periods) - 1)

    low, high = pct(start + 0.5, end - 0.5), pct(start - 0.5, end + 0.5)
    return {
        "printed_pct": published,
        "point_pct": round(pct(start, end), 3),
        "compatible": low < published + 0.05 and high > published - 0.05,
    }


def read_rows(text):
    text = " ".join(text.replace(",", "").split())
    if "2025A(1) 2026P(1) 2027P 2028P 2029P 2030P" not in text:
        raise ValueError("Unexpected plan years")
    rows, rates = {}, {}
    for key, label in {
        "revenue": "Revenue",
        "adjusted": "Adjusted EBITDA",
        "ebitda": "EBITDA",
        "ebit": "EBIT",
        "nopat": "Profit After Tax",
        "addback": "(+) D&A",
        "capex": "CapEx",
        "nwc": "Net Working Capital",
        "ufcf": "Unlevered Free Cash Flow",
    }.items():
        pattern = re.escape(label) + r"((?: (?:\(\d+\)|\$?\d+)(?= )){6})"
        if key not in {"addback", "capex", "nwc"}:
            pattern += r" (\d+\.\d)%"
        match = re.search(pattern, text)
        if not match:
            raise ValueError(f"Missing or malformed row: {key}")
        values = [int(v.strip("$)").replace("(", "-")) for v in match[1].split()]
        rows[key] = values
        if len(match.groups()) == 2:
            rates[key] = growth_check(values[0], values[-1], len(values) - 1, float(match[2]))
        text = text[match.end() :]
    return rows, rates


def bridge(rows, index):
    keys = ("nopat", "addback", "capex", "nwc")
    for i in (index - 1, index):
        # Four rounded components and one rounded total each allow half a million.
        residual = rows["ufcf"][i] - sum(rows[k][i] for k in keys)
        if abs(residual) >= (len(keys) + 1) / 2:
            raise ValueError(f"Unreconciled cash flow in column {i}")
    changes = {k + "_change": rows[k][index] - rows[k][index - 1] for k in keys}
    delta = rows["ufcf"][index] - rows["ufcf"][index - 1]
    return dict(
        **changes,
        ufcf_change=delta,
        rounding_change=delta - sum(changes.values()),
        current_residual=residual,
        nwc_cash_flow=rows["nwc"][index],
        nwc_share_pct=round(100 * changes["nwc_change"] / delta, 2) if delta else None,
    )


def audit(text):
    rows, rates = read_rows(text)
    years = {}
    for i, year in enumerate(range(2025, 2031)):
        years[year] = {
            "ufcf_over_adjusted_ebitda_pct": round(100 * rows["ufcf"][i] / rows["adjusted"][i], 2),
            "bridge_usdm": bridge(rows, i) if i else None,
        }
    return {"cagr": rates, "years": years}


def main():
    packet = json.loads(Path("corpus/research/layout-transfer-audit/8.json").read_text())
    page = next(p for p in packet["pages"] if p["number"] == 14)
    image = Path("corpus/edgar/0001193125-26-377697/d75849dex99cviii") / page["image"]
    if hashlib.sha256(image.read_bytes()).hexdigest() != page["sha256"]:
        raise ValueError("Image differs from packet")
    print(json.dumps(audit(page["text"]), indent=2))


if __name__ == "__main__":
    main()
