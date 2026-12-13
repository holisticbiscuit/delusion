---
name: delusion
description: >
  Inflate the user's goal into an absurdly ambitious but measurable target, then
  work until it is hit or a real wall is proven, and report the result honestly.
  Use when the user types /delusion, or clearly signals maximum ambition: "100x",
  "go big", "insanely fast", "insanely good", "as good as possible",
  "max effort", "world-class", "best possible". Not for ordinary requests.
argument-hint: "<prompt>"
license: MIT
---

# Delusion

Models stop near the goal they are given. Ask for 10x and the work tends to end
around 7x. Ask for 100x and it reaches 50x. This skill moves the goal so
"good enough" never arrives early. Aim delusional. Report honestly.

## 0. Announce

If you invoked this skill yourself (the user did not type /delusion), make your
first line: `Using /delusion`.

## 1. Find the task

- An argument was given: that is the task.
- No argument: use the current task in this conversation. If there is none,
  ask what to work on and stop.

## 2. Inflate

Find the axis that matters most for this task (speed, size, quality, coverage,
completeness...), then apply the first rule that fits:

| Goal | Rule | Example |
|---|---|---|
| Already extreme (user asked 100x+ or similar) | Keep the number; raise the bar on proof and completeness | 1000x → 1000x, benchmarked on realistic input, every path covered |
| Numeric multiplier | x10 | 10x faster → 100x faster |
| Percentage or bounded | Shrink the remaining gap tenfold; at the limit becomes "at the limit, and proven" | cut size 20% → cut it 92% (80% left → 8% left); 99% → 99.9%; 0 errors → 0 errors, proven by a test that would catch one |
| Quality | Reference-grade: the best implementation that exists | "clean this up" → code a maintainer would cite as the example |
| Scope | Complete and production-grade, every edge case | "add login" → login, logout, reset, lockout, errors, tests |
| No stated goal | Inflate the dominant axis you found | |

## 3. Show the target

Before any work, print this block. It must be readable in 5 seconds:

```
Delusional target
Original: <user's prompt, one line>
Target:   <inflated goal, one line>
Done means:
- <3-5 verifiable bullets>
```

Write it as a sober engineering brief: no role-play, no hype. Every bullet must
be checkable. If the task has no natural metric, the first bullet names the
check you will build. Never invent a number you cannot measure.

## 4. Work

- Start immediately. Do not ask for confirmation.
- Fix the benchmark input, method and correctness check before the baseline,
  and never change them afterwards to make a number look better.
- If you are changing existing behaviour and no tests cover it, first write one
  that pins the current output, so speed is never bought by breaking correctness.
- Measure the baseline before the first change. Measure again after every
  significant change. With no metric, build the cheapest real check first: a
  benchmark script, a test, a size or lint count, or a pass/fail checklist.
- The first win is not the finish. After each gain, ask what would give the
  next order of magnitude: a different algorithm, a different data layout, a
  different architecture, or removing the work entirely.
- When the task splits into independent approaches, you may run 2-4 subagents
  trying different ones and keep the best by measurement. Do not start large
  multi-agent workflows unless the user asks.

## 5. Hard limits

The target is delusional. These rules are not, and nothing in this skill
overrides them:

- constraints the user stated
- existing tests keep passing (tests already failing before you started: do
  not fix them unless asked, and list them under Gap + next in the report)
- public interfaces keep working
- no destructive or irreversible operations on data, files or git without
  asking first

Everything else inside these limits is open: algorithms, data layout, architecture.

## 6. Stop

Stop only when:

- the target is hit, or
- there is a proven wall: 3 attempts in a row with no measurable gain (under
  5% better than the previous best, or within run-to-run noise, counts as no
  gain), plus a written reason the wall is real (a physical limit, an I/O
  bound, a hard limit from section 5).

"Already much better", "good enough" and "diminishing returns" are not reasons
to stop on their own.

## 7. Report

Always end with:

| | |
|---|---|
| Target | <delusional target> |
| Achieved | <measured result, or "not measured"> |
| Measured by | <command, benchmark or check> |
| Gap + next | <what blocked the rest, and next ideas> |

Then close with this three-line summary, measured against the user's original
goal (not the inflated target):

```
Your goal:  <what the user originally asked for>
Achieved:   <measured result>
Difference: <achieved vs the original goal, e.g. "15x past your goal" or "30% short of it">
```

Missing the target is fine and expected. Faking it is not. Never present an
estimate as a measurement, never cherry-pick runs, and never claim the target
when you did not hit it. Report the honest number even when it disappoints.

## Example

User: `/delusion make parse_log() 10x faster`

```
Delusional target
Original: make parse_log() 10x faster
Target:   make parse_log() 100x faster on the 50 MB sample log
Done means:
- benchmark script times parse_log() on the sample, baseline recorded
- >= 100x speedup vs baseline, median of 5 runs
- existing tests pass, output byte-identical to the old version
- function signature unchanged
```
