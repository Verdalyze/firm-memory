"""Reusable native PowerPoint doughnut with compact or externally routed annotations."""
from math import cos, radians, sin


def text(slide,x,y,w,h,value,size,color='142E43',bold=True):
    from native_trends import label
    s = label(slide,(x-w/2,y-h/2,w,h),value,size,color,bold,center=True)
    for p in s.text_frame.paragraphs:
        p.font.name = 'Liberation Sans'
    return s


def rule(slide,x,y,u,v,color='8193A1',width=1):
    from pptx.enum.shapes import MSO_CONNECTOR
    from native_trends import px, rgb
    line = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT,*map(px,(x,y,u,v)))
    line._element.xpath('./p:style/a:effectRef')[0].set('idx','0')
    line.line.color.rgb = rgb(color)
    line.line.width = px(width)


def layout(shares, radius, angle=0):
    """Spread labels in wedge order on two outside rails while preserving the anchors."""
    if not 2 <= len(shares) <= 12 or min(shares) < 1 or not 99 <= sum(shares) <= 101:
        raise ValueError('Expected two to twelve positive displayed shares totaling about 100%')
    sides = {-1:[], 1:[]}
    total = 0
    for i,v in enumerate(shares):
        theta = radians(angle+360*(total+v/2)/sum(shares))
        x,y = radius*sin(theta),-radius*cos(theta)
        sides[1 if x>=0 else -1].append((i,x,y))
        total += v
    placed = []
    for side in sides.values():
        side.sort(key=lambda p:p[2])
        # Center the stack on its anchors when successive labels are too close.
        start = round(sum(y for _,_,y in side)/max(1,len(side))-16*(len(side)-1))
        last = max(-222,start-32) if len(side)>1 and side[-1][2]-side[0][2] < 32*(len(side)-1) else -222
        for j,(i,x,y) in enumerate(side):
            ceiling = 190-32*(len(side)-j-1)
            last = min(ceiling,max(round(y),last+32))
            placed.append((i,x,y,last))
    return placed


def orientation(shares):
    # Near noon adjacent one-percent wedges can have almost identical leader heights.
    def clearance(angle):
        anchors = layout(shares,150,angle)
        return min((b[2]-a[2] for a,b in zip(anchors,anchors[1:]) if a[1]*b[1]>0),default=300)
    return max(range(180),key=clearance)


def panel(slide,cx,cy,names,shares,colors,heading,center,*,compact=False,logos=None):
    """Use a 230×190 cell for compact mode or 836×420 for full panels.

    Compact cells support three categories and one narrow final wedge near noon.
    Supply approved image paths and pixel sizes keyed by category for outside rails.
    """
    if len(names)!=len(shares) or len(names)>len(colors) or len(set(names))!=len(names):
        raise ValueError('Each share needs a distinct category and assigned color')
    if compact and (len(shares)!=3 or min(shares[:2])<12):
        raise ValueError('Use external rails when multiple labels need routing')
    radius = 84 if compact else 150
    angle = 0 if compact else orientation(shares)
    anchors = layout(shares,radius,angle)
    # Compensate for plot padding observed on LibreOffice 26.8.1.
    span = radius*2.2
    from pptx.chart.data import CategoryChartData
    from pptx.enum.chart import XL_CHART_TYPE
    from native_trends import paint, px, rgb

    data = CategoryChartData()
    data.categories = names
    data.add_series(heading,[v/100 for v in shares],'0%')
    shape = slide.shapes.add_chart(XL_CHART_TYPE.DOUGHNUT,*map(px,(cx-span/2,cy-span/2,span,span)),data)
    chart = shape.chart
    chart.has_title = chart.has_legend = False
    chart._chartSpace.xpath('//c:holeSize')[0].set('val','50')
    chart._chartSpace.xpath('//c:firstSliceAng')[0].set('val',str(angle))
    for i,point in enumerate(chart.series[0].points):
        paint(point.format.fill,colors[i])
        point.format.line.width = px(1.4)
        point.format.line.color.rgb = rgb('FFFFFF')
    text(slide,cx,cy,76 if compact else 128,35,center,17 if compact else 22)
    for i,x,y,target in anchors:
        pct = f'{shares[i]}%'
        if compact:
            if shares[i]<10:
                rule(slide,cx+x,cy+y*.95,cx-49,cy-85,colors[i],1.4)
                text(slide,cx-69,cy-85,37,18,pct,14,'164D72')
            else:
                text(slide,cx+.745*x,cy+.745*y,39,21,pct,14,'FFFFFF')
            continue
        sign = 1 if x>=0 else -1
        edge = cx + sign*(radius+8)
        end = edge + sign*65
        rule(slide,cx+x,cy+y,edge,cy+y)
        rule(slide,edge,cy+y,end,cy+target)
        left = end+8 if sign>0 else end-175
        if logos and names[i] in logos:
            path,w,h = logos[names[i]]
            scale = min(106/w,25/h,1.1)
            pic = slide.shapes.add_picture(str(path),*map(px,(left+56-w*scale/2,cy+target-h*scale/2,w*scale,h*scale)))
            pic.name = names[i]
            pic._element.nvPicPr.cNvPr.set('descr',names[i])
        else:
            if len(names[i])>14:
                raise ValueError('Shorten label or use an approved mark')
            text(slide,left+56,cy+target,111,26,names[i],14,bold=False)
        text(slide,left+142,cy+target,46,26,pct,17)
    return shape
