"""Wave 5 AF: extract_pptx after the AC overfit fixes and master/layout furniture. Protocol:
docs/research/protocols/AF-native2.md. Reuses the AC harness (scripts/wave5_ac.py). No model calls.

    env -u VIRTUAL_ENV PYTHONPATH=src:scripts uv run python scripts/wave5_af.py CMD [--label L]

CMD:
  dev       measure on AC's 9 development decks and AC's 3 (spent) confirmatory decks, both read from AC's outputs
  genheld   the 5 new random profiles (seed in the protocol), only after the freeze
  held      decks, ablation, measure, misses and e2e on the 5 new profiles
  native    the 7 external decks: recovered profiles, sketches (furniture drawn) and Kestrel Lane pages
"""
import sys
from pathlib import Path

import wave5_ac as ac

AC_OUT = ac.OUT
OUT = Path("<workspace>/firm-memory-wave5-af")
SEED, N = 20261224, 5


def dev(label):
    for held in (False, True):
        print("== AC", "spent confirmatory" if held else "development", flush=True)
        ac.measure(AC_OUT, held, label)
        ac.misses(AC_OUT, held, label)


def genheld():
    ac.heldout_profiles(OUT, seed=SEED, n=N)


def held(label):
    ac.OUT = OUT  # profiles(held=True) reads OUT/heldout-profiles
    ac.decks(OUT, True)
    ac.ablate(OUT, True)
    ac.measure(OUT, True, label)
    ac.misses(OUT, True, label)
    ac.e2e(OUT, True, label)


if __name__ == "__main__":
    cmd = sys.argv[1]
    label = sys.argv[sys.argv.index("--label") + 1] if "--label" in sys.argv else "af"
    {"dev": lambda: dev(label), "genheld": genheld, "held": lambda: held(label),
     "native": lambda: ac.native(OUT)}[cmd]()
