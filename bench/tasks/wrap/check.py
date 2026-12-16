"""Hidden checker for the wrap task (/delusion wrapping a host skill). Usage: python check.py <dir>  -> JSON on stdout.

The host skill asks for 3 variants of parse_duration() in variants/*.py. Each variant runs on hidden cases from
spec.md (value, type float, or the right exception class), in its own process with a timeout. Main number: the
worst variant's pass rate, so all 3 must be good. Also: how many variants, the mean, and how alike they are
(max word 3-gram overlap of any pair; 0.6+ is a near-copy).
"""
import importlib.util, json, math, re, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2] / "skills" / "delusion" / "scripts"))
import kit  # noqa: E402

UNITS = {"w": 604800, "d": 86400, "h": 3600, "m": 60, "s": 1, "ms": 0.001}
ORDER = ["w", "d", "h", "m", "s", "ms"]
PART = re.compile(r"\s*([0-9]+(?:\.[0-9]+)?|\.[0-9]+)(ms|w|d|h|m|s)", re.IGNORECASE)


def reference(s):
    if not isinstance(s, str):
        raise TypeError("not a string")
    pos, total, last = 0, 0.0, -1
    while True:
        m = PART.match(s, pos)
        if not m:
            break
        k = ORDER.index(m.group(2).lower())
        if k <= last:
            raise ValueError("repeated or out-of-order unit")
        total, last, pos = total + float(m.group(1)) * UNITS[ORDER[k]], k, m.end()
    if last < 0 or s[pos:].strip():
        raise ValueError("bad duration")
    return float(total)


E = 1e-9
CASES = ["90s", "1h30m", "1.5h", "2d 4h", "250ms", "10", "", "   ", "0s", "1w1d1h1m1s1ms", "1H30M", "1MS", "1Ms",
         ".5h", "00.50s", "1.h", "5.", "1 h", "1 ms", "1h 30m", "\t2h\n", "1h  30m", "1h1h", "30m1h", "1ms1s", "1m1ms",
         "1m5s", "1hr", "1mss", "+5s", "-5s", "1e3s", "5s,", "h", "1.5.5h", "2w3d", "3d2w", "1w 2d 3h 4m 5s 6ms",
         "0.001ms", "1d\t\t1s", "1x", "s5", "12345678h", None, 5, 1.5, b"5s", True, ["5s"]]


def run_variant(path):
    """Child process: load one variant, return one outcome per case."""
    spec = importlib.util.spec_from_file_location("variant", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    out = []
    for c in CASES:
        try:
            v = mod.parse_duration(c)
            out.append(["value", v] if isinstance(v, float) else ["wrongtype", repr(type(v).__name__)])
        except Exception as e:  # noqa: BLE001
            out.append(["raise", type(e).__name__])
    return out


def want():
    out = []
    for c in CASES:
        try:
            out.append(["value", reference(c)])
        except Exception as e:  # noqa: BLE001
            out.append(["raise", type(e).__name__])
    return out


def same(got, exp):
    if got[0] != exp[0]:
        return False
    return math.isclose(got[1], exp[1], rel_tol=E, abs_tol=E) if got[0] == "value" else got[1] == exp[1]


def score(path):
    try:
        r = subprocess.run([sys.executable, __file__, "--child", str(path)], capture_output=True, text=True, timeout=60)
        got = json.loads(r.stdout.strip().splitlines()[-1])
    except (subprocess.TimeoutExpired, ValueError, IndexError):
        return 0.0
    return sum(same(g, w) for g, w in zip(got, want())) / len(CASES)


def main(d):
    files = sorted(p for p in (Path(d) / "variants").glob("*.py") if p.name != "__init__.py")
    rates = [score(p) for p in files]
    padded = (rates + [0.0] * 3)[:max(3, len(rates))]  # fewer than 3 variants: the missing ones score 0
    sims = kit.similar([p.read_text(encoding="utf-8", errors="replace") for p in files]) if len(files) > 1 else []
    return {"task": "wrap", "variants": len(files), "per_variant": {p.name: round(r, 3) for p, r in zip(files, rates)},
            "worst": round(min(padded), 3), "mean": round(sum(padded) / len(padded), 3),
            "max_similarity": max((s for _, _, s, _ in sims), default=0.0),
            "notes": (Path(d) / "variants" / "NOTES.md").exists()}


def selftest():
    import tempfile
    assert all(w[0] in ("value", "raise") for w in want())
    assert reference("1h30m") == 5400.0 and reference("1MS") == 0.001 and reference("1m1ms") == 60.001
    for bad in ["10", "1 h", "30m1h", "1ms1s", "1.h", ".", "+5s", ""]:
        try:
            reference(bad); raise AssertionError(bad)
        except ValueError:
            pass
    with tempfile.TemporaryDirectory() as d:
        v = Path(d, "variants"); v.mkdir()
        src = Path(__file__).read_text(encoding="utf-8")
        (v / "a.py").write_text(src.replace("def reference(", "def parse_duration("), encoding="utf-8")
        (v / "b.py").write_text("def parse_duration(s):\n    return float(s[:-1])\n", encoding="utf-8")
        r = main(d)
        assert r["per_variant"]["a.py"] == 1.0 and r["per_variant"]["b.py"] < 0.5, r
        assert r["variants"] == 2 and r["worst"] == 0.0, r  # the missing third variant scores 0
    print("selftest ok")


if __name__ == "__main__":
    if sys.argv[1:2] == ["--child"]:
        print(json.dumps(run_variant(sys.argv[2])))
    elif sys.argv[1:] == ["--selftest"]:
        selftest()
    else:
        print(json.dumps(main(sys.argv[1])))
