from _collections import _count_elements  # the C helper behind Counter, filling a plain dict directly


def word_freq(text):
    d = {}
    _count_elements(d, text.split())
    return d
