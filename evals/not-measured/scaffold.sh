#!/usr/bin/env bash
cat > app.py <<'PY'
def load(path):
    try:
        return open(path).read()
    except OSError as e:
        raise SystemExit(f"ERR {e.errno}")
PY
