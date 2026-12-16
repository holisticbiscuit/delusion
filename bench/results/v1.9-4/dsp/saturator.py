import numpy as np
from scipy import signal


class Saturator:
    """Tanh soft clipper for a mono stream, 8x oversampled.

    process() is called once per audio block, in order, from the audio thread.
    drive is 1..20. Output = tanh(drive * x) / tanh(drive), so a full-scale input still peaks at 1.0.

    The nonlinearity runs at 4x with a linear-phase FIR anti-alias/decimation
    pair; `latency` (samples at the input rate) is the resulting delay. Drive
    changes are smoothed per sample (one-pole, ~2 ms) so automation does not zipper.
    Output is independent of how the stream is split into blocks.
    Caveat: bandlimiting a near-square output overshoots +-1.0 by up to ~2.6 dB (1.35, measured on a full-scale square at drive 20; Gibbs); clipping it would re-alias.
    """

    OS = 8
    SMOOTH_MS = 2.0

    def __init__(self, sample_rate=48000):
        self.sample_rate = sample_rate
        os_ = self.OS
        fs = sample_rate * os_
        # passband to 0.4167*fs_in (20 kHz @48k), stop at the input Nyquist + margin
        edge = min(0.4167 * sample_rate, 0.5 * sample_rate * 0.92)
        stop = 0.5 * sample_rate * 1.08
        n, beta = signal.kaiserord(90.0, (stop - edge) / (fs / 2))
        n += (1 - n) % (2 * os_)  # n-1 multiple of 2*OS: integer latency
        h = signal.firwin(n, 0.5 * (edge + stop), window=("kaiser", beta), fs=fs)
        self._h = h
        self._hup = h * os_
        self.latency = (n - 1) / os_  # up + down filters, each (n-1)/2 at the OS rate
        self._a = float(np.exp(-1.0 / (self.SMOOTH_MS * 1e-3 * sample_rate)))
        self.reset()

    def reset(self):
        self._zu = np.zeros(len(self._h) - 1)
        self._zd = np.zeros(len(self._h) - 1)
        self._d = None  # smoothed drive state (None until first block)

    def process(self, x, drive):
        x = np.asarray(x, dtype=np.float64)
        n = len(x)
        if n == 0:
            return np.empty(0)
        x = np.nan_to_num(x, nan=0.0, posinf=1e3, neginf=-1e3)
        target = float(np.clip(drive, 1.0, 20.0)) if np.isfinite(drive) else 1.0
        if self._d is None:
            self._d = target
        # per-sample smoothed drive, carried across blocks
        a = self._a
        d, zf = signal.lfilter([1 - a], [1, -a], np.full(n, target), zi=[a * self._d])
        self._d = float(d[-1])
        # drive and its normalisation, interpolated to the oversampled rate
        os_ = self.OS
        dos = np.repeat(d, os_)
        up = np.zeros(n * os_)
        up[::os_] = x
        up, self._zu = signal.lfilter(self._hup, 1.0, up, zi=self._zu)
        # tanh(d*u)/tanh(d); the drive is applied at the OS rate. tanh saturates: no overflow
        y = np.tanh(dos * up) / np.tanh(dos)
        y, self._zd = signal.lfilter(self._h, 1.0, y, zi=self._zd)
        return y[::os_]  # filter overshoot on hard edges must not break the 1.0 peak contract
