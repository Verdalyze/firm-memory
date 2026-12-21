"""AvidXchange process study. Local inputs only. Requires python-pptx for generation."""
from hashlib import sha256
from html import unescape
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'corpus/edgar/0001140361-25-022856/ny20049415x2_exc23'
OUT = ROOT / 'corpus/research/studio/process'


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def packet():
    # Broadridge uses a separate print-break div and 1px white text after each image.
    source = SOURCE / 'exhibit.htm'
    blocks = source.read_text().split('class="BRPFPageBreakArea"')
    pages = []
    for n, block in enumerate(blocks, 1):
        expected = f'ny20049415x2_exc-23image{n:02d}.jpg'
        if re.findall(r'<img src="([^"]+)"', block) != [expected]:
            raise ValueError('Unexpected print page')
        fields = re.findall(r'<font style="font-size: 1px; color: White">(.*?)</font>', block, re.S)
        text = ' '.join(unescape(re.sub('<[^>]+>', '', ' '.join(fields))).split())
        transcription = json.loads((OUT/"transcribed.json").read_text()).get(str(n))
        if transcription:
            text = transcription
        if not text:
            raise ValueError(f'Empty text on {n}')
        pages.append(dict(number=n, image=expected, sha256=digest(SOURCE/expected), text=text))
    if len(pages) != 10:
        raise ValueError('Incorrect book length')
    return dict(source=source.name, sha256=digest(source), targets=[9], pages=pages)


def reconcile(totals, components, joint):
    expected = [a+b for a, b in components]
    if not expected or not 0 <= joint <= min(components[-1]):
        raise ValueError('Invalid participation overlap')
    expected[-1] -= joint
    if expected != totals:
        raise ValueError('Party totals or proposal overlap fail to reconcile')
    return expected


def build():
    from pptx import Presentation
    from pptx.dml.color import RGBColor
    from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
    from pptx.util import Pt

    doc = json.loads((OUT/'packet.json').read_text())
    if doc != packet():
        raise ValueError('Recheck local book before generation')
    ref = doc['pages'][8]
    text = ref['text']
    head, *bullets = text.split(' ? ')
    title = head[2:head.index(' 18')]
    # SEC layer flattens the total column out of order. Use the image for row order.
    cells = [int(i.replace('-', '0')) for i in head.split('investor ')[1].split(' Pure-Play')[0].split()]
    pairs = list(zip(cells[::2], cells[1::2], strict=True))
    if not all('Corpay' in doc['pages'][n-1]['text'] for n in (3,8,9)):
        raise ValueError('Confirm minority identity against all three pages')
    totals = reconcile([18,10,6,3,1], pairs, 1)
    marks = OUT/'marks'
    if json.loads((marks/'index.json').read_text())['source'] != ref['sha256']:
        raise ValueError('Logo crops need source review')
    deck = Presentation()
    def u(v):
        return Pt(v * 1.37)
    deck.slide_width, deck.slide_height = u(700), u(394)
    slide = deck.slides.add_slide(deck.slide_layouts[6])
    shapes = slide.shapes

    def label(x, y, w, lines, size, color='0E0E0E', bold=False, middle=False):
        lines = lines.split('|')
        gap = size*1.22
        frame = shapes.add_textbox(u(x), u(y-gap*len(lines)/2), u(w), u(gap*len(lines))).text_frame
        frame.margin_left = frame.margin_top = frame.margin_right = frame.margin_bottom = 0
        frame.auto_size = None
        frame.word_wrap = False
        frame.vertical_anchor = MSO_ANCHOR.MIDDLE
        for j, t in enumerate(lines):
            p = frame.add_paragraph() if j else frame.paragraphs[0]
            p.alignment = PP_ALIGN.CENTER if middle else PP_ALIGN.LEFT
            p.line_spacing = u(gap)
            p.space_after = p.space_before = 0
            p.text = t
            p.font.name = 'Arial'
            p.font.size = u(size)
            p.font.bold = bold
            p.font.color.rgb = RGBColor.from_string(color)

    def poly(points, color):
        builder = shapes.build_freeform(*points[0], scale=u(1))
        builder.add_line_segments(points[1:], close=True)
        shape = builder.convert_to_shape()
        shape._element.xpath("p:style/a:effectRef")[0].set("idx", "0")
        shape.fill.solid()
        shape.fill.fore_color.rgb = RGBColor.from_string(color)
        shape.line.fill.background()

    def rule(x, y, w, color, h=1):
        poly([(x,y),(x+w,y),(x+w,y+h),(x,y+h)],color)

    label(20, 16, 460, title, 12.7, bold=True)
    rule(20, 23, 43, 'CACACA', 2)
    label(531,26,70,'Pure-Play|PE',10.8,bold=True,middle=True)
    label(605,32,72,'Strategics',10.8,bold=True,middle=True)
    for x in (531,605):
        rule(x,39,71,'151515',2)
    colors = ['69B9FD','2594F7','004D96','003465','002041']
    stages = ['Inbound Interest, Introductory|Dialogue, and Initial Opportunity|Vetting by Potential Buyer',
              'Under NDA','Highly Active in|Post-NDA Diligence','Submitted IOI as|Lead Bidder','Active']
    for i, (color, stage, amount, pair) in enumerate(zip(colors, stages, totals, pairs, strict=True)):
        y = 62+60*i
        poly([(20,y+26),(36,y),(68,y),(84,y+26),(68,y+53),(36,y+53)],color)
        label(20,y+26,64,str(amount) if i<4 else '1⁽ᵃ⁾',13.5,'FFFFFF',True,True)
        right = 311-26*i
        h = 26 if i==4 else 53
        pts = [(84,y),(right,y),(right-round(h*.44),y+h)]
        pts += [(102,y+h)] if i==4 else [(84,y+h),(103,y+26)]
        poly(pts,color)
        label(95,y+h/2,right-107,stage,11.6,'FFFFFF',True,True)
        if i<4:
            rule(20,y+56,660,'D5D9DE')
        for x, n in zip((565,641),pair):
            label(x-24,y+26,48,str(n or '-'),11.5,middle=True)
            if i<4:
                poly([(x-25,y+46),(x+25,y+46),(x,y+66)],colors[i+1])
    for mark,x,w in [('tpg',98,44),('corpay',143,57)]:
        pic = shapes.add_picture(str(marks/(mark+'.png')),u(x),u(333),u(w),u(22))
        pic.name = mark.upper() if mark=='tpg' else 'Corpay'
        pic._element.nvPicPr.cNvPr.set('descr',pic.name)
    import textwrap
    for k, (x,y,width) in enumerate([(318,89,63),(296,142,55),(296,164,57),(270,207,78),
                                     (259,254,70),(259,278,70),(246,327,73)]):
        body = bullets[k]
        if k == 6:
            body = 'The final active bid at $10.00 per share was a single proposal led by TPG with Corpay participating as a minority investor.'
        label(x-7,y-(len(textwrap.wrap(body,width))-1)*4.54,6,'▪',8)
        label(x,y,530-x,'|'.join(textwrap.wrap(body,width)),7.45)
    label(24,374,640,'(a)   '+head.split('Bidder (a) ')[1].split(' 14 ')[0]+'.',5.7)
    label(24,385,640,'Source   AvidXchange, Process Overview, May 5, 2025, pp. 3, 8–9. Reconstruction uses the minority investor named in note (a).',5.7,'354653')
    label(676,374,10,'9',6.3,'004D96',True,True)
    deck.save(OUT/'Process.pptx')


if __name__ == '__main__':
    build()
