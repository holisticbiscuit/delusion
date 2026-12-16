#!/usr/bin/env bash
cat > slow.py <<'PY'
def pair_count(xs, target):
    return sum(1 for i in range(len(xs)) for j in range(i + 1, len(xs)) if xs[i] + xs[j] == target)

def char_hist(text):
    return {c: text.count(c) for c in text}

def running_max(xs):
    return [max(xs[:i + 1]) for i in range(len(xs))]
PY
