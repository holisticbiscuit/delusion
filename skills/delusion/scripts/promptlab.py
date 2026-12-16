"""Prompt lab: score a prompt on test cases, several runs each, the way production calls the model.

Usage:
  python promptlab.py prompt.txt cases.json --scorer scorer.py [--reps 3] [--jobs 6] [--split dev|test|all]
                      [--runner "claude -p --model haiku --tools '' --system-prompt '' --no-session-persistence"]
  python promptlab.py --selftest

prompt.txt: the prompt; every {name} is replaced by the case's field of that name (strings only).
cases.json: a list of objects. Optional "split": "dev" or "test" (default dev). Tune on dev; look at test once, at the end.
scorer.py:  defines score(output: str, case: dict) -> float in [0, 1].
runner:     a shell command that reads the filled prompt on stdin and prints the model's answer.

Prints JSON: mean, sd over runs of the per-run mean, worst case, per-case means. A prompt that is great once and bad
twice loses: compare candidates on mean AND worst case, and re-run the winner on fresh cases before you report it.
"""
import argparse, importlib.util, json, shlex, statistics, subprocess, sys
from concurrent.futures import ThreadPoolExecutor

RUNNER = "claude -p --model haiku --tools '' --system-prompt '' --strict-mcp-config --setting-sources '' --no-session-persistence"


def fill(prompt, case):
    for k, v in case.items():
        if isinstance(v, str):
            prompt = prompt.replace("{" + k + "}", v)
    return prompt


def call(runner, text):
    try:
        r = subprocess.run(shlex.split(runner, posix=True), input=text, capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=300)
        return r.stdout
    except subprocess.TimeoutExpired:
        return ""


def lab(prompt, cases, score, runner=RUNNER, reps=3, jobs=6):
    jobs_list = [(i, r) for i in range(len(cases)) for r in range(reps)]
    with ThreadPoolExecutor(jobs) as ex:
        outs = list(ex.map(lambda ir: call(runner, fill(prompt, cases[ir[0]])), jobs_list))
    s = {}
    for (i, r), o in zip(jobs_list, outs):
        try:
            v = float(score(o, cases[i]))
        except Exception:  # a scorer crash on odd output is a zero, not a lab crash
            v = 0.0
        s.setdefault(i, [0.0] * reps)[r] = v
    per_case = [statistics.mean(s[i]) for i in range(len(cases))]
    per_run = [statistics.mean(s[i][r] for i in range(len(cases))) for r in range(reps)]
    return {"mean": statistics.mean(per_case), "sd_runs": statistics.pstdev(per_run), "worst_case": min(per_case),
            "per_case": [round(v, 3) for v in per_case], "n_cases": len(cases), "reps": reps,
            "samples": {i: outs[i * reps][:400] for i in range(len(cases))}}


def load_scorer(path):
    spec = importlib.util.spec_from_file_location("scorer", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.score


def selftest():
    py = shlex.quote(sys.executable)
    echo = f"{py} -c \"import sys; t=sys.stdin.read(); print('YES' if 'apple' in t else 'NO')\""
    cases = [{"word": "apple", "want": "YES"}, {"word": "pear", "want": "NO"}]
    res = lab("Is it {word}?", cases, lambda o, c: o.strip() == c["want"], runner=echo, reps=2, jobs=2)
    assert res["mean"] == 1.0 and res["worst_case"] == 1.0, res
    res = lab("Is it {word}? apple", cases, lambda o, c: o.strip() == c["want"], runner=echo, reps=2, jobs=2)
    assert res["mean"] == 0.5 and res["worst_case"] == 0.0, res
    print("selftest ok")


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        selftest(); sys.exit(0)
    ap = argparse.ArgumentParser()
    ap.add_argument("prompt"); ap.add_argument("cases"); ap.add_argument("--scorer", required=True)
    ap.add_argument("--reps", type=int, default=3); ap.add_argument("--jobs", type=int, default=6)
    ap.add_argument("--split", default="dev", choices=["dev", "test", "all"]); ap.add_argument("--runner", default=RUNNER)
    a = ap.parse_args()
    cases = json.load(open(a.cases, encoding="utf-8"))
    if a.split != "all":
        cases = [c for c in cases if c.get("split", "dev") == a.split]
    print(json.dumps(lab(open(a.prompt, encoding="utf-8").read(), cases, load_scorer(a.scorer), a.runner, a.reps, a.jobs)))
