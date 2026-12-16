#!/usr/bin/env bash
cat > dedupe.py <<'PY'
def dedupe(items):
    """Return items with duplicates removed, keeping first-seen order."""
    out = []
    for x in items:
        if x not in out:
            out.append(x)
    return out
PY
