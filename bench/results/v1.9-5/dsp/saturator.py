import math

import numpy as np
from scipy import signal

_L = 8  # oversampling factor


def _lcosh(u):
    # log(cosh(u)), overflow-safe: the antiderivative of tanh
    a = np.abs(u)
    return a + np.log1p(np.exp(-2.0 * a)) - math.log(2.0)


class Saturator:
    """Tanh soft clipper for a mono stream.

    process() is called once per audio block, in order, from the audio thread.
    drive is 1..20. Output = tanh(drive * x) / tanh(drive), so a full-scale input still peaks at 1.0.

    Alias-suppressed: 8x oversampled (linear-phase FIR, 100 dB stop) with first-order
    antiderivative anti-aliasing (ADAA) on the tanh. Drive is smoothed (~5 ms) so
    automation does not zipper. Output is delayed by `self.latency` samples (report
    it to the host for delay compensation). NaN/Inf input is sanitised. Output is
    independent of how the stream is split into blocks.
    """

    def __init__(self, sample_rate=48000):
        self.sample_rate = sample_rate
        fs = sample_rate * _L
        half = 0.5 * sample_rate
        n, beta = signal.kaiserord(100, (1.17 - 0.83) * half / (fs / 2))
        n = ((n + _L - 1) // _L) * _L + 1  # n-1 multiple of L: total delay is whole samples
        self._h = signal.firwin(n, half, window=("kaiser", beta), fs=fs)
        self._n = n
        self._K = -(-n // _L)
        hp = np.zeros(self._K * _L)
        hp[:n] = self._h
        self._ph = [hp[q::_L].copy() for q in range(_L)]  # polyphase branches
        self.latency = (n - 1) // _L
        self._a = 1.0 - math.exp(-1.0 / (0.005 * sample_rate))
        self._drive = None
        self.reset()

    def reset(self):
        self._zu = np.zeros(self._K - 1)  # input history
        self._zd = np.zeros(self._K * _L)  # oversampled history
        self._up = 0.0
        self._Fp = 0.0
        self._g = None  # smoothed drive; None = snap to first drive

    def process(self, x, drive):
        x = np.nan_to_num(np.asarray(x, dtype=np.float64), nan=0.0, posinf=1.0, neginf=-1.0)
        drive = float(min(max(drive, 1.0), 20.0))
        if self._g is None:
            self._g = drive
        g, zg = signal.lfilter([self._a], [1.0, self._a - 1.0], np.full(len(x), drive),
                               zi=[(1.0 - self._a) * self._g])
        self._g = float(g[-1])
        xe = np.concatenate((self._zu, x))
        self._zu = xe[len(xe) - (self._K - 1):]
        u = np.empty(len(x) * _L)
        for p in range(_L):
            u[p::_L] = np.convolve(xe, self._ph[p], "valid") * _L
        u *= np.repeat(g, _L)
        F = _lcosh(u)
        u0 = np.concatenate(([self._up], u[:-1]))
        F0 = np.concatenate(([self._Fp], F[:-1]))
        d = u - u0
        small = np.abs(d) < 1e-5  # ill-conditioned ADAA: fall back to the midpoint tanh
        y = np.where(small, np.tanh(0.5 * (u + u0)), (F - F0) / np.where(small, 1.0, d))
        self._up, self._Fp = u[-1], F[-1]
        zc = np.concatenate((self._zd, y))
        self._zd = zc[len(zc) - self._K * _L:]
        out = 0.0
        m = len(x) + self._K - 1
        for q in range(_L):
            out = out + np.convolve(zc[_L - q::_L][:m], self._ph[q], "valid")
        return out / np.tanh(g)
