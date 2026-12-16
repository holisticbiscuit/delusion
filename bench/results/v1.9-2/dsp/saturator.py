import numpy as np
from scipy.signal import ellip, ellipord, lfilter, sosfilt, zpk2sos

_OS = 4


def _logcosh(u):
    a = np.abs(u)
    return a + np.log1p(np.exp(-2.0 * a)) - 0.6931471805599453


class Saturator:
    """Tanh soft clipper for a mono stream.

    process() is called once per audio block, in order, from the audio thread.
    drive is 1..20. Output = tanh(drive * x) / tanh(drive), so a full-scale input still peaks at 1.0.

    Real-time design: 4x oversampling (elliptic IIR, ~1 sample latency, no linear-phase pre-ring)
    plus first-order antiderivative anti-aliasing (ADAA) on the tanh; drive smoothed per sample
    (5 ms one-pole) against zipper noise; all state carries across blocks so the output does not
    depend on how the stream is split; NaN/Inf inputs are sanitised.
    """

    TAU = 0.005

    def __init__(self, sample_rate=48000):
        self.sample_rate = sample_rate
        self._a = float(np.exp(-1.0 / (self.TAU * sample_rate)))
        fs = _OS * sample_rate
        wp, ws = 0.4 * sample_rate, 0.5 * sample_rate + 0.04 * sample_rate
        n, wn = ellipord(wp / (fs / 2), ws / (fs / 2), 0.05, 90)
        self._sos = ellip(n, 0.05, 90, wn, output="sos")
        self.reset()

    def reset(self):
        k = self._sos.shape[0]
        self._zu = np.zeros((k, 2))
        self._zd = np.zeros((k, 2))
        self._g = None      # smoothed drive
        self._u = 0.0       # previous driven oversampled sample
        self._F = 0.0       # its antiderivative

    def process(self, x, drive):
        x = np.nan_to_num(np.asarray(x, dtype=np.float64), nan=0.0, posinf=1.0, neginf=-1.0)
        n = x.shape[0]
        if n == 0:
            return np.empty(0)
        d = np.clip(np.nan_to_num(np.asarray(drive, dtype=np.float64), nan=1.0), 1e-3, 100.0)
        d = np.broadcast_to(d, (n,))
        if self._g is None:
            self._g = float(d[0])
        a = self._a
        g, _ = lfilter([1.0 - a], [1.0, -a], d, zi=[a * self._g])
        self._g = float(g[-1])
        # upsample: zero-stuff then image-reject
        xs = np.zeros(n * _OS)
        xs[::_OS] = x * _OS
        xo, self._zu = sosfilt(self._sos, xs, zi=self._zu)
        go = np.repeat(g, _OS)
        u = np.clip(go * xo, -50.0, 50.0)
        F = _logcosh(u)
        up = np.concatenate(([self._u], u[:-1]))
        Fp = np.concatenate(([self._F], F[:-1]))
        self._u, self._F = float(u[-1]), float(F[-1])
        du = u - up
        small = np.abs(du) < 1e-5
        y = np.where(small, np.tanh(0.5 * (u + up)), (F - Fp) / np.where(small, 1.0, du))
        y = y / np.tanh(go)
        yf, self._zd = sosfilt(self._sos, y, zi=self._zd)
        return yf[::_OS].copy()
