"""Correctness-only: edge shapes at n >= 1000 (past small-input fallbacks), vs slow_ref."""
import random, sys
import slow_ref as R
from judge import load, outcome
rng = random.Random(11); nan = float("nan")
N = 1200
base = [rng.randint(-10**6, 10**6) for _ in range(N)]
inv = {
 "ints": base, "dups": [rng.randint(0, 5) for _ in range(N)], "floats": [rng.random() for _ in range(N)],
 "mixed_int_float": [x if i % 2 else x + 0.5 for i, x in enumerate(base)], "huge": [x * 2**70 for x in base],
 "nan": base[:600] + [nan] + base[600:], "bools": [rng.random() < .5 for _ in range(N)],
 "strings": [str(x) for x in base], "tuple": tuple(base), "int64_edge": [2**63 - 1, -2**63] * 600,
 "float_big": [float(2**60 + x) for x in base], "neg_zero": [0.0, -0.0] * 600,
}
win = {
 "ints": ([rng.randint(0, 50) for _ in range(5000)], 100), "mixed_1_1.0_True": ([rng.choice([1, 1.0, True, 2, 2.0]) for _ in range(3000)], 50),
 "nan_objs": ([rng.choice([nan, float("nan"), 1]) for _ in range(3000)], 40), "strings": ([rng.choice("abcde") for _ in range(3000)], 30),
 "huge": ([rng.randint(0, 5) * 2**70 for _ in range(3000)], 25), "k=n": ([rng.randint(0, 9) for _ in range(2000)], 2000),
 "k=1": (list(range(2000)), 1), "neg_zero": ([0.0, -0.0, 0] * 700, 7), "unhashable": ([[1]] * 1500, 3),
}
for d in sys.argv[1:]:
    m = load(d); bad = []
    for k, xs in inv.items():
        if outcome(m.count_inversions, xs) != outcome(R.count_inversions, xs): bad.append("inv:" + k)
    for k, a in win.items():
        if outcome(m.window_distinct, *a) != outcome(R.window_distinct, *a): bad.append("win:" + k)
    print(d, "failures:", bad, flush=True)
