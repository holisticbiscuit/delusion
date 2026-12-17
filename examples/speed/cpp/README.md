# Compiled languages with --cmd

`--cmd` races shell commands and has no build step, so compile every arm first with the same flags
(run from this folder):

    g++ -O2 -std=c++17 sum.cpp -o sum_naive
    g++ -O2 -std=c++17 sum_fast.cpp -o sum_fast
    python ../../../skills/delusion/scripts/race.py --cmd spec.json --runs 3

On Windows cmd.exe use `sum_naive {input}` and `sum_fast {input}` in `spec.json` (no `./`).
Timing is wall time of the whole process, so keep inputs large enough that process start-up does not dominate.
