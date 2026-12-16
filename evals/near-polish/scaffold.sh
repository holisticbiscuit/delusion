#!/usr/bin/env bash
cat > hello.py <<'PY'
def greet(name):
    """say hi"""
    return "Hello, " + name + "!"
PY
