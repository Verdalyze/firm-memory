"""AUTO-shape-to-form arm: quota assignment, mix distance, sign test, choosers (docs/research/protocols/AUTO-shape-to-form.md)."""
from scripts.auto_shape_form import assign, mix_chooser, mode_chooser, sign_p, tv_distance

T = {"time series": {"table": 0.5, "mixed": 0.5}, "range": {"football_field": 0.8, "table": 0.2}}


def test_assign_follows_quotas_and_counts_forced_pages_first():
    shapes = ["time series"] * 4
    offered = [["table"], ["mixed", "table"], ["mixed", "table"], ["mixed", "table"]]
    assert assign(shapes, offered, T) == ["table", "mixed", "mixed", "table"]
    assert assign(["range"], [["football_field", "table"]], T) == ["football_field"]
    assert assign(["text"], [[]], T) == [None]


def test_tv_distance():
    assert tv_distance([("range", "football_field")] * 4 + [("range", "table")], T) < 1e-9
    assert abs(tv_distance([("range", "table")] * 5, T) - 0.8) < 1e-9
    assert tv_distance([("range", "table")] * 4, T) is None  # under 5 pages: left out


def test_sign_p():
    assert sign_p([1, 1, 1, 0]) == 1 / 8
    assert sign_p([]) == 1.0 and sign_p([-1]) == 1.0


def _page(*forms):
    slide = {"title": "Projected Financial Summary", "panels": []}
    return {"candidates": [{"score": 0.9 - 0.01 * i, "form": f, "slide": slide,
                            "sig": {"blocks": [], "lead": None, "family": f, "order": [], "share": {}}} for i, f in enumerate(forms)],
            "parallel": False}


def test_choosers_use_the_prior():
    pages = [_page("mixed", "table") for _ in range(4)]
    t = {"time series": {"table": 0.9, "mixed": 0.1}}
    assert {pages[i]["candidates"][k]["form"] for i, k in enumerate(mode_chooser(pages, w=0.5, table=t))} == {"table"}
    got = mix_chooser(pages, w=0.5, table={"time series": {"table": 0.5, "mixed": 0.5}})
    assert sorted(pages[i]["candidates"][k]["form"] for i, k in enumerate(got)) == ["mixed", "mixed", "table", "table"]
