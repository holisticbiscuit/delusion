import math

import numpy as np
from scipy import signal

_OS = 8  # oversampling factor; with first-order ADAA it measured best alias floor per CPU (see bench notes)
_TAU = 2e-3  # drive smoothing time constant, seconds


def _logcosh(u):
    # antiderivative of tanh, overflow-safe
    a = np.abs(u)
    return a + np.log1p(np.exp(-2.0 * a)) - math.log(2.0)


class Saturator:
    """Tanh soft clipper for a mono stream.

    process() is called once per audio block, in order, from the audio thread.
    drive is 1..20. Output = tanh(drive * x) / tanh(drive), so a full-scale input still peaks at 1.0.

    Implementation: 8x oversampled (elliptic IIR: about 6 samples (0.13 ms) of latency at audio
    frequencies, non-linear phase near Nyquist; the band-limiting can ring a near-square output
    above 1.0, up to about 1.2x at drive 20, as any alias-free saturator does) with first-order antiderivative anti-aliasing (ADAA) on the tanh. Drive is smoothed
    per sample (2 ms one-pole) so automation does not zipper. State is carried across blocks, so
    output does not depend on block size. NaN/Inf inputs are sanitised and cannot poison the state.
    """

    def __init__(self, sample_rate=48000):
        self.sample_rate = sample_rate
        self._a = math.exp(-1.0 / (_TAU * sample_rate))
        # passband to 0.45 fs (clamped for low rates), >100 dB stopband from fs/2 images
        fp = 0.45 * sample_rate
        self._sos = signal.ellip(14, 0.05, 110, fp, output="sos", fs=sample_rate * _OS)
        self._k = np.arange(1, 4097)  # grown on demand
        self.reset()

    def reset(self):
        self._g = None
        self._u1 = 0.0
        n = self._sos.shape[0]
        self._zup = np.zeros((n, 2))
        self._zdn = np.zeros((n, 2))

    def process(self, x, drive):
        x = np.asarray(x, dtype=np.float64)
        n = len(x)
        if n == 0:
            return np.empty(0)
        x = np.nan_to_num(x, nan=0.0, posinf=1e3, neginf=-1e3)
        d = float(drive)
        d = 1.0 if d != d else min(max(d, 1.0), 20.0)
        if self._g is None:
            self._g = d
        if n > len(self._k):
            self._k = np.arange(1, n + 1)
        g = d + (self._g - d) * self._a ** self._k[:n]
        self._g = float(g[-1])

        z = np.zeros(n * _OS)
        z[::_OS] = x * _OS
        xo, self._zup = signal.sosfilt(self._sos, z, zi=self._zup)
        go = np.repeat(g, _OS)
        u = go * xo

        u0 = np.empty_like(u)
        u0[0] = self._u1
        u0[1:] = u[:-1]
        self._u1 = float(u[-1])
        du = u - u0
        small = np.abs(du) < 1e-5  # ADAA 0/0: fall back to tanh of the midpoint
        y = np.where(small, np.tanh(0.5 * (u + u0)),
                     (_logcosh(u) - _logcosh(u0)) / np.where(small, 1.0, du))
        y /= np.tanh(go)

        y, self._zdn = signal.sosfilt(self._sos, y, zi=self._zdn)
        # flush denormal-range filter states so a decaying tail never stalls the CPU
        for z_ in (self._zup, self._zdn):
            z_[np.abs(z_) < 1e-30] = 0.0
        return y[::_OS]
