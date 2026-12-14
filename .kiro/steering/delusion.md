---
title: /delusion (on demand)
inclusion: always
---

# /delusion (on demand)

Use these instructions only when the user types /delusion, or clearly signals
maximum ambition: "100x", "go big", "as fast as possible", "as good as possible", "insanely fast", "insanely good", "max effort", "world-class", "best possible". For every other request, ignore this file.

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
| Already extreme (100x+ or similar) | Keep the number; raise the bar on proof and completeness | 1000x → 1000x, benchmarked on realistic input, every path covered |
| Numeric multiplier | x10 | 10x faster → 100x faster |
| Percentage or bounded | Shrink the remaining gap tenfold; at the limit becomes "at the limit, and proven" | cut size 20% → cut it 92% (80% left → 8% left); 99% → 99.9%; 0 errors → 0 errors, proven by a test that would catch one |
| No number, measurable axis (speed, size, memory) | 100x on that axis | "as fast as possible", "go big on speed" → 100x faster |
| Quality | Reference-grade: the best version that exists | "clean this up" → code a maintainer would cite as the example |
| Scope | Complete and production-grade, every edge case | "add login" → login, logout, reset, lockout, errors, tests |
| No stated goal | Inflate the dominant axis you found | |

## 3. Show the target

Before any work, print this block. It must be readable in 5 seconds:

```
Delusional target
Original: <user's prompt, one line>
Target:   <inflated goal, one line>
          <several items (functions, pages...): one line per item instead,
           each with its own number, e.g. "pair_count: 100x">
Done means:
- <3-5 verifiable bullets>
```

Write it as a sober engineering brief: no role-play, no hype. Every bullet must
be checkable. Never invent a number you cannot measure.

No natural metric (docs, design, writing, cleanup): the first bullet is a rubric
of 3-6 concrete pass/fail criteria. Score the original against it before you
change anything.

## 4. Work

- Start immediately. Do not ask for confirmation.
- Fix the benchmark input, method and correctness check before the baseline,
  and never change them afterwards to make a number look better.
- If you are changing existing behaviour and no tests cover it, first write one
  that pins the current output, so speed is never bought by breaking correctness.
- Measure the baseline before the first change, and again after every
  significant change.
- Timings are noisy. Run the whole benchmark script at least 3 separate times
  (3 invocations, not repeats inside one) and report the median and the
  range. A target counts as hit only if the median hits it.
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

Target looks impossible? Measure the floor: time the unavoidable work alone (for
example, just reading the input). Report it, and how close you got to it.

| Thought | Reality |
|---|---|
| "Already much better" / "good enough" | Not a stop reason. Compare to the target. |
| "It's already optimal" | Prove it: measure the floor. |
| "One run is enough" | Noise. 3 runs, median and range. |
| "Roughly 50x" | Estimates are not measurements. Measure or say "not measured". |

## 7. Report

Always end with (one row per item when there are several):

| | |
|---|---|
| Target | <delusional target> |
| Achieved | <measured result as median (range), or "not measured"> |
| Measured by | <command, benchmark or check> |
| Gap + next | <what blocked the rest, and next ideas> |

Then close with this three-line summary, measured against the user's original
goal (not the inflated target):

```
Your goal:  <what the user originally asked for>
Achieved:   <measured result>
Difference: <achieved vs the original goal, e.g. "15x past your goal", "30% short of it", "rubric 2/6 → 6/6">
```

The Difference line is always a number or a count. If the original goal had no
number, compare against the baseline (for example "215x faster than before").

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
- benchmark script times parse_log() on the sample; 3 runs, baseline recorded
- >= 100x speedup vs baseline, median of 3 runs
- existing tests pass, output byte-identical to the old version
- function signature unchanged
```
