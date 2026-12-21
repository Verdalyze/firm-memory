"""Check the rendered projection workbook against the printed operating and cash-flow pages."""
from io import BytesIO
from zipfile import ZipFile

import openpyxl

from scripts.operating import out


def run():
    values = {}
    with ZipFile(out/'final/Plan.pptx') as deck:
        for f in deck.namelist():
            if not f.endswith('.xlsx'):
                continue
            ws=openpyxl.load_workbook(BytesIO(deck.read(f)), data_only=True).active
            for i in range(2,ws.max_column+1,2):
                assert [ws.cell(j,i-1).value for j in range(2,7)] == [f'’{k}E' for k in range(26,31)]
                values[ws.cell(1,i).value] = [ws.cell(j,i).value for j in range(2,7)]
    assert len(values)==7
    # Pages 4 and 5 carry different 2025 vintages. Page 6 net additions exclude M&A.
    end=[584,629,677,729,783]
    opening=[544]+end[:-1]
    annual=[40,45,48,52,54]
    revenue=[1124,1221,1337,1472,1620]
    earnings=[364,403,448,506,572]
    for i in range(5):
        assert end[i]-opening[i]==annual[i]
        assert values['Sites before current acquisitions'][i]+values['Acquisitions'][i]==end[i]
        assert values['Base revenue'][i]+values['Greenfield revenue'][i]+values['M&A revenue'][i]-revenue[i]==int(i==2)
        assert values['EBITDA excluding M&A'][i]+values['M&A EBITDA'][i]-earnings[i]==-int(i==4)
        if i<2:
            assert annual[i]-values['Acquisitions'][i]==[30,35][i]
            assert revenue[i]-values['M&A revenue'][i]==[1115,1199][i]
            assert earnings[i]-values['M&A EBITDA'][i]==[360,394][i]

    for metric in [revenue, earnings]:
        for early,late in [(0,0),(.5,.5),(1,1),(0,1),(1,0)]:
            start=metric[0]/(end[0]-early*annual[0])
            finish=metric[-1]/(end[-1]-late*annual[-1])
            print(f'Opening-year share lost in 2026E / 2030E {early:.0%} / {late:.0%}, {start:.3f} to {finish:.3f}, CAGR {(finish/start)**.25-1:.2%}')
    # Hold the target economics fixed. This isolates the denominator change only.
    for sites in [584,588]:
        print(f'2026E at {sites} ending sites: {1124/sites:.3f} revenue, {364/sites:.3f} EBITDA per site ($m)')


if __name__=='__main__':
    run()
