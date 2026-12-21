"""Open-reference exercise on Project Jewel's December 15 proposal."""
from io import BytesIO
import json
import os
import subprocess

from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.dml import MSO_LINE_DASH_STYLE
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, MSO_AUTO_SIZE, PP_ALIGN
from pptx.oxml.xmlchemy import OxmlElement
from pptx.util import Pt
from pypdf import PdfWriter

from scripts.reference_book import prepare
from scripts.studio_modern_review import ROOT, STUDIO, sheet

SOURCE = ROOT/'corpus/edgar/0001104659-26-008735/tm2534023d8_ex99-cvi'
OUT = STUDIO/'mechanics'
NAVY, RED = '093556', '9C1111'
rgb = RGBColor.from_string


def units(n):
    return Pt(n*.72)


def style(frame, value, size=15, bold=False, color='000000', align='left', underline=False, italic=False):
    frame.word_wrap = False
    frame.auto_size = MSO_AUTO_SIZE.NONE
    frame.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = frame.paragraphs[0]
    p.alignment = {'left':PP_ALIGN.LEFT, 'right':PP_ALIGN.RIGHT, 'center':PP_ALIGN.CENTER}[align]
    p.space_before = p.space_after = Pt(0)
    p.text = value
    p.font.name = 'Arial'
    p.font.bold = bold
    p.font.italic = italic
    p.font.size = units(size)
    p.font.underline = underline
    p.font.color.rgb = rgb(color)


def label(slide,x,y,w,h,value,*args,**kwargs):
    shape = slide.shapes.add_textbox(*map(units,(x,y,w,h)))
    frame = shape.text_frame
    frame.margin_top = frame.margin_bottom = frame.margin_left = frame.margin_right = 0
    style(frame,value,*args,**kwargs)
    return shape


def table(slide,x,y,widths,rows,total=None,subtotal=None,mid=None):
    t = slide.shapes.add_table(len(rows),len(widths),*map(units,(x,y,sum(widths),22.4*len(rows)))).table
    t.first_row = t.horz_banding = False
    for c,width in enumerate(widths):
        t.columns[c].width = units(width)
    for i,row in enumerate(rows):
        for j,value in enumerate(row):
            cell = t.cell(i,j)
            cell.margin_left = cell.margin_right = units(4)
            cell.margin_top = cell.margin_bottom = 0
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            cell.fill.solid()
            cell.fill.fore_color.rgb = rgb('FFFF99' if i==total else 'FFFFFF')
            for edge in 'LRTB':
                line = OxmlElement('a:ln'+edge)
                if (i==total and edge in 'TB') or (i==subtotal and edge=='T') or (mid and i==0 and edge=='B'):
                    line.set('w',str(units(1.7 if i==total else 1)))
                    fill = OxmlElement('a:solidFill')
                    fill.append(OxmlElement('a:srgbClr'))
                    fill[0].set('val','000000')
                    line.append(fill)
                else:
                    line.append(OxmlElement('a:noFill'))
                cell._tc.get_or_add_tcPr().insert(0,line)
            style(cell.text_frame,value,15,i in (0,total,subtotal,mid),align='left' if j==0 else 'right',
                  underline=i==0 and not mid and j==0)
    return t


def build():
    OUT.mkdir(exist_ok=True)
    packet = prepare(SOURCE/'exhibit.htm',[3])
    if packet['sha256']!='ce30463fa3f29bb80d9bf44b4f65feaa815d459c0482a24c14f9d66a905599c6':
        raise ValueError('Review changed packet')
    (OUT/'packet.json').write_text(json.dumps(packet,indent=2))
    original = SOURCE/packet['pages'][2]['image']
    deck = Presentation()
    deck.slide_width,deck.slide_height = units(1100),units(849)
    s = deck.slides.add_slide(deck.slide_layouts[6])
    mark = BytesIO()
    Image.open(original).crop((49,62,120,133)).save(mark,'PNG')
    s.shapes.add_picture(mark,units(49),units(62),units(71),units(71)).name = 'Goldman Sachs, source exhibit'
    label(s,145,61,760,40,'Updated Illustrative Sources & Uses',30.6,True,NAVY)
    label(s,145,103,760,33,'Assumes Purchase Price of $47 per Share | ($ in millions)',22.25,True,NAVY)
    label(s,916,66,134,20,'INVESTMENT',16,False,'515151','right')
    label(s,916,86,134,20,'BANKING',16,False,'515151','right')
    stamp = label(s,683,29,367,30,'DRAFT Preliminary – Subject to Refinement',16.5,True,RED,'center')
    stamp.line.color.rgb = rgb(RED)
    stamp.line.width = units(1.3)
    for y in (167,792):
        rule = s.shapes.add_shape(MSO_SHAPE.RECTANGLE,units(50),units(y),units(1000),units(1))
        rule._element.xpath('./p:style/a:effectRef')[0].set('idx','0')
        rule.fill.solid()
        rule.fill.fore_color.rgb = rgb('242424')
        rule.line.fill.background()

    fixed = [2600,1000,800,1498]
    uses = [7270,395,250]
    cases = [(seed,sum(uses)-sum(fixed)-seed) for seed in (200,275,350)]
    seed,cash = cases[1]
    assert sum(uses)==7915 and [v for _,v in cases]==[1817,1742,1667]
    rows = [('Sources',''),('Term loan financing from banks','$ 2,600'),('Preferred equity','1,000'),
            ('Excess cash from B/S','800'),('Seed Capital held by Company',str(seed)),
            ('Trian Equity Roll','1,498'),('New Cash Equity',f'{cash:,}'),('Total Sources','$ 7,915')]
    assert [int(v.strip('$ ').replace(',','')) for _,v in rows[1:]] == [*fixed[:3],seed,fixed[3],cash,sum(uses)]
    table(s,77,211,[232,88],rows,total=7)
    label(s,402,301,303,22,'Midpoint of the $200 to $350 million range',14.5,italic=True)
    table(s,712,211,[221,90],[('Uses',''),('Equity Value','$ 7,270'),('Debt','395'),
          ('Estimated Transaction Fees','250'),('',''),('',''),('',''),('Total Uses','$ 7,915')],total=7)
    names = [r[0] for r in rows]
    names[0] = '(/) LTM Q3 2025 EBITDA'
    names.insert(3,'   Term Loan and Preferred')
    multiples = ['','3.3 x','1.3 x','4.6 x','1.0 x','0.4 x','1.9 x','2.2 x','10.2 x']
    table(s,77,411,[232,88],list(zip(names,multiples)),total=8,subtotal=3)
    focus = s.shapes.add_shape(MSO_SHAPE.RECTANGLE,*map(units,(309,433,88,45)))
    focus.fill.background()
    focus.line.color.rgb = rgb(RED)
    focus.line.width = units(2.6)
    focus.line.dash_style = MSO_LINE_DASH_STYLE.DASH
    focus._element.xpath('./p:style/a:effectRef')[0].set('idx','0')

    label(s,571,411,452,23,'New cash equity sensitivity (Firm Memory)',15,True,underline=True)
    table(s,567,438,[151,161,144],[('Seed capital','New cash equity','Change vs. base')]+
          [(f'${v}' + (' (base)' if v == seed else ''),f'${c:,}',f'${c-cash}' if c>cash else f'(${cash-c})' if c<cash else '$0') for v,c in cases],mid=2)
    label(s,571,540,457,22,'Each $1 less in seed capital requires $1 more in new cash equity.',15)
    label(s,571,562,457,22,'All other sources and uses stay fixed. The $500 million revolver',15)
    label(s,571,584,457,22,'provides liquidity after closing and contributes no cash here.',15)
    label(s,80,634,900,22,'Notes / Requirements from Letter',15,True,underline=True)
    for i,(before,key,after) in enumerate([
        ('The company ', 'stops', ' paying quarterly dividends after signing.'),
        ('After closing, the company must retain at least ', '$300 million', ' in cash on its balance sheet.'),
        ('After closing, the company must have access to a ', '$500 million', ' committed revolving loan facility.')]):
        p = label(s,80,656+22*i,920,22,before).text_frame.paragraphs[0]
        emphasis = p.add_run()
        emphasis.text = key
        emphasis.font.underline = True
        p.add_run().text = after
    label(s,61,758,986,16,'Source: Goldman Sachs, Project Jewel, December 15, 2025, p. 3, based on Jewel management and Trian / General Catalyst. Fully diluted shares are preliminary.',11.4,italic=True)
    label(s,61,772,986,16,'Transaction expenses are illustrative. Trian rolls its entire stake. Firm Memory reconstructed this schedule and added the sensitivity analysis.',11.4,italic=True)
    label(s,1027,795,23,20,'3',12,align='right')
    s.notes_slide.notes_text_frame.text = (
        'Open-reference research reconstruction. The bank supplied the midpoint only. '
        'New cash equity equals total uses less the term loan, preferred equity, excess cash, '
        'seed capital and Trian rollover. This is a December 15 proposal, not final terms. '
        'https://www.sec.gov/Archives/edgar/data/1274173/000110465926008735/tm2534023d8_ex99-cvi.htm')
    deck.save(OUT/'Jewel.pptx')
    subprocess.run(['soffice',f'-env:UserInstallation=file:///tmp/fm-jewel-{os.getpid()}','--headless',
                    '--convert-to','pdf','--outdir',OUT,OUT/'Jewel.pptx'],check=True)
    writer = PdfWriter()
    writer.add_page(sheet('Janus Henderson   /   December 15, 2025 proposal','Goldman Sachs, page 3',
                    'Firm Memory reconstruction with seed capital sensitivity',original,OUT/'Jewel.pdf',
                    'The equity requirement varies by $150 million across the seed capital range. The proposal uses the midpoint.'))
    writer.write(OUT/'Comparison.pdf')


if __name__ == '__main__':
    build()
