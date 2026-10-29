import struct
import subprocess
import sys

import pytest

from firm_memory.palette import chromatic, colour_distance, palette_of, recolour


def _bmp(path, pixels, w, h):
    """24-bit bottom-up BMP from rows of (r, g, b), top row first."""
    pad = (4 - 3 * w % 4) % 4
    body = b"".join(b"".join(bytes((b, g, r)) for r, g, b in row) + b"\0" * pad for row in reversed(pixels))
    head = b"BM" + struct.pack("<IHHI", 54 + len(body), 0, 0, 54) + struct.pack("<IiiHHIIiiII", 40, w, h, 1, 24, 0, len(body), 0, 0, 0, 0)
    path.write_bytes(head + body)


def test_chromatic_separates_greys_from_colours():
    assert not chromatic((200, 200, 205)) and not chromatic((255, 255, 255)) and not chromatic((0, 0, 0))
    assert chromatic((11, 37, 69)) and chromatic((183, 121, 31))


def test_recolour_keeps_lightness_merges_near_shades_and_keeps_greys():
    html = ("<style>.a{color:#0b2545}.b{background:#0b2546}.c{fill:#0B2545}.d{color:rgb(183,121,31)}"
            ".e{color:#ffffff;border:1px solid #c9ced6}.f{color:rgba(183, 121, 31, 0.5)}</style>")
    # the pale tint covers the most area, but dark navy text must not become pale: nearest lightness, each used once
    out = recolour(html, [(195, 231, 247), (0, 88, 163), (57, 194, 162)])
    assert out.count("#0058a3") == 3 and "rgb(57,194,162)" in out and "rgba(57,194,162, 0.5)" in out
    assert "#c3e7f7" not in out and "#ffffff" in out and "#c9ced6" in out


def test_recolour_to_a_monochrome_palette_turns_colours_grey():
    out = recolour("<p style='color:#0b2545'>x</p>", [])
    r, g, b = (int(out.split("#")[1][i:i + 2], 16) for i in (0, 2, 4))
    assert r == g == b


@pytest.mark.skipif(sys.platform != "darwin", reason="sips")
def test_palette_of_ranks_colours_by_area_and_skips_greys(tmp_path):
    w, h = 40, 20
    rows = [[(200, 30, 30)] * 25 + [(20, 120, 60)] * 5 + [(240, 240, 240)] * 10 for _ in range(h)]
    _bmp(tmp_path / "s.bmp", rows, w, h)
    subprocess.run(["sips", "-s", "format", "png", str(tmp_path / "s.bmp"), "--out", str(tmp_path / "s.png")], check=True, capture_output=True)
    pal = palette_of(tmp_path / "s.png")
    assert len(pal) == 2 and colour_distance(pal[0], (200, 30, 30)) < 20 and colour_distance(pal[1], (20, 120, 60)) < 20
