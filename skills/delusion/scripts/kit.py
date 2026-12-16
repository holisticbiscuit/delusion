"""Proof kit: the small calculations a delusion run needs to report a result it can stand behind.

  python kit.py ci 1.21 1.25 1.19 [...]              bootstrap 95% interval of the median (lucky-winner guard)
  python kit.py judges votes.txt                      blind-judge tally with both orders (A/B win only if it holds)
  python kit.py pareto cands.json --min cpu --max snr  the candidates no other candidate beats on every axis
  python kit.py similar a.txt b.txt c.txt             near-copy drafts (word 3-gram Jaccard >= 0.6)
  python kit.py size file ...                         complexity guard: lines, words, bytes; Python: branches, depth
  python kit.py bank <label> "<numbers>" file ...     save a new best to .delusion/checkpoints/<n>-<label>/ with numbers.txt
  python kit.py worse before.json after.json --min cpu --max snr   every axis that moved the wrong way (regression ledger)
  python kit.py state [key=value ...]                 save or show the loop state (.delusion/state.json) for /delusion resume
  python kit.py --selftest

votes.txt: one line per judge call: `<pair> <order> <winner>`, e.g. `final-vs-orig AB A` (order AB means the first
shown was A). Each pair should be judged in both orders by 3 judges. A version wins a pair only with a majority in
BOTH orders; anything else is a tie, and a tie is not a win.
cands.json: [{"name": "os4", "cpu": 12.1, "snr": 96}, ...]
"""
import ast, json, random, re, statistics, sys
from pathlib import Path


def ci(xs, n=4000, seed=0):
    rnd = random.Random(seed)
    meds = sorted(statistics.median(rnd.choices(xs, k=len(xs))) for _ in range(n))
    return statistics.median(xs), meds[int(0.025 * n)], meds[int(0.975 * n) - 1]


def judges(lines):
    tally = {}
    for line in lines:
        p = line.split()
        if len(p) == 3:
            tally.setdefault(p[0], {}).setdefault(p[1].upper(), []).append(p[2].upper())
    out = {}
    for pair, orders in tally.items():
        maj = {}
        for order, votes in orders.items():
            a = votes.count("A")
            maj[order] = "A" if a * 2 > len(votes) else "B" if a * 2 < len(votes) else "tie"
        verdict = maj.get("AB") if len(maj) == 2 and maj.get("AB") == maj.get("BA") else "tie"
        out[pair] = {"verdict": verdict, "orders": maj, "votes": {k: len(v) for k, v in orders.items()},
                     "note": "" if len(maj) == 2 else "judge both orders"}
    return out


def pareto(cands, lo, hi):
    def better(a, b):  # a dominates b
        ge = all(a[k] <= b[k] for k in lo) and all(a[k] >= b[k] for k in hi)
        gt = any(a[k] < b[k] for k in lo) or any(a[k] > b[k] for k in hi)
        return ge and gt
    return [c for c in cands if not any(better(o, c) for o in cands if o is not c)]


def grams(text):
    w = re.findall(r"\w+", text.lower())
    return {tuple(w[i:i + 3]) for i in range(max(0, len(w) - 2))}


def similar(texts, limit=0.6):
    g = [grams(t) for t in texts]
    out = []
    for i in range(len(g)):
        for j in range(i + 1, len(g)):
            s = len(g[i] & g[j]) / max(1, len(g[i] | g[j]))
            out.append((i, j, round(s, 3), s >= limit))
    return out


def size(path):
    text = Path(path).read_text(encoding="utf-8", errors="replace")
    r = {"file": str(path), "lines": text.count("\n") + 1, "words": len(text.split()), "bytes": len(text.encode())}
    if str(path).endswith(".py"):
        try:
            tree = ast.parse(text)
            kinds = (ast.If, ast.For, ast.While, ast.Try, ast.With, ast.BoolOp, ast.IfExp, ast.comprehension)
            r["branches"] = sum(isinstance(n, kinds) for n in ast.walk(tree))

            def depth(n, d=0):
                nest = (ast.If, ast.For, ast.While, ast.Try, ast.With, ast.FunctionDef, ast.ClassDef)
                return max([depth(c, d + isinstance(c, nest)) for c in ast.iter_child_nodes(n)], default=d)
            r["max_depth"] = depth(tree)
        except SyntaxError:
            pass
    return r


def bank(label, numbers, files, root=".delusion/checkpoints"):
    """Copy the files of a new best plus its numbers into the next numbered checkpoint; returns its folder."""
    base = Path(root)
    base.mkdir(parents=True, exist_ok=True)
    n = 1 + max([int(d.name.split("-")[0]) for d in base.iterdir() if d.is_dir() and d.name.split("-")[0].isdigit()],
                default=0)
    safe = re.sub(r"[^\w.-]+", "_", label)
    dst = base / f"{n}-{safe}"
    dst.mkdir()
    for f in files:
        (dst / Path(f).name).write_bytes(Path(f).read_bytes())
    (dst / "numbers.txt").write_text(numbers + "\n", encoding="utf-8")
    return dst


def worse(before, after, lo, hi):
    """Axes that moved the wrong way, however little: lo axes that rose, hi axes that fell."""
    out = [f"{k}: {before[k]} -> {after[k]}" for k in lo if k in before and k in after and after[k] > before[k]]
    return out + [f"{k}: {before[k]} -> {after[k]}" for k in hi if k in before and k in after and after[k] < before[k]]


def state(pairs, path=".delusion/state.json"):
    """Merge key=value pairs into the saved loop state and return it; no pairs: just return it."""
    f = Path(path)
    st = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
    if pairs:
        st.update(p.split("=", 1) for p in pairs)
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(json.dumps(st, indent=1), encoding="utf-8")
    return st


def selftest():
    m, lo, hi = ci([10, 11, 12, 13, 14])
    assert m == 12 and lo <= 12 <= hi and lo >= 10 and hi <= 14
    v = judges(["p AB A", "p AB A", "p AB B", "p BA A", "p BA A", "p BA A", "q AB A", "q AB A", "q AB A",
                "q BA B", "q BA B", "q BA B", "r AB A"])
    assert v["p"]["verdict"] == "A" and v["q"]["verdict"] == "tie" and v["r"]["verdict"] == "tie", v
    c = [{"n": "a", "cpu": 1, "q": 1}, {"n": "b", "cpu": 2, "q": 3}, {"n": "c", "cpu": 3, "q": 2}]
    assert [x["n"] for x in pareto(c, ["cpu"], ["q"])] == ["a", "b"]
    s = similar(["the cat sat on the mat today", "the cat sat on the mat today!", "a dog ran far away from home"])
    assert s[0][3] and not s[1][3] and not s[2][3], s
    assert size(__file__)["branches"] > 5
    import tempfile
    with tempfile.TemporaryDirectory() as d:
        f = Path(d, "w.py"); f.write_text("x = 1")
        a, b = bank("first", "alias -80 dB", [f], Path(d, "cp")), bank("next best", "alias -95 dB", [f], Path(d, "cp"))
        assert a.name == "1-first" and b.name == "2-next_best" and (b / "w.py").exists(), (a, b)
        assert (b / "numbers.txt").read_text().strip() == "alias -95 dB"
        sf = Path(d, "s", "state.json")
        state(["round=2", "best=-80 dB"], sf); st = state(["round=3", "next=critic"], sf)
        assert st == {"round": "3", "best": "-80 dB", "next": "critic"} and state([], sf) == st, st
    w = worse({"cpu": 10, "snr": 90, "bytes": 5}, {"cpu": 11, "snr": 95, "bytes": 5}, ["cpu", "bytes"], ["snr"])
    assert w == ["cpu: 10 -> 11"], w
    print("selftest ok")


if __name__ == "__main__":
    a = sys.argv[1:]
    if a == ["--selftest"]:
        selftest()
    elif a and a[0] == "ci":
        print("median %.6g  95%% CI %.6g .. %.6g" % ci([float(x) for x in a[1:]]))
    elif a and a[0] == "judges":
        print(json.dumps(judges(Path(a[1]).read_text().splitlines()), indent=1))
    elif a and a[0] == "pareto":
        lo = [a[i + 1] for i, x in enumerate(a) if x == "--min"]
        hi = [a[i + 1] for i, x in enumerate(a) if x == "--max"]
        print(json.dumps(pareto(json.loads(Path(a[1]).read_text()), lo, hi), indent=1))
    elif a and a[0] == "similar":
        for i, j, s, near in similar([Path(p).read_text(encoding="utf-8", errors="replace") for p in a[1:]]):
            print(f"{a[1 + i]} ~ {a[1 + j]}: {s}" + ("  NEAR-COPY: replace one" if near else ""))
    elif a and a[0] == "size":
        for p in a[1:]:
            print(json.dumps(size(p)))
    elif a and a[0] == "bank" and len(a) >= 4:
        print(bank(a[1], a[2], a[3:]))
    elif a and a[0] == "worse" and len(a) >= 3:
        lo = [a[i + 1] for i, x in enumerate(a) if x == "--min"]
        hi = [a[i + 1] for i, x in enumerate(a) if x == "--max"]
        print("\n".join(worse(json.loads(Path(a[1]).read_text()), json.loads(Path(a[2]).read_text()), lo, hi))
              or "none, checked")
    elif a and a[0] == "state":
        print(json.dumps(state(a[1:]), indent=1))
    else:
        print(__doc__)
