# One exhibit workflow for ChatGPT, Claude and Gemini

Product and engineering study, 22 December 2026. This is a prototype test with local clients. No live provider comparison has been run.

## A boutique analyst's workflow

An analyst has a spreadsheet of estimates and a presentation due this afternoon. The firm already licenses an assistant. Use that assistant to propose the exhibit, keep cell selection and calculation inside the firm, and create an editable PowerPoint. The local export needs no provider API token. The user still needs authorized data, an approved environment and any licenses required for the client they use. A slide generator cannot replace licensed financial data.

A practical pilot should start with a local Excel action to select the range and confirm units and date meaning. An insert action should preview the slide before writing to an existing presentation. The current prototype uses a local command, saved literal ranges and a new file. There is no installed Office add-in. Current chart styling is fixed. A future approved template selector should be identical across assistants.

## Connection choices

Checked official documentation on 22 December 2026 for custom MCP, workspace eligibility, desktop connections and admin controls. These are documented capabilities, not observed installations.

| Client | First route to test | Constraint |
|---|---|---|
| [ChatGPT](https://help.openai.com/en/articles/12584461-connecting-custom-mcp-servers-in-chatgpt) | Admin-approved app on Business or Enterprise/Edu web | Requires a supported HTTPS endpoint or secure tunnel. The local stdio prototype alone does not provide this. |
| [Claude Desktop](https://support.claude.com/en/articles/10949351-getting-started-with-local-mcp-servers-on-claude-desktop) | Package the existing local server as a desktop extension | Test install and workspace policy. [Remote connectors](https://support.claude.com/en/articles/11175166-get-started-with-custom-connectors-using-remote-mcp) connect from Anthropic infrastructure. |
| [Gemini Apps](https://support.google.com/gemini/answer/17209137?hl=en) | Use a reviewed brief with the firm's existing approved assistant | Google's documented custom app path excludes work and school accounts. Do not move client work to a personal account to enable it. |

For any future hosted bridge, broker a single reviewed request to a firm-controlled worker. Require tenant and user authorization, expiring scoped grants, replay protection, audit records, and explicit destination approval before returning an artifact. The current local revision token alone cannot provide those controls. Never put a shared workbook directory behind an unauthenticated web endpoint.

## A portable exercise today

Paste this synthetic prompt into an approved assistant. Share no workbook or client identifiers.

> Propose a neutral slide heading for an illustrative gross margin comparison by forecast year. Values are fractions. The dates are occasional observations. Return only one JSON object containing title, units and timing. Keep the title under 80 characters with no claim about direction. Use fraction for units and snapshot for timing. Include no other fields.

Review its reply, save as request.json and check the selected data locally. Example reply follows.

```json
{"title":"Gross margin estimates by fiscal year (illustrative)","units":"fraction","timing":"snapshot"}
```

```sh
PYTHONPATH=src .venv/bin/python -m firm_memory.chart_mcp Model.xlsx \
  --sheet Estimates --range A1:D4 --units fraction --timing snapshot \
  --brief request.json --out Observations.pptx
```

Choose effective only if the supplied series records changes that remain in force until superseded. For isolated observations choose snapshot. Neither is suitable for broker publication dates mixed across analysts or guidance intervals. Do not turn sparse comparisons into an invented series. The launcher verifies agreement with local units and timing and rejects extra keys, including proposed workbook paths. A person must still check the title for unsupported statements. The one-shot command checks for changes during local export. It cannot detect earlier changes since the chat. It accepts no instructions to run code.

## Evidence and next pilot

Two local stdio exports and six one-shot exports used the same illustrative workbook. For the 12-date effective series and the three-date snapshot, standard JSON, pretty JSON and sorted compact JSON each matched their corresponding MCP slide XML byte for byte. This checks serialization and routing only. It does not show that any particular assistant chooses the right date meaning or that firm-specific styling works. Files and script are under ignored corpus/research/r04/compare_routes.py.

In the next live pilot use the same sanitized evidence, house profile and request in each approved environment. Separate install failures from reasoning errors and rendering errors. Record plan, admin steps, hands-on minutes, corrections, exact numbers and dates, output editability, data leaving the device and incremental charges. Include a no-connector route in each client. Compare against the analyst's actual Excel and PowerPoint workflow. Do not count unavailable connections as successes. Measure any time or cost savings before selling them.

## Follow-up • copy and paste, then return tomorrow

scripts/brief_probe.py crossed three units, two date meanings and four titles with eight allowed encodings and 15 rejection cases. Plain JSON variants worked. A UTF-8 byte order mark and single Markdown code blocks initially cost 72 of 192 allowed requests. The reviewed-brief path now accepts 192/192 and rejects 360/360 invalid or conflicting requests. This tests transport only. A printable but misleading heading can still pass. No provider response rates were measured.

For a review that spans sessions, capture a local receipt after checking the saved data. Supply the same arguments to the later export. Commands below use an illustrative as-of date.

```sh
export PYTHONPATH=src
.venv/bin/python -m firm_memory.chart_review capture Model.xlsx \
  --sheet Estimates --range A1:D4 --units fraction --timing snapshot \
  --as-of 2024-02-18 --review selection.review
.venv/bin/python -m firm_memory.chart_mcp Model.xlsx \
  --sheet Estimates --range A1:D4 --units fraction --timing snapshot \
  --as-of 2024-02-18 --review selection.review \
  --brief request.json --out Reviewed-observations.pptx
```

The optional review binds the absolute path, sheet, address, literal rows, units, date role and analyst-provided date. It detects changes across restarts. The digest is unsigned and should stay private. It does not authenticate the approver, prohibit launching without a receipt, verify the truth of the as-of date or cover a change in formatting alone. No receipt is embedded into an exported slide. Recheck the workbook before issuing any new receipt.

scripts/review_probe.py launched an independent export process per edit on the 12-date example. All 36 one-basis-point edits were refused with no new output. Original, out-of-range edit and restored selection produced identical slide XML. One saved synthetic workbook was used. A local process still needs access to that file. This is not a live Excel recalculation experiment.
