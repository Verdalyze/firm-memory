"""V12. Combine two local panel proposals or vote for an observed complete arrangement."""
from statistics import fmean

from scripts.design_chart_history import iou, similarity


def combine(graphics, text, *, strict=False):
    from scipy.optimize import linear_sum_assignment

    if not graphics or not text:
        return graphics or text
    if len(graphics) != len(text) or similarity(graphics, text) < 50:
        return [] if strict else graphics
    weights = [[iou(x, y) for y in text] for x in graphics]
    ii, jj = linear_sum_assignment(weights, maximize=True)
    return [[(x + y)/2 for x, y in zip(graphics[i], text[j], strict=True)]
            for i, j in zip(ii, jj, strict=True)]


def vote(history, graphics, text):
    proposals = [p for p in (history, graphics, text) if p]
    if not proposals:
        return []
    means = [fmean(similarity(r, s) for s in proposals) for r in proposals]
    best = max(means)
    return next(p for p, m in zip(proposals, means, strict=True) if best - m <= 1e-9)


def predict(history, graphics, text):
    """History in chronological order, already scoped to the role and strictly earlier."""
    latest = history[-1]["reviewed"] if history else []
    automatic = history[-1]["combined"] if history else []
    return {"graphics": graphics, "text": text, "combined": combine(graphics, text),
            "strict": combine(graphics, text, strict=True),
            "first": history[0]["reviewed"] if history else [], "latest": latest,
            "auto_vote": vote(automatic, graphics, text), "review_vote": vote(latest, graphics, text)}
