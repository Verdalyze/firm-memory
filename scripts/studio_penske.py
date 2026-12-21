"""Attach a peer spread calculation to the original two-chart layout."""
import json
from statistics import median
import os
import subprocess

from pptx import Presentation
from pypdf import PdfWriter

from scripts.native_trends import STUDIO, label
from scripts.studio_finish import assets, replace
from scripts.studio_modern_review import sheet, CASES, ROOT
from scripts.studio_recovery import study

OUT = STUDIO/'spread'


def premiums(values):
    if len(values) != 24:
        raise ValueError('Expected six dealers with four observations each')
    return [int(values[i] - median(values[i+4::4])) for i in range(4)]


def build():
    OUT.mkdir(exist_ok=True)
    source = STUDIO/'native/Penske.pptx'
    deck = Presentation(source)
    slide = deck.slides[0]
    marks = assets()
    charts = [obj.chart for obj in slide.shapes if obj.has_chart]
    amounts = charts[1].series[0].values
    start, _, end, interim = premiums(amounts)
    if (start, end, interim) != (1410, 1755, 1704):
        raise ValueError('Check order and chart values against the filing')
    for obj in slide.shapes:
        if obj.shape_type==13:
            if not replace(slide,obj,marks[obj.name]):
                raise ValueError(obj.name)
    label(slide,(349,436,650,34),
          f'PAG premium over five-peer median: ${start:,} in 2023, ${end:,} in 2025 and ${interim:,} in H1 2026',
          14,'FFFFFF',bold=False,center=True)
    label(slide,(46,797,943,15),
          'Premium is the difference in gross profit per new vehicle. The peer median excludes PAG. Annual growth excludes the interim period.',
          10,bold=False)
    dest = OUT/'Penske.pptx'
    deck.save(dest)
    subprocess.run(['soffice',f'-env:UserInstallation=file:///tmp/fm-premium-{os.getpid()}',
                    '--headless','--convert-to','pdf','--outdir',OUT,dest],check=True)
    after = dest.with_suffix('.pdf')
    _, sub, page, src, *_ = CASES[2]
    record = json.loads((STUDIO/sub/'packet.json').read_text())['pages'][page-1]
    original = ROOT/'corpus/edgar'/src/record['image']
    review = PdfWriter()
    for name, path in [('Filed exhibit',original), ('Earlier editorial version',STUDIO/'finish/Penske Automotive.pdf')]:
        review.add_page(sheet('Penske Automotive',name,'Revised exhibit',path,after,
            'The premium widened by $345 per vehicle between 2023 and 2025 even as gross profit per vehicle declined. The peer comparison excludes Penske.'))
    review.write(OUT/'Comparison.pdf')
    study({('Penske Automotive',10):after}, OUT/'recovery.json')


if __name__=='__main__':
    build()
