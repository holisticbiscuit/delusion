"""DSP lens checker: measures a block processor the way a host would run it, and prints JSON. numpy only.

  python dsp_check.py path/to/module.py:ClassName [--fs 48000] [--kw drive=10] [--ref other.py:Class] [--level 0.9]
  python dsp_check.py --selftest

The class: ClassName(sample_rate) with process(x, **kw) -> array of len(x); reset() optional. For C++ or a plugin,
wrap an offline renderer in such a class (write a WAV, run the renderer, read the result).

Axes (lower is better unless noted):
  alias_db        power off the harmonic bins / on them; bin-centred sine near fs/9.6 (5 kHz at 48 kHz) at --level
  thdn_db         THD+N at 1 kHz, --level (everything but the fundamental / the fundamental)
  response_db     small-signal gain (-60 dBFS) at 100 Hz .. 0.45 fs relative to 1 kHz (0 = flat; higher is not better)
  block_diff      max |one long block - the same audio in block sizes 1, 3, 64, 4096 and random|
  silence_peak    max |y| for silent input            peak: max |y| for a full-scale square
  nan_recovers    finite output after NaN and Inf blocks, without reset() (higher is better)
  cpu_us_<n>      median microseconds per block of n samples (64, 512, 4096)
  denormal_ratio  time per block in a decaying tail near 1e-38 / time per normal block (1 = no denormal stall)
  null_db         with --ref: difference from the reference after latency alignment (lower = closer)
"""
import importlib.util, json, statistics, sys, time
from pathlib import Path

import numpy as np


def load(spec_str):
    path, cls = spec_str.rsplit(":", 1)
    sys.path.insert(0, str(Path(path).resolve().parent))
    spec = importlib.util.spec_from_file_location(Path(path).stem + "_dut", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return getattr(mod, cls)


class Dut:
    def __init__(self, cls, fs, kw):
        self.cls, self.fs, self.kw = cls, fs, kw

    def new(self):
        p = self.cls(self.fs)
        if hasattr(p, "reset"):
            p.reset()
        return p

    def run(self, x, block=512):
        p = self.new()
        return np.concatenate([np.asarray(p.process(x[i:i + block].copy(), **self.kw), float)
                               for i in range(0, len(x), block)]) if len(x) else np.zeros(0)


def bh(n):
    k = np.arange(n) / n
    return 0.35875 - 0.48829 * np.cos(2 * np.pi * k) + 0.14128 * np.cos(4 * np.pi * k) - 0.01168 * np.cos(6 * np.pi * k)


def spectrum(d, k0, amp, N=65536, skip=8192):
    t = np.arange(N + skip) / d.fs
    y = d.run(amp * np.sin(2 * np.pi * (k0 * d.fs / N) * t))[skip:skip + N]
    return np.abs(np.fft.rfft(y * bh(N))) ** 2


def alias_db(d, level):
    N = 65536
    k0 = int(N / 9.6) | 1  # odd bin: harmonics do not fold onto each other
    p = spectrum(d, k0, level, N)
    harm = np.zeros(len(p), bool)
    for h in range(0, N // 2 // k0 + 1):
        harm[max(0, h * k0 - 6):h * k0 + 7] = True
    return 10 * np.log10(p[~harm].sum() / max(p[harm][7:].sum(), 1e-300) + 1e-300)


def thdn_db(d, level):
    N = 65536
    k0 = round(1000 * N / d.fs)
    p = spectrum(d, k0, level, N)
    fund = p[k0 - 6:k0 + 7].sum()
    rest = p[7:].sum() - fund
    return max(-300.0, 10 * np.log10(max(rest, 1e-300) / fund))


def response(d):
    N = 16384
    def gain(f):
        k = max(1, round(f * N / d.fs))
        return np.sqrt(spectrum(d, k, 1e-3, N, 4096)[k])
    ref = gain(1000)
    return {f"{int(f)}": round(float(20 * np.log10(gain(f) / ref)), 3) for f in [100, 0.25 * d.fs, 0.375 * d.fs, 0.45 * d.fs]}


def block_diff(d):
    rng = np.random.default_rng(3)
    n = 40000
    x = 0.7 * np.sin(2 * np.pi * 440 * np.arange(n) / d.fs) + 0.2 * rng.standard_normal(n)
    one = np.asarray(d.new().process(x.copy(), **d.kw), float)
    p, parts, i = d.new(), [], 0
    fixed = [1, 3, 64, 4096, 1, 777, 32]
    while i < n:
        b = fixed[len(parts)] if len(parts) < len(fixed) else int(rng.integers(1, 4097))
        parts.append(np.asarray(p.process(x[i:i + b].copy(), **d.kw), float)); i += b
    y = np.concatenate(parts)
    return float(np.max(np.abs(one - y))) if len(one) == len(y) == n else float("inf")


def cpu(d, n, reps=200):
    p = d.new()
    blk = 0.5 * np.sin(2 * np.pi * 440 * np.arange(n) / d.fs)
    for _ in range(10):
        p.process(blk.copy(), **d.kw)
    ts = []
    for _ in range(reps):
        t = time.perf_counter(); p.process(blk.copy(), **d.kw); ts.append(time.perf_counter() - t)
    return statistics.median(ts) * 1e6


def denormal_ratio(d, n=512):
    p = d.new()
    loud = 0.9 * np.sin(2 * np.pi * 440 * np.arange(n) / d.fs)
    tiny = loud * 1e-38
    for _ in range(10):
        p.process(loud.copy(), **d.kw)
    a = [(lambda t: (p.process(loud.copy(), **d.kw), time.perf_counter() - t)[1])(time.perf_counter()) for _ in range(50)]
    b = [(lambda t: (p.process(tiny.copy(), **d.kw), time.perf_counter() - t)[1])(time.perf_counter()) for _ in range(50)]
    return statistics.median(b) / statistics.median(a)


def null_db(d, ref):
    n = d.fs
    x = 0.8 * np.sin(2 * np.pi * 101 * np.arange(n) / d.fs) + 0.1 * np.sin(2 * np.pi * 2017 * np.arange(n) / d.fs)
    y, r = d.run(x), ref.run(x)
    seg = slice(4096, n - 2048)
    lag = min(range(-256, 257), key=lambda L: np.sum((y[seg] - np.roll(r, L)[seg]) ** 2))
    diff = y[seg] - np.roll(r, lag)[seg]
    return float(20 * np.log10(np.sqrt(np.mean(diff ** 2)) / np.sqrt(np.mean(r[seg] ** 2)) + 1e-300)), lag


def check(cls, fs=48000, kw=None, ref=None, level=0.9):
    d = Dut(cls, fs, kw or {})
    out = {"alias_db": alias_db(d, level), "thdn_db": thdn_db(d, level), "response_db": response(d),
           "block_diff": block_diff(d), "silence_peak": float(np.max(np.abs(d.run(np.zeros(8192)))))}
    sq = np.sign(np.sin(2 * np.pi * 1000 * np.arange(16384) / fs + 0.1))
    out["peak"] = float(np.max(np.abs(d.run(sq))))
    p = d.new()
    for bad in (np.full(512, np.nan), np.full(512, np.inf)):
        try:
            p.process(bad, **d.kw)
        except Exception:  # raising on garbage is allowed; poisoning later blocks is not
            pass
    clean = np.asarray(p.process(0.5 * np.sin(np.arange(4096) / 10), **d.kw), float)
    out["nan_recovers"] = bool(np.all(np.isfinite(clean[-2048:])))
    for n in (64, 512, 4096):
        out[f"cpu_us_{n}"] = cpu(d, n, 200 if n < 4096 else 50)
    out["denormal_ratio"] = denormal_ratio(d)
    if ref is not None:
        out["null_db"], out["null_lag"] = null_db(d, Dut(ref, fs, kw or {}))
    return {k: (float(v) if isinstance(v, (np.floating, np.integer)) else v) for k, v in out.items()}


def selftest():
    class Lin:
        def __init__(self, fs): pass
        def process(self, x, **kw): return 0.5 * np.asarray(x, float)

    class Clip(Lin):
        def process(self, x, drive=10.0): return np.tanh(drive * np.asarray(x, float)) / np.tanh(drive)

    class Leaky(Lin):  # one-pole state: a NaN block poisons it for good
        def __init__(self, fs): self.z = 0.0
        def process(self, x, **kw):
            y = np.empty(len(x))
            for i, v in enumerate(x):
                self.z = 0.5 * self.z + 0.5 * v; y[i] = self.z
            return y

    a = check(Lin, kw={})
    assert a["alias_db"] < -90 and a["block_diff"] == 0 and a["nan_recovers"] and a["thdn_db"] >= -300, a
    assert check(Leaky)["nan_recovers"] is False
    assert all(abs(v) < 0.01 for v in a["response_db"].values()), a
    b = check(Clip, kw={"drive": 10.0}, ref=Clip)
    assert b["alias_db"] > -40 and b["peak"] <= 1.0 and b["null_db"] < -200, b
    print("selftest ok")


if __name__ == "__main__":
    args = sys.argv[1:]
    if args == ["--selftest"]:
        selftest(); sys.exit(0)
    if not args:
        print(__doc__); sys.exit(2)
    opt = lambda k, dflt=None: args[args.index(k) + 1] if k in args else dflt
    kw = {}
    for i, a in enumerate(args):
        if a == "--kw":
            k, v = args[i + 1].split("=", 1)
            kw[k] = float(v) if v.replace(".", "", 1).lstrip("-").isdigit() else v
    ref = load(opt("--ref")) if opt("--ref") else None
    print(json.dumps(check(load(args[0]), int(opt("--fs", 48000)), kw, ref, float(opt("--level", 0.9)))))
