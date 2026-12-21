# A boutique workflow using existing subscriptions

Start with one recurring task. Export an approved buyer screen from the firm's current spreadsheet, CRM or data service. Reuse the company's licensed marks. Give the analyst an editable PowerPoint with a traceable source. Review the output before circulation.

## Try a local exhibit

From a checkout with the project installed, run the following command. The sample companies and amounts are invented. Choose a new output path on each run.

```sh
firm-memory landscape examples/landscape.csv --title 'Illustrative operating comparison' --out sample.pptx
```

The installed renderer needs no API key, network, Office installation or third-party Python package. The first installation can require a download. Export comma- or semicolon-delimited UTF-8 CSV with one header row. Keep each value on one line and include units in headers. The renderer preserves supplied text. Check arithmetic before exporting.

| Input | Handling |
| --- | --- |
| name, group, source | Required per row. Use unique company names, keep groups together and cite the document and page. Sources are combined in the footer. Retain the CSV for row-level traceability. |
| One to eight other columns | Printed in input order in a native table. Up to twelve detailed rows. |
| Other | Use this exact group with blank comparison values to add up to ten more companies below the table. |
| asset_id | Optional. With `--logos /private/marks`, a populated ID must match an authorized local PNG such as `harbor.png` for `harbor`. Without a logo directory the slide uses names. Pictures can be replaced separately. |
| --style-from /private/approved.pptx | Reuses one unambiguous title color or theme accent. Light or ambiguous colors can fail. Font, spacing and slide master remain independent. |
| --note | Include dates, assumptions, currency and limitations. Shorten text if it will not fit. Avoid confidential command arguments on shared systems. |

## Work with an existing client

For a client without local tool support, use the approved export's instructions.md if policy permits. For a client supporting local MCP, configure the installed executable and these arguments in a trusted environment. Replace the example paths and firm label. Test with the synthetic store printed by `firm-memory demo` first.

```sh
/path/to/firm-memory serve --firm "Example Advisory" --store /private/example/store
```

[Codex MCP](https://learn.chatgpt.com/docs/extend/mcp?surface=cli) and [VS Code MCP](https://code.visualstudio.com/docs/agent-customization/mcp-servers) describe local stdio setup. Test the specific client's plan, controls and data handling. [ChatGPT and API billing are separate](https://help.openai.com/en/articles/9039756-managing-billing-for-chatgpt-and-the-api-platform).

Call `work_brief` with a topic of `operations`, `pipeline`, `process`, `concentration` or `counterparties`. For example, ask the client to run these steps independently.

1. Use `{"topic":"operations","stage":"evidence"}` to prepare a period-by-period ledger with page references.
2. Use stage `analysis` to reproduce the comparison and flag interim observations.
3. Use stage `design` with the approved house rules. Add `"mode":"enhance"` for an optional visual suggestion.
4. Give a second reviewer the original evidence and the render. Use stage `review` to challenge calculations and visible omissions.

These are instructions. The host or analyst performs the work. The local tool accepts fixed choices only. Evidence and analysis briefs skip the firm store. Design and review retrieve approved rules and report missing or invalid approvals. This split does not restrict other tools available to the host. All connected clients must be authorized to receive the approved export. Use separate configurations per firm.

## What the trials showed

- [Personalis, printed page 20](https://www.sec.gov/Archives/edgar/data/1527753/000119312526377066/d81410dex99c6.htm). The filing's text layer was insufficient. We used a 27-image OCR packet and checked the page directly. The adapted widescreen exhibit retains 16 company marks, 30 numeric values and six product names. It leaves out Toucan, the capacity breakdown and selected business development detail. The reviewer restored the financing assumptions. A candidate's inclusion cannot establish buyer interest.
- [Penske, printed page 9](https://www.sec.gov/Archives/edgar/data/1019849/000114036126045394/ny20083135x2_exc4.htm). The 28-image packet required visual checking. All six compound growth rates reconciled from 2023 and 2025 rounded dollars. The editable table retained 30 entries but buried the margin trajectory in a note. A separate PDF experiment restored both charts with 35 numeric labels. It is a deal-specific research script and requires ReportLab.
- [Heading transfer](2026-12-21-house-transfer.md). On 201 supported pages from the held-out issuers, adviser and topic reduced mean absolute RGB channel error from 29.24 to 8.16. Height error increased from 0.71 to 0.80 percent of page height. These findings support transferring color separately.
- The synthetic firm's local stdio session initialized, listed tools and returned all four operations briefs. No paid client or vendor entitlement was tested. Public crops remain local research assets. Check reuse rights separately.

## Cost test for a pilot

Record the subscription and seats a firm can actually retire, residual data and logo licensing, analyst minutes including cleanup, review corrections, and client or model charges. Compare equal deliverables on the same deals. Net monthly benefit equals avoidable fees plus measured labor savings less new charges and support costs. Keep subscriptions that supply unique data or required rights. The trials measure fidelity and interoperability. Dollar savings remain unmeasured.

Keep local rendering, approved exports and the file format available in the self-run version. A future hosted service could charge for managed connectors, isolated storage, permissions and review history. The current local server is unsuitable for shared multi-tenant deployment. See [deployment boundaries](../../SECURITY.md).
