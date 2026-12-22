"""Inventory native visual structures before human comparison with the bank page."""
from collections import Counter
import re
import zlib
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
        run,pitch=1,0
        for (left,top,width,height),(length,prior_pitch) in runs.items():
            if width<=w or abs(center-left-width/2)>width*.03:
                continue
            distance=y+h/2-top-height/2
            adjacent=height*.8<=y-top<=height*1.6
            # Shrinking segments on fixed-height rows leave larger gaps near the tip.
            continuation=(length>=3 and h<height and height*1.6<y-top<=height*1.9
                          and abs(distance-prior_pitch)<=prior_pitch*.02)
            if (adjacent or continuation) and length+1>run:
                run,pitch=length+1,distance
        runs[x,y,w,h]=run,pitch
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
    # Coordinates in different PowerPoint groups have independent origins.
    containers={shape:group for group in slide.iter(P+"grpSp") for shape in group.findall(P+"sp")}
    boxes={}
    for shape in slide.iter(P+"sp"):
        geometry=shape.find(f"{P}spPr/{A}prstGeom")
        if geometry is not None and geometry.get("prst")=="diamond":
            counts["diamonds"]+=1
        if any(taper(p) for p in shape.findall(f"{P}spPr/{A}custGeom/{A}pathLst/{A}path")):
            g=_geom(shape)
            boxes.setdefault(containers.get(shape),[]).append((g['x'],g['y'],g['w'],g['h']))
    size=max(map(stages,boxes.values()),default=0)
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


def _mark_size(package, rels, picture):
    blip=picture.find(f"{P}blipFill/{A}blip")
    frame=picture.find(f"{P}spPr/{A}xfrm")
    fill=picture.find(f"{P}blipFill/{A}stretch/{A}fillRect")
    if (blip is None or frame is None or frame.get("rot","0")!="0"
            or picture.find(f"{P}blipFill/{A}srcRect") is not None
            or fill is None or fill.attrib or R+"link" in blip.attrib):
        raise ValueError
    kind,target=rels[blip.get(R+"embed")]
    if kind!="image" or not re.fullmatch(r"ppt/media/(?:mark|image)[0-9]+(?:_[0-9]+)?\.png",target):
        raise ValueError
    # Read only the PNG signature and IHDR, without decoding image data.
    with package.z.open(target) as stream:
        head=stream.read(33)
    if (len(head)!=33 or not head.startswith(b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR')
            or zlib.crc32(head[12:29])!=int.from_bytes(head[29:33],'big')):
        raise ValueError
    w,h=int.from_bytes(head[16:20],'big'),int.from_bytes(head[20:24],'big')
    extent=frame.find(A+"ext")
    width=int(extent.attrib["cx"]) if extent is not None else 0
    if width<=0 or not (1<=w<=4096 and 1<=h<=4096):
        raise ValueError
    return w,h,width


def mark_resolution(path, width_px=1920):
    """Estimate horizontal upscaling for unedited landscape PNGs. No text or filenames."""
    if type(width_px) is not int or not 1<=width_px<=65536:
        raise ValueError("Expected a positive slide width up to 65536 pixels")
    results=[]
    try:
        with ZipFile(path) as src:
            package=_Zip(src)
            pres="ppt/presentation.xml"
            root=package.xml(pres)
            size=root.find(P+"sldSz")
            width=int(size.attrib["cx"]) if size is not None else 0
            pages=root.findall(f"{P}sldIdLst/{P}sldId")
            if width<=0 or not pages:
                raise ValueError
            links=package.rels(pres)
            for number,page in enumerate(pages,1):
                kind,part=links[page.attrib[R+"id"]]
                if kind!="slide":
                    raise ValueError
                slide=package.xml(part)
                rels=package.rels(part)
                if slide.find(f".//{P}grpSp//{P}pic") is not None:
                    raise ValueError
                for i,picture in enumerate(slide.iter(P+"pic"),1):
                    w,h,span=_mark_size(package,rels,picture)
                    pixels=(span*width_px+width-1)//width
                    results.append(dict(slide=number,picture=i,native_width=w,native_height=h,
                                        display_width=pixels,upscaled=pixels>w))
    except (OSError,BadZipFile,ParseError,KeyError,TypeError,ValueError,RuntimeError,EOFError,zlib.error):
        raise ValueError("Cannot inspect the local presentation") from None
    return results
