"""Reconcile BofA signing and closing assumptions and render both source pages."""
from datetime import date, timedelta
import json
import re

from milestone_signing import BOOK, DATES, OUT, WHITE, BLUE, MSO_SHAPE, build, canvas, pt, verify
from reference_book import prepare


def check():
    book = prepare(BOOK/'exhibit.htm',[4,5])
    if book != json.loads((OUT/'both.json').read_text()):
        raise ValueError('Recheck the two source pages')
    groups,_ = verify()
    dates = {name:DATES[end] for _,tasks in groups for name,_,end,marker in tasks if marker}
    closing = book['pages'][4]['text']
    anchor = date(2026,7,int(re.search('JULY\\s+(\\d+)',closing)[1]))
    if dates['Announcement']!=anchor or not dates['Deliver Financing Commitment']<dates['Signing']<anchor:
        raise ValueError('Pages disagree about order or announcement')
    ranges = [(int(a),int(b)) for a,b in re.findall(r'~(\d+)-(\d+) Days',closing)]
    if len(ranges)!=5:
        raise ValueError('Review complete dated columns')
    windows = [(anchor+timedelta(a),anchor+timedelta(b)) for a,b in ranges]
    if [start.month for start,_ in windows]!=[8,9,9,10,11] or any(a>b or a.month!=b.month for a,b in windows):
        raise ValueError('Month headings inconsistent with day ranges')
    for j,(a,b) in enumerate(windows):
        print(a,b,'overlap with prior in calendar days',max(0,(windows[j-1][1]-a).days+1) if j else 0)
    minimum = int(re.search(r'at least an.*?additional (\d+) days',closing,re.S)[1])
    lo,hi = ranges[2]
    first,last = ranges[3]
    combinations = [y-x for x in range(lo,hi+1) for y in range(first,last+1)]
    print('Endpoint pairs below minimum',sum(d<minimum for d in combinations),'of',len(combinations))
    if max(combinations)<minimum:
        raise ValueError('No feasible clearance date')
    print('Plan to reported signing and announcement shifts',
          (date(2026,7,20)-dates['Signing']).days,(date(2026,7,21)-anchor).days)
    return closing,ranges


def schedule():
    closing,ranges = check()
    columns = json.loads((OUT/'closing.json').read_text())
    deck = build()
    slide,fill,block,text = canvas(deck,closing.split('ASSUMED')[0])
    amber,umber = 'E68C00','645A50'
    arrow = slide.shapes.build_freeform(66,232,scale=pt(1))
    arrow.add_line_segments([(1152,232),(1152,221),(1201,263),(1152,305),(1152,295),(66,295)],close=True)
    fill(arrow.convert_to_shape(),amber)
    edges = [(65,245),(253,433),(441,633),(640,820),(828,1008),(1016,1196)]
    headers = ['Announcement (“A”)']+[f'A + ~{a}-{b} Days' for a,b in ranges]
    for (caption,bullets),(x,right),header in zip(columns,edges,headers,strict=True):
        width = right-x
        mid = (x+right)/2
        text(x,198,width,caption.upper(),17.6,'111111',True,True)
        block(mid-0.8,277,1.6,59,'111111')
        block(mid-16,247,32,32,WHITE,MSO_SHAPE.OVAL)
        block(mid-12,251,24,24,amber,MSO_SHAPE.OVAL)
        block(x,336,width,384,umber)
        block(x+1.5,378,width-3,340.5,WHITE)
        text(x,357,width,header,16,WHITE,True,True)
        top = 382
        for item in bullets:
            indent = 16 if item.startswith('>') else 0
            h = (item.count('|')+1)*15.5*1.28
            block(x+9+indent,top+8,6,6,BLUE)
            text(x+34+indent,top+h/2,width-36-indent,item.lstrip('>'),15.5)
            top += h+4
        if top>720:
            raise ValueError('Column too long')
    block(63,746,1132,73,'E7321F')
    text(63,782,1132,'~4-5 months to complete the process, assuming no setbacks and subject to SEC|comments / regulatory approvals',25,WHITE,True,True)
    text(28,929,20,'3',18)
    block(80,938,111,1,umber)
    text(80,947,200,'Source: BofA IBK assessment.',11)
    text(279,930,693,'Reference reconstruction     /     Utz Brands, Project Go West, June 15, 2026. All dates are illustrative.',11,'535353')
    deck.save(OUT/'Schedule.pptx')


if __name__=='__main__':
    schedule()
