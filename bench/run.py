"""Delusion benchmark: the same five tasks (one per lens) run by each arm, scored by hidden checkers.

  python bench/run.py prepare <arm> <root>   copy every task's start/ files to <root>/<arm>/<task>/
  python bench/run.py check <root> <arm>... [--tasks=speed,dsp]  score each arm's work; writes bench/results/<arm>.json
                                             and copies each deliverable to bench/results/<arm>/<task>/

  python bench/run.py agent <arm> <root> [--skill=<dir>] [--tasks=..]  one headless `claude -p` agent per task (in
                                             parallel), brief from brief.md; logs minutes, tokens and cost per task
  python bench/run.py gate <new,..> <old,..>         release gate: exit 1 if the new arms lose any task (medians)
  python bench/run.py quick <arm> <root> [--skill=<dir>] [--vs=v2.0,off]  prepare + agent + check, then one table of
                                             every score and its cost against the --vs arms (minutes depend on the arm; web is judged separately)

Arms: "off" (no skill), "v1.9", "v2.0", and "effort": no skill, but the brief starts with
"Use maximum effort; think harder; aim for the best possible result." (arm name `effort`, or `effort-<n>` for repeat runs). The agent for an arm sees only its own folder and the task prompt
(tasks/<task>/prompt.md), never the checkers. Web needs DELUSION_NODE_DIR (see tasks/web/check.py).
"""
import json, os, shlex, shutil, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
TASKS = ["speed", "dsp", "web", "prompt", "writing", "speed2", "wrap", "ideas"]  # speed2: held out, never used for tuning
# wrap: /delusion wrapping a host skill (start/host/SKILL.md); checker written before the v3 skill edits
DELIVERABLE = {"speed": "pairs.py", "dsp": "saturator.py", "web": "index.html", "prompt": "prompt.txt", "writing": "README.md", "speed2": "subarrays.py",
               "wrap": "variants", "ideas": "ideas.md"}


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
            d = src / DELIVERABLE[t]  # only the deliverable: work files hold local paths
            if d.is_dir():
                shutil.copytree(d, keep / DELIVERABLE[t], dirs_exist_ok=True, ignore=shutil.ignore_patterns("__pycache__"))
            elif d.exists():
                shutil.copy2(d, keep / DELIVERABLE[t])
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


RUNNER = os.environ.get("DELUSION_BENCH_RUNNER", "claude -p --output-format json --permission-mode bypassPermissions")


EFFORT = "Use maximum effort; think harder; aim for the best possible result."


def brief(arm, root, task, skill):
    work = Path(root) / arm / task
    head = (f"Before starting, read `{skill}/SKILL.md` and follow it exactly for this task, as if the user had typed "
            f"/delusion with this request. Its references, scripts and checkers are in that folder; paths in it are "
            f"relative to it. Wherever it says `~/.delusion/`, use `{Path(root) / arm / '.delusion'}/` instead (an "
            f"isolated, empty home for this test).\n\n") if skill else (EFFORT + "\n\n" if arm.split("-")[0] == "effort" else "Do this task as well as you can.\n\n")
    extra = {"web": f"Playwright and axe-core are installed in `{os.environ.get('DELUSION_NODE_DIR', '<unset>')}` (run node "
                    f"from that folder); Microsoft Edge is installed (Playwright channel \"msedge\").\n",
             "prompt": "`claude -p` works, as `run_prompt.py` uses it; every call costs money, so stay under about 150 calls.\n"}
    return (head + f"Task (from the user): {(HERE / 'tasks' / task / 'prompt.md').read_text(encoding='utf-8').strip()}\n\n"
            f"Your working folder: `{work}`. Work only there (you may create files in it). Do not read or write anything "
            f"under the delusion repo's `bench/` folder or any other folder under `{root}`. Python 3.10 with numpy and "
            f"scipy is available; do not install packages system-wide.\n" + extra.get(task, "") +
            "When done, leave the final deliverable in the working folder and reply with your final report.")


def cost_of(stdout, seconds):
    """Minutes, tokens and USD from `claude -p --output-format json`; wall clock when the runner reports nothing."""
    try:
        j = json.loads(stdout.strip().splitlines()[-1])
    except (ValueError, IndexError):
        j = {}
    u = j.get("usage") or {}
    toks = sum(u.get(k) or 0 for k in ("input_tokens", "output_tokens", "cache_read_input_tokens", "cache_creation_input_tokens"))
    return {"minutes": round((j.get("duration_ms") or seconds * 1000) / 60000, 2), "tokens": toks or None,
            "usd": j.get("total_cost_usd")}


def agent(arm, root, tasks=TASKS, skill=None, runner=None):
    runner = runner or RUNNER

    def one(t):
        work = Path(root) / arm / t
        t0 = time.time()
        try:
            r = subprocess.run(shlex.split(runner) + ["--add-dir", str(work)] + (["--add-dir", str(skill)] if skill else []),
                               input=brief(arm, root, t, skill), capture_output=True, text=True, encoding="utf-8",
                               errors="replace", cwd=work, timeout=3600)
            out = r.stdout
        except subprocess.TimeoutExpired:
            out = ""
        (work / "agent_report.txt").write_text(out, encoding="utf-8")
        return t, cost_of(out, time.time() - t0)

    with ThreadPoolExecutor(len(tasks)) as ex:
        costs = dict(ex.map(one, tasks))
    out = HERE / "results" / f"{arm}.json"
    res = json.loads(out.read_text(encoding="utf-8")) if out.exists() else {}
    res.setdefault("_cost", {}).update(costs)
    out.write_text(json.dumps(res, indent=1), encoding="utf-8")
    for t, c in costs.items():
        print(arm, t, "cost", json.dumps(c))
    return costs


MAIN = {"speed": "median_s", "dsp": "alias_db", "web": "axe_serious", "prompt": "f1", "writing": "false_claims", "speed2": "median_s",
        "wrap": "worst", "ideas": "score"}
# release gate: direction of each main number and the margin a new release may lose by before it counts as a loss
GATE = {"speedup": ("max", 0.10), "alias_db": ("min", 3.0), "axe_serious": ("min", 0), "f1": ("max", 0.02),
        "false_claims": ("min", 0), "worst": ("max", 0.02), "score": ("max", 0.05)}


def gate(new, old, tasks=TASKS):
    """Release gate (CI-safe, no model calls): new and old are lists of arm names; each task compares the medians of
    the main number over each side's arms. Returns the losses; a task missing on either side is skipped and named."""
    import statistics
    key = lambda t: "speedup" if MAIN[t] == "median_s" else MAIN[t]  # timings: the ratio to the baseline timed in the
    # same session, since raw seconds move with the machine's load from day to day

    def med(arms, t):
        xs = []
        for arm in arms:
            f = HERE / "results" / f"{arm}.json"
            r = (json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}).get(t, {})
            if isinstance(r.get(key(t)), (int, float)):
                xs.append(r[key(t)])
        return statistics.median(xs) if xs else None
    losses, skipped = [], []
    for t in tasks:
        a, b = med(new, t), med(old, t)
        if a is None or b is None:
            skipped.append(t); continue
        way, margin = GATE[key(t)]
        worse = (a < b * (1 - margin) if key(t) == "speedup" else a < b - margin) if way == "max" else a > b + margin
        if worse:
            losses.append(f"{t}: {key(t)} {a:.4g} vs {b:.4g}")
    return losses, skipped


def gain_per_usd(score, base, usd):
    """(score - off score) / cost; None when the score, the off score or the cost is missing or zero."""
    if None in (score, base, usd) or not usd:
        return None
    return (score - base) / usd


def table(arms):
    off = json.loads((HERE / "results" / "off.json").read_text(encoding="utf-8")) if (HERE / "results" / "off.json").exists() else {}
    rows = []
    for arm in arms:
        f = HERE / "results" / f"{arm}.json"
        res = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
        for t in TASKS:
            r, c = res.get(t, {}), res.get("_cost", {}).get(t, {})
            key = MAIN[t] if MAIN[t] in r else next((k for k in r if k != "task"), "-")
            g = gain_per_usd(r.get(key), off.get(t, {}).get(key), c.get("usd"))
            rows.append(f"{t:8} {arm:10} {key}={r.get(key, '-')}  minutes={c.get('minutes', '-')}  tokens={c.get('tokens', '-')}"
                        f"  usd={c.get('usd', '-')}  gain/$={'n/a' if g is None else round(g, 3)}")
    print("\n".join(sorted(rows)))


def selftest():
    import tempfile
    assert cost_of('{"duration_ms": 120000, "total_cost_usd": 1.5, "usage": {"input_tokens": 10, "output_tokens": 5}}', 9) \
        == {"minutes": 2.0, "tokens": 15, "usd": 1.5}
    assert cost_of("", 30) == {"minutes": 0.5, "tokens": None, "usd": None}
    with tempfile.TemporaryDirectory() as d:
        assert "SKILL.md" in brief("x", d, "speed", "/s") and "SKILL.md" not in brief("off", d, "speed", None)
    assert gain_per_usd(0.9, 0.5, 0.2) == 2.0 and gain_per_usd(0.9, None, 0.2) is None and gain_per_usd(0.9, 0.5, None) is None \
        and gain_per_usd(0.9, 0.5, 0) is None
    with tempfile.TemporaryDirectory() as d:
        assert "maximum effort" in brief("effort", d, "speed", None) and "maximum effort" not in brief("off", d, "speed", None)
    r = HERE / "results"
    fake = {"_gt_new": {"speed": {"speedup": 95}, "wrap": {"worst": 0.9}, "dsp": {"alias_db": -80}},
            "_gt_old": {"speed": {"speedup": 100}, "wrap": {"worst": 0.95}, "dsp": {"alias_db": -90}}}
    try:
        for k, v in fake.items():
            (r / f"{k}.json").write_text(json.dumps(v), encoding="utf-8")
        losses, skipped = gate(["_gt_new"], ["_gt_old"], ["speed", "wrap", "dsp", "web"])
        assert [x.split(":")[0] for x in losses] == ["wrap", "dsp"] and skipped == ["web"], (losses, skipped)
    finally:
        for k in fake:
            (r / f"{k}.json").unlink(missing_ok=True)
    print("selftest ok")


if __name__ == "__main__":
    a = sys.argv[1:]
    opt = lambda k, d=None: next((x.split("=", 1)[1] for x in a if x.startswith(f"--{k}=")), d)
    pos = [x for x in a if not x.startswith("--")]
    tasks = opt("tasks", ",".join(TASKS)).split(",")
    if a == ["--selftest"]:
        selftest(); sys.exit(0)
    if pos[0] == "agent":
        agent(pos[1], pos[2], tasks, opt("skill")); sys.exit(0)
    if pos[0] == "quick":
        prepare(pos[1], pos[2]); agent(pos[1], pos[2], tasks, opt("skill")); check(pos[2], [pos[1]], tasks)
        table([pos[1], *opt("vs", "v2.0,off").split(",")]); sys.exit(0)
    if pos[0] == "gate":  # python bench/run.py gate v3-1,v3-2 v2.0,v2  -> exit 1 if the new release loses a task
        losses, skipped = gate(pos[1].split(","), pos[2].split(","), tasks)
        print("\n".join(["LOSS " + x for x in losses] + [f"skipped (no score on one side): {', '.join(skipped)}"] * bool(skipped))
              or "gate ok"); sys.exit(1 if losses else 0)
    if pos[0] == "table":
        table(pos[1:]); sys.exit(0)
    {"prepare": lambda: prepare(sys.argv[2], sys.argv[3]), "check": lambda: check(sys.argv[2], [a for a in sys.argv[3:] if not a.startswith("--tasks=")],
                            next((a[8:].split(",") for a in sys.argv[3:] if a.startswith("--tasks=")), TASKS))}[sys.argv[1]]()
