"""count_primes: same shifted table, ternary form."""
from array import array

import funcs

_T = array("I", [0])
_T.extend(funcs._PI)
_slow = funcs.count_primes


def count_primes(n):
    try:
        return _T[n] if n >= 0 else _slow(n)
    except IndexError:
        return _slow(n)
