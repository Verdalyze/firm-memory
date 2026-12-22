# When should design memory return no example?

Exploratory ingestion study, 22 December 2026. All sources open. Autonomous generation remained paused. This measures whether an existing page can be linked to the same analytical role in an earlier issue. A blank slide has no observed geometry or body text to query. No banker preference or independent generation score follows from this test.

## A failure that a single similarity score concealed

Houlihan Lokey's Q3 2026 cybersecurity update has two adjacent pages with almost identical organization. Both contain two volume charts and a transaction table. On page 18 the title is “Cybersecurity M&A Activity”. On page 19 it is “Cybersecurity Financing Activity”. The PDF splits the qualifying phrase from the first word. The original single-span reader extracted only “Cybersecurity” for both. The visual signals then favored the wrong page for M&A.

I reviewed both source pages and their text coordinates. Rejoin only nearby spans on the title baseline at a similar point size. Preserve tokens such as M&A. Score title words separately from words in the middle 20–88% of the page. Return a candidate only when each channel has a unique winner above its own floor and both winners coincide. A score average can hide disagreement. Keep the two votes separate for review. The signals share the same document and are correlated.

## Results

Calibration used the six [Morgan Stanley roles](design-history-replay.md) from 2022–26. For each signal its floor is strictly above the highest wrong-role score after deleting the correct page from each prior issue. This makes zero false accepts on calibration uninformative. Transfer uses the same floors. The page counts are repeated observations from four publications by four firms. The series are the useful comparisons. Do not treat the rows as independent draws.

| Series | Later pages | Original three-way mean correct | Mean false accepts with target removed | Separate winners correct | Separate winners wrong | Separate winners false accepts with target removed |
|---|---:|---:|---:|---:|---:|---:|
| Morgan Stanley fixed income, calibration | 24 | 24 | 0 | 24 | 0 | 0 |
| Houlihan Lokey cybersecurity | 42 | 40 | 11 | 42 | 0 | 0 |
| Lincoln chemicals | 15 | 15 | 0 | 14 | 0 | 0 |
| JPMorgan earnings, subsequent check | 24 | 24 | 7 | 24 | 0 | 0 |

The sole abstention with a correct candidate available was Lincoln's Q4 2024 market update, the quarter of the portrait to landscape switch. Heading overlap preferred the market update. The body vocabulary was closer to the prior valuation schedule (.521 versus .431). Replacing that heading with the prior valuation title induced a wrong answer even with both checks. This same failure appeared under both first-alternative and closest-body swaps. The two swaps are correlated. Never infer approval or file access from recognition.

### What each signal contributed

- On the 81 transfer queries, the text placement grid alone falsely accepted 57 cases with the right role removed. Grayscale ink alone accepted 27. Their mean accepted 47. Adding the single-span heading reduced this to 18.
- Joining the heading alone correctly recognized all 81 intact pages but accepted four absent cases and failed every first-alternative swap. Body alone accepted 64 absent cases. Taking the smaller of both scores still accepted 39. Separate winners accepted none of the absent cases.
- After removing distinctive target heading words using the known alternatives, separate winners recovered two of 81 transfer cases and declined 79. This is a substantial coverage cost. Word removal uses the role key and is a stress condition only. It cannot be used as an inference step.
- The extra JPMorgan test originally covered Q2 to Q3. Adding Q1 to Q2 tests actual reordering. Q1 contains a regulatory exhibit on page 5 that disappears next quarter. The same-page baseline matches only three of those twelve Q2 roles. Both quarters have similar vocabulary and layout.

### Additional pages outside the role list

Screen every non-cover page outside the selected roles in the later cybersecurity and chemicals books against the preceding issue's selected roles. Of 192 cybersecurity pages, 37 could not supply the required title or body features. None of the 155 scored pages returned a candidate. Of 35 chemicals pages, 14 returned a transaction match. Reading the visible title text found 16 transaction continuations. All 14 matches were continuations. Misses were Q4 2024 p. 9 and Q3 2025 p. 11. The other pages have no comprehensive role key. These counts measure coverage, without a claim that every abstention was appropriate.

## Method and replay

[scripts/role_transfer.py](../../scripts/role_transfer.py) specifies exact page keys and chronological order. The 21 editions contain 134 selected source pages including the extra regulatory distractor. There are 105 primary comparisons across 17 transitions. Each query sees the immediately previous issue only. Three original signals are 24 × 24 text occupancy Jaccard, grayscale overlap by cell after rasterizing to 240 × 240, and first-span token Jaccard. We tried all seven nonempty subsets, then joined titles, then body words and separate decisions after inspecting errors. Each signal is in [0,1]. The minimum channel score and averaged scores get their own calibrated floors. Compared only within series. The swaps replace extracted heading tokens, leaving the original page geometry unchanged.

Use the [adviser file ledger](adviser-template-history.md) and [earlier history replay](design-history-replay.md). JPMorgan originals are [Q1](https://www.jpmorganchase.com/content/dam/jpmc/jpmorgan-chase-and-co/investor-relations/documents/quarterly-earnings/2026/1st-quarter/ba305358-f754-4f76-a59d-5278b3bcf99a.pdf), [Q2](https://www.jpmorganchase.com/content/dam/jpmc/jpmorgan-chase-and-co/investor-relations/documents/quarterly-earnings/2026/2nd-quarter/9e8f3cef-bd2a-4140-b50f-83c4fba3f23c.pdf) and [Q3](https://www.jpmorganchase.com/content/dam/jpmc/jpmorgan-chase-and-co/investor-relations/documents/quarterly-earnings/2026/3rd-quarter/2b5b9a7e-a968-4985-94ad-5fa949a08d1c.pdf). The Q1 extension initially passed an extra grid argument and stopped. Correcting the call produced identical output twice. Source hashes and numeric candidate scores remain local. The two publication additions came after method selection. The results remain exploratory.

Search on 22 December 2026 covered document template retrieval, layout similarity and DocSim, plus issuer earnings presentations. [Patil et al., READ, CVPR Workshops 2020](https://openaccess.thecvf.com/content_CVPRW_2020/papers/w34/Patil_READ_Recursive_Autoencoders_for_Document_Layout_Generation_CVPRW_2020_paper.pdf) uses typed bounding-box matching. The current study uses much cheaper occupancy summaries. We did not transfer that paper's metrics or visual preferences. Only contemporary original publications inform the design observations.

```sh
uv run --offline --no-project --with 'pymupdf>=1.25,<1.27' python -m scripts.role_transfer
PYTHONPATH=src:. .venv/bin/python -m pytest -q tests/test_role_transfer.py
```

For the secondary sweep, run the following in the same PyMuPDF environment from the repository root.

```python
import fitz, json
from scripts.role_transfer import *
rows=json.load(open(ROOT/"design-history/role-scores.json"))
cal=[v for row in rows if row["series"]=="fixed" for v in row["cases"]["absent"].values()]
floors=[threshold([v[k] for v in cal]) for k in (0,3)]
for series in ("cyber","chemicals"):
 roles,books=REGISTRY[series]
 previous=[]
 counts=[0,0,0]
 for issue,(path,pages) in enumerate(books):
  digest=sha256(path.read_bytes()).hexdigest()
  with fitz.open(path) as doc:
   if previous:
    for n in range(2,len(doc)+1):
     if n in pages:continue
     counts[0]+=1
     try:t=features(doc[n-1],series,"other",issue,digest)
     except (ValueError,IndexError):counts[1]+=1;continue
     choice=consensus(diagnostics(t,previous)["present"],*floors)
     if choice:
      counts[2]+=1
      print(issue,n,choice)
   previous=[features(doc[p-1],series,r,issue,digest) for p,r in zip(pages,roles)]
 print(series,counts)

```
