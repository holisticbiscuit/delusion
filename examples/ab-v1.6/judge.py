"""Frozen A/B judge. Usage: python judge.py <dir with slow.py>. Inputs, method, checks fixed before any agent ran."""
import importlib.util, random, sys, timeit, os
here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, here)
import slow_ref as R

def load(d):
    spec = importlib.util.spec_from_file_location("cand", os.path.join(d, "slow.py"))
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m

def outcome(f, *a):
    try:
        v = f(*a); return ("ok", v, type(v))
    except Exception as e:
        return ("err", type(e).__name__, None)

def big_dst(n):  # trusted fast reference for big n: sum over d of d * floor(n/d)
    return sum(d * (n // d) for d in range(1, n + 1)) if n > 0 else 0

rng = random.Random(7)
nan1, nan2 = float("nan"), float("nan")
EDGE = {
 "count_inversions": [([],), ([1],), ([3, 1, 2],), ([2, 2, 1, 1],), ((5, 4, 3),), ([1.5, 1, True, 0.5],),
   (["b", "a", "c", "a"],), ([[2], [1], [1, 0]],), ([2**70, 1, -2**70, 5],), ([nan1, 1, 2, nan1, 0],),
   ([1, "a"],), ([rng.randint(-50, 50) for _ in range(300)],), ([rng.random() for _ in range(300)],),
   ("hello world",), ([False, True, 0, 1],)],
 "divisor_sum_total": [(0,), (-5,), (1,), (2,), (True,), (12,), (500,), (5.0,), ("3",), (None,)],
 "window_distinct": [([], 0), ([], 1), ([1, 2], 0), ([1, 2], 3), ([1, 2, 3], -1), ([1, 2, 2, 3, 1], 2),
   ([1, 1.0, True, 2], 2), ("abracadabra", 3), ([nan1, nan1, nan2], 2), ([[1], [1]], 1), ([1, 2], 1.0),
   ((1, 2, 1, 3), 2), ([rng.randint(0, 9) for _ in range(400)], 17), ([rng.randint(0, 3) for _ in range(50)], 50)],
}
BIG = {"divisor_sum_total": [10**5, 10**6, 12345678]}
rng2 = random.Random(42)
CASES = {
 "count_inversions": ([rng2.randint(0, 10**6) for _ in range(3000)],),
 "divisor_sum_total": (2000,),
 "window_distinct": ([rng2.randint(0, 200) for _ in range(20000)], 300),
}
FLOORS = {
 "count_inversions": lambda a: sorted(a[0]),
 "divisor_sum_total": lambda a: None,
 "window_distinct": lambda a: list(range(len(a[0]) - a[1] + 1)),
}

def per_call(fn, a):
    t = timeit.Timer(lambda: fn(*a)); n, _ = t.autorange(); return min(t.repeat(5, n)) / n

if __name__ == "__main__":
    m = load(sys.argv[1]); fails = []
    for name, cases in EDGE.items():
        for a in cases:
            if outcome(getattr(m, name), *a) != outcome(getattr(R, name), *a):
                fails.append(f"{name}{tuple(map(repr, a))[:2]}")
    for n in ([] if "--smoke" in sys.argv else BIG["divisor_sum_total"]):
        if outcome(m.divisor_sum_total, n) != ("ok", big_dst(n), int):
            fails.append(f"divisor_sum_total({n})")
    print("edge failures:", len(fails), fails[:6])
    for name, a in CASES.items():
        assert outcome(getattr(m, name), *a) == outcome(getattr(R, name), *a), name
        slow = min(timeit.repeat(lambda: getattr(R, name)(*a), number=1, repeat=1))
        fast = per_call(getattr(m, name), a)
        fl = per_call(FLOORS[name], (a,))
        print(f"{name:18s} slow {slow*1e3:9.2f} ms  fast {fast*1e6:10.2f} us  {slow/fast:12,.0f}x  floor {fl*1e6:9.2f} us  gap {fast/fl:6.2f}x", flush=True)
