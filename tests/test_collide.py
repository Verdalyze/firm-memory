"""Geometric overlap check for rendered slides (wave 2 H): no text struck by a line, no text on text."""
import importlib.util
from pathlib import Path

import pytest

from firm_memory import render_pptx as rp
from firm_memory.collide import collisions
from test_render_pptx import _slide

SCRIPTS = Path(__file__).parents[1] / "scripts"


def _xml(*parts):
    s = rp._Slide()
    for p in parts:
        p(s)
    return rp.slide_xml(s)


def _label(s, fill=None):
    rp.text(s, "Label", 1_000_000, 1_000_000, 1_000_000, 200_000, ["6.4 x"], 10, anchor="ctr", fill=fill)


def _strike(s):
    rp.line(s, "Median", 500_000, 1_100_000, 3_000_000, 1_100_000, "000000", 2)


def test_a_line_through_a_label_is_a_collision():
    hits = collisions(_xml(_label, _strike))
    assert [(k, a, b) for k, a, b in hits] == [("line", "Label", "Median")]


def test_a_line_clear_of_the_label_or_under_a_white_knockout_is_not():
    clear = lambda s: rp.line(s, "Median", 500_000, 1_400_000, 3_000_000, 1_400_000, "000000", 2)
    assert collisions(_xml(_label, clear)) == []
    assert collisions(_xml(_strike, lambda s: _label(s, "FFFFFF"))) == []   # knockout drawn over the line
    assert collisions(_xml(lambda s: _label(s, "FFFFFF"), _strike)) != []   # line drawn over the knockout


def test_text_on_text_is_a_collision_but_text_beside_text_is_not():
    other = lambda dx: lambda s: rp.text(s, "Other", 1_000_000 + dx, 1_000_000, 1_000_000, 200_000, ["7.7 x"], 10,
                                         anchor="ctr")
    assert [k for k, *_ in collisions(_xml(_label, other(50_000)))] == ["text"]
    assert collisions(_xml(_label, other(1_200_000))) == []


def _swarm_d():
    import sys
    sys.path.insert(0, str(SCRIPTS))
    spec = importlib.util.spec_from_file_location("swarm_d", SCRIPTS / "swarm_d.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


SIZES = {"morgan-stanley": (1056, 816), "goldman-sachs": (1100, 849), "citi": (1200, 675)}


@pytest.mark.parametrize("key", ["MS9", "GS6", "MS19", "CITI14", "GS5-3col", "GS8-bars", "MS18-rationale"])
def test_every_oracle_renders_without_text_collisions(tmp_path, key):
    sd = _swarm_d()
    _, build, style = sd.RUNS[key]
    out = tmp_path / f"{key}.pptx"
    rp.render({"spec": 2, "deck": sd.rc.DECK, "slides": [build()]}, out, SIZES[style], style=style)
    assert collisions(_slide(out, 1)) == []


def _grid(s):
    cell = {"paras": ['<a:p><a:r><a:rPr lang="en-US" sz="1000"/><a:t>8.6x</a:t></a:r></a:p>']}
    rp.table(s, "Table: Comps", 800_000, 900_000, [1_500_000, 1_500_000], [{"h": 300_000, "cells": [cell, cell]}] * 3)


def test_notes_printed_over_a_table_collide_only_when_tables_are_checked():
    """Wave 4 Y: KR-COMPS2 (wave 4 P grid) passed strict with its notes printed over a table: cells are skipped."""
    notes = lambda s: rp.text(s, "Notes", 900_000, 1_300_000, 2_500_000, 200_000, ["Source: company filings."], 8)
    below = lambda s: rp.text(s, "Notes", 900_000, 2_000_000, 2_500_000, 200_000, ["Source: company filings."], 8)
    assert collisions(_xml(_grid, notes)) == []                        # default: unchanged (earlier results reproduce)
    assert collisions(_xml(_grid, notes), tables=True) == [("table", "Notes", "Table: Comps")]
    assert collisions(_xml(notes, _grid), tables=True) == [("table", "Notes", "Table: Comps")]   # under it too
    assert collisions(_xml(_grid, below), tables=True) == []          # notes under the table are fine
