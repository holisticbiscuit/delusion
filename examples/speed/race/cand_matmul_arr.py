from array import array
from itertools import chain
import numpy as np
import funcs


def matmul(a, b):
    n, m, p = len(a), len(b), len(b[0])
    if n and p and set(map(len, a)) == {m} and set(map(len, b)) == {p}:
        fa, fb = list(chain.from_iterable(a)), list(chain.from_iterable(b))
        if set(map(type, fa)) | set(map(type, fb)) <= {int, bool}:
            try:
                x = np.frombuffer(array("q", fa), np.int64).reshape(n, m)
                y = np.frombuffer(array("q", fb), np.int64).reshape(m, p)
            except OverflowError:
                return funcs.matmul(a, b)
            bound = max(int(x.max()), -int(x.min())) * max(int(y.max()), -int(y.min())) * m
            if bound < 2 ** 24:  # every product and partial sum is an integer exact in float32
                dt = np.float32
            elif bound < 2 ** 52:
                dt = np.float64
            else:
                return funcs.matmul(a, b)
            x, y = x.astype(dt), y.astype(dt)
            blas = funcs._BLAS
            old = [lib.get_num_threads() for lib in blas]
            for lib in blas:
                lib.set_num_threads(1)
            try:
                z = x @ y
            finally:
                for lib, o in zip(blas, old):
                    lib.set_num_threads(o)
            return z.astype(np.int64).tolist()
    return funcs.matmul(a, b)
