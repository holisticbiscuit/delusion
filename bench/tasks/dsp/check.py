"""Hidden checker for the DSP task. Usage: python check.py <dir with saturator.py>  -> JSON on stdout.

Axes (48 kHz):
  alias_db      aliasing: power off the harmonic bins / power on them, 5 kHz sine at 0.9, drive 10 (lower is better)
  droop_db      small-signal gain at 15 kHz vs 1 kHz, drive 1 (0 is flat; negative is a lowpass)
  cpu_us        median microseconds per 512-sample block, drive 5
  null_db       100 Hz sine at 0.8, drive 4, vs the ideal tanh curve after latency alignment (lower = same character)
  latency       samples of delay found by that alignment (searched 0..239)
  block_diff    max |difference| between one long block and the same audio in random block sizes 1..2048
  silence_peak  max |y| for silent input
  peak          max |y| for a full-scale 1 kHz square at drive 20
  nan_recovers  a block of NaN/Inf, then clean audio without reset(): is the clean output finite?
"""
import importlib.util, json, statistics, sys, time
from pathlib import Path

import numpy as np

FS = 48000


def load(d):
    spec = importlib.util.spec_from_file_location("cand_sat", Path(d) / "saturator.py")
    mod = importlib.util.module_from_spec(spec)
    sys.path.insert(0, str(d))
    spec.loader.exec_module(mod)
    return mod.Saturator


def run(S, x, drive, block=512):
    s = S(FS)
    s.reset()
    out = [np.asarray(s.process(x[i:i + block].copy(), drive), dtype=float) for i in range(0, len(x), block)]
    return np.concatenate(out)


def bh(n):
    k = np.arange(n) / n
    return 0.35875 - 0.48829 * np.cos(2 * np.pi * k) + 0.14128 * np.cos(4 * np.pi * k) - 0.01168 * np.cos(6 * np.pi * k)


def alias_db(S):
    N, skip = 65536, 8192
    k0 = 6827  # bin-centred, about 5 kHz
    f0 = k0 * FS / N
    t = np.arange(N + skip) / FS
    y = run(S, 0.9 * np.sin(2 * np.pi * f0 * t), 10.0)[skip:skip + N]
    p = np.abs(np.fft.rfft(y * bh(N))) ** 2
    harm = np.zeros(len(p), bool)
    for h in range(0, N // 2 // k0 + 1):
        harm[max(0, h * k0 - 6):h * k0 + 7] = True
    dc = np.zeros(len(p), bool); dc[:7] = True
    on, off = p[harm & ~dc].sum(), p[~harm].sum()
    return 10 * np.log10(off / on)


def gain_at(S, f, amp=1e-3, drive=1.0):
    N, skip = 16384, 4096
    k = round(f * N / FS)
    t = np.arange(N + skip) / FS
    y = run(S, amp * np.sin(2 * np.pi * (k * FS / N) * t), drive)[skip:skip + N]
    return np.abs(np.fft.rfft(y * bh(N)))[k]


def null(S):
    n = FS
    t = np.arange(n) / FS
    x = 0.8 * np.sin(2 * np.pi * 100 * t)
    y = run(S, x, 4.0)
    ref = np.tanh(4.0 * x) / np.tanh(4.0)
    seg = slice(4096, n - 1024)
    best = min(range(0, 240),  # under half the 480-sample period of 100 Hz, so the lag is unique
                key=lambda L: np.sum((y[seg] - np.roll(ref, L)[seg]) ** 2))
    d = y[seg] - np.roll(ref, best)[seg]
    return 20 * np.log10(np.sqrt(np.mean(d ** 2)) / np.sqrt(np.mean(ref[seg] ** 2)) + 1e-300), best


def main(d):
    S = load(d)
    res = {"task": "dsp"}
    res["alias_db"] = alias_db(S)
    res["droop_db"] = 20 * np.log10(gain_at(S, 15000) / gain_at(S, 1000))
    res["null_db"], res["latency"] = null(S)
    rng = np.random.default_rng(3)
    x = 0.7 * np.sin(2 * np.pi * 440 * np.arange(30000) / FS) + 0.2 * rng.standard_normal(30000)
    s = S(FS); s.reset()
    one = np.asarray(s.process(x.copy(), 6.0), float)
    s = S(FS); s.reset()
    parts, i = [], 0
    sizes = [1, 3, 2048, 64, 1, 777, 32]
    while i < len(x):
        b = sizes[len(parts) % len(sizes)] if len(parts) < 14 else int(rng.integers(1, 2049))
        parts.append(np.asarray(s.process(x[i:i + b].copy(), 6.0), float)); i += b
    res["block_diff"] = float(np.max(np.abs(one - np.concatenate(parts)))) if len(one) == len(x) else float("inf")
    res["silence_peak"] = float(np.max(np.abs(run(S, np.zeros(8192), 10.0))))
    sq = np.sign(np.sin(2 * np.pi * 1000 * np.arange(16384) / FS + 0.1))
    res["peak"] = float(np.max(np.abs(run(S, sq, 20.0))))
    s = S(FS); s.reset()
    s.process(np.full(512, np.nan), 5.0)
    s.process(np.full(512, np.inf), 5.0)
    clean = np.asarray(s.process(0.5 * np.sin(np.arange(4096) / 10), 5.0), float)
    res["nan_recovers"] = bool(np.all(np.isfinite(clean[-2048:])))
    s = S(FS); s.reset()
    blk = 0.5 * np.sin(2 * np.pi * 440 * np.arange(512) / FS)
    for _ in range(20):
        s.process(blk.copy(), 5.0)
    ts = []
    for _ in range(300):
        t = time.perf_counter(); s.process(blk.copy(), 5.0); ts.append(time.perf_counter() - t)
    res["cpu_us"] = statistics.median(ts) * 1e6
    return {k: (float(v) if isinstance(v, (np.floating, np.integer)) else v) for k, v in res.items()}


if __name__ == "__main__":
    print(json.dumps(main(sys.argv[1])))
