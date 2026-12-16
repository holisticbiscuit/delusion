import math

import numpy as np
from scipy import signal
from scipy.special import spence

_LN2 = math.log(2.0)
_OS_STAGES = 3          # 2**3 = 8x oversampling, three cascaded elliptic IIR half-band-style stages
_SMOOTH_MS = 5.0        # drive smoothing time constant
_EPS = 1e-3             # ADAA ill-conditioning threshold (double precision)


def _logcosh(v):
    a = np.abs(v)
    return a + np.log1p(np.exp(-2.0 * a)) - _LN2


def _f2(v):
    # antiderivative of logcosh, odd, F2(0) = 0 (uses dilogarithm Li2(z) = spence(1 - z))
    a = np.abs(v)
    return np.sign(v) * (0.5 * a * a - a * _LN2 + 0.5 * spence(1.0 + np.exp(-2.0 * a)) + math.pi ** 2 / 24.0)


class Saturator:
    """Tanh soft clipper for a mono stream.

    process() is called once per audio block, in order, from the audio thread.
    drive is 1..20. Output = tanh(drive * x) / tanh(drive), so a full-scale input still peaks at 1.0.

    Same transfer curve as before, computed band-limited: 8x oversampling (elliptic IIR stages; no look-ahead
    but about 10 samples (0.2 ms) of low-frequency group delay, more near 20 kHz; report it or compensate dry/wet) plus second-order antiderivative antialiasing (ADAA2) on the tanh, with per-sample
    smoothed drive (no zipper noise on automation) and NaN/Inf-safe input. Block-size invariant to rounding.
    Note: a band-limited saturated signal can overshoot 1.0 between samples (up to about +3.5 dB for a
    hard-driven high tone), as any correctly band-limited clipper does; follow with a limiter if you need a ceiling.
    """

    def __init__(self, sample_rate=48000):
        self.sample_rate = sample_rate
        fs = float(sample_rate)
        self._sos = []
        for s in range(1, _OS_STAGES + 1):
            nyq = fs * 2 ** s / 2.0
            n, wn = signal.ellipord(0.45 * fs / nyq, 0.5 * fs * 2 ** (s - 1) / nyq, 0.1, 90.0)
            self._sos.append(signal.ellip(n, 0.1, 90.0, wn, output="sos"))
        self._alpha = 1.0 - math.exp(-1.0 / (_SMOOTH_MS * 1e-3 * fs))
        self.reset()

    def reset(self):
        self._g = None
        self._hist = np.zeros(2)  # u[n-2], u[n-1] of the oversampled, driven signal
        self._zu = [np.zeros((s.shape[0], 2)) for s in self._sos]
        self._zd = [np.zeros((s.shape[0], 2)) for s in self._sos]

    def _flush(self):
        # keep filter state out of the denormal range (a decaying tail would otherwise stall some CPUs)
        for z in self._zu + self._zd:
            z[np.abs(z) < 1e-30] = 0.0

    def process(self, x, drive):
        x = np.nan_to_num(np.asarray(x, dtype=float), nan=0.0, posinf=8.0, neginf=-8.0)
        n = len(x)
        if n == 0:
            return np.empty(0)
        # shortcut: |x| > 8 behaves like 8 (already fully saturated at drive >= 1); bounds filter state on garbage input
        x = np.clip(x, -8.0, 8.0)
        x[np.abs(x) < 1e-25] = 0.0
        d = float(drive) if drive == drive else 1.0
        d = min(max(d, 0.01), 100.0)
        if self._g is None:
            self._g = d
        if abs(self._g - d) > 1e-6:  # one-pole drive smoothing, closed form, identical for any block split
            g = d + (self._g - d) * (1.0 - self._alpha) ** np.arange(1, n + 1)
            self._g = g[-1]
            go = np.repeat(g, 2 ** _OS_STAGES)
        else:
            self._g = g = d
            go = d
        y = x
        for s in range(_OS_STAGES):
            z = np.zeros(2 * len(y))
            z[::2] = 2.0 * y
            y, self._zu[s] = signal.sosfilt(self._sos[s], z, zi=self._zu[s])
        u = go * y
        ext = np.concatenate((self._hist, u))
        self._hist = ext[-2:].copy()
        f2 = _f2(ext)
        u0, u1, u2 = ext[2:], ext[1:-1], ext[:-2]
        d10, d21, d20 = u0 - u1, u1 - u2, u0 - u2
        # divided differences; near-zero denominators (flat tops, silence) take the midpoint fallbacks below
        s10, s21, s20 = np.abs(d10) < _EPS, np.abs(d21) < _EPS, np.abs(d20) < _EPS
        d10[s10] = 1.0
        d21[s21] = 1.0
        a = (f2[2:] - f2[1:-1]) / d10
        b = (f2[1:-1] - f2[:-2]) / d21
        if s10.any():
            a[s10] = _logcosh(0.5 * (u0[s10] + u1[s10]))
        if s21.any():
            b[s21] = _logcosh(0.5 * (u1[s21] + u2[s21]))
        d20[s20] = 1.0
        y = 2.0 * (a - b) / d20
        if s20.any():
            # u0 ~ u2 (a sampled peak or a flat top): the exact limit with u0 = u2 = m, else the midpoint
            i = np.flatnonzero(s20)
            m = 0.5 * (u0[i] + u2[i])
            dm = u1[i] - m
            ok = np.abs(dm) >= _EPS
            dm[~ok] = 1.0
            lim = 2.0 * (f2[1:-1][i] - _f2(m) - _logcosh(m) * dm) / (dm * dm)
            y[i] = np.where(ok, lim, np.tanh(0.25 * (u0[i] + 2.0 * u1[i] + u2[i])))
        for s in reversed(range(_OS_STAGES)):
            y, self._zd[s] = signal.sosfilt(self._sos[s], y, zi=self._zd[s])
            y = y[::2]
        self._flush()
        return y / np.tanh(g)
