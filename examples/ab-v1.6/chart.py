"""README-style chart for the v1.5 vs v1.6 A/B (summary.json from judge.py runs). Usage: python chart.py ../../assets/v1.6-ab.png"""
import json, math, sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
d = json.load(open("summary.json"))
gm = lambda xs: math.exp(sum(map(math.log, xs)) / len(xs))  # geometric mean of the 2 agents per version
names = sorted(d, key=lambda k: gm([d[k]["b1"]["x"], d[k]["b2"]["x"]]))
old = [gm([d[k]["a1"]["x"], d[k]["a2"]["x"]]) for k in names]
new = [gm([d[k]["b1"]["x"], d[k]["b2"]["x"]]) for k in names]

BG, INK, GREY = "#f4f4f2", "#111111", "#c8c8c4"
plt.rcParams.update({"font.family": "Bahnschrift", "text.color": INK})
fig, ax = plt.subplots(figsize=(12.8, 5.2), dpi=100, facecolor=BG)
ax.set_facecolor(BG)
fig.subplots_adjust(left=0.26, right=0.97, top=0.66, bottom=0.18)
y = range(len(names))
ax.barh(y, old, height=0.7, color=GREY, label="v1.5 (2 agents)")
ax.barh(y, new, height=0.38, color=INK, label="v1.6 (2 agents)")
ax.set_xscale("log"); ax.minorticks_off()
ax.set_yticks(list(y), [n + "()" for n in names], fontfamily="Consolas", fontsize=15)
ax.tick_params(axis="y", length=0, pad=6)
ax.tick_params(axis="x", colors="#777", labelsize=11, length=0)
ax.set_xticks([10 ** i for i in range(6)], [f"{10 ** i:,}x" for i in range(6)])
ax.grid(axis="x", color="#e2e2de"); ax.set_axisbelow(True)
for s in ax.spines.values(): s.set_visible(False)
ax.axvline(1000, color=INK, ls=(0, (3, 3)), lw=2)
ax.text(1080, len(names) - 0.4, "target 1000x", fontsize=11, va="bottom")
ax.set_xlim(1, 3e6)
for i, (a, b) in enumerate(zip(new, old)):
    ax.text(max(a, b) * 1.25, i, f"{a:,.0f}x", va="center", fontsize=16,
            bbox=dict(boxstyle="square,pad=0.1", fc=BG, ec="none"))
    ax.annotate(f"v1.5: {b:,.0f}x", (max(a, b) * 1.25, i), xytext=(9.5 * len(f"{a:,.0f}x") + 8, 0),
                textcoords="offset points", va="center", fontsize=11, color="#666")
ax.legend(loc="lower right", frameon=False, fontsize=11)
fig.text(0.048, 0.84, "Three new functions, v1.5 vs v1.6", fontsize=40, weight="bold")
fig.text(0.048, 0.75, "/delusion v1.5 → v1.6 · speedup vs the original slow code", fontsize=15, fontfamily="Consolas")
fig.text(0.048, 0.04, "Held-out task. Geometric mean of 2 agents per version; each agent's time is the median of 3 runs of one frozen judge.\n"
         "Speedup = pooled original time / new time. n=2 per version: the spread between agents is larger than the gap between versions.",
         fontsize=11, color="#666")
fig.savefig(sys.argv[1], facecolor=BG)
for k, a, b in zip(names, new, old): print(f"{k:18s} v1.6 {a:9,.0f}x  v1.5 {b:9,.0f}x")
