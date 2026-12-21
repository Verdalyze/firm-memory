"""Reviewed comparisons refer to the displayed left and right images, independent of chronology."""
from pathlib import Path

if __package__:
    from .atlas_extra_pairs import PAIRS
else:
    from atlas_extra_pairs import PAIRS

CASES = [
    ('tm2611660d2_ex99-cvimg011.jpg','tm2611660d2_ex99-cxiiiimg004.jpg',
     'Does faster 2026 growth mean management raised the forecast?',
     'Both pages forecast $531m of adjusted EBITDA for 2026. The base changes from a $510m estimate to a $493m actual for 2025. That lower base explains the printed 4.0% and 7.6% growth rates. Rounded dollars reproduce each rate to about 0.1 percentage point.'),
    ('tm2524150d3_ex99-cvig013.jpg','tm2524150d3_ex99-cxg012.jpg',
     'Which business accounts for the $50m difference in value?',
     'The customer experience midpoint rises from $800m to $850m. The other four contributions stay fixed. The enterprise value midpoint moves from $2,700m to $2,750m and the implied price from $3.86 to $4.05. Check the lower bound of the first multiple range.'),
    ('tm2611660d2_ex99-cximg003.jpg', 'tm2611660d2_ex99-cxiimg007.jpg',
     'Did the premium on the $16 offer change?',
     'Against the $14.01 undisturbed price, the offer premium stays at 14.2%. Against the closing prices of $15.01 on February 20 and $14.90 on February 25, it moves from 6.6% to 7.4%. Keep the date and denominator beside each premium.'),
    ('ny20055352x2_ex16-ciiislid19.jpg', 'ny20055352x2_ex16-civslide22.jpg',
     'Which price range moves when the adjustment changes?',
     'The unaffected price stays at $4.91, so the 30% to 60% premium range still implies $6.38 to $7.86. The adjusted base is $5.16 on the left and $5.20 on the right. The upper end of that second range moves from $8.26 to $8.32.'),
    ('ny20057455x1_exc7img08.jpg', 'ny20057455x1_exc9img04.jpg',
     'Does the proposed price cross a valuation threshold?',
     'The offer line moves from $9.10 to $9.65. Both values sit inside the committee DCF interval of $7.03 to $16.05. The second offer clears the $9.47 analyst reference while the first falls short. Keep the analyst benchmark separate from the primary methods.'),
    ('ny20068726x2_excxivslide8.jpg', 'ny20068726x2_excxvslide7.jpg',
     'What funds the difference in the two transaction sizes?',
     'New sponsor equity is $49.1m on the left and $35.1m on the right. Cash retained is $29.6m and $15.7m, respectively. The $14m funding difference matches the $13.9m change in cash within rounding. Debt stays at $300m and fees at $12.6m.'),
    ('g95008excviiip11g1.jpg', 'g95008excixp10g1.jpg',
     'Can the implied share price change with the same revenue forecast?',
     'Both pages use $1,129m in next-year revenue at year-end 2026. The current multiple is 7.4x on the left and 7.1x on the right. The corresponding future share prices differ by $1.24, from $24.67 to $23.43. The lower rows discount to December 31, 2025 at 10%.'),
    ('g75849page81.jpg', 'g75849page102.jpg',
     'Did analysts change their consensus target?',
     'Both pages show $34.50 and the same 78.7% premium to the undisturbed price. The premium to the current price is 25.9% on the left and 25.3% on the right. The denominator explains the difference.'),
    ('tm2628180d1_ex99-cviiimg021.jpg', 'tm2628180d1_ex99-cviiiimg027.jpg',
     'Can two 1.2x leverage figures represent different debt balances?',
     'Both pages use $332m of adjusted EBITDA. Debt of $401m and $404m gives leverage of 1.208x and 1.217x from the displayed inputs. Rounding to one decimal hides the $3m difference.'),
    ('ea031294901_ex99-c5img17.jpg', 'ea031294901_ex99-c6img17.jpg',
     'Did the company move closer to the peer median?',
     'The company multiple falls from 5.3x to 5.1x. The peer median falls further, from 4.2x to 3.6x. The premium therefore widens from 1.1x to 1.5x. Read the highlighted row together with the median.'),
    ('g947061dsp057.jpg', 'g947061page023.jpg',
     'Does a higher risk-free rate always raise the discount rate?',
     'The risk-free rate is 4.8% on the left and 4.9% on the right. The company historical WACC is 12.9% and 12.8%, respectively. Inspect the simultaneous changes in beta, capital structure and debt cost before attributing the change to one input.'),
] + PAIRS


def comparisons(rows, cases=CASES):
    lookup = {}
    for i,row in enumerate(rows):
        name=Path(row['image']).name
        lookup[name]=None if name in lookup else i
    result=[]
    for first,second,question,answer in cases:
        a,b=lookup.get(first),lookup.get(second)
        if a is None or b is None or rows[a]['cik'] != rows[b]['cik']:
            continue
        result.append(dict(left=a,right=b,question=question,answer=answer))
    return result
