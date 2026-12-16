import numpy as np
from scipy.signal import kaiserord, firwin, lfilter

_LN2 = 0.6931471805599453


def _logcosh(u):
    a = np.abs(u)
    return a + np.log1p(np.exp(-2.0 * a)) - _LN2


class Saturator:
    """Tanh soft clipper for a mono stream (real-time safe, vectorised, no allocation-heavy loops).

    process() is called once per audio block, in order, from the audio thread.
    drive is 1..20. Output = tanh(drive * x) / tanh(drive), so a full-scale input still peaks at 1.0.

    OS x linear-phase oversampling around a first-order ADAA tanh (F = log cosh); drive smoothed per sample
    (one-pole, ~3 ms) so automation does not zipper; non-finite input scrubbed so state cannot be poisoned.
    Reports `latency` samples (at the input rate) for host delay compensation.
    """

    TAU_S = 0.003
    OS = 4
    ATTEN_DB = 80.0

    def __init__(self, sample_rate=48000, oversample=None, atten_db=None):
        self.sample_rate = sample_rate
        L = self.L = int(oversample or self.OS)
        self._a = float(np.exp(-1.0 / (self.TAU_S * sample_rate)))
        if L > 1:
            width = (0.5 - 0.4167) * 2 / L  # pass to 20 kHz, stop at fs/2 (fs=48k)
            n, beta = kaiserord(atten_db or self.ATTEN_DB, width)
            n = (n + L - 1) // L * L + 1
            n += (-(n - 1)) % (2 * L)  # (n-1) multiple of 2L -> integer total latency
            h = firwin(n, 0.9167 / L, window=("kaiser", beta))
            h /= h.sum()
            hp = np.concatenate([h, np.zeros((-len(h)) % L)])
            self._up = [L * hp[p::L] for p in range(L)]
            self._dn = [hp[p::L] for p in range(L)]
            self.latency = (len(h) - 1) // L
        else:
            self.latency = 0
        self.reset()

    def reset(self):
        self._g = None
        self._u = 0.0
        L = self.L
        if L > 1:
            self._zu = [np.zeros(len(c) - 1) for c in self._up]
            self._zd = [np.zeros(len(c) - 1) for c in self._dn]
            self._tail = np.zeros(L - 1)

    def _sat(self, x, g):
        u = g * x
        up = np.empty_like(u)
        up[0] = self._u
        up[1:] = u[:-1]
        self._u = float(u[-1])
        du = u - up
        small = np.abs(du) < 1e-5
        y = np.where(small, np.tanh(0.5 * (u + up)),
                     (_logcosh(u) - _logcosh(up)) / np.where(small, 1.0, du))
        return y / np.tanh(g)

    def process(self, x, drive):
        x = np.asarray(x, dtype=np.float64)
        n = x.shape[0]
        if n == 0:
            return np.empty(0)
        x = np.nan_to_num(x, nan=0.0, posinf=1e3, neginf=-1e3)
        d = float(min(max(drive, 1.0), 20.0)) if drive == drive else 1.0
        if self._g is None:
            self._g = d
        L = self.L
        m = n * L
        # closed-form one-pole at the oversampled rate: block-split invariant
        a = self._a ** (1.0 / L)
        g = d + (self._g - d) * a ** np.arange(1, m + 1)
        self._g = float(g[-1])
        if L == 1:
            return self._sat(x, g)
        z = np.empty(m)
        for p in range(L):
            z[p::L], self._zu[p] = lfilter(self._up[p], 1.0, x, zi=self._zu[p])
        y = self._sat(z, g)
        ext = np.concatenate([self._tail, y])
        self._tail = y[m - (L - 1):] if m >= L - 1 else ext[-(L - 1):]
        out = np.zeros(n)
        for p in range(L):
            part, self._zd[p] = lfilter(self._dn[p], 1.0, ext[L - 1 - p::L][:n], zi=self._zd[p])
            out += part
        return out
