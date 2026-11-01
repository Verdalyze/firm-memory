#!/bin/zsh
# H25 (pre-registered 2026-12-20): interleaved v3b HTML / v3b native runs on set R, each judged twice by Opus.
set -e -o pipefail
for route in html native html native; do
  run=$(uv run firm-memory bench run --model sonnet --pack corpus/packs/xbank-v3b.md --tasks corpus/bench/set-r.txt --route $route | tail -1 | awk '{print $NF}')
  echo "H25 $route -> $run" >> corpus/bench/c1-runs.txt
  uv run firm-memory bench judge $run --judge opus
  rj=$(uv run firm-memory bench perturb $run --kind rejudge | tail -1 | awk '{print $NF}')
  uv run firm-memory bench judge $rj --judge opus
done
