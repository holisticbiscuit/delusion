import math

import numpy as np
from scipy.signal import lfilter


class Saturator:
    """Tanh soft clipper for a mono stream.

    process() is called once per audio block, in order, from the audio thread.
    drive is 1..20. Output = tanh(drive * x) / tanh(drive), so a full-scale input still peaks at 1.0.

    Real-time changes vs the naive loop:
    - vectorised (no per-sample Python loop)
    - first-order antiderivative antialiasing (ADAA, ln cosh): far less aliasing, zero latency
    - drive is smoothed with a fixed-time-constant one-pole, so automation does not zipper/click
    - all state carries across blocks, so output is independent of how the stream is split
    """

    SMOOTH_MS = 5.0
    EPS = 1e-4  # |du| below this: ADAA divide is ill-conditioned, use the midpoint tanh

    def __init__(self, sample_rate=48000):
        self.sample_rate = sample_rate
        self._a = math.exp(-1.0 / (self.SMOOTH_MS * 1e-3 * sample_rate))
        self.reset()

    def reset(self):
        self._drive = None  # smoother state (None = snap to first drive)
        self._u1 = 0.0      # previous drive*x
        self._f1 = 0.0      # ln cosh(previous u)

    @staticmethod
    def _lncosh(u):
        a = np.abs(u)
        return a + np.log1p(np.exp(-2.0 * a)) - math.log(2.0)

    def process(self, x, drive):
        x = np.asarray(x, dtype=np.float64)
        n = x.shape[0]
        if n == 0:
            return np.empty(0)
        x = np.nan_to_num(x, nan=0.0, posinf=1e3, neginf=-1e3)
        d_t = float(np.clip(drive if np.isfinite(drive) else 1.0, 1.0, 20.0))

        # per-sample smoothed drive; zi makes the one-pole continue across blocks
        if self._drive is None:
            self._drive = d_t
        a = self._a
        d, zf = lfilter([1.0 - a], [1.0, -a], np.full(n, d_t), zi=[a * self._drive])
        self._drive = float(d[-1])

        u = d * x
        up = np.concatenate(([self._u1], u[:-1]))
        f = self._lncosh(u)
        fp = np.concatenate(([self._f1], f[:-1]))
        du = u - up
        small = np.abs(du) < self.EPS
        y = np.tanh(0.5 * (u + up))
        big = ~small
        y[big] = (f[big] - fp[big]) / du[big]
        self._u1, self._f1 = float(u[-1]), float(f[-1])

        return y / np.tanh(d)
