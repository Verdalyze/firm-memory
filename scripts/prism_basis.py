"""Compare the printed segment schedule with the corresponding ring labels and centers."""
from hashlib import sha256
from pathlib import Path
from fractions import Fraction
import json
import re

ROOT=Path(__file__).resolve().parents[1]
DATA=ROOT/'corpus/research/studio/composition'
BOOK=ROOT/'corpus/edgar/0001213900-26-114469/ea030984401ex99-c2'


def schedule(text):
    body=re.split(r'Total (?:Revenue|Gross Profit|Adj\. EBITDA) (?=\$)',text)
    if len(body)!=4:
        raise ValueError("Unexpected schedule structure")
    for section in body[1:]:
        totals=[int(x.replace(',','')) for x in re.findall(r'\$([0-9,]+)',section)[:6]]
        segments={}
        sequence=re.split(r'(Merchant Solutions|Treasury Solutions|Payables|Corporate Allocations \()',section)
        for key,values in zip(sequence[1::2],sequence[2::2],strict=True):
            if key.startswith('Corporate'):
                allocation=[-int(x) for x in re.findall(r'(\d+)\)',values)[:6]]
            else:
                amounts=list(map(int,values.split()[:6]))
                shares=re.search(r'% of Total \(excl\. Corporate Allocations\) ((?:\d+% ){6})',values)
                segments[key]=(amounts,[int(x[:-1]) for x in shares[1].split()] if shares else None)
        yield totals,segments,allocation


def feasible(amounts,k,percent):
    # Lower the selected component and raise both peers for the smallest share.
    low=Fraction(2*amounts[k]-1,2*sum(amounts)+1)
    high=Fraction(2*amounts[k]+1,2*sum(amounts)-1)
    return low<=Fraction(2*percent+1,200) and high>=Fraction(2*percent-1,200)


def run():
    pages=json.loads((DATA/'packet.json').read_text())['pages']
    for page in pages[25:27]:
        assert sha256((BOOK/page['image']).read_bytes()).hexdigest()==page['sha256']
    data=json.loads((DATA/'prism.json').read_text())
    discrepancies=[]
    checks=0
    tested=0
    for (totals,segments,allocation),row in zip(schedule(pages[25]['text']),data['rows'],strict=True):
        assert totals==row['totals']
        for i,period in enumerate(data['periods']):
            parts=[segments[name][0][i] for name in data['segments']]
            assert abs(sum(parts)+allocation[i]-totals[i])<=2
            for k,name in enumerate(data['segments']):
                share=row['mix'][i][k]
                checked=feasible(parts,k,share)
                tested+=1
                other=segments[name][1]
                if other:
                    checks+=1
                if not checked or (other and other[i]!=share):
                    discrepancies.append((row['name'].replace('\n',' '),period,name,
                                          other[i] if other else None,share,checked))
    print(checks,'paired shares,',tested,'rounded share tests')
    for error in discrepancies:
        print(error)
    return discrepancies


if __name__=='__main__':
    run()
