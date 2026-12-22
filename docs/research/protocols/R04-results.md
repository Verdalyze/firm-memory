# R04 results • native chart integrity

Plan 2307ee4, renderer 35fecad. The first two runs are invalid. The harness attempted to change 2025E on the first endpoint in drawing order, which is often another year. It left 72/108 endpoints unchanged. We stopped interpretation, changed the mutation to always replace the first endpoint's actual series name with 2099E, and repeated twice. No change to the inputs, renderer, tolerances or decision rule. This is a disclosed scoring amendment.

All 108/108 charts passed in each corrected run. Both runs detected 108/108 mutated labels, including those on identical paths. XML hashes and reports matched on replay. All 18 cells in each pattern passed. This tests native path geometry, tick calibration, endpoint text and net changes. An endpoint substitution control does not measure sensitivity to all other defects.

Visual gate failed. Sixty cases have overlapping horizontal intervals (18 each for tied starts, shared intervals and identical series, plus six crossings). Inspected all six designated PDF pages in LibreOffice export. In the shared case the green series paints over two others for the entire trough. In the flat case three paths appear as a single green path. Tied starts also coincide until the second date. Correct endpoint labels do not disclose intermediate overlaps. Retain the arithmetic on this grid. Revise the visual treatment and test separately.

Replay with the local packet and a fresh output directory per invocation.

```sh
mkdir -p corpus/research/r04/base
git archive 35fecad src | tar -xf - -C corpus/research/r04/base
export PYTHONPATH=corpus/research/r04/base/src FONTCONFIG_FILE=/opt/homebrew/etc/fonts/fonts.conf
.venv/bin/python scripts/r04_score.py trial1
.venv/bin/python scripts/r04_score.py trial2
cmp corpus/research/r04/{trial1,trial2}/results.json
```
