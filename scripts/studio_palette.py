"""Controlled color-only replay. Preserve text, references, geometry and workbook data."""
import os
import re
import subprocess
from zipfile import ZipFile, ZIP_DEFLATED

from scripts.studio_depth_review import CASES, STUDIO, TRIALS

# Reviewed role mappings from the filed images, darkened where needed for labels.
ROLES={
    'IHS Towers': {'006F78':'1E7C98','CF7332':'C47037','233F72':'153A52','5D8871':'5B8574','1B314C':'153A52'},
    'Penske Automotive': {'00675B':'1E2748','162C38':'1E2748','485F68':'3C4A67','8ABFB2':'5982AE'},
    'AvidXchange': {'347695':'1372C4','246081':'0062AB','174A67':'004B8E','0B354D':'002750',
                    '102D38':'08284D','1D5077':'004B8E','006954':'274077','A5DCD0':'BCC8E5','AEC9DA':'83C3FB'},
    'Forian':{'006963':'285B9B','172D41':'1C2E46','445F70':'3A495D','183449':'222222','2E5369':'383838',
              '436B80':'515151','577889':'686868','F8E6D9':'E8F1FB','993E16':'204B7A'},
    'Personalis':{'172936':'171D28','EBF5F2':'F0F4F8','B64B38':'C7252F','006C64':'246C56',
                   'E4EDF8':'D9E2F1','FBEDD2':'FFF6CA','E1F0E8':'D9EEE4'},
}
OUT=STUDIO/'palette'


def transfer(name,source,dest):
    roles=ROLES[name]
    def shade(m):
        code=m[1].decode()
        return m[0].replace(m[1],roles.get(code,code).encode())
    with ZipFile(source) as original,ZipFile(dest,'w',ZIP_DEFLATED) as result:
        for part in original.namelist():
            data=original.read(part)
            if part=='ppt/slides/slide1.xml' or part.startswith('ppt/charts/chart'):
                data=re.sub(rb'<a:srgbClr val="([A-F0-9]{6})"',shade,data)
                if name=='Penske Automotive' and part=='ppt/charts/chart2.xml':
                    # Color each dealer as a group. The date order is identical in each cluster.
                    colors=iter([b'5982AE',b'648D87',b'747985',b'53508E',b'50AE8D'])
                    assert data.count(b'91A6AE')==20
                    for color in colors:
                        data=data.replace(b'91A6AE',color,4)
            result.writestr(part,data)


def build():
    OUT.mkdir(exist_ok=True)
    inputs=[]
    for i,file,_ in TRIALS:
        name=CASES[i][0]
        path=OUT/(name+'.pptx')
        transfer(name,STUDIO/(file+'.pptx'),path)
        inputs.append(path)
    subprocess.run(['soffice','-env:UserInstallation=file:///tmp/visual-colors-'+str(os.getpid()),
                    '--headless','--convert-to','pdf','--outdir',OUT,*inputs],check=True)


if __name__=='__main__':
    build()
