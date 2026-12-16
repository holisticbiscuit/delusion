# parse_duration variants

| Variant | Approach | Lines | When to pick |
|---------|----------|-------|-------------|
| a.py | Single full-string regex with named groups | 30 | Fewest lines; pick when conciseness matters and the regex is readable to your team. Order and uniqueness enforced by the pattern structure itself. |
| b.py | Manual char-by-char scanner, no imports | 52 | Zero dependencies (no `re`); pick when you need full control over error messages and positions, or when regex is unavailable or banned. |
| c.py | Functional pipeline: tokenize → validate → accumulate | 43 | Each stage is independently testable and composable; pick when you value separation of concerns or want to swap/extend stages (e.g., add a normalization step). |

All three pass the same 50-case checker covering spec examples, every unit, fractions, case insensitivity, whitespace, order enforcement, and TypeError/ValueError edge cases.
