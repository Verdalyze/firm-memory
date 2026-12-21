"""Reviewed public deal exhibits recovered from previously unannotated images."""

EXAMPLES = [
    {
        "image": "corpus/edgar/0001193125-26-398221/d72407dex99c2/g136127dsp027.jpg",
        "question": "How did trading diverge from the sector as bids changed?",
        "form": "Rebased index and offer chronology",
        "reason": "Vertical event markers align the bid history with a rebased sector line. The adjoining table translates the current quote into firm value.",
        "caution": "Use the rebased index for relative movement. The sector line has no independent dollar price."
    },
    {
        "image": "corpus/edgar/0001193125-26-398221/d72407dex99c4/g136127dsp153.jpg",
        "question": "Which analyst views still contribute to consensus?",
        "form": "Broker register with discontinued coverage",
        "reason": "Hatching identifies a discontinued broker. The methodology column separates operating forecasts from a target based on the takeover price.",
        "caution": "An offer-based target provides little independent evidence about the offer itself."
    },
    {
        "image": "corpus/edgar/0001104659-26-089222/tm2621676d2_ex99-c2/tm2621676d2_ex99-c2img013.jpg",
        "question": "Where do changes in segment revenue show up in profitability?",
        "form": "Interim comparison and forecast schedule",
        "reason": "Two interim columns compare the same portion of successive years before a trailing period and projections. Capital needs appear below margins.",
        "caution": "Interim and trailing figures cover overlapping months. Exclude them from sums of annual revenue."
    },
    {
        "image": "corpus/edgar/0001140361-26-018703/ny20069883x4_exc2/ny20069883x4_exc2img009.jpg",
        "question": "How much of the sales goal depends on contracts still to be won?",
        "form": "Probability-weighted pipeline funnel",
        "reason": "Each stage links potential contract value to probability-weighted sales and the portion expected within one year. A callout compares these with the remaining goal.",
        "caution": "The funnel contains a snapshot of opportunities at different stages. Its widths cannot establish conversion rates."
    },
    {
        "image": "corpus/edgar/0001140361-26-018703/ny20069883x4_exc2/ny20069883x4_exc2img010.jpg",
        "question": "Is the shift in customer mix changing revenue concentration?",
        "form": "Customer economics quadrants",
        "reason": "Aligned charts separate revenue, customer counts, average spend and sales to major accounts. The same colors identify segments in three panels.",
        "caution": "The ten largest customers include the five largest. Adding the concentration bars would count those five twice."
    },
    {
        "image": "corpus/edgar/0001140361-26-018703/ny20069883x4_exc2/ny20069883x4_exc2img015.jpg",
        "question": "Does projected growth compensate for weaker profitability relative to peers?",
        "form": "Growth plus margin rank with dual benchmarks",
        "reason": "Two ranked panels mark the subject with a pale fill and draw separate lines for the mean and median of the combined score.",
        "caution": "Use the forecast for the same year in both components. Track logos because the ranking changes."
    },
    {
        "image": "corpus/edgar/0001140361-26-018703/ny20069883x4_exc2/ny20069883x4_exc2img031.jpg",
        "question": "How much of the tradable float do the largest investors hold?",
        "form": "Ownership denominator comparison",
        "reason": "Parallel percentage columns move from shares outstanding to narrower groups. A second table compares trading activity around the announcement.",
        "caution": "Public float and shares outside a named group can differ. Keep the denominator consistent across investors."
    },
    {
        "image": "corpus/edgar/0001104659-26-042693/tm269719d3_ex99-ci/tm269719d3_ex99-ciimg016.jpg",
        "question": "How often did a second offer capture most of the eventual increase?",
        "form": "Indexed offer progression markers",
        "reason": "Each deal starts at a common baseline. Marker shapes distinguish the second and final bids, including reversals below the starting price.",
        "caution": "The headline gives averages and the inset reports medians. Check the measure before quoting a typical increase."
    },
    {
        "image": "corpus/edgar/0001104659-26-042693/tm269719d3_ex99-ci/tm269719d3_ex99-ciimg019.jpg",
        "question": "What leverage assumption underpins the financing cost?",
        "form": "Capital structure and beta cross-check",
        "reason": "The selected financing mix sits alongside observed peer debt ratios. A smaller matrix varies leverage and equity beta together.",
        "caution": "Distinguish gross debt from net debt and match the capital denominator to the ratio used in the model."
    },
    {
        "image": "corpus/edgar/0001140361-26-010587/ny20065855x4_ex-c1/ny20065855x4_ex-c1slide3.jpg",
        "question": "Which questions need answers before negotiations begin?",
        "form": "Committee phase map with conditional exits",
        "reason": "An outline marks the current phase. A later branch separates agreement, withdrawal and an unfriendly approach.",
        "caution": "The diagram shows possible paths. It supplies no evidence that the committee authorized negotiations."
    },
    {
        "image": "corpus/edgar/0001140361-26-010587/ny20065855x4_ex-c6/ny20065855x4_ex-c6slide7.jpg",
        "question": "Which obstacles surfaced in conversations with prospective buyers?",
        "form": "Contact register and decline themes",
        "reason": "Stars mark completed outreach calls beside a register of contacted parties. The opposite column groups objections.",
        "caution": "The identities are redacted. Avoid assigning an objection to any particular investor."
    },
    {
        "image": "corpus/edgar/0001140361-26-010587/ny20065855x4_ex-c6/ny20065855x4_ex-c6slide10.jpg",
        "question": "Did the valuation gap change after the public offer?",
        "form": "NAV discount history with an event window",
        "reason": "A shaded interval separates the later period. The table above gives averages over multiple horizons, including an unaffected cutoff.",
        "caution": "A single closing discount can differ materially from a period average. Match the dates and peer weights."
    },
    {
        "image": "corpus/edgar/0001140361-26-010587/ny20065855x4_ex-c6/ny20065855x4_ex-c6slide76.jpg",
        "question": "Which peers resemble the manager in both size and asset composition?",
        "form": "Asset manager scale and mix register",
        "reason": "Regional and strategy groups have separate medians. Dollar amounts sit beside the corresponding shares of assets managed.",
        "caution": "Real estate can overlap with alternative assets. Check the classifications before summing exposures."
    },
    {
        "image": "corpus/edgar/0001193125-26-102445/d51338dex99ciii/g51338excivp6g1.jpg",
        "question": "How late in the year must new initiatives lift sales?",
        "form": "Store maturity and initiative matrix",
        "reason": "Quarterly rows split baseline growth from initiative contributions for mature sites, developing sites and the whole company. Highlighted cells locate the expected acceleration.",
        "caution": "Reconcile the company result with sales weights. Site cohorts can have very different starting revenues."
    },
    {
        "image": "corpus/edgar/0001104659-25-096123/tm2524948d6_ex99-c2/tm2524948d6_ex99-c2img012.jpg",
        "question": "How does the discounted enterprise value compare with recent earnings?",
        "form": "DCF schedule with implied multiple cross-check",
        "reason": "The selected valuation band sits between the cash flow build and multiples implied by several historical and forecast denominators.",
        "caution": "Check the units and period for each denominator. Keep the terminal year outside the explicit forecast sum."
    },
    {
        "image": "corpus/edgar/0001104659-25-095315/tm2526645d2_ex99-c2/tm2526645d2_ex99-c2img015.jpg",
        "question": "What does an earnings-based exit assumption imply for sales and EBITDA?",
        "form": "Terminal multiple consistency table",
        "reason": "A dividing line separates peer ranges and medians from the chosen EBIT multiple and its equivalents on other measures.",
        "caution": "Only one valuation assumption was chosen. The equivalent multiples are linked calculations."
    },
    {
        "image": "corpus/edgar/0001104659-25-090959/tm2524150d3_ex99-cv/tm2524150d3_ex99-cvg009.jpg",
        "question": "Which businesses merit inclusion in the core peer set?",
        "form": "Peer eligibility and segment overlap",
        "reason": "Logo groups align with reasons for inclusion and estimated segment overlap. A colored rail separates core and secondary comparisons.",
        "caution": "Overlap estimates can cover the same activities. They are unsuitable for constructing a revenue mix."
    },
    {
        "image": "corpus/edgar/0001104659-25-090959/tm2524150d3_ex99-cxiii/tm2524150d3_ex99-cxiiiimg005.jpg",
        "question": "How much value depends on the buyer realizing savings?",
        "form": "Parallel standalone and synergy bridges",
        "reason": "Both bridges start from one standalone midpoint. The second isolates a subtotal before tax savings and each has a range reconciliation above.",
        "caution": "The bridges describe alternate outcomes. Adding the two uplifts would reuse the same starting business."
    },
    {
        "image": "corpus/edgar/0001104659-25-090959/tm2524150d3_ex99-cxiii/tm2524150d3_ex99-cxiiiimg006.jpg",
        "question": "Which business line drives the greatest change in value for the selected shock?",
        "form": "Segment exposure and two-sided shocks",
        "reason": "Revenue weights and starting assumptions precede a pair of impact bars on each row. Financing inputs appear on the same dollar scale.",
        "caution": "Compare the size and units of the shocks before reading bar length as an inherent measure of risk."
    },
    {
        "image": "corpus/edgar/0001104659-25-090621/tm2523589d2_ex16-cvi/pg_exhibit16c6page4-4c.jpg",
        "question": "How comparable are recent fiber deals to the business under review?",
        "form": "Fiber network transaction scorecard",
        "reason": "A single column per target links network buildout and subscriber penetration to valuation per home passed and per subscriber.",
        "caution": "Rapid subscriber growth can reflect a small starting base. Check penetration and whether figures refer to the fiber business alone."
    },
    {
        "image": "corpus/edgar/0001213900-25-086880/ea025533301ex99-cii_sapiens/ex99c2_007.jpg",
        "question": "Which reviews need information before the proposed signing date?",
        "form": "Diligence workplan with meeting dependencies",
        "reason": "A shared weekly axis ties workstreams to management calls, access to information and signing. The access row identifies the event starting the review clock.",
        "caution": "A delay in receipt of data can move the review deadline. The calendar is conditional."
    },
    {
        "image": "corpus/edgar/0001213900-25-086880/ea025533301ex99-cv_sapiens/ex99c5_011.jpg",
        "question": "How much of the growth advantage survives an organic comparison?",
        "form": "Reported growth with organic callouts",
        "reason": "The company has a separate organic marker within each of two peer panels. Dashed lines locate the group medians.",
        "caution": "One panel covers a single year and the other compounds over two years. Check acquisition treatment in the peer data."
    },
    {
        "image": "corpus/edgar/0001140361-25-029188/ny20049415x7_ex-c5/ny20049415x7_ex-c5slide9.jpg",
        "question": "How many conversations progressed to a written indication?",
        "form": "Outreach counts with participant rosters",
        "reason": "Descending columns count the parties at four milestones. Small registers above the bars identify disclosed participants at each stage.",
        "caution": "Several names are withheld. Use the stated counts instead of counting visible logos."
    },
    {
        "image": "corpus/edgar/0001140361-25-029188/ny20049415x7_ex-c5/ny20049415x7_ex-c5slide18.jpg",
        "question": "How does a growth revision affect the multiple suggested by peers?",
        "form": "Regression with scenario projections",
        "reason": "Guides trace different growth assumptions to a fitted line and back to the multiple axis. The scattered points show dispersion around the line.",
        "caution": "The fit excludes some observations. Review exclusions and nearby dispersion before applying the result."
    },
    {
        "image": "corpus/edgar/0001213900-25-063348/ea024773701ex16-c2_hall/ex99c2_036.jpg",
        "question": "Can available cash meet principal due within a year?",
        "form": "Near-term debt coverage ring",
        "reason": "A narrow segment and callout compare cash with near-term debt. Nearby commentary covers interim funding and going-concern risk.",
        "caution": "The ring measures cash against principal. A full liquidity assessment also needs operating cash flows and payment dates."
    },
    {
        "image": "corpus/edgar/0001193125-25-153528/d947061dex99cvii/g947061dsp084.jpg",
        "question": "How does carrying the financing compare with raising the bid?",
        "form": "Funding duration versus bid increase",
        "reason": "Numbered cases tie financing choices to costs across closing dates. The adjacent schedule translates a price increase into aggregate consideration.",
        "caution": "Interest depends on time to close. A price increase depends on the minority share count."
    },
    {
        "image": "corpus/edgar/0001140361-25-022856/ny20049415x2_exc23/ny20049415x2_exc-23image09.jpg",
        "question": "Why does the final stage show two participants and one active bid?",
        "form": "Consortium funnel by bidder type",
        "reason": "Parallel columns track financial and strategic participants. The final row pairs two logos with one proposal and explains their joint participation.",
        "caution": "The counting unit changes at the end. Reconcile consortium members to proposals before calculating attrition."
    },
    {
        "image": "corpus/edgar/0001193125-25-135574/d946494dex99c1/g946494exc_1p18g1.jpg",
        "question": "What behavior might a committee anticipate from a prospective counterparty?",
        "form": "Negotiating behavior chevrons",
        "reason": "Brief labels point to specific observations about leverage, competitive auctions and transaction complexity. Each row pairs a claim with its rationale.",
        "caution": "These are the adviser's judgments. Verify the supporting deal history before relying on a prediction."
    },
    {
        "image": "corpus/edgar/0001193125-25-135574/d946494dex99c12/g946494exc_12p38g1.jpg",
        "question": "How much future disposal value could reach shareholders today?",
        "form": "Capped proceeds allocation schedule",
        "reason": "Three sets of low and high estimates pass through a cap, a sharing percentage, discounting and a separate risk adjustment.",
        "caution": "Apply the contractual cap before dividing proceeds. Distinguish present value from the final risk-adjusted figure."
    }
]
