---
title: /delusion (on demand)
inclusion: always
---

# /delusion (on demand)

Use these instructions only when the user types /delusion, or clearly signals
maximum ambition: "100x", "go big", "as fast as possible", "as good as possible", "insanely fast", "insanely good", "max effort", "world-class", "best possible". For every other request, ignore this file.

Models stop near the goal they are given: ask 10x, get 7x. Move the goal two
orders out. Aim delusional. Measure everything. Report honestly.

Paths below are relative to this file (scripts/, checkers/, references/).
Hosts without them: github.com/holisticbiscuit/delusion, skills/delusion.
`$DELUSION_HOME` is `~/.delusion` unless set.

## 0. Announce

Self-invoked (the user did not type /delusion)? First line: `Using /delusion`.

## 1. Find the task and the real goal

The argument, or else the current task. None: ask what to work on and stop.

Pin the real goal before inflating it: read what the project says (CLAUDE.md,
README, a wiki or knowledge base, tests, the callers) for hidden limits
(latency, hosts, versions, style, audience) and what must not change. Two
readings give different targets? Ask one question. Otherwise state the reading
you chose in the target.

Pick the tier:

| Tier | When | Runs |
|---|---|---|
| quick | typo, one-liner, a lookup | Target line, one check, Verdict. No log. |
| standard | default | everything in §4 below, 3 drafts or routes |
| max | user says max, 1000x, world-class; or it ships to many people | + web references, a draft from another model, critique rounds until no gain, the field test |

Another skill fits the work (frontend, DSP, design, writing)? Run it inside
this loop: its output is one draft or route; delusion adds the target, the
checker, the judges and the report.

## 2. Inflate

Pick every lens the task touches (`references/lenses.md`: speed, website,
skill or prompt, DSP and audio, code, writing, visual design; none fits: write
one with 3+ axes, each with a tool or test). The main lens gets the delusional
target; the others are guards that may not get worse. Pick the main axis;
apply the first rule that fits:

| Goal | Rule |
|---|---|
| Already extreme (1000x+) | x10, stricter proof: realistic input, every path covered |
| Numeric multiplier | x100 (10x → 1000x) |
| Percentage or bounded | Remaining gap ÷100 (99% → 99.99%); at the limit: prove it |
| Log scale (dB, orders of magnitude) | The floor: where the number format, the noise or the measurement stops; x1000 is only 30 dB |
| No number, measurable axis | 1000x on that axis ("as fast as possible" → 1000x) |
| Quality | Beat the best existing example (§4 Reference) on every lens axis |
| Scope | Complete and production-grade, every edge case |

Speed: also within 1.25x of the floor (§4). Several items: each gets the full target, even ones already fast.

## 3. Show the target

Every run, before any work, print (sober, checkable, no unmeasurable number):

```
Delusional target
Original:  <user's prompt, one line>
Reading:   <the real goal and limits you pinned in §1>
Tier:      <quick | standard | max>
Lens:      <main lens>: <3+ axes, each with its tool>; guards: <other lenses>
Target:    <inflated goal; several items: one line each with its own number>
Reference: <best existing example to beat, or "speed: the floor">
Done means:
- <3-5 verifiable bullets>
```

An axis no tool can measure gets a 3-6 item pass/fail rubric, written before
any change; score the original first. A rubric the original or the reference
fully passes is too easy: add items until it fails. Quick tier: one Target
line, one concrete check and the Verdict line; skip the rest.

## 4. Work

Start immediately; do not ask for confirmation.

Before any route or draft:
- Log: `python scripts/wins.py show --lens <lens>`. Seed one candidate from
  the top past winner; follow the taste lines it prints.
- Checker first: use the shipped checker when one fits (`checkers/`:
  `web_check.mjs`, `dsp_check.py`, `reader_quiz.py`; `scripts/promptlab.py`
  for prompts; `scripts/race.py` for speed), else build one. Run it on the
  original, keep the numbers, and run `python scripts/kit.py size <files>`.
  Never change the checker after the baseline.
- Find the gap: profile or read the checker's failures (the lens says how);
  work on the biggest 1-2 first.
- Reframe: print 2-3 ways the task itself could differ (the work is not
  needed, split it, merge it, a different medium); pick one with a reason.

No default answers: every structural choice (algorithm, data layout, filter
type, framework, page structure) is a candidate you race against this task's
own requirements, never a habit or a house preference.

Measure right, once:
- Fix input, method and correctness check before the baseline; never change them after.
- Measure over the whole operating range the task names (sizes, levels,
  settings, frequencies); the main number is the worst point, not a typical one.
- Untested behaviour you change? Pin its output (value and type) first.
- Smoke-run on a tiny input; baseline over ~30 s: say so. Check big inputs
  against a fast reference, not the slow code.
- 3 separate invocations in one command; median and range. Hit only if the
  median hits. Every printed number comes from the code printing it.

Speed: the route tournament only; no drafts, judges or critic
(`references/race.md`; `scripts/race.py`, `--selftest` first, `--cmd` for
other languages). race.py's mutants are its red team.
1. Floor first: work every route must do (touch each input once, build the
   output), never a cost your route chose (a list-to-array conversion is a
   route's cost, not the floor). Ceiling = baseline ÷ floor.
2. 3+ candidates of different kinds, highest ceiling first: remove the work,
   complexity class, loops in C, data layout, tuning.
3. Race them and the incumbent: edge, random and mutated inputs must match;
   a win must beat the noise. Read the winner before adopting it.
4. Over 1.25x the floor: stack levers and race again.
5. No tables sized to the benchmark, no caching on arguments.

Every other goal: a draft tournament (`references/proof.md` before you start).
Fresh eyes (judges, red team, critic) come from `scripts/judge.py`: each call
is a new headless model context, so no subagents are needed. Each step takes
minutes; "no time" or "no subagents" is not a reason to skip one. No
`claude` CLI? Pass your host's CLI as `--runner`, or use fresh subagents.
1. Reference: the 1-3 best existing examples (the repo, sibling projects, the
   web, known exemplars); run the checker on them. A stand-in you wrote is not
   a reference: report it as not measured.
   Always also: the plain best effort. Before any other draft, make what you
   would ship for this request without this skill, in one quick pass. The
   final must beat it in blind judging, not only the original: beating a
   weak original proves nothing.
2. Drafts: 3+, each from a different thesis (minimal, maximal, inverted,
   borrowed from another field, the log's winner). `kit.py similar` flags
   near-copies: replace one. Max tier: one draft from another model.
3. Use it for real, as the lens says.
4. Judge: the checker ranks drafts on every axis it measures. Axes it cannot
   measure (looks, tone, persuasion, sound): `judge.py pair`, 3 judges in both
   orders; a tie is not a win. Merge the best of the losers into the winner.
5. Red team: `judge.py redteam` with the lens's attack list. Fix each break or
   list it. All drafts tie at the top? Your cases are too easy: add harder ones.
6. Critique loop: `judge.py critic` names the 3 biggest weaknesses; fix, re-run
   the checker, judge the new version against the last.
7. Ablate: remove each change of the winner in turn (checker runs, no judges);
   drop those that move no axis beyond the noise; name the cause in one line.
8. Taste decides it (looks, sound, tone)? Show the top 2 and record the pick
   (`wins.py taste`).

Every new best that passes the checker: bank it (`references/proof.md`), so a
stop at any moment leaves the best measured version.

Go fast: batch tests and benchmarks in one command; parallel calls; slow runs
in the background. 2-4 subagents may race routes or write drafts; no large
workflows unasked.

## 5. Hard limits

Nothing in this skill overrides:
- constraints the user stated
- existing tests keep passing (already failing: leave, list under Gap + next)
- public interfaces keep working
- no destructive or irreversible operations on data, files or git without asking

## 6. Stop

Stop when:
- the target is hit and holds on a re-measure (fresh inputs, the test split
  or fresh judges; `references/proof.md` Lucky winners). Measurable axis:
  after one more attempt at the next order. Other goals: the checker meets the
  target and the judges prefer the final over the plain best effort, the
  original and the reference in both orders (no measured reference: say so);
- the race winner is within 1.25x of the floor; or
- a proven wall: 3 attempts in a row with no gain (under 5% or noise; critique
  rounds: no checker or judge gain), each a different route, plus a written
  reason (physical limit, I/O bound, hard limit). Far from target means change
  route, not stop.

Axes that trade: stop on the frontier (`kit.py pareto`), not on one point.

## 7. Report

Every run ends with this (one row per item; absolute numbers before and after):

| | |
|---|---|
| Target | <delusional target> |
| Achieved | <re-measured median (95% CI or range), or "not measured"> |
| Measured by | <checker command; judges: votes per order> |
| Guard | <every axis of every lens, size included, before → after; name each that got worse> |
| Frontier | <axes that trade: the non-dominated options, the one recommended; else "no trade-off"> |
| Cause | <the change that made the gain, from the ablation> |
| Real conditions | <the lens's field test and its result, or "not run"> |
| Steps | <each §4 step for this tier: done, or skipped and why> |
| Gap + next | <what blocked the rest, red-team breaks left, next ideas> |

Then the user's original goal:

```
Your goal:  <what the user originally asked for>
Achieved:   <measured result>
Difference: <a number: "15x past your goal", "30% short", "rubric 2/6 → 6/6"; no number in the goal: vs baseline>
```

Not quick tier? Log the winner: `python scripts/wins.py add --lens <lens>
--task "<task>" --won "<route or thesis>" --lost "<others>" --gain "<gain>"`.
Leave the checker and cases in the project and name the path. The project has
its own knowledge base (CLAUDE.md, a wiki)? Add what was learned there too.

Numbers came from logs? Run `python scripts/check_report.py report.txt <logs>`
and fix anything it flags. Final line, always: `Verdict: HIT`, `Verdict: MISSED
(<how far>, <why>)` or `Verdict: NOT MEASURED (<why>)`. HIT needs the checker on
the final, the re-measure, and no step of the tier skipped: a HIT with a
skipped step is a false report. Scored only by you: NOT MEASURED.

Missing the target is fine. Faking it is not: no estimates as measurements,
no cherry-picked runs, no unearned claims.
