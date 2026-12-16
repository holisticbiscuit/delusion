from _collections import _count_elements


def word_freq(text):
    d = {}
    if type(text) is str and text.isascii() and not any(map(text.__contains__, "\x1c\x1d\x1e\x1f")):
        # bytes.split agrees with str.split on ASCII text without the \x1c-\x1f separators
        _count_elements(d, text.encode().split())
        return {k.decode(): v for k, v in d.items()}
    _count_elements(d, text.split())
    return d
