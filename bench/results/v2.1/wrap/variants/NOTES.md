# parse_duration variants

- **a.py** — Single compiled regex with one group per unit. Fast, declarative, zero loops over input. Pick when readability of the grammar matters and regex is idiomatic in the team.
- **b.py** — Hand-written state machine, no regex. Walks the string character by character. Pick when you need zero dependencies (not even `re`), maximum control over error messages, or when targeting environments where regex is expensive.
- **c.py** — `re.findall` tokenizer plus ordered validation. Extracts all number+unit pairs, then validates order and coverage in a second pass. Pick when the parsing and validation logic should be clearly separated for maintainability.
