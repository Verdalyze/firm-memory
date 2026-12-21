"""Exercise the live reader on changed OOXML, keeping all numeric tokens constant."""
from collections import Counter
from io import BytesIO
from itertools import combinations
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile

from firm_memory.office import A,P,R
from firm_memory.screen_check import check


def replay(source,path,columns,logos):
    assert not check(source,path,logos)
    with ZipFile(path) as z:
        files = {p:z.read(p) for p in z.namelist()}
    target = 'ppt/slides/slide1.xml'
    counts = Counter()
    for i,j in combinations(range(6),2):
        for mode in ['start','end','growth','triplet','logos','move']:
            root = ET.fromstring(files[target])
            rows = root.findall('.//'+A+'tr')[1:]
            pics = root.findall('.//'+P+'pic')
            if mode in ('logos','move'):
                tag,attr = (A+'blip',R+'embed') if mode=='logos' else (A+'off','y')
                a,b = [pics[k].find('.//'+tag) for k in [i,j]]
                a.attrib[attr],b.attrib[attr] = b.get(attr),a.get(attr)
            else:
                selected = columns if mode=='triplet' else [columns[['start','end','growth'].index(mode)]]
                for c in selected:
                    a,b = [rows[k].findall(A+'tc')[c].find('.//'+A+'t') for k in (i,j)]
                    a.text,b.text = b.text,a.text
            buf=BytesIO()
            with ZipFile(buf,'w') as z:
                for p,body in files.items():
                    z.writestr(p,ET.tostring(root) if p==target else body)
            result = check(source,buf,logos)
            if not result:
                raise ValueError((i,j,mode))
            counts[mode]+=1
    print(path,counts)


if __name__=='__main__':
    folder = Path('corpus/research/studio')
    for sub,name,cols in [('', 'Personalis',(1,2,3)),('cross','Penske-context',(0,2,4))]:
        for location in (sub,'roundtrip'):
            replay(folder/sub/(name.lower()+'.csv'),folder/location/(name+'.pptx'),cols,folder/'assets')
