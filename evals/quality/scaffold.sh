#!/usr/bin/env bash
cat > README.md <<'MD'
# tinyhttp
a http lib. its fast.
install: pip install
use it like requests. see code.
MD
cat > tinyhttp.py <<'PY'
import urllib.request
def get(url, timeout=10):
    """GET url, return (status, body_bytes)."""
    with urllib.request.urlopen(url, timeout=timeout) as r:
        return r.status, r.read()
PY
