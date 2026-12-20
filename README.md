> To repeat the experiment, start with `REPLICATE.md` (start commits, branches, server settings, the exact command).

# margin-bench-coding-models: Muse Glimmer 30B vs Qwen4-35B-A3B on Margin's own coding tasks

Owner request, 2026-12-19: do every task with both local models, store everything, write an article from it.

- `report.md`: generated tables (per task, totals, every run, settings). `results.jsonl`: one row per run (measured from its trace). - `tasks.json` and `tasks/*.brief.md`: the ten tasks, start commit and the goal-level brief given to both models.
- `runs/<task>/`: what each model produced (`muse-run1.patch`: Muse's first run against the start commit, including new files; `qwen-final.patch`: Qwen's final committed branch against the same start).
- `traces/`: the margin-cli trace of every run (home folder, name and email scrubbed).
- `scripts/`: `cmp_run.py` (one run the same way every time), `compare.py` (store and review), `report.py`, `export_bench.py` (this folder).

Protocol: same brief text, same start commit, same turn limit (40), `--effort medium`, one clean clone per model; the first run uses the goal-level brief; after a failed run only what the failure showed is added and logged as assistance; the outcome is the coordinator's own re-run of the tests plus planted breaks. Compared branches are not merged.

Sibling repos: `margin-bench-serving-settings` (context size, KV cache type, weights vs speed and recall) and `margin-memory-bench` (memory retrieval).

## Related repos
| Repo | Visibility | Holds |
|---|---|---|
| `botchway44/margin` | public | the app and the user docs |
| `botchway44/margin-internal-docs` | private | plans, history, evals, maintainer notes |
| `botchway44/margin-bench-coding-models` | private | Muse vs Qwen coding comparison: tasks, runs, traces, report |
| `botchway44/margin-bench-serving-settings` | private | context, KV cache and weights vs speed and recall |
| `botchway44/margin-memory-bench` | private | memory retrieval benchmark |
