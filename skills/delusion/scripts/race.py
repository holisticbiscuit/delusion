"""Route tournament for one function: correctness gate, per-call timing, floor, gap, winner.

Usage:  python race.py spec.py [--runs 3] [--gap 1.25]
        python race.py --selftest

spec.py defines (plain Python, imported from its own directory):
  ORIG        the original function (behaviour reference)
  CANDIDATES  {"name": function}; put the current best in as "incumbent" so a result never regresses
  ROUTES      {"name": kind}, kind one of KINDS; the incumbent and unknown kinds never count as routes
  CASE        args tuple that is timed
  EDGE        list of args tuples checked for value, type and raised exception (never timed)
  FLOOR       function(*CASE) doing only work every route must do (read input, build output)
  ORIG_SLOW   optional bool: True skips timing ORIG (it cannot finish on CASE)
  GEN         optional function(random.Random) -> args tuple; 300 random inputs are checked like EDGE
  EQ          optional function(a, b) -> bool for values (e.g. float tolerance); default == or same repr (nan)

Each run is a separate process; the parent prints median (range) over --runs.
Exit 1 when the winner is over --gap x the floor and fewer than 3 distinct correct routes were raced.
"""
import importlib.util, json, os, random, statistics, subprocess, sys, timeit


KINDS = {"remove-work", "complexity", "C-loop", "layout", "tuning"}


def load(path):
    path = os.path.abspath(path)
    sys.path.insert(0, os.path.dirname(path))
    spec = importlib.util.spec_from_file_location("race_spec", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def outcome(f, args):
    try:
        v = f(*args)
        return ("ok", v, type(v))
    except Exception as e:  # the exception type is part of behaviour
        return ("err", type(e).__name__, None)


def same(a, b, eq=None):
    if a[0] != b[0] or a[2] != b[2]:
        return False
    if eq and a[0] == "ok":
        return bool(eq(a[1], b[1]))
    try:
        if a[1] == b[1]:
            return True
    except Exception:  # e.g. numpy arrays
        pass
    return repr(a[1]) == repr(b[1])  # nan != nan, but prints the same


def per_call(fn, args):
    t = timeit.Timer(lambda: fn(*args))
    n, _ = t.autorange()  # loops per sample so one sample takes >= 0.2 s
    return min(t.repeat(5, n)) / n


def child(path):
    s = load(path)
    res = {"correct": {}, "fails": {}, "t": {}}
    gen = getattr(s, "GEN", None)
    rng = random.Random(12345)
    cases = [*s.EDGE, s.CASE, *(gen(rng) for _ in range(300 if gen else 0))]
    for name, f in s.CANDIDATES.items():
        bad = [repr(a)[:60] for a in cases if not same(outcome(f, a), outcome(s.ORIG, a), getattr(s, "EQ", None))]
        res["correct"][name] = not bad
        res["fails"][name] = bad[:3]
        if not bad:
            res["t"][name] = per_call(f, s.CASE)
    res["t"]["(floor)"] = per_call(s.FLOOR, s.CASE)
    if not getattr(s, "ORIG_SLOW", False):
        res["t"]["(original)"] = min(timeit.repeat(lambda: s.ORIG(*s.CASE), number=1, repeat=1))
    print(json.dumps(res))


def fmt(sec):
    for unit, k in (("s", 1), ("ms", 1e3), ("us", 1e6), ("ns", 1e9)):
        if sec * k >= 1:
            return f"{sec * k:.3g} {unit}"
    return f"{sec * 1e9:.3g} ns"


def parent(path, runs, gap_max):
    s = load(path)
    out = [json.loads(subprocess.run([sys.executable, __file__, "--child", path], check=True,
                                     capture_output=True, text=True).stdout.strip().splitlines()[-1])
           for _ in range(runs)]
    med = lambda k: statistics.median(o["t"][k] for o in out)
    rng = lambda k: (min(o["t"][k] for o in out), max(o["t"][k] for o in out))
    floor = med("(floor)")
    orig = med("(original)") if "(original)" in out[0]["t"] else None
    ok = [n for n in s.CANDIDATES if all(o["correct"][n] for o in out)]
    print(f"{'candidate':22s} {'route':12s} {'median':>10s} {'range':>23s} {'vs orig':>12s} {'gap':>7s}")
    for n in sorted(s.CANDIDATES, key=lambda n: med(n) if n in ok else float("inf")):
        if n not in ok:
            print(f"{n:22s} {s.ROUTES.get(n, '?'):12s} WRONG: {out[0]['fails'][n]}")
            continue
        lo, hi = rng(n)
        x = f"{orig / med(n):,.0f}x" if orig else "-"
        print(f"{n:22s} {s.ROUTES.get(n, '?'):12s} {fmt(med(n)):>10s} {fmt(lo) + ' - ' + fmt(hi):>23s} {x:>12s} {med(n) / floor:6.2f}x")
    print(f"{'(floor)':22s} {'':12s} {fmt(floor):>10s}")
    if orig:
        print(f"{'(original)':22s} {'':12s} {fmt(orig):>10s}")
    if not ok:
        print("no correct candidate")
        return 1
    win = min(ok, key=med)
    gap = med(win) / floor
    routes = {s.ROUTES.get(n) for n in ok if n != "incumbent"} & KINDS
    print(f"winner: {win}  gap {gap:.2f}x floor  distinct correct routes: {len(routes)}  ({runs} runs)")
    if gap > gap_max and len(routes) < 3:
        print(f"NOT DONE: over {gap_max}x the floor with fewer than 3 routes raced")
        return 1
    return 0


SELFTEST = '''
def ORIG(xs):
    t = 0
    for x in xs:
        t += x
    return t
def wrong(xs):
    return float(sum(xs))
CANDIDATES = {"incumbent": ORIG, "builtin": sum, "wrong": wrong}
ROUTES = {"incumbent": "tuning", "builtin": "C-loop", "wrong": "C-loop"}
CASE = (list(range(1000)),)
EDGE = [([],), ([2**70, 1],), (["a"],)]
GEN = lambda r: ([r.choice([1, 2, 2.5, True]) for _ in range(r.randint(0, 5))],)
FLOOR = lambda xs: None
'''

if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["--child"]:
        child(a[1])
    elif a[:1] == ["--selftest"]:
        import tempfile
        p = os.path.join(tempfile.mkdtemp(), "spec.py")
        open(p, "w").write(SELFTEST)
        child_out = subprocess.run([sys.executable, __file__, "--child", p], capture_output=True, text=True, check=True).stdout
        r = json.loads(child_out.strip().splitlines()[-1])
        assert r["correct"] == {"incumbent": True, "builtin": True, "wrong": False}, r
        assert r["t"]["builtin"] < r["t"]["incumbent"], r
        print("selftest ok")
    else:
        runs = int(a[a.index("--runs") + 1]) if "--runs" in a else 3
        gap = float(a[a.index("--gap") + 1]) if "--gap" in a else 1.25
        sys.exit(parent(a[0], runs, gap))
