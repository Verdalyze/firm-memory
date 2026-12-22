"""Offline single-slide export challenge using archived native development outputs."""
from collections import Counter
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from scripts.table_export import inspect, issues

ROOT = Path("corpus/research/export-check")
RUNS = Path("corpus/bench/h25-chatgpt/bench/runs")
SLIDE = "ppt/slides/slide1.xml"


def mutations(xml):
    number = re.compile(r"^\(?\$?\d[\d,.]*[%x]?\)?$")
    edits = {}
    for table in re.finditer(r"<a:tbl>.*?</a:tbl>", xml, re.S):
        for index, row in enumerate(re.finditer(r"<a:tr .*?</a:tr>", table[0], re.S)):
            cells = list(re.finditer(r"<a:tc>.*?</a:tc>", row[0], re.S))
            base = table.start()+row.start()
            spans = []
            for j, cell in enumerate(cells):
                texts = list(re.finditer(r"<a:t>([^<]+)</a:t>", cell[0]))
                if len(texts) != 1 or not texts[0][1].strip():
                    continue
                token = texts[0][1]
                a = base+cell.start()+texts[0].start(1)
                b = a+len(token)
                assert xml[a:b] == token
                if index and not j:
                    edits.setdefault("space", xml[:a]+" "+xml[a:])
                    edits.setdefault("label", xml[:a]+"X"+xml[a+1:])
                if j and (not index or number.fullmatch(token)):
                    spans.append((a,b,token))
                    if index:
                        signed = token[1:-1] if token.startswith("(") else "("+token+")"
                        edits.setdefault("sign", xml[:a]+signed+xml[b:])
                        edits.setdefault("drop", xml[:a]+xml[b:])
            if len(spans)>1:
                a,b,left = spans[0]
                for c,d,right in spans[1:]:
                    if right != left:
                        edits.setdefault("swap" if index else "header",
                                         xml[:a]+right+xml[b:c]+left+xml[d:])
                        break
            if len(edits) == 6:
                return edits
    return edits


def main():
    out = ROOT/"stress"
    out.mkdir(parents=True,exist_ok=True)
    jobs = []
    for run in sorted(RUNS.glob("*-native-20261221??????")):
        for file in sorted(run.glob("*.pptx")):
            with ZipFile(file) as z:
                xml = z.read(SLIDE).decode()
                if "<a:tbl>" not in xml:
                    continue
                for kind, changed in mutations(xml).items():
                    target = out/f"{len(jobs):04}-{kind}.pptx"
                    with ZipFile(target,"w") as dest:
                        for n in z.namelist():
                            dest.writestr(n, changed if n==SLIDE else z.read(n))
                    jobs.append((file,kind,target))
    with TemporaryDirectory() as profile:
        subprocess.run(["soffice", "-env:UserInstallation="+Path(profile).as_uri(),
                        "--headless", "--convert-to", "pdf", "--outdir", out,
                        *(t for _,_,t in jobs)], stdout=subprocess.DEVNULL,check=True)
    counts = Counter()
    for file,kind,target in jobs:
        result = inspect(file, target.with_suffix(".pdf"))
        flagged = bool(issues(result))
        counts[kind,flagged] += 1
        if flagged == (kind=="space"):
            print(file.stem,kind,issues(result))
    print(counts)


if __name__ == "__main__":
    main()
