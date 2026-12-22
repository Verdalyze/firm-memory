from scripts.peer_revision import KEY, NOTE, SOURCE, check, check_art
from scripts.signed_peer_grid import render


def test_minor_revision_needs_ordered_values_and_exact_qualification():
    tokens = [
        (0.55 * (i % 2) + j * 0.08, 0.35 + 0.4 * (i // 2), value)
        for i, row in enumerate(KEY)
        for j, value in enumerate(row.split())
    ]
    footer = [(0.1, 0.95, t) for t in SOURCE.split()]
    note = [(0.1, 0.97, t) for t in NOTE.split()]
    assert check(tokens + footer + note) == []
    assert check(tokens + footer) == ["note"]
    a, b = tokens[12], tokens[13]
    tokens[12] = (*a[:2], b[2])
    tokens[13] = (*b[:2], a[2])
    assert check(tokens + footer + note) == ["panel-2"]


def test_embedded_asset_swap_is_caught_even_if_names_are_identical(tmp_path, monkeypatch):
    import struct

    from firm_memory import marks

    monkeypatch.setattr(
        marks, "resolve", lambda path, key: bytes(16) + struct.pack(">II", 40, 12) + key.encode()
    )
    ids = ["pts", "ryder", "herc", "united", "uhaul"]
    companies = {k: {"name": k, "asset_id": k if k != "pts" else None} for k in ids}
    panels = [
        {"title": "Group", "order": [["pts"], ["ryder"], row], "values": dict.fromkeys(ids, 5)}
        for row in [ids[2:]] * 2 + [["united", "herc", "uhaul"]] * 2
    ]
    data = {
        "section": "Analysis",
        "title": "Comparison",
        "groups": ["A", "B", "C"],
        "companies": companies,
        "panels": panels,
        "source": "Test",
    }
    for asset, expected in [("herc", []), ("united", ["art"])]:
        companies["herc"]["asset_id"] = asset
        path = tmp_path / (asset + ".pptx")
        with path.open("xb") as output:
            render(data, tmp_path, output)
        assert check_art(path, tmp_path) == expected
