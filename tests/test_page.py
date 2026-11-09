import json
import threading
import urllib.error
import urllib.request

import pytest

from firm_memory import page


@pytest.fixture
def served(tmp_path):
    run_dir = tmp_path / "bench/runs/r1"
    run_dir.mkdir(parents=True)
    (tmp_path / "bench/tasks").mkdir(parents=True)
    (tmp_path / "edgar").mkdir()
    (run_dir / "run.json").write_text(json.dumps({"run": "r1", "tasks": ["t1"]}))
    (run_dir / "t1.jpg").write_bytes(b"CAND")
    (tmp_path / "edgar/real.jpg").write_bytes(b"REAL")
    (tmp_path / "bench/tasks/t1.json").write_text(json.dumps({"id": "t1", "slide": "edgar/real.jpg"}))
    srv = page.make_server(tmp_path, "r1", port=0, seed=1)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield tmp_path, srv, f"http://127.0.0.1:{srv.server_address[1]}"
    srv.shutdown()
    srv.server_close()


def get(url):
    return urllib.request.urlopen(url).read()


def post(url, body):
    req = urllib.request.Request(url, json.dumps(body).encode(), {"Content-Type": "application/json"})
    return urllib.request.urlopen(req).status


def test_binds_localhost(served):
    assert served[1].server_address[0] == "127.0.0.1"


def test_items_hide_paths(served):
    raw = get(served[2] + "/items").decode()
    assert ".jpg" not in raw and "t1" not in raw
    assert sorted(i["kind"] for i in json.loads(raw)) == ["ai", "ai", "pair"]


def test_img_unknown_404(served):
    for p in ("/img/99/A", "/img/../../etc/passwd", "/img/0/Z", "/img/x/A"):
        with pytest.raises(urllib.error.HTTPError) as e:
            get(served[2] + p)
        assert e.value.code == 404


def test_answer_maps_and_appends(served):
    root, srv, base = served
    its = page.items(root, "r1", 1)
    pair = next(i for i in its if i["kind"] == "pair")
    assert get(f"{base}/img/{pair['id']}/A") == (b"CAND" if pair["order"] == "CR" else b"REAL")
    assert post(base + "/answer", {"rater": "ann", "id": pair["id"], "answer": "A"}) == 200
    ai = next(i for i in its if i["kind"] == "ai")
    assert get(f"{base}/img/{ai['id']}/S") == (b"CAND" if ai["subject"] == "candidate" else b"REAL")
    post(base + "/answer", {"rater": "ann", "id": ai["id"], "answer": {"p_ai": 80, "tells": "flat\nfont"}})
    lines = [json.loads(x) for x in (root / "bench/human.jsonl").read_text().splitlines()]
    p = lines[0]
    assert p["result"]["verdict"] == ("better" if pair["order"] == "CR" else "worse")
    assert (p["rater"], p["run"], p["task"], p["kind"], p["order"]) == ("ann", "r1", "t1", "pair", pair["order"])
    assert lines[1]["result"] == {"p_ai": 0.8, "tells": ["flat", "font"]} and lines[1]["subject"] == ai["subject"]


def test_items_resume_skips_answered(served):
    root, srv, base = served
    its = page.items(root, "r1", 1)
    pair = next(i for i in its if i["kind"] == "pair")
    post(base + "/answer", {"rater": "ann", "id": pair["id"], "answer": "A"})
    left = json.loads(get(base + "/items?rater=ann"))
    assert pair["id"] not in [i["id"] for i in left] and len(left) == 2
    assert len(json.loads(get(base + "/items?rater=bob"))) == 3


def test_page_disables_buttons_after_click(served):
    html = get(served[2] + "/").decode()
    assert "disabled" in html and "/items?rater=" in html


def test_items_skip_missing_candidate(served):
    root = served[0]
    (root / "bench/runs/r1/t1.jpg").unlink()
    assert page.items(root, "r1", 1) == []
