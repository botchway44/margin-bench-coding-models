# margin-bench-coding-models

Can a local model do real coding work on [Margin](https://github.com/botchway44/margin)? This repo gives the same coding tasks to two local models, Qwen4-35B-A3B (Q4_K_M) and Muse Glimmer 30B (Q8_0), and keeps every brief, patch, trace and score so anyone can check or repeat it.

**Status: in progress.** 6 of 10 tasks have been run (21 runs). The rest, plus follow-up runs for Muse, are still to come.

## Machine

| | |
|---|---|
| Computer | MacBook Pro (Mac17,8), Apple M5 Pro |
| CPU | 18 cores (6 super + 12 performance) |
| GPU | 20 cores, Metal 4 |
| Memory | 48 GB unified |
| Disk | SSD, 926 GB capacity |
| OS | macOS 27.3 |
| Software | `llama-server` build 12774 (llama.cpp), Node 24, Python 3.12, `margin-cli` from Margin `main` |

Runs were on mains power. Other work shared this machine during some runs, so absolute speeds may be a little low. Compare models and settings against each other, not against other hardware.

## Results so far

| Model | Runs | Runs ending ok | Runs per finished task | Decode speed |
|---|---|---|---|---|
| Qwen4-35B-A3B | 13 | 6 | 2.6 | about 69 tok/s |
| Muse Glimmer 30B | 8 | 1 | 8.0 | about 9 tok/s |

- Qwen finished 5 tasks, usually after one or two corrections.
- Muse wrote correct source quickly with few tool errors, but wrote weak or no tests, and often used all 40 turns before committing.
- Muse was also about 8x slower here (one slot, no drafter).

> **Known flaw:** the six Qwen `cli-effort` runs used a CLI build that lacked the local file-write fix, so their file-edit calls failed; Muse's run did not have that handicap, and every other run did not either. Excluding that task, Qwen needed 7 runs for 4 finished tasks (1.75 per task). The task will be repeated for both models on one fixed build. Details: [`REPLICATE.md`](REPLICATE.md).

Full tables, one row per run: [`report.md`](report.md). Raw rows: [`results.jsonl`](results.jsonl).

## How a run is judged

Same brief, same start commit, same limit (40 turns, `--effort medium`), one fresh clone per model. After a failed run, only what the failure showed is added to the brief and logged as help. The outcome is a re-run of the tests plus deliberately planted bugs ("plants"): a good test suite must fail on them. Compared branches are never merged.

## Repeat it

You need: a Mac or Linux box with `llama-server` ([llama.cpp](https://github.com/ggml-org/llama.cpp)) serving the model on port 8123, Node 24, Python 3, and a clone of [Margin](https://github.com/botchway44/margin) with `margin-cli` built (`npm run build` in `ui/apps/margin-cli`).

1. Read [`REPLICATE.md`](REPLICATE.md): start commits, branches, server settings, the exact command. Qwen's server settings are in [`scripts/qwen-server.env`](scripts/qwen-server.env).
2. Run one task: `python3 scripts/cmp_run.py TASK MODEL RUN`.
3. Review it and store the row with `scripts/compare.py`; rebuild the report with `scripts/report.py`.

## What is here

| Path | What |
|---|---|
| `tasks.json`, `tasks/*.brief.md` | the ten tasks and the briefs both models got |
| `runs/<task>/` | what each model produced as a patch against the start commit |
| `traces/` | the `margin-cli` trace of every run (personal details scrubbed) |
| `report.md`, `results.jsonl` | results |
| `REPLICATE.md` | how to repeat |
| `scripts/` | run, store, report and export tools |

Related: [margin-bench-serving-settings](https://github.com/botchway44/margin-bench-serving-settings) (context size, KV cache, speed and recall), [margin-memory-bench](https://github.com/botchway44/margin-memory-bench) (memory retrieval), [margin](https://github.com/botchway44/margin) (the app).
