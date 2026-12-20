#!/usr/bin/env python3
"""Assemble the benchmark repo folder `coding-compare/` from the store (rerunnable): export_bench.py TARGET_REPO_DIR
Copies scripts, tasks, briefs, results, bench rows, report.md; traces with the home folder replaced by ~; one patch per run (Muse: diff of its clone against the task's start;
Qwen: the commits of its branch against the same start)."""
import json, re, shutil, subprocess, sys
from pathlib import Path

HERE = Path(__file__).parent
HOME = str(Path.home())


def _git(key: str) -> str:
    return subprocess.run(["git", "config", "--global", key], capture_output=True, text=True).stdout.strip()


# the person's folder name, git name and email come from the machine at run time, so this file never holds them
IDENTITY = [(_git("user.email"), "owner@example.invalid"), (_git("user.name"), "the owner"), (Path.home().name, "user")]
W = Path.home() / "w"
dest = Path(sys.argv[1]) if "--root" in sys.argv else Path(sys.argv[1]) / "coding-compare"  # --root: write at the top of a dedicated repo
for sub in ("scripts", "tasks", "runs", "traces"):
    (dest / sub).mkdir(parents=True, exist_ok=True)
subprocess.run([sys.executable, str(HERE / "report.py")], check=True, capture_output=True)
for f in ("compare.py", "cmp_run.py", "report.py", "export_bench.py"):
    shutil.copyfile(HERE / f, dest / "scripts" / f)
for f in ("results.jsonl", "tasks.json", "report.md"):
    shutil.copyfile(HERE / f, dest / f)
shutil.copyfile(HERE / "REPLICATE.md", dest / "REPLICATE.md")
shutil.copyfile(HERE / "backups" / "server.env.QWEN-original", dest / "scripts" / "qwen-server.env")
(shutil.copyfile(HERE / "backups" / "README.md", dest / "scripts" / "HOW-TO-GO-BACK-TO-QWEN.md"))


def clean(text: str) -> str:
    text = text.replace(HOME, "~")
    for value, repl in IDENTITY:
        if value:
            text = re.sub(re.escape(value), repl, text, flags=re.I)
    return text


tasks = json.load(open(HERE / "tasks.json"))["tasks"]
recorded = {(json.loads(l)["task"], json.loads(l)["model"]) for l in (HERE / "results.jsonl").read_text().splitlines() if l.strip()}
for t in tasks:
    b = W / t["brief"] if "/" in t["brief"] or t["brief"].startswith("BRIEF") else None
    if b and b.exists():
        (dest / "tasks" / f"{t['id']}.brief.md").write_text(clean(b.read_text()))
for f in (HERE / "traces").glob("*.jsonl"):
    (dest / "traces" / f.name).write_text(clean(f.read_text(errors="replace")))
for t in tasks:
    clone = W / "cmp" / f"{t['id']}-muse-r1"
    d = dest / "runs" / t["id"]
    if clone.exists():
        d.mkdir(parents=True, exist_ok=True)
        start = subprocess.run(["git", "-C", str(clone), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
        tracked = subprocess.run(["git", "-C", str(clone), "diff", "HEAD"], capture_output=True, text=True).stdout
        new = subprocess.run(["git", "-C", str(clone), "ls-files", "--others", "--exclude-standard"], capture_output=True, text=True).stdout.split()
        extra = ""
        for n in new:
            if n.startswith("BRIEF") or n.endswith(".bak"):
                continue
            extra += subprocess.run(["git", "-C", str(clone), "diff", "--no-index", "/dev/null", n], capture_output=True, text=True).stdout
        (d / "muse-run1.patch").write_text(clean(tracked + extra))
QWEN = {  # task -> (clone, start, branch tip)
    "cli-effort": ("q3", "9aad55b3", "qwen/cli-effort"), "c477-p5": ("q3", "5a837470", "1fb892f4"),
    "c468d-A": ("q1", "1492ac2d", "28a74ece"), "c468d-B": ("q1", "28a74ece", "bbcad0ee"),
}
for task, (clone, start, tip) in QWEN.items():
    p = subprocess.run(["git", "-C", str(W / clone), "diff", start, tip, "--", "."], capture_output=True, text=True).stdout
    if p:
        d = dest / "runs" / task
        d.mkdir(parents=True, exist_ok=True)
        (d / "qwen-final.patch").write_text(clean(p))
(dest / "README.md").write_text("""> To repeat the experiment, start with `REPLICATE.md` (start commits, branches, server settings, the exact command).

# margin-bench-coding-models: Muse Glimmer 30B vs Qwen4-35B-A3B on Margin's own coding tasks

Owner request, 2026-12-19: do every task with both local models, store everything, write an article from it.

- `report.md`: generated tables (per task, totals, every run, settings). `results.jsonl`: one row per run (measured from its trace). - `tasks.json` and `tasks/*.brief.md`: the ten tasks, start commit and the goal-level brief given to both models.
- `runs/<task>/`: what each model produced (`muse-run1.patch`: Muse's first run against the start commit, including new files; `qwen-final.patch`: Qwen's final committed branch against the same start).
- `traces/`: the margin-cli trace of every run (home folder, name and email scrubbed).
- `scripts/`: `cmp_run.py` (one run the same way every time), `compare.py` (store and review), `report.py`, `export_bench.py` (this folder).

Protocol: same brief text, same start commit, same turn limit (40), `--effort medium`, one clean clone per model; the first run uses the goal-level brief; after a failed run only what the failure showed is added and logged as assistance; the outcome is the coordinator's own re-run of the tests plus planted breaks. Compared branches are not merged.

Sibling repos: `margin-bench-serving-settings` (context size, KV cache type, weights vs speed and recall) and `margin-memory-bench` (memory retrieval).
""")
print("exported to", dest, "|", len(list((dest / 'traces').glob('*'))), "traces,", len(list((dest / 'runs').glob('*/*'))), "patches")
