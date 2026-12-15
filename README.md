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
| Quality | Reference-grade | "clean this up" → code people would cite as the example |
| Scope | Complete, every edge case | "add login" → login, logout, reset, lockout, errors, tests |
| Already absurd (1000x+) | Ten times more, stricter proof | 1000x → 10,000x, benchmarked on realistic input |

Before any work, you see the target:

```
Delusional target
Original: make parse_log() 10x faster
Target:   make parse_log() 1000x faster on the 50 MB sample log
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
| Gap + next | what blocked the rest, and what to try next |

And a three-line summary against what you actually asked for:

```
Your goal:  10x faster
Achieved:   140x faster
Difference: 14x past your goal
```

## Ten functions, aimed at 1000x

![Ten functions, aimed at 1000x](assets/results.png)

Ten deliberately slow Python functions. The chart compares the first version with a speed example (v1.1)
against the newest (v1.6), timed alternately in one session. Since v1.1, `count_primes()` got 408x faster,
`fib()` 7.1x and `two_sum()` 3.3x; functions past 1000x went from 4 to 5. The v1.6 code is the v1.5 code,
re-timed: the v1.6 floor check on `flatten()` put it at 1.14x its floor (extending every leaf list plus
checking every leaf is not a list), so nothing changed. v1.3 aimed at 100x per function,
v1.4 at 1000x on top of that.
v1.5 ran again with *"speed up everything as much as possible"*, after a separate naive-`fib` run showed
an import-time table beats the closed-form formula v1.4 used.

v1.5 made `count_primes()` 202x and `fib()` 1.6x faster again than v1.4, both by building a table once at import
(F(0)..F(999), and a 4 MB prime-count table up to 2^20, built in about 6.5 ms). `fib(27)` now costs 84 ns, 1.4x an
empty Python call. Inputs past the tables fall back to fast doubling and an odd-only sieve.

Five of ten pass 1000x, from 1,616x to 4,345,494x. The other eight functions are unchanged from v1.4. Measured
floors: `dedupe()` runs at `dict.fromkeys` speed (1.0x), `matmul()` 1.9x and `moving_average()` 1.8x above the cost
of moving data into numpy and back, `two_sum()` 2.1x above building a set of the input. Routes tried without a gain:
numpy `unique` for `word_freq()` (4x slower), numpy-sorted keys for `anagram_groups()` (10% faster, not worth the
guards), a dict scan for `two_sum()` (2.4x slower). `flatten()`'s list concatenation alone takes 2/3 of its time.
Every output is checked against the original code.

Timing changed in v1.5: `microbench.py` loops each call with `timeit` (best of 5, median of 3 runs), because
`bench.py`'s single timed call cannot resolve calls under a microsecond. v1.4 and v1.5 ran interleaved on one machine.
Ratios for unchanged functions moved against the v1.4 chart (`word_freq()` 1,541x → 2,227x) from the method alone.

Reproduce it: [`examples/speed`](examples/speed) (`python test_equiv.py`, `python microbench.py --ref`; `python chart.py` redraws the chart from `results/`).
`funcs.py` is the optimized code, `reference.py` the original.

## v1.6: the speed pattern, tested on three new functions

![Three new functions, v1.5 vs v1.6](assets/v1.6-ab.png)

The ten functions above show the pattern behind every big win: speedup tops out at
*baseline ÷ floor*, where the floor is the work any version must do (one call, reading the input,
building the output). `count_primes()` reaches millions because an import-time table makes its
floor a single call; `dedupe()`, `anagram_groups()` and `moving_average()` already sit 1.5-1.8x
above theirs. v1.6 writes that into the skill: measure the floor first, try routes in order of
ceiling (remove the work, complexity class, loops in C, data layout, tuning), stack the levers, and
never buy the ratio with tables sized to the benchmark. Every run now ends with a
`Verdict: HIT | MISSED | NOT MEASURED` line.

Tested on three functions neither version had seen: two fresh agents per version, one frozen judge
(3 runs each, correctness on edge inputs at small and large n). Averaged per version, v1.6 is ahead
on all three (73x vs 59x, 196x vs 145x, 8,973x vs 8,604x), but the fastest single agent was a v1.5
one, and the spread between agents is larger than the gap between versions: n=2 per version does
not prove v1.6 writes faster code. One v1.5 agent shipped a bug (wrong exception on unhashable
items at large n). v1.6 runs took longer (396 s and 235 s vs 87 s and 245 s).
`count_inversions()` and `window_distinct()` cannot reach 1000x here: their ceilings are about
690x and 640x. Judge, data and chart: [`examples/ab-v1.6`](examples/ab-v1.6).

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
