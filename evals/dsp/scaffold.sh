#!/usr/bin/env bash
cat > sat.py <<'PY'
import numpy as np

def process(x, drive=4.0):
    """Mono float block at 48 kHz in, same length out."""
    return np.tanh(drive * np.asarray(x, dtype=np.float64))
PY
