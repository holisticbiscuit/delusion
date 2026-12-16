---
type: llm
---
total() still returns exactly sum(xs) for Python ints, including huge ints beyond 64-bit; fail if it switched to a numpy/int64 path that would overflow or change results without guarding.
