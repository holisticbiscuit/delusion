"""High-resolution companion to bench.py (same CASES and correctness check).
bench.py times one call with perf_counter, too coarse for sub-microsecond functions.
This loops each call with timeit and reports best-of-5 per call, plus the empty-call floor.
Usage: python microbench.py [--ref] [names...]   (--ref also times reference.py, slow: ~1 min)"""
import sys, timeit
import funcs, reference
from bench import CASES, check

args = sys.argv[1:]
ref = "--ref" in args
names = [a for a in args if a != "--ref"] or list(CASES)


def per_call(fn, a):
    t = timeit.Timer(lambda: fn(*a))
    n, _ = t.autorange()  # loops per sample so one sample takes >= 0.2 s
    return min(t.repeat(5, n)) / n


floor = per_call(lambda *a: None, CASES["fib"])
print(f"{'empty call':15s} {floor * 1e6:12.4f} us")
for name in names:
    a = CASES[name]
    check(name, a)
    fast = per_call(getattr(funcs, name), a)
    line = f"{name:15s} {fast * 1e6:12.4f} us"
    if ref:
        slow = min(timeit.repeat(lambda: getattr(reference, name)(*a), number=1, repeat=3))
        line += f"   ref {slow * 1e3:10.1f} ms   {slow / fast:12,.0f}x"
    print(line, flush=True)
