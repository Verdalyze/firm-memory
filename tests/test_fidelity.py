import struct

from firm_memory.fidelity import measure


def _bmp(path, w, h, ink_rows):
    """A white 24-bit BMP with black rows (top-down row indices) spanning columns w//4..3w//4."""
    stride = (w * 3 + 3) & ~3
    rows = []
    for y in range(h):
        row = bytearray(b"\xff" * stride)
        if y in ink_rows:
            row[(w // 4) * 3:(3 * w // 4) * 3] = b"\x00" * ((3 * w // 4 - w // 4) * 3)
        rows.append(bytes(row))
    data = b"".join(reversed(rows))  # BMP stores bottom-up
    head = struct.pack("<2sIHHI", b"BM", 54 + len(data), 0, 0, 54)
    info = struct.pack("<IiiHHIIiiII", 40, w, h, 1, 24, 0, len(data), 2835, 2835, 0, 0)
    path.write_bytes(head + info + data)
    return path


def test_measure_reads_ink_bbox_gap_bands_and_lower_share(tmp_path):
    ink = set(range(10, 20)) | set(range(30, 40))          # two text bands in the top half of a 100-row page
    m = measure(_bmp(tmp_path / "a.bmp", 80, 100, ink))
    assert abs(m["ink"] - 20 * 40 / (80 * 100)) < 1e-9
    assert m["dark"] == m["ink"]                              # black ink is also dark
    assert m["bbox"] == (0.25, 0.1, 0.75, 0.4)
    assert m["bands"] == 2
    assert abs(m["gap"] - 0.1) < 1e-9                        # rows 20..29: margins outside the inked area do not count
    assert m["lower"] == 0.0                                  # no ink below mid-page


def test_bands_count_the_busiest_third_so_side_by_side_columns_do_not_merge(tmp_path):
    w, h = 90, 60
    stride = (w * 3 + 3) & ~3
    rows = []
    for y in range(h):
        row = bytearray(b"\xff" * stride)
        if y % 6 < 2:                                        # left third: 10 short lines
            row[0:30 * 3] = b"\x00" * 90
        if 1 <= y % 12 < 8:                                  # right third: 5 lines that bridge the left gaps
            row[60 * 3:90 * 3] = b"\x00" * 90
        rows.append(bytes(row))
    data = b"".join(reversed(rows))
    head = struct.pack("<2sIHHI", b"BM", 54 + len(data), 0, 0, 54)
    info = struct.pack("<IiiHHIIiiII", 40, w, h, 1, 24, 0, len(data), 2835, 2835, 0, 0)
    (tmp_path / "b.bmp").write_bytes(head + info + data)
    assert measure(tmp_path / "b.bmp")["bands"] == 10
