# Lenses: what "best" means per domain

Read the lens for the task, then the briefs at the end. Each lens lists axes (every one gets a checker before any
change), the real-use test, reframes to try and drafts' theses that tend to win. All axes are also guard axes: the
report shows each one before and after. No lens fits: write one in the same shape, 3+ axes, each with a tool or test.

## Speed (any language)

- Axes: median time on the fixed input (race.py), peak memory, import or startup time, output equality on edge,
  random and mutated inputs.
- Real use: the realistic input size and shape, not only the benchmark case.
- Reference: the floor (`references/race.md`), and the fastest known library or algorithm for the job.
- Reframes: the call is not needed; the answer fits a table; the caller can batch.

## Website or web app

- Axes: Lighthouse performance and accessibility (or the same checks by hand: LCP, CLS, total bytes), axe or
  equivalent accessibility errors, text contrast, no horizontal scroll at 375 px, keyboard reach of every control,
  0 failed requests, main action visible above the fold at 375 and 1280 px.
- Real use: render at phone and desktop sizes (Playwright or the host's browser), click through the main flow,
  tab through it, screenshot each step.
- Reference: 2-3 of the best sites in the same category; run the same checker on them.
- Reframes: one page instead of many; the main action first and alone; less copy; no JavaScript.
- Guard: every fact, link, price and claim of the original stays; no invented claims.

## Skill, prompt or agent instructions

- Axes: pass rate on 5-10 held-out tasks run by fresh agents with the skill, the same tasks without it and with
  the previous version; trigger accuracy (should-fire and should-not-fire prompts); length in words; steps agents
  actually followed (read their logs).
- Real use: fresh subagents run the tasks; read every transcript, not only the scores.
- Reference: the best skill for the same job (the repo, installed plugins, public skill collections).
- Reframes: split it in two; replace steps with one worked example; move rules into a script the agent runs.
- Guard: triggers that worked before still fire; length does not grow without a pass-rate gain.

## DSP and audio

- Axes: CPU per block at the target block size and sample rate (median and worst case), correctness at a stated
  level (bit-exact, N ULP, or a null test below a stated dBFS), and the quality axes the task touches: aliasing,
  THD+N, noise floor, frequency and phase response against a high-precision oversampled reference.
- Test signals: impulse, DC, silence, full-scale square, sine sweep to Nyquist, denormal tails, NaN and Inf,
  block sizes 1, 3, 64 and 4096, every supported sample rate, fast parameter automation. The same audio split into
  random block sizes must give the same output.
- Real use: inside the host or plugin at the real block size; no allocation, lock or system call on the audio
  thread; check the hot loop's assembly when the gain depends on vectorising.
- Reference: the best known implementation or paper; a roofline floor (operations and bytes per sample against
  the machine's throughput) for speed.
- Reframes: recompute only on parameter change; skip silent blocks; lower rate or frequency domain; table plus
  interpolation; a different filter structure.
- Report speed and quality together; when they trade, give the frontier ("2.1x at -140 dB, 3.4x at -110 dB").

## Code (features, refactors, libraries)

- Axes: tests pass (count), new tests for every changed behaviour, lint and type errors, lines and public surface
  touched, cyclomatic or nesting depth where it matters.
- Real use: run the program or the API the way its callers do.
- Reference: how the best-known library in the ecosystem solves it.
- Reframes: delete instead of add; use what the codebase or standard library already has.

## Writing, docs, README

- Axes: a fresh reader answers 3-5 questions the text must answer (score correct answers); time to the first
  useful fact; every claim backed by the repo; length.
- Real use: a fresh subagent follows the doc (install, run, use) and reports where it got stuck.
- Reference: the best docs of a comparable project.
- Reframes: one example first; a table instead of prose; cut half.

## Visual design (UI, slides, images)

- Axes: contrast and type scale, alignment on a grid, one focal point per screen, readable at the smallest target
  size; the lens of the medium (website, slides) where one exists.
- Real use: render it at real sizes; a fresh judge describes what it says in 5 seconds.
- Taste decides the last step: show the top 2.

## Briefs

Judge (3 fresh subagents, one call each): "Here are two versions, A and B, of <thing> for <user's goal>. Order is
random and does not tell you which is new. Use <checker output, screenshots, transcripts>. Which is better for the
goal, and the single biggest reason? Answer A or B, then one line." Run every pair; majority wins. Judge the final
against the original and against the reference the same way.

Critic (fresh subagent): "Here is <thing> for <user's goal> and the best reference. Name the 3 biggest weaknesses,
worst first, each with where it is and why it costs the goal. No praise."

Real-use tester (fresh subagent): "Use <thing> to do <real task>. Report what you did, where you hesitated, what
failed, and the result." For skills: run the same task with and without the skill, in separate agents.
