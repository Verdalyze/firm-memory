"""Matched open-reference reviews. Preserve the first pass for comparison."""
from hashlib import sha256
import json
from zipfile import ZipFile, ZIP_DEFLATED

from pypdf import PdfReader, PdfWriter
from scripts.studio_modern_review import CASES, STUDIO, ROOT, sheet

TRIALS=[
    (1,'ihs/IHS-Rich','The two revenue splits share one denominator. Equity ownership is separate. The lower interval shows the possible joint exposure from the two reported revenue shares.'),
    (3,'process/Rich','Parallel sponsor and strategic tracks converge on a single joint bid. The funnel shows stage order. Counts indicate the sizes of the groups.'),
    (0,'pipeline/Rich','The funnel shows deal stages. The bars measure annual revenue. The top scale shows how much remains to reach the target.'),
    (4,'modern/Matrix','The product matrix preserves positive, negative and collaboration status. Financing bars normalize the components shown in each row.'),
    (2,'native/Modern2','The comparison separates budget from actual margin and visually groups each dealer’s series. The annual rates exclude the interim period.'),
]


def additional_books(finished):
    extras=[
        ('Priority Technology Holdings','composition','0001213900-26-114469/ea030984401ex99-c2','Prism','packet',27,[
            'The centers include corporate allocations. Shares exclude them. Three published Payables percentages disagree with the preceding table.']),
        ('Utz Brands','milestones','0001193125-26-362085/d75151dex9916cxiii','Schedule','both',4,[
            'Ten milestone diamonds mark the proposed signing schedule. The joint venture agreement would be agreed at signing and executed at closing.',
            'The closing windows run from the assumed announcement date. These are planning ranges, subject to dependencies and regulatory review.'])]
    if finished:
        extras.extend([
            ('Golden Entertainment','geo','0001193125-25-310152/d63318dex99c3','VICI','packet',5,[
                'The original map shows coverage. The rent split is a separate measure. Twenty-two property pictures are individually placed.']),
            ('CoolCo fleet','asset-study','0001140361-25-040576/ny20057455x1_exc9','Fleet','packet',4,[
                'Each vessel symbol represents one ship. The negative share price return is distinct from the positive total shareholder return.']),
            ('CoolCo charter coverage','coverage','0001140361-25-040576/ny20057455x1_exc3','Coverage','packet',1,[
                'The firm charter period excludes optional extensions. The redacted cells remain empty. Bar endpoints indicate approximate timing.']),
            ('Guess','ownership','0001193125-25-230454/d10665dex99c2','Structure','packet',7,[
                'The matching 51% labels have different meanings. Separate the original insiders from the proposed IP purchasers.',
                'Ownership of the two IP entities is separate from operating control. The license and royalty flows run in opposite directions.']),
            ('Surgery Partners','effort','0001104659-26-134396/tm2630555d2_ex16-cxiii','Titan','packet',4,[
                'The symbols show relative diligence effort. Closure percentages refer to submitted questions.']),
            ('Accelerant','events','0001104659-26-120740/tm2628180d1_ex99-ciii','Events','packet',28,[
                'The chart preserves the price and volume paths. Dated markers establish sequence and cannot on their own explain returns.'])])
    return extras


def build(finished=False):
    folder=STUDIO/('finish' if finished else 'modern')
    pairs,edits,book=PdfWriter(),PdfWriter(),PdfWriter()
    with ZipFile(folder/'Editable studies.zip','w',ZIP_DEFLATED) as archive:
        for i,filename,note in TRIALS:
            name,sub,page,source,before,_=CASES[i]
            record=json.loads((STUDIO/sub/'packet.json').read_text())['pages'][page-1]
            image=ROOT/'corpus/edgar'/source/record['image']
            if record['number']!=page or sha256(image.read_bytes()).hexdigest()!=record['sha256']:
                raise ValueError(name)
            after=folder/(name+'.pdf') if finished else STUDIO/(filename+'.pdf')
            pairs.add_page(sheet(name,'Filed exhibit   /   Image '+str(page),'Revised exhibit',image,after,note))
            edits.add_page(sheet(name,'Earlier design','Revised exhibit',STUDIO/(before+'.pdf'),after,note))
            book.append(after,outline_item=name)
            archive.write(after.with_suffix('.pptx'),name+'.pptx')
        extras=additional_books(finished)
        for name,sub,source,base,packet,start,notes in extras:
            directory=STUDIO/sub
            records=json.loads((directory/(packet+'.json')).read_text())['pages']
            after=directory/(base+'.pdf')
            assert len(PdfReader(after).pages)==len(notes)
            for k,caption in enumerate(notes):
                record=records[start+k-1]
                image=ROOT/'corpus/edgar'/source/record['image']
                if record['number']!=start+k or sha256(image.read_bytes()).hexdigest()!=record['sha256']:
                    raise ValueError(name)
                pairs.add_page(sheet(name,'Filed exhibit   /   Image '+str(start+k),'Reconstruction',image,after,caption,k))
            book.append(after,outline_item=name)
            archive.write(after.with_suffix('.pptx'),name+'.pptx')
    for pdf,name in [(pairs,'Revised against originals'),(edits,'Before and after'),(book,'Revised exhibits')]:
        dest=folder/(name+'.pdf')
        pdf.write(dest)
        assert len(PdfReader(dest).pages)==(len(TRIALS) if pdf is edits else len(TRIALS)+sum(len(e[-1]) for e in extras))
        print(dest)


if __name__=='__main__':
    import sys
    build('--finished' in sys.argv)
