"""Frozen race inputs for the ten functions: timed CASE from bench.py, EDGE inputs, and the floor ledger.
FLOORS are lower bounds every route must pay (read the input, build an output of the same size), not a route's
own conversions. Do not edit after the baseline."""
import os, random, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import reference as R
from bench import CASES
from gen import GEN

rng = random.Random(7)
nan = float("nan")
EDGE = {
 "dedupe": [([],), ([1],), ([3, 1, 3, 2, 1],), ([[1], [1], [2]],), ([1, True, 1.0, 0, False],), ("abca",), ((1, 2, 1),),
            ([nan, nan, 1],), ([2**70, 2**70, 1],), ([rng.randint(0, 50) for _ in range(500)],)],
 "fib": [(n,) for n in [*range(-5, 25), True, False, 2.0, 7.0, 10.5, -1.5]],
 "count_primes": [(n,) for n in (0, 1, 2, 3, 4, 10, 97, 100, 1000, -3, True)] + [(2.5,), ("7",)],
 "word_freq": [("",), ("a",), ("a b a  c\nb a",), ("x\ty\u00a0x",), (" ".join(rng.choice("abc") for _ in range(300)),)],
 "two_sum": [([rng.randint(-5, 5) for _ in range(rng.randint(0, 12))], rng.randint(-6, 6)) for _ in range(150)]
            + [([1.5, 2.5, 3], 4.0), ([2**70, 1, 2**70 - 1], 2**70), ([True, 1, 0], 2), ([], 0), ([1, 2], nan)],
 "matmul": [([[1, 2], [3, 4]], [[5], [6]]), ([[1.5, 2.25]], [[0.1], [0.2]]), ([[10**30, 1]], [[10**30], [2]]),
            ([[True, 2]], [[3], [False]]), ([[1, 2], [3]], [[1], [2]]), ([[rng.randint(-9, 9) for _ in range(30)] for _ in range(30)],) * 2],
 "lcs_len": [("".join(rng.choice("ab c") for _ in range(rng.randint(0, 15))), "".join(rng.choice("abd") for _ in range(rng.randint(0, 15)))) for _ in range(150)]
            + [([1, 2, 3], [3, 2, 1]), ([nan, 1], [nan, 1]), ((1.0, 2), [1, 2]), ("", "abc")],
 "anagram_groups": [([],), (["ab", "ba", "c", "abc", "cab", "c"],), ([[1, 2], [2, 1]],), (["a", 1],), (("ab", "ba"),),
                    ([rng.choice(["abc", "bca", "xy", "yx", "z"]) for _ in range(200)],)],
 "moving_average": [([1, 2, 3, 4], 2), ([1, 2], 3), ([5], 1), ([1.0, 2.0, 3.0], 3), ([1e300, 1e300, -1e300], 2), ([1, 2], 0),
                    ([rng.random() for _ in range(300)], 17), ([nan, 1.0, 2.0], 2)],
 "flatten": [([],), ([1, [2, [3, [4]], 5]],), ([[], [[]], 7],), ([(1, 2), [3, "ab"]],), ([[[1]], [2]],), ([[1, 2], [3, 4]],)],
}
out_flat = R.flatten(CASES["flatten"][0])
xs, k = CASES["moving_average"]
FLOORS = {
 "dedupe": lambda items: list(items),
 "fib": lambda n: None,
 "count_primes": lambda n: None,
 "word_freq": lambda text: text.count(" "),
 "two_sum": lambda nums, target: list(nums),
 "matmul": lambda a, b: ([r[:] for r in a], [r[:] for r in b], [r[:] for r in a]),
 "lcs_len": lambda a, b: (a.count("A"), b.count("A")),
 "anagram_groups": lambda words: list(words),
 "moving_average": lambda xs, k: list(map((1.0).__mul__, xs[:len(xs) - k + 1])),
 "flatten": lambda nested: list(out_flat),
}


def spec(name, candidates, routes):
    """Fill a spec module's globals for race.py."""
    return dict(ORIG=getattr(R, name), CANDIDATES=candidates, ROUTES=routes, CASE=CASES[name],
                EDGE=EDGE[name], FLOOR=FLOORS[name], EQ=EQ.get(name), GEN=GEN[name])


def _close(a, b):  # bench.py's tolerance for moving_average; nan matches nan
    return len(a) == len(b) and all(x == y or abs(x - y) <= 1e-9 * max(1, abs(y)) or (x != x and y != y) for x, y in zip(a, b))


EQ = {"moving_average": _close}
