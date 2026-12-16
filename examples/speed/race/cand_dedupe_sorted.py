"""dedupe: set for distinct count, then dict.fromkeys only when duplicates exist (else plain copy)."""
from funcs import dedupe as _inc


def dedupe(items):
    items = items if isinstance(items, (list, tuple)) else list(items)
    try:
        if len(set(items)) == len(items):
            return list(items)
        return list(dict.fromkeys(items))
    except TypeError:
        return _inc(items)
