# Preserve the visual evidence of each deal

In a first pass, three different questions got a similar answer on the page. A ranked list replaced three composition charts. A stage bar chart displaced the path from two types of bidders into one consortium. A revenue table lost the contract funnel. An internal review favored the simplified versions over some older prototypes. The user's review of the filed pages exposed what that preference test missed. Treat reference coverage as a separate requirement before judging contemporary styling.

## Compare the work

From the checkout, run `python -m scripts.studio_depth_review` with the local research outputs and the pypdf and ReportLab dependencies. The five matched revisions appear in Before and after.pdf. Revised against originals.pdf includes two further studies on segment composition and milestone schedules. The editable files remain in the ignored local folder with the source packets. The comparison builder checks each reference image against the extraction packet. These exhibits are open-reference research. The scripts use manually reviewed mappings and cannot reconstruct an arbitrary page unattended.

| Question | What the revised page adds | What still needs inspection |
| --- | --- | --- |
| IHS concentration | Three native doughnuts, 13 historical marks and a separate range for the unknown joint share | The two revenue series use the same total. Ownership uses another denominator. Check leader positions after an edit. |
| AvidXchange participation | Four tapered stages and two participant paths leading to one joint bid | The last item counts a proposal. Each prior row counts parties. Shapes are manually editable. |
| Forian coverage | Contract funnel plus weighted and gross annual revenue bars and a target scale | Funnel widths indicate stage order. They cannot encode nonmonotonic contract values. |
| Personalis fit | 26 marks, product symbols, tier bands and a separate financing mix for each company | Bars normalize the rounded components shown. Dashes add no component. Printed totals are retained. Small logos require zoom. |
| Penske operations | Two native charts, dealer dividers, the forecast assumption beside actual margins and explicit growth dates | The facts in the text and group labels are static after workbook edits. |
| Priority segment mix | Eighteen native doughnuts, 54 slices and matched growth and margin labels | Check the preceding table and the scope of corporate allocations. |
| Utz timing | Dated workstream grid with ten milestone diamonds followed by a six-column sequence of dependent events | Test the timing assumptions independently. The schedule is illustrative. |

## Test the design before comparing style

Set minimums from a reviewed source image. Run on a trusted local file, using the one-based slide number.

```sh
cd corpus/research/studio
firm-memory check-visuals ihs/IHS-Rich.pptx --slide 1 --require doughnutChart=3 --require pictures=13
firm-memory check-visuals process/Rich.pptx --slide 1 --require funnel_steps=4
firm-memory check-visuals pipeline/Rich.pptx --slide 1 --require funnel_steps=4
firm-memory check-visuals composition/Prism.pptx --slide 1 --require doughnutChart=18
firm-memory check-visuals milestones/Schedule.pptx --slide 1 --require diamonds=10
```

The first three checks each flagged the earlier editorial versions and passed on the revision. The last two passed on separate studies. Exit 1 reports a shortfall. Omit requirements to list components. The checker counts native chart layers by OOXML element, picture placements, native tables and preset diamonds. It also finds the longest aligned run of at least three narrowing custom quadrilaterals. This heuristic misses other funnel designs, groups with transforms and raster charts. A picture can be any object. The check cannot establish that a mark belongs to the right company or that the chart answers the intended question. Never add objects just to clear a count. Repetition may be correct when comparing a common series across periods.

## Verify denominators

Run `python -m scripts.prism_basis` with the verified local [Project Prism inputs](../../scripts/composition_study.md). All 18 central totals match the preceding schedule. Of 36 directly comparable printed profit shares, three Payables labels differ by one percentage point. Each is disclosed in the reconstruction.

We tested each of the 54 chart shares using three independently rounded segment dollar amounts before allocations. The smallest possible fraction lowers the selected amount by half a million and raises the two other amounts by half a million each. Reverse those choices for the upper bound. A printed percentage can be compatible if its own half-point interval intersects that range. For 2024 Payables gross profit, even the maximum fraction of 24.5 divided by 327.5 is below 7.5%. The chart's 8% therefore needs another explanation under these assumptions. The other two discrepancies admit both rounded values individually. This calculation does not recover the bank's underlying model or authorize changing its printed figures.
