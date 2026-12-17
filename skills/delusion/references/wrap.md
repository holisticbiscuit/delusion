# Wrap mode: make another skill delusional

Read this when the argument names another skill first (`/delusion /prototype ...`, `/delusion prototype ...`), or
when another installed skill fits the work. That skill is the host. The host keeps its own process; delusion moves
its goals, owns its finish line and keeps the best of what it makes.

Find the host: match the name exactly against the installed skills. Two match (e.g. `prototype` and
`mattpocock-skills:prototype`)? Ask one question. None matches? Say so and run plain delusion.

## 1. Read the host's contract

Read the host's SKILL.md (and the references it says to read first). Cache: `$DELUSION_HOME/hosts/<host>.md` holds
the knobs from the last wrap with the host's version and a hash of its SKILL.md; same hash, reuse them; different
(the host was updated), read it again and note `host changed` in the Host line. List its knobs:

- counts: how many variants, drafts, options, tests, rounds it makes;
- its quality bar: what it calls good enough;
- its checks: what it runs before it calls the work done, and what it lets you skip;
- its stop: the line that says it is done;
- its output: what it hands over and how many (3 variants, one page, one report).

Not knobs, never changed: the host's hard rules, the questions it asks the user, its safety steps, and an output
format its callers or the user rely on. §5 of SKILL.md wins over every knob.

Print the knobs in the target block, before and after, on one line:
`Host:      prototype 1.2: variants 3 -> 9 explored, 3 delivered; done "runs" -> web_check 0 + rubric 6/6 + beats reference`

## 2. Inflate the knobs

Apply SKILL.md §2 to each knob, one at a time:

- counts it explores (drafts, variants built, test cases): x3, inside the budget (each extra round must fit);
- the count it delivers: unchanged (§6 below);
- "looks right", "works", "runs": a checker plus a rubric the reference fails (SKILL.md §3);
- "pick the best": beats the plain best effort and the reference in blind judging, both orders.

## 3. Inject the checker

Before the host's first step, build the checker the host lacks (the lens's shipped checker, a rubric, a test) and
run it on the original and the references. The host's own "done" step must now run it too. Never change it after the
baseline.

## 4. Hand the host an inflated brief

The host gets, in this order: the user's words verbatim; the reading (§1 of SKILL.md); the target; the reference to
beat and its scores; the guard limits; the taste lines from `wins.py show --lens <lens> --host <host>`. This replaces
the user's thin prompt as the host's input. The host's questions to the user still go to the user.

## 5. Run the host 2-4 times in parallel

2-4 subagents, each runs the host with the same brief and checker but a different thesis: minimal, maximal, the
inverted draft (it breaks a rule the task takes for granted), the log's past winner for this host. Each subagent
returns the host's output plus its checker numbers. One subagent only (no Agent tool)? Run the host passes in turn.
Speed work keeps the route race (`references/race.md`); the host's passes become routes in it.

## 6. Gate the host's stop, graft, keep the host's count

The host may not call the work done until SKILL.md §6 is met. Each time it tries to stop below the target, that is
one critique round (`judge.py critic`), fed back into the host's own fix step.

Then:

1. Rank every output: checker first, then `judge.py pair` (both orders) on the axes the checker cannot measure.
2. Keep N, where N is what the host delivers (3 variants for prototype, 1 page for a page skill). The N come from
   different theses where the scores allow, so the user still gets a real choice.
3. Graft: take the best part of each discarded output and graft it onto each kept one where it fits. A graft stays
   only if the checker or the judges show a gain on that output (ablate it, `proof.md` step 7).
4. Hand over N, ranked, with the one you recommend and why, in the host's own output form.

## 7. Log the host

`wins.py add ... --host <host>` with what won and what lost. The next wrap of the same host starts from
`wins.py show --host <host>`: the brief that worked, the thesis that won.

## Limits

- Budget: wrapping costs extra host passes. Standard: 30 min; max: as the user says. Print the expected time first.
- Subagents: 2-4, never a large workflow unasked.
- The report gets a Host row: each knob before and after, and the host's own stop against delusion's stop.
