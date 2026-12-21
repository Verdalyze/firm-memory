"""Render reviewed, mutually exclusive opportunity stages as a local PowerPoint exhibit."""
import csv
from decimal import Decimal as D
import re

from . import landscape, render_pptx as ppt

HEADER = ['stage','count','weighted_contract','gross_contract','weighted_revenue','gross_revenue']
INK, TEAL, RUST, MUTED = '162F49','00675E','9B431C','455F73'
P = ppt.PT


def _amount(s):
    if not re.fullmatch(r'[0-9]{1,9}(?:\.[0-9]{1,3})?',s):
        raise ValueError('Use positive or zero amounts with up to three decimal places')
    return D(s)


def read(path):
    stages=[]
    reported=None
    with path.open(encoding='utf-8-sig',newline='') as stream:
        reader=csv.reader(stream,strict=True)
        if next(reader,None)!=HEADER:
            raise ValueError('Use the pipeline example headers and column order')
        for row in reader:
            if len(row)!=6 or reported or len(stages)>6:
                raise ValueError('Check stage rows and place any Total last')
            name,count,*amounts=map(landscape._clean,row)
            if not name or not re.fullmatch('[0-9]{1,7}',count):
                raise ValueError('Each stage needs a label and whole count')
            vals=[int(count),*map(_amount,amounts)]
            if vals[1]>vals[2] or vals[3]>vals[4] or (not vals[0] and any(vals[1:])):
                raise ValueError('Check weighted amounts, gross amounts and empty stages')
            if name.casefold()=='total':
                reported=vals
            else:
                stages.append((name,vals))
    if not 3<=len(stages)<=6 or len({n.casefold() for n,_ in stages})!=len(stages):
        raise ValueError('Use three to six distinct stages in process order')
    sums=[sum(v) for v in zip(*(r for _,r in stages))]
    total=reported or sums
    notes=[]
    for i,(actual,stated) in enumerate(zip(sums,total)):
        if actual!=stated:
            if i==0:
                raise ValueError('The stage counts do not reconcile')
            bounds=[r[i] for _,r in stages]+[stated]
            tolerance=sum(D(1).scaleb(v.as_tuple().exponent) for v in bounds)/2
            if abs(actual-stated)>tolerance:
                raise ValueError('Reported totals differ beyond displayed rounding')
            notes.append(f'{HEADER[i+1].replace("_"," ")} sums to {actual} versus {stated} reported')
    return stages,total,notes


def _step(s,x,y,w,h,trim,color):
    points=[(w,0),(w-trim,h),(trim,h)]
    segments=''.join(f'<a:lnTo><a:pt x="{round(a*P)}" y="{round(b*P)}"/></a:lnTo>' for a,b in points)
    s.add(f'<p:sp><p:nvSpPr><p:cNvPr id="{s._id()}" name="Stage"/><p:cNvSpPr/><p:nvPr/></p:nvSpPr>'
          f'<p:spPr>{ppt._xfrm(x*P,y*P,w*P,h*P)}<a:custGeom><a:avLst/><a:gdLst/><a:ahLst/><a:cxnLst/>'
          f'<a:rect l="l" t="t" r="r" b="b"/><a:pathLst><a:path w="{round(w*P)}" h="{round(h*P)}">'
          f'<a:moveTo><a:pt x="0" y="0"/></a:moveTo>{segments}<a:close/></a:path></a:pathLst></a:custGeom>'
          f'{ppt._fill(color)}{ppt._ln()}</p:spPr></p:sp>')


def _scenario(rows,goal,stage):
    split=next((i for i,(name,_) in enumerate(rows) if name.casefold()==stage.strip().casefold()),None)
    if not split:
        raise ValueError('Select a stage after the first using its CSV name')
    late=sum(v[4] for _,v in rows[split:])
    needed=goal-late
    early=sum(v[4] for _,v in rows[:split])
    baseline=sum(v[3] for _,v in rows[:split])
    lead=f'Assume full conversion from {rows[split][0]} onward ({late} gross). '
    if needed<=0:
        return lead+'Later stages alone cover the target.'
    if needed>early:
        return lead+f'Even full conversion leaves {needed-early} uncovered using stage rows.'
    return lead+f'Earlier stages must supply {needed} of {early} gross ({needed/early:.0%}) versus {baseline} weighted.'


def build(path,out,title,period,units,source,target,note='',full_from=None):
    goal=_amount(target)
    if not goal or not all(landscape._clean(v) for v in [title,period,units,source]) or out.suffix.lower()!='.pptx':
        raise ValueError('Provide a positive target, period, units, title, source and a new .pptx destination')
    rows,total,notes=read(path)
    weighted,gross=total[3:]
    gap=goal-weighted
    s=ppt._Slide()

    def text(x,y,w,h,v,size=12,color=INK,bold=False,align='l',name='Label'):
        landscape._label(s,name,str(v),x,y,w,h,size,min(9,size),color,align,bold)

    def box(x,y,w,h,fill):
        if w>0:
            ppt.shape(s,'Band',x*P,y*P,w*P,h*P,fill=fill)

    def line(x,y,w):
        ppt.line(s,'Rule',x*P,y*P,(x+w)*P,y*P,'9AAEBC',.7)

    text(36,15,888,38,title,24,name='Title')
    line(36,58,888)
    text(36,62,408,26,f'{period} revenue   /   {units}',13,INK,True)
    text(448,62,476,26,f'Gross revenue {gross}   /   Target {goal}',12,INK,True,'r')
    scale=888/float(max(goal,gross))
    a,b,g=[float(v)*scale for v in (weighted,goal,gross)]
    box(36,93,g,23,'E8EEF3')
    box(36,93,a,23,TEAL)
    if gap>0:
        box(36+a,93,min(g,b)-a,23,'F5D7C1')
        if g<b:
            box(36+g,93,b-g,23,'F0F0F0')
    if min(a,b)>170:
        text(46,93,min(a,b)-20,23,f'{weighted} weighted',11,'FFFFFF')
    if min(g,b)-a>155:
        text(36+a,93,min(g,b)-a,23,f'{gap} gap',11,RUST,False,'ctr')
    box(35+b,88,2,33,RUST)
    diff=f'{gap} gap' if gap>0 else f'{-gap} surplus' if gap<0 else 'on target'
    if min(g,b)-a>155:
        diff=f'{weighted} of {goal}'
    text(36,121,340,26,f'{weighted/goal:.0%} covered   /   {diff}',13,TEAL)
    if gross>=goal:
        msg=f'Target requires {goal/gross:.0%} of gross revenue. Current weights imply {weighted/gross:.0%}.'
    else:
        msg=f'Gross pipeline is insufficient even at full conversion. Shortfall of {goal-gross}.'
    text(380,121,544,26,msg,12,INK,False,'r')
    line(36,154,888)
    text(235,158,306,24,'Total contract value',13,INK,True,'ctr')
    text(560,158,364,24,f'{period} revenue',13,INK,True,'ctr')
    line(235,183,306)
    line(560,183,364)
    for x,w,v,align in [(36,138,'Stage','l'),(175,53,'Count','r'),(235,86,'Weighted','r'),
                        (335,200,'Gross','ctr'),(560,146,'Revenue by stage','l'),(714,93,'Weighted','r'),(817,107,'Gross','r')]:
        text(x,185,w,25,v,11,TEAL if x==714 else MUTED,True,align)
    line(36,211,888)
    height=176/len(rows)
    trim=52/len(rows)
    ceiling=max(r[4] for _,r in rows) or 1
    for i,(name,(count,tcw,tcg,rw,rg)) in enumerate(rows+[('Total',total)]):
        last=i==len(rows)
        y=212+i*height
        h=32 if last else height
        text(36,y,138,h,name,12,INK,last)
        text(175,y,53,h,count,12,INK,last,'r')
        text(235,y,86,h,tcw,12,INK,last,'r')
        if not last:
            _step(s,335+i*trim,y+2,200-2*i*trim,h-4,trim,['18344A','254961','305872','3D6883','4A7088','54738C'][i])
            box(560,y+h/2-8,float(rw/ceiling)*140,7,TEAL)
            box(560,y+h/2+1,float(rg/ceiling)*140,7,MUTED)
        text(380,y,110,h,tcg,12,INK if last else 'FFFFFF',True,'ctr')
        text(714,y,93,h,rw,12,TEAL,True,'r')
        text(817,y,107,h,rg,12,INK,last,'r')
        line(36,y+h,888)
    text(36,424,888,18,'Funnel width shows stage order only. Contract values span all periods. Revenue bars show weighted above gross. The vertical tick marks the target.',10,MUTED)
    extra=('Reported totals used. '+'. '.join(n[0].upper()+n[1:] for n in notes)+'. ' if notes else '')+landscape._clean(note)
    if full_from is not None:
        text(36,443,888,24,_scenario(rows,goal,full_from),12,INK)
    if extra:
        top=468 if full_from is not None else 445
        text(36,top,888,489-top,extra,10,MUTED)
    text(36,494,888,30,'Source   '+source,10,MUTED)
    landscape.write_slide(out,s,title,[])
