"""Local reference browser and data-aware visual selection for public board exhibits."""
import argparse
import hashlib
import html
import json
from pathlib import Path
import re

if __package__:
    from .research_visual_census import families, question
else:
    from research_visual_census import families, question

# Name, analytical purpose, required evidence, existing annotation pattern, question, review.
FORMS = [
('Valuation table','Valuation','methods assumptions values',r'valuation (?:summary )?table|implied multiples table',
 'Which assumptions explain differences between methods?', 'Align implied multiples with the period and denominator used in each method.'),
('Assumptions table','Drivers','inputs basis',r'assumptions table',
 'Which inputs depend on analyst judgment?', 'Distinguish observed inputs from selected assumptions and explain the choice.'),
('Cohort table','Drivers','cohorts periods metrics',r'cohort table',
 'How does performance change with cohort age?', 'Compare at equal ages and mark periods that have yet to occur.'),
('Terms table','Decision','terms conditions',r'key terms table|term sheet',
 'What must happen for the proposed terms to apply?', 'Keep conditions and expiry dates with the terms they qualify.'),
('Calendar','Process','dates events',r'calendar grid',
 'Which days are available for action?', 'Distinguish working days and calendar days. Mark hard deadlines separately.'),
('Analyst quotations','Comparison','quotes sources dates',r'analyst quote',
 'Why do published estimates diverge?', 'Check wording, publication date and material caveats against the original research.'),
('Range chart','Valuation','low high method',r'football field|range bar|floating bar|valuation range chart',
 'Where does the offer fall across methods?', 'Keep one price axis and identify the offer. Separate reference cases from opinion methods.'),
('Sensitivity analysis','Valuation','assumptions outcomes',r'sensitivity|sensitivities',
 'Which assumptions change the decision?', 'Use a grid for two inputs, a scenario table for discrete cases and a tornado for individual shocks. Identify units and base case. Highlight the boundary where the conclusion changes.'),
('DCF schedule','Valuation','cashflows discount terminal',r'dcf .*table|cash flow (?:build|table|schedule)|discounted cash flow',
 'How do forecast cash flows translate into value?', 'Reconcile the valuation date, discount convention and terminal value before showing the answer.'),
('Cost of capital','Valuation','rates weights',r'wacc|cost of (?:capital|equity)|beta table',
 'What supports the discount rate?', 'Reconcile debt and equity weights and distinguish after-tax and pretax rates.'),
('Equity bridge','Valuation','enterprise adjustments shares',r'bridge table|enterprise value bridge|equity bridge|share count',
 'How does enterprise value become a price per share?', 'Check signs, minority interests, dilution and the date of net debt.'),
('Sum of parts','Valuation','segments values adjustments',r'sum.of.(?:the.)?parts|sotp',
 'Which businesses account for the value?', 'Separate central costs and shared liabilities. Reconcile consolidated value without counting them twice.'),
('Peer table','Comparison','peers metrics',r'comps table|peer .*table|trading multiples table|comparables table',
 'Which companies set the benchmark?', 'Align fiscal years and metrics. Exclude the subject from peer statistics unless explicitly included.'),
('Transaction table','Comparison','deals dates metrics',r'precedent.*table|transaction[s]? table|deal table',
 'Which deals justify the selected multiple?', 'Pair buyer, target, announcement date and multiple. Explain exceptional terms in the relevant column.'),
('Premium table','Comparison','offer reference dates',r'premi(?:um|a).*table',
 'What does the buyer pay above the unaffected price?', 'State the unaffected date and window. A prior close and an unaffected price can differ.'),
('Paired bars','Comparison','categories series',r'clustered|grouped bar|side.by.side bar|paired bar',
 'Where do management and consensus diverge?', 'Match dates, definitions and scenario order across all pairs.'),
('Bars','Comparison','categories values',r'bar chart|column chart|horizontal bar|vertical bar',
 'How do levels compare across a set?', 'Use a zero baseline for lengths. Rank within comparable groups and label medians on the plot.'),
('Dot plot','Spread','observations',r'dot plot|target scatter',
 'How widely do analysts disagree?', 'Keep individual observations visible and label the sample date and median.'),
('Histogram','Spread','observations bins',r'histogram|frequency distribution',
 'Where are observations concentrated?', 'Use consistent bin widths and disclose sample size and edge treatment.'),
('Quartile plot','Spread','q1 median q3 whiskers',r'box.and.whisker|box plot|boxplot',
 'How do the middle half and tails compare across groups?', 'State the whisker rule and sample size. Two endpoints are insufficient. For small groups show each observation.'),
('Quartile table','Spread','q1 median q3',r'quartile|percentile table',
 'Which percentile supports the selection?', 'Verify percentile definitions. A summary statistics table may lack quartiles.'),
('Scatter plot','Spread','x y observations',r'scatter plot|regression|scatter chart',
 'Does a higher growth rate correspond to a higher multiple?', 'Use paired observations, label outliers and avoid causal claims from a fitted line.'),
('Waterfall','Change','start movements end',r'waterfall|bridge chart',
 'Which drivers explain the change between two totals?', 'Require additive, signed contributions that reconcile the two endpoints.'),
('Time series','Change','dates values',r'line chart|share price chart|stock price chart|time series',
 'How did performance evolve over time?', 'Keep periods consistent, separate estimates from actuals and label series at their endpoints.'),
('Indexed lines','Change','dates series base',r'indexed line|relative (?:stock|share) price',
 'Did the company outperform its peers?', 'Use the same base date. State whether returns include dividends.'),
('Growth annotation','Change','start end periods',r'cagr.*arrow|arrow.*cagr|growth arrow',
 'What pace of growth connects two periods?', 'Keep the underlying series visible. Count intervals, not columns. Avoid CAGR for a nonpositive starting value.'),
('Volume and price','Change','dates price volume',r'volume bar|price.volume|volume chart',
 'When did trading activity change alongside price?', 'Align timestamps. Label both units and distinguish event timing from causation.'),
('Tornado chart','Drivers','base shocks impacts',r'tornado',
 'Which individual assumption moves the outcome most?', 'Show comparable shocks and hold the remaining assumptions fixed.'),
('Operating table','Drivers','periods metrics',r'financial (?:summary|projection|forecast)|forecast table|income statement|projections? table|financial table|operating .*table',
 'What operating assumptions drive the forecast?', 'Show units, actual versus forecast periods and denominator definitions. Tie margins to underlying totals.'),
('Stacked bars','Mix','components totals',r'stacked (?:bar|column)',
 'How does the mix differ across categories?', 'Check each total. Use 100% bars for shares, absolute heights when scale matters.'),
('Area chart','Mix','dates components',r'area chart|production profile',
 'How does the mix of production evolve?', 'Reconcile components over time and show the unit and aggregate profile.'),
('Share of total','Mix','components totals',r'pie chart|donut|doughnut',
 'Who owns the company at a single date?', 'Use mutually exclusive interests and identify the dilution basis. Use bars for close comparisons.'),
('Ownership table','Mix','holders shares',r'ownership table|capitalization table|shareholder table',
 'Who controls the votes and economic interests?', 'Distinguish voting power from economic ownership and issued shares from fully diluted shares.'),
('Geographic map','Mix','locations values',r'\bmap\b|geographic footprint',
 'Where are operations concentrated?', 'Scale symbols by the measure and avoid reading geographic area as revenue.'),
('Milestone timeline','Process','dates events',r'timeline|chronology',
 'What happened before the decision?', 'Keep event dates in order and flag future milestones. Show parallel work on separate rows.'),
('Gantt schedule','Process','tasks start end',r'gantt|charter schedule',
 'Which workstreams overlap and constrain closing?', 'Use a shared time axis and identify dependencies and uncommitted dates.'),
('Process flow','Process','steps links',r'flow diagram|process flow|stepped flow|process status diagram|chevron',
 'What must happen before the next step?', 'Use arrows only for sequence or dependence. Label decisions and branches.'),
('Funnel','Process','stages counts',r'funnel',
 'How many bidders advanced at each stage?', 'Track the same cohort and reconcile withdrawals, additions and reentries.'),
('Structure diagram','Process','entities links',r'structure diagram|org chart|organization chart',
 'Which entity owns or transfers each interest?', 'Label direction, ownership percentages and timing. Separate pre-close and post-close structures.'),
('Alternatives matrix','Decision','options criteria',r'matrix|comparison table|alternatives table|status table|tracker table',
 'Which alternative meets the decision criteria?', 'Use the same criteria and evidence standard across options. Keep unknowns distinct from failures.'),
('Sources and uses','Decision','funding uses',r'sources and uses|sources & uses',
 'How will the transaction be funded?', 'Tie sources to uses including fees, refinancing and retained cash.'),
('Logo grid','Decision','entities groups',r'logo grid|logo matrix|logo wall',
 'Which participants belong in each universe?', 'Verify legal entity and date. A logo identifies a participant and does not imply its commitment.'),
]

RULES = {name: dict(purpose=purpose, needs=needs.split(), question=q, check=check)
         for name, purpose, needs, _, q, check in FORMS}


def choose(purpose, available):
    return [name for name, rule in RULES.items()
            if purpose == rule['purpose'] and set(rule['needs']) <= available]


def classify(tags):
    result = []
    for tag in tags:
        matches = [n for n, _, _, pattern, _, _ in FORMS if re.search(pattern, tag, re.I)]
        if any(n in matches for n in ['Stacked bars','Paired bars','Range chart','Tornado chart','Waterfall']):
            matches = [m for m in matches if m != 'Bars']
        if 'Indexed lines' in matches and 'Time series' in matches:
            matches.remove('Time series')
        if 'Sensitivity analysis' in matches and 'Tornado chart' in matches:
            matches.remove('Sensitivity analysis')
        if 'Alternatives matrix' in matches and ('Sensitivity analysis' in matches or 'Logo grid' in matches):
            matches.remove('Alternatives matrix')
        result.extend(matches)
    return list(dict.fromkeys(result))


def index(root):
    folder = root/'edgar'
    seen, rows = set(), []
    for line in (folder/'manifest.jsonl').read_text().splitlines():
        book = json.loads(line)
        location = folder/book['accession']/Path(book['exhibit']).stem
        for page, name in enumerate(book['images'],1):
            p = location/name
            meta = p.with_suffix('.json')
            if not meta.is_file() or not p.is_file() or not p.resolve().is_relative_to(folder.resolve()):
                continue
            d = json.loads(meta.read_text())
            tags = d['chart_types']
            if not tags and d['slide_type'].lower() in {'cover','agenda','section divider','disclaimer','appendix divider'}:
                continue
            key = hashlib.sha256(p.read_bytes()).digest()
            if key in seen:
                continue
            seen.add(key)
            rows.append(dict(company=html.unescape(book['company']), bank=d.get('bank') or 'Unattributed',
                             date=book['date'], page=page, title=d.get('title') or d['slide_type'],
                             kind=d['slide_type'], subject=question(d['slide_type']),
                             table='table' in families(tags), tags=tags, forms=classify(tags), cik=book['cik'],
                             url=book['url'], image=str(p)))
    return rows


def build(root):
    research = root / 'research'
    out = research / 'atlas' / 'Visual Atlas.html'
    out.parent.mkdir(exist_ok=True, parents=True)
    rows = index(root)
    reviewed = research / 'business' / 'examples.json'
    census = research / 'census' / 'results.json'
    notes = json.loads(reviewed.read_text()) if reviewed.exists() else []
    by_path = {str(r['image']): r for r in rows}
    for i, note in enumerate(notes):
        row = by_path[str(root / Path(note['image']).relative_to('corpus'))]
        row.update(note=note, rank=i)
    for row in rows:
        row['image'] = '../../' + Path(row['image']).relative_to(root).as_posix()
        if not row['url'].startswith('https://www.sec.gov/Archives/'):
            row['url'] = ''
    data = dict(rows=rows, rules=RULES,
                questions=json.loads(census.read_text())['questions'] if census.exists() else {})
    template = Path(__file__).with_suffix('.html').read_text()
    out.write_text(template.replace('__DATA__', json.dumps(data).replace('<', r'\u003c')))
    print(out, len(rows), 'pages,', len(notes), 'reviewed,',
          sum(bool(r['forms']) for r in rows), 'classified,',
          sum(len(r['forms']) > 1 for r in rows), 'multiple matches')
    return out


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=Path('corpus'))
    build(parser.parse_args().root)
