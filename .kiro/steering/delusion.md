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

Speed: also within 2x of the floor (§4). Several items: each gets the full target, even ones already fast.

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
- Smoke-run the harness on a tiny input; baseline over ~30 s: say so. Check big
  inputs against a fast reference, not the slow code.
- One script times all items: slow code one call per sample, fast code looped,
  best-of-k under ~1 ms.
- 3 separate invocations in one command; median and range. Hit only if the
  median hits. Every printed number comes from the code printing it.

Speed pattern: speedup tops out at ceiling = baseline ÷ floor. Floor: work
any route must do (one call, reading input, building output), never your
route's own conversions.
1. Measure the floor first. Ceiling below target: say so, aim for the floor.
2. Routes in ceiling order, start at the top: remove the work (closed form,
   import-time table, skip what the output never uses); better complexity
   class; every per-element loop in C (builtins, vectorized, compiled); data
   layout; tuning (2-5x).
3. Levers multiply: after a complexity win, move its loop into C, then cut
   conversions in and out. Re-measure after each gain; over 2x the floor, the
   gap is the next target.
4. Never buy the ratio from the benchmark: no tables sized to its input, no
   caching on arguments. Precomputing: report import time and memory.

Go fast:
- Batch tests and benchmark in one command; parallel independent calls; slow
  runs in the background; prototype in a scratch file.
- Guarded fast path plus the old path is fine; behaviour stays identical.
- 2-4 subagents may race routes; keep the best. No large workflows unasked.

## 5. Hard limits

Nothing in this skill overrides:
- constraints the user stated
- existing tests keep passing (already failing: leave, list under Gap + next)
- public interfaces keep working
- no destructive or irreversible operations on data, files or git without asking

## 6. Stop

Stop when:
- the target is hit (measurable axis: after one more attempt at the next order), or
- a proven wall: 3 attempts in a row with no gain (under 5% or noise), each a
  different route, plus a written reason (physical limit, I/O bound, hard
  limit). Far from target means change route, not stop.

More than 2x above the floor is not a wall; "already optimal" needs the floor as proof.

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
