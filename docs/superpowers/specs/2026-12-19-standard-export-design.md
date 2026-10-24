# Step 5: House standard, anonymiser and export approval

## Why
Step 4 leaves graded edits, review comments and the final versions in the firm's private store. Step 5 turns them into a **house standard** a firm admin can approve, and that the firm's AI tools can use. ADR 0001 is the binding rule: nothing leaves the firm unless it has been anonymised and approved, and the admin approves every byte.

## Flow
```
store (step 4) ──► draft: rules + exemplars ──► anonymise ──► review page ──► approve (hash-bound) ──► export files + log
```
- `firm-memory standard draft --firm N [--names names.txt] [--allow allow.txt] [--model sonnet|none]` writes `store/drafts/<draft-id>/` (a model run requires `--names`):
  - `standard.md`: the anonymised rules and exemplars;
  - `exemplars.jsonl`;
  - `redactions.jsonl`: every span that was replaced, with its kind and the *placeholder* only, never the original;
  - `uncertain.jsonl`: spans redacted because they might be names, stored as a placeholder plus a salted hash of the original, so the admin can allow them;
  - `review.html`: a static file showing every rule and exemplar, the uncertain spans, the diff against the last approved export, and the draft hash;
  - `draft.json`: id, hash, counts and inputs.
  The hash covers exactly the files that are exported: `standard.md` and `exemplars.jsonl`. The command prints the review.html path and the hash.
- `firm-memory standard approve --firm N DRAFT_ID --hash H --by NAME` reads each exported draft file once and hashes, leak-checks and writes those same bytes. It refuses if:
  - the hash differs from `--hash`, meaning the draft changed after review;
  - a leak check finds any listed name or any word from the uncertain list in the export text;
  - the draft id is not of the generated form, the draft folder holds a symlink or any file other than the six above, or another approval is running.
  Otherwise it writes `store/exports/<n>/` with only `standard.md`, `exemplars.jsonl` and the export formats (`draft.json`, `review.html`, `redactions.jsonl` and `uncertain.jsonl` stay in the draft for the admin):
  - `SKILL.md`, a Claude skill with frontmatter;
  - `instructions.md`, a plain-text version for ChatGPT and Copilot custom instructions. It is capped at 8,000 characters and keeps the highest-graded rules first.
  It then appends `{n, draft_id, hash, by, at, rules, exemplars}` to `store/exports.jsonl`.
- `firm-memory standard list --firm N` lists the drafts and exports.

## Rules and exemplars
- **Rules** come from the graded patterns, grouped by pattern. Each rule records:
  - its support: edits, deliverables, matters, mean grade and summed grade;
  - its evidence: the number of comments on those slides.
  Rules are ranked by summed grade, and only rules seen in at least 2 deliverables are kept.
- **Rule text:**
  - With `--model none`, it comes from a fixed template per pattern, e.g. "font: size down" gives "Reviewers reduce type size (14 edits, 6 decks, 3 matters).".
  - With `--model sonnet` (the default when `claude` is on PATH), one model call receives **only anonymised material**: the patterns, their support, and anonymised before/after pairs of the top edits plus anonymised comment texts. It writes the rules as instructions to a slide author. The model's reply is leak-checked, then anonymised again with the uncertain pass off (names, people, emails, URLs, phones, figures and dates are still replaced) before it is written.
- **Exemplars** are up to 2 per top rule: an anonymised before/after of a real edit, with title and text only and no layout.

## Anonymiser (stdlib, local)
`anonymise(text, names, people, allow) -> (text, spans)` replaces, in order:
1. Admin-listed client names and codenames (`names.txt`, one per line; matched case-insensitively at word boundaries, tolerant of spaces, dots and hyphens, with a trailing plural or possessive) → `[CLIENT]`. Text and names are NFKC-normalised and apostrophes folded first.
2. People: every author, editor and commenter seen in the store → `[PERSON]`.
3. Emails, URLs and phone numbers → `[EMAIL]`, `[URL]` and `[PHONE]`.
4. Money, percentages, multiples and plain figures. The shape is kept and the digits are dropped:
   - `$25.00` → `$[X.XX]`, `58.7%` → `[X.X]%`, `9.5x` → `[X.X]x`, `2,566` → `[X,XXX]`;
   - digits glued to letters are shaped too (`eur450m` → `eur[X]m`), except finance tokens such as `Q3`;
   - years from 1990 to 2049 are kept only when no other digit, decimal or trailing letter is next to them (`FY2025` kept, `fy2025e` not);
   - spelled-out amounts (`twenty-five`, `two hundred million`) → `[N]`.
5. Dates → `[DATE]`.
6. **Uncertain spans:** runs of capitalised words, or single capitalised words that are not the first word of a sentence, that are not in a built-in finance vocabulary (`Revenue`, `EBITDA`, `DCF`, `Board`, month names and so on) or in `allow.txt` → `[NAME?]`. Any word with a non-ASCII letter is uncertain unless allowed.

Fails closed: whatever is not known to be safe is redacted. The cost is some over-redaction, which the admin fixes through `allow.txt` and a re-draft.

Presidio and a local model are left out for now. DESIGN.md names them; they stay an optional later upgrade behind the same function. The stdlib version keeps `dependencies = []` and runs offline.

## Non-goals
- Partner layers, permissions on exemplars, and an MCP server (step 6).
- Visual exemplars (renders). Word and Excel.

## Anti-goals
- Any original client span written to drafts, logs or exports, including redactions.jsonl and uncertain.jsonl.
- Approval without the hash the admin saw.
- Any model call on un-anonymised text.

## Left to the builder
The finance vocabulary list, the review.html styling, the diff format, the template wording and the salt storage (a per-store random file).
