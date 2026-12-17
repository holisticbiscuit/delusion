# Proof: judging, attacking and trusting a result

Read this before the draft tournament (every goal but pure speed) and before any HIT.

## Draft tournament: the steps

Every goal but pure speed. Fresh eyes (judges, red team, critic) come from `scripts/judge.py`: each call is a new
headless model context, so no subagents are needed. No `claude` CLI? Pass your host's CLI as `--runner`, or use
fresh subagents.

1. Reference: the 1-3 best existing examples (the repo, sibling projects, the
   web, known exemplars); run the checker on them. A stand-in you wrote is not
   a reference: report it as not measured.
   Always also: the plain best effort. Before any other draft, make what you
   would ship for this request without this skill, in one quick pass. The
   final must beat it in blind judging, not only the original: beating a
   weak original proves nothing.
2. Drafts: 3+, each from a different thesis (minimal, maximal, inverted,
   borrowed from another field, the log's winner). One is always the inverted
   draft: it breaks a rule the task takes for granted (it must be a page, one
   function, a modal, synchronous), and it is judged like the others.
   `kit.py similar` flags near-copies: replace one. Max tier: one draft from
   another model.
3. Use it for real, as the lens says.
4. Judge: the checker ranks drafts on every axis it measures. Axes it cannot
   measure (looks, tone, persuasion, sound): `judge.py pair`, 3 judges in both
   orders; a tie is not a win. Merge the best of the losers into the winner
   (wrap mode: into each of the host's N outputs, `references/wrap.md`).
5. Red team: `judge.py redteam` with the lens's attack list. Then the user
   persona: `judge.py user --persona "<the real audience, from the README or
   CLAUDE.md>"` uses the work as that person would and names where they got
   stuck, misread it or misused it. Fix each break or list it. All drafts tie
   at the top? Your cases are too easy: add harder ones.
6. Critique loop: `judge.py critic` names the 3 biggest weaknesses; fix, re-run
   the checker, judge the new version against the last.
7. Ablate: remove each change of the winner in turn (checker runs, no judges);
   drop those that move no axis beyond the noise; name the cause in one line.
8. Taste decides it (looks, sound, tone)? Show the top 2 and record the pick
   (`wins.py taste`).

## Blind judges

Fix what "better" means before any draft exists: the user's goal plus the lens axes, written down. The pair that
matters most is final vs the plain best effort (step 1 above): a final that only beats the original may be no better
than what you would have made without this skill. Then:

- 3 fresh judges per pair, each pair shown in both orders (A first, then B first): 6 calls per pair. `judge.py`
  stops after 4 when those already make a majority in both orders, and logs each judge's reason (pass the top one
  to `wins.py add --why`). `judge.py bias --votes votes.txt` warns when a runner keeps picking the version shown
  first. Taste lenses: `judge.py pair --human` puts the user in the judge's seat, blind, both orders.
- `python scripts/judge.py pair --goal ... --axes ... A B --evidence ...` does all of this in fresh headless
  calls and tallies the votes. By hand or with subagents: log each call as `<pair> <order> <winner>` and run
  `python scripts/kit.py judges votes.txt`. A version wins only
  with a majority in both orders. A tie is not a win; a split by order means the judges follow position, not quality.
- Calibrate once per run: one pair where one side is clearly worse (`kit.py degrade <file> --out worse.md`, or the
  original with its main flaw made worse). If
  the judges do not pick the better side, fix the brief before judging anything else.
- Give judges the checker output, screenshots or transcripts, never the drafts' theses or which one is new.
- Two model families: when another model's CLI is on PATH, pass it as `--runner2`; half the judges come from each.
  `judge.py` reports both verdicts and their agreement; if the families disagree, the pair is a tie (one family
  can prefer its own style).

Judge brief: "Here are two versions, A and B, of <thing> for <user's goal>. What counts: <axes>. Order is random and
says nothing about which is new. Evidence: <checker output, screenshots, transcripts>. Which better serves the goal?
Answer A or B, then the single biggest reason in one line."

## Measuring

Every lens, speed included. Measure right, once:
- Fix input, method and correctness check before the baseline; never change them after.
- Measure over the whole operating range the task names (sizes, levels,
  settings, frequencies); the main number is the worst point, not a typical one.
- Untested behaviour you change? Pin its output (value and type) first.
- Smoke-run on a tiny input; baseline over ~30 s: say so. Check big inputs
  against a fast reference, not the slow code.
- 3 separate invocations in one command; median and range. Hit only if the
  median hits. Every printed number comes from the code printing it.


## Drafts that differ

Each draft starts from a different thesis (minimal, maximal, inverted assumption, a pattern borrowed from another
field, the log's past winner). `python scripts/kit.py similar d1 d2 d3` flags near-copies (3-gram overlap 0.6+):
replace one. When the host can run another model (another provider's agent, a different model or temperature),
write at least one draft there: the same model in the same session converges on the same ideas.

## Red team

`python scripts/judge.py redteam --attacks "<lens attack list>" <file>` (or a fresh subagent) attacks the current leader with the lens's attack list and anything else it can think of:
"Here is <thing> and what it must do. Break it. Try <attack list>. For each break: the input, what happened, what
should have happened. No fixes, no praise." Every break gets fixed (and re-checked) or listed under Gap + next. Run
the same attacks on the original: breaks the original also had are worth naming as wins.

## Ablation: which change did it

The winner is usually several changes stacked. Remove each change in turn and re-run the checker (speed: as extra
candidates in one race.py run). A change that moves no axis beyond the noise goes. Report the cause in one line:
"80% of the gain: moving the inner loop into numpy". The final keeps the fewest changes that hold the result.

## Lucky winners

Racing 6 candidates or asking 3 judges picks a winner partly by luck. Before any HIT:

- re-measure the winner on fresh inputs (new seed, new cases, the test split) or with fresh judges;
- report the re-measured number, with `python scripts/kit.py ci <samples>` for timings and scores;
- the hit counts only if it holds on the re-measure.

## Trade-offs: the frontier

When axes trade (CPU vs quality, polish vs bytes, prompt length vs accuracy), keep every candidate no other beats on
all axes: `python scripts/kit.py pareto cands.json --min cpu --max snr`. Show the frontier as a small table, mark
the one you recommend for the user's goal, and never drop a candidate that was best on some axis without saying so.

## Bank each level

Each time a new best passes the checker, save it with its numbers: a commit on a working branch (only where the user
allows commits) or `python scripts/kit.py bank <label> "<numbers>" <files>`, which copies them to
`.delusion/checkpoints/<n>-<label>/` with `numbers.txt`. A run that stops, crashes or
runs out of time leaves the best measured version, not half-finished work.

## Real conditions

The lab is not the field. The lens names the field test (a plugin host, a phone, the production model, the real
workload). Run it, or put "not run" in the Real conditions row; never let a lab number stand for a field claim.

## Leave the tools behind

Save the checker, cases and benchmark in the project (`.delusion/checks/`, or as tests when the project has them)
and name the path in the report, so the next run, or CI, starts from them.
