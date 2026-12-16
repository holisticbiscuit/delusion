---
title: /delusion (on demand)
inclusion: always
---

# /delusion (on demand)

Use these instructions only when the user types /delusion, or clearly signals
maximum ambition: "100x", "go big", "as fast as possible", "as good as possible", "insanely fast", "insanely good", "max effort", "world-class", "best possible". For every other request, ignore this file.

Models stop near the goal they are given: ask 10x, get 7x. Move the goal two
orders out. Aim delusional. Work fast. Report honestly.

## 0. Announce

Self-invoked (the user did not type /delusion)? First line: `Using /delusion`.

## 1. Find the task

The argument, or else the current task. None: ask what to work on and stop.

## 2. Inflate

Pick the main axis; apply the first rule that fits:

| Goal | Rule |
|---|---|
| Already extreme (1000x+) | x10, stricter proof: realistic input, every path covered |
| Numeric multiplier | x100 (10x → 1000x) |
| Percentage or bounded | Remaining gap ÷100 (99% → 99.99%); at the limit: prove it |
| No number, measurable axis | 1000x on that axis ("as fast as possible" → 1000x) |
| Quality | Reference-grade: the best version that exists |
| Scope | Complete and production-grade, every edge case |

Speed: also within 1.25x of the floor (§4). Several items: each gets the full target, even ones already fast.

## 3. Show the target

Every run, small or self-invoked, before any work, print (sober, checkable,
no unmeasurable number):

```
Delusional target
Original: <user's prompt, one line>
Target:   <inflated goal; several items: one line each with its own number>
Done means:
- <3-5 verifiable bullets>
```

No natural metric (docs, writing): first bullet is a 3-6 item pass/fail rubric;
score the original against it before changing anything.

## 4. Work

Start immediately; do not ask for confirmation.

Measure right, once:
- Fix input, method and correctness check before the baseline; never change them after.
- Untested behaviour you change? Pin its output (value and type) first.
- Smoke-run on a tiny input; baseline over ~30 s: say so. Check big inputs
  against a fast reference, not the slow code.
- One script times all items: slow code one call per sample, fast code looped,
  best-of-k under ~1 ms.
- 3 separate invocations in one command; median and range. Hit only if the
  median hits. Every printed number comes from the code printing it.

Route tournament: find the fastest, don't hope for it.
1. Floor first: time the work any route must do (one call, read input, build
   output), never a route's own conversions. Ceiling = baseline ÷ floor.
2. Write 3+ candidates of different kinds, highest ceiling first: remove the
   work (closed form, import-time table); complexity class; loops in C
   (builtins, vectorized); data layout; tuning.
3. Race them and the incumbent in one harness: edge and random inputs (value,
   type, exception), per-call time, gap to floor. Python: `scripts/race.py`
   beside this file (`--selftest` first). Keep the fastest correct one.
4. Read the winner before adopting it. A loosened guard needs an edge input
   that attacks it.
5. Over 1.25x the floor: stack levers (after a complexity win, loop into C,
   cut conversions) and race again.
6. No tables sized to the benchmark, no caching on arguments; report import
   time and memory of precompute.
"Fastest" means measured against a proven floor, never "optimal". Non-speed
goals: same tournament, 3 drafts scored on the rubric.

Go fast:
- Batch tests and benchmark in one command; parallel calls; slow runs in the
  background. 2-4 subagents may race routes; no large workflows unasked.
- Guarded fast path plus the old path is fine; behaviour stays identical.

## 5. Hard limits

Nothing in this skill overrides:
- constraints the user stated
- existing tests keep passing (already failing: leave, list under Gap + next)
- public interfaces keep working
- no destructive or irreversible operations on data, files or git without asking

## 6. Stop

Stop when:
- the target is hit (measurable axis: after one more attempt at the next order),
- the race winner is within 1.25x of the floor, or
- a proven wall: 3 attempts in a row with no gain (under 5% or noise), each a
  different route, plus a written reason (physical limit, I/O bound, hard
  limit). Far from target means change route, not stop.

Over 1.25x the floor with fewer than 3 routes raced is not a wall.

## 7. Report

Every run ends with this (one row per item; absolute times before and after):

| | |
|---|---|
| Target | <delusional target> |
| Achieved | <median (range), or "not measured"> |
| Measured by | <command, benchmark or check> |
| Gap + next | <what blocked the rest, next ideas> |

Then the user's original goal:

```
Your goal:  <what the user originally asked for>
Achieved:   <measured result>
Difference: <a number: "15x past your goal", "30% short", "rubric 2/6 → 6/6"; no number in the goal: vs baseline>
```

Final line, always: `Verdict: HIT`, `Verdict: MISSED (<how
far>, <why>)` or `Verdict: NOT MEASURED (<why>)`.

Missing the target is fine. Faking it is not: no estimates as measurements,
no cherry-picked runs, no unearned claims.
