# Word masking at the draft boundary

Exploratory offline diagnostic, 22 December 2026. No public DOCX was available under `corpus/edgar`. The study uses six synthetic demo memos (three version pairs) plus two copies of one deliberately instrumented Word fixture. The copies have distinct filenames so the recurring edit reaches the two-deliverable rule threshold. They are one test case. No client files, provider calls or approvals were involved.

## What reaches the prompt

The fixture has 20 distinct, invented marker strings. Counts refer to marker types found by case-insensitive substring search. They do not estimate real-world rates. The test uses `ooxml_write.make_docx`, `office.read_office`, local ingestion and `cli.standard_draft`. An in-memory stub captures the exact string passed to the CLI's provider hook and the default provider factory raises if called.

| View | Markers | Interpretation |
|---|---:|---|
| DOCX package | 20 | Includes an account address in people.xml and an instruction in a field |
| Local parsed record | 18 | Both above are absent. Core authors, initials, custom font, hidden text and revisions remain |
| Accepted section text | 6 | Includes the inserted text and a hidden body run. The deletion stays in revision history |
| Masked section, comment and revision text | 8 | Broader input than accepted text. Lowercase aliases absent from the dictionary survive |
| Unmasked example and comment input | 11 | Reconstructed on the same selected edits and comments |
| Earlier CLI after masking and leak check | 5 | Tracked deletion, insertion, resolved comment, hidden comment run and reply |
| Earlier CLI with the five residual aliases supplied | 0 | Oracle check, given the answers |
| Revised CLI with the original two client names | 0 | Known rule patterns and counts only. Empty example and comment inputs |

The earlier capture used revision `561427b`. The post-change CLI SHA-256 was `85c83842421d2284982102857c7effa3db6745a0d4224442c9027ea645c3bb3a`. The offline replay of the earlier free-text inputs matched all three saved sets (11, 5, 0). Six markers removed by ordinary masking included the two known clients, an author mentioned in prose, an email, a date and an amount. The five surviving terms had no dictionary entries or capitalization cues. Resolving a comment or hiding a run with `w:vanish` did not exclude that text from extraction.

All three rule names across the two runs reached the revised prompt. Four demo examples and two instrumented examples still appeared locally. The latter retained both tracked aliases. Treat the local review files as sensitive. This test checks the model prompt only. It does not show that an approved export, source document or stored example is safe to share.

## Structural information

A local count profile preserves four sections, four headings, two tables, eight cells, two tracked revisions, four comments including two replies and 22 accepted runs across both copies. Four runs are bold, two specify a color, four specify Arial and two specify another family. Two explicit sizes are at least 14pt and four are smaller. The profile matches after masking titles and run text while retaining the same structural fields. No arbitrary font or text strings enter these counts. The demo memos have 12 headings and six revisions. These checks cover explicit formatting only.

One client name spans two runs. Joining the original paragraph before masking removed it. Masking each run separately and rejoining restored it. Keep style counts separate from text. Avoid deriving releasable text from individually masked runs.

## Reproduce

Run `.venv/bin/python -m scripts.mask_word_study` and `.venv/bin/python -m pytest -q tests/test_mask_word_study.py`. The local summary is `corpus/research/masking/word/study.json`. Temporary stores contain synthetic data only. The three tests check the input channels, structural retention and captured prompt. This small diagnostic cannot establish protection against reidentification from rare counts or untested Office structures.
