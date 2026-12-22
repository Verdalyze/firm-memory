# PowerPoint masking | Local boundary trace

Exploratory engineering check of the local ingestion and house-standard path. Run `PYTHONPATH=src python -B -m scripts.mask_pptx_boundary`. Uses temporary synthetic packages only. The test intercepts `cli.ASK`, disables the default provider and checks the prompt immediately before the model boundary. Nothing was uploaded. The controlled reply contains no markers. Approval is exercised only in a disposable fixture store.

## Method

Each condition uses four small PPTX reader fixtures across two matters, two versions per matter, with identical title edits, six review comments including threaded replies, and 16 case-insensitive literal markers. Two matching edits produce a real recurring rule and exemplars. Conditions vary the second slide's PowerPoint visibility flag, the client list, and whether the draft requests a model. The complete list adds the three previously unlisted names found in the prompt. This is a diagnostic control, not a recall estimate.

## Observed results

| Second slide | Name list | Draft route | Intercepted prompt | Review HTML | Approved house standard and exemplars |
| --- | --- | --- | --- | --- | --- |
| Visible | Partial | Local | No call | Title | Title |
| Hidden | Partial | Local | No call | Title | Title |
| Hidden | Complete | Local | No call | None | None |
| Visible | Partial | Stub | Title, comment, reply | Title | Title |
| Hidden | Partial | Stub | Title, comment, reply | Title | Title |
| Hidden | Complete | Stub | None | None | None |

The title marker was a lowercase project alias. Another lowercase alias appeared in a comment. The reply used a two-word fictional counterparty made of common finance vocabulary. The listed name, unlisted unusual capitalized token, number and email did not reach the captured prompt. The name and email placeholders were present. The title still reached both approved read tools through the exemplars even with the model turned off. No comment marker reached the draft under the fixed reply. An actual reply could reuse prompt text.

- `office._slide` read the notes and image shape name in memory. Neither appeared in stored JSONL rows, prompts or approved tool outputs. Picture description, linked SVG title and chart series text were absent even from the parsed object. This probe does not cover rendered slide images or OCR.
- `ingest.ingest` persisted raw file and matter identifiers, creator, author, review text, email, figures, replies and edited titles in local JSONL files in all conditions. The original source file remains private input. Adding names during drafting leaves those local records unchanged.
- `office` includes hidden slides without recording the visibility flag. `standard.model_prompt` accepts every anonymized review comment and selected before/after examples. `anonymise._uncertain` admits lowercase ASCII and familiar finance vocabulary. `leak_check` compares names, people and previously flagged tokens. An omitted alias can therefore survive both draft and approval checks.

## Design implications

Protect the local store as raw deal material. Carry slide visibility through ingestion and exclude hidden content from examples and comments by default. Preview the exact masked outbound payload before any optional model call, including comments and replies. Offer a rules-only path that omits free text from both provider prompts and approved exemplars. Repeat these paired controls after any policy change. This trace covers one production path with synthetic fields, without testing live providers, SharePoint sync, arbitrary files or tenant isolation.
