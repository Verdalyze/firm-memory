"""Offline synthetic Word controls. The CLI's provider hook is replaced before building any prompt."""
from collections import Counter
from datetime import date
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from zipfile import ZipFile

from firm_memory import anonymise, cli, demo, ingest, office, ooxml_write, standard

OUT = Path(__file__).resolve().parents[1] / 'corpus/research/masking/word'
CLIENTS = ['lilacstone', 'redmaple']
MARKERS = {
    'client': 'lilacstone', 'split_client': 'redmaple', 'body': 'bodyreed', 'cell': 'cellreed',
    'hidden_body': 'silentreed', 'hidden_comment': 'shadedreed', 'resolved': 'reviewreed',
    'reply': 'replyreed', 'deleted': 'oldreed', 'inserted': 'newreed', 'author': 'Iris Testwick',
    'creator': 'Quinn Starwick', 'last_editor': 'Rosa Stonewick', 'initials': 'QXZ',
    'account': 'iris.testwick@example.com', 'email': 'memo@example.org', 'date': '2026-09-15',
    'amount': '879.25', 'custom_font': 'reedface', 'field_code': 'fieldreed',
}
WHEN = '2026-08-20T10:00:00Z'


def probe(path):
    """Add two hidden runs and a field code to repository-generated XML before packaging."""
    write = ooxml_write._write

    def pack(dest, parts, main):
        for part, marker in [('word/document.xml','silentreed'),('word/comments.xml','shadedreed')]:
            extra = f'<w:r><w:rPr><w:vanish/></w:rPr><w:t xml:space="preserve"> {marker}</w:t></w:r>'
            if part == 'word/document.xml':
                extra += ('<w:r><w:fldChar w:fldCharType="begin"/></w:r>'
                          '<w:r><w:instrText> DOCPROPERTY fieldreed </w:instrText></w:r>'
                          '<w:r><w:fldChar w:fldCharType="end"/></w:r>')
            parts[part] = parts[part].replace('</w:p>',extra+'</w:p>',1)
        return write(dest,parts,main)

    who = dict(author=MARKERS['author'],date=WHEN)
    rows = [
        {'style':'Heading1','runs':[dict(text='Valuation',font='Arial',size=16,bold=True,color='003366')]},
        {'runs':[dict(text='bodyreed lilacstone and red',font='Arial',size=11),
                 dict(text='maple',font='reedface',size=11,bold=True)]},
        {'del':'Review oldreed with lilacstone', 'ins':'Confirm newreed with lilacstone', **who},
        {'style':'Heading1','text':'Recommendation'}, 'Confirm assumptions.']
    comments=[dict(para=1, initials='QXZ', done=True, **who,
                   text='Confirm reviewreed with lilacstone and Iris Testwick on 2026-09-15.',
                   replies=[dict(author='Rosa Stonewick',date=WHEN,
                                 text='Check replyreed with redmaple at memo@example.org for $879.25.')])]
    props = dict(creator=MARKERS['creator'],last_modified_by=MARKERS['last_editor'],modified=WHEN)
    with patch.object(ooxml_write,'_write',pack):
        ooxml_write.make_docx(path, rows, props, comments, {4:[['Source','cellreed'],['Client','lilacstone']]})


def hits(text):
    return sorted(key for key,term in MARKERS.items() if term.casefold() in text.casefold())


def profile(books):
    """Keep only structural counts and coarse style categories. No arbitrary strings."""
    counts = Counter()
    for book in books:
        counts.update(revisions=len(book['revisions']),comments=len(book['comments']),
                      replies=sum(bool(c['reply_to']) for c in book['comments']))
        for slide in book['slides']:
            counts.update(sections=1,headings=int(bool(slide['title'])),tables=len(slide['tables']),
                          cells=sum(len(row) for table in slide['tables'] for row in table))
            for r in slide['runs']:
                counts.update(runs=1,bold=int(bool(r['bold'])),color=int(bool(r['color'])))
                if r['font']:
                    counts['arial' if r['font']=='Arial' else 'other_face'] += 1
                if r['size']:
                    counts['large' if r['size']>=14 else 'small'] += 1
    return counts


def capture(store, names_file, rules):
    prompts = []
    with (patch.object(cli,'ASK',lambda text: prompts.append(text) or 'Offline fixture.'),
          patch.object(cli,'_default_ask',side_effect=AssertionError('No provider'))):
        draft,_ = cli.standard_draft('word-study',store,names_file=names_file,model='offline-fixture')
    prompt, = prompts
    examples = cli._rows(draft.parent, 'exemplars.jsonl')
    return dict(markers=hits(prompt), local_examples=len(examples),
                local_markers=hits(json.dumps(examples)), rules_present=[r['pattern'] for r in rules
                                                                     if r['pattern'] in prompt])


def legacy_inputs(rules, edits, comments, mask):
    # Compare exactly the two legacy free-text channels. Exclude prompt boilerplate.
    examples = standard.exemplars_for(rules, edits, mask)
    fields = [x[k] for x in examples for k in ('before', 'after')]
    fields.extend(mask(c['text']) for c in comments)
    return hits('\n'.join(fields))


def masked_profile(books, mask):
    # An exploratory local view only. Free-form font names remain untrusted metadata.
    copies = []
    for book in books:
        slides = [dict(slide, title=mask(slide['title']),
                       runs=[dict(r, text=mask(r['text'])) for r in slide['runs']])
                  for slide in book['slides']]
        copies.append(dict(book, slides=slides))
    return profile(copies)


def study(root, synthetic):
    source,store = root/'memos',root/'store'
    source.mkdir(parents=True)
    if synthetic:
        for i in range(2):
            probe(source/f'control{i}.docx')
    else:
        for i,(_,partner,associate,month,facts) in enumerate(demo.MATTERS):
            for version in [1,2]:
                demo._memo(source/f'memo{i} v{version}.docx',facts,partner,associate,month,version)
    files = sorted(source.glob('*.docx'))
    books = [office.read_office(f) for f in files]
    ingest.ingest(source,'word-study',store,demo.ROLES,date(2026,12,22))
    edits,comments = [cli._rows(store,n) for n in ('edits.jsonl','comments.jsonl')]
    rules = standard.rules_from(edits,comments)
    raw = standard.exemplars_for(rules,edits,lambda t:t)
    dictionary = CLIENTS if synthetic else demo.names()
    people = cli._people(store)

    def mask(text):
        return anonymise.anonymise(text, dictionary, people, salt='fixture')[0]
    names = root/'names.txt'
    names.write_text('\n'.join(dictionary))
    result = dict(files=len(files),edits=len(edits),rules=[r['pattern'] for r in rules],
                  raw_examples=len(raw), boundary=capture(store, names, rules),
                  profile=profile(books), text_mask_profile=masked_profile(books, mask))
    if synthetic:
        with ZipFile(files[0]) as z:
            result['package'] = hits(' '.join(z.read(k).decode() for k in z.namelist()))
        book = books[0]
        fields = [s['text'] for s in book['slides']] + [c['text'] for c in book['comments']]
        fields.extend(r[k] for r in book['revisions'] for k in ['before','after'])
        result['legacy_raw'] = legacy_inputs(rules, edits, comments, lambda t: t)
        result['legacy_masked'] = legacy_inputs(rules, edits, comments, mask)
        result.update(local=hits(json.dumps(book)),accepted=hits(' '.join(s['text'] for s in book['slides'])),
                      text_mask=hits(' '.join(map(mask,fields))),
                      separate_runs=hits(''.join(mask(r['text']) for s in book['slides'] for r in s['runs'])),
                      profile_markers=hits(json.dumps(result['profile'])))
        dictionary = CLIENTS + [MARKERS[k] for k in result['legacy_masked']]
        result['legacy_oracle'] = legacy_inputs(rules, edits, comments, mask)
    return result


def run():
    with TemporaryDirectory() as folder:
        return {key:study(Path(folder)/key, key=='probe') for key in ('demo','probe')}


if __name__ == '__main__':
    result = run()
    OUT.mkdir(parents=True,exist_ok=True)
    (OUT/'study.json').write_text(json.dumps(result,indent=2)+'\n')
