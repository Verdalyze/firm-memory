"""Add financing mix and product status to the open-reference counterparty screen."""
from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE, MSO_CONNECTOR
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from scripts.native_trends import px, paint, rgb, STUDIO


def build():
    folder=STUDIO/'modern'
    deck=Presentation(folder/'Personalis-Final.pptx')
    deck.slide_width=px(1470)
    slide=deck.slides[0]
    original=list(slide.shapes)
    palette = ['006C64','4777A5','9BB9D5']
    ink='182E48'

    def box(x,y,w,h,color):
        s=slide.shapes.add_shape(MSO_SHAPE.RECTANGLE,*map(px,(x,y,w,h)))
        paint(s.fill,color)
        s.line.fill.background()
        s._element.xpath('./p:style/a:effectRef')[0].set('idx','0')
        return s

    def stroke(x,y,x2,y2,color):
        line=slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT,*map(px,(x,y,x2,y2)))
        line.line.color.rgb=rgb(color)
        line.line.width=px(2.2)
        line._element.xpath('./p:style/a:effectRef')[0].set('idx','0')

    def note(x,y,w,v,size=13,color=ink):
        shape=slide.shapes.add_textbox(*map(px,(x,y-10,w,20)))
        t=shape.text_frame
        t.margin_left=t.margin_right=t.margin_top=t.margin_bottom=0
        t.word_wrap=False
        t.vertical_anchor=MSO_ANCHOR.MIDDLE
        p=t.paragraphs[0]
        p.alignment=PP_ALIGN.CENTER
        p.text=v
        p.font.name,p.font.size,p.font.bold='Liberation Sans',px(size),True
        p.font.color.rgb=rgb(color)

    def center(s):
        return (s.top+s.height/2)/px(1)

    data=[s for s in original if s.has_text_frame and s.text]
    for s in original:
        x,y=s.left/px(1),center(s)
        if s.width>px(1000):
            s.width+=px(150)
        elif x>=810 and y<620:
            s.left+=px(150)
        elif 630<y<675 and x>100:
            s.left+=px((x-100)*.13)
        if s not in data:
            continue
        p=s.text_frame.paragraphs[0]
        if s.text=='Potential strategic counterparties':
            p.text='Strategic landscape: potential strategic counterparties'
            p.font.size=px(34)
            s.width=px(1060)
        if s.text in ('Cash¹','Debt²','Equity³'):
            k=['Cash¹','Debt²','Equity³'].index(s.text)
            box(x+2,133,8,8,palette[k])
            p.font.size=px(12)
            s.left+=px(4)
        if s.text=='Illustrative acquisition capacity':
            s.width+=px(150)
            box(800,117,150,1.4,'006C64')
        if s.text.startswith(('Tier ','Notification','obligation')):
            c='E4EDF8' if y<420 else 'FBEDD2' if y<550 else 'E1F0E8'
            s.left=px(46)
            s.width=px(70)
            p.alignment=PP_ALIGN.CENTER
            p.font.size=px(11.5)
            if s.text!='obligation':
                top,h=(222,196) if y<420 else (420,130) if y<550 else (552,64)
                bg=box(42,top,76,h,c)
                s._element.addprevious(bg._element)
        if 810<=x<1050 and 165<y<610:
            mid=x+150+s.width/px(1)/2
            if s.text=='No':
                p.text=''
                stroke(mid-5,y-5,mid+5,y+5,'B64B38')
                stroke(mid-5,y+5,mid+5,y-5,'B64B38')
            else:
                s.top+=px(10)
                if s.text.startswith('NeXT'):
                    note(mid-48,y-10,96,'Collaboration',11,'93610C')
                else:
                    stroke(mid-7,y-10,mid-2,y-5,'006C64')
                    stroke(mid-2,y-5,mid+8,y-16,'006C64')
        if s.text.startswith('Roche examples'):
            p.text='Roche examples include Foundation Medicine, SAGA Diagnostics, Flatiron, GenMark and LumiraDx. Mix uses rounded components shown. Totals may differ due to rounding. A cross indicates no product per the source.'
    note(800,137,150,'Funding mix')
    for i in range(7):
        y=188+66*i
        parts=[s.text for s in data if abs(center(s)-y)<1 and 510<s.left/px(1)<680]
        assert len(parts)==3,parts
        amounts=[0 if a=='–' else float(a.rstrip('⁴')) for a in parts]
        x=811
        for a,c in zip(amounts,palette,strict=True):
            w=126*a/sum(amounts)
            if w>0:
                box(x,y-8,w,16,c)
            x+=w
    deck.save(folder/'Matrix.pptx')


if __name__=='__main__':
    build()
