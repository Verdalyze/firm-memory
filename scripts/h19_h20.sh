#!/bin/zsh
# H19 (recolour existing v3b slides) then H20 (v3b vs v3c, interleaved, on set R). Each run judged twice by Opus.
set -e -o pipefail
judge2() { uv run firm-memory bench judge $1 --judge opus
           local rj=$(uv run firm-memory bench perturb $1 --kind rejudge | tail -1 | awk '{print $NF}')
           uv run firm-memory bench judge $rj --judge opus; }
for src in sonnet-xbank-v3b-20261220020614 sonnet-xbank-v3b-20261220050511; do
  for kind in palette-real palette-other; do
    run=$(uv run firm-memory bench perturb $src --kind $kind | tail -1 | awk '{print $NF}')
    echo "H19 $kind -> $run" >> corpus/bench/c1-runs.txt; judge2 $run
  done
done
for pack in xbank-v3b xbank-v3c xbank-v3b xbank-v3c; do
  run=$(uv run firm-memory bench run --model sonnet --pack corpus/packs/$pack.md --tasks corpus/bench/set-r.txt | tail -1 | awk '{print $NF}')
  echo "H20 $pack -> $run" >> corpus/bench/c1-runs.txt; judge2 $run
done
