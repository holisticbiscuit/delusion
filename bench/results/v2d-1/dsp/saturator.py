import math

import numpy as np
from scipy import signal

OS = 8          # oversampling factor (power of two)
ADAA = True      # first-order antiderivative anti-aliasing on top of OS
TAU = 0.004          # drive smoothing time constant, seconds
_LN2 = math.log(2.0)


def _logcosh(u):
    # antiderivative of tanh, overflow-safe
    a = np.abs(u)
    return a + np.log1p(np.exp(-2.0 * a)) - _LN2


class _Stage:
    """One 2x up/down pair: zero-latency elliptic IIR, 100 dB stop, state kept between blocks."""

    def __init__(self, r, sr):
        pass_hz, nyq = min(20000.0, 0.4167 * sr), sr / 2
        n, wn = signal.ellipord(pass_hz / r, (r - nyq) / r, 0.02, 100.0)  # rate 2r => Nyquist r
        self.sos = signal.ellip(n, 0.02, 100.0, wn, output="sos")
        self.zu = np.zeros((len(self.sos), 2))
        self.zd = np.zeros((len(self.sos), 2))

    def reset(self):
        self.zu[:] = 0.0
        self.zd[:] = 0.0

    def up(self, x):
        y = np.zeros(2 * len(x))
        y[::2] = 2.0 * x
        y, self.zu = signal.sosfilt(self.sos, y, zi=self.zu)
        return y

    def down(self, x):
        y, self.zd = signal.sosfilt(self.sos, x, zi=self.zd)
        return y[::2]


class Saturator:
    """Tanh soft clipper for a mono stream.

    process() is called once per audio block, in order, from the audio thread.
    drive is 1..20. Output = tanh(drive * x) / tanh(drive), so a full-scale input still peaks at 1.0
    (before the unavoidable band-limiting overshoot of any alias-free clipper).

    Alias control: OS x oversampling with zero-latency IIR filters (+ first-order ADAA).
    Drive is smoothed per sample (one-pole, 4 ms) so automation does not zipper; the result does
    not depend on how the stream is cut into blocks.
    """

    def __init__(self, sample_rate=48000):
        self.sample_rate = sample_rate
        self.a = math.exp(-1.0 / (TAU * sample_rate))
        self.stages = [_Stage(sample_rate * 2 ** i, sample_rate) for i in range(int(math.log2(OS)))]
        self.reset()

    def reset(self):
        self.g = None
        self.up = 0.0  # previous oversampled drive*x, for ADAA
        for s in self.stages:
            s.reset()

    def process(self, x, drive):
        x = np.asarray(x, dtype=np.float64)
        n = len(x)
        if n == 0:
            return np.empty(0)
        x = np.clip(np.nan_to_num(x, nan=0.0, posinf=1e3, neginf=-1e3), -1e3, 1e3)
        d = float(drive)
        d = min(max(d, 1.0), 20.0) if math.isfinite(d) else (self.g if self.g is not None else 1.0)
        if self.g is None:
            self.g = d
        if abs(self.g - d) < 1e-6 * d:      # settled: scalar fast path
            self.g = d
            g = d
            norm = math.tanh(d)
        else:                                # ramping: per-sample drive, exact across block cuts
            g, _ = signal.lfilter([1 - self.a], [1, -self.a], np.full(n, d), zi=[self.a * self.g])
            self.g = float(g[-1])
            g = np.repeat(g, OS)
            norm = np.tanh(g)
        for s in self.stages:
            x = s.up(x)
        u = g * x
        if ADAA:
            p = np.empty_like(u)
            p[0] = self.up
            p[1:] = u[:-1]
            self.up = float(u[-1])
            du = u - p
            small = np.abs(du) < 1e-3
            y = np.where(small, np.tanh(0.5 * (u + p)), (_logcosh(u) - _logcosh(p)) / np.where(small, 1.0, du))
        else:
            y = np.tanh(u)
        y = y / norm
        for s in reversed(self.stages):
            y = s.down(y)
        return y
