#!/usr/bin/env python3
"""Run one task with one model the same way every time, record the measured run (outcome 'unreviewed'; I review it afterwards with `compare.py review`).
  cmp_run.py TASK MODEL RUN [--turns 40] [--brief FILE]
Prepares ~/w/cmp/TASK-MODEL-rRUN as an APFS clone of the task's repo clone reset to the start commit, builds the listed packages, writes the brief as BRIEF.md
(Drafted-by name swapped for the model), launches margin-cli ask with --effort medium on the model on :8123 and records the trace, wall time and a patch of what changed."""
import json, os, re, shutil, subprocess, sys, time
from pathlib import Path

HERE = Path(__file__).parent
W = Path.home() / "w"
SC = Path("/private/tmp/claude-501/s/718752640564/scratchpad")
CLI = Path.home() / "Documents/Github/llama-ui-lab-wt/cli-main/ui/apps/margin-cli/dist/bin.js"
LABEL = {"qwen": "Qwen4", "muse": "Muse Glimmer 30B"}
REPOS = {"q1": W / "q1", "q3": W / "q3", "main": W / "q4", "c343-s7": Path.home() / "Documents/Github/llama-ui-lab-wt/c343-s7"}
ENVX = {**os.environ, "PATH": "/opt/homebrew/opt/node@24/bin:" + os.environ["PATH"]}

task_id, model, run = sys.argv[1], sys.argv[2], int(sys.argv[3])
# The CLI checkout must contain the local file-write fix (C-466, ce4ccb98): a build without it hands write_file/edit_file to llama-server's own tool and every write fails
# (this handicapped the first six Qwen cli-effort runs). Refuse to run on such a build, and print the commit so the run record can carry it.
CLI_REPO = CLI.parents[3]
cli_commit = subprocess.run(["git", "-C", str(CLI_REPO), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
has_fix = subprocess.run(["git", "-C", str(CLI_REPO), "merge-base", "--is-ancestor", "ce4ccb98", "HEAD"]).returncode == 0
assert has_fix, f"the CLI checkout ({cli_commit[:8]}) lacks the C-466 file-write fix: update it and rebuild before running"
print("cli_commit=" + cli_commit)
turns = int(sys.argv[sys.argv.index("--turns") + 1]) if "--turns" in sys.argv else 40
brief_override = sys.argv[sys.argv.index("--brief") + 1] if "--brief" in sys.argv else None
followup = sys.argv[sys.argv.index("--followup") + 1] if "--followup" in sys.argv else None  # continue in the previous run's clone with a follow-up brief
task = next(t for t in json.load(open(HERE / "tasks.json"))["tasks"] if t["id"] == task_id)
brief_path = Path(followup or brief_override or (W / task["brief"] if "/" in task["brief"] else W / task["brief"]))
assert brief_path.exists(), f"brief missing: {brief_path}"
dest = W / "cmp" / (f"{task_id}-{model}-r1" if followup else f"{task_id}-{model}-r{run}")
if dest.exists() and not followup:
    sys.exit(f"{dest} exists")
if followup and not dest.exists():
    sys.exit(f"no earlier clone {dest}")
dest.parent.mkdir(exist_ok=True)
if not followup:
    subprocess.run(["cp", "-cR", str(REPOS[task["repo"]]), str(dest)], check=True)
start = task["start"]
if start == "origin/main":
    gh = subprocess.run(["git", "-C", str(Path.home() / "Documents/Github/llama-ui-lab"), "remote", "get-url", "origin"], capture_output=True, text=True).stdout.strip()
    subprocess.run(["git", "-C", str(dest), "fetch", "-q", gh, "main"], check=True)
    start = subprocess.run(["git", "-C", str(dest), "rev-parse", "FETCH_HEAD"], capture_output=True, text=True).stdout.strip()
if not followup:
    subprocess.run(["git", "-C", str(dest), "reset", "-q", "--hard", start], check=True)
    subprocess.run(["git", "-C", str(dest), "clean", "-fdq"], check=True)
    subprocess.run(["git", "-C", str(dest), "checkout", "-q", "-B", f"cmp/{task_id}-{model}"], check=True)
for pkg in ("ui/apps/chat", "ui/apps/margin-cli", "ui/lib/agent-core", "ui/lib/harness"):  # clones of main have no installed packages: copy them from the clone that does (same lockfile family)
    if not (dest / pkg / "node_modules").exists() and (W / "q1" / pkg / "node_modules").exists():
        subprocess.run(["cp", "-cR", str(W / "q1" / pkg / "node_modules"), str(dest / pkg / "node_modules")], check=True)
for b in ([] if followup else task.get("build", [])):
    subprocess.run(["npm", "run", "build"], cwd=dest / b, env=ENVX, capture_output=True, check=True)
text = brief_path.read_text().replace("Drafted-by: Qwen4 (margin-cli)", f"Drafted-by: {LABEL[model]} (margin-cli)").replace("$HOME/w/q1", ".").replace("$HOME/w/q3", ".")
(dest / ("BRIEF-followup.md" if followup else "BRIEF.md")).write_text(text)
url = (SC / "curl-url2").read_text().strip()
base = f"{task_id}-{model}-r{run}"
trace, out, startf = SC / f"cmp-{base}-trace.jsonl", SC / f"cmp-{base}.out", SC / f"cmp-{base}.start"
startf.write_text(str(int(time.time())))
cmd = ["timeout", "1800", "node", str(CLI), "ask", "--store", url, "--model", "http://127.0.0.1:8123", "--conv", f"cmp-{base}", "--workspace", "coding", "--folder", str(dest),
       "--tools", "shell", "--shell-approval", "auto", "--max-turns", str(turns), "--effort", "medium", "--trace", str(trace),
       "--question", f"Read the file {dest}/{'BRIEF-followup.md' if followup else 'BRIEF.md'} and do exactly what it says. Work only inside {dest}."]
with open(out, "w") as f:
    subprocess.run(cmd, stdout=f, stderr=subprocess.STDOUT, env=ENVX)
patch = subprocess.run(["git", "-C", str(dest), "diff", start], capture_output=True, text=True).stdout
untracked = subprocess.run(["git", "-C", str(dest), "ls-files", "--others", "--exclude-standard"], capture_output=True, text=True).stdout.split()
head = subprocess.run(["git", "-C", str(dest), "log", "--oneline", f"{start}..HEAD"], capture_output=True, text=True).stdout.strip()
(SC / f"cmp-{base}.patch").write_text(patch)
subprocess.run([sys.executable, str(HERE / "compare.py"), "add", "--task", task_id, "--title", task["title"], "--model", model, "--run", str(run), "--trace", str(trace), "--start", str(startf),
                "--outcome", "unreviewed", "--notes", f"clone {dest.name}; commits since start: {len(head.splitlines())}; untracked: {len([u for u in untracked if not u.startswith('BRIEF')])}"])
