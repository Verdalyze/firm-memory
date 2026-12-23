# Firm Memory

Firm Memory turns recurring edits in PowerPoint, Word and Excel histories into proposed house rules and examples. A reviewer approves a snapshot for use in an AI client. Agents can request instructions through a local MCP server or use the exported files. They still need current deal evidence and a review of the finished work.

Local ingestion and default standard drafting run without a model or network connection. Optional model drafting, SharePoint sync and connected AI clients have different data flows. Read [Security and deployment](SECURITY.md) before using confidential material.

See [how the workflows connect](docs/DESIGN.md) and [which claims survived replay](docs/research/pipeline-review.md). Steps 1–3 cover public benchmark research. Start at step 4 to build a local standard. Public harvesting and benchmarking are optional.

## Use your existing tools

[Build an editable slide from a spreadsheet export](docs/research/2026-12-21-lean-workflow.md) with optional local logos and a PowerPoint heading color. The installed command runs offline without a model or API key.

```sh
uv run firm-memory landscape examples/landscape.csv --title "Illustrative operating comparison" --out sample.pptx
```

[Check the edited table and growth rates](docs/research/2026-12-21-growth.md) against the source CSV. Run these from the same checkout after generating the sample.

```sh
uv run firm-memory check-landscape examples/landscape.csv sample.pptx
uv run firm-memory check-growth sample.pptx --start '2024 sales ($m)' --end '2025 sales ($m)' --rate Growth
```

## Try it in a minute

```bash
uv run firm-memory demo                  # or: --out PATH (a new or empty folder outside this repo)
```

It writes a fictional boutique's history into a new temp folder: 3 matters, 10 deliverables and 27 versions, made of board decks (PowerPoint), board memos whose partner edits are tracked changes (Word) and valuation models (Excel), with partner comments and associate replies. It then runs steps 4–5 on those decks in a store in that same folder: ingest, draft the standard (rules only, no model), approve, export. It prints the learned rules and the paths of `review.html`, `SKILL.md` and `instructions.md`. No model calls, no network, and nothing is written to `~/.firm-memory`. Every name in the demo is invented.

## Step 1: build the public corpus

Board books that banks filed with the SEC (Schedule 13E-3, exhibit (c)) are the public benchmark corpus. Everything is saved under `corpus/`, which git ignores; the decks remain the banks' copyright.

```bash
uv run firm-memory harvest --deals 5   # newest 5 deals with board books; omit --deals for all of 2025-26
uv run firm-memory read --deals 1      # each slide becomes JSON next to its image
```

- `harvest` stays under the SEC's fair-access limit. It identifies itself as `firm-memory-research admin@example.com`; set `SEC_USER_AGENT` to use your own contact.
- `read` runs `claude -p --model haiku` on each slide, using the Claude Code login already on the machine, so no API key is needed. Expect about $0.01 of usage per slide; one deal is often 100–300 slides.
- Both commands skip work already done, so an interrupted run can simply be restarted.

## New slide work and benchmarks

Start with the [deal and original bank book](docs/reference-book.md). Extract the full reference, generate the selected exhibits, review differences against the bank’s pages and verify the revised output. The historical blind benchmark below keeps its original input rules.

## Step 2: run the benchmark

AI-made slides are scored against the real slides the banks filed. Tasks, rubrics, runs and judgements all stay in the git-ignored `corpus/`.

```bash
uv run firm-memory proxy --deals 5                      # download each deal's proxy statement (the facts)
uv run firm-memory task new --slide corpus/edgar/<accession>/<slide>.json --start "<section start>" --end "<section end>"
uv run firm-memory task approve <task-id>               # content scores only count for approved tasks
uv run firm-memory bench run --model opus --pack my-pack.md --limit 5   # --pack and --limit are optional
uv run firm-memory bench judge <run>                    # automatic judge (default sonnet; --judge to change)
uv run firm-memory judge                                # blind human judging page for the newest run (--run, --port 8765)
uv run firm-memory report                               # scores per model and judge agreement
```

- Review each new task's facts and rubric before `task approve`.
- Every `claude` call is locked down to the Read tool only; the generating model never sees the real slide.

### What the benchmark has shown so far
These are historical results from particular tasks, models and judges. The [validity study](docs/research/2026-12-19-benchmark-validity.md) records protocols and amendments. Reproduction may require the original run data, model access and study-specific scripts. Later experiments include exploratory work.

- The pair judge catches wrong figures, but only because it sees the real slide: corrupted slides lost on every task. Do not use it as a standalone fact-checker.
- Run-to-run noise is about as large as the first pack effect we saw, so that study recommended at least 24 tasks and repeated runs. Choose sample sizes for new studies using independent transactions and the effect of interest.
- The content rubric written from proxy text rewards coverage: real banker slides meet only about 62% of it. Content is therefore also reported "calibrated", scored only on the items the real slide meets.
- A house-style pack with a word ceiling lowered the judged AI look on the original 8 deals (−0.146) and again on 12 held-out deals it never saw (−0.156). Every interval excludes 0, and flaws per word did not rise. On the held-out deals content did not fall. On the original deals, the content guard missed by 0.001. The pre-registered rule needed both sets to pass, so the claim stays **not confirmed** under that rule. The human rating is the remaining test.
- 10 of the 30 tasks come from one deal. Intervals that resample deals rather than tasks (`bench compare --by-deal`) are wider and are reported next to the pre-registered ones.
- Not done yet: agreement with human raters.

## Step 3: build the benchmark pack
Learn a cross-bank house standard from the read slides, leaving out every benchmark deal's company:

    uv run firm-memory pack build --name v1 [--model opus]

It writes `corpus/packs/v1.md` (the pack) and `v1.json` (provenance), and removes any line that names a bank. Use it with `bench run --pack corpus/packs/v1.md`.

## A 5-slide deck for one deal (uses Claude)
`firm-memory deck <accession> --start "<first words of the financial-analysis section>" --end "<first words after it>" --pack <pack.md> --out <new folder>` writes a transaction overview, valuation summary, comparables, precedents and DCF slide from a harvested deal's proxy, under a fictional brand. The HTML route uses slide 1 as the template. The native route uses a common PowerPoint renderer. It prints the seconds per slide and writes `deck.pdf`. Figures the model derives (sensitivity grids, implied equity values) are labelled in footnotes but not verified: check them before use.

After export, both routes write a local [preflight report](docs/preflight.md) with file digests, issues and a status. Recheck an edited pair with `firm-memory preflight deck.pdf --pptx deck.pptx --pages 5`. Use `--strict` to stop for inconclusive checks too.

## Step 4: learn from your firm's deliverables (local only)
Point it at a folder of your firm's PowerPoint, Word and Excel deliverables:

    uv run firm-memory ingest FOLDER --firm NAME [--roles roles.json] [--store DIR]

- Ingestion runs entirely on this machine: no network, no subprocess, no model call.
- Each first-level subfolder is one matter. Versions of a deliverable are grouped, diffed and graded.
- PowerPoint is read slide by slide, Word section by section (each heading starts one) and Excel sheet by sheet. Word tracked changes count as the reviewer's own edits, even with a single saved version; Excel number-format changes (8.5 to 8.5x) count as edits. Formulas are never evaluated. Comment threads and resolved status are kept in all three formats; the reviewers' account emails stored in Word and Excel files are never read.
- A pattern needs support from at least two deliverables and a quarter of eligible deliverables with graded edits. Opposite-direction checks cover specific pattern pairs. Review the edit coverage before generalizing. The original simulator used 560 generated histories: see `docs/research/2026-12-20-rule-recovery.md`.
- Data is stored in `~/.firm-memory/NAME/` (or `--store`), never in this repo; a store inside the repo is refused.
- The store holds `deliverables.jsonl`, `edits.jsonl`, `comments.jsonl`, `errors.jsonl` and `summary.json`. These files contain firm content: keep them private.
- `roles.json` maps a person's name to a role (partner, md, director, vp, associate, analyst).
- The printed summary shows counts and generalised patterns only, never slide text.

Use a dedicated directory per firm and a single printable name without path separators. Before relying on a local store, run the read-only check below. Review any findings with the system owner.

    uv run firm-memory check-store --firm NAME [--store DIR]

The command checks identity metadata and POSIX permissions, reports counts without paths, and returns a nonzero status on findings or incomplete checks. It leaves existing files and permissions unchanged.

## Step 5: draft, approve and export the house standard
Draft the standard locally, review it, then approve an export. Optional external drafting sends redacted text before review.

    uv run firm-memory standard draft --firm NAME --names names.txt [--allow allow.txt] [--model sonnet|none]
    uv run firm-memory standard approve --firm NAME DRAFT_ID --hash HASH --by YOU --names names.txt
    uv run firm-memory standard list --firm NAME

- `names.txt` lists client names and codenames, one per line; `allow.txt` lists capitalised words that are safe to keep. The names file must list every client name and codename, in any case: a lowercase codename that is not listed cannot be detected.
- `draft` writes `drafts/<id>/` in the store: `standard.md`, `exemplars.jsonl`, `redactions.jsonl`, `uncertain.jsonl` (placeholders and salted hashes, never originals) and `review.html`. It prints the review path and the draft hash.
- Drafting defaults to local rules (`--model none`) regardless of installed providers. An explicit `--model sonnet` requires `--names` and sends fixed edit categories and aggregate support counts to an external provider. Examples, comment text and free-form chart labels stay local during drafting. Review local examples before sharing an approved export. The assembled prompt and reply are checked for recognized names. Redaction can miss sensitive details. Only enable external drafting if the firm permits it.
- PowerPoint edits involving a hidden slide still count toward local rules. Fresh ingestion flags them so new drafts omit their text from examples. Previously ingested stores need re-ingestion and a new draft and approval for this protection. Earlier exports remain unchanged. Check visible examples and tracked edits for unlisted names before approval.
- For new drafts created with a names list, approval requires the same names. Line order and duplicate lines do not matter.
- `approve` refuses if the draft changed since the hash was printed, or if the leak check hits any exported file. It refuses a draft folder holding any symlink or unexpected file. It writes `exports/<n>/` with `standard.md`, `exemplars.jsonl`, `SKILL.md` (Claude skill) and `instructions.md` (8,000-character text for ChatGPT or Copilot), and logs to `exports.jsonl`. If the standard is longer than 8,000 characters, `approve` says so: paste `instructions.md` as the agent's instructions and upload `standard.md` as a knowledge file.

For older stores, re-ingest the original history before drafting again to distinguish repeated edits on different objects. The local review page warns about exact copies of a whole file history. Check those copies before approval. The tool keeps matters separate and counts their edits even when files match.

## Step 6: serve the standard to your AI tools
Run a local MCP server (stdio only, no network listener) that serves the latest approved export, never drafts or the raw store:

For a client that only needs standard rule wording, use the restricted mode below. It exposes only `rules` and `work_brief`. It omits examples, support counts and public library tools. It accepts built-in rules and recognized chart transitions. Free-form rules can make the entire set unavailable. This is an opt-in output restriction. Use separate stores for different audiences.

    uv run firm-memory serve --firm NAME --rules-only

New public visual libraries and cross-bank packs use the [30 selected M&A advisers](docs/research/reference-firms.md). The roster applies only to public design references. Your approved house standard and deal evidence stay separate. Add `--pack corpus/packs/NAME.md` to include recipes from a pack built with the current roster.

    uv run firm-memory library build --root corpus --out library.json   # optional visual library
    claude mcp add firm-memory -- uv --directory /path/to/firm-memory run firm-memory serve --firm NAME --library /path/to/library.json

To include only inspected public pages within a document-date window, [prepare a review checklist](docs/reviewed-library.md) with `library review`, then build with `--reviews` and `--since`. This filters the statistics and examples together. Older originals remain in the archive.

Claude Desktop (`claude_desktop_config.json`; `"command"` may need the full path to uv, the output of `which uv`):

    {"mcpServers": {"firm-memory": {"command": "uv", "args": ["--directory", "/path/to/firm-memory", "run", "firm-memory", "serve", "--firm", "NAME", "--library", "/path/to/library.json"]}}}

- For an original exhibit, call `work_brief` with `{"topic":"pricing","stage":"design","mode":"independent"}`. Repeat for evidence, analysis and review. Design and review return verified house rules when available. The agent chooses the visual from the current evidence. This call does not fetch example pages or exemplars.
- For optional public geometry, call `layout_examples` with e.g. `{"role":"peer_table","canvas":"wide"}`. The [source ledger](docs/research/layout-examples.md) explains the available roles. This works offline without a library. Empty filters return all examples.
- Tools: `layout_examples`, `work_brief`, `house_standard`, `rules`, `exemplars`, `visual_types`, `visual_type`. A new approval is served on the next call, with no restart. `--library` is optional; without it `visual_types` and `visual_type` report no library.

## Step 7: sync from SharePoint (optional)
Mirror every saved version of the PowerPoint, Word and Excel files in a SharePoint folder, then learn from them. The connector is read-only, and tokens live in memory only.

1. In Microsoft Entra ID, register an app: single tenant, no client secret. Under Authentication, set "Allow public client flows" to Yes.
2. Under API permissions add the delegated Microsoft Graph permissions `Files.Read.All` and `Sites.Read.All`. Grant admin consent if your tenant requires it.
3. Run the command, open the URL it prints on stderr and enter the code:

       uv run firm-memory graph sync --firm NAME --tenant TENANT_ID --client-id APP_CLIENT_ID --site HOST.sharepoint.com:/sites/SITE --folder "Path/To/Matters" [--store DIR] [--ingest]

- `--folder` is relative to the site's default document library (no `Shared Documents/` prefix); other libraries are not supported yet.
- Each first-level subfolder is a matter; files directly in the folder go to matter `_root`. Files go to `<store>/graph/`; `<store>/graph-manifest.jsonl` holds SharePoint authors and dates, which `ingest` prefers over the file's own properties. A re-run downloads only new versions and removes local files whose versions are gone from SharePoint.
- `--tenant` and `--client-id` may come from env `FIRM_MEMORY_TENANT` and `FIRM_MEMORY_CLIENT_ID`. The store defaults to `~/.firm-memory/NAME` and must be outside this repo. Output is counts only.

## Non-valuation exhibits

[Build an editable pipeline funnel and revenue coverage chart](docs/research/2026-12-21-pipeline-study.md) from a reviewed sales export. [Check visual coverage](docs/research/2026-12-21-exhibit-depth.md) against a reference page before comparing style.
