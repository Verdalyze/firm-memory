# Subtitle endurance study, first checkpoint

23 December 2026. Exploratory. The [study plan](protocols/subtitle-endurance.md) precedes the runner. This is an interim development result from one public deal and generated stress inputs. No production setting has been changed. The cases were examined during execution. They cannot serve as future holdouts.

## A complete prefix

Take all five archived Soho House specifications and the first 16 consecutive synthetic seeds (62000–62015) in both generators. Each case appears under four profiles and two canvas sizes. There are 296 pairs. Each arm sets an explicit subtitle line limit. The one-line arm differs from profiles already allowing two lines. These are not estimates of the current default's performance.

| Source | Both clear | Only two lines clear | Only one line clear | Both flagged | Pairs |
|---|---:|---:|---:|---:|---:|
| Soho House | 30 | 4 | 0 | 6 | 40 |
| Synthetic valuation ranges | 30 | 21 | 0 | 77 | 128 |
| Synthetic tables | 40 | 24 | 0 | 64 | 128 |

A clear result means the renderer produced an export and the XML collision, PDF token and joined-decimal screens raised no flag. Both arms share an export only if the slide XML is identical within the pair. The screens do not prove that values belong to the right case or that the input is complete. Fitting the subtitle does not solve crowded body labels. Keep synthetic and transaction results separate.

Five of the six Soho pairs flagged in both arms had a missing word in the JP Morgan widescreen profile. Poppler's default, layout and raw modes split CONFIDENTIAL into letters on all five. The first rendered page shows the word with tracking. Retain these flags as extraction disagreements. The remaining pair could not fit its comparable companies table. All five Morgan Stanley letter controls cleared the automated screen. The [independent page review](soho-role-audit.md) tests what was missing before rendering.

## Reproduction and recovery

Use macOS with the repository Python environment, LibreOffice and Poppler. The runner requires the archived five-page specification. Keep all files in a private working directory outside Git. From a fixed checkout:

```sh
export PYTHONPATH=src
digest=$(.venv/bin/python -m scripts.subtitle_endurance "$spec" "$out")
.venv/bin/python -m scripts.subtitle_endurance "$spec" "$out" --digest "$digest"
```

The active local run uses ignored `corpus/research/endurance-01/`, a snapshot at local revision `cf747c9`, the preserved input and fingerprint `7b172af7a147a06e9129bab34a7e953076a85a698db2a56e965f083361af18f5`. The fingerprint covers Python version, runner, generator, top-level package Python files, style JSONs, plan, input and tool version output. Font installations and system configuration can still differ. A mismatch is a new run. Historical scores remain unchanged.

The output lock prevents simultaneous writers. Inspect `results/status.json` and compare its PID with the running process. The progress file refreshes every ten pairs and at shutdown. Per-pair files are authoritative after an interruption. Use a STOP file in the results directory to pause between new pairs. Move it aside before resuming the original snapshot with `sh corpus/research/endurance-01/start.sh`. Each invocation stops after four hours or completion, whichever comes first, allowing a pair in progress to finish. Nothing restarts automatically. Model calls, publishing and external messaging are absent from the worker.

Do not promote on this prefix. Recount the completed pairs and unresolved cases, inspect both directions of change, and test a targeted fallback on separately selected books before adopting a new default.

## How to inspect the local run

The local snapshot wrapper accepts no input arguments. Its fresh-run equivalent is the shell example above. For a quick check of the live run, read `corpus/research/endurance-01/results/status.json`. For each case, `arms.1` and `arms.2` are the one- and two-line settings. A reused arm points to the other arm's artifact. The runner retains selected PDFs and presentations only, including all successful Soho controls. `rescued` means one line was flagged and two lines were clear. `regressed` means the reverse. In `one_fit` and `two_fit`, fit is a failure code. Counters for different failure types can overlap. The report intentionally contains no aggregate preference or acceptance score.
