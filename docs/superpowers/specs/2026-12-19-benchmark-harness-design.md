# Step 2: Benchmark harness and judging page

## Why
Step 3 must show that a benchmark pack makes AI slides better than no pack. That needs a repeatable measurement first: real deal facts in, a model's slide out, compared with the slide the banker actually filed, scored four separate ways (ADR 0005).

## Goals
- **Tasks.** A task is one analytical slide from a filed board book (football field, DCF, trading comps, precedent transactions, premia paid, and similar). It holds:
  - the deal facts: the matching "Opinion of <bank>" / "Summary of Financial Analyses" section of the proxy or information statement, cut out as text;
  - the answer key: the banker's slide image and its step 1 JSON;
  - a brief: deal name, audience (board or special committee), and the slide's type. The answer slide's title and text are never shown to the generating model, because they leak the message.
- **Generate.** A model (Claude Haiku, Sonnet or Opus through the user's subscription, with an optional style pack later) turns facts + brief into one 16:9 HTML slide, rendered to PNG with headless Chrome.
- **Judge.** A model judge produces the four scores, never blended:
  1. *Banker-grade* (after GDPval): the judge sees the candidate and the real slide unlabelled and in random order, and answers better / as good as / worse. Each pair is judged twice with the order swapped; disagreement counts as a tie. Wins and ties are reported separately.
  2. *Not AI-looking*: the judge sees one slide at a time, real and AI mixed, and gives the probability it is AI-made plus the tells it saw (checklist after Wikipedia's "Signs of AI writing", plus our own visual tells, labelled as hypotheses). The target is the same rate as real slides.
  3. *Content* (after APEX): each task has 10–15 binary, self-contained criteria (numbers tie to the facts, sources cited, ranges and methods right, logic holds). Score = share of criteria met. The first rubric draft is written by a model from the facts and the real slide; a human edits and approves it before it counts.
  4. *Design flaws* (after SlideAudit): the judge counts flaws per slide from a fixed category list with descriptions. The real slide is judged too, as a baseline.
- **Judging page.** A local page (`firm-memory judge`) shows the same blind pairs and single slides to a human, records the same four answers, and stores them. A report gives judge-vs-human agreement next to human-vs-human agreement, as GDPval does.
- **Report.** `firm-memory report` prints, per model and per pack, the four scores with counts and simple 95% intervals.

## Non-goals
- Whole-deck generation. Decks run 100–300 slides; slide tasks are cheaper and are what the proxy facts actually cover.
- PowerPoint output. The judge compares rendered images; a PPTX renderer (LibreOffice is installed) can replace HTML later behind the same "render to PNG" step.
- A public leaderboard and model-vs-model comparisons beyond running the same tasks with another `--model`.
- The style pack itself (step 3).

## Anti-goals
- Leakage: the generator must never see the answer slide, its title or its text.
- Blended scores.
- Tasks, rubrics, outputs or judgements committed to git. They live under `corpus/` (ignored). Rubrics and judgement data are private assets (ADR 0006); the format and code are public.

## Approaches
- **Chosen: slide tasks, HTML slides rendered by headless Chrome, judged by headless Claude.** No new dependency, runs on the subscription, and the image comparison is what a human sees.
- PowerPoint output via python-pptx + LibreOffice: closer to real use, but a new dependency and a slower, flakier render for no gain in what is measured now.
- Fully automatic section cutting with heuristics: the proxy research found every heading repeated 2–4 times (table of contents, summary, cross-references) and bank-specific heading styles, so a human picks the start and end headings per task and the tool cuts by them.

## Design
- **Facts document.** `firm-memory proxy --deals N` finds, for each 13E-3 accession, the latest DEFM14A/DEFM14C/PRER14A/PRER14C/PREM14A/PREM14C filed by the same CIK on or after the 13E-3 date (from `data.sec.gov/submissions/CIK##########.json`). If none, it falls back to the largest `(a)(1)`/`(a)(2)` exhibit in the same accession (Greenfire's circular). It saves the text, with block tags turned into newlines and entities unescaped, as `corpus/edgar/<accession>/proxy.txt` with its source URL. Same rate limit and User-Agent as step 1.
- **Task file.** `firm-memory task new --slide <slide.json> --start "<heading>" --end "<heading>"` writes `corpus/bench/tasks/<id>.json`. The facts are the longest span from any occurrence of the start heading to the next end heading (this skips table-of-contents hits). It also drafts the rubric with a model and marks it `approved: false`.
- **Generate.** `firm-memory bench run --model sonnet [--pack <file>]` → `corpus/bench/runs/<run>/<task>.html|.png`. Rendering: Chrome `--headless --screenshot --window-size=1600,900`.
- **Judge.** `firm-memory bench judge <run>` writes `judgements.jsonl` with one line per (task, score kind, judge, order). The judge is `claude -p --model sonnet` with only the Read tool, the same lockdown as step 1.
- **Human page.** `firm-memory judge` serves a page on localhost only, with Python's `http.server`. Items come from a run, are shuffled, show no file names, and answers are appended to `corpus/bench/human.jsonl`.
- **Tests.** Section cutting (TOC hit vs body), proxy picking from a saved submissions JSON, judge-output parsing, order swapping and tie rule, score aggregation, and the page's answer endpoint. Network, Chrome and `claude` calls are not exercised in unit tests.

## Calls settled after the builder check (author's calls, open to correction)
- **Blindness despite different looks.** The generator gets a neutral banker template: white page, dark navy, a source footnote line, a page number and a "Confidential" footer, no logo. Its PNG is resized to the real slide's pixel size and saved as JPEG at similar quality. Every judge prompt says to ignore logos, branding and image quality and to judge only what a banker would change. The real slide is not masked; masking logos reliably is a project of its own. The report states this limit.
- **Human judges.** Two raters to start: the author, then the Natixis adviser. The page asks for a rater name, stores it on every answer, and serves the same items to both so agreement can be measured. Humans answer only the banker-grade pair and the AI-made guess. Rubrics and flaw counts are checked by editing the task file, and the page has no rubric editor.
- **What a run is.** One run = one model + one pack (or none) + one generation per task, with metadata in `run.json`: model, pack, judge model, date, task ids. Judging resumes by skipping keys already in `judgements.jsonl`. The report pools runs with the same model and pack. Intervals are bootstrapped over tasks.
- **Unapproved rubrics.** The content score is skipped for a task until its rubric has `approved: true` (`firm-memory task approve <id>` after editing). The report shows "n tasks pending rubric".
- **Judge model.** A separate `--judge` setting, defaulting to Sonnet, recorded in every judgement line. When the judge and the generator are the same model, the report flags it as possible self-preference.

## Left to the builder
Module split, prompt wording (basic defaults in the repo; tuned versions are private), the visual-tell list beyond the cited text tells, the exact flaw category list (start from SlideAudit's confirmed categories), the interval method, CSS of the page.
