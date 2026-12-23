import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import auto_alternation  # noqa: E402
import auto_synthesis as syn  # noqa: E402


def test_chooser_charges_space_penalty_to_valid_picks_only(monkeypatch):
    seen = []
    monkeypatch.setattr(auto_alternation, "planner", lambda pages: seen.append(pages) or [0] * len(pages))
    pages = [{"candidates": [{"score": 1.0, "pen": 0.3}, {"score": -1.0, "pen": 0.5, "fallback": True}, {"score": 0.5}]}]
    assert syn.chooser(pages) == [0]
    assert [c["score"] for c in seen[0][0]["candidates"]] == [1.0 - syn.LAM * 0.3, -1.0, 0.5]


def test_sign_p():
    assert syn.sign_p(5, 0) == 1 / 32 and syn.sign_p(0, 0) == 1.0
