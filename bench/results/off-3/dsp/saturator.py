import math

import numpy as np

_LN2 = math.log(2.0)


def _logcosh(u):
    # antiderivative of tanh, overflow-safe
    a = np.abs(u)
    return a + np.log1p(np.exp(-2.0 * a)) - _LN2


class Saturator:
    """Tanh soft clipper for a mono stream.

    process() is called once per audio block, in order, from the audio thread.
    drive is 1..20. Output = tanh(drive * x) / tanh(drive), so a full-scale input still peaks at 1.0.

    Same tanh curve as before, but: vectorised (no per-sample Python loop), first-order
    antiderivative antialiasing (ADAA) to cut aliasing at high drive, drive smoothed over
    ~5 ms so automation does not zipper, state carried across blocks so output does not
    depend on block size. ADAA adds ~half a sample of delay.
    """

    RAMP = 240  # drive smoothing time in samples (5 ms at 48 kHz)

    def __init__(self, sample_rate=48000):
        self.sample_rate = sample_rate
        self.ramp = max(1, int(round(0.005 * sample_rate)))
        self.reset()

    def reset(self):
        self._drive = None  # current (smoothed) drive
        self._u1 = 0.0      # previous drive*x
        self._ramp_left = 0
        self._step = 0.0
        self._target = None

    def process(self, x, drive):
        x = np.asarray(x, dtype=np.float64).ravel()
        n = x.size
        if n == 0:
            return np.empty(0)
        x = np.where(np.isfinite(x), x, 0.0)
        target = float(min(max(drive, 1e-3), 1e3)) if np.isfinite(drive) else (self._target or 1.0)

        if self._drive is None:
            self._drive = target
            self._target = target
        if target != self._target:  # new automation value: ramp from current drive
            self._target = target
            self._ramp_left = self.ramp
            self._step = (target - self._drive) / self.ramp

        # per-sample drive: linear ramp, then hold
        k = min(n, self._ramp_left)
        d = np.empty(n)
        if k:
            d[:k] = self._drive + self._step * np.arange(1, k + 1)
            self._ramp_left -= k
            if self._ramp_left == 0:
                d[k - 1] = target
        d[k:] = d[k - 1] if k else self._drive
        self._drive = float(d[-1])

        u = d * x
        u_prev = np.concatenate(([self._u1], u[:-1]))
        self._u1 = float(u[-1])

        du = u - u_prev
        small = np.abs(du) < 1e-4
        safe = np.where(small, 1.0, du)
        y = np.where(small, np.tanh(0.5 * (u + u_prev)),
                     (_logcosh(u) - _logcosh(u_prev)) / safe)
        return y / np.tanh(d)
