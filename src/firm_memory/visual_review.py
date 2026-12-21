"""Inventory native visual structures before human comparison with the bank page."""
from collections import Counter
from xml.etree.ElementTree import ParseError
from zipfile import ZipFile, BadZipFile

from .office import A, C, P, R, _Zip, _geom


def taper(path):
    try:
        points = sorted((int(p.get("y")), int(p.get("x"))) for p in path.iter(A+"pt"))
    except (ValueError,TypeError):
        return False
    if len(points)!=4:
        return False
    (y,a),(u,b),(v,c),(z,d)=points
    return y==u and v==z and y<z and a<c<d<b


def stages(boxes):
    # Require a run of centered, shrinking, vertically adjacent trapezoids.
    longest=0
    runs={}
    for x,y,w,h in sorted(boxes,key=lambda b:b[1]):
        if h<=0 or w<=h:
            continue
        center=x+w/2
        run=1
        for (left,top,width,height),length in runs.items():
            if (0<y-top<=height*1.6 and y-top>=height*.8 and width>w
                    and abs(center-left-width/2)<=width*.03):
                run=max(run, length+1)
        runs[x,y,w,h]=run
        longest=max(run,longest)
    return longest if longest>=3 else 0


def missing(actual,expected):
    return dict(Counter(expected)-Counter(actual))


def losses_at_risk(layer):
    """Cached negative points at risk during clustered bar export in LibreOffice 26.8.1.1."""
    grouping=layer.find(C+"grouping")
    if layer.tag!=C+"barChart" or grouping is None or grouping.get("val")!="clustered":
        return 0
    losses=0
    for series in layer.findall(C+"ser"):
        flag=series.find(C+"invertIfNegative")
        if flag is not None and flag.get("val") in ("false","0"):
            continue
        for v in series.findall(f"{C}val//{C}pt/{C}v"):
            try:
                losses+=int(float(v.text or "0")<0)
            except ValueError:
                continue
    return losses


def _page(package,path):
    slide=package.xml(path)
    counts=Counter()
    rels=package.rels(path)
    for ch in slide.iter(C+"chart"):
        kind,target=rels[ch.get(R+"id")]
        if kind!="chart":
            raise ValueError("Unexpected chart relationship")
        plot=package.xml(target).find(".//"+C+"plotArea")
        for layer in plot:
            if layer.tag.startswith(C) and layer.tag.endswith("Chart"):
                counts[layer.tag[len(C):]]+=1
                risk=losses_at_risk(layer)
                if risk:
                    counts["negative_points_at_risk"]+=risk
    for tag,name in [(P+"pic","pictures"),(A+"tbl","tables")]:
        total=sum(1 for _ in slide.iter(tag))
        if total:
            counts[name]=total
    boxes=[]
    for shape in slide.iter(P+"sp"):
        geometry=shape.find(f"{P}spPr/{A}prstGeom")
        if geometry is not None and geometry.get("prst")=="diamond":
            counts["diamonds"]+=1
        if any(taper(p) for p in shape.findall(f"{P}spPr/{A}custGeom/{A}pathLst/{A}path")):
            g=_geom(shape)
            boxes.append((g['x'],g['y'],g['w'],g['h']))
    size=stages(boxes)
    if size:
        counts['funnel_steps']=size
    return counts


def inspect(path):
    try:
        with ZipFile(path) as src:
            z=_Zip(src)
            pres="ppt/presentation.xml"
            rels=z.rels(pres)
            pages=z.xml(pres).findall(f"{P}sldIdLst/{P}sldId")
            return [_page(z,rels[i.get(R+"id")][1]) for i in pages]
    except (OSError,BadZipFile,ParseError,KeyError,IndexError,TypeError,ValueError,RuntimeError):
        raise ValueError("Cannot inspect the local presentation") from None
