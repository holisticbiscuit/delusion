"""fib: same guard, type(n) is int spelled as a call."""
import funcs

_F = funcs._FIB
_slow = funcs.fib


def fib(n):
    if n > 1 and type(n) is int:
        try:
            return _F[n]
        except IndexError:
            pass
    return _slow(n)
