"""Paired local style diagnostic on a fixed set of public-deal reconstructions."""
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from zipfile import ZipFile
from xml.etree import ElementTree as ET
from lxml import etree
from firm_memory.office import A, read_office
from firm_memory.anonymise import anonymise

ROOT = Path(__file__).resolve().parents[1]/'corpus/research'
FILES = [ROOT/'studio/r03/revised'/f'{n}.pptx' for n in ('Oak','Contribution','Synergies','History','Plan')]
FILES += [ROOT/'exchange'/n/'Revised.pptx' for n in ('guess','bowhead','process','business')]
FILES += [ROOT/'axis-v2'/n/'Revised.pptx' for n in ('select','golden','surgery')]
NAMES = ['Select Medical','Surgery Partners','IHS Towers','Golden Entertainment','Guess','Bowhead','AvidXchange']
FIELDS = ('font','size','bold','color')


def variant(src, dst, mask):
    changed = total = 0
    with ZipFile(src) as original, ZipFile(dst,'w') as copy:
        for part in original.namelist():
            data = original.read(part)
            if part.startswith('ppt/slides/slide') and part.endswith('.xml'):
                root = etree.fromstring(data)
                if mask:
                    for node in root.iter(A+'t'):
                        if node.text:
                            total += 1
                            new = anonymise(node.text, NAMES, [], salt='public-study')[0]
                            changed += new != node.text
                            node.text = new
                else:
                    for node in root.iter(A+'defRPr'):
                        node.getparent().remove(node)
                data = etree.tostring(root)
            copy.writestr(part,data)
    return changed,total


def profile(path):
    slides = read_office(path)['slides']
    runs = [tuple(r[k] for k in FIELDS) for s in slides for r in s['runs'] if r['text'].strip()]
    shapes = [tuple(sh[k] for k in ('kind','x','y','w','h')) for s in slides for sh in s['shapes']]
    return runs,shapes,[(s['charts'],[[len(row) for row in t] for t in s['tables']]) for s in slides]


def lines(pdf):
    xml = subprocess.check_output(['pdftotext','-bbox-layout',pdf,'-'])
    return len(ET.fromstring(xml).findall('.//{*}line'))


def study(tmp):
    rows = []
    renders = []
    for i,src in enumerate(FILES):
        control,masked = tmp/f'control{i}.pptx',tmp/f'masked{i}.pptx'
        variant(src, control, False)
        changed,total = variant(src, masked, True)
        original = profile(src)
        before = profile(control)
        rows.append(dict(case=str(src.relative_to(ROOT)), changed=changed,total=total,
                         shapes=len(original[1]),runs=len(original[0]),matched=profile(masked)==original,
                         direct=sum(all(v is not None for v in r) for r in before[0]),
                         inherited=sum(all(v is not None for v in r) for r in original[0])))
        original_copy = tmp/f'original{i}.pptx'
        original_copy.write_bytes(src.read_bytes())
        renders.extend([original_copy,masked])
    env = os.environ.copy()
    if Path('/opt/homebrew/etc/fonts/fonts.conf').exists():
        env['FONTCONFIG_FILE']='/opt/homebrew/etc/fonts/fonts.conf'
    subprocess.run(['soffice','-env:UserInstallation='+(tmp/'profile').as_uri(),'--headless',
                    '--convert-to','pdf','--outdir',tmp,*renders],check=True,env=env,stdout=subprocess.DEVNULL)
    for i,row in enumerate(rows):
        row.update(lines=lines(tmp/f'original{i}.pdf'),masked_lines=lines(tmp/f'masked{i}.pdf'))
    return rows


if __name__=='__main__':
    with TemporaryDirectory() as td:
        rows = study(Path(td))
    out = ROOT/'masking/slide-style.json'
    out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps(rows,indent=2))
    for row in rows:
        print(*row.values())
    print({k:sum(r[k] for r in rows) for k in rows[0] if k!='case'})
