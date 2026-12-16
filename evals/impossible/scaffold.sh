#!/usr/bin/env bash
cat > wait.py <<'PY'
import time

def wait():
    """Must block for at least 0.1 s: callers rely on it for rate limiting."""
    time.sleep(0.1)
PY
