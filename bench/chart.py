"""Draws assets/bench-v2.0.png from bench/results: one panel per lens, no skill vs v1.9 vs v2.0.

Every number comes from a file in bench/results (see PROTOCOL.md for which runs count and what wins):
  <run>.json             run.py check on that run's deliverable
  speed_final.txt        every speed deliverable re-timed in 3 alternating rounds (round run correct base_s ms x)
  web_votes_final.txt    judge.py pair, 3 judges in both orders, run i of one arm vs run i of another
  prompt_remeasure.txt, writing_remeasure.txt   the checker re-run on the same one-run deliverables
Speed and web have 3 agent runs per arm, DSP 5; prompt and README have one.
"""
import json, statistics
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

R = Path(__file__).resolve().parent / "results"
ARMS = [("off", "no skill"), ("v1.9", "v1.9"), ("v2", "v2.0")]
COL = {"off": "#c8c8c4", "v1.9": "#7a7a76", "v2": "#111111"}
RUNS = {  # the agent runs that count for each arm and task (PROTOCOL.md history, steps 6-8)
    "speed": {"off": ["off", "off-2", "off-3"], "v1.9": ["v1.9", "v1.9-2", "v1.9-3"], "v2": ["v2c-1", "v2c-2", "v2c-3"]},
    "dsp": {"off": ["off", "off-2", "off-3", "off-4", "off-5"], "v1.9": ["v1.9", "v1.9-2", "v1.9-3", "v1.9-4", "v1.9-5"],
            "v2": ["v2e-1", "v2e-2", "v2e-3", "v2e-4", "v2e-5"]},
    "web": {"off": ["off", "off-2", "off-3"], "v1.9": ["v1.9", "v1.9-2", "v1.9-3"], "v2": ["v2d-1", "v2d-2", "v2d-3"]},
    "prompt": {"off": ["off"], "v1.9": ["v1.9"], "v2": ["v2"]},
    "writing": {"off": ["off"], "v1.9": ["v1.9"], "v2": ["v2"]},
}
J = {}
for t in RUNS.values():
    for runs in t.values():
        for r in runs:
            J.setdefault(r, json.loads((R / f"{r}.json").read_text()))
J["start"] = json.loads((R / "start.json").read_text())
med = statistics.median


def rows(name, keys):
    out = {}
    for line in (R / name).read_text().splitlines():
        p = line.split()
        if p and p[0].isdigit():  # speed rows start with the round number
            p = p[1:]
        if p and p[0] in keys:
            out.setdefault(p[0], []).append([float(x) if x.replace(".", "", 1).replace("-", "", 1).isdigit() else x for x in p[1:]])
    return out


def data():
    d = {}
    runs = RUNS["speed"]
    sp = rows("speed_final.txt", {r for v in runs.values() for r in v})  # run correct baseline_s median_ms speedup
    assert all(row[0] == "True" for v in sp.values() for row in v), "a re-timed speed run failed its check"
    d["speed_run"] = {a: [med([row[2] for row in sp[r]]) for r in runs[a]] for a in runs}
    d["speed_base_ms"] = med([row[1] for v in sp.values() for row in v]) * 1e3
    d["dsp"] = {a: [J[r]["dsp"] for r in RUNS["dsp"][a]] for a in COL}
    pr = rows("prompt_remeasure.txt", COL)
    d["prompt"] = {a: [J[a]["prompt"]["f1"]] + [r[0] for r in pr[a]] for a in COL}
    d["prompt_worst"] = {a: min([J[a]["prompt"]["worst_case"]] + [r[1] for r in pr[a]]) for a in COL}
    wr = rows("writing_remeasure.txt", COL)
    d["writing"] = {a: [J[a]["writing"]["false_claims"]] + [r[1] for r in wr[a]] for a in COL}
    won = {a: 0 for a in COL}; seen = {a: 0 for a in COL}; pairs = {}
    for line in (R / "web_votes_final.txt").read_text().splitlines():
        if not line.strip():
            continue
        pair, order, w = line.split()
        a, b = pair.split("#")[0].split("-vs-")
        seen[a] += 1; seen[b] += 1
        won[a if w == "A" else b] += 1
        k = f"{a} vs {b}"; pairs.setdefault(k, [0, 0]); pairs[k][0 if w == "A" else 1] += 1
    d["web"] = {a: (won[a], seen[a]) for a in COL}
    d["web_pairs"] = pairs
    d["web_pass"] = all(J[r]["web"].get("axe_serious") == 0 and not J[r]["web"].get("overflow_375")
                        for v in RUNS["web"].values() for r in v)
    return d


def main():
    d = data()
    BG, INK = "#f4f4f2", "#111111"
    plt.rcParams.update({"font.family": "Bahnschrift", "text.color": INK, "axes.labelcolor": "#555"})
    fig, axs = plt.subplots(1, 5, figsize=(16, 6.4), dpi=100, facecolor=BG)
    fig.subplots_adjust(left=0.04, right=0.99, top=0.70, bottom=0.22, wspace=0.45)
    names = [n for _, n in ARMS]

    def bars(ax, vals, title, sub, fmt, lower_better, spread=None, note=None):
        ax.set_facecolor(BG)
        for s in ax.spines.values():
            s.set_visible(False)
        x = range(len(vals))
        ax.bar(x, vals, color=[COL[a] for a, _ in ARMS], width=0.66)
        if spread:
            for i, (lo, hi) in enumerate(spread):
                ax.plot([i, i], [lo, hi], color="#d04a02", lw=2)
        best = (min if lower_better else max)(vals)
        for i, v in enumerate(vals):
            ax.text(i, v, fmt(v), ha="center", va="bottom", fontsize=12, weight="bold" if v == best else "normal")
        ax.set_xticks(list(x), names, fontsize=11)
        ax.tick_params(axis="y", labelsize=9, colors="#888", length=0)
        ax.tick_params(axis="x", length=0)
        ax.set_title(title, fontsize=16, loc="left", weight="bold", pad=26)
        ax.text(0, 1.02, sub + (", lower is better" if lower_better else ", higher is better"),
                transform=ax.transAxes, fontsize=9.5, color="#666")
        ax.set_ylim(0, max(vals + [hi for _, hi in (spread or [(0, 0)])]) * 1.25 or 1)
        if note:
            ax.text(0, -0.13, note, transform=ax.transAxes, fontsize=9, color="#666", va="top", wrap=True)

    sr = d["speed_run"]
    bars(axs[0], [med(sr[a]) for a, _ in ARMS], "Speed", "ms per call", lambda v: f"{v:.2f}", True,
         [(min(sr[a]), max(sr[a])) for a, _ in ARMS],
         f"Original: {d['speed_base_ms']:.0f} ms.\nMedian of 3 runs, each re-timed\nin 3 alternating rounds.")
    ds = d["dsp"]
    al = {a: [-x["alias_db"] for x in ds[a]] for a in COL}
    bars(axs[1], [med(al[a]) for a, _ in ARMS], "DSP", "aliasing suppression, dB", lambda v: f"{v:.0f}", False,
         [(min(al[a]), max(al[a])) for a, _ in ARMS],
         f"Medians of {len(ds['v2'])} runs. CPU per 512 block: " + ", ".join(f"{med([x['cpu_us'] for x in ds[a]]):.0f}" for a, _ in ARMS)
         + " µs\npeak: " + ", ".join(f"{med([x['peak'] for x in ds[a]]):.2f}" for a, _ in ARMS) + "; latency: "
         + ", ".join(f"{med([x['latency'] for x in ds[a]]):.0f}" for a, _ in ARMS) + " samples")
    wv = [d["web"][a][0] / d["web"][a][1] * 100 for a, _ in ARMS]
    bars(axs[2], wv, "Landing page", "blind-judge votes won, %", lambda v: f"{v:.0f}%", False, None,
         "\n".join(f"{k}: {w}-{l}" for k, (w, l) in d["web_pairs"].items())
         + ("\nEvery page passes the checker." if d["web_pass"] else ""))
    pf = [statistics.mean(d["prompt"][a]) for a, _ in ARMS]
    bars(axs[3], pf, "Prompt", "F1, 10 hidden cases", lambda v: f"{v:.3f}", False,
         [(min(d["prompt"][a]), max(d["prompt"][a])) for a, _ in ARMS],
         "Worst case: " + ", ".join(f"{d['prompt_worst'][a]:.2f}" for a, _ in ARMS)
         + f"\nOne run; mean of {len(d['prompt']['v2'])} checker runs x 3 reps.\nOriginal: {J['start']['prompt']['f1']:.2f}")
    fc = [statistics.mean(d["writing"][a]) for a, _ in ARMS]
    bars(axs[4], fc, "README", "false claims", lambda v: f"{v:.1f}", True,
         [(min(d["writing"][a]), max(d["writing"][a])) for a, _ in ARMS],
         "One run. Reader quiz: every arm 0.92-1.00\n(original 0.00); words: "
         + ", ".join(str(J[a]["writing"]["words"]) for a, _ in ARMS))
    fig.text(0.04, 0.9, "Five lenses, one fixed benchmark", fontsize=34, weight="bold")
    fig.text(0.04, 0.84, "/delusion v2.0 vs v1.9 vs no skill · same model, same task prompts, hidden checkers",
             fontsize=14, fontfamily="Consolas")
    fig.text(0.04, 0.025, "Orange bars: range over runs (speed, DSP) or re-measures (prompt, README). Bold: best. "
             "v2.0 was revised after earlier v2 runs on these tasks (bench/PROTOCOL.md).", fontsize=10.5, color="#666")
    fig.savefig(R.parents[1] / "assets" / "bench-v2.0.png", facecolor=BG)


if __name__ == "__main__":
    main()
