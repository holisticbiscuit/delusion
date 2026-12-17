# Lenses: what "best" means per domain

Read every lens the task touches. Each lists: axes (each gets a checker before any change, and each is a guard axis
in the report), the shipped checker, how to find the gap, the red-team attack list, real conditions, reference,
reframes. No lens fits: write one in this shape (3+ axes, each with a tool or test) and save it to
`$DELUSION_HOME/lenses/<name>.md` so the next run has it. Judge, critic and red-team briefs: `references/proof.md`.

Every lens also carries the size axis: `python scripts/kit.py size <files>` (lines, words, bytes; Python: branches,
depth). A win that doubles size for under 10% gain on the main axis loses.

## Speed (any language)

- Axes: median time on the fixed input (race.py), peak memory, import or startup time, output equality on edge,
  random and mutated inputs.
- Checker: `scripts/race.py` (`--cmd` for other languages). Details: `references/race.md`.
- Find the gap: profile first (`python -m cProfile -s cumtime`, `py-spy`, `perf`); attack the top 1-2 lines.
- Attack: empty, one item, duplicates, boundary values (distance exactly r), huge ints, NaN, int vs float, subclasses.
- Real conditions: the realistic input size and shape, cold start, the caller's real call pattern.
- Reference: the floor, and the fastest known library or algorithm for the job.
- Reframes: the call is not needed; the answer fits a table; the caller can batch.

## Website or web app

- Axes: axe critical+serious violations, contrast failures, no horizontal scroll at 375 px, main action above the
  fold at 375 and 1280 px, keyboard reaches the main action, 0 failed or external requests, every fact kept, bytes.
- Checker: `node checkers/web_check.mjs index.html --cta "<main action>" --facts facts.txt --shots shots/` (needs
  `npm i playwright axe-core` where it runs; Edge or Chrome is enough, no browser download). Lighthouse when present.
- Find the gap: the checker's failing rules first, then what blind judges name as the biggest weakness.
- Attack: 320 px width, 200% zoom, keyboard only, prefers-reduced-motion, dark mode, long words, slow network.
- Look at every screenshot yourself before judging: anything clipped at an edge, overlapping or cut off is a bug.
  No placeholder visuals (grey skeleton bars, empty mock windows, lorem): they read as unfinished. Draw something
  on-theme from the facts (a CSS or SVG illustration) or show nothing.
- Real conditions: a real phone or emulated device in a second browser engine; click the main flow end to end.
- Reference: 2-3 of the best sites in the category; run the same checker on them.
- Reframes: one page instead of many; the main action first and alone; less copy; no JavaScript.
- Guard: every fact, link, price and claim of the original stays; no invented claims.

## Skill, prompt or agent instructions

- Axes: pass rate on held-out cases, several runs each (mean AND worst case), format validity, trigger accuracy
  (should-fire and should-not-fire prompts, for skills), length in words.
- Checker: prompts: `python scripts/promptlab.py prompt.txt cases.json --scorer scorer.py --reps 3` (write 8-12
  cases with a dev/test split before editing: hard ones, adversarial ones, an empty one; tune on dev, run test once
  at the end). Skills: fresh agents run 5-10 tasks with the skill, without it and with the previous version.
- Find the gap: read the failing cases' outputs; group failures by cause; fix the biggest group first.
- Attack: inputs the prompt never mentions, conflicting instructions in the input, prompt injection, empty input,
  very long input, another language.
- Real conditions: the model, temperature and settings production uses, not a stronger model.
- Reference: the best prompt or skill for the same job (the repo, installed plugins, public collections).
- Reframes: one worked example instead of rules; split into two calls; move rules into a script or schema.
- Guard: change one thing per round; triggers that worked before still fire; length does not grow without a gain.

## DSP and audio

- Axes: CPU per block (64, 512, 4096) and its worst case, aliasing, THD+N, small-signal response, block-size
  invariance, NaN/Inf recovery, denormal stall, peak, null against a reference where correctness is defined.
- Checker: `python checkers/dsp_check.py module.py:Class --kw drive=10 [--ref ref.py:Class]` (numpy; wrap C++ or a
  plugin in a class that renders offline). Add axes the task owns (latency, zipper noise on automation, stereo).
- Find the gap: time each stage; plot the spectrum of the worst test signal; the largest alias or noise term first.
- Attack: silence, DC, full-scale square, sweep to Nyquist, denormal tails, NaN and Inf, block sizes 1, 3 and 4096,
  every supported sample rate, parameter jumps at block edges, parameter automation every sample.
- Real conditions: inside the host at the real block size (pluginval, a DAW at 64 and 1024 samples, 44.1 to 192 kHz);
  no allocation, lock or system call on the audio thread; check the hot loop's assembly when the gain is vectorising.
- Reference: the best known implementation or paper (oversampling, ADAA, a roofline floor for speed). Check the
  project's own knowledge base (DSP wiki, vault) first.
- No default structure: every design choice is a route to race against this task's own requirements, never a
  habit. Write the requirements first (latency budget, CPU per block, phase, aliasing, peak, sample rates, what the
  use case needs), then race structurally different candidates on all of them: e.g. ADAA of order 1 or 2,
  oversampling factor 2/4/8, minimum-phase IIR vs linear-phase FIR vs polyphase halfband filters, tables vs
  closed form. Latency, CPU and overshoot above full scale are axes like any other. The winner is the candidate on
  the frontier that best fits the stated use case; name the runner-up and when it would win instead.
- Reframes: recompute only on parameter change; skip silent blocks; lower rate or frequency domain; table plus
  interpolation; a different filter structure.
- Speed and quality trade: report the frontier (`kit.py pareto`), e.g. "2.1x at -140 dB, 3.4x at -110 dB".

## Code (features, refactors, libraries)

- Axes: tests pass (count), new tests for every changed behaviour, lint and type errors, lines and public surface
  touched, `kit.py size` branches and depth.
- Find the gap: the failing or missing test; the slowest or most-changed module.
- Attack: wrong types, empty and huge inputs, concurrency, partial failure, the caller's oldest supported version.
- Real conditions: run the program or the API the way its callers do.
- Reference: how the best-known library in the ecosystem solves it.
- Reframes: delete instead of add; use what the codebase or standard library already has.

## Writing, docs, README

- Axes: a fresh reader answers 6-10 questions the text must answer (written before editing); false claims against
  the source; time to the first useful fact; length.
- Checker: `python checkers/reader_quiz.py README.md questions.json --source tool.py` (reader: Haiku, 3 runs;
  fact check: Sonnet, 2 runs).
- Find the gap: the questions the reader missed, and the claims the fact check flagged.
- Attack: a reader in a hurry (first 5 lines only), a reader on another OS, a copy-paste of every command.
- Real conditions: a fresh agent follows the doc (install, run, use) and reports where it got stuck.
- Reference: the best docs of a comparable project.
- Reframes: one example first; a table instead of prose; cut half.

## Visual design (UI, slides, images)

- Axes: contrast and type scale, alignment on a grid, one focal point per screen, readable at the smallest target
  size; the lens of the medium (website, slides) where one exists.
- Find the gap: what a fresh judge describes in 5 seconds versus what it should say.
- Attack: the smallest size, greyscale, projected, colour-blind simulation.
- Real conditions: render it at real sizes on the real medium.
- Taste decides the last step: show the top 2 and record the pick (`scripts/wins.py taste`).

## Ideas, plans and advice (talk only)

- Axes, each scored per idea on a pass/fail rubric written before any draft: concrete (says what changes, where),
  testable (names how to prove it helped), new (not already in the project or its docs: grep before you claim it),
  fits the stated rules (the user's and the project's); plus coverage (every part of the ask has ideas; write the
  parts down first) and the count asked.
- Checker: the rubric per idea, `kit.py similar` against the plain best effort list (near-copies are not new), and
  `judge.py pair` final vs the plain best effort list, both orders.
- Find the gap: the rubric's failing items; the part of the ask with the fewest ideas.
- Attack: an idea the project already does, vague verbs ("improve", "enhance"), ideas that conflict with a stated
  rule or with each other, ideas nobody could test.
- Each idea also gets a cost (S, M, L) and an order (what must come first). End the list numbered and grouped by
  part of the ask, with "reply with the numbers you want".
- Earlier rounds on the same project: `kit.py similar <list> --archive $DELUSION_HOME/ideas` flags repeats; after
  the user picks, `kit.py archive <list>` keeps it for the next round.
- Real conditions: the user picks; the share of ideas accepted as written is the field number. Log it per kind:
  `wins.py accepted --lens ideas --task "<t>" --kinds "bug:3/4,feature:5/20"`; `wins.py kinds` shows which kinds land.
- Reference: the best list, plan or advice that exists for the same question (the repo's issues, a public roadmap).
- Reframes: fewer ideas, each built out; a plan with order and cost instead of a list; one prototype instead of talk.
