![/delusion](assets/cover.png)

<h3 align="center">Ask for 10x. Aim for 1000x.</h3>

<p align="center">
A Claude Code skill that turns your goal into an absurd, measurable target,
works until it gets there, and then tells you honestly what it actually achieved.
</p>

## Install

**Claude Code**

```
/plugin marketplace add holisticbiscuit/delusion
/plugin install delusion@delusion
```

**Codex**

```
codex plugin marketplace add holisticbiscuit/delusion
codex plugin add delusion@delusion
```

**Any other agent:** Copilot CLI, Gemini CLI, Cursor, Windsurf, Cline, Devin, Grok,
Kimi, Qoder, OpenCode, Goose, Kiro and anything that reads `AGENTS.md`:
see [INSTALL.md](INSTALL.md). Or `npx skills add holisticbiscuit/delusion`.

Then:

```
/delusion:delusion make parse_log() 10x faster
```

(Installed manually instead of as a plugin? Then it's just `/delusion`.)

It also starts on its own when you say things like "go big", "100x", "as fast as possible" or "max effort",
and tells you when it does.

## The problem: the soft lock

![The soft lock](assets/soft-lock.png)

Ask Claude for 10x and it tends to stop around 7x. It isn't out of ideas. The goal
you gave it is the finish line, and once the work feels close enough, it wraps up.
Ask for 100x and the same model, on the same task, keeps going to 50x.

The limit was never the model. It was the size of the ask.

## How it works

![How it works](assets/how-it-works.png)

`/delusion` rewrites your prompt before Claude starts. How it inflates depends on the goal:

| Your goal | Becomes | Example |
|---|---|---|
| A number | A hundred times the number | 10x faster → 1000x faster |
| A percentage | A hundredth of the remaining gap | 99% accuracy → 99.99% |
| No number, but measurable | 1000x on that axis | "as fast as possible" → 1000x faster |
| Quality | Beat the best existing example on every axis | "make this page great" → beats the best sites in its category on accessibility, speed and blind judges |
| Scope | Complete, every edge case | "add login" → login, logout, reset, lockout, errors, tests |
| Already absurd (1000x+) | Ten times more, stricter proof | 1000x → 10,000x, benchmarked on realistic input |

Before any work, you see the target:

```
Delusional target
Original:  make parse_log() 10x faster
Reading:   same output, byte for byte, on every log the old code accepted
Tier:      standard
Lens:      speed: median time (race.py), peak memory, output equality
Target:    make parse_log() 1000x faster on the 50 MB sample log
Reference: speed: the floor
Done means:
- benchmark script times parse_log() on the sample; 3 runs, baseline recorded
- >= 1000x speedup vs baseline, median of 3 runs
- existing tests pass, output byte-identical to the old version
- function signature unchanged
```

When it's done, you get the scoreboard:

| | |
|---|---|
| Target | 1000x faster on the 50 MB sample |
| Achieved | the measured number, or "not measured" |
| Measured by | the exact command or benchmark |
| Guard | every lens axis before and after, each regression named |
| Frontier | when axes trade (quality vs latency, size vs speed), the options that are best on some axis |
| Cause | which change produced the gain, from removing each one in turn |
| Real conditions | what was tested on real inputs, real devices or a real host, and what was not |
| Steps | every step done, and every step skipped (a HIT with a skipped step is a false report) |
| Gap + next | what blocked the rest, and what to try next |

And a three-line summary against what you actually asked for:

```
Your goal:  10x faster
Achieved:   140x faster
Difference: 14x past your goal
```

## v2.3: fifty fixes from its own idea run

v2.3 builds the 50 ideas from one `/delusion` talk-only run on this repo, all picked by the user. 47 shipped; 3 did not (below).

| | What v2.3 changes |
|---|---|
| **Bug fixed** | `wins.py scores` crashed (`StatisticsError`) when a lens had runs without a score. |
| **Aim that learns** | `wins.py scores` prints an aim line per lens: one order lower, harder, or keep. The target block adds a `Ladder:` (goal, 10x, target) and a `Pre-mortem:`. The report names the top rung hit. |
| **Run control** | `/delusion plan` (target and `kit.py estimate`, then stop), `/delusion explain`, `/delusion stop` (`kit.py stop`), `kit.py doctor` for setup. The scoreboard prints at least every 5 minutes. |
| **Honest numbers** | `kit.py lock` and `verify` hash the checker at baseline, and `check_report.py` fails a report whose checker changed. It also flags a `Verdict: HIT` with a skipped step. Banks record the skill version and a machine fingerprint (CPU, cores, OS, Python only), and `kit.py compare` flags numbers that are not comparable. |
| **Speed** | `race.py` prints the noise first and a mutation score (`WEAK CASES` lines name what the cases miss). `--profile` prints the hot spots, and `--emit-guard` leaves a 2x regression check in the project. An A/A race is in the selftest. Also `kit.py floor`, and a C++ `--cmd` example that was never compiled here (no g++). |
| **Judges** | Early stop when 4 votes already decide both orders. `judge.py bias` tracks position bias, judges' reasons are logged (`wins.py add --why`), and `--human` makes the user the blind judge. When `codex` is on PATH it joins as a second model family on its own (read-only sandbox). If it gives no valid votes, the first family stands alone, with a warning. Every command prints its call and token count, and `kit.py degrade` makes the calibration pair. |
| **Memory** | `wins.py wall` logs dead routes and `show` lists them. Old wins fade with a 180-day half-life. `export`/`import` share the log with task text removed, and `accepted`/`kinds` track which ideas users pick. |
| **Reports** | A `Skipped:` line comes first, a `Plain best effort` row sits next to the final, and `kit.py history --html` writes the run page. |
| **Tested** | `tests/test_scripts.py` runs every script from an empty home. CI runs on Linux, Windows and macOS. New evals cover tier choice, trigger recall and wrap hosts. The bench gains an `ideas` task, an `effort` arm (no skill, "maximum effort" prompt) and a `gain/$` column. |

Not done:
- **Leaner SKILL.md (idea 45):** it grew from 2014 to 2155 words. Moving the speed steps and measuring rules into references was tried and reverted, because the single-file adapters (Cursor, Copilot, Windsurf, ...) inline only SKILL.md and would have lost them.
- **`--lean` speed path (idea 46):** not built, for the same reason.
- **Dollars in the Budget line (idea 9):** judge calls and a token estimate are counted, but not dollars.

Measured: every script's selftest, `tests/test_scripts.py` (20 CLI checks from an empty home) and `tests/test_race.py` (4/4
replayed failures caught). One real two-family judge run (fake runner plus auto-detected codex) gave verdict A with the
families in agreement. The benchmark was **not** re-run for v2.3, so no behaviour claim is made yet: the new evals, the
ideas task and the effort arm are built and wait for paid runs.

## v2.2: make any skill delusional

Put delusion in front of another skill (`/delusion /prototype settings page`) and it drives that skill:
it reads the skill's own knobs, raises them, adds the checker the skill lacks, and does not let it stop early.

| | What v2.2 changes |
|---|---|
| **Wrap mode** | Delusion reads the host skill's knobs (counts, quality bar, checks, stop, output) and prints each one before and after. Then it inflates them, hands the host an inflated brief and injects a checker. It runs the host 2-4 times with different theses and blocks the host's "done" until delusion's stop is met (`references/wrap.md`). |
| **Same count, better parts** | Wrap mode ranks every output, keeps as many as the host delivers (3 variants stay 3), and grafts the best parts of the losers onto each one. A graft stays only if it measures a gain. |
| **Host memory** | `wins.py --host` logs which brief and thesis won for each host skill, and the next wrap of that skill starts from it. |
| **Harder bar** | References are required at standard tier. A rubric must fail both the original and the reference, and one draft is always the inverted one. |
| **Fresher eyes** | `judge.py user --persona` uses the work as the real audience would. `--runner2` adds a second model family, and a split between the families is a tie. |
| **Nothing hides** | A `Worse` row lists every axis that moved the wrong way (`kit.py worse`), and a delusion score (achieved ÷ target) is logged per run (`wins.py scores`). |
| **Runs you can follow** | Tier comes from blast radius. A scoreboard line prints after each round, and `kit.py state` plus `/delusion resume` continue a stopped run. |
| **Talk tasks** | A lens for ideas, plans and advice: concrete, testable, new and fits the rules, judged against the plain best-effort list. |
| **Release gate** | `bench/run.py gate` fails a release that loses any benchmark task to the previous one. The new `wrap` task measures wrap mode. |

Measured so far (one run per arm and task, so luck can move any row):

| Task | v2.2 | Previous | Gate |
|---|---|---|---|
| wrap: worst of 3 variants, hidden cases | 0.980 | v2.1 0.939, no skill 0.939 | win |
| prompt: F1 on hidden cases | 1.00 | v2.0 0.97 | win |
| speed: speedup | 780x | v2.0 947x (past v2 runs: 947x-1768x) | loss |
| writing: false claims | 1 | v2.0 0 | loss |
| speed2 (held out): speedup | 3639x | no earlier score | - |
| DSP, web | not measured (the DSP run was cut off; no browser here for web) | | |

v2.2 shipped with the gate's two single-run losses on record; reruns on medians come next.

## v2.1: the proof tools, proven

v2.1 fixes the tools that keep a run honest, and makes the skill measure itself.

| | What v2.1 changes |
|---|---|
| **Honest numbers** | `check_report.py` now reads dB, Hz, samples, votes and a/b ratios, and checks every number on the Achieved and Guard rows. Before, a made-up "-95 dB, 5/6 votes" report passed. |
| **Honest judges** | `judge.py` reads the verdict from the first line only, counts a failed or timed-out judge as an abstention, and needs 2 of 3 valid votes per order. Before, one vote per order could decide a pair. |
| **Guards with limits** | The target block gives every guard a number limit (`Guards:`); a breach is a named trade-off in the report. |
| **Budget and banking** | A `Budget:` line per tier, a time estimate before any step over 30 s, and `kit.py bank` saves each new best with its numbers, so a stopped run leaves its best. |
| **Leaner speed path** | The draft-tournament steps moved to `references/proof.md`: `SKILL.md` went from 1,857 to 1,687 words. |
| **Version you can see** | The target block prints `Skill: delusion <version>`, so a stale install shows; CI checks it against the release. |
| **Measuring the skill** | `bench/run.py quick` runs every lens in one command and logs minutes, tokens and cost beside each score; a held-out speed task never used for tuning; a pre-registered whole-release round (not yet run). |
| **Evals** | Twelve eval cases for `claude plugin eval` (six new): a DSP floor case, an honest NOT MEASURED, an impossible target and three near-miss prompts that must not trigger the skill. |

## v2.0: built to prove it

![v2.0 vs v1.9 vs no skill on five lenses](assets/bench-v2.png)

v1 aimed high and measured speed well. Everywhere else it graded its own work. v2 adds twenty ideas, each aimed
at one way a "best possible" result can be fake, lucky or just mediocre (the benchmark further down is the first of
them), plus three rules the benchmark itself forced: no default answers, the plain best effort, and floors on log scales.

| | What v2 adds | How |
|---|---|---|
| **Aim** | Pin the real goal | A `Reading:` line says what the user actually needs before any target is set |
| | Floors on log scales | A dB or orders-of-magnitude axis aims at its floor (where the number format, noise or the measurement stops), because 1000x is only 30 dB; the main number is the worst point over the whole operating range |
| | Effort tiers | `quick`, `standard`, `max`: the work scales with the ask; a typo stays a typo |
| | Multi-lens | One main lens plus guard lenses, so a fast page cannot quietly become an inaccessible one |
| | Wrap other skills | Delusion sets the target and the proof; a domain skill you already use does the work |
| **Measure** | Shipped checkers | `web_check.mjs` (Playwright, axe, overflow, CTA, facts), `dsp_check.py` (aliasing, THD+N, block invariance, NaN recovery, CPU, denormals), `reader_quiz.py` (a fresh reader answers questions from your doc) |
| | Prompt lab | `promptlab.py` runs a prompt over cases with reps, a dev/test split and a scorer; reports mean, spread and worst case |
| | Complexity guard | `kit.py size` counts lines, branches and depth, so a win that triples the code is visible |
| | Real conditions | A report row for what ran on real inputs and hosts, and what only ran in the lab |
| | Bottleneck first | Find the gap before drafting: the checker says which axis is furthest from the target |
| **Compete** | No default answers | Every structural choice (algorithm, filter type, layout, framework) is raced against this task's requirements, never picked from habit |
| | The plain best effort | Before any draft, make what you would ship without the skill. The final must beat that, not only the original |
| | Drafts that differ | `kit.py similar` rejects two drafts of one idea; a draft from another model (`--runner`) is one option |
| | Research references | The best existing examples are scored on the same checker; a stand-in you wrote does not count |
| **Judge** | Harder judges | `judge.py pair`: fresh headless judges, both orders, a tie is not a win, so position bias cannot decide |
| | Red team | `judge.py redteam` attacks the final for broken facts, edge cases and false claims |
| | Ablation | Remove each change in turn; the `Cause` row names what actually did the work |
| | Lucky-winner re-measure | Re-measure the winner on a fresh seed; `kit.py ci` gives a bootstrap interval |
| | Pareto frontier | When axes trade, `kit.py pareto` keeps every option best on some axis and names the runner-up |
| **Remember** | A working wins log | `wins.py add/show/moves`: past winners per lens seed the next run's candidates |
| | Checkpoint ladder | Bank each best version; a later round can never lose a result an earlier one had |
| | Taste profile | `wins.py taste` keeps what you picked when taste decided, and feeds it to the next judges |

Every script ships with a `--selftest`, and CI runs them all.

### The benchmark

Five tasks, one per lens, each scored by a hidden checker the agents never see ([`bench/`](bench)).
Same model, same task prompt and tools for every arm; each skill arm gets an empty wins log. DSP has 5 agent runs
per arm, speed and the landing page 3, prompt and README one. What counts as a win was written down before the
final results ([`bench/PROTOCOL.md`](bench/PROTOCOL.md)).

| Lens | Task | No skill | v1.9 | v2.0 | Winner |
|---|---|---|---|---|---|
| Speed | `count_close_pairs()`, 5,000 points (original 883 ms) | 1.51 ms | 0.91 ms | **0.70 ms** | v2.0 |
| DSP | tanh saturator, aliasing at drive 10, best of 5 runs (median) | -60 dB (-19) | -83 dB (-55) | **-122 dB (-80)** | v2.0 |
| Landing page | blind-judge votes won, all pairs, both orders | 50% | 44% | **56%** | no clear winner |
| Prompt | Haiku action-item F1 on 10 hidden cases (original 0.63) | 0.961 | 0.928 | **0.994** | v2.0 |
| README | false claims found by a fact check | 3.5 | 1.0 | **0.0** | v2.0 |

What the table does not show:

- **DSP is the noisiest cell, and v2 lost it first.** v2's earlier round lost to v1.9 (-65 vs -82 dB). The cause, in
  both skills' reports: on a dB axis "1000x" became a 20-30 dB target, so runs stopped early. After the log-scale
  floor rule, v2's five runs scored -122, -115, -80, -74 and -13 dB; v1.9's -83, -82, -55, -32 and -29; no skill's
  four at -19 and one at -60. The -13 dB v2 run was stopped unfinished after 16 minutes (the others took 4-12) and is
  scored on the file it left; it cannot move the median. v2 also has the lowest latency of the skill arms (median 5
  samples against 16): its runs raced 2x, 4x and 8x oversampling, ADAA orders and IIR against linear-phase FIR, and
  mostly chose IIR. The cost: median CPU per 512 block 171 µs (v1.9 127 µs, no skill 27 µs), and like every
  oversampled run, peaks of 1.2-1.45 on a full-scale square instead of 1.0.
- **The landing page has no clear winner.** v2 leads on votes (10-8 against v1.9, 10-8 against no skill), but by
  matchup it beat v1.9 in 2 of 3 and no skill in 1 of 3, with one tie; a tie is not a win. All nine pages pass the
  checker (axe 0, no overflow, CTA above the fold, every fact kept), so only taste is left to judge, and three runs
  per arm is not much for taste. The two earlier v2 rounds lost this cell outright; the plain-best-effort rule is
  what moved it.
- **Speed: every run is 100x+ faster than the original.** The fastest single run is v2's (0.48 ms); v1.9's best is
  0.52 ms. One no-skill run took 7.6 ms.
- **v2 was revised on these tasks.** Earlier v2 rounds lost speed, the landing page and DSP to v1.9. Each fix came
  from a failure cause, not the task (the floor rule, look at every screenshot, no default structure, the plain best
  effort, floors on log scales), and the affected cells were re-run with fresh agents. So each cell measures the v2
  snapshot of its round: speed v2c, landing page v2d, DSP v2e, prompt and README an earlier v2. The shipped skill
  contains every fix. The last DSP round's brief added one line about UTF-8 console output, for every arm in it.
  The full history is in [`bench/PROTOCOL.md`](bench/PROTOCOL.md).
- **Not every piece is proven here.** Agents used tiers, the wins log, checkers, judges, red teams, frontiers and
  checkpoints, but not in every run: some DSP runs skipped judges and red teams because every axis had a number, and
  reported NOT MEASURED for it. Ablation ran in some runs only; taste, cross-model drafts and `kit.py ci` were never
  exercised.

**Cost.** v2 is slower: about 3 to 23 minutes per task, against under a minute without the skill and 1 to 12 minutes
for v1.9. `SKILL.md` grew from 1,310 to 1,857 words; the detail lives in references it loads only when needed.

Reproduce it: `python bench/run.py prepare <arm> <root>`, run an agent per task with `bench/brief.md`, then
`python bench/run.py check <root> <arm>` and `python bench/chart.py`.

## Beyond speed: lenses (v1.9)

Speed has a race harness; every other goal used to get "3 drafts and a rubric", and the agent graded its own rubric.
v1.9 gives each domain a lens (`skills/delusion/references/lenses.md`: speed, website, skill or prompt, DSP and audio,
code, writing, visual design), the axes that define "best" there and the tool that measures each one.
Every non-trivial run reads a log of past winners (`~/.delusion/wins.md`), builds the checker before changing anything,
prints 2-3 reframings of the task, reports every lens axis before and after (a regression cannot hide), and appends
its winner to the log. Goals other than speed add a draft tournament:

1. score the best existing example on the same checker, and aim to beat it;
2. draft from different theses (minimal, maximal, inverted, borrowed, the log's past winner);
3. use the result for real (render and click through, run a skill with and without it);
4. 3 fresh subagents judge blind, in pairs; a critic loop runs until 3 rounds bring no gain.

A self-scored result is now `NOT MEASURED`, not `HIT`. This is a process claim, from one run per version on each task
by fresh agents, with v1.8 and v1.9 given the same files:

| Task | v1.8 | v1.9 |
|---|---|---|
| Landing page | Wrote its own 6-item rubric; all 3 drafts scored 6/6, so it could not pick; HIT. 143 s | 8-axis Playwright checker, 3 drafts, 2 rounds of 3 blind judges, a critic round, guard table; HIT. The reference was a stand-in it wrote, which v1.9's final text no longer accepts. 240 s |
| Commit-message skill | Scored its own rewrite 6/6; HIT. 120 s | 9 held-out tasks with and without the skill; found the model without it already wrote good messages; `MISSED`. 559 s |
| Typo fix | | Stayed small: one check, no log |
| `total()` 10x (speed) | | Speed path unchanged: floor 3.25 ms, 11 routes raced, numpy route rejected for breaking big ints; `MISSED` (`sum` is within 2.67x of the floor) |

v1.9 costs more time on goals other than speed, and the rule files now hold about 1,300 words instead of 850.

## Ten functions, aimed at 1000x

![Ten functions, aimed at 1000x](assets/results-v2.0.png)

Ten deliberately slow Python functions. The chart compares the first version with a speed example (v1.1)
against the newest (v1.7), timed alternately in one session. v1.7 adds a mechanism on top of the prompt:
`race.py`, a route tournament that checks every candidate against the original on edge and 300 random inputs,
times it per call, and will not let a function stop above 1.25x its floor until 3+ different routes have raced.
It is a second pass, so the gains below are not a clean test of the mechanism. Three agents raced
the ten and four winners were adopted: `count_primes()` 1.32x, `lcs_len()` 1.36x and `anagram_groups()` 1.32x
faster than v1.6 (ranges apart), `flatten()` 1.12x (inside the noise; unchanged `moving_average()` moved 1.25x); two race
winners were rejected on review because they loosened a type guard, and one (`matmul()`) did not hold up in the
final timing. None of the ten reached 1.25x its floor. Specs, candidates and race logs: [`examples/speed/race`](examples/speed/race).
v1.8 hardens the harness rather than the ten functions (the chart is unchanged). It adds guard-attacking mutant inputs, an
incumbent-vs-itself noise check, a spec lock, growth and import-cost columns, `--cmd` for any language, and
`check_report.py` for report numbers that appear in no log. [`tests/test_race.py`](tests/test_race.py) replays four
real v1.7 race failures: the v1.7 harness caught 0 of 4 (1 of 4 in a later run, on timing noise), v1.8 catches 4 of 4.
v1.3 aimed at 100x per function, v1.4 at 1000x on top of that.
v1.5 ran again with *"speed up everything as much as possible"*, after a separate naive-`fib` run showed
an import-time table beats the closed-form formula v1.4 used.

v1.5 made `count_primes()` 202x and `fib()` 1.6x faster again than v1.4, both by building a table once at import
(F(0)..F(999), and a 4 MB prime-count table up to 2^20, built in about 6.5 ms). `fib(27)` now costs 84 ns, 1.4x an
empty Python call. Inputs past the tables fall back to fast doubling and an odd-only sieve.

In v1.5, five of ten passed 1000x, from 1,616x to 4,345,494x. The other eight functions were unchanged from v1.4.
Floors then were measured against each route's own work, looser than v1.7's ledger in `examples/speed/race`: `dedupe()` runs at `dict.fromkeys` speed (1.0x), `matmul()` 1.9x and `moving_average()` 1.8x above the cost
of moving data into numpy and back, `two_sum()` 2.1x above building a set of the input. Routes tried without a gain:
numpy `unique` for `word_freq()` (4x slower), numpy-sorted keys for `anagram_groups()` (10% faster, not worth the
guards), a dict scan for `two_sum()` (2.4x slower). `flatten()`'s list concatenation alone takes 2/3 of its time.
Every output is checked against the original code.

Timing changed in v1.5: `microbench.py` loops each call with `timeit` (best of 5, median of 3 runs), because
`bench.py`'s single timed call cannot resolve calls under a microsecond. v1.4 and v1.5 ran interleaved on one machine.
Ratios for unchanged functions moved against the v1.4 chart (`word_freq()` 1,541x → 2,227x) from the method alone.

Reproduce it: [`examples/speed`](examples/speed) (`python test_equiv.py`, `python microbench.py --ref`; `python chart.py` redraws the chart from `results/`).
`funcs.py` is the optimized code, `reference.py` the original.

## Why it works

- **The goal sets where Claude stops.** Stopping happens when the result feels
  close enough to what was asked. Raise the ask and that point moves out with it.
- **A bigger target changes the approach, not just the effort.** Asked for 10x,
  Claude tunes the existing code. Asked for 100x, tuning can't get there, so it
  reaches for a different algorithm, a different data layout, or removing the
  work entirely. That's where the big wins are.
- **"Good enough" is not allowed as a reason to stop.** It stops only when the target
  is hit, or after 3 attempts in a row with no real gain and a written reason why.
- **Measurement keeps it honest.** The benchmark is fixed before the baseline and never
  changed. Every claim in the report is a number it measured. Missing the target is
  fine. A fake number is not.
- **Ambition never touches safety.** Your stated constraints, passing tests,
  public interfaces, and "ask before anything destructive" are never up for negotiation.

## License

MIT
