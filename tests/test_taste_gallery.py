import base64
import json
import re
import shutil
import subprocess

import pytest

from scripts.taste_gallery import build
from firm_memory.taste_evidence import compare

A = b"\x89PNG\r\n\x1a\ndummy"
B = b"\xff\xd8\xffsample"


@pytest.fixture
def manifest(tmp_path):
    (tmp_path/"a.png").write_bytes(A)
    (tmp_path/"b.jpg").write_bytes(B)
    pairs = [dict(task="heat", content=f"s{i}", deal=f"d{i}", left="runoff", right="bars",
                  image_A="a.png", image_B="b.jpg", extra="private note") for i in range(8)]
    path = tmp_path/"pairs.json"
    path.write_text(json.dumps(dict(firm="example", reviewer="</script><b>", pairs=pairs)))
    return path


def test_stable_scope_swaps_and_no_leaks(manifest):
    html = build(manifest, 18)
    assert html == build(manifest, 18) and html != build(manifest, 21)
    assert all(s not in html for s in ("private note", "a.png", "b.jpg", "</script><b>", "localStorage", "fetch("))
    assert "connect-src 'none'" in html
    pairs = json.loads(re.search(r'id="pairs">(.+?)</script>', html)[1])
    assert sorted(r["deal"] for r in pairs) == [f"d{i}" for i in range(8)]
    assert {r["left"] for r in pairs} == {"bars", "runoff"}
    for r in pairs:
        for key, treatment in [("image_A", "left"), ("image_B", "right")]:
            assert base64.b64decode(r[key].split(",")[1]) == (A if r[treatment] == "runoff" else B)
        assert r["reviewer"] == "</script><b>"


def test_prior_never_embedded_and_bad_pairs_fail(manifest):
    prior = [dict(firm="example", reviewer="</script><b>", task="heat", deal="x", content="y",
                  left="bars", right="runoff", choice="B", source="human", reason="sealed")]
    assert build(manifest, 12, prior) == build(manifest, 12)
    (manifest.parent/"a.png").write_text("<svg/>")
    with pytest.raises(ValueError):
        build(manifest, 12)


@pytest.mark.skipif(not shutil.which("node"), reason="requires Node")
def test_export_tracks_displayed_orientation_and_ties(manifest):
    html = build(manifest, 18)
    data = re.search(r'id="pairs">(.+?)</script>', html)[1]
    js = html.split("<script>")[1].split("</script>")[0]
    stub = """const els = {};
const document = {getElementById(id){return els[id] ??= {setAttribute(){}, value:""}},
createElement(){return {click(){}}}, addEventListener(){}};
document.getElementById("pairs").textContent = JSON.stringify(DATA);
let blob;
URL.createObjectURL = x => {blob=x;return "blob:test"};
""".replace("DATA", data)
    run = """
if (answers.some(Boolean)) throw Error("default answer");
for (let i=0; i<3; i++){
 choose(pairs[i].left==="runoff"?"A":"B");
 move(1);
}
choose("tie");
markBoth();
byId("reason").value="Both need work";
byId("reason").oninput();
move(-1); move(1);
save();
blob.text().then(x=>console.log(x));
"""
    votes = json.loads(subprocess.check_output(["node", "-e", stub+js+run]))
    assert len(votes) == 4 and votes[-1]["choice"] == "tie"
    assert votes[-1]["reason"] == "Both need work" and votes[-1]["both_need_work"]
    assert all("image_A" not in v and "image_B" not in v for v in votes)
    assert compare(votes, firm="example", reviewer="</script><b>", task="heat", deal="new",
                   content="new", left="runoff", right="bars")["choice"] == "A"
