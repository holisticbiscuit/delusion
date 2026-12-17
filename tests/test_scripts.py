"""Smoke tests: run each CLI as a subprocess in a clean temp dir, no PYTHONIOENCODING, and check exit + no traceback.
Run: python tests/test_scripts.py   (exit 1 on any failure)"""
import os, subprocess, sys, tempfile

S = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "skills", "delusion", "scripts")
S = os.path.normpath(S)


def run(script, args, cwd, home, want=(0,)):
    env = {k: v for k, v in os.environ.items() if k not in ("PYTHONIOENCODING", "PYTHONUTF8")}
    env["DELUSION_HOME"] = home
    r = subprocess.run([sys.executable, os.path.join(S, script)] + args, cwd=cwd, env=env,
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    assert "Traceback" not in r.stderr, f"traceback:\n{r.stderr}"
    assert r.returncode in want, f"exit {r.returncode} not in {want}\n{r.stdout}\n{r.stderr}"
    return r


def w(cwd, name, text):
    with open(os.path.join(cwd, name), "w", encoding="utf-8") as f:
        f.write(text)


def t_scores_empty(c, h): run("wins.py", ["scores"], c, h)
def t_scores_no_score(c, h):
    for i in range(3):
        run("wins.py", ["add", "--lens", "speed", "--task", f"t{i}", "--won", "a", "--lost", "b", "--gain", "2x"], c, h)
    run("wins.py", ["scores"], c, h)
def t_show(c, h): run("wins.py", ["show", "--lens", "x"], c, h)
def t_moves(c, h): run("wins.py", ["moves"], c, h)
def t_walls(c, h): run("wins.py", ["walls", "--lens", "x"], c, h)
def t_kinds(c, h): run("wins.py", ["kinds", "--lens", "ideas"], c, h)
def t_export(c, h): run("wins.py", ["export", "--out", "e.md"], c, h)
def t_state(c, h): run("kit.py", ["state"], c, h)
def t_state_set(c, h): run("kit.py", ["state", "round=1", "best=5"], c, h)
def t_history(c, h): run("kit.py", ["history"], c, h)
def t_history_html(c, h):
    run("kit.py", ["state", "round=1", "best=5"], c, h)
    run("kit.py", ["history", "--html", "r.html"], c, h)
    assert "<svg" in open(os.path.join(c, "r.html"), encoding="utf-8").read(), "no <svg in r.html"
def t_stop(c, h): run("kit.py", ["stop"], c, h)
def t_estimate(c, h): run("kit.py", ["estimate", "--tier", "quick"], c, h)
def t_verify(c, h): run("kit.py", ["verify"], c, h, want=(1,))
def t_doctor(c, h): run("kit.py", ["doctor"], c, h, want=(0, 1))
def t_compare(c, h):
    w(c, "somefile", "hello\n")
    run("kit.py", ["bank", "a", "x 1", "somefile"], c, h)
    d = os.path.join(c, ".delusion", "checkpoints")
    run("kit.py", ["compare", os.path.join(d, sorted(os.listdir(d))[0])], c, h)
def t_steps(c, h):
    w(c, "rep.txt", "| Steps | a: done; b: skipped |\nVerdict: MISSED (x)\n")
    run("check_report.py", ["--steps", "rep.txt"], c, h)
def t_false_hit(c, h):
    w(c, "rep.txt", "| Steps | a: done; b: skipped |\nVerdict: HIT\n")
    w(c, "log.txt", "x\n")
    run("check_report.py", ["rep.txt", "log.txt"], c, h, want=(1,))
def t_lock_end_to_end(c, h):  # kit.py lock and check_report.py must agree on paths and hashes
    w(c, "chk.py", "print(1)\n")
    w(c, "rep.txt", "| Steps | a: done |\nVerdict: MISSED (x)\n")
    w(c, "log.txt", "x\n")
    run("kit.py", ["lock", "chk.py"], c, h)
    run("kit.py", ["verify"], c, h)
    r = run("check_report.py", ["rep.txt", "log.txt"], c, h)
    assert "CHECKER CHANGED" not in r.stdout, r.stdout
    with open(os.path.join(c, "chk.py"), "w", encoding="utf-8", newline="") as f:
        f.write("print(1)\r\n")  # line endings only: not a change
    run("check_report.py", ["rep.txt", "log.txt"], c, h)
    w(c, "chk.py", "print(2)\n")
    r = run("check_report.py", ["rep.txt", "log.txt"], c, h, want=(1,))
    assert "CHECKER CHANGED" in r.stdout, r.stdout
    run("kit.py", ["verify"], c, h, want=(1,))
def t_bias(c, h):
    w(c, "v.txt", "p AB A\np BA A\n")
    run("judge.py", ["bias", "--votes", "v.txt"], c, h)


if __name__ == "__main__":
    bad = 0
    for name, fn in sorted((k, v) for k, v in globals().items() if k.startswith("t_")):
        with tempfile.TemporaryDirectory() as c, tempfile.TemporaryDirectory() as h:
            try:
                fn(c, h)
                print("ok   ", name)
            except AssertionError as e:
                bad += 1
                print("FAIL ", name, "-", str(e)[:600])
    sys.exit(1 if bad else 0)
