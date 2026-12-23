"""Vary observed edit coverage in fictional PowerPoint histories. No model or network."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from firm_memory import ingest, standard
from firm_memory.pptx_write import make_pptx


def probe(root, total, condition):
    folder, store = root / "files", root / "store"
    for i in range(total):
        matter = folder / f"Matter{i}"
        matter.mkdir(parents=True)
        for version in (1, 2):
            if i >= 2 and version == 1 and condition == "final-only":
                continue
            title = "Revenue overview"
            body = ["Revenue rose in the quarter"]
            if version == 2:
                if i < 2:
                    title = "Revenue growth is driven by pricing and volume"
                elif condition == "other-edit":
                    body.append("Source: Management reports")
            props = {"creator": "Analyst", "last_modified_by": "Analyst", "modified": f"2026-01-0{version}T10:00:00Z"}
            make_pptx(matter / f"Board v{version}.pptx", [{"title": title, "body": body}], props)
    result = ingest.ingest(folder, "Example", store)
    edits = [json.loads(line) for line in (store / "edits.jsonl").read_text().splitlines()]
    rules = standard.rules_from(edits, [])
    return (result["deliverables"], len({(e["matter"], e["deliverable"]) for e in edits}),
            any(r["pattern"] == "title: topic → sentence" for r in rules))


if __name__ == "__main__":
    for count in (8, 9, 40):
        for arm in ("final-only", "unchanged", "other-edit"):
            with TemporaryDirectory() as tmp:
                print(arm, *probe(Path(tmp), count, arm))
