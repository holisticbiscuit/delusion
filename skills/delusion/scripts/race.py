"""Route tournament for one function: correctness gate, per-call timing, floor, gap, winner.

Usage:  python race.py spec.py [--runs 3] [--gap 1.25] [--timeout 600] [--relock]
        python race.py spec.py --profile               (cProfile top 3 of ORIG, or the incumbent if ORIG_SLOW, first)
        python race.py spec.py --emit-guard guard.py   (write a standalone script: exit 1 if the winner got >2x slower)
        python race.py --cmd spec.json [--runs 3]      (any language: race shell commands; see examples/speed/cpp)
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
  SIZE        optional function(n) -> args tuple: growth at n, 2n, 4n and a small-input check (n = 8)
  SIZE_N      optional int, default 1000

Checks beyond EDGE: 200 mutants of EDGE and a shrunk CASE (types swapped, strings and lists lengthened,
int/float/str subclasses with odd arithmetic, numpy scalars) attack fast-path guards.
Timing alternates candidates round by round; "incumbent" is timed twice to measure noise, and a
challenger only wins when it is faster in every run by more than that noise.
The noise is printed as "noise: <pct>%" before the table (also "noise_pct" in the --child JSON).
Mutation testing of the cases: up to 5 AST mutants of ORIG (comparison flipped, int constant +1, and/or swapped,
return -> None) run on EDGE + GEN inputs within 2 s; survivors print as "WEAK CASES: mutant ... survived".
The spec's CASE, EDGE and FLOOR are hashed into <spec>.lock on the first run; a later change exits 2.
Exit 1 when the winner is over --gap x the floor and fewer than 3 distinct correct routes were raced.
"""
import ast, copy, cProfile, hashlib, importlib.util, inspect, json, math, os, pstats, random, re, statistics, subprocess, sys, textwrap, time, timeit

KINDS = {"remove-work", "complexity", "C-loop", "layout", "tuning"}
AGAIN = "(incumbent again)"

try:
    import numpy as np
except ImportError:  # numpy scalars are one attack among several
    np = None


class OddInt(int):  # subclass whose + disagrees with int: a guard that only checks isinstance lets it through
    def __add__(self, o):
        return int(self) + int(o) + 1 if isinstance(o, int) else NotImplemented
    __radd__ = __add__


class OddFloat(float):
    def __add__(self, o):
        return float(self) + float(o) + 1.0 if isinstance(o, (int, float)) else NotImplemented
    __radd__ = __add__


class SubStr(str):
    pass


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
        try:
            return bool(eq(a[1], b[1]))
        except Exception:
            return False
    try:
        if a[1] == b[1]:
            return True
    except Exception:  # e.g. numpy arrays
        pass
    return repr(a[1]) == repr(b[1])  # nan != nan, but prints the same


def mutate(x, r, top):
    """One random variant of a value; top-level scalars never grow (the original must still finish)."""
    t = type(x)
    if t is bool:
        return r.choice([int(x), not x])
    if t is int:
        opts = [OddInt(x), float(x), -x, bool(x & 1)]
        if not top:
            opts.append(x + 2 ** 70)
        if np is not None and abs(x) < 2 ** 62:
            opts.append(np.int64(x))
        return r.choice(opts)
    if t is float:
        opts = [OddFloat(x), int(x) if math.isfinite(x) else x, -x, float("nan")]
        if np is not None:
            opts.append(np.float64(x))
        return r.choice(opts)
    if t is str:
        return r.choice([SubStr(x), x * 4, x[::-1], "", x + "é"])
    if t in (list, tuple):
        op = r.choice([0, 1, 1, 2, 3])  # whole-input type swaps are what fast-path guards miss most
        items = list(x)
        if op == 0:  # mutate some elements in place
            items = [mutate(v, r, False) if r.random() < 0.3 else v for v in items]
        elif op == 1:  # every element mutated the same way: whole-input guards see one odd type
            k = r.randrange(1 << 30)
            items = [mutate(v, random.Random(k), False) for v in items]
        elif op == 2:
            items = items + items
        else:
            r.shuffle(items)
        return t(items)
    return x


def shrink(x):
    if type(x) in (list, tuple):
        return type(x)(x[:50])
    if type(x) is str:
        return x[:50]
    return x


def mutants(s, n, seed=4242):
    r = random.Random(seed)
    base = [*s.EDGE, tuple(shrink(a) for a in s.CASE)]
    out = []
    for _ in range(n):  # one argument at a time, so the others still reach the fast path
        args = list(r.choice(base))
        if args:
            i = r.randrange(len(args))
            args[i] = mutate(args[i], r, True)
        out.append(tuple(args))
    return out


def interleaved(fns, args, rounds=5):
    """Per-call seconds for each fn, timing them round-robin so drift hits all alike."""
    timers = {k: timeit.Timer(lambda f=f: f(*args)) for k, f in fns.items()}
    loops = {k: t.autorange()[0] for k, t in timers.items()}
    best = {k: float("inf") for k in fns}
    for _ in range(rounds):
        for k, t in timers.items():
            best[k] = min(best[k], t.timeit(loops[k]) / loops[k])
    return best


def child(path):
    s = load(path)
    res = {"correct": {}, "fails": {}, "t": {}, "grow": {}, "small": {}}
    gen = getattr(s, "GEN", None)
    eq = getattr(s, "EQ", None)
    rng = random.Random(12345)
    cases = [*s.EDGE, s.CASE, *(gen(rng) for _ in range(300 if gen else 0)), *mutants(s, 200)]
    expect = [outcome(s.ORIG, a) for a in cases]
    for name, f in s.CANDIDATES.items():
        bad = [repr(a)[:70] for a, e in zip(cases, expect) if not same(outcome(f, a), e, eq)]
        res["correct"][name] = not bad
        res["fails"][name] = bad[:3]
    ok = {k: f for k, f in s.CANDIDATES.items() if res["correct"][k]}
    if "incumbent" in ok:
        ok[AGAIN] = ok["incumbent"]
    res["t"] = interleaved({**ok, "(floor)": s.FLOOR}, s.CASE)
    if AGAIN in ok:
        a, b = res["t"]["incumbent"], res["t"][AGAIN]
        res["noise_pct"] = 100 * abs(a - b) / min(a, b)
    if not getattr(s, "ORIG_SLOW", False):
        res["t"]["(original)"] = min(timeit.repeat(lambda: s.ORIG(*s.CASE), number=1, repeat=1))
    size = getattr(s, "SIZE", None)
    if size:
        n0 = getattr(s, "SIZE_N", 1000)
        fns = {k: f for k, f in ok.items() if k != AGAIN}
        t = [interleaved(fns, size(n), rounds=3) for n in (n0, 2 * n0, 4 * n0)]
        res["grow"] = {k: math.log2(t[2][k] / t[0][k]) / 2 for k in fns}
        res["small"] = interleaved({**fns, "(original)": s.ORIG}, size(8), rounds=3)
    print(json.dumps(res))


def fmt(sec):
    for unit, k in (("s", 1), ("ms", 1e3), ("us", 1e6), ("ns", 1e9)):
        if sec * k >= 1:
            return f"{sec * k:.3g} {unit}"
    return f"{sec * 1e9:.3g} ns"


def lock_hash(s):
    try:
        floor = inspect.getsource(s.FLOOR)
    except (OSError, TypeError):
        floor = s.FLOOR.__code__.co_code.hex()
    return hashlib.sha256(repr((s.CASE, s.EDGE, floor)).encode()).hexdigest()


def import_cost(path, s):
    """Import time and peak memory of each candidate's module, in a fresh interpreter."""
    out = {}
    for name, f in s.CANDIDATES.items():
        mod = getattr(f, "__module__", None)
        if not mod or mod in ("race_spec", "builtins", "__main__"):
            continue
        code = ("import sys, time, tracemalloc; sys.path.insert(0, sys.argv[1]); tracemalloc.start(); "
                "t = time.perf_counter(); __import__(sys.argv[2]); "
                "print(time.perf_counter() - t, tracemalloc.get_traced_memory()[1])")
        p = subprocess.run([sys.executable, "-c", code, os.path.dirname(os.path.abspath(path)), mod],
                           capture_output=True, text=True)
        if p.returncode == 0:
            sec, peak = p.stdout.split()
            out[name] = f"{fmt(float(sec))}, {int(peak) / 2 ** 20:.1f} MB"
    return out


CMP = {ast.Lt: ast.LtE, ast.LtE: ast.Lt, ast.Gt: ast.GtE, ast.GtE: ast.Gt, ast.Eq: ast.NotEq, ast.NotEq: ast.Eq}


class Slow(BaseException):  # not an Exception: a mutant's own try/except cannot swallow it
    pass


def _sites(tree):
    out = []
    for n in ast.walk(tree):
        if isinstance(n, ast.Compare) and type(n.ops[0]) in CMP:
            out.append(("cmp", n))
        elif isinstance(n, ast.Constant) and type(n.value) is int:
            out.append(("const", n))
        elif isinstance(n, ast.BoolOp):
            out.append(("bool", n))
        elif isinstance(n, ast.Return) and n.value is not None and not (isinstance(n.value, ast.Constant) and n.value.value is None):
            out.append(("ret", n))
    return out


def code_mutants(f, k=5):
    """Up to k AST mutants of f as ([(desc, function)], reason when empty); kinds are taken round-robin."""
    try:
        lines, first = inspect.getsourcelines(f)
        tree = ast.parse(textwrap.dedent("".join(lines)))
        name = tree.body[0].name
        tree.body[0].decorator_list = []
    except Exception:
        return [], "ORIG source unavailable"
    if f.__closure__:
        return [], "ORIG has free variables"
    by = {}
    for i, (kind, _) in enumerate(_sites(tree)):
        by.setdefault(kind, []).append(i)
    r = random.Random(1)
    for v in by.values():
        r.shuffle(v)
    pick = []
    while len(pick) < k and any(by.values()):
        pick += [v.pop() for v in by.values() if v][:k - len(pick)]
    out = []
    for i in pick:
        t = copy.deepcopy(tree)
        kind, n = _sites(t)[i]
        before = ast.unparse(n)
        if kind == "cmp":
            n.ops[0] = CMP[type(n.ops[0])]()
        elif kind == "const":
            n.value += 1
        elif kind == "bool":
            n.op = ast.Or() if isinstance(n.op, ast.And) else ast.And()
        else:
            n.value = ast.Constant(None)
        ns = dict(f.__globals__)
        try:
            exec(compile(ast.fix_missing_locations(t), "<mutant>", "exec"), ns)
        except Exception:
            continue
        out.append((f"line {n.lineno + first - 1}: `{before[:40]}` -> `{ast.unparse(n)[:40]}`", ns[name]))
    return out, "" if out else "no mutation operator applies"


def mutation_score(orig, cases, budget=2.0):
    """(killed, made, survivor descs, reason): do the cases tell ORIG from its code mutants? Capped at budget s."""
    muts, why = code_mutants(orig)
    if not muts:
        return 0, 0, [], why
    end = time.perf_counter() + budget
    lim = [end]
    def tr(frame, ev, arg):
        if time.perf_counter() > lim[0]:
            raise Slow
        return tr
    def call(fn, args):
        sys.settrace(tr)
        try:
            return outcome(fn, copy.deepcopy(args))
        except Slow:
            return ("slow", None, None)
        finally:
            sys.settrace(None)
    want = [call(orig, a) for a in cases]
    if any(w[0] == "slow" for w in want):
        return 0, 0, [], "ORIG too slow on the cases"
    killed, made, weak = 0, 0, []
    for desc, fn in muts:
        lim[0] = min(end, time.perf_counter() + 0.3)  # a mutant that hangs counts as caught
        dead = any(not same(call(fn, a), w) for a, w in zip(cases, want))
        if time.perf_counter() >= end:
            break  # out of budget mid-mutant: its verdict is unreliable
        made += 1
        killed += dead
        if not dead:
            weak.append(desc)
    return killed, made, weak, "" if made else "time budget"


def profile_top(f, args, n=3):
    pr = cProfile.Profile()
    pr.enable()
    try:
        f(*args)
    finally:
        pr.disable()
    rows = [(v[3], v[2], v[0], k) for k, v in pstats.Stats(pr).stats.items() if k[0] != "~" or "disable" not in k[2]]
    for ct, tt, calls, (fn, line, name) in sorted(rows, reverse=True)[:n]:
        print(f"  profile: {fmt(ct):>9s} cum {fmt(tt):>9s} own {calls:>8d} calls  {name} ({os.path.basename(fn)}:{line})")


def best5(f, args):
    t = timeit.Timer(lambda: f(*args))
    n = t.autorange()[0]
    return min(t.repeat(5, n)) / n


GUARD = '''"""Regression guard written by race.py: exit 1 if {win} is over 2x slower on CASE than when it was raced."""
import importlib.util, os, sys, timeit
SPEC, WINNER, BASELINE = {spec!r}, {win!r}, {sec!r}  # BASELINE: best-of-5 seconds per call, measured at race time
sys.path.insert(0, os.path.dirname(SPEC))
m = importlib.util.spec_from_file_location("race_spec", SPEC)
s = importlib.util.module_from_spec(m)
m.loader.exec_module(s)
t = timeit.Timer(lambda: s.CANDIDATES[WINNER](*s.CASE))
n = t.autorange()[0]
now = min(t.repeat(5, n)) / n
print(f"{{WINNER}}: {{now:.3g}} s now, baseline {{BASELINE:.3g}} s, limit {{2 * BASELINE:.3g}} s")
sys.exit(1 if now > 2 * BASELINE else 0)
'''


def parent(path, runs, gap_max, timeout, relock, profile=False, guard=None):
    s = load(path)
    lock, h = os.path.abspath(path) + ".lock", lock_hash(s)
    if relock or not os.path.exists(lock):
        open(lock, "w").write(h)
    elif open(lock).read().strip() != h:
        print(f"LOCKED: CASE, EDGE or FLOOR changed since the baseline ({lock}); revert, or --relock and say so")
        return 2
    if profile:
        slow = getattr(s, "ORIG_SLOW", False)
        f = s.CANDIDATES.get("incumbent") if slow else s.ORIG
        if f:
            print(f"profile of {'incumbent' if slow else 'ORIG'} on CASE:")
            profile_top(f, s.CASE)
        else:
            print("profile: n/a (ORIG_SLOW and no incumbent)")
    cases = [*s.EDGE, *(s.GEN(random.Random(12345)) for _ in range(300))] if getattr(s, "GEN", None) else list(s.EDGE)
    k, n, weak, why = mutation_score(s.ORIG, cases)
    print(f"mutation score: {k}/{n} code mutants caught by the cases" if n else f"mutation score: n/a ({why})")
    for d in weak:
        print(f"WEAK CASES: mutant {d} survived")
    out = []
    for _ in range(runs):
        try:
            p = subprocess.run([sys.executable, __file__, "--child", path], capture_output=True, text=True, timeout=timeout)
        except subprocess.TimeoutExpired:
            print(f"TIMEOUT: a run took over {timeout} s (a candidate or the original on a mutant never finished)")
            return 1
        if p.returncode:
            print(p.stderr.strip()[-2000:])
            return 1
        out.append(json.loads(p.stdout.strip().splitlines()[-1]))
    med = lambda k: statistics.median(o["t"][k] for o in out)
    rng = lambda k: (min(o["t"][k] for o in out), max(o["t"][k] for o in out))
    floor = med("(floor)")
    orig = med("(original)") if "(original)" in out[0]["t"] else None
    ok = [n for n in s.CANDIDATES if all(o["correct"][n] for o in out)]
    cost = import_cost(path, s)
    noise = max(o["noise_pct"] for o in out) / 100 if "incumbent" in ok else None
    print(f"noise: {noise * 100:.1f}% (incumbent vs itself)" if noise is not None else "noise: n/a (no correct incumbent)")
    grow = bool(out[0]["grow"])
    print(f"{'candidate':22s} {'route':12s} {'median':>10s} {'range':>23s} {'vs orig':>12s} {'gap':>7s}"
          + ("   growth  small-n" if grow else "") + "   import")
    for n in sorted(s.CANDIDATES, key=lambda n: med(n) if n in ok else float("inf")):
        if n not in ok:
            print(f"{n:22s} {s.ROUTES.get(n, '?'):12s} WRONG: {out[0]['fails'][n]}")
            continue
        lo, hi = rng(n)
        x = f"{orig / med(n):,.0f}x" if orig else "-"
        line = f"{n:22s} {s.ROUTES.get(n, '?'):12s} {fmt(med(n)):>10s} {fmt(lo) + ' - ' + fmt(hi):>23s} {x:>12s} {med(n) / floor:6.2f}x"
        if grow:
            sm = out[0]["small"]
            slow = "SLOWER than original" if sm[n] > sm["(original)"] else "ok"
            line += f"   n^{out[0]['grow'][n]:.2f}  {slow}"
        print(line + f"   {cost.get(n, '-')}")
    print(f"{'(floor)':22s} {'':12s} {fmt(floor):>10s}")
    if orig:
        print(f"{'(original)':22s} {'':12s} {fmt(orig):>10s}")
    if not ok:
        print("no correct candidate")
        return 1
    win = min(ok, key=med)
    if "incumbent" in ok:
        gain = 1 - med(win) / med("incumbent")
        every = all(o["t"][win] < min(o["t"]["incumbent"], o["t"][AGAIN]) for o in out)
        if win != "incumbent" and not (every and gain > noise):
            print(f"no win beyond noise: {win} {gain:.1%} faster, noise {noise:.1%}; keep incumbent")
            win = "incumbent"
        print(f"noise (incumbent vs itself): {noise:.1%}")
    gap = med(win) / floor
    routes = {s.ROUTES.get(n) for n in ok if n != "incumbent"} & KINDS
    print(f"winner: {win}  gap {gap:.2f}x floor  distinct correct routes: {len(routes)}  ({runs} runs)")
    if guard:
        sec = best5(s.CANDIDATES[win], s.CASE)
        open(guard, "w").write(GUARD.format(win=win, spec=os.path.abspath(path), sec=sec))
        print(f"guard written: {os.path.abspath(guard)}")
    if gap > gap_max and len(routes) < 3:
        print(f"NOT DONE: over {gap_max}x the floor with fewer than 3 routes raced")
        return 1
    return 0


def race_cmds(path, runs):
    """Race shell commands: {"orig": cmd, "candidates": {name: cmd}, "inputs": [str]}; "{input}" is replaced."""
    s = json.load(open(path))
    def run(cmd, inp):
        return subprocess.run(cmd.replace("{input}", inp), shell=True, capture_output=True, text=True)
    def wall(cmd, inp):
        t = timeit.default_timer()
        run(cmd, inp)
        return timeit.default_timer() - t
    want = [(p.returncode, p.stdout) for p in (run(s["orig"], i) for i in s["inputs"])]
    cmds = {"(original)": s["orig"], **s["candidates"]}
    ok = {k: c for k, c in cmds.items()
          if [(p.returncode, p.stdout) for p in (run(c, i) for i in s["inputs"])] == want}
    t = {k: [] for k in ok}
    for _ in range(runs):
        for k, c in ok.items():  # alternating, best of 3 per input
            t[k].append(sum(min(wall(c, i) for _ in range(3)) for i in s["inputs"]))
    base = statistics.median(t["(original)"])
    for k in sorted(cmds, key=lambda k: statistics.median(t[k]) if k in ok else float("inf")):
        if k in ok:
            m = statistics.median(t[k])
            print(f"{k:22s} {fmt(m):>10s} {fmt(min(t[k])) + ' - ' + fmt(max(t[k])):>23s} {base / m:9.2f}x")
        else:
            print(f"{k:22s} WRONG: output or exit code differs from the original")
    return 0


AA = '''
def ORIG(xs):
    t = 0
    for x in xs:
        t += x
    return t
def copy_of_orig(xs):
    t = 0
    for x in xs:
        t += x
    return t
CANDIDATES = {"incumbent": ORIG, "copy": copy_of_orig}
ROUTES = {"incumbent": "tuning", "copy": "tuning"}
CASE = (list(range(2000)),)
EDGE = [([],), ([1, 2, 3],)]
FLOOR = lambda xs: None
'''

SELFTEST = '''
def ORIG(xs):
    t = 0
    for x in xs:
        t += x
    return t
def wrong(xs):
    return float(sum(xs))
def guard_loose(xs):  # isinstance guard: lets an int subclass with odd + through
    if all(isinstance(x, int) for x in xs):
        return sum(int(x) for x in xs)
    return ORIG(xs)
def again(xs):
    return ORIG(xs)
CANDIDATES = {"incumbent": ORIG, "builtin": sum, "wrong": wrong, "guard_loose": guard_loose, "again": again}
ROUTES = {"incumbent": "tuning", "builtin": "C-loop", "wrong": "C-loop", "guard_loose": "layout", "again": "tuning"}
CASE = (list(range(1000)),)
EDGE = [([],), ([2**70, 1],), (["a"],), ([1, 2, 3],)]
FLOOR = lambda xs: None
SIZE = lambda n: (list(range(n)),)
SIZE_N = 2000
'''

if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["--child"]:
        child(a[1])
    elif a[:1] == ["--cmd"]:
        sys.exit(race_cmds(a[1], int(a[a.index("--runs") + 1]) if "--runs" in a else 3))
    elif a[:1] == ["--selftest"]:
        import tempfile
        d = tempfile.mkdtemp()
        p = os.path.join(d, "spec.py")
        open(p, "w").write(SELFTEST)
        r = json.loads(subprocess.run([sys.executable, __file__, "--child", p], capture_output=True, text=True,
                                      check=True).stdout.strip().splitlines()[-1])
        assert r["correct"] == {"incumbent": True, "builtin": True, "wrong": False, "guard_loose": False, "again": True}, r
        assert r["t"]["builtin"] < r["t"]["incumbent"], r
        assert 0.7 < r["grow"]["builtin"] < 1.3, r["grow"]  # linear
        out = subprocess.run([sys.executable, __file__, p, "--runs", "2"], capture_output=True, text=True).stdout
        assert "winner: builtin" in out, out
        assert "mutation score: 2/2 code mutants" in out and "noise: " in out, out
        ja = json.loads(subprocess.run([sys.executable, __file__, "--child", p], capture_output=True, text=True,
                                       check=True).stdout.strip().splitlines()[-1])
        assert ja["noise_pct"] >= 0, ja
        g = os.path.join(d, "guard.py")
        og = subprocess.run([sys.executable, __file__, p, "--runs", "1", "--emit-guard", g], capture_output=True, text=True).stdout
        assert "guard written" in og, og
        assert subprocess.run([sys.executable, g], capture_output=True).returncode == 0
        txt = re.sub(r", [0-9.e+-]+  # BASELINE", ", 1e-12  # BASELINE", open(g).read())
        open(g, "w").write(txt)
        assert subprocess.run([sys.executable, g], capture_output=True).returncode == 1  # 2x of nothing: fails
        pa = os.path.join(d, "aa.py")
        open(pa, "w").write(AA)
        for _ in range(2):  # A/A: a copy of the incumbent must never win; the incumbent keeps
            oa = subprocess.run([sys.executable, __file__, pa, "--runs", "3"], capture_output=True, text=True).stdout
            assert "winner: incumbent" in oa and "winner: copy" not in oa, oa
        def sgn(x):
            if x > 0:
                return 1
            return 2
        weak = mutation_score(sgn, [(5,)])
        strong = mutation_score(sgn, [(5,), (0,), (-1,), (1,)])
        assert weak[0] < weak[1] and weak[2] and len(strong[2]) < len(weak[2]), (weak, strong)
        assert mutation_score(sum, [([1],)])[3], "builtin ORIG has no source: n/a"
        open(p, "a").write("EDGE = EDGE + [([5],)]\n")
        lk = subprocess.run([sys.executable, __file__, p, "--runs", "1"], capture_output=True, text=True)
        assert lk.returncode == 2 and "LOCKED" in lk.stdout, lk.stdout
        q = os.path.join(d, "cmd.json")
        py = '"' + sys.executable + '"'
        json.dump({"orig": py + ' -c "print(sum(range({input})))"',
                   "candidates": {"formula": py + ' -c "n={input}; print(n*(n-1)//2)"',
                                  "off_by_one": py + ' -c "n={input}; print(n*(n+1)//2)"'},
                   "inputs": ["10", "1000"]}, open(q, "w"))
        c = subprocess.run([sys.executable, __file__, "--cmd", q, "--runs", "1"], capture_output=True, text=True).stdout
        assert "off_by_one             WRONG" in c and "formula" in c.split("WRONG")[0], c
        print("selftest ok")
    else:
        runs = int(a[a.index("--runs") + 1]) if "--runs" in a else 3
        gap = float(a[a.index("--gap") + 1]) if "--gap" in a else 1.25
        timeout = float(a[a.index("--timeout") + 1]) if "--timeout" in a else 600
        guard = a[a.index("--emit-guard") + 1] if "--emit-guard" in a else None
        sys.exit(parent(a[0], runs, gap, timeout, "--relock" in a, "--profile" in a, guard))
