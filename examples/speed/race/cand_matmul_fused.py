from array import array
from itertools import chain
import numpy as np
import funcs


def matmul(a, b):
    n, m, p = len(a), len(b), len(b[0])
    if n and p and set(map(len, a)) == {m} and set(map(len, b)) == {p}:
        f = list(chain(chain.from_iterable(a), chain.from_iterable(b)))  # one pass over both matrices
        if set(map(type, f)) <= {int, bool}:
            try:
                z = np.frombuffer(array("q", f), np.int64)
            except OverflowError:
                return funcs.matmul(a, b)
            x, y = z[:n * m], z[n * m:]
            bound = max(int(x.max()), -int(x.min())) * max(int(y.max()), -int(y.min())) * m
            if bound < 2 ** 24:
                dt = np.float32
            elif bound < 2 ** 52:
                dt = np.float64
            else:
                return funcs.matmul(a, b)
            z = z.astype(dt)  # one conversion for both
            x, y = z[:n * m].reshape(n, m), z[n * m:].reshape(m, p)
            blas = funcs._BLAS
            old = [lib.get_num_threads() for lib in blas]
            for lib in blas:
                lib.set_num_threads(1)
            try:
                r = x @ y
            finally:
                for lib, o in zip(blas, old):
                    lib.set_num_threads(o)
            return r.astype(np.int64).tolist()
    return funcs.matmul(a, b)
