"""Delusion benchmark: the same five tasks (one per lens) run by each arm, scored by hidden checkers.

  python bench/run.py prepare <arm> <root>   copy every task's start/ files to <root>/<arm>/<task>/
  python bench/run.py check <root> <arm>... [--tasks=speed,dsp]  score each arm's work; writes bench/results/<arm>.json
                                             and copies each deliverable to bench/results/<arm>/<task>/

Arms: "off" (no skill), "v1.9", "v2.0". The agent for an arm sees only its own folder and the task prompt
(tasks/<task>/prompt.md), never the checkers. Web needs DELUSION_NODE_DIR (see tasks/web/check.py).
"""
import json, shutil, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
TASKS = ["speed", "dsp", "web", "prompt", "writing"]
DELIVERABLE = {"speed": "pairs.py", "dsp": "saturator.py", "web": "index.html", "prompt": "prompt.txt", "writing": "README.md"}


def prepare(arm, root):
    for t in TASKS:
        dst = Path(root) / arm / t
        if dst.exists():
            sys.exit(f"{dst} exists; pick a fresh root")
        shutil.copytree(HERE / "tasks" / t / "start", dst)
        print(dst)


def check(root, arms, tasks=TASKS):
    for arm in arms:
        out = HERE / "results" / f"{arm}.json"
        res = json.loads(out.read_text(encoding="utf-8")) if out.exists() else {}  # keep tasks scored earlier
        for t in tasks:
            src = Path(root) / arm / t
            keep = HERE / "results" / arm / t
            keep.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src / DELIVERABLE[t], keep / DELIVERABLE[t])  # only the deliverable: work files hold local paths
            args = [sys.executable, str(HERE / "tasks" / t / "check.py"), str(src)]
            if t == "web":
                args.append(str(HERE / "results" / arm / "shots"))
            r = subprocess.run(args, capture_output=True, text=True, encoding="utf-8")
            try:
                res[t] = json.loads(r.stdout.strip().splitlines()[-1])
                res[t].pop("url", None)
            except (ValueError, IndexError):
                res[t] = {"task": t, "error": (r.stderr or r.stdout)[-2000:]}
            print(arm, t, json.dumps(res[t])[:300])
        out.write_text(json.dumps(res, indent=1), encoding="utf-8")


if __name__ == "__main__":
    {"prepare": lambda: prepare(sys.argv[2], sys.argv[3]), "check": lambda: check(sys.argv[2], [a for a in sys.argv[3:] if not a.startswith("--tasks=")],
                            next((a[8:].split(",") for a in sys.argv[3:] if a.startswith("--tasks=")), TASKS))}[sys.argv[1]]()
