# parse_duration

`parse_duration(s)` turns a duration string into seconds, as a `float`.

- A duration is one or more parts. Each part is a number followed by a unit.
- Units, case-insensitive: `w` (604800 s), `d` (86400 s), `h` (3600 s), `m` (60 s), `s` (1 s), `ms` (0.001 s).
- A number is digits with an optional fraction (`2`, `1.5`, `0.25`), or a fraction alone (`.5`). No sign.
- Whitespace is allowed before, after and between parts, not inside a part (`1 h` is invalid).
- Each unit appears at most once, and units appear in the order `w d h m s ms`.
- Anything else raises `ValueError`: an empty or blank string, a number without a unit, an unknown unit, a repeated
  or out-of-order unit, a sign, stray characters.
- A non-string argument raises `TypeError`.

Examples:

| Input | Result |
|---|---|
| `"90s"` | `90.0` |
| `"1h30m"` | `5400.0` |
| `"1.5h"` | `5400.0` |
| `"2d 4h"` | `187200.0` |
| `"250ms"` | `0.25` |
| `"10"` | `ValueError` |
