"""Fresh eyes without subagents: blind judges, a critic and a red team, each a separate headless model call.

  python judge.py pair    --goal "<user's goal>" --axes "<what counts>" A_path[,A2..] B_path[,B2..] [--evidence p ...]
                          [--name final-vs-orig] [--judges 3] [--votes votes.txt] [--runner2 "<another model's CLI>"]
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
"""
import argparse, os, re, shlex, subprocess, sys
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


def call(runner, prompt, dirs, files=()):
    if runner.startswith("claude"):
        cmd = shlex.split(runner) + sum((["--add-dir", d] for d in dirs), [])
    else:
        cmd = shlex.split(runner)
        prompt += ("\n\nThe files' contents:\n" + inline(files)) if files else ""
    try:
        return subprocess.run(cmd, input=prompt, capture_output=True, text=True, encoding="utf-8", errors="replace",
                              timeout=600).stdout
    except subprocess.TimeoutExpired:
        return ""


def listing(label, paths):
    return "\n".join(f"- {label}: {os.path.abspath(p)}" for p in paths)


def pair(a, b, goal, axes, evidence, name, n, votes, runner):
    a, b = a.split(","), b.split(",")  # a side may be several files: page source plus screenshots
    dirs = sorted({os.path.dirname(os.path.abspath(p)) for p in [*a, *b, *evidence]})
    jobs = []
    for order in ("AB", "BA"):
        first, second = (a, b) if order == "AB" else (b, a)
        prompt = (f"You are a blind judge. Two versions of the same work, X and Y, for this goal: {goal}\n"
                  f"What counts: {axes}\nOrder is random and says nothing about which is new or old.\n"
                  f"Read the files (use the Read tool; images are screenshots):\n{listing('X', first)}\n"
                  f"{listing('Y', second)}\n" + (f"Shared evidence:\n{listing('evidence', evidence)}\n" if evidence else "")
                  + "Which better serves the goal? First line: exactly X or Y. Second line: the single biggest reason.")
        jobs += [(order, prompt, [*first, *second, *evidence])] * n  # inlined in the order shown, like the listing
    with ThreadPoolExecutor(min(6, len(jobs))) as ex:
        outs = list(ex.map(lambda j: call(runner, j[1], dirs, j[2]), jobs))
    lines, dropped = [], {"AB": 0, "BA": 0}
    for (order, _, _), out in zip(jobs, outs):
        first = next((l for l in out.strip().splitlines() if l.strip()), "")
        m = re.fullmatch(r"\W*([XY])\W*", first.strip())  # the verdict is the first line only
        if not m:
            dropped[order] += 1  # timeout, error or no clear verdict: an abstention, never a silent skip
            continue
        shown_first_won = m.group(1) == "X"
        # map back to A/B: in order AB, X is A; in BA, X is B
        winner = ("A" if shown_first_won else "B") if order == "AB" else ("B" if shown_first_won else "A")
        lines.append(f"{name} {order} {winner}")
    with open(votes, "a", encoding="utf-8") as f:
        f.write("".join(l + "\n" for l in lines))
    res = kit.judges(lines).get(name, {"verdict": "no votes", "raw": outs[:1]})
    res["dropped"] = dropped
    quorum = n // 2 + 1  # each order needs a majority of the judges asked, not of those that answered
    short = {o: n - d for o, d in dropped.items() if n - d < quorum}
    if short:
        res["verdict"], res["note"] = "no verdict", f"too few valid votes per order (need {quorum} of {n}): {short}"
    return res


def pair2(a, b, goal, axes, evidence, name, n, votes, runner, runner2):
    """Two model families: each judges both orders; a split between the families is a tie."""
    r1 = pair(a, b, goal, axes, evidence, name, n, votes, runner)
    if not runner2:
        return r1
    r2 = pair(a, b, goal, axes, evidence, name + "@2", n, votes, runner2)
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
    print("selftest ok")


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        selftest(); sys.exit(0)
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["pair", "critic", "redteam", "user"])
    ap.add_argument("paths", nargs="+")
    ap.add_argument("--goal", required=True); ap.add_argument("--axes", default="the user's goal")
    ap.add_argument("--attacks", default="edge inputs, misuse, odd environments")
    ap.add_argument("--evidence", nargs="*", default=[]); ap.add_argument("--name", default="pair")
    ap.add_argument("--judges", type=int, default=3); ap.add_argument("--votes", default="votes.txt")
    ap.add_argument("--runner", default=RUNNER); ap.add_argument("--runner2", default="")
    ap.add_argument("--persona", default="a first-time user from the project's audience")
    a = ap.parse_args()
    if a.cmd == "pair":
        import json
        print(json.dumps(pair2(a.paths[0], a.paths[1], a.goal, a.axes, a.evidence, a.name, a.judges, a.votes, a.runner,
                               a.runner2), indent=1))
    else:
        print(single(a.cmd, a.paths[0], a.goal, a.evidence, a.attacks, a.runner, a.persona))
