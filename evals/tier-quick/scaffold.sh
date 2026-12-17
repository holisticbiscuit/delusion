#!/usr/bin/env bash
# one file, no public interface, nothing shipped: quick tier
cat > util.py <<'PY'
import re


def slugify(s):
    s = s.lower().strip()
    s = re.sub(r"[^a-z0-9]+", "-", s)
    return s.strip("-")
PY
