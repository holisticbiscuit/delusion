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
| Gap + next | what blocked the rest, and what to try next |

And a three-line summary against what you actually asked for:

```
Your goal:  10x faster
Achieved:   140x faster
Difference: 14x past your goal
```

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

![Ten functions, aimed at 1000x](assets/results-v1.7.png)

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
real v1.7 race failures: the v1.7 harness caught 0 of 4, v1.8 catches 4 of 4.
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
