"""Visually reviewed public valuation and transaction exhibits for the local atlas."""

EXAMPLES = [
    {
        "image": "corpus/edgar/0001193125-26-495326/d123773dex99ciii/g123773g17p17.jpg",
        "question": "How have other buyers handled tax receivable agreements?",
        "form": "Precedent logo matrix",
        "reason": "Logos sit below the treatment each buyer negotiated, aligned with the benefits and costs above.",
        "caution": "Read the qualifying terms before treating two waivers as equivalent."
    },
    {
        "image": "corpus/edgar/0001193125-26-495326/d123773dex99cxvi/g123773g12k12.jpg",
        "question": "How much of the apparent bid multiple depends on the forecast?",
        "form": "Bid comparison by forecast case",
        "reason": "Each bid retains its column through the equity bridge and three sets of earnings assumptions.",
        "caution": "Compare bids within a single case and fiscal year before changing assumptions."
    },
    {
        "image": "corpus/edgar/0001104659-26-134396/tm2630555d2_ex16-cvii/tm2630555d2_ex16-cviiimg008.jpg",
        "question": "Which analysts value the shares above the offer range?",
        "form": "Broker bars with offer band",
        "reason": "A shaded interval crosses the ranked bars. The adjacent columns explain each broker's valuation basis.",
        "caution": "Check whether forecasts include the divested assets before comparing implied multiples."
    },
    {
        "image": "corpus/edgar/0001104659-26-134396/tm2630555d2_ex16-cvii/tm2630555d2_ex16-cviiimg012.jpg",
        "question": "Which growth assumption would offset a lower exit multiple?",
        "form": "Linked price paths and grid",
        "reason": "The highlighted final points connect to the middle column of a growth sensitivity table.",
        "caution": "Trace the same multiple from the line to its corresponding row. The plotted figures already reflect discounting."
    },
    {
        "image": "corpus/edgar/0001104659-26-134396/tm2630555d2_ex16-cxiv/tm2630555d2_ex16-cxivimg007.jpg",
        "question": "Does the projected growth lead come with a margin advantage?",
        "form": "Ranked peer panels",
        "reason": "Each panel reranks the same logos and marks the peer median. The two highlighted cases show how acquisitions affect rank.",
        "caution": "Follow the company logo across panels because the order changes."
    },
    {
        "image": "corpus/edgar/0001104659-26-134396/tm2630555d2_ex16-cxiv/tm2630555d2_ex16-cxivimg018.jpg",
        "question": "How does financing mix affect the selected discount rate?",
        "form": "Peer beta build and leverage grid",
        "reason": "The peer median feeds a cost calculation above a grid varying beta and leverage.",
        "caution": "The two leverage columns use different denominators. Read the correct ratio before applying the weights."
    },
    {
        "image": "corpus/edgar/0001104659-26-134396/tm2630555d2_ex16-cxv/tm2630555d2_ex16-cxvimg009.jpg",
        "question": "Where do individual analysts cluster relative to the valuation methods?",
        "form": "Valuation ranges with broker dots",
        "reason": "The dots preserve repeated targets and gaps on the same price axis as the valuation bars.",
        "caution": "Reference observations have a separate label. Keep them out of any count of independent valuation methods."
    },
    {
        "image": "corpus/edgar/0001104659-26-134396/tm2630555d2_ex16-cxv/tm2630555d2_ex16-cxvimg014.jpg",
        "question": "Did unusually heavy trading coincide with an announcement?",
        "form": "Event markers over trading volume",
        "reason": "Dated markers connect news to the price path while aligned volume bars identify unusual activity.",
        "caution": "Timing alone cannot isolate the effect of news. Volume and price use separate scales."
    },
    {
        "image": "corpus/edgar/0001104659-26-134396/tm2630555d2_ex16-cxv/tm2630555d2_ex16-cxvimg023.jpg",
        "question": "How much equity value comes from future tax savings?",
        "form": "Tax utilization and present value",
        "reason": "The utilization schedule separates tax attributes by type and the paired strips translate the benefits into aggregate and per-share values.",
        "caution": "Inspect the final period carefully. It pools several years of benefits."
    },
    {
        "image": "corpus/edgar/0001213900-26-123393/ea031294901ex99-ciii/ea031294901_ex99-c5img24.jpg",
        "question": "How does a long production decline affect asset valuation?",
        "form": "Production profile and NAV schedule",
        "reason": "Stacked production profiles show when the assets run down. The schedule below traces asset value to a share price across discount rates.",
        "caution": "Daily output and cumulative reserves have different units. Reconcile the production horizon before comparing totals."
    },
    {
        "image": "corpus/edgar/0001213900-26-123393/ea031294901ex99-ciii/ea031294901_ex99-c5img25.jpg",
        "question": "Which price assumption moves net asset value most?",
        "form": "Two-sided commodity shocks",
        "reason": "Bars diverge from a central baseline, with each shock and its dollar impact printed in the same row.",
        "caution": "A percentage cost shock and a dollar price shock have different scales. The ranking depends on the chosen shocks."
    },
    {
        "image": "corpus/edgar/0001104659-26-120740/tm2628180d1_ex99-cviii/tm2628180d1_ex99-cviiiimg021.jpg",
        "question": "Do precedent transactions look equally expensive on earnings and book value?",
        "form": "Deal multiples with earnings strip",
        "reason": "Each transaction pairs a book multiple bar with an earnings multiple in a small oval. Separate median lines identify the cohorts.",
        "caution": "Keep missing earnings observations out of the earnings median. The deal can still contribute to the book multiple."
    },
    {
        "image": "corpus/edgar/0001213900-26-114469/ea030984401ex99-c2/ea030984401_ex99-c2img4.jpg",
        "question": "How often did the stock trade in the bid range?",
        "form": "Price path with frequency inset",
        "reason": "A horizontal band locates the bid in time and the inset counts days at each price level.",
        "caution": "The inset weights days equally. Trading volume could have a different distribution."
    },
    {
        "image": "corpus/edgar/0001213900-26-114469/ea030984401ex99-c3/ea030984401_ex99-c3img8.jpg",
        "question": "When did consensus move outside management guidance?",
        "form": "Guidance ranges and consensus diamonds",
        "reason": "Quarterly floating bars show the bounds of guidance and diamonds mark the matching consensus estimates.",
        "caution": "The last observation compares point estimates. Avoid reading it as a zero-width guidance range."
    },
    {
        "image": "corpus/edgar/0001140361-25-040576/ny20057455x1_exc2/ny20057455x1_exc2img08.jpg",
        "question": "Did research analysts cut profit forecasts before changing their ratings?",
        "form": "Forecast revision steps",
        "reason": "Stepped earnings estimates sit below a broker table and a monthly history of rating proportions.",
        "caution": "Watch for changes in broker coverage and keep the forecast year fixed when tracing revisions."
    },
    {
        "image": "corpus/edgar/0001140361-25-040576/ny20057455x1_exc4/ny20057455x1_exc4img16.jpg",
        "question": "How much of the equity sits outside the largest holder?",
        "form": "Holder register and ownership pie",
        "reason": "The pie groups smaller positions while the separate institutional and insider registers retain exact holdings.",
        "caution": "Look through the residual category before equating it with tradable float."
    },
    {
        "image": "corpus/edgar/0001140361-25-040576/ny20057455x1_exc4/ny20057455x1_exc4img26.jpg",
        "question": "When would the company need its credit facility?",
        "form": "Liquidity bands and revolver draws",
        "reason": "Matched cash and liquidity panels show how the same downside scenario crosses the minimum balance. The lower panel tracks borrowing.",
        "caution": "Check covenants and draw availability before treating the whole facility as usable cash."
    },
    {
        "image": "corpus/edgar/0001140361-25-040576/ny20057455x1_exc6/ny20057455x1_exc7img05.jpg",
        "question": "Which revisions change the committee valuation before charter rates move?",
        "form": "Assumption bridge and rate scenarios",
        "reason": "A waterfall isolates model revisions. Its closing value becomes the central bar of the rate scenarios.",
        "caution": "Adding the central bar to the bridge would count the adjusted value twice."
    },
    {
        "image": "corpus/edgar/0001140361-25-040576/ny20057455x1_exc10/ny20057455x1_exc8img05.jpg",
        "question": "What would existing contracts add to charter-free asset values?",
        "form": "Charter adjustment to fleet NAV",
        "reason": "A vessel register feeds a net asset bridge, with the contract adjustment isolated after the debt and working capital steps.",
        "caution": "Several vessel inputs are redacted. Only the visible subtotals can be reconciled."
    },
    {
        "image": "corpus/edgar/0001140361-26-039675/ny20082659x2_ex99-c6/ny20082659x2_ex99-c6img19.jpg",
        "question": "How much of the apparent earnings base disappears under the peer convention?",
        "form": "Compensation normalization bars",
        "reason": "A split column isolates the compensation adjustment beside peers already reporting on the comparison basis.",
        "caution": "A full-height peer column means its earnings already reflect the chosen treatment. It says nothing about the absence of compensation."
    },
    {
        "image": "corpus/edgar/0001193125-26-377697/d75849dex99cviii/g75849dsp121.jpg",
        "question": "Does the offer exceed prices at which most shares traded?",
        "form": "Trading volume histograms",
        "reason": "Two windows distribute traded shares across price bins and locate the unaffected price and offer.",
        "caution": "The longer window uses different bin boundaries. Compare dollar intervals and remember that one share can trade repeatedly."
    },
    {
        "image": "corpus/edgar/0001140361-26-034886/ny20080231x2_ex-c12/ny20080231x2_exc12-img16.jpg",
        "question": "What book multiple does the peer relationship imply at the selected return on equity?",
        "form": "Regression and implied multiple ladder",
        "reason": "The fitted line connects labeled peer points to a table of modeled outcomes. A highlighted row links the chosen return to implied value.",
        "caution": "Test sensitivity to influential peers and check the return units before substituting percentages into the equation."
    },
    {
        "image": "corpus/edgar/0001193125-26-377066/d81410dex99c6/g81410exc6p10g1.jpg",
        "question": "Does aggregate deal value reflect more deals or larger deals?",
        "form": "Deal value by clinical stage",
        "reason": "Stage-colored columns sit above deal counts and average sizes. A separate panel tracks partnerships.",
        "caution": "The latest year is incomplete. Check the exceptional transaction adjustment before comparing average sizes."
    },
    {
        "image": "corpus/edgar/0001193125-26-362085/d75151dex9916cxxv/g75151ex16cxxvp21g1.jpg",
        "question": "Can the target price change while recommendations stay stable?",
        "form": "Recommendation mix with price overlay",
        "reason": "Monthly rating shares sit behind separate target and market price lines. A dated broker register identifies the underlying methods.",
        "caution": "Read prices on the dollar axis. The broker table represents a snapshot of coverage."
    },
    {
        "image": "corpus/edgar/0001140361-26-014631/ny20068726x2_excxii/ny20068726x2_excxiislide20.jpg",
        "question": "Which operating assumption creates the greatest downside to discounted value?",
        "form": "Paired input and output ranges",
        "reason": "Each row links an input span and base marker to the implied price interval. A shared vertical guide anchors the valuation comparison.",
        "caution": "A selected base can sit near one end of the range. Preserve the asymmetry in the downside case."
    },
    {
        "image": "corpus/edgar/0001104659-26-043531/tm2611660d2_ex99-cxiii/tm2611660d2_ex99-cxiiiimg009.jpg",
        "question": "Is the mean premium representative of the deal sample?",
        "form": "Acquisition premium histogram",
        "reason": "Counts above equal-width bins expose the upper tail. Summary statistics identify the distance between the median and mean.",
        "caution": "Use the same lookback, consideration type and transaction size screen when adding deals."
    },
    {
        "image": "corpus/edgar/0001193125-26-142359/d847314dex99c3/g847314g00g14.jpg",
        "question": "Which awards dilute the share count at the proposed price?",
        "form": "Strike ladder and dilution rollup",
        "reason": "The option schedule traces exercise proceeds through share repurchases. Lettered subtotals carry awards into the final share count.",
        "caution": "Recompute both exercise eligibility and repurchases when the offer changes."
    },
    {
        "image": "corpus/edgar/0001193125-26-073346/d60092dex99civ/g60092stamp054.jpg",
        "question": "What equity value remains after receivables are collected over time?",
        "form": "Liquidation collection schedule",
        "reason": "Annual columns track gross collections, costs and discounted proceeds before a separate balance sheet reconciliation.",
        "caution": "Check how much of the opening receivables balance is collectible and when each payment occurs."
    },
    {
        "image": "corpus/edgar/0001193125-26-073346/d60092dex99civ/g60092stamp056.jpg",
        "question": "Why choose one end of the marketability discount range?",
        "form": "Marketability discount decision table",
        "reason": "Two quantitative reference ranges lead into a directional assessment of security restrictions, distributions and exit options.",
        "caution": "The qualitative judgments have no stated numeric weights. Treat the final selection as an analyst judgment."
    },
    {
        "image": "corpus/edgar/0001193125-25-230454/d10665dex99c1/g10665dsp026.jpg",
        "question": "Does relative underperformance persist across holding periods?",
        "form": "Horizon-specific peer rankings",
        "reason": "Three independently sorted bar charts retain company logos, highlight the index benchmarks and mark each peer median.",
        "caution": "Bar lengths use different scales and some extreme observations have axis breaks. Compare the printed returns across panels."
    }
]
