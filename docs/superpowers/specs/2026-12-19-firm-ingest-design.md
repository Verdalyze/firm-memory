# Step 4: Firm ingestion from a local folder (PowerPoint first)

## Why
The benchmark pack gives a cross-bank standard. A firm's own taste lives in its deliverables: the finals, the edits between versions, and the review comments. Step 4 turns a folder of a firm's PowerPoint deliverables into graded edits and comments on the firm's own machine. Steps 5–6 then anonymise them, get them approved and synthesise rules.

## Goals
- `firm-memory ingest FOLDER --firm NAME [--roles roles.json] [--store DIR]`. It reads every `.pptx` under FOLDER. Each first-level subfolder is one matter; files directly in FOLDER form one matter named after FOLDER. It writes to the store, by default `~/.firm-memory/NAME/`, which is outside the repo:
  - `deliverables.jsonl`: one line per version;
  - `edits.jsonl`: one line per edit, with its grade;
  - `comments.jsonl`: one line per review comment;
  - `summary.json`.
  It prints counts and the 15 most recurrent edit patterns.
- PowerPoint reading uses the standard library only: `zipfile` plus `xml.etree`. Per slide it reads:
  - the title and the text runs (text, size, bold, colour, font);
  - the shapes (kind, x, y, w, h), tables (cell text) and chart types;
  - the speaker notes;
  - the comments, both legacy (`ppt/comments/comment*.xml` + `commentAuthors.xml`) and modern (`ppt/comments/modernComment*.xml` + `ppt/authors.xml`).
  It also reads the core properties: creator, lastModifiedBy, modified and revision.
- **Versions:** files in one matter are grouped into deliverables by a normalised name. The normaliser strips version markers (v1, v2, _final, draft, rev, dates, trailing initials, " - Copy"). Versions are ordered by marker, then by `modified`. The last version is the final.
- **Edits** between consecutive versions:
  - slides are aligned by title similarity, then by text similarity, then by position;
  - the edit kinds are: slide added, removed or moved; title changed; text changed; font size, bold or colour changed; shape moved or resized; table changed; chart type changed;
  - each edit records its author (the newer version's lastModifiedBy), its date, the matter, the deliverable and the slide.
- **Patterns:** each edit gets a short, generalised pattern for recurrence. Examples:
  - "title: topic → sentence", "title: shortened";
  - "text: cut >20%", "text: numbers reformatted";
  - "font: size down", "colour: changed", "shape: aligned";
  - "slide: removed".
  Patterns never contain client text.
- **Edit grade (glossary).** The grade combines 5 factors, with basic public default weights (ADR 0006: tuned weights are private):
  - **who:** role weight from roles.json, a mapping of person to role. Defaults: partner 1.0, md 0.9, director 0.8, vp 0.7, associate 0.5, analyst 0.4, unknown 0.5.
  - **survived:** whether the edited value is still in the final. 1.0 if yes, 0.3 if not.
  - **explained:** whether a review comment on that slide of the older version, or one by the editor, sits near it. 1.0 if yes, 0.6 if not.
  - **recurrence:** how many deliverables show the same pattern, n. Weight `min(1, 0.4 + 0.2*(n-1))`, so a single occurrence still counts at a low weight.
  - **recency:** half-life of 365 days from the newest version in the store.
  - grade = the product of the five weights. Each factor is stored separately.

## Non-goals
- Word and Excel (later), and any model call. No rule synthesis happens before the step 5 anonymiser and export approval.
- SharePoint and Graph (step 7), and `.ppt` (binary).

## Anti-goals
- **Any network or subprocess use in ingestion.** Firm content must never leave the machine (ADR 0001). A test proves the ingest modules import no network or subprocess module and work with sockets blocked.
- Writing firm data inside the repo or into `corpus/`.
- Client text inside patterns or in the printed summary. The summary shows counts and patterns only.

## Design
- Modules:
  - `office.py`: `read_pptx(path) -> dict`;
  - `versions.py`: grouping, alignment and edits;
  - `grade.py`: patterns and grades;
  - `ingest.py`: walk, store and summary;
  - CLI `ingest`.
- Tests build tiny `.pptx` files in code (`tests/pptxfix.py`, a minimal valid package) and never use real firm files.

## Left to the builder
Similarity measures and thresholds, the exact pattern wording, XML namespace handling, and the roles.json schema beyond a name-to-role mapping.
