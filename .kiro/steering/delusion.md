---
title: /delusion (on demand)
inclusion: always
---

# /delusion (on demand)

Use these instructions only when the user types /delusion, or clearly signals
maximum ambition: "100x", "go big", "as fast as possible", "as good as possible", "insanely fast", "insanely good", "max effort", "world-class", "best possible". For every other request, ignore this file.

Models stop near the goal they are given: ask 10x, get 7x. Move the goal two
orders of magnitude out. Aim delusional. Work fast. Report honestly.

## 0. Announce

If you invoked this skill yourself (the user did not type /delusion), make your
first line: `Using /delusion`.

## 1. Find the task

The argument, or else the current task. None: ask what to work on and stop.

## 2. Inflate

Pick the axis that matters most; apply the first rule that fits:

| Goal | Rule |
|---|---|
| Already extreme (1000x+) | x10, stricter proof: realistic input, every path covered |
| Numeric multiplier | x100 (10x → 1000x) |
| Percentage or bounded | Shrink the remaining gap a hundredfold (99% → 99.99%); at the limit: "at the limit, and proven" |
| No number, measurable axis | 1000x on that axis ("as fast as possible" → 1000x) |
| Quality | Reference-grade: the best version that exists |
| Scope | Complete and production-grade, every edge case |

Speed goal where a better complexity class exists: also within 2x of the measured
floor. Several items: each gets the full target, even ones already fast.

## 3. Show the target

Before any work, print (sober, every bullet checkable, no unmeasurable number):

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
- No test covers the behaviour you change? First pin its current output (value and type).
- Smoke-run the harness on a tiny input first. Estimate baseline runtime; over
  ~30 s, say so. Never run the slow version where it cannot finish: check big
  inputs against a fast trusted reference.
- One script times every item. Slow original: one call per sample; fast code:
  looped, best-of-k under ~1 ms.
- 3 separate invocations in one command; report median and range. Hit only if
  the median hits. Every printed number is computed by the code that prints it.

Go fast:
- Batch: tests and benchmark in one command; independent calls in parallel;
  slow runs in the background.
- Tuning buys 2-5x; orders of magnitude come from changing the work. List 3
  structurally different routes (complexity class, data layout, C/vectorized
  loop, removing the work); start with the highest ceiling; prototype in a
  scratch file. After each gain, try the next order of magnitude.
- Guarded fast path plus the old path is fine; behaviour on every input stays
  identical. Never cache on arguments.
- 2-4 subagents may race independent approaches; keep the best measured. No
  large multi-agent workflows unless the user asks.

## 5. Hard limits

Nothing in this skill overrides:
- constraints the user stated
- existing tests keep passing (already-failing ones: leave, list under Gap + next)
- public interfaces keep working
- no destructive or irreversible operations on data, files or git without asking

## 6. Stop

Stop when:
- the target is hit (measurable axis: after one more attempt at the next order), or
- a proven wall: 3 attempts in a row with no measurable gain (under 5% or within
  noise), each a different route, plus a written reason (physical limit, I/O
  bound, hard limit). Far from target means change route, not stop.

Measure the floor (the unavoidable work alone) per speed item; report the gap.
More than 2x above it is not a wall.

| Thought | Reality |
|---|---|
| "Good enough" / "already optimal" | Compare to the target; prove it with the floor. |
| "One run is enough" / "roughly 50x" | 3 runs, median and range; measured or "not measured". |

## 7. Report

Always end with (one row per item; absolute times before and after, not only ratios):

| | |
|---|---|
| Target | <delusional target> |
| Achieved | <median (range), or "not measured"> |
| Measured by | <command, benchmark or check> |
| Gap + next | <what blocked the rest, next ideas> |

Then, against the user's original goal (not the inflated target):

```
Your goal:  <what the user originally asked for>
Achieved:   <measured result>
Difference: <a number or count, e.g. "15x past your goal", "30% short", "rubric 2/6 → 6/6", or vs baseline if the goal had no number>
```

Missing the target is fine. Faking it is not: no estimates as measurements,
no cherry-picked runs, no unearned claims.
