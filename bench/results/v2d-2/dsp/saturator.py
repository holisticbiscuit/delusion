import math
import numpy as np
from scipy.signal import firwin2

NTAP = 129     # odd FIR length at the 2x rate (latency = 64 samples = 1.33 ms at 48 kHz)
BETA = 8.0
PASS = 22000.0   # response flat to here (ADAA droop compensated)
STOP = 25000.0   # fully rejected from here; aliases can only land above 2*fs - STOP
COMP = True      # fold the inverse of ADAA's cos(pi f/fs2) droop into the downsampler
TAU = 0.005
ADAA = True

LN2 = math.log(2.0)


def _logcosh(u):
    a = np.abs(u)
    return a + np.log1p(np.exp(-2.0 * a)) - LN2


class Saturator:
    """Tanh soft clipper for a mono stream.

    process() is called once per audio block, in order, from the audio thread.
    drive is 1..20. Output = tanh(drive * x) / tanh(drive), so a full-scale DC input is exactly 1.0.

    Design: 2x oversampling (linear-phase polyphase FIR pair) + first-order ADAA (antiderivative
    log(cosh)), drive smoothed per sample (5 ms one-pole, exact closed form, so results do not
    depend on block size), input sanitised (NaN/Inf/denormal safe).

    Latency: `latency` = 64 samples (+0.25 from ADAA); the host should compensate.
    Peak: band-limited output of a hard-driven HF tone can overshoot 1.0 (Gibbs, 1.2 at 5 kHz /
    drive 10); set `ceiling = 1.0` to smoothly limit it at the cost of ~15 dB more aliasing.
    """

    ceiling = None

    def __init__(self, sample_rate=48000):
        self.sample_rate = sample_rate
        fs2 = 2.0 * sample_rate
        self._a = math.exp(-1.0 / (TAU * sample_rate))
        f = np.concatenate((np.linspace(0, PASS, 64), [STOP, sample_rate]))  # sample_rate = fs2/2
        z = [0.0, 0.0]
        w = ("kaiser", BETA)
        hu = firwin2(NTAP, f / (fs2 / 2), np.concatenate((np.ones(64), z)), window=w)
        # the downsampler also undoes ADAA's cos(pi f / fs2) droop
        d = 1.0 / np.cos(np.pi * f[:64] / fs2) if (COMP and ADAA) else np.ones(64)
        self._hd = firwin2(NTAP, f / (fs2 / 2), np.concatenate((d, z)), window=w)
        self._hu = hu * 2.0
        self._hu_p = [self._hu[0::2], self._hu[1::2]]
        self._hd_p = [self._hd[0::2], self._hd[1::2]]
        self.latency = (NTAP - 1) // 2
        self._lu = max(len(p) for p in self._hu_p) - 1
        self._ld = max(len(p) for p in self._hd_p) - 1
        self.reset()

    def reset(self):
        self._g = None
        self._u = 0.0
        self._F = _logcosh(0.0)
        self._hx = np.zeros(self._lu)     # input history for upsampler
        self._he = np.zeros(self._ld)     # even-phase history for downsampler
        self._ho = np.zeros(self._ld)     # odd-phase history (already shifted)
        self._carry = 0.0

    @staticmethod
    def _fir(hist, x, h):
        # valid-mode convolution of [hist, x] with h; len(h)-1 <= len(hist)
        buf = np.concatenate((hist, x))
        return np.convolve(buf, h, "valid") if len(h) - 1 == len(hist) else \
            np.convolve(buf[len(hist) - (len(h) - 1):], h, "valid")

    def process(self, x, drive):
        x = np.asarray(x, dtype=np.float64)
        n = len(x)
        if n == 0:
            return np.empty(0)
        # trust boundary: NaN/Inf/huge input must not poison any state
        x = np.clip(np.nan_to_num(x, nan=0.0, posinf=100.0, neginf=-100.0), -100.0, 100.0)
        x[np.abs(x) < 1e-30] = 0.0   # keep denormals out of the FIR history
        d = float(drive)
        if not math.isfinite(d):
            d = 1.0 if self._g is None else self._g   # ignore a bad automation value
        d = min(max(d, 1e-3), 100.0)
        if self._g is None:
            self._g = d
        # one-pole drive smoother, closed form so the state is block-size independent
        if self._g == d:
            go, tn = d, math.tanh(d)
        else:
            a = self._a
            k = np.arange(1, n + 1)
            gb = d + (self._g - d) * a ** k          # exact per-sample one-pole response
            self._g = float(gb[-1])
            if abs(self._g - d) < 1e-9:
                self._g = d
            go = np.repeat(gb, 2)
            tn = np.tanh(go)
        xo = np.empty(2 * n)
        for p in (0, 1):
            xo[p::2] = self._fir(self._hx, x, self._hu_p[p])
        self._hx = np.concatenate((self._hx, x))[-self._lu:]
        u = go * xo
        if ADAA:
            F = _logcosh(u)
            Fp = np.empty_like(F); Fp[0] = self._F; Fp[1:] = F[:-1]
            up = np.empty_like(u); up[0] = self._u; up[1:] = u[:-1]
            self._F, self._u = float(F[-1]), float(u[-1])
            du = u - up
            small = np.abs(du) < 1e-4
            y = np.where(small, np.tanh(0.5 * (u + up)), (F - Fp) / np.where(small, 1.0, du))
        else:
            y = np.tanh(u)
        y = y / tn
        even, odd = y[0::2], y[1::2]
        odd_sh = np.concatenate(([self._carry], odd[:-1]))
        self._carry = float(odd[-1])
        out = self._fir(self._he, even, self._hd_p[0]) + self._fir(self._ho, odd_sh, self._hd_p[1])
        self._he = np.concatenate((self._he, even))[-self._ld:]
        self._ho = np.concatenate((self._ho, odd_sh))[-self._ld:]
        c = self.ceiling
        if c:
            k = 0.9 * c
            s = np.abs(out)
            out = np.copysign(np.minimum(s, k) + (c - k) * np.tanh(np.maximum(s - k, 0.0) / (c - k)), out)
        return out
