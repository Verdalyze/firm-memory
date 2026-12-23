"""V13 local mixed-document screen. A region proposal never approves reuse of an exhibit."""
from scripts import chart_graphics_baseline as graphics
from scripts import chart_text_baseline as text
from scripts.design_chart_fusion import combine
from scripts.design_chart_history import iou


def geometry(page):
    """Only normalized geometry and path attributes. Never include words or graphic bytes."""
    width, height = page.rect.width, page.rect.height

    def rect(bounds):
        if page.rotation:
            import pymupdf
            bounds = pymupdf.Rect(bounds) * page.rotation_matrix
        return [round(v / dim, 6) for v, dim in zip(bounds, (width, height, width, height), strict=True)]

    common = {"id": None, "aspect": width / height}
    shapes = sorted([*rect(p["rect"]), p["type"], len(p["items"])] for p in page.get_drawings())
    images = sorted(rect(p["bbox"]) for p in page.get_image_info())
    words = sorted(rect(p[:4]) for p in page.get_text("words"))
    return dict(common, paths=shapes, images=images), dict(common, words=words)


def detect(page):
    paths, words = geometry(page)
    g = graphics.detect(paths)["boxes"]
    w = [list(box) for box in text.detect(words)["boxes"]]
    return {"graphics": g, "text": w, "no_images": graphics.detect(paths | {"images": []})["boxes"],
            "agreement": combine(g, w, strict=True) if g and w else []}


def evaluate(proposed, actual):
    from scipy.optimize import linear_sum_assignment

    scores = []
    if proposed and actual:
        grid = [[iou(p, a) for a in actual] for p in proposed]
        ii, jj = linear_sum_assignment(grid, maximize=True)
        scores = [grid[i][j] for i, j in zip(ii, jj, strict=True)]
    return {"expected": len(actual), "proposed": len(proposed), "matched": sum(x >= .5 for x in scores),
            "same_count": len(actual) == len(proposed), "false_page": bool(proposed) and not actual,
            "missed_page": bool(actual) and not proposed,
            "quality": 100*sum(scores) / max(len(actual), len(proposed)) if actual else None}


if __name__ == "__main__":
    import argparse
    import json
    from pathlib import Path

    import pymupdf

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pdf", type=Path)
    parser.add_argument("pages", type=int, nargs="+", help="one-based PDF positions")
    args = parser.parse_args()
    with pymupdf.open(args.pdf) as doc:
        for p in args.pages:
            if p < 1 or p > len(doc):
                parser.error("PDF page out of range")
            print(json.dumps(dict(page=p, arms=detect(doc[p-1])), sort_keys=True))
