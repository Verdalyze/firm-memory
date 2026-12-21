# Greenfire Resources synergy bridge

Exploratory open-reference design using [CIBC’s November 8, 2026 book](https://www.sec.gov/Archives/edgar/data/1966287/000121390026123393/ea031294901ex99-cv.htm), printed page 47, image 48 of 55. The ignored local packet keeps all original text, image paths and hashes. The source page supplies the title, assumptions, artwork and five bridge figures. No proxy terms enter the calculation. The adviser mark is from the original and is restricted to this local reconstruction.

The starting and ending NAVs imply a $486 million gain. Operating and financing savings represent $394 million or 81% of that gain. The $92 million tax benefit in the bridge is incremental. Adding the entire $443 million illustrative savings estimate instead would overstate the gain by $351 million. The display assumes sufficient taxable income, a January 1, 2027 effective date and a 9% discount rate. The annual savings inputs sum to $75 million. They are flows, distinct from the present values on the chart.

The first two bars sum to $15,504 million versus a displayed $15,503 million. The final step between printed totals is $395 million versus the displayed $394 million. The differences offset. Rounding is plausible and cannot be established without the underlying model. The revision retains the printed inputs and explains the residuals. A source change to either the rounded subtotal, operating increment or annual financing amount failed the corresponding check. Swaps preserving both totals can still evade arithmetic checks.

Run from the repository root using Python with Pillow, python-pptx, openpyxl, ReportLab, pypdf and pypdfium2, with LibreOffice on PATH.

```sh
python -m scripts.synergy
python scripts/native_consistency.py corpus/research/studio/synergy/Study.pptx
```

The native stacked columns use hidden offsets. Their truncated axis matches the reference proportions and the revised footer discloses the assumed chart baseline. The first pass placed the value labels close to the columns. The second lifted all labels and quantified both residuals. The comparison preserves the original confidentiality label on the source only. The independent text boxes and offsets must be refreshed after workbook changes. One inspected example provides no estimate of generalization or banker preference.

## Companion contribution analysis

After the first build, run `python -m scripts.synergy_contribution` and `python scripts/native_consistency.py corpus/research/studio/synergy/Second.pptx`. The companion is printed p. 46, image 47, and belongs immediately before the NAV exhibit. It rereads and verifies the same 55-page book. The original packet’s designated target remains page 48. The separate companion mapping is specified directly in the script.

The reconstructed forecast uses four editable tables and four stacked charts. Grizzly's 2028E EBITDA share is $503 million divided by $2,437 million, or 21% rounded. Unlevered FCF is $29 million divided by $471 million, or 6%. The adviser prints 1% under debt-adjusted ownership on that FCF basis. That third percentage uses a blended multiple calculation and is transcribed, not independently inferred. Published production totals exceed the sum of the displayed inputs by 1 Mboe/d in both periods. The footer flags this without changing the source.

The first render had inverted row shading in two sections. The second restored the banding and tightened subtitle spacing. Workbook values and labels were checked. The 1% annotation is an independent text object aligned just inside the right edge. Other percentage labels are also positioned independently of their chart data. Altering $29 to $30, the 1% owner share to 2%, or the 2028E 23% production share to 22% failed the parser checks separately. This source-specific parser assumes CIBC's category ordering and the original unit strings.
