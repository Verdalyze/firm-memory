"""Visually reviewed strategy and operating exhibits from public bank investor days."""

EXAMPLES = [
    {
        "image": "corpus/research/investor/full-presentation-43.jpg",
        "question": "What does branch expansion buy beyond new locations?",
        "form": "Branch costs and productivity register",
        "reason": "Stacked expenses separate new investment from the existing network. The adjoining metrics show break-even time and output per employee.",
        "caution": "The arrows cover different time spans. Separate annualized historical growth from the one-year outlook."
    },
    {
        "image": "corpus/research/investor/full-presentation-47.jpg",
        "question": "Which parts of the data program support commercial and efficiency gains?",
        "form": "Progress dots with a value split",
        "reason": "A row of dots tracks each modernization effort. Stacked bars split estimated value between revenue and savings.",
        "caution": "The dots indicate stages. They give no dollar attribution to individual initiatives."
    },
    {
        "image": "corpus/research/investor/full-presentation-51.jpg",
        "question": "How does the bank measure service quality at different touchpoints?",
        "form": "Customer experience evidence grid",
        "reason": "Each column pairs two service examples with product images and satisfaction evidence.",
        "caution": "A change in satisfaction points cannot be ranked alongside an absolute promoter score."
    },
    {
        "image": "corpus/research/investor/full-presentation-53.jpg",
        "question": "Where could the next increment of deposit share come from?",
        "form": "Market share bridge by market maturity",
        "reason": "A historical bridge meets a forward bridge at current share. Colors match the prospective contributions to the market groups in the table.",
        "caution": "The prospective contributions are illustrative. Broken axes exaggerate the apparent size of some steps."
    },
    {
        "image": "corpus/research/investor/full-presentation-54.jpg",
        "question": "Which cities have local coverage that outpaces deposit capture?",
        "form": "City tables by penetration band",
        "reason": "City rows pair branch and deposit share within three market groups. Smaller figures record changes since the base year.",
        "caution": "Compare levels and changes separately. A large change can come from a small initial presence."
    },
    {
        "image": "corpus/research/investor/full-presentation-65.jpg",
        "question": "Do recent hires accumulate assets faster than earlier hires?",
        "form": "Advisor vintage curves",
        "reason": "Each hiring class starts at the same tenure origin and carries its own label. Headcounts below show how much evidence supports each curve.",
        "caution": "The newest classes have shorter histories. Compare curves at the same elapsed year."
    },
    {
        "image": "corpus/research/investor/full-presentation-133.jpg",
        "question": "How do two multinational clients use the same payments network?",
        "form": "Matched client case studies",
        "reason": "Two logos anchor parallel accounts of relationship length and the services delivered across countries.",
        "caution": "Case studies identify capabilities. Testing how typical they are requires a broader client sample."
    },
    {
        "image": "corpus/research/investor/full-presentation-135.jpg",
        "question": "How might payments growth accrue to larger providers?",
        "form": "Market drivers with concentration inset",
        "reason": "The center chart tracks concentration between industry adoption measures and examples of client demand.",
        "caution": "An increase in concentration among the largest banks cannot establish the gain of a single bank."
    },
    {
        "image": "corpus/research/investor/BofAInvestorDay_FullPresentation_ADA-33.jpg",
        "question": "How much household coverage does the branch network provide?",
        "form": "Branch point map and service reach",
        "reason": "Location dots show clustering while the adjacent figures distinguish physical access from digital engagement.",
        "caution": "Dots overlap in dense markets. Use the stated reach metric for population coverage."
    },
    {
        "image": "corpus/research/investor/BofAInvestorDay_FullPresentation_ADA-46.jpg",
        "question": "Which loan categories account for a change in balances?",
        "form": "Loan book miniatures",
        "reason": "Each paired chart has credit quality measures beneath it. A separate column gives the combined growth ambition.",
        "caution": "A decline from the original base can coexist with recent quarterly growth."
    },
    {
        "image": "corpus/research/investor/BofAInvestorDay_FullPresentation_ADA-54.jpg",
        "question": "Which cities are scheduled for expansion?",
        "form": "Market entry map by status",
        "reason": "Two colors distinguish previous entries from planned ones. The side panel separates the two sets of addressable deposits.",
        "caution": "Deposits in a target market measure the opportunity. Realized balances depend on share captured."
    },
    {
        "image": "corpus/research/investor/BofAInvestorDay_FullPresentation_ADA-72.jpg",
        "question": "How do customer entry points connect to a common advisory platform?",
        "form": "Wealth service continuum",
        "reason": "A horizontal wealth scale sits above referral channels, team capacity and a shared strip of solutions.",
        "caution": "The channels do not line up one to one with the three wealth bands. Confirm eligibility separately."
    },
    {
        "image": "corpus/research/investor/BofAInvestorDay_FullPresentation_ADA-101.jpg",
        "question": "Which internal businesses introduce new private bank clients?",
        "form": "Referral network and channel results",
        "reason": "The circular diagram connects the bank to referral sources. Each adjacent row gives evidence of the corresponding channel's activity.",
        "caution": "Annual introductions and multiyear asset growth cover different horizons. Avoid summing them."
    },
    {
        "image": "corpus/research/investor/BofAInvestorDay_FullPresentation_ADA-217.jpg",
        "question": "Which parts of the existing network could support new branch markets?",
        "form": "Layered office location map",
        "reason": "State shading separates established coverage from expansion areas. Distinct markers locate offices serving different client groups.",
        "caution": "An advisory office can serve a market without a local retail branch. Check the location type."
    },
    {
        "image": "corpus/research/investor/BofAInvestorDay_FullPresentation_ADA-239.jpg",
        "question": "Does growth come from new corporate groups or deeper coverage of subsidiaries?",
        "form": "Parent and subsidiary onboarding panels",
        "reason": "Parallel charts separate the two client populations and give future targets a patterned fill.",
        "caution": "A subsidiary can belong to an existing group. Summing both panels would overstate independent relationships."
    },
    {
        "image": "corpus/research/investor/BofAInvestorDay_FullPresentation_ADA-268.jpg",
        "question": "What operational information is available to support automation?",
        "form": "Process inventory and automation map",
        "reason": "Counts of documented activities and owners sit above a taxonomy of technology applications. The center band connects the two.",
        "caution": "Counts of processes and activities describe different units. Neither shows how many changes have shipped."
    },
    {
        "image": "corpus/research/investor/services-10.jpg",
        "question": "Which services would a digital asset strategy require?",
        "form": "Digital asset workstreams",
        "reason": "Numbered columns group token services, interoperability, custody and client services. Individual bullets describe deployment status.",
        "caution": "Read the verbs in each column. A development objective can sit next to a live capability."
    },
    {
        "image": "corpus/research/investor/markets-6.jpg",
        "question": "How does a multinational treasury connect to local foreign exchange services?",
        "form": "Treasury route map",
        "reason": "Currency arcs connect a central treasury to regional sites. The legend distinguishes customer locations from bank services.",
        "caution": "The route map illustrates one customer. The adjacent revenue split covers the wider business."
    },
    {
        "image": "corpus/research/investor/markets-15.jpg",
        "question": "Which teams rely on a common calculation platform?",
        "form": "Shared risk platform diagram",
        "reason": "A central system connects a list of users with six outputs through a fan of arrows.",
        "caution": "Shared infrastructure does not imply identical model inputs or a single approval process."
    },
    {
        "image": "corpus/research/investor/wealth-12.jpg",
        "question": "Where is the bank adding staff alongside branch and digital upgrades?",
        "form": "Retail investment pillars",
        "reason": "Four columns separate physical sites, advisor capacity, business coverage and digital tools.",
        "caution": "The shading provides visual order. It does not encode relative spending."
    },
    {
        "image": "corpus/research/investor/us-consumer-cards-6.jpg",
        "question": "How might scale reinforce the attractiveness of card products?",
        "form": "Card business cycle",
        "reason": "Five numbered statements follow the circular path from product choices through loyalty and back to scale benefits.",
        "caution": "The loop proposes a mechanism. Check repeat usage and acquisition costs before inferring a reinforcing effect."
    },
    {
        "image": "corpus/research/investor/us-consumer-cards-12.jpg",
        "question": "How do payment products connect merchant incentives with customer rewards?",
        "form": "Interlocking commerce loops",
        "reason": "Two loops cross at the shared platforms with benefits for each side listed on the outer edges.",
        "caution": "Trace who funds each incentive before estimating its net benefit."
    },
    {
        "image": "corpus/research/investor/financial-overview-7.jpg",
        "question": "How much capital sits above regulatory requirements as payouts rise?",
        "form": "Capital stack and payout panels",
        "reason": "The upper stack identifies required layers and excess capital. Aligned bars below split dividends and repurchases.",
        "caution": "The latest quarter is shorter than the full years. Profit and payout flows require comparable periods."
    },
    {
        "image": "corpus/research/investor/financial-overview-12.jpg",
        "question": "Which outcomes should management monitor for each spending initiative?",
        "form": "Spending priorities and KPI crosswalk",
        "reason": "A single spending envelope sits alongside rows linking priorities to specific operating measures.",
        "caution": "The gradient has no allocation scale. Category budgets cannot be inferred from the height of each row."
    },
    {
        "image": "corpus/research/investor/asset-and-wealth-management-js-3.jpg",
        "question": "Which asset classes use internal strategies or outside managers?",
        "form": "Investment capability shelf",
        "reason": "Asset class columns divide into two tiers. Some mandates span several columns to show shared coverage.",
        "caution": "The headline totals use different asset definitions. Confirm overlap before aggregating."
    },
    {
        "image": "corpus/research/investor/asset-and-wealth-management-js-5.jpg",
        "question": "How do investment strategies compare with their respective benchmarks?",
        "form": "Benchmark return small multiples",
        "reason": "Four paired charts give each strategy its own reference portfolio and label the reported return.",
        "caution": "Check timing, fees and benchmark construction before comparing an internal rate of return with an index."
    },
    {
        "image": "corpus/research/investor/global-banking-and-markets-5.jpg",
        "question": "How might client penetration support a gain in revenue share?",
        "form": "Client reach and wallet share arrows",
        "reason": "An arrow tracks the change in top-provider relationships. A second connects broader franchise evidence to the reported share gain.",
        "caution": "The client count and revenue share measures start in different years. The arrows give no attribution."
    },
    {
        "image": "corpus/research/investor/platform-solutions-6.jpg",
        "question": "Which activity measure accompanies each business balance?",
        "form": "Platform balances and operating drivers",
        "reason": "Three annual bar charts align with client counts, product counts or originations in the rows below.",
        "caution": "Average serviced balances and new originations measure different things. Check whether the bank retains exposure."
    },
    {
        "image": "corpus/research/investor/platform-solutions-8.jpg",
        "question": "What would move a bank from a secondary role to a primary one?",
        "form": "Provider relationship funnel",
        "reason": "The narrowing diagram identifies the services associated with a deeper relationship. A separate column orders growth actions by horizon.",
        "caution": "Widths carry no client counts. A conversion rate requires actual transitions."
    },
    {
        "image": "corpus/research/investor/platform-solutions-9.jpg",
        "question": "How does a common platform support different brands?",
        "form": "Partner product roster",
        "reason": "The final column maps each partner logo to its particular product set after explaining client objectives.",
        "caution": "A product listed for one partner may be unavailable to another. Check the specific agreement."
    },
    {
        "image": "corpus/research/investor/platform-solutions-10.jpg",
        "question": "When might revenue cover the cost of credit?",
        "form": "Credit provision crossover",
        "reason": "Stacked loss components meet the revenue line. The hatched region identifies the emerging surplus and rows below show portfolio maturity.",
        "caution": "The crossover depends on projected loss experience. Stress unemployment and reserve assumptions separately."
    },
    {
        "image": "corpus/research/investor/platform-solutions-11.jpg",
        "question": "How much of the volume expansion appears to come from newer merchants?",
        "form": "Merchant vintage area chart",
        "reason": "A different layer starts for each merchant cohort. The legend links each shade to the year of entry.",
        "caution": "Read a cohort by its band thickness. The upper edge also includes the contributions beneath it."
    }
]
