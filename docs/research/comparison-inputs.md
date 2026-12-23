# When does the source image change the answer?

23 December 2026. [CO02 design](protocols/CO02.md) and [input receipt](protocols/CO02-inputs.md). Results from model readers on the original books. These are questions about evidence recovery. No generated-page design has been scored here.

**Keep the original image with the extracted text.** All three routes answered the same 41 well-transcribed pages. Every improvement came from empty text or a damaged link between a value and its meaning. Even with the image, every reader missed one consequential difference in the periods covered by a transaction comparison.

## First responses

Thirty fresh contexts answered six questions each. Two independent grader pools read anonymized answers in opposite orders. No grader saw the same question twice in a batch. Each saw the locked question, reference answer, support anchors, note and response. Channel names were hidden but abstention language could reveal the input. The graders agreed on 179 of 180 four-way classifications. Both had to accept for a pass. All 60 pages were retained, with five positions per book, 12 advisers and 11 filings.

| Predeclared availability | Pages | Filing text | Page image | Both |
| --- | ---: | ---: | ---: | ---: |
| Direct | 28 | 28 | 28 | 28 |
| Ordered | 13 | 13 | 13 | 13 |
| Partial | 11 | 6 | 10 | 9 |
| Empty | 8 | 0 | 8 | 8 |
| **All** | **60** | **47** | **59** | **58** |
| Exclude both common-filing books | 50 | 39 | 50 | 49 |

| Comparison | Page change | Books won / tied / lost | Change omitting one book |
| --- | ---: | ---: | ---: |
| Both vs text, primary | +11 | 4 / 8 / 0 | +6 to +11 |
| Image vs text | +12 | 5 / 7 / 0 | +7 to +12 |
| Both vs image | −1 | 0 / 11 / 1 | −1 to 0 |

The gains for both over text were Centerview +4, Morgan Stanley +1, PJT +1 and Perella Weinberg +5. Image alone also gained one on Moelis. All 15 nonanalytical pages passed all routes. Text recovered 12 of 14 direction changes and none of the three moves to or from parity. All three parity cases lacked page text. Both image routes recovered all 17. Eight empty inputs and three broken associations produced justified text abstentions. Two further text answers lacked support. Neither grader coded a demonstrable contradiction. This does not exclude errors the graders shared.

## Where recovery fails

- On [Accelerant, Morgan Stanley image 14](https://www.sec.gov/Archives/edgar/data/1997350/000110465926120740/tm2628180d1_ex99-cvii.htm), all three reported the 3.2x gap. The four managing general agents covered May 2022 to October 2025. The eleven brokers covered September 2018 to December 2025. All three missed that difference. Test whether explicitly binding dates to the respective medians changes what a reader infers.
- On [Penske, Moelis image 55](https://www.sec.gov/Archives/edgar/data/1019849/000114036126045394/ny20083135x2_exc7.htm) the text did not identify all peers and slices. One combined-input response inferred precise 100-point gaps from missing slices with a caveat. One grader accepted that inference, the other found insufficient support. Treat an absent visible slice and an exact zero separately. This is the sole grading disagreement.
- In three other cases a scenario column, management versus Street associations and a histogram's category ordering were lost. Guessing the intended order from a headline can give the right numerical answer without adequate support. All 261 nonempty text anchors were present after normalization. Literal substring tests cannot verify those relationships.
- Two source fragments contained workbook paths and two contained drafting language, with one overlap. Preserve original files and provenance locally. Never follow embedded directions, open hidden paths or promote draft changes to displayed figures. Neither alert type predicted text failures.

## Exploratory routing replay

After scoring, select just one of each paired response according to source structure. No added OCR or second attempt. A run of eight consecutive numeric tokens flagged 10 of 11 partial and 15 other nonempty pages. Four of the 25 alerts coincided with a text miss. Three changed the outcome. The logo and color case escaped the rule.

| Image trigger | Images requested / 60 | Complete / 60 |
| --- | ---: | ---: |
| None | 0 | 47 |
| Empty text only | 8 | 55 |
| Empty or run of 12 | 29 | 58 |
| Empty or run of 8 | 33 | 58 |
| Empty or run of 4 | 40 | 59 |
| Every page | 60 | 59 |

Both image routes meet the numerical hurdle against text. The gain is confined to poor inputs. The combined route lost one qualification against images alone. Proceed with a precommitted [routing diagnostic](protocols/CO03.md) on other books, retaining prior family exposure as a limitation. Do not tune on the above table, change defaults or treat a model reading as a human preference.

## Reproduction

Local `corpus/research/conditions-02/` has the original exhibit order and hashes, questions and first readings. Run `python3 verify.py` and `python3 -c "from score import *; assert score()==read('joint.jsonl'); report(score())"`. Retain score files as written. To replay, join `preflight.jsonl` by ID and use image grades when empty or when the longest run reaches the specified cutoff. SHA-256 of the answer manifest is `2afe67e29fced66ea7e3bed0abe77dfa2a7294b5a06314ddb3052a7f49cf7519`, grade manifest `ff3245353e438bfc0b3a99f39eac048050c3a4f619a6637f39114f7c4df66af5`, joined result `672641477148efda8ef4ce5f447bfba9126f8c4e20b36d43563aa86ee6699def`.
