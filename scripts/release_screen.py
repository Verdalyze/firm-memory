"""Triage historical H25-GPT HTML candidates before preference ranking. No automatic approval."""
from collections import Counter
import json


def disposition(collision, flags):
    if collision:
        return 'repair'
    if len(flags) != 2:
        return 'incomplete'
    return 'inspect' if any(flags) else 'review_evidence'


def main():
    from layout_audit import ROOT, audit, judgments, warning
    from research_blindspots import classify

    home = ROOT / 'h25-chatgpt'
    queue = []
    for run in ('0-html', '2-html'):
        folder = home / 'bench/runs' / (home / run / 'run.txt').read_text().strip()
        passes = [judgments(d) for d in (folder, folder.with_name(folder.name + '-rejudge'))]
        rows = audit(folder)
        for tid in (ROOT / 'set-r.txt').read_text().splitlines():
            row = rows.get(tid, {})
            flags, votes = [], []
            for results in passes:
                try:
                    candidate, _, vote = classify(results, tid)
                except KeyError:
                    continue
                flags.append(candidate)
                votes.append(vote)
            state = disposition(warning(row), flags) if row.get('lines') else 'incomplete'
            queue.append(dict(run=run, task=tid, state=state, warnings=sum(flags),
                              unanimous_win=votes == ['better', 'better']))
    print(Counter((r['state'], r['unanimous_win']) for r in queue))
    print('Tasks with a candidate for evidence review:',
          len({r['task'] for r in queue if r['state'] == 'review_evidence'}))
    (ROOT.parent / 'research').mkdir(exist_ok=True)
    (ROOT.parent / 'research/h25-review-queue.json').write_text(json.dumps(queue, indent=2))


if __name__ == '__main__':
    main()
