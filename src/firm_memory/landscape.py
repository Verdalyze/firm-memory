"""Local, provider-independent counterparty exhibits from a reviewed CSV and optional marks."""
import csv
from io import BytesIO
import os
import re
import struct
from xml.sax.saxutils import quoteattr

from . import house_ink, marks, render_pptx as ppt

PT = ppt.PT
RESERVED = {'name', 'group', 'source', 'asset_id'}


def _clean(value):
    if isinstance(value, str):
        value = value.replace('\u00a0', ' ').replace('\u202f', ' ')
    if not isinstance(value, str) or any(not c.isprintable() for c in value):
        raise ValueError('Expected a single line of plain text in each field')
    return value.strip()


def _delimiter(handle):
    # Use the schema instead of guessing from decimal commas in the data.
    matches = []
    for sep in (',', ';'):
        handle.seek(0)
        try:
            headers = next(csv.reader(handle, delimiter=sep, strict=True), [])
        except csv.Error:
            continue
        if {'name', 'group', 'source'} <= set(headers):
            matches.append(sep)
    if len(matches) != 1:
        raise ValueError('Use comma or semicolon CSV with name, group and source headers')
    handle.seek(0)
    return matches[0]


def _numeric(value):
    # Normalize only the alignment probe. Keep the original units and punctuation in the cell.
    probe = re.sub(r'(?<=\d) (?=\d{3}(?:\D|$))', '', value)
    return value == '-' or ppt._is_num(probe.rstrip('€£$').strip())


def _read(path):
    with path.open(encoding='utf-8-sig', newline='') as handle:
        reader = csv.DictReader(handle, delimiter=_delimiter(handle), strict=True)
        headers = reader.fieldnames or []
        if (not {'name','group','source'} <= set(headers) or len(set(headers)) != len(headers)
                or any(not _clean(h) or h.strip()!=h for h in headers)):
            raise ValueError('Use unique CSV headers including name, group and source')
        fields = [h for h in headers if h not in RESERVED]
        if not 1 <= len(fields) <= 8:
            raise ValueError('Provide one to eight comparison columns')
        seen, rows, others = set(), [], []
        for raw in reader:
            if None in raw:
                raise ValueError('Extra CSV field')
            row = {k:_clean(v) for k,v in raw.items()}
            key = row['name'].casefold()
            if not key or key in seen or not row['source'] or not row['group']:
                raise ValueError('Each company needs a unique name, group and source')
            seen.add(key)
            if row['group'] == 'Other' and not any(row[f] for f in fields):
                others.append(row)
            else:
                rows.append(row)
            if len(rows)>12 or len(others)>10:
                raise ValueError('Split the list into exhibits of up to 12 detailed and 10 other companies')
    if not rows:
        raise ValueError('Provide at least one detailed company')
    return fields, rows, others


def _label(slide, label, value, x, y, w, h, size, minimum, color, align='l', bold=False):
    pt, lines = ppt.fit(value, w*PT, h*PT, size, minimum, bold)
    ppt.text(slide, label, x*PT, y*PT, w*PT, h*PT, lines, pt, color, bold, align, 'ctr', title=label=='Title')


def _company(slide, pictures, logos, row, x, y, w, h, *, max_height=23):
    if not logos or not row.get('asset_id'):
        _label(slide, 'Company', row['name'], x,y,w,h,11,7,'192F45','ctr',True)
        return x+w
    data = marks.resolve(logos, row['asset_id'])
    width, height = struct.unpack('>II',data[16:24])
    scale = min((w-6)/width, min(max_height,h-6)/height)
    dx, dy = width*scale, height*scale
    pos = ppt._xfrm((x+(w-dx)/2)*PT,(y+(h-dy)/2)*PT,dx*PT,dy*PT)
    pictures.append(data)
    slide.add(f'<p:pic><p:nvPicPr><p:cNvPr id="{slide._id()}" name={quoteattr(row["name"])}/>'
              '<p:cNvPicPr><a:picLocks noChangeAspect="1"/></p:cNvPicPr><p:nvPr/></p:nvPicPr>'
              f'<p:blipFill><a:blip r:embed="rId{1+len(pictures)}"/><a:stretch><a:fillRect/>'
              f'</a:stretch></p:blipFill><p:spPr>{pos}<a:prstGeom prst="rect"><a:avLst/>'
              '</a:prstGeom></p:spPr></p:pic>')
    return x+(w+dx)/2


def _draw(fields, rows, others, title, note, logos, ink, size):
    slide, pictures = ppt._Slide(), []
    _label(slide,'Title',title,46,22,868,34,size or 24,size or 17,ink)
    ppt.line(slide,'Title rule',46*PT,60*PT,914*PT,60*PT,ink,1.2)
    # Keep a separate image rail so the editable table never sits underneath a logo.
    row_h = min(61,(397-(44 if others else 0))/len(rows))
    top = 98
    _label(slide,'Company heading','Company',107,62,105,34,11,9,ink,'ctr',True)
    weights = [max(8,min(40,max(len(r[f]) for r in rows)),len(f)*.8) for f in fields]
    widths = [696*PT*w/sum(weights) for w in weights]
    trs = []
    for i,row in enumerate([None]+rows):
        head = i==0
        rh = 36 if head else row_h
        end = head or i==len(rows) or rows[i]['group']!=row['group']
        cells = []
        for f,width in zip(fields,widths):
            value = f if head else row[f]
            pt,lines = ppt.fit(value, width-2*ppt.CELL_MX, rh*PT-2*ppt.CELL_MY,
                               11 if head else 11.5, 8, head)
            align = 'r' if all(_numeric(r[f]) for r in rows) else 'ctr'
            cells.append(dict(paras=[ppt._p([ppt._run(t,pt,ink if head else '202830',head)],align,pt)
                                     for t in lines],bottom=(ink,1) if end else ('C9D2D6',.5)))
        trs.append(dict(h=rh*PT,cells=cells))
        y = top+(i-1)*row_h
        if not head:
            _company(slide,pictures,logos,row,107,y,105,row_h)
            if i==1 or rows[i-2]['group']!=row['group']:
                run = next((j for j,r in enumerate(rows[i:]) if r['group']!=row['group']),len(rows)-i)+1
                _label(slide,'Group',row['group'],46,y,58,run*row_h,10,8,ink,'ctr',True)
        edge = (top+i*row_h)*PT
        ppt.line(slide,'Row divider',(46 if end else 107)*PT,edge,218*PT,edge,ink if end else 'C9D2D6',1 if end else .5)
    ppt.table(slide,'Comparison',218*PT,62*PT,widths,trs)
    if others:
        y=top+row_h*len(rows)
        _label(slide,'Other companies','Other',46,y,58,42,10,8,ink,'ctr',True)
        w=800/len(others)
        for j,row in enumerate(others):
            _company(slide,pictures,logos,row,109+j*w,y,w,42)
    source = ', '.join(dict.fromkeys(r['source'] for r in rows+others))
    _label(slide,'Source',('Source  '+source+'   '+note).strip(),46,499,868,32,8.5,7,'455461')
    return slide,pictures


def build(source, out, title, note='', logos=None, style_from=None, title_size_from=None):
    if out.suffix.lower()!='.pptx' or not _clean(title):
        raise ValueError('Provide a title and a new .pptx destination')
    try:
        fields, rows, others = _read(source)
    except csv.Error:
        raise ValueError('Invalid CSV') from None
    ink = house_ink.primary(style_from) if style_from else '173B61'
    size = house_ink.title_size(title_size_from, ppt.W, ppt.H) if title_size_from else None
    if size is not None:
        try:
            if size < 17:
                raise ValueError
            ppt.fit(title, 868*PT, 34*PT, size, size)
        except ValueError:
            raise ValueError('Calibrated title must be at least 17 pt and fit the heading area. Shorten the title or omit --title-size-from.') from None
    # Require 4.5:1 contrast against the white canvas for the small headers.
    channels = [c/255 for c in bytes.fromhex(ink)]
    linear = [c/12.92 if c<=.04045 else ((c+.055)/1.055)**2.4 for c in channels]
    if 1.05/(sum(a*b for a,b in zip(linear,(.2126,.7152,.0722)))+.05)<4.5:
        raise ValueError('The selected heading color is too light on white')
    try:
        slide,pictures=_draw(fields,rows,others,title,_clean(note),logos,ink,size)
    except ValueError:
        raise ValueError('Check the logo identifiers and PNGs, or shorten text that does not fit') from None
    write_slide(out,slide,title,pictures)


def write_slide(out,slide,title,pictures):
    data = BytesIO()
    ppt.write_package([ppt.slide_xml(slide)],{'company':title},ppt.H,data,[pictures])
    with os.fdopen(os.open(out,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600),'wb') as dest:
        dest.write(data.getbuffer())
