import math

import numpy as np
from scipy.signal import firwin, lfilter

_OS = 4            # oversampling factor
_SMOOTH_MS = 5.0   # drive smoothing time constant (kills zipper clicks on automation)
_EPS = 1e-6
_NTAPS = 65
_BETA = 9.0


def _logcosh(u):
    a = np.abs(u)
    return a + np.log1p(np.exp(-2.0 * a)) - math.log(2.0)


class Saturator:
    """Tanh soft clipper for a mono stream.

    process() is called once per audio block, in order, from the audio thread.
    drive is 1..20. Output = tanh(drive * x) / tanh(drive), so a full-scale input still peaks at 1.0
    (band-limiting can overshoot by up to ~9-19% on instantaneous steps; sines stay within ~1 dB-fraction).

    Alias-suppressed: 4x polyphase-free oversampling (linear-phase FIR) plus first-order
    antiderivative anti-aliasing (ADAA) on tanh. Latency is `latency` samples at the host rate.
    Drive is smoothed per sample; state carries across blocks, so output does not depend on block size.
    """

    def __init__(self, sample_rate=48000):
        self.sample_rate = sample_rate
        self._h = firwin(_NTAPS, 0.92 / _OS, window=("kaiser", _BETA))  # cutoff 0.92 * host Nyquist
        ntaps = _NTAPS
        self.latency = (ntaps - 1) / 2 / _OS  # host-rate samples (up + down filters)
        self._coef = 1.0 - math.exp(-1.0 / (_SMOOTH_MS * 1e-3 * sample_rate))
        self._k = (1.0 - self._coef) ** np.arange(1, 4097)
        self.reset()

    def reset(self):
        n = len(self._h) - 1
        self._g = None                       # smoothed drive (None: snap to first target)
        self._zu = np.zeros(n)               # upsampling FIR state
        self._zd = np.zeros(n)               # decimation FIR state
        self._u1 = 0.0                       # previous oversampled drive*x
        self._F1 = 0.0                       # its antiderivative

    def process(self, x, drive):
        x = np.asarray(x, dtype=np.float64)
        m = len(x)
        if m == 0:
            return np.empty(0)
        # sanitise: NaN/Inf must not poison filter state
        x = np.clip(np.nan_to_num(x, nan=0.0), -1e3, 1e3)
        d = min(max(float(drive), 1.0), 20.0) if drive == drive else 1.0
        if self._g is None:
            self._g = d
        if self._g == d:
            gu = d                                   # settled: scalar gain, no per-sample drive
        else:                                        # one-pole drive smoother, closed form
            g = d + (self._g - d) * self._k[:m] if m <= len(self._k) else \
                d + (self._g - d) * (1.0 - self._coef) ** np.arange(1, m + 1)
            self._g = float(g[-1])
            if abs(self._g - d) < 1e-9:
                self._g = d
            gu = np.repeat(g, _OS)
        xu = np.zeros(m * _OS + 1)
        xu[1::_OS] = x * _OS                         # zero-stuff, gain _OS
        xu[1:], self._zu = lfilter(self._h, 1.0, xu[1:], zi=self._zu)
        u = xu                                       # xu[0] slot holds previous u
        u[1:] *= gu
        u[0] = self._u1
        F = _logcosh(u)
        F[0] = self._F1
        du = u[1:] - u[:-1]
        small = np.abs(du) < _EPS
        y = np.where(small, np.tanh(0.5 * (u[1:] + u[:-1])), (F[1:] - F[:-1]) / np.where(small, 1.0, du))
        self._u1, self._F1 = float(u[-1]), float(F[-1])
        y /= np.tanh(gu)
        yd, self._zd = lfilter(self._h, 1.0, y, zi=self._zd)
        return yd[::_OS].copy()                      # not clipped: clipping the overshoot would re-alias
