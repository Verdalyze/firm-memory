"""Open-reference study of a fleet exhibit, preserving editable counts and returns."""
from pathlib import Path
import json
import re
from hashlib import sha256

OUT = Path('corpus/research/studio/asset-study')
BOOK = Path('corpus/edgar/0001140361-25-040576/ny20057455x1_exc9')
NAVY, BLUE, BLACK, GRAY = '254D80','6A96D0','111111','EAEAEA'


def entries(rows):
    def rate(s):
        if not re.fullmatch(r'(?:\d+\.\d%|\(\d+\.\d%\))',s):
            raise ValueError('Verify chart label')
        return float(s.strip('()%')) / (-100 if s.startswith('(') else 100)
    return [(name,rate(x),rate(y)) for name,x,y in (s.rsplit(' ',2) for s in rows)]


def evidence():
    book = json.loads((OUT/'packet.json').read_text())
    if sha256((BOOK/'exhibit.htm').read_bytes()).hexdigest()!=book['sha256'] or len(book['pages'])!=10:
        raise ValueError('Check source book')
    for page in book['pages']:
        p = BOOK/page['image']
        if p.parent!=BOOK or sha256(p.read_bytes()).hexdigest()!=page['sha256']:
            raise ValueError('Source image changed')
        page['reading'] = json.loads(p.with_suffix('.json').read_text())['text']
    (OUT/'annotated.json').write_text(json.dumps(book,ensure_ascii=False))
    page = book['pages'][3]
    if not page['sha256'].startswith('83daf2f7e480'):
        raise ValueError('Wrong reference page')
    return BOOK/page['image'], page['reading'].replace("'",'’').split(' | ')


def build():
    from PIL import Image
    from pptx import Presentation
    from pptx.util import Pt
    from pptx.dml.color import RGBColor
    from pptx.enum.text import PP_ALIGN, MSO_ANCHOR, MSO_AUTO_SIZE
    from pptx.enum.chart import XL_CHART_TYPE, XL_DATA_LABEL_POSITION, XL_TICK_LABEL_POSITION
    from pptx.chart.data import CategoryChartData
    from pptx.enum.shapes import MSO_SHAPE
    source,t = evidence()
    image = Image.open(source)
    assert image.size == (1650,1275)
    d = Presentation()
    unit = lambda n: Pt(n*72/150)
    rgb = RGBColor.from_string
    d.slide_width, d.slide_height = unit(1650),unit(1275)
    s = d.slides.add_slide(d.slide_layouts[6])

    def fill(obj, ink):
        obj.fill.solid()
        obj.fill.fore_color.rgb = rgb(ink)

    def font(f,size,color=BLACK,bold=False,italic=False):
        f.name,f.size,f.bold,f.italic = 'Liberation Sans', unit(size), bold, italic
        f.color.rgb = rgb(color)

    def label(x,y,w,h,text,size,color=BLACK,bold=False,center=False,italic=False):
        tf = s.shapes.add_textbox(*map(unit,(x,y,w,h))).text_frame
        tf.auto_size = MSO_AUTO_SIZE.NONE
        tf.margin_top = tf.margin_bottom = tf.margin_left = tf.margin_right = 0
        tf.vertical_anchor = MSO_ANCHOR.MIDDLE
        tf.word_wrap = False
        tf.text = text
        for p in tf.paragraphs:
            p.alignment = PP_ALIGN.CENTER if center else PP_ALIGN.LEFT
            font(p.font,size,color,bold,italic)

    def panel(x,y,w,h,color,stroke=None,radius=0):
        kind = MSO_SHAPE.ROUNDED_RECTANGLE if radius else MSO_SHAPE.RECTANGLE
        shape = s.shapes.add_shape(kind,*map(unit,(x,y,w,h)))
        if radius:
            shape.adjustments[0] = radius
        shape._element.xpath("./p:style/a:effectRef")[0].set("idx","0")
        fill(shape,color)
        if stroke:
            shape.line.color.rgb = rgb(stroke)
            shape.line.width = unit(1.7)
        else:
            shape.line.fill.background()

    def crop(name,box):
        path = OUT/(name+'.png')
        image.crop(box).save(path)
        return path

    def picture(path,x,y,w,h,name):
        pic = s.shapes.add_picture(str(path),*map(unit,(x,y,w,h)))
        pic.name=name
        pic._element.xpath('./p:nvPicPr/p:cNvPr')[0].set('descr',name)

    def split(text,indices):
        words=text.split()
        return '\n'.join(' '.join(words[a:b]) for a,b in zip([0]+indices,indices+[len(words)]))

    label(89,100,1490,54,t[1],37.5,NAVY,True)
    for y in (156,1167):
        panel(75,y,1500,4,NAVY)
    for x,i,n in [(75,2,2),(582,9,2),(1089,12,3)]:
        panel(x,175,486,528,GRAY,NAVY,.16)
        label(x+7,191,472,84,split(t[i],[n]),29,NAVY,True,True)
        panel(x+25,277,436,4,'91A5BE')
    ship=crop('vessel',(226,339,297,370))
    for i,y in [(3,324),(4,462)]:
        count,title = t[i].split(' ',1)
        label(118,y,100,44,count,38,NAVY,True)
        label(118,y+44,155,31,title,25)
        for j in range(int(count.rstrip('x'))):
            picture(ship,226+(j%4)*74,(339 if i==3 else 452)+(j//4)*40,71,31,f'{title} {j+1}')
    label(92,574,194,107,split(t[5],[1,2,4]),21,'008000',False,True,True)
    panel(295,569,221,119,GRAY,'008000')
    for i in range(3):
        label(311,581+i*32,205,27,t[i+6],20,italic=True)
    for i,box in [(10,(671,346,743,419)),(11,(670,510,754,578)),(26,(1388,1190,1578,1235))]:
        x,y,r,b=box
        picture(crop('asset'+str(i),box),x,y,r-x,b-y,t[i])
    for i,x,y,k in [(10,768,348,[]),(11,768,502,[]),(13,1183,293,[]),(14,1183,382,[4]),(15,1183,502,[]),(16,1183,591,[4])]:
        value,desc = t[i].split(' ',1)
        label(x,y,360,44,value,38,NAVY,True)
        label(x,y+44,370,31*(1+len(k)),split(desc,k),25)
    # Distinguish the option-inclusive figure from the companion schedule's firm term.
    schedule = BOOK.parent/'ny20057455x1_exc3/ny20057455x1_exc3img01.jpg'
    if not sha256(schedule.read_bytes()).hexdigest().startswith('7403bdd1f32d'):
        raise ValueError('Review the companion schedule again')
    summary = json.loads(schedule.with_suffix('.json').read_text())['text']
    durations = re.findall(r'(?:Firm Duration|Duration Incl\. Options): ([0-9.]+)yrs',summary)
    if len(durations)!=2 or not t[11].startswith(durations[1]+'yr '):
        raise ValueError('Reconcile the separate charter schedule before annotating')
    label(603,594,445,86,f'Including options. Firm term: {durations[0]} years.\nCharter schedule at June 30, 2025\nSEC exhibit 99(c)(3), p. 1',19,NAVY,False,True)
    label(80,724,1490,65,split(t[17],[11]),25,NAVY,True,True)
    panel(75,793,1500,2,NAVY)
    data=CategoryChartData()
    companies,price,total=zip(*entries(t[18:22]))
    data.categories=companies
    names=t[22].split(': ')[1].split('; ')
    fmt='0.0%;(0.0%)'
    for name,series in zip(names,[price,total]):
        data.add_series(name,series,fmt)
    chart=s.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED,*map(unit,(65,790,1316,256)),data).chart
    chart.has_legend=chart.has_title=False
    axis=chart.value_axis
    axis.visible=axis.has_major_gridlines=False
    axis.minimum_scale,axis.maximum_scale=-.21,.87
    cat=chart.category_axis
    cat.tick_label_position=XL_TICK_LABEL_POSITION.LOW
    font(cat.tick_labels.font,20)
    cat.format.line.color.rgb=rgb('777777')
    cat.format.line.width=unit(.8)
    bars=chart.plots[0]
    bars.gap_width=150
    bars.has_data_labels=True
    labels=bars.data_labels
    labels.show_value=True
    labels.number_format=fmt
    labels.position=XL_DATA_LABEL_POSITION.OUTSIDE_END
    font(labels.font,20.5)
    panel(1371,821,203,158,'FFFFFF',BLACK)
    for i,c in enumerate([NAVY,BLUE]):
        fill(chart.series[i].format,c)
        # LibreOffice 26.8 otherwise exports the first loss as a positive bar.
        chart.series[i].invert_if_negative = False
        panel(1387,846+65*i,31,31,c)
        label(1428,828+73*i,145,66,split(names[i],[1,2] if i else [2]),20.5)
    panel(74,1061,1502,78,'DAE6F5',NAVY,.16)
    label(80,1061,1490,78,t[23],23.2,NAVY,True,True)
    label(89,1179,1230,28,f'Reference study of {t[24].title()}, September 11, 2025, p. {t[25]}. Views shown are the adviser’s.',18,NAVY)
    label(89,1213,1200,23,t[27],15)
    d.save(OUT/'Fleet.pptx')


if __name__=='__main__':
    build()
