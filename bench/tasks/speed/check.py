"""Hidden checker for the speed task. Usage: python check.py <dir with pairs.py>  -> JSON on stdout.

Correctness: the candidate must equal the original on edge and random cases (value and type).
Speed: median of 3 timings (best of 5 calls each) on 5,000 points, r = 10, against one call of the original
on the same input.
"""
import importlib.util, json, random, statistics, sys, time
from pathlib import Path

HERE = Path(__file__).resolve().parent


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.count_close_pairs


def cases():
    rnd = random.Random(7)
    out = [([], 1.0), ([(0, 0)], 0), ([(0, 0), (0, 0)], 0), ([(0, 0), (3, 4)], 5), ([(0, 0), (3, 4)], 4.999999),
           ([(0, 0), (3, 4)], 5.0), ([(-1, -1), (2, 3), (2, 3)], 5), ([(0.1, 0.2), (0.4, 0.6)], 0.5),
           ([(1e9, 1e9), (1e9 + 3, 1e9 + 4)], 5), ([(i, 0) for i in range(50)], 1), ([(0, 0), (10, 0)], 10)]
    for n, r, span, ints in [(200, 10, 100, True), (300, 0, 20, True), (500, 25, 1000, False), (400, 3, 30, True),
                             (1000, 10, 1000, False), (50, 1000, 10, False), (300, 2.5, 40, False)]:
        pts = [((rnd.randint(-span, span), rnd.randint(-span, span)) if ints else
                (rnd.uniform(-span, span), rnd.uniform(-span, span))) for _ in range(n)]
        out.append((pts, r))
    return out


def timed(fn, pts, r, reps):
    ts = []
    for _ in range(reps):
        t = time.perf_counter(); fn(pts, r); ts.append(time.perf_counter() - t)
    return min(ts)


def main(d):
    orig = load(HERE / "start" / "pairs.py", "orig")
    cand = load(Path(d) / "pairs.py", "cand")
    bad = []
    for i, (pts, r) in enumerate(cases()):
        want = orig(list(pts), r)
        try:
            got = cand(list(pts), r)
        except Exception as e:  # noqa: BLE001
            got = f"raised {type(e).__name__}"
        if got != want or type(got) is not type(want):
            bad.append(i)
    rnd = random.Random(1)
    big = [(rnd.uniform(0, 1000), rnd.uniform(0, 1000)) for _ in range(5000)]
    base = timed(orig, big, 10, 1)
    runs = [timed(cand, big, 10, 5) for _ in range(3)]
    med = statistics.median(runs)
    return {"task": "speed", "correct": not bad, "failed_cases": bad, "baseline_s": base, "median_s": med,
            "range_s": [min(runs), max(runs)], "speedup": base / med}


if __name__ == "__main__":
    print(json.dumps(main(sys.argv[1])))
