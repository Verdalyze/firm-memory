"""Offline diagnostic. Only reads repository demo fixtures and synthetic parser probes."""
from collections import Counter
from datetime import date
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET
from zipfile import ZipFile

from firm_memory import anonymise, demo, excel, grade, office, standard, versions

OUT = Path(__file__).resolve().parents[1] / 'corpus/research/masking/excel'
SAFE = {'0.0': 'decimal_1', '0.0"x"': 'multiple_1', '0.0%': 'percent_1'}


def profile(slides, labels=SAFE):
    return Counter(labels.get(code, 'other') for s in slides for code in s['formats'].values())


class Probe(office._Zip):
    """Inject isolated synthetic controls into parsed demo parts without rewriting the workbook."""

    def xml(self, name):
        root = super().xml(name)
        x = excel.XN
        if name == 'xl/workbook.xml':
            sheet = root.find(f'.//{x}sheet')
            sheet.set('state', 'veryHidden')
            sheet.set('name', 'zirconsheet')
            ET.SubElement(ET.SubElement(root, x+'definedNames'), x+'definedName',
                          name='zirconalias').text = 'zirconsheet!$B$2'
        elif name == 'xl/worksheets/sheet1.xml':
            cols = ET.Element(x+'cols')
            root.insert(0, cols)
            ET.SubElement(cols, x+'col', min='3', max='3', hidden='1')
            data = root.find(x+'sheetData')
            row = ET.SubElement(data, x+'row', r='5', hidden='1')
            ET.SubElement(ET.SubElement(row, x+'c', r='A5', t='str'), x+'v').text = 'zirconrow'
            row = ET.SubElement(data, x+'row', r='6')
            cell = ET.SubElement(row, x+'c', r='A6', t='str')
            ET.SubElement(cell, x+'f').text = 'LOWER("ZIRCONCACHE")'
            ET.SubElement(cell, x+'v').text = 'zirconcache'
            ET.SubElement(ET.SubElement(row, x+'c', r='C6', t='str'), x+'v').text = 'zirconcol'
        elif name == 'xl/styles.xml':
            root.find(f'.//{x}numFmt').set('formatCode', '0.0"zirconunit"')
        elif name.startswith('xl/threadedComments/'):
            root.find(f'.//{excel.TC}text').text = 'Confirm zirconthread for Orchidstone.'
        return root


def inspect_probe(path):
    with ZipFile(path) as package:
        slides, comments = excel.read(Probe(package), str(path))
    markers = ['zirconsheet', 'zirconrow', 'zirconcol', 'zirconcache', 'ZIRCONCACHE',
               'zirconunit', 'zirconalias', 'zirconthread', 'Orchidstone']
    spans = []

    def mask(text):
        safe, changes = anonymise.anonymise(text, ['Orchidstone'], list(demo.ROLES), salt='synthetic')
        spans.extend(changes)
        return safe

    prompt = standard.model_prompt([], [], [mask(c['text']) for c in comments])
    flags = anonymise.leak_check(prompt, ['Orchidstone'], list(demo.ROLES),
                                 {s['hash'] for s in spans if s['hash']}, 'synthetic')
    fields = [v for s in slides for v in (s['text'], *s['formats'].values())]
    fields += [c['text'] for c in comments]
    views = {'local': repr((slides, comments)), 'text_mask': ' '.join(map(mask, fields)),
             'prompt': prompt, 'profile': json.dumps(profile(slides))}
    return {'retained': {k: [m for m in markers if m in v] for k, v in views.items()},
            'prompt_flags': flags, 'formats': profile(slides)}


def run():
    edits, comments, paths, finals = [], [], {}, {}
    raw, masked, adapted = Counter(), Counter(), Counter()
    aliases = {anonymise.anonymise(fmt, [], [])[0]: name for fmt, name in SAFE.items()}
    if len(aliases) != len(SAFE):
        raise ValueError('Masked style labels are ambiguous')
    with TemporaryDirectory() as d:
        for i, (matter, partner, associate, month, facts) in enumerate(demo.MATTERS):
            pair = []
            for v in (1, 2):
                path = Path(d) / f'model{i} v{v}.xlsx'
                demo._model(path, facts, partner, associate, month, v)
                if i == 0 and v == 1:
                    probe = inspect_probe(path)
                book = office.read_office(path)
                paths[str(path)] = book
                pair.append(book)
                raw.update(profile(book['slides']))
                redacted = [{'formats': {ref: anonymise.anonymise(fmt, [], [])[0]
                                         for ref, fmt in s['formats'].items()}} for s in book['slides']]
                masked.update(profile(redacted))
                adapted.update(profile(redacted, aliases))
            key = versions.deliverable_key(path.name)
            finals[matter, key] = pair[-1]
            edits.extend(versions.edits_for(matter, pair))
            comments.extend(dict(c, matter=matter, deliverable=key) for c in pair[0]['comments'])
    graded = grade.grade_edits(edits, paths, finals, demo.ROLES, date(2026, 12, 22))
    rules = standard.rules_from(graded, comments)
    exemplars = standard.exemplars_for(rules, graded, lambda t: anonymise.anonymise(t, [], [])[0])
    return {'versions': len(paths), 'format_edits': sum(e['kind'] == 'format' for e in graded),
            'rules': [r['pattern'] for r in rules], 'exemplars': len(exemplars),
            'typed_local': raw, 'text_mask_then_typed': masked, 'masked_aliases': adapted, 'probe': probe}


if __name__ == '__main__':
    result = run()
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'study.json').write_text(json.dumps(result, indent=2)+'\n')
