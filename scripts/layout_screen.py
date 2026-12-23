"""V14 research only. Measure chart boxes on public pages using pinned local model files."""
import argparse
import hashlib
import json
from pathlib import Path

MODELS = {
    "docling-layout-heron": {
        "model.safetensors": "00333a43451945aaf89db8ca9c0a17e75d1537c17db60fdb91aa95f4c7929e0c",
        "config.json": "fdea30805ce2f5666b147fca941dcdd27ad468e27d6ed21902207d3da056a97d",
        "preprocessor_config.json": "cd38cd59999e7a95d68e487fbe5132df3d4e5c32a0836add57e6126ba0c4eaf1"
    },
    "PP-DocLayoutV3_safetensors": {
        "model.safetensors": "5ea422c6cc5fe759a47e1357c35639b58173508e025a3131cbe4b6ac59e2b85e",
        "config.json": "3cf834b91d23a756b1519bce4db42c09e852f3e35c35092dd5a3e253a50c071a",
        "preprocessor_config.json": "519fe0187a43a1ca429e3ad8317bab8700f0d5e8fb3a6e3a0a413ffac078ba42"
    }
}


def verify_model(directory, expected):
    for name, digest in expected.items():
        file = directory / name
        if not file.is_file():
            raise ValueError("model file missing")
        with file.open("rb") as f:
            if hashlib.file_digest(f, "sha256").hexdigest() != digest:
                raise ValueError("model files differ from the recorded revision")


def render_views(page):
    """Test visual information loss. These views do not establish anonymization."""
    import pymupdf as pm
    from PIL import Image, ImageDraw

    scale = 1440 / max(page.rect.width, page.rect.height)

    def render(p):
        px = p.get_pixmap(matrix=pm.Matrix(scale, scale), alpha=False, annots=False)
        return Image.frombytes("RGB", (px.width, px.height), px.samples)

    original = render(page)
    words = page.get_text("words")
    # Never apply redactions to the source document. Preserve bitmap and path evidence.
    with pm.open() as copy:
        n = page.number
        copy.insert_pdf(page.parent, from_page=n, to_page=n, links=False, annots=False, widgets=False)
        p = copy[0]
        p.add_redact_annot(p.rect * p.derotation_matrix, fill=False, cross_out=False)
        if not p.apply_redactions(images=pm.PDF_REDACT_IMAGE_NONE, graphics=pm.PDF_REDACT_LINE_ART_NONE,
                                  text=pm.PDF_REDACT_TEXT_REMOVE):
            raise ValueError("native removal failed")
        remaining = len(p.get_text("words"))
        stripped = render(p)
    bars = stripped.copy()
    draw = ImageDraw.Draw(bars)
    for word in words:
        x, y, end, bottom = pm.Rect(word[:4]) * page.rotation_matrix
        if x < end and y < bottom:
            trim = (bottom-y)*.26
            draw.rectangle((x*scale, (y+trim)*scale, end*scale, (bottom-trim)*scale), fill=(96, 96, 96))
    return {"original": original, "erased": stripped, "bars": bars}, len(words), remaining


def select(detections, label, threshold=.5):
    return [r["box"] for r in detections if r["label"] == label and r["score"] >= threshold]


def local_predictor(folder):
    verify_model(folder, MODELS[folder.name])
    from transformers import AutoImageProcessor, AutoModelForObjectDetection
    import torch

    torch.set_num_threads(3)
    torch.set_num_interop_threads(1)
    settings = dict(local_files_only=True, trust_remote_code=False)
    processor = AutoImageProcessor.from_pretrained(folder, **settings)
    model = AutoModelForObjectDetection.from_pretrained(folder, use_safetensors=True, **settings).eval()

    @torch.inference_mode()
    def predict(image):
        output = model(**processor(images=[image], return_tensors="pt"))
        results = processor.post_process_object_detection(
            output, threshold=.1, target_sizes=[image.size[::-1]])[0]
        items = []
        for label, score, box in zip(results["labels"], results["scores"], results["boxes"], strict=True):
            values = [max(0., min(1., x/d)) for x, d in zip(box.tolist(), image.size*2, strict=True)]
            if values[0] < values[2] and values[1] < values[3]:
                items.append({"label": model.config.id2label[int(label)], "score": float(score), "box": values})
        return items
    return predict


def run(manifest, predict):
    from PIL import Image
    import pymupdf as pm

    yield {"blank": predict(Image.new("RGB", (1280, 720), "white"))}
    seen = set()
    for line in manifest.read_text().splitlines():
        row = json.loads(line)
        path = manifest.parent / row["path"]
        with path.open("rb") as handle:
            h = hashlib.file_digest(handle, "sha256").hexdigest()
        if h != row["sha256"]:
            raise ValueError("source changed")
        with pm.open(path) as doc:
            for p in row["pages"]:
                if type(p) is not int or not 1 <= p <= len(doc) or (h, p) in seen:
                    raise ValueError("duplicate or invalid physical page")
                seen.add((h, p))
                views, before, residual = render_views(doc[p-1])
                for name, image in views.items():
                    yield dict(sha256=h, page=p, view=name, native=before, residual=residual,
                               pixels=hashlib.sha256(image.tobytes()).hexdigest(), detections=predict(image))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path, help="local JSONL records containing path, sha256 and pages")
    parser.add_argument("model", type=Path, help="pinned local model directory")
    args = parser.parse_args()
    for result in run(args.manifest, local_predictor(args.model)):
        print(json.dumps(result, sort_keys=True, allow_nan=False), flush=True)
