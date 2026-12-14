![/delusion](assets/cover.png)

<h3 align="center">Ask for 10x. Land 100x.</h3>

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
| A number | Ten times the number | 10x faster → 100x faster |
| A percentage | A tenth of the remaining gap | 99% accuracy → 99.9% |
| Quality | Reference-grade | "clean this up" → code people would cite as the example |
| Scope | Complete, every edge case | "add login" → login, logout, reset, lockout, errors, tests |
| Already absurd | Same number, stricter proof | 1000x → 1000x, benchmarked on realistic input |

Before any work, you see the target:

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

When it's done, you get the scoreboard:

| | |
|---|---|
| Target | 100x faster on the 50 MB sample |
| Achieved | the measured number, or "not measured" |
| Measured by | the exact command or benchmark |
| Gap + next | what blocked the rest, and what to try next |

And a three-line summary against what you actually asked for:

```
Your goal:  10x faster
Achieved:   140x faster
Difference: 14x past your goal
```

## One prompt, ten functions

![One prompt, nine functions](assets/results.png)

Ten deliberately slow Python functions, one prompt: *"i want it to be as fast as possible"*.
`/delusion` set the bar at 100x per function. Nine cleared it, from 101x to 29,394x,
with every output checked against the original code.

The tenth, `flatten()`, reached 6x. The skill measured why: just reading the type of each
of its 59,049 elements costs more than the whole 100x budget, so CPython tops out near 27x.
It reported that instead of hiding it.

Reproduce it: [`examples/speed`](examples/speed) (`python bench.py`, `python test_equiv.py`).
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
