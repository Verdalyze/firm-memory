"""Extract locally reviewed SEC reference details with their source links. Requires Pillow."""
import json
from pathlib import Path

from PIL import Image

from scripts.reference_marks import regions


def build(root=Path("corpus")):
    folder = root / "research" / "studio"
    pages = json.loads((folder / "reviewed.json").read_text())
    edgar = root / "edgar"
    links = set()
    for line in (edgar / "manifest.jsonl").read_text().splitlines():
        book = json.loads(line)
        if book["url"].startswith("https://www.sec.gov/Archives/"):
            base = edgar / book["accession"] / Path(book["exhibit"]).stem
            links.update((str(base / name), book["url"]) for name in book["images"])
    output = folder / "assets"
    output.mkdir(parents=True, exist_ok=True)
    rows, seen = [], set()
    for entry in pages:
        source = Path(entry["source"])
        if (str(source), entry["url"]) not in links or not source.resolve().is_relative_to(edgar.resolve()):
            raise ValueError("Unknown SEC source or incorrect filing URL")
        if source.is_symlink():
            raise ValueError("Expected a local page")
        page = dict(image=source.name, sha256=entry["sha256"])
        with Image.open(source) as img:
            for mark in regions(source.parent, page, entry["marks"], img.size):
                target = output / mark["image"]
                if target in seen or target.is_symlink():
                    raise ValueError("Duplicate or redirected asset")
                seen.add(target)
                img.crop(mark["box"]).save(target)
                rows.append(dict(mark, image=str(target), source=str(source), url=entry["url"],
                                 sha256=entry["sha256"]))
    (folder / "assets.json").write_text(json.dumps(rows, indent=2))
    print(f"{len(rows)} reference details from {len(pages)} source pages")


if __name__ == "__main__":
    build()
