"""Build a local reference packet for a public SEC board book and review mapped exhibits."""
import argparse
import hashlib
from html.parser import HTMLParser
import json
from pathlib import Path
import re


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


class Exhibit(HTMLParser):
    def __init__(self, folder):
        super().__init__()
        self.folder = folder
        self.pages = []
        self.depth = 0

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == 'img':
            name = attrs['src']
            source = self.folder / name
            if name != Path(name).name or source.is_symlink() or not source.is_file():
                raise ValueError('Expected a local page image')
            self.pages.append(dict(image=name, sha256=digest(source)))
        if tag == 'div':
            if 'slideTextFrame' in attrs.get('class', '').split():
                if not self.pages or 'text' in self.pages[-1] or self.depth:
                    raise ValueError('Ambiguous slide text association')
                self.pages[-1]['text'] = ''
                self.depth = 1
            elif self.depth:
                self.depth += 1
        if tag == 'br' and self.depth:
            self.handle_data('\n')

    def handle_endtag(self, tag):
        if self.depth and tag == 'div':
            self.depth -= 1

    def handle_data(self, data):
        if self.depth:
            self.pages[-1]['text'] += data


def filing(path):
    parser = Exhibit(path.parent)
    parser.feed(path.read_text(encoding='utf-8'))
    parser.close()
    if parser.depth or not parser.pages or any(not p.get('text', '').strip() for p in parser.pages):
        raise ValueError('Incomplete text layer. Reconcile page images and text before generation.')
    return parser.pages


def pdf_text(path):
    import pypdfium2 as pdf
    with pdf.PdfDocument(str(path)) as document:
        return [page.get_textpage().get_text_bounded() for page in document]


def prepare(path, targets):
    if path.suffix.lower() == '.pdf':
        pages = [dict(text=text) for text in pdf_text(path)]
    else:
        pages = filing(path)
    if not targets or len(set(targets)) != len(targets) or any(i < 1 or i > len(pages) for i in targets):
        raise ValueError('Map each requested page to one distinct bank page')
    if any(not p['text'].strip() for p in pages):
        raise ValueError('Image-only page requires verified transcription')
    return dict(source=path.name, sha256=digest(path), targets=targets,
                pages=[dict(number=i, **p) for i,p in enumerate(pages,1)])


def changes(reference, candidate):
    """Triage only. Swapped labels, equivalent formats and unsupported context need review."""
    def tokens(text):
        return set(re.findall(r'\$\d[\d,]*(?:\.\d+)?|\d+(?:\.\d+)?[%x]', text.replace('×','x')))
    a, b = tokens(reference), tokens(candidate)
    return dict(check_omissions=sorted(a-b), check_additions=sorted(b-a))


def review(packet, current, output):
    if current != packet:
        raise ValueError('Source or mapping differs from original packet')
    targets = packet['targets']
    if output.is_dir():
        texts = [(output / f'{i}.txt').read_text() for i in targets]
    else:
        texts = pdf_text(output)
    if len(texts) != len(targets) or not all(t.strip() for t in texts):
        raise ValueError('Expected one non-empty rendered page per mapped exhibit')
    return {i: changes(packet['pages'][i-1]['text'], text)
            for i, text in zip(targets, texts, strict=True)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('pages', type=int, nargs='+')
    parser.add_argument('--review', type=Path, help='Rendered PDF in target order or a folder of N.txt files')
    parser.add_argument('--packet', type=Path, help='Original packet required for review')
    args = parser.parse_args()
    book = prepare(args.source, args.pages)
    if args.review:
        if not args.packet:
            parser.error('Review requires the packet used for generation')
        book = review(json.loads(args.packet.read_text()), book, args.review)
    print(json.dumps(book, indent=2, ensure_ascii=False))


if __name__ == '__main__':
    main()
