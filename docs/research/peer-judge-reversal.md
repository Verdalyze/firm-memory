# When the less accurate chart looks more like the source

Exploratory follow-up, 22 December 2026. We reused the [17 exported Penske comparisons](peer-rebuild.md) after inspecting the errors. The target was exhibit 9, image 057. The single correct export and 16 deliberate challenges share the same rendering code. The three resolutions are repeat measurements of the same files.

**Four of ten stale numbers improved both pixel scores at all three resolutions.** They were Herc and Ryder projected growth and Ryder and United adjusted EBITDA margins. The original uses a taller scale for projected growth. An erroneously high forecast can partly close that geometric gap. Other small reversals are sensitive to rasterization.

Each cell counts how many of 16 incorrect alternatives scored strictly closer to the original than the intact page. Lower loss wins, with no tolerance for tiny differences. This measures the direction of a score, with no claim that bankers perceive those differences.

| Render width | Absolute RGB error | Blurred RGB error | Ink coverage by region |
|---|---:|---:|---:|
| 720 | 7 | 4 | 8 |
| 1,047 | 6 | 4 | 6 |
| 1,500 | 6 | 4 | 6 |

At the source width, plain RGB rewarded dropping the revenue caveat. The coverage grid rewarded both the reordered margin panel and the wrong-logo version. Those two coverage reversals disappeared at 1,500 pixels. Blur retained all four recurrent numeric reversals. This does not evaluate a language model or establish a ranking for design quality.

**Decision for the next design trial.** Verify company assignments, values, dates and qualifications first. Compare spacing and visual fidelity only among surviving candidates. If no candidate survives, return the specific mismatches for review. The existing checks use a manually reviewed answer key for a single page family. A new brief needs its own evidence record.

## Local replay

Run the following from the checkout using the local revision3 exports and Python with Pillow, NumPy and SciPy. Repeat with the pdftoppm scale argument changed from 1047 to 720 and 1500. Images are resized back to the source dimensions before measuring. Negative differences indicate a reversal. The last number measures RGB distance from the correct export.

```python
from pathlib import Path
import io, subprocess
from PIL import Image
import numpy as np
from scipy.ndimage import gaussian_filter
r=Path('corpus/research/export-check/revision3')
ref=Image.open('corpus/edgar/0001140361-26-045394/ny20083135x2_exc9/ny20083135x2_exc9img057.jpg')
def metrics(im):
    a=np.asarray(im.convert('RGB').resize(ref.size),dtype=float)/255
    b=gaussian_filter(a,(6,6,0))
    ink=(a.mean(axis=2)<.75)
    grid=np.array([g.mean() for row in np.array_split(ink,12) for g in np.array_split(row,16)])
    return a,b,grid
target=metrics(ref)
def read(p):
    return metrics(Image.open(io.BytesIO(subprocess.check_output(['pdftoppm','-singlefile','-scale-to','1047','-png',str(p)]))))
def loss(a,b):
    return np.array([abs(x-y).mean() for x,y in zip(a,b)])*100
baseline=read(r/'intact.pdf')
print('intact',loss(target,baseline))
for p in sorted(r.glob('*.pdf')):
    cur=read(p)
    print(p.stem, np.round(loss(target,cur)-loss(target,baseline),6),round(loss(cur,baseline)[0],6))

```
