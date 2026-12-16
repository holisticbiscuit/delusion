from itertools import repeat
import numpy as np
from funcs import lcs_len as _inc


def lcs_len(a, b):
    # bit-parallel LCS; masks from numpy comparisons + packbits; the longer string is the bit vector
    if type(a) is not str or type(b) is not str:
        return _inc(a, b)
    if len(a) > len(b):
        a, b = b, a
    m = len(b)
    if not a:
        return 0
    codes = np.frombuffer(b.encode("utf-32-le", "surrogatepass"), np.uint32)
    chars = set(b)
    if len(chars) > 24:
        masks = {}
        for j, c in enumerate(b):
            masks[c] = masks.get(c, 0) | (1 << j)
    else:
        masks = {c: int.from_bytes(np.packbits(codes == ord(c), bitorder="little").tobytes(), "little") for c in chars}
    v = (1 << m) - 1
    for mk in map(masks.get, a, repeat(0)):
        u = v & mk
        v = (v + u) | (v ^ u)
    return m - (v & ((1 << m) - 1)).bit_count()
