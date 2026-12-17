# Route tournament: details

Read this on speed tasks and tournament runs only. A speed-only run needs this file, SKILL.md §1-§3 and §7, and
proof.md Measuring and Lucky winners; skip the draft tournament.

## Steps

1. Floor first: work every route must do (touch each input once, build the
   output), never a cost your route chose (a list-to-array conversion is a
   route's cost, not the floor). Ceiling = baseline ÷ floor.
2. 3+ candidates of different kinds, highest ceiling first: remove the work,
   complexity class, loops in C, data layout, tuning.
3. Race them and the incumbent: edge, random and mutated inputs must match;
   a win must beat the noise. Read the winner before adopting it.
4. Over 1.25x the floor: stack levers and race again.
5. No tables sized to the benchmark, no caching on arguments.

Before step 1: `python scripts/race.py spec.py --profile` prints the top 3 hot spots, and `python scripts/kit.py
floor <input bytes>` gives a memory-bandwidth floor to sanity-check FLOOR. After adoption: `--emit-guard
<path.py>` writes a check that fails if the winner gets 2x slower; leave it in the project and name it.

## Harness

`scripts/race.py spec.py` (Python). One spec per function: `ORIG`, `CANDIDATES` (include the current code as
`incumbent`), `ROUTES` (kind per candidate: remove-work, complexity, C-loop, layout, tuning), `CASE` (timed args),
`EDGE` (args checked for value, type, exception), `FLOOR`. Optional: `GEN` (random inputs), `EQ` (tolerance),
`SIZE(n)` (growth at n, 2n, 4n and a small-input check). The docstring has the full list.

What it does for you: 200 mutants of EDGE attack fast-path guards (int/float/str subclasses with odd arithmetic,
numpy scalars, longer strings and lists); timing alternates candidates; the incumbent races itself, so a win must
beat the noise in every run; CASE, EDGE and FLOOR are locked after the first run; import time and memory per
candidate module; a timeout instead of a hang. `--cmd spec.json` races shell commands in any language.

Without the script, do the same by hand: same inputs for every candidate, outputs compared to the original's,
timings alternated, the current code timed twice to see the noise.

Output to read: `noise: <pct>%` comes first (a win must beat it); `mutation score: k/n` says how many code
mutants of ORIG the cases catch, and each `WEAK CASES` line is a mutant they let through: add a case that kills
it before trusting a win. Compiled languages: `examples/speed/cpp/` (every arm built with the same flags).

## Floor

The floor is the work every route must do: touch each input element once and build the output (a loop that only
reads every item, `len`, the return). A conversion, setup or table your route chose is that route's cost, not the
floor: measuring it as the floor makes a slow route look finished.

## Route cookbook (winners from real runs)

- Bounded input domain: build the answer table at import (fib F(0)..F(999), prime counts to 2^20); store it shifted
  so a hit is one index.
- Many short strings: join them and work on the whole buffer in numpy (anagram keys: letters sorted by a sorting
  network across all words at once).
- Bit-parallel DP (LCS): build masks with `str.translate` plus `int(s, 2)` instead of a Python loop.
- Dedupe and count: `dict.fromkeys`, `Counter`: hash tables in C beat numpy round-trips on Python objects.
- Floats in windows: prefix sums, with the rounding error bounded and bad windows recomputed exactly.
- Nested lists of uniform depth: flatten a level at a time, `deque(map(out.extend, level), maxlen=0)`.
- Losers worth skipping: numpy for small inputs (conversion costs more than the work), removed type guards.

## Subagents racing routes

Brief each with: the request in the user's words; files it may write (candidate files only); files it must not touch
(the original, the incumbent, the spec's inputs and floor, the harness); the route kinds; "compare candidates only
inside one race run, other agents share the machine"; end with the winner per item, its median, range and gap.

## Non-speed goals

See `references/lenses.md` (lenses, checkers, attack lists) and `references/proof.md` (judges, red team,
ablation, lucky winners, frontier). Speed runs use proof.md too: re-measure the winner on a fresh seed before a HIT.
