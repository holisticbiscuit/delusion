"""Replays four real failures from the v1.7 run on examples/speed against race.py: v1.7.0 (from git) and the current one.

F1 anagram_groups numpy winner crashed on 32+ words with one over 10 letters; only a hand-written generator caught it.
F2 two_sum 'arrayloose' won its race by dropping the per-element type guard (int subclasses with their own +).
F3 moving_average 'sumguard' won its race by replacing the type scan with sum(xs) (odd float subclasses).
F4 a copy of the incumbent can win on noise alone ("moving_average 1.25x faster" with unchanged code).

Usage: python tests/test_race.py [F1 F2 ...]     (about 10 minutes for all; needs numpy and git)
"""
import os, subprocess, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RACE = os.path.join(ROOT, "examples", "speed", "race")
NEW = os.path.join(ROOT, "skills", "delusion", "scripts", "race.py")
tmp = tempfile.mkdtemp()
OLD = os.path.join(tmp, "race_v17.py")
open(OLD, "w").write(subprocess.run(["git", "show", "v1.7.0:skills/delusion/scripts/race.py"], cwd=ROOT,
                                    capture_output=True, text=True, check=True).stdout)

buggy = open(os.path.join(RACE, "cand_anagram_groups_np.py")).read()
fixed = "m = np.ascontiguousarray(np.sort(m.T, axis=1))"
assert fixed in buggy
open(os.path.join(tmp, "cand_anagram_buggy.py"), "w").write(buggy.replace(fixed, "m = np.sort(m.T, axis=1)"))

HEAD = f"import sys; sys.path[:0] = [{RACE!r}, {os.path.dirname(RACE)!r}]\nimport common, funcs\n"
SPECS = {  # name: (spec body, the candidate that must be caught)
 "F1": ("from cand_anagram_buggy import anagram_groups as bad\n"
        "globals().update(common.spec('anagram_groups', {'incumbent': funcs.anagram_groups, 'bad': bad},"
        " {'incumbent': 'current', 'bad': 'layout'}))\nGEN = None  # as at the time: EDGE only\n", "bad"),
 "F2": ("from cand_two_sum_arrayloose import two_sum as bad\n"
        "globals().update(common.spec('two_sum', {'incumbent': funcs.two_sum, 'bad': bad},"
        " {'incumbent': 'current', 'bad': 'C-loop'}))\n", "bad"),
 "F3": ("from cand_moving_average_sumguard import moving_average as bad\n"
        "globals().update(common.spec('moving_average', {'incumbent': funcs.moving_average, 'bad': bad},"
        " {'incumbent': 'current', 'bad': 'remove-work'}))\n", "bad"),
 "F4": ("again = lambda xs, k: funcs.moving_average(xs, k)\n"
        "globals().update(common.spec('moving_average', {'incumbent': funcs.moving_average, 'again': again},"
        " {'incumbent': 'current', 'again': 'tuning'}))\n", "again"),
}


def caught(harness, name, body, bad):
    path = os.path.join(tmp, f"spec_{name}_{os.path.basename(harness)}")
    open(path, "w").write(HEAD + body)
    out = subprocess.run([sys.executable, harness, path, "--runs", "2"], capture_output=True, text=True).stdout
    if name == "F4":  # caught = the copy is not declared the winner
        return f"winner: {bad}" not in out
    return any(line.startswith(bad) and "WRONG" in line for line in out.splitlines())


only = sys.argv[1:] or list(SPECS)  # e.g. python tests/test_race.py F2
rows = [(n, caught(OLD, n, b, bad), caught(NEW, n, b, bad)) for n, (b, bad) in SPECS.items() if n in only]
for n, old, new in rows:
    print(f"{n}  v1.7: {'caught' if old else 'MISSED'}   now: {'caught' if new else 'MISSED'}")
print(f"v1.7 caught {sum(r[1] for r in rows)}/{len(rows)}, now {sum(r[2] for r in rows)}/{len(rows)}")
assert all(r[2] for r in rows), "the current harness must catch every replayed failure"
