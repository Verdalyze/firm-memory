import json

import pytest

from firm_memory import llm
from scripts.h25_block import ROUTES, advance


class World:
    """Fake bench: runs are created at start, generation can be stopped by the service."""

    def __init__(self, stop_in=()):
        self.runs, self.calls, self.stop_in = {}, [], set(stop_in)

    def run(self, route, resume=None):
        name = resume or f"r{len(self.runs) + 1}-{route}"
        self.runs.setdefault(name, {"route": route, "complete": False})
        self.calls.append(("run", name, bool(resume)))
        if name in self.stop_in:
            self.stop_in.discard(name)
            raise llm.ModelCallError("usage limit")
        self.runs[name]["complete"] = True
        return name

    def started(self, route, since):
        return [n for n, r in self.runs.items() if r["route"] == route and not r["complete"]][-1:] or [None]

    def complete(self, run):
        return self.runs[run]["complete"]

    def judge(self, run):
        self.calls.append(("judge", run))

    def rejudge(self, run):
        self.calls.append(("rejudge", run))
        return run + "-rejudge"

    def fns(self):
        return dict(run=self.run, started=lambda route, since: self.started(route, since)[0],
                    complete=self.complete, judge=self.judge, rejudge=self.rejudge)


def test_a_full_block_runs_four_interleaved_conditions_each_judged_twice(tmp_path):
    w = World()
    advance(tmp_path / "state.json", **w.fns())
    s = json.loads((tmp_path / "state.json").read_text())
    assert [r["route"] for r in s["runs"]] == ROUTES == ["html", "native", "html", "native"]
    assert all(r["run"] and r["judged"] and r["rejudge"] and r["rejudged"] for r in s["runs"])
    assert sum(c[0] == "judge" for c in w.calls) == 8


def test_a_service_stop_mid_generation_is_resumed_into_the_same_run(tmp_path):
    state = tmp_path / "state.json"
    w = World(stop_in={"r2-native"})
    with pytest.raises(llm.ModelCallError):
        advance(state, **w.fns())
    s = json.loads(state.read_text())
    assert s["runs"][1]["run"] == "r2-native" and not s["runs"][1]["judged"]  # found the run it had started
    advance(state, **w.fns())
    assert ("run", "r2-native", True) in w.calls  # resumed, not restarted
    assert len(w.runs) == 4 and json.loads(state.read_text())["runs"][3]["rejudged"]
