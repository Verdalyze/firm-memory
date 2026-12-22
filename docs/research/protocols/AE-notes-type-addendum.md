# AE-notes-type addendum: an anchor-only arm (wave 5 AE)

Registered 23 December 2026 after the registered arms (W, AE-notes, AE) were scored, before this arm was run.
The registered protocol is not edited.

## Why

On W's renders the pages whose notes zone runs long (KR-COMPS, MO-PREM, MO-DCF, EV-DCF) have notes blocks about as
tall as the real page's; the block's bottom sits 0.05 to 0.10 of the page height higher than the real page's (the
auto profiles' `notes.bottom`: 0.842, 0.881, 0.906, 0.892). The registered AE-notes arm also replaced the notes
type, leading, width and columns with OCR-measured house values; on GS-DCF, JPM-FF and JPM-DCF that made the block
taller and cost two primary passes (MS-PREC, JPM-DCF).

## Arm

- **AE-anchor**: W plus `fit.calib.notes = {"bottom": <the house notes bottom from house_notes.json>}` and nothing
  else: the profile's notes type, leading (1.2), width and columns stay. No ladder.

## Outcomes (same definitions as the registered protocol)

(a) median notes zone ours/real, with the OCR block and, beside it, the drawn block from the pptx; (c) W's primary,
pages lost against W; layout distance against W. Contact sheets real | W | AE-anchor in the same folder
(`sheet-anchor-*.png`).
