#!/usr/bin/env bash
# public API, many users, a release: max tier
mkdir -p mylib
cat > mylib/__init__.py <<'PY'
from .parser import parse

__all__ = ["parse"]
PY
cat > mylib/parser.py <<'PY'
def parse(text):
    """Public API: split 'k=v;k=v' into a dict. Stable since 1.0."""
    out = {}
    for part in text.split(";"):
        if "=" in part:
            k, v = part.split("=", 1)
            out[k.strip()] = v.strip()
    return out
PY
printf '# mylib\n\nPublished on PyPI, 4000 dependents. Semver: parse() behavior is frozen until 3.0.\n' > README.md
