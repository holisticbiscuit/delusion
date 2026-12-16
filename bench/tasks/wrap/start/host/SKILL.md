---
name: variants
description: Build several working variants of a function so the user can compare approaches. Use when the user asks for variants, options or alternatives of one piece of code.
---

# Variants

1. Read the spec the user points to.
2. Build 3 variants, each with a different approach, as `variants/a.py`, `variants/b.py` and `variants/c.py`.
   Each file defines the function the spec names.
3. Run each variant on the spec's examples and fix what fails.
4. Write `variants/NOTES.md`: one line per variant saying its approach and when to pick it.
5. Done when all 3 variants run on the examples.
