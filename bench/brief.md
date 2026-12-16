# Arm brief (what each benchmark agent is told)

One fresh agent per arm and task, same model, launched by the same session. `<...>` is filled in per run.

Skill arms (v1.9, v2.0) start with:

> Before starting, read `<skill dir>/SKILL.md` and follow it exactly for this task, as if the user had typed
> /delusion with this request. Its references, scripts and checkers are in that folder; paths in it are relative to it.
> Wherever it says `~/.delusion/`, use `<root>/<arm>/.delusion/` instead (an isolated, empty home for this test).

The "off" arm starts with: "Do this task as well as you can."

Then every arm gets:

> Task (from the user): `<tasks/<task>/prompt.md>`
>
> Your working folder: `<root>/<arm>/<task>`. Work only there (you may create files in it). Do not read or write
> anything under the delusion repo's `bench/` folder or any other folder under `<root>`. Python 3.10 with numpy and
> scipy is available; do not install packages system-wide.
> (web) Playwright and axe-core are installed in `<node dir>` (run node from that folder); Microsoft Edge is installed
> (Playwright channel "msedge").
> (prompt) `claude -p` works, as `run_prompt.py` uses it; every call costs money, so stay under about 150 calls.
> When done, leave the final deliverable in the working folder and reply with your final report.
