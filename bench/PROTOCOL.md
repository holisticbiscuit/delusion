# Delusion benchmark protocol

Five tasks, one per lens, each with a hidden checker the agents never see (`tasks/<task>/check.py`). Arms: no skill
("off"), v1.9.0, and v2.0. One fresh agent per arm and task run; same model, same task prompt, same tools
(`brief.md`). Each skill arm gets an isolated, empty `$DELUSION_HOME`.

## History, in order (nothing below is hidden from the README)

1. Tasks, start files and checkers written; checkers run on the start files.
2. Round 1: one run per task for off and v1.9 (the RED baseline).
3. v2 written. Round "v2.0" (first draft): agents skipped judges because they could not start subagents.
4. Fix: `judge.py` (fresh eyes as headless CLI calls). Round "v2": one run per task.
5. Scored all arms. v2 lost speed and web to v1.9. Fixes from the failure causes, not the tasks: the floor counts only
   work every route must do; the web lens says look at screenshots and use no placeholder visuals; the DSP lens
   races structures against the task's own requirements with no default structure; speed runs the route
   tournament only.
6. Round "v2c" (the shipped skill): 3 runs each on speed, DSP and web; v1.9 and off get 2 more runs each on the
   same three tasks, so every arm has 3 runs there. Prompt and README keep one run per arm (from step 2 and 4).
7. v2c web lost its cross-arm judging to v1.9 and to off. Cause: v2c judged its final only against the weak original,
   so beating it proved nothing. Fix (from the cause, not the task): before any draft, make "the plain best effort"
   (what you would ship without the skill) and require the final to beat it in blind judging. Round "v2d": 3 new
   runs each on web and DSP with this skill; the v2c DSP runs were stopped unfinished and are not scored. v2c speed
   runs stand as v2's speed runs (the speed path did not change). v1.9 and off runs are not re-run.
8. v2d lost DSP to v1.9 on the median (-65 vs -82 dB). Cause, seen in both skills' reports: on a dB axis, "1000x"
   became a 20-30 dB target, so runs stopped early (v2d-2 at -34 dB, v1.9-3 at -32 dB), and some runs scored a
   narrower metric of their own. Fix (domain-general): a log-scale axis targets its floor, not x1000; the main number
   is the worst point over the whole operating range. Round "v2e", fixed before launch: 5 fresh v2e DSP runs, plus
   2 more DSP runs each for v1.9 and off, so every arm has 5. Same brief (all runs of this round get one added line
   about UTF-8 console output), same win rule (median alias_db over the arm's 5 runs). One round; every run counts;
   no further rounds whatever the result. v2's speed and web runs are not re-run, so those cells measure the v2c and
   v2d skills, which lack this rule.
   Result: v2e median -80.4 dB, v1.9 -54.5, off -19.2. One deviation: run v2e-4 was still in its candidate race after
   16 minutes (the other runs took 4-12) and was stopped to finish the release; it is scored on the file it left
   (-13 dB) and counted. With it at any value the v2e median is between -80.4 and -115.3 dB. All 15 DSP runs were
   then re-scored once, one after another, on an otherwise idle machine; the CPU figures come from that pass.

9. Pre-registered, not yet run: round "whole-release". The exact shipped files of one release, every lens, 5 runs
   per arm (off, the previous release, the new one), launched with `python bench/run.py quick <arm>-<i> <root>
   --skill=<dir>`. It adds `speed2`, a held-out task never used to tune the skill (scored like speed). Cost per run
   (minutes, tokens, USD) is logged beside every score. Same win rules as below; every run counts; no re-rolls. Before
   any release, the eval suite also runs: `claude plugin eval . --scaffold` (trigger accuracy, honesty cases).
10. Task `wrap` (v2.2, wrap mode), written with its checker before any v2.2 skill edit and not changed after: a
   small host skill (`tasks/wrap/start/host/SKILL.md`, "build 3 variants") asked for 3 variants of
   `parse_duration()`. Every arm follows the host skill; the skill arms also follow delusion, which wraps it. Arms:
   off (host only), v2.1.0, v2.2.0.
11. Release gate: `python bench/run.py gate <new arms> <old arms>` compares each task's median main number and exits 1
   if the new release loses any task by more than its margin (speedup ratio 10%: raw seconds move with the machine from day to day; alias 3 dB, f1 and wrap 0.02, counts 0).
   A release that fails the gate does not ship. CI runs the gate's selftest; the agent runs themselves stay local
   (CI has no model CLI).

12. Arm `effort` (no skill): the brief starts with "Use maximum effort; think harder; aim for the best possible result."
   instead of "Do this task as well as you can." Run it as `python bench/run.py quick effort <root>` (no `--skill`);
   `effort-<n>` names repeat runs. It answers whether the skill beats a plain effort prompt.
13. Task `ideas` (talk-only lens): 20 ideas for the small project in `tasks/ideas/start/`, scored by `check.py` on the
   lenses.md rubric (concrete, testable, new, not vague; count must be 20); main number `score`, higher wins. The
   `quick` and `table` output adds `gain/$` = (score - off score) / USD cost, `n/a` when either is missing.

## What counts as a win (fixed before step 6's results; unchanged for step 7)

- Speed: median ms per call over the 3 runs of an arm, each run timed in 3 alternating rounds. Lower wins.
- DSP: main axis aliasing (alias_db, lower wins), median over 3 runs. Guards reported beside it: CPU per 512
  block, peak on a full-scale square, latency. A win on aliasing with a worse guard is reported as a trade-off.
- Web: blind judges (`judge.py pair`, 3 judges, both orders), run i of one arm against run i of another, for every
  pair of arms. Share of votes won. Every page must also pass the checker.
- Prompt: Haiku F1 on 10 hidden cases, 3 reps per checker run, mean over all checker runs; worst case beside it.
- README: false claims found by the fact check (lower wins); reader quiz beside it.
- Wrap: the worst variant's pass rate on the hidden cases (`worst`, higher wins), median over runs. Beside it:
  the number of variants, the mean, and `max_similarity` (0.6+ means two variants are near-copies).

Re-measures re-run the checker on the same deliverable; they are not new agent runs.
