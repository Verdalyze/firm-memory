# When does a second layer of information help?

December 22, 2026. Exploratory revision of [Kestrel](kestrel-design.md), a fictional acquisition. The same public references informed both design and evaluation. This is a development set. It cannot establish performance on new clients.

## Decision checks

* The proposal separates seller and buyer multiples and links each to the earnings reconciliation. The forecast places 2023–25 results and the 2026 estimate beside 2027–31. Unavailable historical cash flows stay empty.
* At 78% utilization the 120 technicians have only 480 spare hours in 2027. At 77% two more people are required. The new capacity exhibit relates hours per person to the aggregate schedule. It replaces two native charts with editable marks and tables. The marks require regeneration if the model changes.
* The DCF exposes terminal reliance and both price spreads for each of 15 cases. The range chart isolates the effect of removing savings while retaining integration spending. The 35 return scenarios show the dollar change needed at closing. A 6.5x exit gives 17.7% at the bid, requiring a $0.54m cut. The calendar now specifies who verifies each condition and what happens if it fails.
* In the [independent staffing case](kestrel-independent.md), a two-quarter test can pay out prematurely. The $1m payment has a closing value of $0.718184m. Six additional technicians in 2027 and 2029–31 imply a ceiling of $62.589699m. That supports at most $821,097 at year-end 2028 above $62m at closing. If utilization returns to 2026 levels from 2029 the extra headcounts are 6, 0, 7, 7 and 8. The ceiling falls to $61.840595m. Cutting only the contingent payment cannot solve that case. Passing both quarters is an assumption. Annual headcount cannot verify the test.

## Composition review

Three OpenAI contexts judged 14 anonymously named renders before seeing the key. All accepted 294, 588, 605, 629 and 658. All rejected 255, 632 and 965. The other six split. Two failures separated small tables by large blank bands. One forced text into narrow columns. Judges grouped 320/588 and 193/493 by layout despite differences in quality. Their votes are correlated and provide no human acceptance rate. Do not reject every gap or require extra content to fill space.

## Measurement

Use the build instructions in the design study with kestrel-v3 as the directory. Build the 20-page book and set STAFFING=1 with FINAL=Hiring-sensitivity for the companion. Preserve the prior exports. Run the following with the presentation runtime Python, Tesseract and Poppler available.

```sh
python -m scripts.kestrel_compare --round3
python -m scripts.kestrel_micro_audit corpus/research/kestrel-v2/final/Kestrel-Board.pdf
python -m scripts.kestrel_micro_audit corpus/research/kestrel-v3/final/Kestrel-Board.pdf
```

At 1200 pixels wide, the median recognized body word height across seven matched interiors moved from 11.5 to 10.5 pixels against 9.5 in the references. The rule-only negative control produced no words. Lower-band word counts changed direction at confidence thresholds 45 and 75, so we dropped annotation counts as a target. The 2-to-1 pixel change in the difference of medians overstates the gain. Mean absolute paired error moved from 1.57 to 1.43 pixels at confidence 45 in the first pass. Page 17 alone went from an exact height match to 1.5 pixels too small.

On a second render we increased the sensitivity figures and reserved bold for the selected row and column. The page 17 gap fell to 0.5 pixels at both confidence levels. Final mean absolute paired error was 1.29 pixels at both thresholds. Four pages improved against v2, two held and one regressed. This is an OCR diagnostic, not a preference measure.

After freezing the composition votes we received the key. All three unanimous rejects failed the strict composition filter and four of five unanimous accepts passed. Agreement with the majority was only 8/14. Use these tests for triage, with a separate reader check for ranking. The two near-identical valuations 320/588 are the same content, whereas 193/493 repeat a layout across different material. Count both forms of repetition separately.

The case still uses hand-coded layouts and shared design references. The portable change is a question in the agent brief about what a reader would lose if a detail disappeared. Its effect on unseen deals remains unmeasured. The next test should randomize that question on new briefs, keep the evidence constant and ask reviewers to recover the decision, its basis and the exception before revealing the treatment.
