"""Build the local non-valuation reading set from reviewed public exhibit identifiers."""
import json
from pathlib import Path

if __package__:
    from .business_examples import EXAMPLES as business
    from .discovery_examples import EXAMPLES as discovery
else:
    from business_examples import EXAMPLES as business
    from discovery_examples import EXAMPLES as discovery

CASES = [
    ('ny20069883x4_exc2img009.jpg', 'Operations',
     'How much of the 2026 new-business target does the pipeline cover?',
     'Probability-weighted opportunities cover about 59% of the target, leaving a $3.5m gap.',
     'The December 2025 snapshot shows $5.0m weighted and $12.7m unweighted 2026 revenue against an $8.5m target. The footnote splits the target into $5.6m and $2.9m.',
     'The $44.7m figure measures unweighted contract value across periods. The local OCR also drops the decimal in $8.5m.'),
    ('ny20069883x4_exc2img010.jpg', 'Customers',
     'Does the larger customer group generate most of the revenue?',
     'Life Sciences accounts for just over half of customers but only about 22% of estimated revenue.',
     'In 2025E, Life Sciences has 23 of 43 customers. Its average revenue per customer is about $0.2m versus $0.8m in Life Sciences Services.',
     'The customer count covers contributors during the year. It cannot establish year-end retention.'),
    ('tm2611054d2_ex99-c3img003.jpg', 'Customers',
     'How much of IHS revenue could come from MTN in Nigeria?',
     'The overlap could represent roughly 21% to 59% of revenue. The page does not pin down a single figure.',
     'In Q3 2025 MTN represents 62% of revenue and Nigeria 59%. The smallest possible overlap is 62% + 59% − 100%. The smaller share caps the overlap.',
     'Multiplying the two shares assumes independence. MTN’s 26% equity stake has a different denominator.'),
    ('ny20049415x7_ex-c5slide9.jpg', 'Process',
     'Where did the outreach process lose the most participants?',
     'The largest absolute decline came before the process-letter stage. Seven of 14 introductory conversations advanced that far.',
     'The page counts 14 conversations, seven parties at the letter stage, four in diligence and two indications of interest.',
     'The final step also halves the count. Redacted rosters prevent independent verification of each participant’s path.'),
    ('ny20049415x2_exc-23image09.jpg', 'Process',
     'How many proposals remained after three bidders led indications of interest?',
     'One proposal remained. TPG led the bid and Corpay participated as a minority investor.',
     'The funnel narrows from 18 initial parties to 10 under NDA, six active in diligence, three lead bidders and one active bid at $10 per share.',
     'Adding the final sponsor and strategic counts would double-count the consortium. Four indications from TPG also represent a single lead bidder.'),
    ('ny20065855x4_ex-c6slide7.jpg', 'Process',
     'How much competitive tension did targeted outreach establish?',
     'The adviser recorded calls with six of nine contacts but reported no meaningful engagement.',
     'Six stars identify completed calls. The adviser cites complexity, leverage, transaction size and potential tax leakage among reasons investors passed.',
     'A redacted roster cannot support attributing a specific objection to an individual firm. The targeted sample cannot establish market-wide interest.'),
    ('tm2534188d1_ex99-ciiimg021.jpg', 'Operations',
     'Does stable forecast revenue imply stable visibility?',
     'Unidentified titles account for about 49% of projected 2028 revenue and 95% of 2029 revenue, even as total revenue changes little.',
     'Unidentified titles rise from $145.2m of $296.3m in 2028 to $278.7m of $293.8m in 2029. The residual falls from $151.1m to $15.1m.',
     'An identified title need not have contracted sales. The exhibit distinguishes project visibility from the Amazon contract.'),
    ('g51338excivp6g1.jpg', 'Operations',
     'Can the business deliver positive same-store sales growth without the initiatives?',
     'The full-year baseline implies a 0.6% decline. Management relies on 4.2 percentage points of incremental growth to reach 3.6%.',
     'The total-company initiative contribution is 0.1 point in Q1 2026E, 2.0 in Q2, 7.3 in Q3 and 7.7 in Q4.',
     'Implementation takes an estimated four to 18 months. The annual contribution cannot be recovered by summing quarterly growth rates.'),
    ('tm2534188d1_ex99-ciiimg030.jpg', 'Strategy',
     'Which city drives the most exposure in the 2028 rollout?',
     'Los Angeles accounts for about 49% of the $14.4m shown for the three 2028 cities.',
     'Los Angeles contributes $7.0m versus $3.7m each for Phoenix and Houston. The operating assumptions include 242 days of build time.',
     'The city entries represent the rollout schedule. They do not establish the entire segment’s annual revenue or a guaranteed opening date.'),
    ('tm2630555d2_ex16-cxvimg005.jpg', 'Strategy',
     'How much of the acquisition program depends on deployment after 2026?',
     'About 93% of the modeled spend comes after 2026. That requires five consecutive years at more than twice the 2026 pace.',
     'The forecast allocates $75m in 2026 and $200m annually in 2027–31. The latter five years account for $1bn of $1.075bn.',
     'The roughly $170m under letters of intent may overlap planned spend. Adding it to the forecast would require transaction-level evidence.'),
    ('ny20083135x2_exc3img05.jpg', 'Strategy',
     'Which market has greater exposure to premium vehicle demand?',
     'The projected UK premium share is 2.5 times the US share in 2028, even after narrowing from 2023.',
     'Premium vehicles account for 27% of UK sales mix in 2023 and 25% in 2028E. The corresponding US shares are both 10%.',
     'These are market mix percentages. They do not determine company revenue mix or relative sales volumes.'),
    ('g63318page084.jpg', 'Strategy',
     'How wide is the US footprint after removing overlap between property categories?',
     'The combined footprint spans 26 US states, plus a Canadian province.',
     'Gaming covers 15 states and other experiential properties cover 17. Six states appear in both groups, so the union is 15 + 17 − 6.',
     'The map counts locations. Rent exposure requires separate weights, including the allocation of the master lease.'),
]


def main():
    images = {Path(e['image']).name: e['image'] for e in business + discovery}
    rows = []
    for name, topic, question, answer, evidence, caveat in CASES:
        image = images[name]
        if not Path(image).is_file():
            raise FileNotFoundError(image)
        rows.append(dict(image=image, topic=topic, question=question, answer=answer,
                         evidence=evidence, caveat=caveat))
    out = Path('corpus/research/studio/analysis.json')
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(rows, ensure_ascii=False, indent=2) + '\n')
    print(out, len(rows))


if __name__ == '__main__':
    main()
