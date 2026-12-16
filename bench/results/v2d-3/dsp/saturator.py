import math

import numpy as np
from scipy import signal


class Saturator:
    """Tanh soft clipper for a mono stream, 8x oversampled with first-order ADAA.

    process() is called once per audio block, in order, from the audio thread.
    drive is 1..20. Output = tanh(drive * x) / tanh(drive).

    Design (raced against 12 alternatives, see bench.py / cands.py):
      * drive is smoothed per sample (one pole, 5 ms) so automation does not zipper, independent of block size;
      * 8x oversampling with an elliptic IIR (flat to 20 kHz, 90 dB down from 28 kHz at 48 kHz), plus
        antiderivative anti-aliasing (log cosh) of the tanh: audible-band aliasing about -80 dB at drive 20;
      * state carries across blocks, so any block size gives the same output (to ~1e-12);
      * NaN/Inf inputs are sanitised, denormal filter tails are flushed.

    Known trade-offs: group delay `latency` samples (about 4, not reported to any host here); a band-limited
    output can have sample peaks above 1.0 (up to ~1.4 for a full-scale heavy-drive sine, inherent to removing
    the clipped waveform's harmonics), so put a limiter behind it if a hard ceiling is needed.
    """

    OS = 8            # oversampling factor
    TAU = 0.005       # drive smoothing time constant, seconds
    STOP_DB = 90.0

    def __init__(self, sample_rate=48000):
        self.sample_rate = sample_rate
        L = self.OS
        self._a = math.exp(-1.0 / (self.TAU * sample_rate * L))  # per high-rate sample
        # passband 0.4167 fs (20 kHz at 48k), stopband 0.5833 fs (28k): nothing aliases below 20 kHz
        nyq = L * sample_rate / 2.0
        n, wn = signal.ellipord(0.4167 * sample_rate / nyq, 0.5833 * sample_rate / nyq, 0.05, self.STOP_DB)
        self._sos = signal.ellip(n, 0.05, self.STOP_DB, wn, output="sos")
        gd = signal.group_delay(signal.sos2tf(self._sos), w=[1e-3])[1][0]
        self.latency = 2.0 * float(gd) / L
        self.reset()

    def reset(self):
        self._g = None
        self._u1 = 0.0
        self._F1 = 0.0
        self._zu = np.zeros((len(self._sos), 2))
        self._zd = np.zeros((len(self._sos), 2))

    @staticmethod
    def _logcosh(u):
        a = np.abs(u)
        return a + np.log1p(np.exp(-2.0 * a)) - math.log(2.0)

    def process(self, x, drive):
        x = np.nan_to_num(np.asarray(x, dtype=float).ravel(), nan=0.0, posinf=1.0, neginf=-1.0)
        n = len(x)
        if n == 0:
            return np.empty(0)
        L = self.OS
        target = min(max(float(drive), 1.0), 20.0) if np.isfinite(drive) else (self._g or 1.0)
        if self._g is None:
            self._g = target
        g = target + (self._g - target) * self._a ** np.arange(1, n * L + 1)  # per-sample drive, high rate
        self._g = float(g[-1])

        up = np.zeros(n * L)
        up[::L] = x * L
        up, self._zu = signal.sosfilt(self._sos, up, zi=self._zu)

        u = g * up
        F = self._logcosh(u)
        u0 = np.concatenate(([self._u1], u[:-1]))
        F0 = np.concatenate(([self._F1], F[:-1]))
        self._u1, self._F1 = float(u[-1]), float(F[-1])
        du = u - u0
        tiny = np.abs(du) < 1e-4  # ill-conditioned quotient: use tanh at the midpoint
        y = np.where(tiny, np.tanh(0.5 * (u + u0)), (F - F0) / np.where(tiny, 1.0, du)) / np.tanh(g)

        y, self._zd = signal.sosfilt(self._sos, y, zi=self._zd)
        for z in (self._zu, self._zd):
            z[np.abs(z) < 1e-25] = 0.0  # flush denormal tails
        return y[::L].copy()
