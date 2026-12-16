import math

import numpy as np


def _logcosh(u):
    # stable log(cosh(u)): antiderivative of tanh
    a = np.abs(u)
    return a + np.log1p(np.exp(-2.0 * a)) - math.log(2.0)


class Saturator:
    """Tanh soft clipper for a mono stream.

    process() is called once per audio block, in order, from the audio thread.
    drive is 1..20. Output = tanh(drive * x) / tanh(drive), so a full-scale input still peaks at 1.0.

    Vectorised (no per-sample Python), zero latency, state carried across blocks:
    - first-order antiderivative anti-aliasing (ADAA) of tanh cuts the aliasing a plain tanh makes
    - drive is ramped linearly across each block from the previous value (no zipper steps)
    - block-size independent: splitting a stream differently gives the same output
    """

    def __init__(self, sample_rate=48000):
        self.sample_rate = sample_rate
        self.reset()

    def reset(self):
        self._u1 = 0.0      # previous drive*x
        self._d1 = None     # previous drive (None until first block)

    def process(self, x, drive):
        x = np.nan_to_num(np.asarray(x, dtype=np.float64), nan=0.0, posinf=1.0, neginf=-1.0)
        n = x.shape[0]
        if n == 0:
            return np.empty(0)
        d_new = max(float(drive), 1e-3)
        d0 = d_new if self._d1 is None else self._d1
        # d[i] ramps d0 -> d_new, reaching d_new at the last sample
        d = d0 + (d_new - d0) * (np.arange(1, n + 1) / n)
        u = d * x
        up = np.empty(n + 1)
        up[0] = self._u1
        up[1:] = u
        du = np.diff(up)
        Fd = np.diff(_logcosh(up))
        small = np.abs(du) < 1e-5
        # ADAA: (F(u1)-F(u0))/(u1-u0); near-equal samples fall back to tanh of the midpoint
        y = np.where(small, np.tanh(0.5 * (up[1:] + up[:-1])), Fd / np.where(small, 1.0, du))
        self._u1 = float(u[-1])
        self._d1 = d_new
        return y / np.tanh(d)
