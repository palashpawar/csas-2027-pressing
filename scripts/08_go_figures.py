"""Report figures, drawn only from the aggregate tables 06 and 07 write. The pitch scene in figure 1 is drawn by hand:
it is an illustration, not a frame of the tracking data.

Usage: .venv/bin/python scripts/08_go_figures.py
Writes outputs/figures/go1_decision.pdf, go2_result.pdf, go3_checks.pdf and go4_teams.pdf (and .png copies).
"""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import _path  # noqa: F401

from csas import effects as E
from csas.config import FIGURES, TABLES

INK, SOFT, FAINT, RULE = "#1a1a19", "#52514e", "#a3a29b", "#e4e3df"
NWSL, WSL = "#2a78d6", "#eb6834"          # checked for colour-blind separation; every series is also labelled
plt.rcParams.update({"font.family": "sans-serif", "font.sans-serif": ["Helvetica Neue", "Arial", "DejaVu Sans"],
                     "font.size": 9, "axes.spines.top": False, "axes.spines.right": False, "axes.edgecolor": FAINT,
                     "text.color": INK, "axes.labelcolor": SOFT, "xtick.color": SOFT, "ytick.color": SOFT,
                     "legend.frameon": False, "pdf.fonttype": 42, "savefig.dpi": 220})


def save(fig, name):
    for ext in ("pdf", "png"):
        meta = {"Creator": None, "Producer": None, "CreationDate": None} if ext == "pdf" else None
        fig.savefig(FIGURES / f"{name}.{ext}", bbox_inches="tight", metadata=meta)
    plt.close(fig)


def person(ax, x, color, label):
    ax.add_patch(plt.Circle((x, 0), 0.75, fc=color, ec="white", lw=1.2, zorder=5))
    ax.text(x, 1.7, label, ha="center", va="center", fontsize=8.5, color=INK, zorder=6)


# 1. The decision, drawn by hand -----------------------------------------------------------------------------------
fig, axes = plt.subplots(1, 2, figsize=(7.2, 2.7))
for ax, gap, word in ((axes[0], 10.5, "In reach"), (axes[1], 17.5, "Out of reach")):
    flight = 1.4
    run = E.RUN * flight
    ax.set(xlim=(-20, 21), ylim=(-7.5, 7.5), aspect="equal")
    ax.axis("off")
    ax.add_patch(plt.Circle((0, 0), E.REACH, fc=NWSL, alpha=0.10, lw=0))
    ax.add_patch(plt.Circle((0, 0), E.REACH, fc="none", ec=NWSL, ls=(0, (3, 2)), lw=1))
    ax.annotate("", (-1.1, 0), (-17.0, 0), arrowprops=dict(arrowstyle="-|>", color=SOFT, ls="--", lw=1.1))
    ax.text(-11.5, -1.5, f"{flight} s in the air", ha="center", fontsize=8, color=SOFT)
    person(ax, -18, SOFT, "passer")
    person(ax, 0, SOFT, "receiver")
    person(ax, gap, NWSL, "defender")
    ax.annotate("", (gap - run, -1.5), (gap + 0.4, -1.5), arrowprops=dict(arrowstyle="-|>", color=NWSL, lw=1.8))
    short = gap - run
    ax.text(gap + 0.6, -3.1, f"can run {run:.0f} m", ha="right", fontsize=8, color=NWSL)
    ax.set_title(f"{word}: {short:.1f} m short at the touch", fontsize=10, loc="left", color=INK)
save(fig, "go1_decision")

# 2. The result -----------------------------------------------------------------------------------------------------
c = pd.read_csv(TABLES / "go_curve.csv")
fig, ax = plt.subplots(figsize=(7.0, 3.5))
edges = {-15: "there\nin time", 0: "0 to 3", 3: "3 to 6", 6: "6 to 9", 9: "9 to 16"}
ax.axvspan(-0.5, 2.5, color=RULE, alpha=0.45, lw=0)
for k, (split, color, name) in enumerate((("NWSL held out", NWSL, "NWSL"), ("WSL", WSL, "WSL"))):
    q = c[c["split"] == split]
    x = q["from"].map({e: i for i, e in enumerate(edges)}) + (k - 0.5) * 0.2
    ax.errorbar(x, q["effect"], 1.96 * q["se"], fmt="o-", ms=6, lw=1.8, elinewidth=1.3, color=color, mec="white",
                label=name, zorder=4)
ax.axhline(0, color=INK, lw=0.9)
ax.set_xticks(range(len(edges)), edges.values())
ax.set_xlim(-0.5, len(edges) - 0.5)
ax.set_xlabel("Metres short of the receiver at the first touch, running at 5 m/s")
ax.set_ylabel("Change in being played through\nfrom going (percentage points)")
top = ax.get_ylim()[1]
ax.text(-0.42, top, "in reach", fontsize=8.5, color=SOFT, va="top")
lo, hi = ax.get_ylim()
ax.text(len(edges) - 0.45, hi * 0.5, "going\nhurts", fontsize=8.5, color=SOFT, va="center")
ax.text(len(edges) - 0.45, lo * 0.5, "going\nhelps", fontsize=8.5, color=SOFT, va="center")
ax.legend(loc="lower right", ncol=2)
save(fig, "go2_result")

# 3. The checks -----------------------------------------------------------------------------------------------------
t = pd.read_csv(TABLES / "go_tests.csv")
t = t[t["split"] == "All held out"].set_index("test")
s = pd.read_csv(TABLES / "go_sensitivity.csv")
fig, axes = plt.subplots(1, 2, figsize=(7.2, 3.6), gridspec_kw={"width_ratios": [1, 1.25], "wspace": 0.95})
ax = axes[0]
for i, (name, label) in enumerate((("Falsification 1: ground gained before the pass", "Before the pass\n(going can't\nhave caused it)"),
                                   ("H1 in reach: played through", "After the touch"))):
    r = t.loc[name]
    ax.plot([r["raw"], r["effect"]], [1 - i] * 2, color=RULE, lw=5, zorder=1, solid_capstyle="round")
    ax.errorbar(r["raw"], 1 - i, xerr=1.96 * r["raw_se"], fmt="o", color=FAINT, ms=7, mec="white", zorder=3)
    ax.errorbar(r["effect"], 1 - i, xerr=1.96 * r["se"], fmt="o", color=INK, ms=7, mec="white", zorder=4)
    if i == 0:
        ax.text(r["raw"], 1.22, "raw", ha="center", fontsize=8, color=SOFT)
        ax.text(r["effect"], 1.22, "adjusted", ha="center", fontsize=8, color=INK)
ax.set_yticks([1, 0], ["Before the pass\n(going can't\nhave caused it)", "After the touch"])
ax.set_ylim(-0.5, 1.6)
ax.set_title("Go minus hold", fontsize=9.5, loc="left")
ax = axes[1]
y = np.arange(len(s))[::-1]
ax.errorbar(s["effect"], y, xerr=1.96 * s["se"], fmt="none", ecolor=FAINT, elinewidth=1.3)
ax.scatter(s["effect"], y, s=26, color=[INK if v == "As planned" else FAINT for v in s["variant"]], zorder=3)
ax.set_yticks(y, s["variant"], fontsize=7.5)
ax.set_title("Same result, one choice changed", fontsize=9.5, loc="left")
for ax in axes:
    ax.axvline(0, color=INK, lw=0.9)
    ax.set_xlabel("percentage points")
save(fig, "go3_checks")

# 4. Teams ----------------------------------------------------------------------------------------------------------
g = pd.read_csv(TABLES / "go_teams.csv")
fig, axes = plt.subplots(1, 2, figsize=(7.2, 3.6), sharex=True, gridspec_kw={"wspace": 0.75})
for ax, (league, q) in zip(axes, sorted(g.groupby("league"), key=lambda k: "NWSL" not in k[0])):
    q = q.sort_values("go_over_expected")
    color = NWSL if "NWSL" in league else WSL
    ax.errorbar(q["go_over_expected"], range(len(q)), xerr=1.96 * q["se"], fmt="o", color=color, ms=6, mec="white", elinewidth=1.3)
    ax.set_yticks(range(len(q)), q["team"].astype(str).str.removesuffix(" W"), fontsize=8)
    ax.axvline(0, color=INK, lw=0.9)
    ax.set_title("NWSL 2025" if "NWSL" in league else "WSL 2024/25", fontsize=9.5, loc="left")
    ax.set_xlabel("Go rate above expected (points)")
save(fig, "go4_teams")
print("figures written to", FIGURES)
