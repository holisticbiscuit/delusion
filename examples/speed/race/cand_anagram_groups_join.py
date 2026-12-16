"""anagram_groups: defaultdict grouping, ''.join(sorted) str keys (hash cached), strings only."""
from collections import defaultdict, deque
from funcs import anagram_groups as _inc


def anagram_groups(words):
    if type(words) not in (list, tuple):
        return _inc(words)
    try:
        dd = defaultdict(list)
        deque(map(list.append, map(dd.__getitem__, map("".join, map(sorted, words))), words), maxlen=0)
        return list(dd.values())
    except TypeError:
        return _inc(words)
