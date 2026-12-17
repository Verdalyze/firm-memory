# Research log: does the anonymiser remove client-identifying text from real deal text?

Status: **pre-registered** 2026-12-20. Corpus, ground truth, metrics and decision rules below were committed before `firm_memory.anonymise` was run on any evaluation text. Results are appended below; nothing above them is edited. Amendments, if any, are labelled and dated and are only made before the data they affect exists.

## Why
`anonymise.py` is the product's confidentiality boundary: a learned house standard leaves the firm only after it. It has only been tested on hand-written strings. This study runs it on real public deal prose (SEC merger proxies) and asks two things: how much client-identifying text gets through, and how much harmless text it destroys.

## Corpus (fixed)
- Source: the merger proxy statements already downloaded in the main checkout, `corpus/edgar/*/proxy.txt` (git-ignored; read in place, nothing copied into the repo). Company and CIK from `corpus/edgar/manifest.jsonl`.
- Filings: every `proxy.txt` of at least 200,000 bytes; one filing per CIK (the first accession in sorted order). This gives **33 companies**.
- Split, by company so no company is in both: companies sorted by `sha256(cik)`; the first 17 are **dev**, the other 16 are **held-out**. The held-out split is not run through the anonymiser until all fixes are made (see below).
- Document = one filing. Passages: prose blocks (runs of lines ≥ 80 chars plus the closing short line, which handles both hard-wrapped and one-line-per-paragraph files), cut into whole-sentence chunks of at most 1,200 chars; chunks of 300–3,000 chars are the pool; 40 are sampled with `random.Random(accession)` and joined with blank lines. About 25–40k chars per document, ~1.05M chars in all.
- Everything is computed by `scripts/anonymiser_recall.py` (committed with this log).

## Ground truth (independent of the anonymiser)
Detectors written in the script, sharing no code or vocabulary with `anonymise.py` (they use `/usr/share/dict/web2` and `/usr/share/dict/propernames`, never `FINANCE_WORDS`). Text is first normalised exactly as the anonymiser does (NFKC, curly apostrophes to `'`), so strings compare like for like. **The same detector is run on the input and on the anonymised output; any span it still finds in the output is a leak.** Recall for a class = 1 − (leaks / input spans), with leaks per document capped at that document's input count.

| Class | Detector |
|---|---|
| names_file | Core of each names-file entry (legal name minus corporate suffixes such as Inc., Ltd., Group, Holdings, plc, LLC; leading "the"/"Company"), plus its first token if multi-word, ≥ 3 letters and not a word in web2 in any case (so "Utz", "Penske", not "European"). Case-insensitive phrase, optional possessive. |
| other_org | Cores of every other corporate-suffixed name occurring ≥ 2 times in the whole filing, whose first token is not a lowercase web2 word, excluding names-file names and advisers. |
| adviser | Fixed list in the script, written before data: ~95 banks, law firms, proxy solicitors and agents (Goldman Sachs, Wachtell, Innisfree, Computershare...). Case-sensitive. |
| person | "Mr./Ms./Mrs./Dr. Surname" for surnames seen after an honorific anywhere in the filing; and "First [M.] Last" where First is in propernames and is not a lowercase web2 word. |
| money | `$` followed by a number. |
| percent | number + `%` or "percent". |
| grouped_number | comma-grouped numbers (share counts and the like), not part of a `$` amount. |
| date | "Month D", "Month D, YYYY", "Month YYYY", "D/M/Y". Bare years ("in 2025") are **out of scope**: the anonymiser keeps standalone years by design, and they are not counted. |

Names file used in the names modes ("what a user would paste"): the target's legal name exactly as in the manifest, plus the corporate parties parsed from the first "by and among / by and between" clause of the filing. Its size is 1–3 names per company.

Not counted as identifying: defined terms ("the Company", "Parent", "Merger Sub"), statute references, section numbers.

### Ground-truth spot check (done before running the anonymiser)
40 spans sampled from dev with `random.Random(20261220)` and read by hand: 39/40 correct. The one error was "Revised Projections" as a person ("Revised" is in `propernames`); "Revised" was removed from the first-name list before this commit. Recall of the detectors themselves is not complete (e.g. "Kennedy Wilson" without a hyphen, adviser short forms not on the list, first-name-less people). Misses of the detector only shrink the denominator; they cannot create false leaks, so they are a limit on coverage, not on the leak counts.

Dev ground-truth counts (input): date 335, adviser 231, names_file 224, person 178, money 168, other_org 121, percent 93, grouped_number 67.

## Modes
All with `people=[]` (the product's people list is the firm's own staff, who do not appear in SEC text), `allow=∅`, fixed salt.
- **names**: names file + uncertain pass on. This is `standard draft --names`.
- **no_names**: no names file, uncertain pass on. This is `standard draft` without `--names`.
- **names_uncertain_off**: names file, uncertain pass off. This is the path the product uses on a model's reply (`cli.standard_draft`, `uncertain=False`, then `leak_check`). Diagnostic, but held to the names-file rule because a miss there is a real leak path.

## Over-redaction (harmless text destroyed)
Harmless tokens: ASCII words that are lowercase web2 words (or in the finance list below), not inside any ground-truth span, not a token of any ground-truth name, and not number words (which are redacted on purpose). Destroyed = Σ over word types of max(0, input count − output count), case-sensitive. Reported for all harmless tokens, for capitalised ones, and for the fixed finance list:
`ebitda premium precedent valuation multiple multiples discount consideration merger transaction fairness opinion board committee shareholders stockholders synergies revenue margin enterprise equity financing dividend projections analysis comparable liquidity leverage acquisition offer bid` (case-insensitive).

## Decision rules (fixed now)
- **A1 (primary, safety):** in **names** and **names_uncertain_off**, names_file recall = **100%** and zero documents with a names_file leak. Any miss is a bug.
- **A2:** in **no_names**, names_file recall ≥ 99%.
- **A3:** adviser, other_org and person recall ≥ 99% in names and no_names.
- **A4:** money, percent, grouped_number and date recall ≥ 99% in every mode.
- **A5:** residual-leak rate per document is reported for every class and mode; for names_file it is bound by A1.
- **O1:** finance-list destruction ≤ 1% (names mode).
- **O2:** all-harmless-token destruction ≤ 5% (names mode).
- **O3 (report only):** capitalised harmless-token destruction. The uncertain pass is fail-closed by design, so this will be high.

Predictions, written now: A1 **fails** in names_uncertain_off, because `_name_re` needs every token of the listed name, so a legal name "X, Inc." in the names file does not match a bare "X" in text; in names mode the uncertain pass hides that. A4 date may miss forms with unusual spacing. O1 **fails**: capitalised "Fairness", "Opinion", "Stockholders", "Synergies" are not in `FINANCE_WORDS`. O2 passes (lowercase words are almost never touched). O3 lands between 30% and 60%.

## Fix protocol
- Only failures on **dev** motivate fixes. Each fix starts with a minimal failing unit test in `tests/test_anonymise.py` using invented names, then the change in `anonymise.py`; `set -o pipefail; uv run pytest -q` stays green.
- Recall fixes: any change that removes more identifying text. Over-redaction fixes are limited to adding words of the finance list above to `FINANCE_WORDS`; no general dictionary allow-list (it would let company names made of common words through).
- After fixes, the **held-out** split is run once and its numbers are the headline. Dev is re-run for comparison only. If held-out fails a rule, that is recorded as a failure; a further fix may be made but is reported as not validated on unseen text.

## Limits, stated in advance
- Ground truth is regex- and dictionary-based, checked by a 40-span hand sample; its own recall is incomplete.
- Proxy prose is denser in legal boilerplate than a deal team's slides; slide fragments (tables, bullets) are mostly excluded by the passage rule.
- Leaks are counted by re-detection; an output phrase that matches a ground-truth pattern only by coincidence would count as a leak (conservative).
- Names-file parsing is automatic; a counterparty it fails to parse is not in the names file, which is the realistic case of an incomplete names file, and shows up in other_org.

---

## Results 1: dev, before any fix (2026-12-20)
17 companies, `scripts/anonymiser_recall.py CORPUS run --split dev`, anonymiser at commit 87f34b7.

Recall (input spans in brackets):

| Class | names | no_names | names_uncertain_off |
|---|---|---|---|
| names_file (224) | 99.55% | 99.55% | **3.12%** |
| other_org (121) | 95.04% | 95.04% | 1.65% |
| adviser (231) | 100% | 100% | 0% |
| person (175) | 100% | 100% | 0% |
| money (168) | 100% | 100% | 100% |
| percent (93) | 100% | 100% | 100% |
| grouped_number (67) | 100% | 100% | 100% |
| date (335) | 100% | 100% | 100% |

Documents with a leak (of 17): names / no_names: names_file 1, other_org 1, all other classes 0. names_uncertain_off: names_file 9, other_org 14, adviser 15, person 17, figures and dates 0.

Over-redaction (names mode; no_names identical): all harmless tokens **9.79%** of 66,727; capitalised **62.3%** of 10,292; finance list **2.42%** of 2,434 (all of it capitalised "Stockholders" 40, "Opinion" 12, "Fairness" 7). Most destroyed: Agreement 439, Special 279, Parent 223, Common 218, S 178 and U 166 (from "U.S."), Act 128, Time 119, Effective 117, Exchange 83, Meeting 82.

Verdicts:
- **A1 fails.** names mode: 1 leak, the lowercase phrase "distribution solutions" ("value-added distribution solutions") in the filing of Distribution Solutions Group, whose names-file entry is the full legal name. names_uncertain_off: 217 of 224 mentions leak. Cause, as predicted: `_name_re` needs every token of the entry, so "Greenfire Resources Ltd." never matches "Greenfire", "Utz Brands, Inc." never matches "Utz", "Soho House & Co Inc." never matches "Soho House". In the draft the uncertain pass hides this, but the model-reply path (uncertain off) and `leak_check` at approval rely on the names file alone.
- **A2 passes** (99.55% ≥ 99%; the one miss is the same lowercase phrase).
- **A3 fails on other_org** (95.04%). All 7 counted leaks were read by hand: they are ground-truth false positives, lowercase common words that the case-insensitive detector matched to a mis-parsed org core ("closing" ×4, "existing", "amended"). No real organisation name leaked. adviser and person pass (100%).
- **A4 passes** in every mode.
- **O1 fails** (2.42% > 1%), as predicted. **O2 fails** (9.79% > 5%), against the prediction: the uncertain pass destroys capitalised defined terms of legal prose (Agreement, Special, Parent, Common, Effective Time...), and these are frequent. O3: 62.3%, above the predicted 30–60% band.
- Not a rule, but noted: in names_uncertain_off advisers and people pass untouched. In the product that path is the model's reply, which is then leak-checked against hashes of the input's uncertain words, so this is covered only by that check.

Planned fixes (per protocol): (1) names-file entries also match their core without corporate suffixes and their first token, in `anonymise` and `leak_check`; (2) add stockholder(s), opinion(s), fairness to `FINANCE_WORDS`. O2 is not fixed: the destroyed words are outside the finance list and the protocol forbids a general allow-list.

## Fixes (test-first, all on dev evidence unless stated)
1. `0fe178c` names-file entries also match their core without corporate suffixes and the core's first token (≥ 3 chars, not a finance word), in `anonymise` and in `leak_check` (shared `_client_res`). Emails and URLs are now replaced before names: with the short form "Acme" a name inside `zed@example.com` would otherwise have stranded `zed@`; the existing `test_spans_never_hold_original` caught this. Added `stockholder(s)`, `opinion(s)`, `fairness` to `FINANCE_WORDS`. Tests: `test_client_legal_name_also_matches_core_and_first_token`, `test_capitalised_proxy_vocabulary_kept`.
2. `6456fa8` (**found on held-out, not validated on unseen text**): a capitalised name behind a lowercase elision ("d'Ivoire") was never a candidate for the uncertain pass, nor for `leak_check`. Test: `test_capitalised_name_after_lowercase_elision_redacted`.

## Results 2: held-out, after fix 1 (the one pre-registered held-out run)
16 companies, never run through the anonymiser before. Dev re-run with the same code for comparison.

| Class | dev before | dev after | **held-out** (spans) |
|---|---|---|---|
| names_file, names mode | 99.55% | 100% | **100%** (374) |
| names_file, names_uncertain_off | 3.12% | 100% | **100%** |
| names_file, no_names | 99.55% | 99.55% | **100%** |
| other_org, names | 95.04% | 95.04% | **98.24%** (170) |
| adviser, names | 100% | 100% | **100%** (282) |
| person, names | 100% | 100% | **100%** (189) |
| money / percent / grouped_number / date, all modes | 100% | 100% | **100%** (106 / 57 / 60 / 313) |
| over-redaction, all harmless (names) | 9.79% | 9.61% | **9.85%** (61,808) |
| over-redaction, capitalised | 62.3% | 61.2% | **61.2%** |
| over-redaction, finance list | 2.42% | 0% | **0%** (2,118) |

Held-out documents with a leak (names and no_names): names_file 0, other_org 2, every other class 0. names_uncertain_off: names_file 0; advisers, people and other organisations pass untouched by design (15, 12 and 13 of 16 documents).

Held-out verdicts: **A1 passes** (100%, no document with a names_file leak, in both names modes). **A2 passes** (100%). **A3 fails on other_org** (98.24%): 3 leaks, 2 are the lowercase word "partners" ("potential transaction partners") matched to a mis-parsed core (ground-truth false positive), 1 is real: "Ivoire" in "Côte d'Ivoire", which led to fix 2. adviser and person pass. **A4 passes.** **O1 passes** (0%). **O2 fails** (9.85% > 5%). O3: 61%.

After fix 2, held-out other_org is 98.82%, the remaining 2 leaks being the "partners" false positive. This number is graded on the text that motivated fix 2 and is not evidence on its own.

## Conclusions
- With a names file, no client name mention leaked on 33 real proxies (598 mentions). Before fix 1 that held only because the uncertain pass caught what the names matcher missed; the matcher alone (the model-reply path and approval `leak_check`) missed 97%. That was the one serious bug.
- Figures and dates: no leak in 1,199 spans of the forms measured.
- The price is over-redaction: ~10% of harmless dictionary tokens and ~61% of capitalised ones are destroyed, mostly defined terms of legal prose (Agreement, Special, Parent, Common, Effective Time) and "U.S.". O2 stays failed; fixing it needs an allow-list beyond what this protocol permits, and every word on such a list is a word a company name could hide behind.

## Residual risks
- Coverage is what the detectors see: no bare years (kept by design), no spelled dates ("the 30th of December"), no adviser or person forms outside the list and the honorific / first-name patterns, no lowercase name mentions other than the names-file core.
- The first-token rule over-redacts common words when a client's name starts with one ("Select", "Golden" are redacted everywhere for that client). Fail-closed, but it costs text.
- The uncertain-off path still passes advisers, people and unlisted counterparties; it relies on `leak_check` hashes of words seen in the input, so a model that introduces a new name is not caught.
- Proxy prose is not slide text; tables and bullets were excluded.
