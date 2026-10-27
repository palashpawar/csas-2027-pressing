"""Report figures, drawn only from the aggregate tables in outputs/tables.

Usage: .venv/bin/python scripts/05_figures.py
"""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import _path  # noqa: F401

from csas.config import FIGURES, TABLES

plt.rcParams.update({"figure.dpi": 150, "font.size": 9, "axes.spines.top": False, "axes.spines.right": False})
COMP_COLORS = ["#2a6f97", "#c8553d"]

teams = pd.read_csv(TABLES / "team_rankings.csv")
comps = sorted(teams["competition"].dropna().unique())

# 1. Frequency vs decision quality: who presses a lot, and who presses at the right moments.
fig, ax = plt.subplots(figsize=(6.5, 4.5))
for comp, col in zip(comps, COMP_COLORS):
    t = teams[teams["competition"] == comp]
    ax.errorbar(t["press_rate"], t["decision_value"], yerr=1.96 * t["decision_value_se"],
                fmt="o", color=col, ecolor=col, alpha=0.8, capsize=0, label=comp)
    for r in t.itertuples():
        ax.annotate(r.team, (r.press_rate, r.decision_value), fontsize=6, xytext=(3, 2), textcoords="offset points")
ax.axhline(0, color="grey", lw=0.6)
ax.set_xlabel("Press rate (share of opponent possessions pressed)")
ax.set_ylabel("Decision value (net EPV per possession)")
ax.legend(frameon=False)
fig.tight_layout()
fig.savefig(FIGURES / "team_frequency_vs_decision.png")

# 2. Where pressing pays: mean uplift by zone, attacker attacking left -> right.
z = pd.read_csv(TABLES / "zone_uplift.csv")
grid = z.pivot(index="zy", columns="zx", values="tau").sort_index(ascending=False)
fig, ax = plt.subplots(figsize=(6.5, 4.2))
lim = np.nanmax(np.abs(grid.values))
im = ax.imshow(grid.values, cmap="RdBu", vmin=-lim, vmax=lim, extent=(-52.5, 52.5, -34, 34), aspect="auto")
ax.set_xlabel("x (attacking team's view, attacking →)")
ax.set_yticks([])
fig.colorbar(im, ax=ax, label="Press uplift τ (blue = pressing helps the defence)")
fig.tight_layout()
fig.savefig(FIGURES / "zone_uplift.png")

# 3. Coordination pays? (only if the tracking step has been run)
if (TABLES / "coordination_effect.csv").exists():
    e = pd.read_csv(TABLES / "coordination_effect.csv")
    fig, ax = plt.subplots(figsize=(5, 3.5))
    ax.errorbar(e["coord_q"], e["residual"], yerr=1.96 * e["se"], fmt="o-", color=COMP_COLORS[0])
    ax.axhline(0, color="grey", lw=0.6)
    ax.set_xlabel("Press coordination quintile")
    ax.set_ylabel("Press value vs expected (net EPV)")
    fig.tight_layout()
    fig.savefig(FIGURES / "coordination_effect.png")

print("figures written to", FIGURES)
