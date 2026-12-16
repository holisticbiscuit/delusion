import math

import numpy as np
from scipy.signal import lfilter


def _logcosh(u):
    a = np.abs(u)
    return a + np.log1p(np.exp(-2.0 * a)) - math.log(2.0)  # overflow-safe


class Saturator:
    """Tanh soft clipper for a mono stream.

    process() is called once per audio block, in order, from the audio thread.
    drive is 1..20. Output = tanh(drive * x) / tanh(drive), so a full-scale input still peaks at 1.0.

    Real-time details: vectorized (no per-sample Python loop), drive is smoothed per sample
    (one-pole, ~5 ms) so automation does not zipper, and first-order antiderivative
    antialiasing (ADAA) cuts aliasing from the tanh. State carries across blocks, so output
    is independent of block size. Zero added latency apart from the ADAA half-sample.
    """

    SMOOTH_MS = 5.0

    def __init__(self, sample_rate=48000):
        self.sample_rate = sample_rate
        self._a = math.exp(-1.0 / (self.SMOOTH_MS * 1e-3 * sample_rate))
        self.reset()

    def reset(self):
        self._g = None      # smoothed drive
        self._u1 = 0.0      # previous g*x
        self._g1 = 1.0      # previous smoothed drive

    def process(self, x, drive):
        x = np.asarray(x, dtype=np.float64)
        n = x.size
        if n == 0:
            return np.empty(0)
        target = min(max(float(drive), 1.0), 20.0)
        if self._g is None:
            self._g, self._g1 = target, target
        # one-pole drive smoothing, state-carried across blocks
        zi = [self._g * self._a]
        g, _ = lfilter([1.0 - self._a], [1.0, -self._a], np.full(n, target), zi=zi)
        # ADAA on u = g*x, previous sample u1 (state)
        u = g * x
        up = np.empty(n)
        up[0] = self._u1
        up[1:] = u[:-1]
        du = u - up
        small = np.abs(du) < 1e-5
        safe = np.where(small, 1.0, du)
        y = np.where(small, np.tanh(0.5 * (u + up)),
                     (_logcosh(u) - _logcosh(up)) / safe)
        # normalise by smoothed drive (peak <= 1 for |x| <= 1)
        out = y / np.tanh(g)
        self._g, self._u1 = float(g[-1]), float(u[-1])
        return out
