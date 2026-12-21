"""Offline SVG collision screen for archived slides with no measured HTML text."""
import json
from pathlib import Path
from unittest.mock import patch

from PIL import Image

from scripts import layout_audit

OUT = Path("corpus/research/exchange")
AUDIT = """<script>
window.onload = () => {
  const output = Array.from(document.querySelectorAll('iframe'), frame => {
    const d = frame.contentDocument, seen = [], hits = new Map();
    let skipped = 0, labels = 0, copies = 0;
    const elements = d.querySelectorAll('svg text');
    for (const el of elements) {
      if (el.closest('defs,clipPath,mask,symbol')) continue;
      const walker = d.createTreeWalker(el, 4);
      const rects = [];
      while (walker.nextNode()) {
        const node = walker.currentNode, parent = node.parentElement;
        if (!node.data.trim()) continue;
        let hidden = false;
        for (let p = parent; p; p = p.parentElement) {
          const s = d.defaultView.getComputedStyle(p);
          if (+s.opacity === 0 || s.display === 'none' || s.visibility !== 'visible') hidden = true;
        }
        if (hidden) continue;
        const m = parent.getScreenCTM();
        if (!m || (Math.abs(m.a*m.b) + Math.abs(m.c*m.d)) > 1e-6 ||
            parent.closest('[rotate],textPath')) {
          skipped++;
          continue;
        }
        const range = d.createRange();
        range.selectNodeContents(node);
        for (const r of range.getClientRects()) {
          if (r.width && r.height) rects.push(r);
        }
      }
      if (!rects.length) continue;
      const text = el.textContent.trim();
      for (const r of rects) for (const [id, t, b] of seen) {
        const w = Math.min(r.right,b.right)-Math.max(r.left,b.left);
        const h = Math.min(r.bottom,b.bottom)-Math.max(r.top,b.top);
        if (w < 4 || h < 4 || w*h < 0.25*Math.min(r.width*r.height,b.width*b.height)) continue;
        if (t === text && ['left','right','top','bottom'].every(k => Math.abs(b[k]-r[k]) <= 1)) {
          copies++;
          continue;
        }
        hits.set(id + ',' + labels, [t.slice(0,60),text.slice(0,60)]);
      }
      for (const r of rects) seen.push([labels,text,r]);
      labels++;
    }
    return {elements:elements.length,labels,skipped,copies,hits:Array.from(hits.values())};
  });
  document.body.textContent=JSON.stringify(output);
};
</script>"""


def inspect(slides):
    # Reuse the archived audit's sandbox, CSP and Chrome setup in this standalone process.
    with patch.object(layout_audit, "AUDIT", AUDIT):
        return layout_audit.inspect(slides)


def source(key):
    folder, tid = key
    path = layout_audit.ROOT / 'runs' / folder
    with Image.open(path / (tid + '.png')) as im:
        return (path / (tid + '.html')).read_text(), *im.size


if __name__ == "__main__":
    keys = [key for key, r in json.loads((OUT / 'legacy.json').read_text()) if not r['lines']]
    results = []
    for offset in range(0, len(keys), 20):
        batch = keys[offset:offset+20]
        results.extend(zip(batch, inspect([source(k) for k in batch]), strict=True))
    (OUT / 'svg.json').write_text(json.dumps(results))
    print(len(keys), "inputs", sum(bool(r['labels']) for _, r in results), "measured",
          sum(bool(r['hits']) for _, r in results), "flagged")
