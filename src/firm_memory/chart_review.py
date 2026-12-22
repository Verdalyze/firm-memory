"""Local change detection for an analyst-reviewed saved range. Receipts are unsigned."""
import argparse
import hashlib
import json
import os
from datetime import date
from pathlib import Path

from .chart_range import read_range


def _snapshot(path, sheet, address, units, timing, as_of):
    if units not in ("fraction", "number", "usd_m") or timing not in ("snapshot", "effective"):
        raise ValueError("Unknown units or date role")
    if not isinstance(as_of, str) or date.fromisoformat(as_of).isoformat() != as_of:
        raise ValueError("Expected YYYY-MM-DD")
    source = Path(path).absolute()
    if source.suffix.lower() != ".xlsx":
        raise ValueError("Expected an Excel workbook")
    rows = read_range(source, sheet, address)
    payload = ["chart-review-v1", str(source), sheet, address, units, timing, as_of, rows]
    digest = hashlib.sha256(json.dumps(payload, separators=(",", ":")).encode()).hexdigest()
    return rows, (digest + "\n").encode()


def capture_review(receipt, path, sheet, address, units, timing, as_of):
    """Write a new local receipt without including worksheet literals or file paths."""
    _, data = _snapshot(path, sheet, address, units, timing, as_of)
    with open(receipt, "xb", opener=lambda name, flags: os.open(name, flags, 0o600)) as stream:
        stream.write(data)


def check_review(receipt, path, sheet, address, units, timing, as_of):
    """Return the exact rows checked so the caller need not read the workbook again."""
    rows, expected = _snapshot(path, sheet, address, units, timing, as_of)
    try:
        with open(receipt, "rb") as stream:
            if stream.read(len(expected) + 1) != expected:
                raise ValueError("Review no longer matches the selected data or context")
    except OSError as exc:
        raise ValueError("Unavailable review receipt") from exc
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("capture", "check"))
    parser.add_argument("path")
    parser.add_argument("--review", dest="receipt", required=True)
    parser.add_argument("--sheet", required=True)
    parser.add_argument("--range", dest="address", required=True)
    parser.add_argument("--units", required=True)
    parser.add_argument("--timing", required=True)
    parser.add_argument("--as-of", required=True)
    args = vars(parser.parse_args())
    capture = args.pop("action") == "capture"
    try:
        (capture_review if capture else check_review)(**args)
    except (OSError, ValueError):
        parser.error("Check the saved range, review settings and receipt file.")
    print("captured" if capture else "matched")


if __name__ == "__main__":
    main()
