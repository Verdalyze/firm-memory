"""Reviewed reference worklist. Review labels are tied to image hashes, never search rank."""
import hashlib
import json
import os
from html import escape
from pathlib import Path
from scripts.visual_missing import OUT

# Component, required evidence and a specific failure to check in a reconstruction.
PLAYBOOK = {
 'Process': [
 ('c9b3b77bd9dd','Funnel with count matrix','Stage totals by participant type','Reconcile each stage against row totals.'),
 ('f6063ca76c02','Parallel bidder cohorts','Round, role and submission status','Keep potential followers outside submitted bids. Preserve redactions.'),
 ('1f18da748c40','Status lanes','Party, milestone and current disposition','Separate declined parties from nonresponders.'),
 ('35f8e2c5ef35','Branched roadmap','Tasks, phases, dependencies and decisions','Show which routes converge before approval.'),
 ('82b12d8d6f9e','Gantt with milestone symbols','Start, end and decision date for each workstream','Anchor all lanes to one calendar.'),
 ('0ee9c5c3a0b0','Calendar above deadline ledger','Dates, actions and owner','Tie every highlighted date to an action below.'),
 ('77badcc27c12','Funding structure with image insets','Entities, ownership and funding paths','Distinguish capital contribution from control.'),
 ],
 'Operating economics': [
 ('54b0cda8d822','Peer mix matrix','Segment shares and eligible peer set per metric','Make unavailable cells explicit. Use the same segment colors throughout.'),
 ('532e344b013a','Linked concentration rings','Separate customer, geographic and shareholder totals','Label the denominator under each ring.'),
 ('cbad38f7030e','Ownership table with rings','Shares, votes and dilution by holder','Verify each voting versus economic denominator.'),
 ('5a01f24df2f9','Margin strip above bars','Unit economics and volumes by period','Align every margin annotation with its period.'),
 ('606ba364a7b7','Four linked operating panels','Sales, costs and margins by period','Preserve common periods and actual versus forecast styling.'),
 ('83daf2f7e480','Fleet pictograms and return bars','Vessel categories, counts and return definitions','Count one hull per vessel. Separate price and total returns.'),
 ('7403bdd1f32d','Contract coverage schedule','Asset, committed interval and extension options','Differentiate fixed periods from optional extensions.'),
 ('5d3c8e9bf361','Diligence effort indicators','Categories and documented intensity scale','Keep qualitative effort separate from percentage complete.'),
 ],
 'Market evidence': [
 ('3179685aca40','Dated events on price and volume','Event date, price and volume','Anchor each label to its date. Avoid causal attribution.'),
 ('6e45207c42c8','Industry series with management commentary','Forecast series and dated quotations','Keep management language apart from broker forecasts.'),
 ('9f3d06416377','Broker estimates beside citations','Broker, estimate date, upside and quote','Tie each quotation to its source and date.'),
 ('9ad1e9e9f2c2','Tiered peer logos','Entity, rationale and tier','Check legal entity and explain each peer group.'),
 ('f7440ec8430a','Advisory credentials ledger','Client, date, role, deal scope and contribution','List roles explicitly. A company logo alone cannot establish a mandate.'),
 ('0f813ffb6691','Event map with research evidence','Event location, date and source','Separate event locations from operating assets.'),
 ],
 'Geography and products': [
 ('fcbaa822f0e9','Property map with photo key','Property names, coordinates and authorized images','Match every pin to the correct property.'),
 ('47474cac78b2','Illustrated device workflow','Inputs, device sequence, connectivity and end user','Verify each handoff before drawing an arrow.'),
 ('b0fd8a1b6b1c','Branch locations with coverage regions','Geocoded sites and service territories','Separate point locations from market coverage.'),
 ('c3cc09840101','Cross-border network and share inset','Routes, destinations, market coverage and denominator','Do not encode volume in lines without amounts.'),
 ('12394db8f9a0','Product families with physical images','Approved product images, tiers and features','Keep the correct product and eligibility rules together.'),
 ('cd1877f6ceea','Product interface evidence','Authorized dated screens and use cases','Use a readable crop of each real interface.'),
 ('f67cc9388ab2','Two-sided product loop','Participants, value exchanged and dependencies','Label each direction and avoid implied financial flows.'),
 ('c6807712eb5c','Launch timeline with marks','Commercial launch dates and product identities','Separate launches from announcements.'),
 ],
}


def build(rows, folder):
    by_id = {r['id']:r for r in rows}
    html = ['''<!doctype html><meta charset="utf-8"><title>Exhibit worklist</title>
<style>body{max-width:1200px;margin:3vw auto;padding:0 2%;font:16px/1.45 Arial;color:#162e3b}
h1,h2{font:normal 38px Georgia}h2{font-size:27px;border-bottom:2px solid #143847;padding-bottom:10px}
section{display:grid;grid-template-columns:repeat(auto-fit,minmax(315px,1fr));gap:32px}
img{width:100%;object-fit:contain;aspect-ratio:1.4;background:#f6f8f8}
h3{margin-bottom:5px}a{color:#006255}small{display:block;color:#556675}p{margin-top:8px}nav a{margin-right:25px}
</style><h1>Exhibit worklist</h1><p>Open an image to inspect the original. The source link opens the filing or investor presentation.
SEC image numbers follow exhibit order. These are research references. Confirm rights before reusing assets.</p>''']
    html.append('<nav>'+''.join(f'<a href="#s{i}">{group}</a>' for i,group in enumerate(PLAYBOOK))+'</nav>')
    for i,(group,items) in enumerate(PLAYBOOK.items()):
        html.append(f'<h2 id="s{i}">{group}</h2><section>')
        for digest,name,needs,check in items:
            row=by_id.get(digest)
            if not row:
                html.append(f'<article><h3>{name}</h3>Reference unavailable</article>')
                continue
            p=Path(row['image'])
            if not p.resolve().is_relative_to(Path('corpus').resolve()) or not hashlib.sha256(p.read_bytes()).hexdigest().startswith(digest):
                raise ValueError('Reference changed')
            url=row['url']
            if not url.startswith(('https://www.sec.gov/Archives/','https://www.citigroup.com/','https://d1io3yog0oux5.cloudfront.net/','https://www.goldmansachs.com/')):
                raise ValueError('Unreviewed source host')
            src=escape(os.path.relpath(p,folder))
            label='image' if row['collection']=='Deal books' else 'PDF page'
            html.append(f'''<article><a href="{src}"><img loading="lazy" src="{src}" alt="{name}"></a>
<h3>{name}</h3><a href="{escape(url)}" rel="noreferrer">{escape(row['company'])} · {label} {row['page']}</a>
<p>{needs}</p><small>{check}</small></article>''')
        html.append('</section>')
    (folder/'Worklist.html').write_text(''.join(html))


if __name__=='__main__':
    build(json.loads((OUT/'sample.json').read_text()),OUT)
