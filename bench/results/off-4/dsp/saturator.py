import math

import numpy as np
from scipy.signal import firwin, lfilter

_OS = 4
_TAPS = 257  # odd, symmetric: each filter delays 128 samples at the 4x rate
_H = firwin(_TAPS, 22200.0, window=("kaiser", 8.5), fs=48000.0 * _OS)


class Saturator:
    """Tanh soft clipper for a mono stream.

    process() is called once per audio block, in order, from the audio thread.
    drive is 1..20. Output = tanh(drive * x) / tanh(drive), so a full-scale input still peaks at 1.0.

    4x oversampled (linear-phase FIR, state carried across blocks) to suppress aliasing,
    drive is ramped linearly across each block to avoid zipper noise, fully vectorised.
    Reports `latency` samples (64 at 48 kHz): output[n] corresponds to input[n - latency].
    Block size does not change the output.
    """

    latency = (_TAPS - 1) // _OS  # 64 samples

    def __init__(self, sample_rate=48000):
        self.sample_rate = sample_rate
        self.reset()

    def reset(self):
        self._zu = np.zeros(_TAPS - 1)
        self._zd = np.zeros(_TAPS - 1)
        self._drive = None

    def process(self, x, drive):
        x = np.asarray(x, dtype=np.float64)
        n = len(x)
        if n == 0:
            return np.empty(0)
        drive = float(np.clip(drive, 1.0, 20.0))
        d0 = drive if self._drive is None else self._drive
        # linear drive ramp at the oversampled rate
        m = n * _OS
        d = d0 + (drive - d0) * (np.arange(1, m + 1) / m)
        self._drive = drive
        up = np.zeros(m)
        up[::_OS] = x * _OS
        up, self._zu = lfilter(_H, 1.0, up, zi=self._zu)
        y = np.tanh(d * up) / np.tanh(d)
        y, self._zd = lfilter(_H, 1.0, y, zi=self._zd)
        return y[::_OS].copy()
