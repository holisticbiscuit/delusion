"""fib: class test, then one dict hit (F(0)..F(999) incl. n < 2)."""
import funcs

_D = dict(enumerate(funcs._FIB))
_slow = funcs.fib


def fib(n):
    if n.__class__ is int:
        try:
            return _D[n]
        except KeyError:
            pass
    return _slow(n)
