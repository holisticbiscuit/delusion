![/delusion](assets/cover.png)

Ask for 100x. Land 50x. A Claude Code skill that inflates your prompt into an
absurd, measurable target so Claude stops at the goal, not at "good enough",
and then reports honestly what it actually achieved.

## Install

Plugin:

```
/plugin marketplace add holisticbiscuit/delusion
/plugin install delusion@delusion
```

Manual: copy `skills/delusion/` into `~/.claude/skills/`.

## Use

```
/delusion make parse_log() 10x faster
```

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

It also kicks in when you say things like "go big", "100x" or "max effort".
Every run ends with a target vs achieved table. Missing the target is fine;
faked numbers are not.

## License

MIT
