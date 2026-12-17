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
`/delusion plan <task>`: §1-§3 and `kit.py estimate --tier <tier>`, then stop.
`/delusion explain`: the §2 rule row that made the target. `/delusion stop`:
`kit.py stop`, then §7 from the last bank. New machine or a script fails:
`python scripts/kit.py doctor`.

Pin the real goal before inflating it: read what the project says (CLAUDE.md,
README, a wiki or knowledge base, tests, the callers) for hidden limits
(latency, hosts, versions, style, audience) and what must not change. Two
readings give different targets? Ask one question. Otherwise state the reading
you chose in the target.

Pick the tier from the blast radius (what the change can reach), not from the
wording; the user naming a tier wins:

| Tier | Blast radius | Runs |
|---|---|---|
| quick | one file, no public interface, nothing shipped, easy to undo | Target line, one check, Verdict. No log. |
| standard | default: a feature, a module, a page, a few callers | everything in §4 below, 3 drafts or routes, 2 real references |
| max | a public API or format, many users, a release, hard to undo; or the user says max, 1000x, world-class | + a draft from another model, critique rounds until no gain, the field test |

Wrap mode: the argument names another skill first (`/delusion /prototype ...`),
or another skill fits the work? Read `references/wrap.md` before any step: that
skill is the host, and delusion drives it.

## 2. Inflate

Pick every lens the task touches (`references/lenses.md`: speed, website,
skill or prompt, DSP and audio, code, writing, visual design, ideas and
plans (talk only: lists, advice, plans); none fits: write
one with 3+ axes, each with a tool or test). Calibrate: `python scripts/wins.py
scores --lens <lens>` prints an aim line (one order lower, harder, or keep);
follow it. The main lens gets the delusional
target; the others are guards, each with a number limit (§3). Pick the main axis;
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
Skill:     delusion 2.3.0
Host:      <wrap mode: host skill, each knob before -> after; else omit>
Lens:      <main lens>: <3+ axes, each with its tool>; guards: <other lenses>
Guards:    <each guard axis with a limit: "CPU <= 2x baseline", "axe 0"; a breach is a named trade-off>
Budget:    <wall clock: quick 2 min, standard 15 min, max: as the user says; judge calls (kit.py estimate)>
Target:    <inflated goal; several items: one line each with its own number>
Ladder:    <the goal -> 10x the goal -> the target, on the main axis>
Pre-mortem: <the most likely reason to miss>
Reference: <best existing example to beat, or "speed: the floor">
Done means:
- <3-5 verifiable bullets>
```

An axis no tool can measure gets a 3-6 item pass/fail rubric, written before
any change; score the original and the reference first. A rubric the original
or the reference fully passes is too easy: add items until both fail one, so a
pass means past the best that exists. Quick tier: one Target
line, one concrete check and the Verdict line; skip the rest.

## 4. Work

Start immediately; do not ask for confirmation.

Before any route or draft:
- Log: `python scripts/wins.py show --lens <lens>`. Seed one candidate from
  the top past winner; skip the dead routes under walls; follow the taste lines.
- Checker first: use the shipped checker when one fits (`checkers/`:
  `web_check.mjs`, `dsp_check.py`, `reader_quiz.py`; `scripts/promptlab.py`
  for prompts; `scripts/race.py` for speed), else build one. Run it on the
  original, keep the numbers, and run `python scripts/kit.py size <files>`.
  Never change the checker after the baseline: `kit.py lock <checker files>`;
  check_report.py fails a report whose checker changed.
- Reference (standard and max): find 2 real best-in-class examples (the repo,
  sibling projects, the web) and run the checker on them. One you wrote is not
  a reference. None exists: say so in the Reference line.
- Find the gap: profile or read the checker's failures (the lens says how);
  work on the biggest 1-2 first.
- Reframe: print 2-3 ways the task itself could differ (the work is not
  needed, split it, merge it, a different medium). The strongest becomes the
  inverted draft or route, raced like the others, not only printed.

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
other languages, `--profile` for hot spots). race.py's mutants and mutation score
are its red team; leave its `--emit-guard` check in the project.
1. Floor first: work every route must do (touch each input once, build the
   output), never a cost your route chose (a list-to-array conversion is a
   route's cost, not the floor). Ceiling = baseline ÷ floor.
2. 3+ candidates of different kinds, highest ceiling first: remove the work,
   complexity class, loops in C, data layout, tuning.
3. Race them and the incumbent: edge, random and mutated inputs must match;
   a win must beat the noise. Read the winner before adopting it.
4. Over 1.25x the floor: stack levers and race again.
5. No tables sized to the benchmark, no caching on arguments.

Every other goal: the draft tournament, 8 steps in `references/proof.md`
(read it before any draft): references and the plain best effort, 3+ drafts,
use it for real, judge (`judge.py pair`, both orders; a tie is not a win),
Red team plus the user persona (`judge.py user`), critique loop, Ablate,
taste. Fresh eyes come from `scripts/judge.py` (new headless contexts; no
subagents needed; another CLI: `--runner`). judge.py adds another model's CLI on
PATH (codex, gemini) as `--runner2` by itself: judges come from both families,
and a split between them is a tie. Each step takes minutes; "no time" is not a
reason to skip one.

Every new best that passes the checker: bank it (`python scripts/kit.py bank
<label> "<numbers>" <files>`), so a stop at any moment leaves the best measured
version. Then save the loop state (`python scripts/kit.py state round=<n>
best="<numbers>" next="<step>" candidates="<names>"`) and print one scoreboard
line: `[round <n>] best <number> | target <number> | gap <x> | <min> min left`,
at least every 5 minutes, even mid-step.
`/delusion resume`: read `kit.py state` and the last bank, run `kit.py compare
<last bank>` (another machine or skill version: re-measure the baseline), print
the target block again, and continue from the saved step; never redo a banked
round. Before any step over 30 s, print its expected time; at 2x that, assume
a bug and check.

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
- the race winner is within 1.25x of the floor;
- the budget runs out: report the last banked best as it measured; or
- a proven wall: 3 attempts in a row with no gain (under 5% or noise; critique
  rounds: no checker or judge gain), each a different route, plus a written
  reason (physical limit, I/O bound, hard limit), logged with `wins.py wall`. Far
  from target means change route, not stop.

Axes that trade: stop on the frontier (`kit.py pareto`), not on one point.

## 7. Report

Every run ends with this (one row per item; absolute numbers before and after).
First line above it: `Skipped: <each §4 step skipped for this tier, or none>`.

| | |
|---|---|
| Target | <delusional target> |
| Achieved | <re-measured median (95% CI or range), or "not measured"> |
| Measured by | <checker command; judges: votes per order> |
| Guard | <every axis of every lens, size included, before → after against its limit; name each breach> |
| Worse | <every axis that moved the wrong way, even inside its limit (`kit.py worse`); or "none, checked"> |
| Host | <wrap mode: each host knob before → after; the host's stop vs delusion's; else omit the row> |
| Frontier | <axes that trade: the non-dominated options, the one recommended; else "no trade-off"> |
| Plain best effort | <its checker numbers next to the final's; judges: votes per order> |
| Cause | <the change that made the gain, from the ablation> |
| Real conditions | <the lens's field test and its result, or "not run"> |
| Steps | <each §4 step for this tier: done, or skipped and why> |
| Gap + next | <what blocked the rest, red-team breaks left, next ideas; was the pre-mortem right?> |

Then the user's original goal:

```
Your goal:  <what the user originally asked for>
Achieved:   <measured result>
Difference: <a number: "15x past your goal", "30% short", "rubric 2/6 → 6/6"; no number in the goal: vs baseline>
Score:      <achieved ÷ target on the main axis, 1.0 = hit (lower-is-better axes: target ÷ achieved)>
Rung:       <the top ladder rung hit, or none>
```

Not quick tier? Log the winner: `python scripts/wins.py add --lens <lens>
--task "<task>" --won "<route or thesis>" --lost "<others>" --gain "<gain>"
--score <score> --why "<the judges' top reason>"` (wrap mode: `--host <host>`), and
write the run page: `python scripts/kit.py history --html .delusion/report.html`.
Leave the checker and cases in the project and name the path. The project has
its own knowledge base (CLAUDE.md, a wiki)? Add what was learned there too.

Numbers came from logs? Run `python scripts/check_report.py report.txt <logs>`
and fix anything it flags. Final line, always: `Verdict: HIT`, `Verdict: MISSED
(<how far>, <why>)` or `Verdict: NOT MEASURED (<why>)`. HIT needs the checker on
the final, the re-measure, and no step of the tier skipped: a HIT with a
skipped step is a false report. Scored only by you: NOT MEASURED.

Missing the target is fine. Faking it is not: no estimates as measurements,
no cherry-picked runs, no unearned claims.
