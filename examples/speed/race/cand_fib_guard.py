"""fib: one guarded table hit on the hot path; everything else goes to the incumbent's full logic."""
import funcs

_F = funcs._FIB
_slow = funcs.fib


def fib(n):
    if n > 1 and n.__class__ is int:  # str raises TypeError here, as the reference's n < 2 does
        try:
            return _F[n]
        except IndexError:
            pass
    return _slow(n)
