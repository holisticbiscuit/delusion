#!/usr/bin/env bash
cat > hello.py <<'PY'
def greet(name):
    print(f"Helo, {name}!")

def farewell(name):
    print(f"Goodbey, {name}. See you tomorow.")
PY
