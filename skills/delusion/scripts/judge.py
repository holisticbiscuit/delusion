"""Fresh eyes without subagents: blind judges, a critic and a red team, each a separate headless model call.

  python judge.py pair    --goal "<user's goal>" --axes "<what counts>" A_path[,A2..] B_path[,B2..] [--evidence p ...]
                          [--name final-vs-orig] [--judges 3] [--votes votes.txt] [--runner2 "<another model's CLI>"]
                          [--one-family] [--human]
  python judge.py bias    --votes votes.txt
  python judge.py critic  --goal "..." path [--evidence p ...]
  python judge.py redteam --goal "..." --attacks "<lens attack list>" path [--evidence p ...]
  python judge.py user    --goal "..." --persona "<the real audience>" path [--evidence p ...]
  python judge.py --selftest

Each call is a fresh context that sees only the paths you pass (files are read with the Read tool, images
included). pair runs every judge in both orders, appends `<name> <order> <winner>` lines to the votes file and
prints the tally from kit.py: a version wins only with a majority in both orders. Default runner: Claude Code's
`claude -p --model sonnet`; any CLI that reads a prompt on stdin works (--runner "..."); a runner that is not
`claude` gets the text files inlined in its prompt. --runner2 adds a second model family: each family judges both
orders, and if the two verdicts differ the pair is a tie.

  Early stop: with --judges >= 3 the judges run in waves (2 per order first); once the votes so far already give the
  same side a majority of --judges in both orders, the rest are skipped. Result: `calls`, `early_stop`.
  Reasons: `reasons` = up to 6 distinct second lines (the judges' biggest reason), for the report.
  Position bias: `first_shown_rate` = share of valid votes for the version shown first; each pair appends
  `<runner-name> <picks-first> <valid>` to `<votes>.bias`. `bias --votes votes.txt` sums per runner and prints
  `WARN position bias` for a runner with more than 60% first-shown picks over >= 10 votes.
  --human: you are the judge. Prints the files as X and Y (order random, both orders asked, 2 prompts), asks
  `X or Y? `, records the votes like a model's. No runner is called.
  --runner2 missing and no --one-family: `codex` on PATH becomes the second family automatically (codex exec, read-only
  sandbox), announced on stderr; if it gives no valid votes, family 1 stands alone with a warning. --one-family skips it.
  Every command ends with `judge calls: <n>, ~<tokens> tokens (chars/4 estimate)` on stderr; pair results carry
  `tokens_est`.
"""
import argparse, os, random, re, shlex, shutil, subprocess, sys, threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kit  # noqa: E402

RUNNER = ("claude -p --model sonnet --tools Read --strict-mcp-config --setting-sources '' "
          "--no-session-persistence --permission-mode bypassPermissions")


def inline(paths, limit=200_000):
    """For runners without a Read tool: the text of each file, so the prompt carries what it names."""
    out = []
    for p in paths:
        try:
            t = Path(p).read_text(encoding="utf-8")
            out.append(f"--- {os.path.abspath(p)} ---\n{t[:limit]}")
        except (OSError, UnicodeDecodeError):
            out.append(f"--- {os.path.abspath(p)} --- (binary or unreadable: not shown)")
    return "\n".join(out)


STATS = {"calls": 0, "tokens": 0}  # every call() adds here; the CLI prints the total at the end
_lock = threading.Lock()


def auto_runner2(which=shutil.which):
    """A second model family already installed: codex on PATH (the only CLI verified headless here), else ''.
    Others (gemini, ...): pass --runner2 yourself."""
    return "codex exec --skip-git-repo-check --sandbox read-only -" if which("codex") else ""


def call(runner, prompt, dirs, files=()):
    out = _call(runner, prompt, dirs, files)
    with _lock:
        STATS["calls"] += 1
        STATS["tokens"] += (len(prompt) + len(out)) // 4
    return out


def _call(runner, prompt, dirs, files=()):
    if runner.startswith("claude"):
        cmd = shlex.split(runner) + sum((["--add-dir", d] for d in dirs), [])
    else:
        cmd = shlex.split(runner)
        prompt += ("\n\nThe files' contents:\n" + inline(files)) if files else ""
    cmd[0] = shutil.which(cmd[0]) or cmd[0]  # Windows: npm CLIs are codex.cmd, which a bare name does not run
    try:
        return subprocess.run(cmd, input=prompt, capture_output=True, text=True, encoding="utf-8", errors="replace",
                              timeout=600).stdout
    except (subprocess.TimeoutExpired, OSError):  # a runner that hangs or does not start abstains
        return ""


def listing(label, paths):
    return "\n".join(f"- {label}: {os.path.abspath(p)}" for p in paths)


def pair(a, b, goal, axes, evidence, name, n, votes, runner, human=False):
    a, b = a.split(","), b.split(",")  # a side may be several files: page source plus screenshots
    dirs = sorted({os.path.dirname(os.path.abspath(p)) for p in [*a, *b, *evidence]})
    jobs = {}
    for order in ("AB", "BA"):
        first, second = (a, b) if order == "AB" else (b, a)
        prompt = (f"You are a blind judge. Two versions of the same work, X and Y, for this goal: {goal}\n"
                  f"What counts: {axes}\nOrder is random and says nothing about which is new or old.\n"
                  f"Read the files (use the Read tool; images are screenshots):\n{listing('X', first)}\n"
                  f"{listing('Y', second)}\n" + (f"Shared evidence:\n{listing('evidence', evidence)}\n" if evidence else "")
                  + "Which better serves the goal? First line: exactly X or Y. Second line: the single biggest reason.")
        jobs[order] = (prompt, [*first, *second, *evidence], first, second)  # inlined in the order shown, like the listing
    if human:
        n, runner = 1, "human"
    quorum = n // 2 + 1  # each order needs a majority of the judges asked, not of those that answered
    results, dropped, reasons, tok0 = [], {"AB": 0, "BA": 0}, [], STATS["tokens"]
    state = {"calls": 0, "outs": []}

    def parse(order, out):
        lines = [l.strip() for l in out.strip().splitlines() if l.strip()]
        m = re.fullmatch(r"\W*([XY])\W*", lines[0]) if lines else None  # the verdict is the first line only
        if not m:
            dropped[order] += 1  # timeout, error or no clear verdict: an abstention, never a silent skip
            return
        shown_first_won = m.group(1) == "X"
        # map back to A/B: in order AB, X is A; in BA, X is B
        winner = ("A" if shown_first_won else "B") if order == "AB" else ("B" if shown_first_won else "A")
        results.append((order, winner, shown_first_won))
        if len(lines) > 1 and lines[1][:200].lower() not in {r.lower() for r in reasons} and len(reasons) < 6:
            reasons.append(lines[1][:200])

    def wave(plan):  # plan: orders to ask, one entry per call
        state["calls"] += len(plan)
        if human:
            outs = []
            for order in plan:
                print(f"X: {', '.join(os.path.abspath(p) for p in jobs[order][2])}\n"
                      f"Y: {', '.join(os.path.abspath(p) for p in jobs[order][3])}", file=sys.stderr)
                outs.append(input("X or Y? "))
        else:
            with ThreadPoolExecutor(min(6, len(plan))) as ex:
                outs = list(ex.map(lambda o: call(runner, jobs[o][0], dirs, jobs[o][1]), plan))
        state["outs"] += outs
        for order, out in zip(plan, outs):
            parse(order, out)

    if human:
        plan = ["AB", "BA"]
        random.shuffle(plan)  # random which version is X first; the order is in the votes lines
        wave(plan)
    else:
        k = 2 if n >= 3 else n  # first wave; the rest only if the first did not already settle it
        wave(["AB", "BA"] * k)
        early = n > k and any(all(sum(1 for o, w, _ in results if o == order and w == side) >= quorum
                                  for order in ("AB", "BA")) for side in "AB")
        if n > k and not early:
            wave(["AB", "BA"] * (n - k))
    lines = [f"{name} {o} {w}" for o, w, _ in results]
    with open(votes, "a", encoding="utf-8") as f:
        f.write("".join(l + "\n" for l in lines))
    firsts = sum(1 for *_, f1 in results if f1)
    if results:  # position-bias ledger: bias --votes sums it per runner
        rname = Path(shlex.split(runner)[0]).name if runner else "unknown"
        with open(votes + ".bias", "a", encoding="utf-8") as f:
            f.write(f"{rname} {firsts} {len(results)}\n")
    res = kit.judges(lines).get(name, {"verdict": "no votes", "raw": state["outs"][:1]})
    res["dropped"] = dropped
    res["calls"], res["early_stop"] = state["calls"], not human and n > 1 and state["calls"] < 2 * n
    res["first_shown_rate"] = firsts / len(results) if results else None
    res["reasons"], res["tokens_est"] = reasons, STATS["tokens"] - tok0
    short = {o: n - d for o, d in dropped.items() if n - d < quorum}
    if short:
        res["verdict"], res["note"] = "no verdict", f"too few valid votes per order (need {quorum} of {n}): {short}"
    return res


def bias(votes):
    """Sum the `<votes>.bias` ledger per runner; warn when one picks the first-shown version too often."""
    tot = {}
    try:
        for l in open(votes + ".bias", encoding="utf-8"):
            r, f, v = l.split()
            t = tot.setdefault(r, [0, 0]); t[0] += int(f); t[1] += int(v)
    except OSError:
        return "no bias ledger yet"
    out = [f"{r} {f}/{v} picked the version shown first ({f / v:.0%})" for r, (f, v) in tot.items() if v]
    out += [f"WARN position bias: {r} picks the first-shown version {f / v:.0%} of {v} votes"
            for r, (f, v) in tot.items() if v >= 10 and f / v > 0.6]
    return "\n".join(out)


def pair2(a, b, goal, axes, evidence, name, n, votes, runner, runner2, human=False, auto=False):
    """Two model families: each judges both orders; a split between the families is a tie.
    auto: runner2 was found on PATH, not asked for; if it gives no valid votes, family 1 stands alone (warned)."""
    r1 = pair(a, b, goal, axes, evidence, name, n, votes, runner, human)
    if not runner2 or human:
        return r1
    r2 = pair(a, b, goal, axes, evidence, name + "@2", n, votes, runner2)
    if auto and r2["verdict"] == "no verdict":
        print(f"WARN runner2 {runner2!r} (auto) gave no valid votes: one family only", file=sys.stderr)
        return {**r1, "note": "auto runner2 failed: one family only"}
    agree = r1["verdict"] == r2["verdict"]
    return {"verdict": r1["verdict"] if agree and r1["verdict"] in ("A", "B") else "tie" if r1["verdict"] in ("A", "B")
            or r2["verdict"] in ("A", "B") else r1["verdict"], "agree": agree, "family1": r1, "family2": r2}


def single(kind, path, goal, evidence, attacks, runner, persona=""):
    dirs = sorted({os.path.dirname(os.path.abspath(p)) for p in [path, *evidence]})
    files = listing("work", [path]) + ("\n" + listing("evidence", evidence) if evidence else "")
    if kind == "critic":
        ask = ("Name the 3 biggest weaknesses, worst first, each with where it is and why it costs the goal. No praise.")
    elif kind == "user":
        ask = (f"You are {persona}, the real user of this work. Use it as that person would, to do the job it is for. "
               f"List each place you got stuck, misread something, could misuse it or would give up: what you tried, "
               f"what happened, what you expected. You may reason from the files; say when you could not run them. "
               f"No fixes, no praise.")
    else:
        ask = (f"Break it. Try: {attacks}. For each break: the input or situation, what happened, what should have "
               f"happened. You may reason about behaviour from the code; say when you could not run it. No fixes, no praise.")
    return call(runner, f"Goal: {goal}\nRead these files (Read tool):\n{files}\n\n{ask}", dirs, [path, *evidence])


def selftest():
    import tempfile
    py = shlex.quote(sys.executable)
    fake = f"{py} -c \"import sys; t=sys.stdin.read(); print('X' if t.find('good') < t.find('bad') else 'Y')\""
    with tempfile.TemporaryDirectory() as d:
        g, bd = Path(d, "good.txt"), Path(d, "bad.txt")
        g.write_text("good"); bd.write_text("bad")
        v = pair(str(g), str(bd), "goal", "axes", [], "t", 2, str(Path(d, "v.txt")), fake)
        assert v["verdict"] == "A", v  # the fake prefers whichever file path containing 'good' is listed first
        assert len(Path(d, "v.txt").read_text().splitlines()) == 4
        chatty = f"{py} -c \"print('Comparing X and Y.'); print('Y')\""  # verdict on line 2: not the first line
        assert pair(str(g), str(bd), "goal", "axes", [], "c", 3, str(Path(d, "c.txt")), chatty)["verdict"] == "no verdict"
        lossy = f"{py} -c \"print('')\""  # every judge times out or returns nothing
        half = f"{py} -c \"import sys; t=sys.stdin.read(); print('X' if t.find('good') < t.find('bad') else '')\""
        v = pair(str(g), str(bd), "goal", "axes", [], "h", 3, str(Path(d, "h.txt")), half)  # BA order all fail
        assert v["verdict"] == "no verdict" and v["dropped"] == {"AB": 0, "BA": 3}, v
        v = pair(str(g), str(bd), "goal", "axes", [], "l", 3, str(Path(d, "l.txt")), lossy)
        assert v["verdict"] == "no verdict" and v["dropped"] == {"AB": 3, "BA": 3}, v
        # the fake runner is not claude, so the file text is inlined: a judge that reads only the inlined text
        reads = f"{py} -c \"import sys; t=sys.stdin.read(); i=t.find('contents:'); print('X' if t.find('good', i) < t.find('bad', i) else 'Y')\""
        assert pair(str(g), str(bd), "goal", "axes", [], "i", 1, str(Path(d, "i.txt")), reads)["verdict"] == "A"
        contrary = f"{py} -c \"import sys; t=sys.stdin.read(); print('Y' if t.find('good') < t.find('bad') else 'X')\""
        v = pair2(str(g), str(bd), "goal", "axes", [], "f", 1, str(Path(d, "f.txt")), fake, contrary)
        assert v["verdict"] == "tie" and not v["agree"], v  # two families disagree: a tie
        v = pair2(str(g), str(bd), "goal", "axes", [], "s", 1, str(Path(d, "s.txt")), fake, fake)
        assert v["verdict"] == "A" and v["agree"], v
        echo = f"{py} -c \"import sys; print(sys.stdin.read())\""
        assert "You are a new hire" in single("user", str(g), "goal", [], "", echo, "a new hire")
        # early stop: n=3 consistent judge needs only the first wave of 4 calls
        v = pair(str(g), str(bd), "goal", "axes", [], "e", 3, str(Path(d, "e.txt")), fake)
        assert v["verdict"] == "A" and v["calls"] == 4 and v["early_stop"] and v["tokens_est"] > 0, v
        assert len(Path(d, "e.txt").read_text().splitlines()) == 4 and v["first_shown_rate"] == 0.5, v
        # position-following judge: always X -> tie, all 6 calls, rate 1.0
        v = pair(str(g), str(bd), "goal", "axes", [], "p", 3, str(Path(d, "p.txt")), f"{py} -c \"print('X')\"")
        assert v["verdict"] == "tie" and v["calls"] == 6 and not v["early_stop"] and v["first_shown_rate"] == 1.0, v
        # per-pair bias line: <runner-name> <picks-first> <valid>
        assert Path(d, "p.txt.bias").read_text().split() == [Path(sys.executable).name, "6", "6"]
        assert "6/6" in bias(str(Path(d, "p.txt"))) and "WARN" not in bias(str(Path(d, "p.txt")))  # under 10 votes: no warning
        Path(d, "b.txt.bias").write_text("claude 8 10\nclaude 1 2\ngemini 5 10\nodd 3 4\n")
        out = bias(str(Path(d, "b.txt")))
        assert "claude 9/12" in out and "WARN position bias: claude" in out and "WARN position bias: gemini" not in out \
            and "odd" not in out.split("WARN")[-1], out  # odd has < 10 votes: no warning
        # reasons: line 2, deduped case-insensitively, stripped, capped at 200 chars
        r = f"{py} -c \"import sys; t=sys.stdin.read(); print('X' if t.find('good') < t.find('bad') else 'Y'); print('  Because GOOD  ' if len(t)%2 else 'because good')\""
        v = pair(str(g), str(bd), "goal", "axes", [], "r", 3, str(Path(d, "r.txt")), r)
        assert len(v["reasons"]) == 1 and v["reasons"][0].lower() == "because good", v
        # human judge: input() answers by the X path printed to stderr
        import builtins, contextlib, io
        buf, real = io.StringIO(), builtins.input
        def fake_input(prompt=""):
            x = [l for l in buf.getvalue().splitlines() if l.startswith("X: ")][-1]
            return "X" if "good" in x else "Y"
        builtins.input = fake_input
        try:
            with contextlib.redirect_stderr(buf):
                v = pair(str(g), str(bd), "goal", "axes", [], "hu", 3, str(Path(d, "hu.txt")), "", human=True)
        finally:
            builtins.input = real
        assert v["verdict"] == "A" and v["calls"] == 2 and len(Path(d, "hu.txt").read_text().splitlines()) == 2, v
        # second family auto-detect, with a fake PATH lookup
        assert auto_runner2({"gemini": 1}.get) == "" and auto_runner2({"codex": 1}.get).startswith("codex exec")
        assert auto_runner2({}.get) == ""
        lossy2 = f"{py} -c \"print('')\""
        assert pair2(str(g), str(bd), "goal", "axes", [], "a1", 1, str(Path(d, "a.txt")), fake, lossy2, auto=True)["verdict"] == "A"
        assert pair2(str(g), str(bd), "goal", "axes", [], "a2", 1, str(Path(d, "a.txt")), fake, lossy2)["verdict"] == "tie"
        assert _call("no-such-cli-xyz", "hi", []) == ""  # a runner that does not start abstains, no crash
        assert STATS["calls"] > 0 and STATS["tokens"] > 0
    print("selftest ok")


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        selftest(); sys.exit(0)
    if sys.argv[1:2] == ["bias"]:
        bp = argparse.ArgumentParser(); bp.add_argument("cmd"); bp.add_argument("--votes", default="votes.txt")
        print(bias(bp.parse_args().votes)); sys.exit(0)
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["pair", "critic", "redteam", "user"])
    ap.add_argument("paths", nargs="+")
    ap.add_argument("--goal", required=True); ap.add_argument("--axes", default="the user's goal")
    ap.add_argument("--attacks", default="edge inputs, misuse, odd environments")
    ap.add_argument("--evidence", nargs="*", default=[]); ap.add_argument("--name", default="pair")
    ap.add_argument("--judges", type=int, default=3); ap.add_argument("--votes", default="votes.txt")
    ap.add_argument("--runner", default=RUNNER); ap.add_argument("--runner2", default="")
    ap.add_argument("--one-family", action="store_true", help="do not auto-detect a second model family")
    ap.add_argument("--human", action="store_true", help="you judge, in the terminal, instead of a model")
    ap.add_argument("--persona", default="a first-time user from the project's audience")
    a = ap.parse_args()
    if a.cmd == "pair":
        import json
        auto = not a.runner2 and not a.one_family and not a.human
        if auto:
            a.runner2 = auto_runner2()
            if a.runner2:
                print(f"runner2: {a.runner2} (auto; --one-family to skip)", file=sys.stderr)
        print(json.dumps(pair2(a.paths[0], a.paths[1], a.goal, a.axes, a.evidence, a.name, a.judges, a.votes, a.runner,
                               a.runner2, a.human, auto=bool(auto and a.runner2)), indent=1))
    else:
        print(single(a.cmd, a.paths[0], a.goal, a.evidence, a.attacks, a.runner, a.persona))
    print(f"judge calls: {STATS['calls']}, ~{STATS['tokens']} tokens (chars/4 estimate)", file=sys.stderr)
