#!/usr/bin/env bash
cat > calc.py <<'PY'
def total(xs):
    t = 0
    for x in xs:
        t = t + x
    return t
PY
