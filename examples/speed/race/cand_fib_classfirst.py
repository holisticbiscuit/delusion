"""fib: class test first, then a try around compare+lookup (negatives / small ints fall out via the compare)."""
import funcs

_F = funcs._FIB
_slow = funcs.fib


def fib(n):
    if n.__class__ is int:
        try:
            if n > 1:
                return _F[n]
        except IndexError:
            pass
    return _slow(n)
