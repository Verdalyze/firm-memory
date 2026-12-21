"""Offline diagnostic of two-draft selection on the archived GPT replication."""
from statistics import mean

import json

from scripts.h25_chatgpt import ROOT, RUNS, MODEL, analysis


def choose(scores, margin):
    delta = round(scores[1] - scores[0], 10)
    if delta == 0 or abs(delta) < margin:
        return None
    return int(delta < 0)


def evaluate(pairs, margin):
    gains = []
    for first, replay in pairs:
        best = choose(first, margin)
        if best is not None:
            gains.append([round(p[1-best] - p[best], 10) for p in (first, replay)])
    return dict(selected=len(gains), reversed=sum(b < 0 for a, b in gains),
                tie=sum(b == 0 for a, b in gains),
                apparent_gain=mean(a for a, b in gains) if gains else None,
                replay_gain=mean(b for a, b in gains) if gains else None)


def archive():
    rows = []
    for run, repeat in json.loads((ROOT/'results.json').read_text())['runs']:
        pair = [analysis.per_task(ROOT, name, MODEL) for name in (run, repeat)]
        for name, table in zip((run, repeat), pair):
            if {p.stem for p in (RUNS/name).glob('*.jpg')} != set(pair[0]) or table.keys() != pair[0].keys():
                raise ValueError('Candidate or rating set mismatch')
        for task in pair[0]:
            if (RUNS/run/f'{task}.jpg').read_bytes() != (RUNS/repeat/f'{task}.jpg').read_bytes():
                raise ValueError('Changed image')
        rows.append(pair)
    if [len(pair[0]) for pair in rows] != [35, 28, 35, 27]:
        raise ValueError('Unexpected historical coverage')
    return rows


if __name__ == '__main__':
    rows = archive()
    for route, i in [('html', 0), ('native', 1)]:
        common = sorted(rows[i][0].keys() & rows[i+2][0].keys())
        for metric in ('ai_candidate', 'ai_real'):
            paired = [[[rows[j][p][t][metric] for j in (i, i+2)] for p in (0, 1)] for t in common]
            for margin in (0, .05, .1, .2):
                print(route, len(common), metric, margin, evaluate(paired, margin))
    common = set.intersection(*(set(row[0]) for row in rows))
    for i in (0, 1):
        for p in (0, 1):
            for tasks in [common, rows[i][0].keys() & rows[i+2][0].keys()]:
                ai, preference = {}, {}
                for t in sorted(tasks):
                    x, y = [[rows[j][k][t]['ai_candidate'] for j in (i, i+2)] for k in (p, 1-p)]
                    m = choose(x, 0)
                    if m is None:
                        continue
                    ai.setdefault(t[:20], []).append(y[1-m] - y[m])
                    pair = [rows[j][1-p][t]['pair'] for j in (i, i+2)]
                    preference.setdefault(t[:20], []).append(pair[m] - pair[1-m])
                values = list(map(mean, ai.values()))
                omitted = [mean(values[:j]+values[j+1:]) for j in range(len(values))]
                print('route, selection pass, tasks, deals, gain, leave-one-out, pair',
                      i, p, len(tasks), len(ai), mean(values), min(omitted), max(omitted),
                      mean(map(mean, preference.values())))
