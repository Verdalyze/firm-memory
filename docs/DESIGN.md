# Design

Firm Memory learns how an advisory firm wants its work done, then makes that standard available inside the AI tools the firm already uses. Vocabulary is in [GLOSSARY.md](../GLOSSARY.md); decisions and their reasons are in [docs/adr](adr/).

## What it learns from

- **Finals** set the foundation: what good looks like.
- **Edits between versions** and **review comments** carry the taste: what reviewers change in a junior's draft, and why.
- Every edit counts, weighted by its **edit grade**, from five factors:
  - who made it;
  - whether it survived to the final version;
  - whether a comment explained it;
  - how often it recurs;
  - how recent it is.
- An edit seen once becomes a low-weight hint, not a rule.
- The weights are visible to the admin and can be changed.

Each deck is read at four layers:

1. **Visual**: grid, fonts, colour roles, chart types.
2. **Storyline**: section order and slide types.
3. **Writing**: action titles, number formats, footnotes and sources.
4. **Analysis**: valuation methods, how ranges are shown, and in what order.

The result is a **house standard**: readable rules with exemplars, a firm-wide default, and optional **partner layers**. A **visual library** catalogues each visual by purpose and data shape. When a team drafts new content, it suggests visuals the firm already uses alongside ones that are new to it.

## Safety model

Everything that touches raw content runs inside the firm ([ADR 0001](adr/0001-only-the-approved-standard-leaves-the-firm.md)).

- **Anonymiser**: a stdlib anonymiser today (Presidio or a small local model may be added later as optional extras), plus the admin's list of client names and codenames. Figures become placeholders or ranges. Anything uncertain goes to review.
- **Export approval**: an admin approves each export of the house standard, seeing every rule and exemplar and the change from the last one. Every export is logged.
- **Permissions**: exemplars are served only to people who could already open the matter they came from.

## Pipeline

```
Sources ──► Parse ──► Edits & comments ──► Grade ──► Rules + exemplars ──► Anonymise ──► Approve ──► Export
(local folder,   (native Office:                                                               (Skill, ChatGPT/Copilot
 later MS Graph)  Docling + XML readers)                                                         instructions, MCP server)
```

The firm's own files are always parsed in their native Office formats ([ADR 0002](adr/0002-parse-native-office-files.md)). The standard is exported as readable rules, never as a fine-tuned model ([ADR 0003](adr/0003-readable-standard-not-fine-tuning.md)).

## Benchmark pack

For firms without history, or as a starting point: a standard learned across several large banks from public material ([ADR 0004](adr/0004-learn-conventions-across-banks.md)). The main source is board books filed with the SEC, about 25 deals a year. They are filed as slide images and read with a vision parser.

## Benchmark

**Task**: give a model a real deal's facts, then compare its board book with the one the banker filed. Four separate scores ([ADR 0005](adr/0005-benchmark-scores-stay-separate.md)):

| Score | Question | Method borrowed from |
|---|---|---|
| Banker-grade | Would a banker pick it over the real deck? | OpenAI GDPval, blind pairwise |
| Not AI-looking | Can a judge tell it is AI-made? (target: chance) | AI-tell checklist + blind guess |
| Content | Do numbers tie, are sources cited, does the logic hold? | Mercor APEX rubrics |
| Design flaws | How many layout and design flaws? | PPTEval, SlideAudit |

Judgements come from a small local page that shows two outputs side by side, in random order and unlabelled. A model judge scores every run, and humans judge a sample to keep it calibrated. A public leaderboard will follow. Firm-specific benchmarks stay inside each firm.

## Build order

1. EDGAR harvester and vision parsing
2. Benchmark harness and judging page
3. Benchmark pack, shown to beat no pack
4. Firm ingestion from a local folder (PowerPoint first)
5. Anonymiser and export approval
6. MCP server and visual library
7. Microsoft Graph connector

## What is not in this repo

Tuned prompts, default edit-grade weights, the curated benchmark pack and judgement data ([ADR 0006](adr/0006-tuned-assets-not-in-repo.md)).
