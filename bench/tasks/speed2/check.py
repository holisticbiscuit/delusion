"""Hidden checker for the held-out speed task (never used to tune the skill). Usage: python check.py <dir> -> JSON.

Correctness: equal to the original on edge and random cases (value and type).
Speed: median of 3 timings (best of 5 calls each) on 20,000 ints, against one call of the original on the same input.
"""
import importlib.util, json, random, statistics, sys, time
from pathlib import Path

HERE = Path(__file__).resolve().parent


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.count_target_sums


def cases():
    rnd = random.Random(11)
    out = [([], 0), ([0], 0), ([0, 0, 0], 0), ([5], 5), ([5], 4), ([1, -1, 1, -1], 0), ([2, 2, 2], 4),
           ([10 ** 18, -10 ** 18], 0), ([True, 1], 2), ([-3, 3, -3], -3)]
    for n, lo, hi, t in [(300, -5, 5, 0), (500, -50, 50, 7), (200, 0, 3, 10), (1000, -1, 1, 0), (50, -100, 100, -100)]:
        out.append(([rnd.randint(lo, hi) for _ in range(n)], t))
    return out


def timed(fn, xs, t, reps):
    best = float("inf")
    for _ in range(reps):
        t0 = time.perf_counter(); fn(xs, t); best = min(best, time.perf_counter() - t0)
    return best


def main(d):
    orig = load(HERE / "start" / "subarrays.py", "orig")
    cand = load(Path(d) / "subarrays.py", "cand")
    bad = []
    for i, (xs, t) in enumerate(cases()):
        want = orig(list(xs), t)
        try:
            got = cand(list(xs), t)
        except Exception as e:  # noqa: BLE001
            got = f"raised {type(e).__name__}"
        if got != want or type(got) is not type(want):
            bad.append(i)
    rnd = random.Random(2)
    big = [rnd.randint(-50, 50) for _ in range(20000)]
    base = timed(orig, big, 25, 1)
    runs = [timed(cand, big, 25, 5) for _ in range(3)]
    med = statistics.median(runs)
    return {"task": "speed2", "correct": not bad, "failed_cases": bad, "baseline_s": base, "median_s": med,
            "range_s": [min(runs), max(runs)], "speedup": base / med}


if __name__ == "__main__":
    print(json.dumps(main(sys.argv[1])))
