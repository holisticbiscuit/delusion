# Route tournament for the ten functions (v1.7)

`race_<name>.py` are specs for `skills/delusion/scripts/race.py`; `common.py` freezes the timed inputs (from
`bench.py`), edge inputs and the floor ledger; `gen.py` makes the 300 random inputs per function; `cand_*.py` are the
candidates three agents wrote. Run from `examples/speed`: `python ../../skills/delusion/scripts/race.py race/race_lcs_len.py`.

- `baseline.txt` and `final_race.txt` raced the v1.6 `funcs.py` as the incumbent. The candidates import `funcs`, so
  after the merge they run against v1.7 internals; `cand_count_primes_idx*.py` no longer import (merged, `_PI` is gone).
- Floors are lower bounds (read the input, build the output), not tight: most functions sit 10-180x above them, so the
  1.25x stop line was reached by none of the ten.
- Distinct route kinds raced, counted as `race.py` now counts them (incumbent and unknown labels excluded): 3 for
  `matmul` and `lcs_len`, fewer for the other eight, so their walls are not proven.
- Adopted: `count_primes` (idx2), `lcs_len` (tr), `anagram_groups` (np, after a crash on words over 10 letters was found
  and fixed by hand), `flatten` (extmap). Rejected on review although they won their race: `two_sum` arrayloose and
  `moving_average` sumguard (guards loosened), `matmul` arr (its race win did not show in `microbench.py`).
