"""fib: exact-int test is the first dict lookup (table keyed by class), no compare, no isinstance call."""
import funcs

_T = {int: dict(enumerate(funcs._FIB))}  # F(0)..F(999) under the exact class int only
_slow = funcs.fib


def fib(n):
    try:
        return _T[n.__class__][n]
    except KeyError:  # other classes, negatives, n >= 1000
        return _slow(n)
