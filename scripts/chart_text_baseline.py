"""Geometric plot proposals from unordered word rectangles. Python 3."""
import json
import sys
from statistics import median


def detect(page):
    scale = page["aspect"]
    words = sorted(set((l*scale, t, r*scale, b) for l, t, r, b in page["words"]
                       if 0 <= l < r <= 1 and 0 <= t < b <= 1))
    proposals = []
    # Short labels with consistent height and right edge suggest a value axis.
    ticks = [w for w in words if w[2]-w[0] <= 5*(w[3]-w[1])]
    for left, top, right, bottom in ticks:
        h = bottom-top
        y = (top+bottom)/2
        below = [w for w in ticks if abs(w[2]-right) <= .24*h
                 and .82*h <= w[3]-w[1] <= 1.22*h and w[1] > bottom]
        below.sort(key=lambda w: w[1]+w[3])
        for second in below:
            step = (second[1]+second[3])/2-y
            if step > 9*h:
                break
            if step < 1.25*h:
                continue
            axis = [(left, top, right, bottom), second]
            for w in below:
                if abs((w[1]+w[3])/2-y-len(axis)*step) <= min(.24*step, .48*h):
                    axis.append(w)
                    step = ((w[1]+w[3])/2-y)/(len(axis)-1)
            depth = (len(axis)-1)*step
            if len(axis) < 3 or depth < 5*h:
                continue
            base = y+depth
            # Look just below the low tick for a run of category labels.
            labels = [w for w in words if w[0] >= right-.4*h
                      and base+.15*h <= w[1] <= base+2.6*h
                      and .6*h <= w[3]-w[1] <= 6*h]
            ends = [w[2] for w in words if right < w[2] < right+6*depth
                    and y < w[1] < base and w[3]-w[1] <= 1.5*h]
            for seed in labels:
                if seed[0]-right > .85*depth:
                    continue
                row = [w for w in labels if abs(w[1]-seed[1]) < .45*h
                       and w[0] >= seed[0] and w[2]-right <= 6*depth]
                run = []
                for w in row:
                    if run and w[0]-run[-1][2] > max(4*h, .56*depth):
                        break
                    run.append(w)
                if len(run) < 3:
                    continue
                width = run[-1][2]-right
                if width < max(7*h, .53*depth):
                    continue
                centers = [(w[0]+w[2])/2 for w in run]
                spacing = median([v-u for u, v in zip(centers, centers[1:])])
                margin = min(max(0, seed[0]-right), spacing/2, 3*h)
                # A dense rectangular grid is more likely to be a table.
                aligned = sum(any(abs(end-w[2]) < .25*h for w in run) for end in ends
                              if end <= run[-1][2]+h)
                if aligned > .57*len(run)*len(axis):
                    continue
                score = len(axis)*width**.5*depth**.5*(1+min(10, len(run))*.05)
                box = (max(0, min(w[0] for w in axis)-.2*h)/scale,
                       max(0, top-.25*h), min(1, (run[-1][2]+margin+.3*h)/scale),
                       min(1, max(w[3] for w in run)+.25*h))
                proposals.append((score, box))
    boxes = []
    for _, box in sorted(proposals, reverse=True):
        if all(overlap(box, other) < .35 for other in boxes):
            boxes.append(box)
    return dict(id=page["id"], boxes=boxes,
                reason="regular tick column and adjacent label row" if boxes
                else "no supported tick column and label row")


def overlap(a, b):
    def area(w):
        return (w[2]-w[0])*(w[3]-w[1])
    return (max(0, min(a[2], b[2])-max(a[0], b[0])) *
            max(0, min(a[3], b[3])-max(a[1], b[1])) / min(area(a), area(b)))


if __name__ == "__main__":
    for line in sys.stdin:
        print(json.dumps(detect(json.loads(line)), allow_nan=False))
