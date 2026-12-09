#!/bin/zsh
# C2 design on a frozen task set (Addendum K): interleaved no-pack / v3b runs, each judged twice by Opus.
# usage: scripts/replicate_c2.sh <set file> <label>
set -e -o pipefail
SET=$1 LABEL=$2
for pack in none corpus/packs/xbank-v3b.md none corpus/packs/xbank-v3b.md; do
  args=(--model sonnet --tasks $SET); [[ $pack != none ]] && args+=(--pack $pack)
  run=$(uv run firm-memory bench run $args | tail -1 | awk '{print $NF}')
  echo "$LABEL $pack -> $run" >> corpus/bench/c1-runs.txt
  uv run firm-memory bench judge $run --judge opus
  rj=$(uv run firm-memory bench perturb $run --kind rejudge | tail -1 | awk '{print $NF}')
  uv run firm-memory bench judge $rj --judge opus
done
