# Why the two H25-GPT failure counts differ

The [historical replay](../2026-12-21-render-replay.md) and [16:9 stress test](../2026-12-22-soho-native.md) measure different outcomes. I replayed all 70 saved GPT native specs in a 2 × 2 diagnostic. I changed only the aspect ratio and whether a failed receipt check blocks output. I used the frozen renderer at 893d154. The receipt checker and package helper have no changes from that commit at the time of this replay. All 55 successful packages matched every archived part byte for byte at the historical page shape. All 15 failure messages matched exactly.

| Conditions | Failed valuation ranges / 24 | Failed tables / 46 | Failed attempts / 70 |
| --- | ---: | ---: | ---: |
| Source aspect, receipts required | 10 | 5 | 15 |
| Source aspect, render only | 10 | 3 | 13 |
| 16:9, receipts required | 12 | 5 | 17 |
| 16:9, render only | 12 | 3 | 15 |

The unchanged total of 15 between the first and last rows hides **four attempts that changed status**. Every change comes from one deal. The stress report's 47 saved table cases include a separate demo. This comparison includes only the 46 H25-GPT tables.

- Soho House, `0001140361-25-035726-ny20055352x2_ex16-ciislide9`. Both attempts render at 1600 × 1236, the benchmark conversion of the 1056 × 816 source. At 1600 × 900 the first attempt cannot fit the precedent transaction premia label within 0.80 × 0.24 inches. The second cannot fit the discounted cash flow label within 0.43 × 0.24 inches. Both pass the receipt checker.
- Soho House, `0001140361-25-035726-ny20055352x2_ex16-ciislide18`. Both table attempts fit either shape. The first fails validation on an unsupported floor expression and the second on round. A render-only success gives no reason to bypass financial validation.

The remaining 66 attempts retained their status in every condition. Report both page shape and validation stage beside every coverage denominator. Neither result estimates the effect of changing aspect ratio on unseen deals. No archived input, output or judge score changed.

## Offline reproduction

Run with the project interpreter from the repository root on the same checked-out source and trusted local archive. Requires macOS sips. The four flags in order correspond to the table rows, with 1 indicating failure. Only the frozen local renderer is loaded from Git. Temporary packages are discarded.

```python
import json,subprocess,tempfile
from collections import Counter
from pathlib import Path
from zipfile import ZipFile
from firm_memory import spec
from firm_memory.generate import real_size
frozen = {'__package__':'firm_memory'}
exec(subprocess.check_output(['git','show','893d154:src/firm_memory/render_pptx.py']),frozen)
root = Path('corpus/bench/h25-chatgpt')
counts = Counter()
for i in [1,3]:
    folder=root/'bench/runs'/(root/f'{i}-native/run.txt').read_text().strip()
    errors={r['task']:r['error'] for r in map(json.loads,(folder/'failures.jsonl').read_text().splitlines())}
    for f in sorted(folder.glob('*.spec.json')):
        t=f.name.removesuffix('.spec.json')
        task=json.loads((Path('corpus/bench/tasks')/(t+'.json')).read_text())
        data=json.loads(f.read_text())
        layout=data['slides'][0]['layout']
        w,h=real_size(Path('corpus')/task['slide'])
        checked=spec.check(data,task['facts'])
        results=[]
        for height in [round(1600*h/w),900]:
            with tempfile.TemporaryDirectory() as temp:
                out=Path(temp)/'deck.pptx'
                try:
                    frozen['render'](data,out,(1600,height))
                    msg=None
                except (ValueError,TypeError) as e:
                    msg=f'{type(e).__name__}: {e}'
                results += ['ValueError: spec failed its checks after one repair: '+'; '.join(checked[:10]) if checked else msg,msg]
                if len(results)==2:
                    assert errors.get(t)==results[0],(t,errors.get(t),results[0])
                    if not results[0]:
                        with ZipFile(out) as a,ZipFile(folder/(t+'.pptx')) as b:
                            assert a.namelist()==b.namelist() and all(a.read(n)==b.read(n) for n in a.namelist())
        flags=tuple(int(bool(x)) for x in results)
        counts[layout,flags]+=1
        if len(set(flags))>1:
            print(i,t,layout,w,h,flags, [str(x)[:90] for x in results])
print(counts)
```
