"""Rebuild the local business visual index from public image IDs and original commentary."""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "corpus/research/business/examples.json"

EXAMPLES = [
    {
        "image": "corpus/edgar/0001193125-26-495326/d123773dex99ciii/g123773g11p11.jpg",
        "question": "When should the company contact potential financial partners?",
        "form": "Go/no-go arrow",
        "reason": "The central arrow separates work on the standalone plan from outreach that depends on a decision.",
        "caution": "Treating both columns as active work would imply authorization to contact partners."
    },
    {
        "image": "corpus/edgar/0001140361-26-045394/ny20083135x2_exc2/ny20083135x2_exc2img02.jpg",
        "question": "What can happen if negotiations stall?",
        "form": "Branching roadmap",
        "reason": "Dotted arrows connect negotiations to agreement, withdrawal and an unsolicited approach while shading marks the current phase.",
        "caution": "The forks show possibilities without assigning odds to them."
    },
    {
        "image": "corpus/edgar/0001193125-26-377066/d81410dex99c6/g81410exc6p16g1.jpg",
        "question": "Which external developments could overlap with company milestones?",
        "form": "Parallel catalyst timeline",
        "reason": "Half-year chevrons align company milestones with diagnostics industry events and macroeconomic developments.",
        "caution": "The final open-ended period occupies a similar width to a half year."
    },
    {
        "image": "corpus/edgar/0001104659-25-125664/tm2534188d1_ex99-cii/tm2534188d1_ex99-ciiimg006.jpg",
        "question": "How did production agreements evolve alongside company milestones?",
        "form": "Annotated history arrow",
        "reason": "Pointers above and below the time axis connect agreements and corporate events to their sequence.",
        "caution": "The year markers are unevenly spaced, so distances cannot measure elapsed time."
    },
    {
        "image": "corpus/edgar/0001104659-26-134396/tm2630555d2_ex16-cix/tm2630555d2_ex16-ciximg004.jpg",
        "question": "What needs to happen before the first bid deadline?",
        "form": "Vertical process arrow",
        "reason": "The starred bid date follows outreach, information distribution and diligence, with a review decision underneath.",
        "caution": "Diligence and kickoff overlap even though the phases appear sequential."
    },
    {
        "image": "corpus/edgar/0001104659-26-120740/tm2628180d1_ex99-cv/tm2628180d1_ex99-cvimg007.jpg",
        "question": "Which diligence and approval windows overlap?",
        "form": "Workstream schedule",
        "reason": "Shared week columns place board meetings alongside parallel diligence and documentation tasks.",
        "caution": "A change in buyer feedback could shift the illustrative dates."
    },
    {
        "image": "corpus/edgar/0001104659-26-120740/tm2628180d1_ex99-cvii/tm2628180d1_ex99-cviiimg007.jpg",
        "question": "Where is diligence work concentrated this week?",
        "form": "Calendar with completion table",
        "reason": "Colored day blocks show scheduled sessions while a separate buyer table tracks open questions.",
        "caution": "Counting meetings alone can overstate how many questions have been resolved."
    },
    {
        "image": "corpus/edgar/0001104659-25-125664/tm2534188d1_ex99-cii/tm2534188d1_ex99-ciiimg013.jpg",
        "question": "How much revenue growth comes from changes to the starting base?",
        "form": "Two-stage waterfall",
        "reason": "The intermediate pro forma subtotal separates agreement adjustments from projected operating changes.",
        "caution": "Using reported revenue as the growth baseline can hide the effect of the agreement changes."
    },
    {
        "image": "corpus/edgar/0001104659-25-125664/tm2534188d1_ex99-cii/tm2534188d1_ex99-ciiimg021.jpg",
        "question": "How much future content revenue still needs to be identified?",
        "form": "Stacked revenue visibility chart",
        "reason": "The unidentified titles layer expands as named sources of content revenue taper off.",
        "caution": "An identified title does not guarantee contracted revenue."
    },
    {
        "image": "corpus/edgar/0001104659-25-125664/tm2534188d1_ex99-cii/tm2534188d1_ex99-ciiimg030.jpg",
        "question": "Which cities must open each year to deliver the plan?",
        "form": "City rollout matrix",
        "reason": "Highlighted city and year intersections tie projected revenue to the rollout schedule beside ticket and build assumptions.",
        "caution": "Blank cells may represent periods outside a planned run and should stay distinct from recorded zero sales."
    },
    {
        "image": "corpus/edgar/0001104659-26-063825/tm2611054d2_ex99-c3/tm2611054d2_ex99-c3img003.jpg",
        "question": "How exposed is the company to a customer that also owns shares?",
        "form": "Three concentration rings",
        "reason": "The repeated customer label connects its share of revenue with its ownership stake alongside geographic exposure.",
        "caution": "Revenue and ownership percentages use different denominators and cannot be added."
    },
    {
        "image": "corpus/edgar/0001104659-26-134396/tm2630555d2_ex16-cxv/tm2630555d2_ex16-cxvimg005.jpg",
        "question": "Why does acquired earnings growth continue when annual deal spending levels off?",
        "form": "Acquisition cohorts",
        "reason": "Annual spending bars sit above cumulative adjusted EBITDA contributions colored by acquisition year.",
        "caution": "Comparing the cumulative earnings total with just one year of spending would overstate the return."
    },
    {
        "image": "corpus/edgar/0001140361-26-045394/ny20083135x2_exc3/ny20083135x2_exc3img021.jpg",
        "question": "What rate assumptions should the operating plan consider?",
        "form": "Dot plot and forward curve",
        "reason": "The upper panel shows dispersion in policy rate projections while the lower panel shows the market path for ten-year yields.",
        "caution": "The panels refer to different maturities and cannot be read as forecasts of the same rate."
    },
    {
        "image": "corpus/edgar/0001140361-26-045394/ny20083135x2_exc3/ny20083135x2_exc3img04.jpg",
        "question": "How much do vehicle demand forecasts differ across providers?",
        "form": "Grouped forecasts with medians",
        "reason": "Separate US and UK panels show the range of provider estimates around each forecast median.",
        "caution": "Fewer sources report later years, which can shift the median even without revisions."
    },
    {
        "image": "corpus/edgar/0001140361-26-045394/ny20083135x2_exc3/ny20083135x2_exc3img05.jpg",
        "question": "How does the projected sales mix differ between the US and UK?",
        "form": "Paired 100% stacks",
        "reason": "Consistent category colors reveal the larger premium brand share in the UK across forecast years.",
        "caution": "Equal bar heights conceal the size difference between the two markets."
    },
    {
        "image": "corpus/edgar/0001140361-26-045394/ny20083135x2_exc3/ny20083135x2_exc3img08.jpg",
        "question": "Is service growth accompanied by better coverage of fixed costs?",
        "form": "Revenue and absorption panels",
        "reason": "Service and parts revenue sits above US and UK fixed absorption ratios for the same periods.",
        "caution": "First-half dollars require a comparable prior half before drawing annual growth conclusions."
    },
    {
        "image": "corpus/edgar/0001193125-25-310152/d63318dex99c2/g63318page065.jpg",
        "question": "How much confidence should we place in agreement with consensus?",
        "form": "Forecast pairs with broker counts",
        "reason": "Paired revenue and adjusted EBITDAR bars show the gap to management alongside the number of contributing brokers.",
        "caution": "A close match in the last year rests on fewer estimates."
    },
    {
        "image": "corpus/edgar/0001193125-25-310152/d63318dex99c3/g63318page084.jpg",
        "question": "Where are the real estate assets located?",
        "form": "Portfolio map with callouts",
        "reason": "Shaded states and property callouts distinguish geographic coverage from the examples selected for display.",
        "caution": "Large shaded states can dominate visually even when they contribute little rent."
    },
    {
        "image": "corpus/edgar/0001193125-26-362085/d75151dex9916cxxv/g75151ex16cxxvp17g1.jpg",
        "question": "Which food peers combine growth with strong margins?",
        "form": "Aligned peer charts",
        "reason": "Fixed company columns connect revenue growth, EBITDA growth and EBITDA margin against separate median lines.",
        "caution": "The margin is a single-year level while growth spans several years."
    },
    {
        "image": "corpus/edgar/0001213900-26-114469/ea030984401ex99-c2/ea030984401_ex99-c2img10.jpg",
        "question": "Which divisions face different types of customer concentration?",
        "form": "Segment comparison matrix",
        "reason": "Aligned columns place each division’s financial mix next to exposure, products and acquisition history.",
        "caution": "The concentration measures count different types and numbers of counterparties."
    },
    {
        "image": "corpus/edgar/0001104659-26-043531/tm2611660d2_ex99-cxiv/tm2611660d2_ex99-cxivimg008.jpg",
        "question": "How often did management guidance differ from market expectations?",
        "form": "Guidance history table",
        "reason": "Quarterly rows compare guidance ranges with pre-earnings consensus and highlight full-year results.",
        "caution": "Several updates refer to the same fiscal year and cannot be counted as independent annual outcomes."
    },
    {
        "image": "corpus/edgar/0001193125-26-067535/d95008dex99cii/g95008ex99_c2p11g1.jpg",
        "question": "Does projected profit growth translate into cash generation?",
        "form": "Aligned profit and cash charts",
        "reason": "Matching year columns connect adjusted EBITDA and unlevered free cash flow with margin assumptions.",
        "caution": "The two panels use different scales, so compare the dollar labels before estimating conversion."
    }
]


if __name__ == "__main__":
    for example in EXAMPLES:
        image = ROOT / example["image"]
        if not image.is_file():
            raise FileNotFoundError(f"Missing public exhibit image: {image}")
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(EXAMPLES, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
