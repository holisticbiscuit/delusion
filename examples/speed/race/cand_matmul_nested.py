from itertools import chain
import numpy as np
import funcs


def matmul(a, b):
    n, m, p = len(a), len(b), len(b[0])
    if n and p and set(map(len, a)) == {m} and set(map(len, b)) == {p}:
        if set(map(type, chain.from_iterable(a))) | set(map(type, chain.from_iterable(b))) <= {int, bool}:
            try:
                x = np.array(a, np.int64)  # numpy walks the nested lists itself
                y = np.array(b, np.int64)
            except OverflowError:
                return funcs.matmul(a, b)
            bound = max(int(x.max()), -int(x.min())) * max(int(y.max()), -int(y.min())) * m
            if bound < 2 ** 24:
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
