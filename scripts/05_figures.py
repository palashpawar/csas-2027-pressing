"""Report figures, drawn only from the aggregate tables in outputs/tables.

  fig1_robustness.png        average press effect across model variants and outcomes, with the placebo
  fig2_two_channels.png      press uplift by attacker position: counterattack shots vs shot prevention vs regain
  fig3_team_decisions.png    team decision value (pressing at the right moments), Orlando and Portland marked
  fig4_coordination.png      context-adjusted regain by coordination quintile, late vs press-start scores
  fig5_zone_uplift.png       press uplift map over the pitch
  team_frequency_vs_decision.png   press rate vs decision value (appendix)

Each figure is saved as .png (report) and .svg (vector). With CSAS_POSTER=1 the figures are drawn at poster
proportions (wider, shorter) and saved as .svg only, into outputs/figures/poster/.

Usage: .venv/bin/python scripts/05_figures.py   (after 03, 03b and 04; missing tables skip their figure)
"""
import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import _path  # noqa: F401

from csas.config import FIGURES, TABLES

# Reference palette (validated: first three slots pass all-pairs CVD checks in light mode).
INK, INK_2, INK_3 = "#0b0b0b", "#52514e", "#8a8984"
POSTER = os.environ.get("CSAS_POSTER") == "1"
# Pure white for the printed poster, so the chart background can't print as a tint against the paper.
GRID, SURFACE, MUTED = "#e4e3df", "#ffffff" if POSTER else "#fcfcfb", "#b5b4ae"
BLUE, ORANGE, AQUA = "#2a78d6", "#eb6834", "#1baf7a"
FOCUS = {"Portland Thorns W": BLUE, "Orlando Pride W": ORANGE}

plt.rcParams.update({
    "figure.dpi": 200, "savefig.dpi": 200, "font.size": 8.5, "font.family": "sans-serif",
    "font.sans-serif": ["Arial", "Helvetica", "DejaVu Sans"], "svg.fonttype": "path",
    "figure.facecolor": SURFACE, "axes.facecolor": SURFACE, "savefig.facecolor": SURFACE,
    "axes.edgecolor": INK_3, "axes.labelcolor": INK_2, "text.color": INK,
    "xtick.color": INK_2, "ytick.color": INK_2, "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.6, "axes.axisbelow": True,
    "lines.linewidth": 2, "legend.frameon": False,
})
OUT = FIGURES / "poster" if POSTER else FIGURES
OUT.mkdir(exist_ok=True)


def size(report, poster=None):
    """Figure size in inches: the report size, or a wider/shorter one for the poster."""
    return poster if POSTER and poster else report


X_LABEL = "Attacker's x at possession start (m), attacking →"
# Fig 2 bands named as pitch regions, from the defending team's view (the opponent attacks left to right).
PITCH_REGIONS = ["Opponent's\nbox", "Opponent's\nthird", "Opponent's\nhalf", "Own\nhalf", "Own\nthird", "Own\nbox"]
# Poster figures carry numbered captions in the poster itself, so titles and footnotes are left off.


def _read_all(pattern: str, index_col=None) -> list[pd.DataFrame]:
    """Every piece of a table that 03b may have written in parts (full run + partial runs)."""
    files = sorted(TABLES.glob(pattern), key=lambda f: f.stat().st_mtime, reverse=True)  # newest wins on duplicates
    return [pd.read_csv(f, index_col=index_col) for f in files]


def _save(fig, name):
    if not POSTER:
        fig.savefig(OUT / name, bbox_inches="tight")
    fig.savefig(OUT / name.replace(".png", ".svg"), bbox_inches="tight")
    plt.close(fig)
    print("wrote", name)


def _band_mid(label: str) -> float:
    lo, hi = (float(v) for v in label.removeprefix("x ").split(" to "))
    return (lo + hi) / 2


# ---- 1. Robustness: is the average effect real? ---------------------------------------------------------
parts = _read_all("robustness*.csv")
parts = [p for p in parts if "variant" in p]  # the glob also matches robustness_zones*
if parts:
    rob = pd.concat(parts).drop_duplicates("variant").set_index("variant")
    if "outcome" not in rob:
        rob["outcome"] = "def_value"
    rob["outcome"] = rob["outcome"].fillna("def_value")
    value_rows = [v for v in ["base", "no_one_touch", "proximity", "strict", "placebo"] if v in rob.index]
    binary_rows = [v for v in ["regain", "shot_prevented", "counter_shot"] if v in rob.index]
    names = {"base": "Main model", "no_one_touch": "Drop one-touch", "proximity": "Adjust for pressure\n(lower bound)",
             "strict": "Team presses only\n(poor overlap)", "placebo": "Placebo: containment\nonly",
             "regain": "Ball regained", "shot_prevented": "Attacker shot\nprevented", "counter_shot": "Own counter shot"}
    panels = [(value_rows, "Change in net possession value", 1), (binary_rows, "Change in probability (pts)", 100)]
    panels = [p for p in panels if p[0]]
    fig, axes = plt.subplots(1, len(panels), figsize=size((7.2, 3.0), (6.4, 3.0)), squeeze=False,
                             gridspec_kw={"width_ratios": [len(p[0]) for p in panels]})
    for ax, (rows, xlabel, scale) in zip(axes[0], panels):
        r = rob.loc[rows]
        y = np.arange(len(rows))[::-1]
        colors = [MUTED if v == "placebo" else BLUE for v in rows]
        ax.errorbar(r["ate"] * scale, y, xerr=1.96 * r["ate_se"] * scale, fmt="none", ecolor=colors, elinewidth=2)
        ax.scatter(r["ate"] * scale, y, s=40, color=colors, zorder=3, edgecolor=SURFACE, linewidth=1.5)
        for yi, (v, row) in zip(y, r.iterrows()):
            ax.annotate(f"{row['ate'] * scale:+.{3 if scale == 1 else 1}f}", (row["ate"] * scale, yi),
                        xytext=(0, 7), textcoords="offset points", ha="center", fontsize=7, color=INK_2)
        ax.axvline(0, color=INK_3, lw=0.8)
        ax.set_yticks(y, [names[v] for v in rows])
        ax.set_xlabel(xlabel)
        ax.grid(axis="y", visible=False)
    if not POSTER:
        fig.suptitle("Pressing helps on every definition; containment alone does not", x=0.01, ha="left",
                     fontsize=10, color=INK)
        fig.text(0.01, -0.04, "Doubly robust average effect of an active press, 95% intervals.", fontsize=7,
                 color=INK_3)
    fig.tight_layout()
    _save(fig, "fig1_robustness.png")

# ---- 2. Two channels by zone ------------------------------------------------------------------------------
# Doubly robust zone effects with match-bootstrap intervals when 03b has written them; else mean model uplift.
ciparts = _read_all("robustness_zone_ci*.csv")
zci = pd.concat(ciparts).drop_duplicates(["variant", "zone"]) if ciparts else None
zparts = _read_all("robustness_zones*.csv", index_col=0)
if zparts:
    zones = pd.concat(zparts, axis=1)
    zones = zones.loc[:, ~zones.columns.duplicated()]
    series = [(c, lab, col) for c, lab, col in [("regain", "Ball regained", AQUA),
                                                 ("shot_prevented", "Attacker shot prevented", ORANGE),
                                                 ("counter_shot", "Own shot within 15 s", BLUE)] if c in zones]
    if series:
        x = np.array([_band_mid(i) for i in zones.index])
        fig, ax = plt.subplots(figsize=size((7.2, 3.4), (6.6, 3.5)))
        for c, lab, col in series:
            yv = zones[c].to_numpy() * 100
            if zci is not None and c in set(zci["variant"]):
                z = zci[zci["variant"] == c].set_index("zone").loc[zones.index]
                yv, se = z["aipw"].to_numpy() * 100, z["aipw_se_match"].to_numpy() * 100
                ax.fill_between(x, yv - 1.96 * se, yv + 1.96 * se, color=col, alpha=0.14, lw=0)
            ax.plot(x, yv, "-o", color=col, ms=5, mec=SURFACE, mew=1.5, label=lab)
            # Label each line at its peak, except regain, whose flat top sits next to the shot-denial peak.
            i = 2 if c == "regain" else int(np.nanargmax(yv))
            ha = "left" if i == 0 else "right" if i == len(x) - 1 else "center"  # keep end labels off the axes
            ax.annotate(lab, (x[i], yv[i]), xytext=(0, 8), textcoords="offset points", ha=ha,
                        fontsize=7.5, color=INK)
        ax.axhline(0, color=INK_3, lw=0.8)
        ax.set_xlim(x[0] - 8, x[-1] + 8)
        ax.margins(y=0.15)
        if len(x) == len(PITCH_REGIONS):
            ax.set_xticks(x, PITCH_REGIONS)
            ax.set_xlabel("Where the press happens (defending team's view)")
        else:
            ax.set_xlabel(X_LABEL)
        ax.set_ylabel("Press uplift (probability pts)")
        ax.legend(loc="upper left", bbox_to_anchor=(0, -0.24), ncol=len(series), fontsize=7.5)
        if not POSTER:
            ax.set_title("Counterattack shots in the opponent's third; shot denial outside your own box",
                         loc="left", fontsize=10, color=INK)
        if zci is not None and not POSTER:
            ax.annotate("Doubly robust effect by zone; shaded bands are 95% match-bootstrap intervals.",
                        (0, 0), xycoords="axes fraction", xytext=(0, -72), textcoords="offset points",
                        fontsize=7, color=INK_3)
        _save(fig, "fig2_two_channels.png")

# ---- 3. Team decision value -------------------------------------------------------------------------------
teams = pd.read_csv(TABLES / "team_rankings.csv")
SEASON = "season_impact" in teams  # per-season units (03 after the season-impact change); else per possession
D, D_SE = ("season_impact", "season_impact_se") if SEASON else ("decision_value", "decision_value_se")
D_LABEL = ("Net shots per season from press decisions\n(more where pressing helps, less where it hurts)" if SEASON
           else "Decision value: pressing more where it helps, less where it doesn't")
t = teams.sort_values(D).reset_index(drop=True)
fig, ax = plt.subplots(figsize=size((6.0, 0.24 * len(t) + 0.9), (7.0, 0.17 * len(t) + 0.5)))
cols = [FOCUS.get(n, MUTED) for n in t["team"]]
ax.errorbar(t[D], t.index, xerr=1.96 * t[D_SE], fmt="none", ecolor=cols, elinewidth=2)
ax.scatter(t[D], t.index, s=36, color=cols, zorder=3, edgecolor=SURFACE, linewidth=1.5)
ax.axvline(0, color=INK_3, lw=0.8)
ax.set_yticks(t.index, t["team"].str.removesuffix(" W"))
for lab in ax.get_yticklabels():
    if lab.get_text() + " W" in FOCUS:
        lab.set_color(INK)
        lab.set_fontweight("bold")
ax.set_xlabel(D_LABEL)
ax.grid(axis="y", visible=False)
if not POSTER:
    ax.set_title("Who presses at the right moments", loc="left", fontsize=10, color=INK)
ax.annotate(("95% match-bootstrap intervals. Shot units: the value model's 15 s net shot probability, "
             "summed over a 26-match season." if SEASON else
             "95% intervals. Orlando is below average on every outcome; Portland leads only on the "
             "composite value measure."), (0, 0), xycoords="axes fraction", xytext=(0, -54 if SEASON else -42),
            textcoords="offset points", fontsize=7, color=INK_3, visible=not POSTER)
_save(fig, "fig3_team_decisions.png")

# ---- 4. Coordination ----------------------------------------------------------------------------------------
if (TABLES / "coordination_effect_early.csv").exists():
    ce = pd.read_csv(TABLES / "coordination_effect_early.csv", header=[0, 1], index_col=0)
    gaps = pd.read_csv(TABLES / "coordination_gaps.csv") if (TABLES / "coordination_gaps.csv").exists() else None
    spec = [("late", "Measured over the press (0–1.5 s)", MUTED),
            ("early", "Measured at the press start", BLUE),
            ("early_long", "Press start, possession lasts ≥ 1.5 s", ORANGE)]
    fig, ax = plt.subplots(figsize=size((6.4, 3.4), (6.8, 2.7)))
    q = ce.index.to_numpy(float)
    for i, (k, lab, col) in enumerate(spec):
        if (k, "regain_resid") not in ce:
            continue
        xv = q + (i - 1) * 0.16
        yv, se = ce[(k, "regain_resid")] * 100, ce[(k, "regain_resid_se")] * 100
        if gaps is not None:
            g = gaps[(gaps["score"] == k) & (gaps["outcome"] == "regain")]
            if len(g):
                lab += f"   (Q5−Q1 {g['gap_q5_q1'].iat[0] * 100:+.1f} pts, z {g['z_match_bootstrap'].iat[0]:.1f})"
        ax.errorbar(xv, yv, yerr=1.96 * se, fmt="o-", color=col, ms=5, mec=SURFACE, mew=1.5, elinewidth=1.5, label=lab)
    ax.axhline(0, color=INK_3, lw=0.8)
    ax.set_xticks(q, ["1\nleast", "2", "3", "4", "5\nmost"])
    ax.set_xlim(0.6, 5.4)
    ax.set_xlabel("Press coordination quintile")
    ax.set_ylabel("Regains vs expected in context (pts)")
    ax.legend(loc="upper left", bbox_to_anchor=(0, -0.28), fontsize=7.5)
    if not POSTER:
        ax.set_title("Coordinated presses win the ball more often than the situation predicts",
                     loc="left", fontsize=10, color=INK)
        ax.annotate("95% intervals; z from a match-block bootstrap. 50-match team-balanced tracking sample.",
                    (0, -0.62), xycoords="axes fraction", fontsize=7, color=INK_3)
    _save(fig, "fig4_coordination.png")

# ---- 5. Uplift map ------------------------------------------------------------------------------------------
z = pd.read_csv(TABLES / "zone_uplift.csv")
grid = z.pivot(index="zy", columns="zx", values="tau").sort_index(ascending=False)
fig, ax = plt.subplots(figsize=size((6.4, 3.8), (5.4, 3.3)))
lim = np.nanmax(np.abs(grid.values))
im = ax.imshow(grid.values, cmap="RdBu", vmin=-lim, vmax=lim, extent=(-52.5, 52.5, -34, 34), aspect="auto")
for xline in (-17.5, 0, 17.5):
    ax.axvline(xline, color=SURFACE, lw=0.8)
ax.set_xlabel(X_LABEL)
ax.set_yticks([])
ax.grid(False)
fig.colorbar(im, ax=ax, label="Press uplift (blue = pressing helps the defence)", shrink=0.85)
ax.set_title("Where pressing pays", loc="left", fontsize=10, color=INK)
_save(fig, "fig5_zone_uplift.png")

# ---- Appendix: frequency vs decision ------------------------------------------------------------------------
fig, ax = plt.subplots(figsize=(6.4, 4.2))
cols = [FOCUS.get(n, MUTED) for n in teams["team"]]
ax.errorbar(teams["press_rate"], teams[D], yerr=1.96 * teams[D_SE],
            fmt="none", ecolor=cols, elinewidth=1.5)
ax.scatter(teams["press_rate"], teams[D], s=36, color=cols, zorder=3, edgecolor=SURFACE, linewidth=1.5)
# Greedy label placement: try a few offsets and take the first that doesn't overlap a label already placed.
fig.canvas.draw()
placed = []
for r in teams.sort_values(D, ascending=False).itertuples():
    for dx, dy, ha in [(5, 3, "left"), (5, -9, "left"), (-5, 3, "right"), (-5, -9, "right"), (5, 10, "left")]:
        a = ax.annotate(r.team.removesuffix(" W"), (r.press_rate, getattr(r, D)), fontsize=6.5, xytext=(dx, dy),
                        textcoords="offset points", ha=ha, color=INK if r.team in FOCUS else INK_2)
        bb = a.get_window_extent(fig.canvas.get_renderer()).expanded(1.05, 1.15)
        if not any(bb.overlaps(o) for o in placed):
            placed.append(bb)
            break
        a.remove()
    else:
        placed.append(ax.annotate(r.team.removesuffix(" W"), (r.press_rate, getattr(r, D)), fontsize=6.5,
                                  xytext=(5, 3), textcoords="offset points",
                                  color=INK_2).get_window_extent(fig.canvas.get_renderer()))
ax.axhline(0, color=INK_3, lw=0.8)
ax.set_xlabel("Press rate (share of opponent possessions pressed)")
ax.set_ylabel("Net shots per season from press decisions" if SEASON else "Decision value")
ax.set_title("How often teams press vs how well they choose when", loc="left", fontsize=10, color=INK)
_save(fig, "team_frequency_vs_decision.png")

for old in ["zone_uplift.png", "coordination_effect.png"]:  # replaced by fig5 / fig4
    (FIGURES / old).unlink(missing_ok=True)
print("figures written to", OUT)
