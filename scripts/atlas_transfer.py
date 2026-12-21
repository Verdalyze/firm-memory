"""Rebuild screened investor visual candidates and audit transfer of the deal detector."""
import json
from pathlib import Path

from scripts.visual_atlas import RULES

ROOT = Path("corpus/research/investor")
OUT = Path("corpus/research/atlas")
# Each section uses the source PDF stem and one-based page numbers.
SCREEN = {
    "Stacked bars": {
        "full-presentation": [5, 7, 9, 10, 11, 12, 16, 36, 38, 43, 44, 45, 46, 47, 63, 66, 67, 89, 90, 95, 113, 114, 115, 121, 124],
        "BofAInvestorDay_FullPresentation_ADA": [32, 44, 51, 84, 87, 95, 100, 117, 127, 128, 147, 168, 169, 192, 193, 236, 258, 283, 286, 289, 291],
        "services": [3, 4, 6],
        "markets": [3, 7, 9, 12],
        "banking": [3],
        "wealth": [3],
        "us-consumer-cards": [3, 4],
        "financial-overview": [4, 5, 7, 13, 16, 19, 24],
        "global-banking-and-markets": [11, 15, 16],
        "platform-solutions": [13],
    },
    "Bars": {
        "full-presentation": [14, 19, 57, 60, 90, 92, 93, 94, 95, 96, 97, 98, 100, 118, 121, 124, 134, 135, 137, 141],
        "BofAInvestorDay_FullPresentation_ADA": [28, 30, 31, 35, 37, 38, 44, 46, 48, 58, 82, 86, 95, 98, 99, 100, 102, 114, 117, 119, 120, 121, 123, 128, 129, 131, 132, 134, 147, 150, 170, 171, 172, 174, 191, 192, 195, 220, 223, 232, 236, 239, 240, 242, 243, 254, 258, 260, 263, 281, 282, 284, 288, 292, 296, 297],
        "services": [3, 6, 7, 11],
        "markets": [3, 10, 13, 16],
        "banking": [3, 8, 15],
        "wealth": [3, 7, 8, 10, 15],
        "us-consumer-cards": [3, 8, 9, 15],
        "financial-overview": [3, 6, 7, 15, 17],
        "asset-and-wealth-management-js": [5, 6, 7],
        "global-banking-and-markets": [8, 13, 14],
        "platform-solutions": [6],
    },
    "Waterfall": {
        "full-presentation": [9, 12, 32, 33, 38, 42, 53, 91, 134],
        "BofAInvestorDay_FullPresentation_ADA": [75, 87, 88],
        "markets": [17],
        "banking": [16],
        "wealth": [16],
        "financial-overview": [10, 14, 18],
    },
    "Time series": {
        "full-presentation": [9, 14, 37, 52, 56, 59, 65, 96, 121],
        "BofAInvestorDay_FullPresentation_ADA": [32, 43, 59, 60, 191, 192, 263, 293, 294],
        "markets": [5, 12],
        "banking": [3, 12],
        "us-consumer-cards": [9, 13],
        "asset-and-wealth-management-js": [6],
    },
    "Scatter plot": {
        "full-presentation": [15, 101],
        "markets": [11],
    },
    "Sensitivity analysis": {
        "full-presentation": [18],
    },
    "Logo grid": {
        "full-presentation": [95],
        "BofAInvestorDay_FullPresentation_ADA": [125, 274],
        "us-consumer-cards": [11],
    },
    "Area chart": {
        "BofAInvestorDay_FullPresentation_ADA": [16, 263, 287, 292, 296],
        "platform-solutions": [10, 11, 12],
    },
    "Share of total": {
        "full-presentation": [126, 127],
        "BofAInvestorDay_FullPresentation_ADA": [24, 70, 96, 102, 108, 120, 180, 185, 201, 205, 260, 281, 293, 295],
        "services": [6],
        "markets": [4, 6, 7],
        "financial-overview": [6, 13],
    },
    "Geographic map": {
        "full-presentation": [137],
        "BofAInvestorDay_FullPresentation_ADA": [33, 54, 96, 113, 131, 146, 167, 184, 214, 215, 216, 217, 218, 235, 237, 275],
        "markets": [6],
        "asset-and-wealth-management-js": [2],
    },
    "Milestone timeline": {
        "full-presentation": [123],
        "BofAInvestorDay_FullPresentation_ADA": [231, 253],
        "markets": [14],
        "financial-overview": [2],
    },
    "Paired bars": {
        "BofAInvestorDay_FullPresentation_ADA": [80, 205, 290],
        "global-banking-and-markets": [18],
    },
    "Alternatives matrix": {
        "BofAInvestorDay_FullPresentation_ADA": [74],
        "platform-solutions": [4],
    },
}


def screened():
    result = {}
    for form, sections in SCREEN.items():
        if form not in RULES:
            raise ValueError(form)
        for section, numbers in sections.items():
            for n in numbers:
                path = ROOT / f"{section}-{n}.jpg"
                if not path.is_file():
                    raise FileNotFoundError(path)
                result.setdefault(str(path), []).append(form)
    return result


def audit(result):
    import cv2
    import numpy as np
    from concurrent.futures import ThreadPoolExecutor
    from scripts.atlas_pixels import FORMS, classify, model, read, scores

    cv2.setNumThreads(1)
    paths = [ROOT / r["image"] for r in json.loads((ROOT / "pages.json").read_text())]
    with ThreadPoolExecutor(6) as pool:
        z = np.stack(list(pool.map(read, paths)))
    cache = np.load(OUT / 'pixel-features.npz')
    metadata = [Path(p).with_suffix('.json') for p in cache['paths']]
    x = cache['features'][[p.is_file() for p in metadata]]
    labels = [classify(json.loads(p.read_text())['chart_types']) for p in metadata if p.is_file()]
    y = np.array([[f in row for f in FORMS] for row in labels])
    for name, start in [('both', 0), ('shape', 64)]:
        predictions = scores(model(x[:, start:], y), z[:, start:])
        for i, form in enumerate(FORMS[:2]):
            actual = np.array([form in result.get(str(path), []) for path in paths])
            for cutoff in (.3, .5, .7):
                guess = predictions[:, i] >= cutoff
                print(name, form, cutoff, 'matched', (guess & actual).sum(),
                      'proposed', guess.sum(), 'screened', actual.sum())


if __name__ == '__main__':
    import sys
    result = screened()
    OUT.mkdir(exist_ok=True, parents=True)
    (OUT / 'investor_forms.json').write_text(json.dumps(result, indent=2))
    print(len(result), sum(map(len, result.values())))
    if '--audit' in sys.argv:
        audit(result)
