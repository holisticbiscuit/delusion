import math

import numpy as np
from scipy.signal import ellip, lfilter, sosfilt

_LN2 = math.log(2.0)


def _logcosh(u):
    # antiderivative of tanh, overflow-safe for any |u|
    a = np.abs(u)
    return a + np.log1p(np.exp(-2.0 * a)) - _LN2


class Saturator:
    """Tanh soft clipper for a mono stream.

    process() is called once per audio block, in order, from the audio thread.
    drive is 1..20. Output = tanh(drive * x) / tanh(drive), normalised so a full-scale input reaches 1.0.

    Design (all of it measured against the original, see bench_saturator.py):
      * drive is smoothed per sample (one pole, 5 ms) so automation does not zipper;
      * the tanh runs at OS x the sample rate, with a first-order antiderivative-antialiased (ADAA1) tanh,
        between two elliptic IIR filters (flat to 21.6 kHz at 48 kHz);
      * NaN/Inf input is sanitised, so filter state can never be poisoned; denormal tails are flushed.
    x must be float samples in about -1..1 (not int PCM); output is float64. Drive outside 1..20 is clamped.
    Latency: no look-ahead, but the IIR filters delay the signal by about 5 samples at 1 kHz, 15 at 5 kHz, 35 at 15 kHz (measured, 48 kHz; more near
    the band edge), so a dry path cannot be aligned exactly. Band-limiting also means the output can
    overshoot 1.0 between samples (up to about +40% on a full-scale square at drive 20), contrary to the
    "peaks at 1.0" of the original: leave headroom after this stage, or true-peak limit it.
    """

    OS = 8  # oversampling factor; 4 is about half the CPU at 18 dB more aliasing at drive 20
    TAU = 0.005  # drive smoothing time constant, seconds

    def __init__(self, sample_rate=48000):
        self.sample_rate = sample_rate
        self._a = 1.0 - math.exp(-1.0 / (self.TAU * sample_rate))
        edge = 0.45 * sample_rate  # passband edge: 21.6 kHz at 48 kHz, scales with the host rate
        self._sos = ellip(12, 0.05, 110, edge / (self.OS * sample_rate / 2), output="sos")
        self.reset()

    def reset(self):
        self._g = None  # smoothed drive; None = take the next drive immediately
        self._u_prev = 0.0
        self._z_up = np.zeros((self._sos.shape[0], 2))
        self._z_dn = np.zeros((self._sos.shape[0], 2))

    def _gain(self, n, drive):
        d = float(drive)
        d = float(np.clip(d, 1.0, 20.0)) if d == d else (self._g or 1.0)  # NaN drive: hold the last value
        if self._g is None:
            self._g = d
        if abs(self._g - d) < 1e-9:
            self._g = d
            return d  # steady drive: a scalar broadcasts, no per-sample array
        a = self._a
        g, _ = lfilter([a], [1.0, a - 1.0], np.full(n, d), zi=[(1.0 - a) * self._g])
        self._g = float(g[-1])
        return g

    def process(self, x, drive):
        x = np.clip(np.nan_to_num(np.asarray(x, dtype=float), nan=0.0), -100.0, 100.0)
        n = len(x)
        if n == 0:
            return x
        L = self.OS
        g = self._gain(n, drive)
        g = np.repeat(g, L) if np.ndim(g) else g

        up = np.zeros(n * L)
        up[::L] = x * L
        up, self._z_up = sosfilt(self._sos, up, zi=self._z_up)

        u = g * up
        prev = np.concatenate(([self._u_prev], u[:-1]))
        du = u - prev
        small = np.abs(du) < 1e-5  # ADAA divides by du: fall back to tanh at the midpoint
        y = np.where(small, np.tanh(0.5 * (u + prev)),
                     (_logcosh(u) - _logcosh(prev)) / np.where(small, 1.0, du))
        self._u_prev = float(u[-1])

        y, self._z_dn = sosfilt(self._sos, y / np.tanh(g), zi=self._z_dn)
        for z in (self._z_up, self._z_dn):  # flush denormals out of the filter tails
            z[np.abs(z) < 1e-30] = 0.0
        return y[::L]
