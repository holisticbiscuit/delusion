"""Fixed benchmark. Inputs, method and correctness check are frozen: do not edit after baseline."""
import json, random, statistics, sys, time
import funcs, reference

rng = random.Random(42)
words = ["".join(rng.choice("abcdefgh") for _ in range(rng.randint(3, 7))) for _ in range(3000)]


def deep(d, w):
    return [deep(d - 1, w) if d else rng.randint(0, 9) for _ in range(w)]


nums = rng.sample(range(-10**6, 10**6), 4000)
CASES = {
    "dedupe": ([rng.randint(0, 5000) for _ in range(20000)],),
    "fib": (27,),
    "count_primes": (20000,),
    "word_freq": (" ".join(rng.choice(words) for _ in range(20000)),),
    "two_sum": (nums, nums[-1] + nums[-2]),
    "matmul": ([[rng.randint(-9, 9) for _ in range(120)] for _ in range(120)],) * 2,
    "lcs_len": ("".join(rng.choice("ACGT") for _ in range(1200)), "".join(rng.choice("ACGT") for _ in range(1200))),
    "anagram_groups": (words,),
    "moving_average": ([rng.random() for _ in range(20000)], 500),
    "flatten": (deep(4, 9),),
}


def median_ms(fn, args, runs=5):
    ts = []
    for _ in range(runs):
        t = time.perf_counter(); fn(*args); ts.append((time.perf_counter() - t) * 1000)
    return statistics.median(ts)


def check(name, args):
    a, b = getattr(funcs, name)(*args), getattr(reference, name)(*args)
    if name == "moving_average":
        assert len(a) == len(b) and all(abs(x - y) <= 1e-9 * max(1, abs(y)) for x, y in zip(a, b)), name
    elif name == "anagram_groups":
        assert sorted(map(sorted, a)) == sorted(map(sorted, b)) and [g[0] for g in a] == [g[0] for g in b], name
    else:
        assert a == b, name


if __name__ == "__main__":
    which = sys.argv[1:] or list(CASES)
    res = {}
    for name in which:
        check(name, CASES[name])
        res[name] = median_ms(getattr(funcs, name), CASES[name])
        print(f"{name:15s} {res[name]:10.3f} ms", flush=True)
    json.dump(res, open(sys.argv[0].replace("bench.py", "last.json"), "w"))
