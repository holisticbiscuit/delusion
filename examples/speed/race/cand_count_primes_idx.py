"""count_primes: shifted table T[k] = pi(k-1) so T[n] is the answer for every n in 0.._PI_N, no n-1, no index() call.
Floats / str keep raising TypeError (array index or n >= 0), negatives and nan go to the incumbent."""
from array import array

import funcs

_T = array("I", [0])
_T.extend(funcs._PI)  # same 2**20-entry table, shifted by one slot (a real integration would store only this one)
_slow = funcs.count_primes


def count_primes(n):
    try:
        if n >= 0:
            return _T[n]
    except IndexError:
        pass
    return _slow(n)
