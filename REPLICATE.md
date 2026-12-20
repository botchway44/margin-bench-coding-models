# How to repeat this experiment

Goal: run the same coding task with two local models and compare. Everything below is what was used on 2026-12-19.

## The code the models worked on
- Repository: `botchway44/margin` (the chat app, store, CLI). Each task starts at ONE fixed commit (table below), never "latest main", so every model sees the same code.
- The tool that drives the model: `margin-cli` (`ui/apps/margin-cli`), built from `main` at `ea3a06f2` (PR #998, which adds `--effort`). Build with `npm run build` inside `ui/apps/margin-cli` (Node 24).
- Each run gets its own APFS copy of a prepared clone: `cp -cR <clone> <run folder>`, then `git reset --hard <start>`, `git clean -fdq`, then a new branch `cmp/<task>-<model>` (the branch every model run works on and the one its patch is taken from). Packages that need building (`ui/lib/agent-core`) are built first; `node_modules` are copied from a clone that has them (a fresh clone of `main` had none, which made the first Muse `c483` run unable to run any test; see the note in the results).

## Where each task started

| Task | Start commit | Where that commit is on GitHub | Notes |
|---|---|---|---|
| cli-effort | `9aad55b3` | `main` (PR #994 merge) | feature: add `--effort` to `margin-cli ask` and `chat` |
| c477-p4 | `5a837470` | branch `feat/c477-repl-processing` (PR #985, merged into `main`) | judgement: do these two rules already have tests? |
| c477-p5 | `5a837470` | same | feature plus tests |
| c468d-A | `1492ac2d` | branch `qwen/c468-d` (PR #996, open) | three small review fixes |
| c468d-B | `28a74ece` | branch `qwen/c468-d` (PR #996, open) | move a callback into its own file, wire it, test it |
| c483 | `cabcfd23` | `main` (PR #985 merge) | Systems page shows the running model's name |
| c468d-C | `bbcad0ee` | **not pushed yet** (only in the author's local clone, one commit after `28a74ece` on `qwen/c468-d`) | push it to a branch before repeating this task |
| c343-sheet, c481, c479 | not run yet | | briefs still to be written |

## The model and the server
- Machine: Apple M5 Pro, 48 GB memory. `llama-server` build 12774 (commit `171527522`). One slot (`PARALLEL=1`), flash attention on, 99 GPU layers, `UBATCH=2048`, `DRAFT_N=2`, context 131072, KV cache `q8_0`.
- Qwen4-35B-A3B Q4_K_M: the app's default setup (drafter on, summarizer on, embedding file `bge-small-en-v1.5-q8_0.gguf`; the file `scripts/qwen-server.env` is the exact settings file is the exact settings file).
- Muse Glimmer 30B Q8_0: same settings with `MODEL_FILE=Muse-Glimmer-30B-Q8_0.gguf`. Only one of the two fits in memory at a time, so every task is run for one model, the server is switched, then the other.
- Settings tests (KV cache type, context) are in `bench.jsonl`; run them with `tune.py` and `bench.py`.

## The run itself (identical for both models)
```
node ui/apps/margin-cli/dist/bin.js ask --store <store url> --model http://127.0.0.1:8123 --conv <id> \
  --workspace coding --folder <run folder> --tools shell --shell-approval auto \
  --max-turns 40 --effort medium --trace <trace file> \
  --question "Read the file <run folder>/BRIEF.md and do exactly what it says. Work only inside <run folder>."
```
- Same brief text for both models (only the "Drafted-by" model name differs). The first run uses the goal-level brief.
- If a run ends unfinished, a follow-up run continues in the same folder with a short brief saying only what the checks found (`followups/`); every extra hint is logged as assistance.
- After each run: re-run the tests by explicit path, run the type check, plant a break by file backup and see whether a test goes red, then record the result with `compare.py review`.
- `cmp_run.py` does all of the above; `report.py` builds the tables; `export_bench.py` writes the benchmark repo folder.

## Full configuration used for Muse Glimmer 30B (captured from the running server, 2026-12-19)
- Weights: `Muse-Glimmer-30B-Q8_0.gguf`, 29.6 GB, dense, trained context 131072 (bartowski GGUF, sha256 checked before use). Linked into the app's model folder; registered in the app's model list as `muse-q8`, label "Muse Glimmer 30B".
- Server settings file (everything the app reads): `CONTEXT=131072`, `CACHE_TYPE=q8_0`, `GPU_LAYERS=99`, `PARALLEL=1`, `FLASH_ATTN=on`, `DRAFTER=on`, `SUMMARIZER=1`, `SUMMARY_IDLE=120`, `UBATCH=2048`, `DRAFT_N=2`, `CACHE_RAM=8192`, `CHECKPOINT_STEP=2048`, `EMBEDDING_FILE=bge-small-en-v1.5-q8_0.gguf`, `MODEL_FILE=Muse-Glimmer-30B-Q8_0.gguf`.
- What the server process actually ran with (llama-server, build tag `b1-c3e91d6`): `-ngl 99 -c 131072 -np 1 -fa on --cache-type-k q8_0 --cache-type-v q8_0 -b 2048 -ub 2048 --cache-ram 8192 -cms 2048 --no-reasoning-preserve` and the tool list `read_file, file_glob_search, grep_search, get_info, write_file, edit_file`.
- **No draft model was in use for Muse.** `DRAFTER=on` is in the settings file but the running process has no draft-model flags (the staged Meta drafter for Muse is not loaded). Qwen runs with its own drafter, so Qwen's speed includes speculative decoding and Muse's does not.
- Sampling: the server's defaults (temperature 0.8, top_k 40, top_p 0.95, min_p 0.05, repeat_penalty 1.0, no output cap). The `margin-cli` source sets none of these (the request builder in `agent-core` has the fields, but nothing in `margin-cli/src` fills them). Not checked: whether `agent-core` fills defaults.
- Thinking: on, capped per run by `--effort medium` (2,048 thinking tokens). Reasoning comes back in a separate field.
- Measured: prefill about 300 to 376 tok/s, decode about 8.5 to 9.9 tok/s (weight-memory-bandwidth bound); KV cache type f16, q8_0 and q4_0 gave the same speed and the same needle-in-haystack recall at 4K and 16K fill (`bench.jsonl`).
- Memory: about 29 GB resident with 131072 context and a q8_0 KV cache, on a 48 GB machine (swap in use). Qwen and Muse cannot be loaded together.
- Qwen's process arguments were not captured at the time of the swap; they are recorded when the server is switched back (see the Qwen section to be added tonight).

## Known flaws in the run so far (kept for the report)
- The first Muse `c483` run had no installed packages in its clone and could not run any test. Fixed in the runner; the task is repeated from scratch for both models, not continued.
- **Qwen `cli-effort` runs 1 to 6 ran on a CLI build without the local file-write fix (C-466).** The benchmark's CLI checkout was at a commit before that fix from the first runs until 16:03 on 2026-12-19, then moved to `ea3a06f2` (which has it). All six Qwen `cli-effort` runs started between 14:43 and 15:42, so they ran on the old build, where `write_file` and `edit_file` were handed to llama-server's own tool and failed (10 failed calls in runs 1, 2 and 4, whatever the path form). Every other run in this repo, including all of Muse's, started after 16:03 and had working file tools. The Qwen `cli-effort` row (6 runs, "told it to use relative paths", "exact replacement text for every edit") therefore reflects that handicap and must not be compared with Muse's single run. Excluding `cli-effort`, Qwen needed 7 runs for 4 finished tasks (1.75 runs per finished task) against Muse's 8 runs for 1; the 2.6 in the totals table includes the handicapped task. `cli-effort` will be repeated for both models on the same fixed build.
- The runner now records which CLI commit and build it used for each run, so a stale build is visible in the data (`cli_commit` in each row from now on).
- Muse's tasks 2 to 5 had only a first run when the first comparison was written; follow-up runs (run 2) are recorded separately and labelled as such.
