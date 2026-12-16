from _collections import _count_elements


def word_freq(text):
    if type(text) is not str:
        d = {}
        _count_elements(d, text.split())
        return d
    d = {}
    pos, n = 0, len(text)
    while pos < n:  # cut only at a space, so each piece splits independently; small pieces stay in cache
        end = text.find(" ", pos + 2000)
        if end < 0:
            end = n
        _count_elements(d, text[pos:end].split())
        pos = end + 1
    return d
