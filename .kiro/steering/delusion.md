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

Pick the lens: the domain's list of what "best" means and how to measure it
(`references/lenses.md`: speed, website, skill or prompt, DSP and audio, code,
writing, visual design; none fits: write one with 3+ axes, each with a tool or
test). Pick the main axis; apply the first rule that fits:

| Goal | Rule |
|---|---|
| Already extreme (1000x+) | x10, stricter proof: realistic input, every path covered |
| Numeric multiplier | x100 (10x → 1000x) |
| Percentage or bounded | Remaining gap ÷100 (99% → 99.99%); at the limit: prove it |
| No number, measurable axis | 1000x on that axis ("as fast as possible" → 1000x) |
| Quality | Beat the best existing example (§4 Reference) on every lens axis |
| Scope | Complete and production-grade, every edge case |

Speed: also within 1.25x of the floor (§4). Several items: each gets the full target, even ones already fast.

## 3. Show the target

Every run, small or self-invoked, before any work, print (sober, checkable,
no unmeasurable number):

```
Delusional target
Original:  <user's prompt, one line>
Lens:      <domain>: <3+ axes, each with its tool or test>
Target:    <inflated goal; several items: one line each with its own number>
Reference: <best existing example to beat, or "speed: the floor">
Done means:
- <3-5 verifiable bullets>
```

An axis no tool can measure, and every docs or writing task, gets a 3-6 item
pass/fail rubric; score the
original before changing anything. A rubric the original or the reference
fully passes is too easy: add items until it fails. Trivial task (typo,
one-liner): one Target line, one concrete check and the Verdict line; skip
the rest of §4's prep and the log.

## 4. Work

Start immediately; do not ask for confirmation.

Before any route or draft (trivial tasks: skip this):
- Log: read `~/.delusion/wins.md` lines for this lens; seed one candidate from
  a past winner.
- Checker first: build the tool or test for every lens axis, run it on the
  original, keep the numbers. Never change it after the baseline.
- Reframe: print 2-3 ways the task itself could differ (the work is not
  needed, split it, merge it, a different medium); pick one with a reason.

Measure right, once:
- Fix input, method and correctness check before the baseline; never change them after.
- Untested behaviour you change? Pin its output (value and type) first.
- Smoke-run on a tiny input; baseline over ~30 s: say so. Check big inputs
  against a fast reference, not the slow code.
- One script times all items: slow code one call per sample, fast code looped,
  best-of-k under ~1 ms.
- 3 separate invocations in one command; median and range. Hit only if the
  median hits. Every printed number comes from the code printing it.

Route tournament: find the fastest, don't hope for it. Python:
`scripts/race.py` beside this file (`--selftest` first; other languages:
`--cmd`). Details, route cookbook, subagent briefs: `references/race.md`
(hosts without these files: github.com/holisticbiscuit/delusion,
skills/delusion).
1. Floor first: work any route must do (one call, read input, build output).
   Ceiling = baseline ÷ floor.
2. 3+ candidates of different kinds, highest ceiling first: remove the work,
   complexity class, loops in C, data layout, tuning.
3. Race them and the incumbent: edge, random and mutated inputs must match;
   a win must beat the noise. Read the winner before adopting it.
4. Over 1.25x the floor: stack levers and race again.
5. No tables sized to the benchmark, no caching on arguments.

Every other goal: a draft tournament (briefs in `references/lenses.md`):
1. Reference: find the 1-3 best existing examples (the repo, sibling projects,
   the web, known exemplars) and run the checker on them too. A stand-in you
   wrote is not a reference: report the reference as not measured.
2. Drafts: 3+, each from a different thesis: minimal, maximal, an inverted
   assumption, a pattern borrowed from another field, the log's past winner.
   Two looks of one idea count as one draft.
3. Use it for real, as the lens says: render and click through, run the skill
   on tasks with and without it, run the real workload, a fresh reader.
4. Judge blind: 3 fresh subagents, pairwise, order shuffled, labels stripped;
   majority wins. Merge the best parts of the losers into the winner.
5. Critique loop: a fresh critic names the 3 biggest weaknesses; fix, re-run
   the checker, judge the new version against the last.
6. Taste decides it (looks, tone)? Show the top 2 in the report.
7. Edited after the last check? Run the checker and one judge pair again.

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
- the target is hit (measurable axis: after one more attempt at the next order;
  every other goal: the checker meets the target and fresh blind judges prefer
  the final over both the original and the reference; no measured reference:
  the original only, and the Verdict says so),
- the race winner is within 1.25x of the floor, or
- a proven wall: 3 attempts in a row with no gain (under 5% or noise; critique
  rounds: no checker or judge gain), each a different route, plus a written
  reason (physical limit, I/O bound, hard limit). Far from target means change
  route, not stop.

Over 1.25x the floor with fewer than 3 routes raced is not a wall. A rubric
every draft passes is not a hit: raise the rubric.

## 7. Report

Every run ends with this (one row per item; absolute times before and after):

| | |
|---|---|
| Target | <delusional target> |
| Achieved | <median (range), or "not measured"> |
| Measured by | <command, benchmark or check> |
| Guard | <every lens axis before → after; name each one that got worse> |
| Gap + next | <what blocked the rest, next ideas> |

Then the user's original goal:

```
Your goal:  <what the user originally asked for>
Achieved:   <measured result>
Difference: <a number: "15x past your goal", "30% short", "rubric 2/6 → 6/6"; no number in the goal: vs baseline>
```

Not a trivial task? Append one line to `~/.delusion/wins.md` (create it):
`<date> | <lens> | <task> | won: <route or thesis> | lost: <others> | <gain>`.
The project names its own knowledge base (CLAUDE.md, a wiki)? Add it there too.

Numbers came from logs? Run `scripts/check_report.py report.txt <logs>` and fix
anything it flags. Final line, always: `Verdict: HIT`, `Verdict: MISSED (<how
far>, <why>)` or `Verdict: NOT MEASURED (<why>)`. Scored only by you, with no
checker or blind judge on the final: NOT MEASURED.

Missing the target is fine. Faking it is not: no estimates as measurements,
no cherry-picked runs, no unearned claims.
