"""Draws assets/results-v<newest>.png from microbench.py outputs.
Usage: python chart.py   (reads results/v<version>_run*.txt)
Always compares the first version with a speed example against the newest one found in results/.
Newest runs come from `microbench.py --ref` on this code, first-version runs from `microbench.py` on that
version's funcs.py, interleaved (new, old, new, ...) so machine drift hits both alike.
Speedup = median reference time / median per-call time, each median over the 3 separate runs."""
import re, statistics
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = Path(__file__).resolve().parent
vkey = lambda v: tuple(map(int, v.split(".")))
VERSIONS = sorted({re.match(r"v([\d.]+)_run", f.name)[1] for f in HERE.glob("results/v*_run*.txt")}, key=vkey)
OLD, NEW = VERSIONS[0], VERSIONS[-1]
SHOWN = "2.0"  # current release; its code for these ten is the newest results/ version (the speed path is unchanged since)
# shortcut: hand-kept note for the newest version, update it with each new results/ version
NOTE = {"1.6": "v1.6 code is the v1.5 code, re-timed: the v1.6 floor check on flatten() (1.14x its floor) found nothing to change.",
        "1.7": "v2.0 code for these ten = the v1.7 race.py tournament (adopted count_primes, lcs_len, anagram_groups, flatten). None reached 1.25x its floor."}.get(NEW, "")
new_files, old_files = sorted(HERE.glob(f"results/v{NEW}_run*.txt")), sorted(HERE.glob(f"results/v{OLD}_run*.txt"))
ROW = re.compile(r"^(\w+)\s+([\d.]+) us(?:\s+ref\s+([\d.]+) ms)?")


def medians(files):
    fast, ref = {}, {}
    for f in files:
        for m in map(ROW.match, open(f)):
            if m:
                fast.setdefault(m[1], []).append(float(m[2]) * 1e-6)
                if m[3]:
                    ref.setdefault(m[1], []).append(float(m[3]) * 1e-3)
    return {k: statistics.median(v) for k, v in fast.items()}, {k: statistics.median(v) for k, v in ref.items()}


new, ref = medians(new_files)
old, _ = medians(old_files)
names = sorted(ref, key=lambda k: ref[k] / new[k])
now = [ref[k] / new[k] for k in names]
before = [ref[k] / old[k] for k in names]

BG, INK, GREY = "#f4f4f2", "#111111", "#c8c8c4"
plt.rcParams.update({"font.family": "Bahnschrift", "text.color": INK})
fig, ax = plt.subplots(figsize=(12.8, 6.4), dpi=100, facecolor=BG)
ax.set_facecolor(BG)
fig.subplots_adjust(left=0.26, right=0.97, top=0.72, bottom=0.17)
y = range(len(names))
ax.barh(y, before, height=0.7, color=GREY, label=f"first (v{OLD})")
ax.barh(y, now, height=0.38, color=INK, label=f"now (v{SHOWN})")
ax.set_xscale("log")
ax.minorticks_off()
ax.set_yticks(list(y), [n + "()" for n in names], fontfamily="Consolas", fontsize=15)
ax.tick_params(axis="y", length=0, pad=6)
ax.tick_params(axis="x", colors="#777", labelsize=11, length=0)
ax.set_xticks([10 ** i for i in range(8)], [f"{10 ** i:,}x" for i in range(8)])
ax.grid(axis="x", color="#e2e2de")
ax.set_axisbelow(True)
for s in ax.spines.values():
    s.set_visible(False)
ax.axvline(1000, color=INK, ls=(0, (3, 3)), lw=2)
ax.text(1180, len(names) - 0.35, "target 1000x", fontsize=11, va="bottom",
        bbox=dict(boxstyle="square,pad=0.15", fc=BG, ec="none"))
ax.set_xlim(1, 2e9)  # room for labels past the 10,000,000x tick
for i, (a, b) in enumerate(zip(now, before)):
    ax.text(max(a, b) * 1.25, i, f"{a:,.0f}x", va="center", fontsize=16,
            bbox=dict(boxstyle="square,pad=0.1", fc=BG, ec="none"))  # readable where it crosses the target line
    if a / b >= 1.5:
        ax.annotate(f"{a / b:,.1f}x vs v{OLD}", (max(a, b) * 1.25, i), xytext=(9.5 * len(f"{a:,.0f}x") + 8, 0),
                    textcoords="offset points", va="center", fontsize=11, color="#666")
ax.legend(loc="lower right", frameon=False, fontsize=11)
fig.text(0.048, 0.86, "Ten functions, aimed at 1000x", fontsize=40, weight="bold")
fig.text(0.048, 0.79, f"/delusion v{OLD} → v{SHOWN} · speedup vs the original slow code", fontsize=15, fontfamily="Consolas")
past = sum(v >= 1000 for v in now)
fig.text(0.048, 0.04, f"Median of {len(new_files)} (v{SHOWN}) and {len(old_files)} (v{OLD}) separate runs, timeit per call, checked against the original code. {past} of {len(names)} past 1000x."
         + (f"\n{NOTE}" if NOTE else ""),
         fontsize=11, color="#666")
fig.savefig(HERE.parents[1] / "assets" / f"results-v{SHOWN}.png", facecolor=BG)  # versioned name: a new URL skips cached old charts
