# Firm Memory

The language of a tool that learns an advisory firm's quality standard and taste from its deliverables and hands that standard to the AI tools the firm already uses.

## Sources

**Deliverable**:
A finished piece of client work (deck, model, memo) in a Microsoft Office format.
_Avoid_: Document, file, output

**Version**:
One saved state of a deliverable in its history, from first draft to final.
_Avoid_: Revision, iteration

**Edit**:
A change between two versions of the same deliverable, with who made it and when.
_Avoid_: Diff, change, delta

**Review comment**:
A comment or tracked change a reviewer left on a version.
_Avoid_: Note, feedback, markup

**Matter**:
One client engagement; the boundary that client facts may never cross.
_Avoid_: Deal, project, mandate

## What is learned

**Taste**:
What a firm's reviewers consistently want, inferred from their edits and review comments rather than from finals alone.
_Avoid_: Preference, style

**Edit grade**:
The weight an edit carries, from who made it, whether it survived to the final, whether a comment explained it, how often it recurs, and how recent it is.
_Avoid_: Score, confidence

**Rule**:
One readable statement of the standard ("titles state the conclusion"), backed by graded edits and examples.
_Avoid_: Guideline, heuristic

**Exemplar**:
An anonymised excerpt of a deliverable that illustrates a rule.
_Avoid_: Sample, example slide

**House standard**:
The full approved set of rules, exemplars and visual entries for one firm, with optional partner layers.
_Avoid_: Firm memory (the product), style guide, profile

**Partner layer**:
Rules that apply only when work is for a named partner, on top of the house standard.
_Avoid_: Partner profile, override

**Visual entry**:
One catalogued visual type: what it is for, the data it needs, an anonymised render, and where it came from.
_Avoid_: Chart template, slide type

**Visual library**:
All visual entries a firm can draw on, its own plus those new to it from the benchmark pack.

## Safety

**Export**:
The act of releasing an approved house standard to an outside AI tool; the only thing that ever leaves the firm.
_Avoid_: Sync, publish, upload

**Export approval**:
An admin's sign-off on a specific export, after seeing every rule and exemplar and the change from the last one.

## Benchmark

**Benchmark pack**:
A house standard learned from public material across several large banks, used when a firm has no history of its own.
_Avoid_: Lazard mode, bank template

**Board book**:
A bank's presentation to a company's board on a transaction; the main public source, filed with the SEC.
_Avoid_: Pitch book (that is a sales deck)

**Task**:
One benchmark case: the facts of a real deal, and the board book the banker actually filed as the answer key.

**Judgement**:
A blind human or model verdict on a pair of outputs (better, same, worse, looks AI-made).
