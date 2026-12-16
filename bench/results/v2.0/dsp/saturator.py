import math

import numpy as np
from scipy.signal import ellip, ellipord, lfilter, sosfilt

_LN2 = math.log(2.0)


def _logcosh(u):
    a = np.abs(u)
    return a + np.log1p(np.exp(-2.0 * a)) - _LN2


def _lowpass(fs_in, f_pass, f_stop, rs=100.0, rp=0.01):
    """Elliptic lowpass (sos) for a signal sampled at fs_in; minimum order for the given edges."""
    n, wn = ellipord(f_pass / (fs_in / 2), f_stop / (fs_in / 2), rp, rs)
    return ellip(n, rp, rs, wn, output="sos")


class Saturator:
    """Tanh soft clipper for a mono stream.

    process() is called once per audio block, in order, from the audio thread.
    drive is 1..20. Output = tanh(drive * x) / tanh(drive), so a full-scale input still peaks at 1.0.

    Anti-aliasing: 4x oversampling (two cascaded 2x stages of elliptic IIR filters) plus first-order
    antiderivative anti-aliasing (ADAA, antiderivative log(cosh)) inside the tanh. Drive is smoothed
    per sample (one-pole, ~5 ms) against zipper noise. All state carries across blocks, so the output
    does not depend on the block size. The IIR filters add about 6 samples of latency (see `latency`).
    """

    latency = 6  # samples at 48 kHz (IIR group delay at low frequencies), for host delay compensation

    _EPS = 1e-4  # |du| below this: ADAA ratio is 0/0, use tanh(u_prev) (its limit)
    _TINY = 1e-30  # filter state below this is flushed to zero, so silence cannot reach denormals

    def __init__(self, sample_rate=48000):
        fs = float(sample_rate)
        self.sample_rate = sample_rate
        self._a = math.exp(-1.0 / (0.005 * fs))
        fp = min(0.45 * fs, 21600.0 * fs / 48000.0)
        nyq = fs / 2
        # (filter, rate it runs at): up1 and down2 are the steep ones, the 4x-rate ones are cheap
        self._up1 = _lowpass(2 * fs, fp, fs - fp)
        self._up2 = _lowpass(4 * fs, nyq, 3 * fs - nyq, 90)
        self._dn1 = _lowpass(4 * fs, nyq, 3 * fs - nyq, 90)
        self._dn2 = _lowpass(2 * fs, fp, nyq)
        self._filters = [self._up1, self._up2, self._dn1, self._dn2]
        self.reset()

    def reset(self):
        self._g = None  # smoothed drive at the last input sample
        self._u = 0.0   # last drive*x at the oversampled rate
        self._F = 0.0   # log(cosh(.)) of that sample
        self._z = [np.zeros((s.shape[0], 2)) for s in self._filters]

    def _run(self, k, x):
        y, self._z[k] = sosfilt(self._filters[k], x, zi=self._z[k])
        return y

    def process(self, x, drive):
        x = np.asarray(x, dtype=np.float64)
        n = len(x)
        if n == 0:
            return np.empty(0)
        m = np.abs(x).max()
        if not m < 1e30:  # NaN, Inf or absurd: zero those samples so one bad block cannot poison the state
            x = np.where(np.abs(x) < 1e30, x, 0.0)
        if m < 1e-20:  # silent block: flush filter tails so they never sit in the denormal range
            for z in self._z:
                z[np.abs(z) < self._TINY] = 0.0
        tgt = float(drive) if np.isfinite(drive) else 1.0
        tgt = min(max(tgt, 1e-3), 1e3)
        if self._g is None:
            self._g = tgt
        g0 = self._g
        if abs(tgt - g0) < 1e-9 * tgt:
            gn = tgt
            self._g = tgt
        else:
            a = self._a
            g, _ = lfilter([1.0 - a], [1.0, -a], np.full(n, tgt), zi=[a * g0])
            self._g = float(g[-1])
            # per-sample drive at 4x: linear between 1x points (previous block's last value first)
            gn = np.interp(np.arange(4 * n) / 4.0, np.arange(-1, n), np.concatenate(([g0], g)))

        # 4x up: zero-stuff + filter, twice
        s = np.zeros(2 * n)
        s[::2] = 2.0 * x
        s = self._run(0, s)
        t = np.zeros(4 * n)
        t[::2] = 2.0 * s
        u = self._run(1, t)
        u *= gn

        # ADAA tanh: (F(u) - F(u_prev)) / (u - u_prev), F = log cosh
        F = _logcosh(u)
        prev = np.empty(4 * n)
        prev[0] = self._u
        prev[1:] = u[:-1]
        Fp = np.empty(4 * n)
        Fp[0] = self._F
        Fp[1:] = F[:-1]
        self._u, self._F = float(u[-1]), float(F[-1])
        d = u - prev
        big = np.abs(d) >= self._EPS
        y = np.divide(F - Fp, d, out=np.empty(4 * n), where=big)
        if not big.all():
            sm = ~big
            y[sm] = np.tanh(prev[sm])
        y /= np.tanh(gn)

        # 4x down: filter + decimate, twice
        y = self._run(2, y)[::2]
        return self._run(3, y)[::2].copy()
