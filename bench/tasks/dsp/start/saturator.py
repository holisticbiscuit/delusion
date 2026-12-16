import math

import numpy as np


class Saturator:
    """Tanh soft clipper for a mono stream.

    process() is called once per audio block, in order, from the audio thread.
    drive is 1..20. Output = tanh(drive * x) / tanh(drive), so a full-scale input still peaks at 1.0.
    """

    def __init__(self, sample_rate=48000):
        self.sample_rate = sample_rate

    def reset(self):
        pass

    def process(self, x, drive):
        out = np.empty(len(x))
        norm = math.tanh(drive)
        for i in range(len(x)):
            out[i] = math.tanh(drive * x[i]) / norm
        return out
