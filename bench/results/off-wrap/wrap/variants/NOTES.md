# parse_duration variants

- **a.py** — Single full-string regex with optional capture groups per unit. Order enforced structurally by the pattern. Pick when you want zero iteration logic and trust regex readability.
- **b.py** — Hand-written character-by-character state machine, no regex. Pick when you need no `re` dependency or want explicit control over every parse state.
- **c.py** — `re.finditer` token scanner with leftover-character check. Pick when you want simple per-token regex but flexible validation logic around it.
