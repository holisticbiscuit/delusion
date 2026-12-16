import math

import numpy as np
from scipy import signal


class Saturator:
    """Tanh soft clipper for a mono stream (48 kHz nominal).

    process() is called once per audio block, in order, from the audio thread.
    drive is 1..20. Output = tanh(drive * x) / tanh(drive), so a full-scale input still peaks at 1.0.

    4x oversampled with first-order ADAA on the tanh (elliptic IIR, ~0.5 ms group delay at passband, state carried across
    blocks so any block split gives the same output). Drive is ramped linearly across each
    block from the previous block's value, so automation does not click.
    """

    OS = 4

    def __init__(self, sample_rate=48000):
        self.sample_rate = sample_rate
        fs = sample_rate * self.OS
        # passband to 20 kHz (or 0.42*fs), stopband from the original Nyquist, 100 dB
        pb = min(20000.0, 0.42 * sample_rate)
        n, wn = signal.ellipord(pb, 0.5 * sample_rate, 0.05, 100, fs=fs)
        self._sos = signal.ellip(n, 0.05, 100, wn, output="sos", fs=fs)
        self._nsec = self._sos.shape[0]
        self._up = np.zeros(self.OS)
        self.reset()

    def reset(self):
        self._zu = np.zeros((self._nsec, 2))
        self._zd = np.zeros((self._nsec, 2))
        self._drive = None
        self._vlast = 0.0

    def process(self, x, drive):
        x = np.asarray(x, dtype=np.float64)
        n = x.shape[0]
        if n == 0:
            return np.empty(0)
        drive = float(min(max(drive, 1.0), 20.0)) if drive == drive else 1.0
        d0 = drive if self._drive is None else self._drive
        self._drive = drive
        x = np.nan_to_num(x, nan=0.0, posinf=1.0, neginf=-1.0)

        m = n * self.OS
        up = np.zeros(m)
        up[:: self.OS] = x * self.OS
        up, self._zu = signal.sosfilt(self._sos, up, zi=self._zu)

        if d0 == drive:
            v = drive * up
            norm = 1.0 / math.tanh(drive)
        else:
            g = d0 + (drive - d0) * (np.arange(1, m + 1) / m)
            v = g * up
            norm = 1.0 / np.tanh(g)
        # first-order antiderivative anti-aliasing of tanh: F(v) = log(cosh(v))
        vp = np.empty(m + 1)
        vp[0] = self._vlast
        vp[1:] = v
        self._vlast = v[-1]
        a = np.abs(vp)
        F = a + np.log1p(np.exp(-2.0 * a)) - math.log(2.0)
        dv = vp[1:] - vp[:-1]
        small = np.abs(dv) < 1e-6
        y = np.where(small, np.tanh(0.5 * (vp[1:] + vp[:-1])),
                     (F[1:] - F[:-1]) / np.where(small, 1.0, dv)) * norm

        y, self._zd = signal.sosfilt(self._sos, y, zi=self._zd)
        return y[:: self.OS].copy()
