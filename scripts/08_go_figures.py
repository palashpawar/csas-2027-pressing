"""Report figures, drawn only from the aggregate tables 06 and 12 write. The pitch scenes in figures 1 and 4 are drawn by
hand: they are illustrations, not frames of the tracking data.

Usage: .venv/bin/python scripts/08_go_figures.py
Writes outputs/figures/go1_decision.pdf, go2_checks.pdf, go3_distance.pdf and go4_side.pdf (and .png copies).
"""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import _path  # noqa: F401

from csas.config import FIGURES, TABLES

INK, SOFT, FAINT, RULE = "#1a1a19", "#52514e", "#a3a29b", "#e4e3df"
NWSL, WSL = "#2a78d6", "#eb6834"          # checked for colour-blind separation; every series is also labelled
HER, GRASS = "#4a3aa7", "#f3f5f0"         # the defender in every pitch scene
plt.rcParams.update({"font.family": "cmr10", "mathtext.fontset": "cm", "axes.formatter.use_mathtext": True, "font.size": 10, "axes.spines.top": False, "axes.spines.right": False, "axes.edgecolor": FAINT,
                     "text.color": INK, "axes.labelcolor": SOFT, "xtick.color": SOFT, "ytick.color": SOFT,
                     "legend.frameon": False, "pdf.fonttype": 42, "savefig.dpi": 220})


def save(fig, name):
    for ext in ("pdf", "png"):
        meta = {"Creator": None, "Producer": None, "CreationDate": None} if ext == "pdf" else None
        fig.savefig(FIGURES / f"{name}.{ext}", bbox_inches="tight", metadata=meta)
    plt.close(fig)


def pitch(ax, xlim, ylim):
    ax.set(xlim=xlim, ylim=ylim, aspect="equal")
    ax.axis("off")
    ax.add_patch(plt.Rectangle((xlim[0], ylim[0]), xlim[1] - xlim[0], ylim[1] - ylim[0], fc=GRASS, lw=0, zorder=0))


def dot(ax, xy, defender=False, **more):
    """Defenders are filled, attackers are open, so the two teams differ without colour."""
    ax.add_patch(plt.Circle(xy, 0.62, fc=HER if defender else "white", ec=HER if defender else INK, lw=1.3, **{"zorder": 5, **more}))


def arrow(ax, a, b, color, **more):
    ax.annotate("", b, a, arrowprops={"arrowstyle": "-|>", "color": color, "lw": 1.6, "shrinkA": 0, "shrinkB": 0, "mutation_scale": 11, **more}, zorder=4)


# 1. The decision, drawn by hand. Her two distances are the medians for defenders who went and could get within 3 m ----------
pace = pd.read_csv(TABLES / "review_pace.csv").set_index(["band", "go"]).loc[("3 m or less", True)]
way = np.array([0.80, 0.60])
start, end = way * pace["start_m"], way * pace["left_m"]
fig, axes = plt.subplots(1, 2, figsize=(7.4, 3.05), gridspec_kw={"wspace": 0.04})
for ax, goes in zip(axes, (True, False)):
    pitch(ax, (-13, 20), (-9, 12.5))
    ax.plot([10, 10], [-9, 12.5], color=SOFT, lw=1, ls=(0, (4, 3)))
    ax.text(10.4, -8.2, "10 m past\nthe receiver", fontsize=8.5, color=SOFT, va="bottom")
    arrow(ax, (-10.3, -4.4), (-0.9, -0.4), SOFT, ls="--", lw=1.1)
    for xy in ((-11, -4.7), (0, 0), (8.2, 10.2)):
        dot(ax, xy)
    for xy in ((7.6, -3.6), (14.5, 3.2)):
        dot(ax, xy, defender=True, alpha=0.45)
    ax.text(-10.7, -6.6, "passer", ha="center", fontsize=9, color=SOFT)
    ax.text(1.9, -2.1, "receiver", ha="center", fontsize=9, color=SOFT)
    if goes:
        ax.add_patch(plt.Circle(start, 2.6, fc=HER, alpha=0.13, lw=0))
        dot(ax, start, defender=True, alpha=0.25)
        arrow(ax, start, end + 0.55 * way, HER)
        dot(ax, end, defender=True)
        ax.text(-1.4, 3.1, f"{pace['left_m']:.0f} m away\nat the touch", ha="center", fontsize=9, color=INK, va="bottom")
        ax.text(start[0] - 0.4, start[1] + 2.9, "space she left", ha="center", fontsize=9, color=HER)
    else:
        dot(ax, start, defender=True)
        ax.text(-0.2, 3.1, "time to turn", ha="center", fontsize=9, color=INK, va="bottom")
        ax.text(start[0] - 1.0, start[1] + 1.3, f"still {pace['start_m']:.0f} m away", ha="center", fontsize=9, color=HER)
        ax.annotate("", (3.4, 2.1), (0.7, 0.6), arrowprops={"arrowstyle": "-|>", "color": INK, "lw": 1.3, "connectionstyle": "arc3,rad=0.35"}, zorder=4)
    ax.set_title("Go: close the receiver, leave the space" if goes else "Hold: keep the space, let her turn", fontsize=10.5, loc="left", color=INK)
save(fig, "go1_decision")

# 3. The gap at every distance, only where each league has at least 20 passes of both kinds in that meter -----------------------
curve, support = pd.read_csv(TABLES / "review_curve.csv"), pd.read_csv(TABLES / "review_support.csv")
fig, axes = plt.subplots(2, 2, figsize=(6.4, 3.6), sharex=True, sharey="row", gridspec_kw={"height_ratios": [4.2, 1], "wspace": 0.07, "hspace": 0.1})
for k, (league, color) in enumerate((("NWSL", NWSL), ("WSL", WSL))):
    n = support[support["league"] == league]
    q = curve[(curve["league"] == league) & (curve["controls"] == "planned") & curve["short"].between(n["short"].min() - 0.5, n["short"].max() + 0.5)]
    ax = axes[0, k]
    ax.axvspan(-4, 3, color=RULE, alpha=0.5, lw=0)
    ax.fill_between(q["short"], q["low"], q["high"], color=color, alpha=0.2, lw=0)
    ax.plot(q["short"], q["effect"], color=color, lw=2.2)
    ax.axhline(0, color=INK, lw=0.9)
    ax.set_title(league, fontsize=11, loc="left", color=INK)
    ax.set_ylim(-20, 14)
    ax.tick_params(bottom=False)
    axes[1, k].bar(n["short"], n["held"] + n["went"], width=0.86, color=FAINT)
axes[0, 0].set_xlim(-4, 13)
axes[1, 0].set_xticks([-3, 0, 3, 6, 9, 12])
axes[0, 0].set_ylabel("Played through, go minus hold\n(percentage points)")
axes[1, 0].set_ylabel("Passes")
for ax in axes[0]:
    ax.text(-3.7, 13, "could get\nwithin 3 m", fontsize=9, color=SOFT, va="top")
    ax.text(12.8, 13, "more after going", fontsize=9, color=SOFT, va="top", ha="right")
    ax.text(-3.7, -19.3, "less after going", fontsize=9, color=SOFT, va="bottom")
fig.align_ylabels(axes[:, 0])
fig.supxlabel("Meters short of the receiver at the first touch, running at 5 m/s", fontsize=10, color=SOFT, y=-0.03)
save(fig, "go3_distance")

# 4. Which side of the receiver the attack got through -----------------------------------------------------------------------
side = pd.read_csv(TABLES / "review_followups.csv").set_index(["check", "league"])
held = pd.read_csv(TABLES / "review_side_rates.csv").set_index("side")["held"]
fig, (ax, bx) = plt.subplots(1, 2, figsize=(7.4, 2.9), gridspec_kw={"width_ratios": [1.15, 1], "wspace": 0.12})
pitch(ax, (-7, 17), (-8.5, 8.5))
ax.add_patch(plt.Rectangle((0, 0), 10, 8.5, fc=HER, alpha=0.13, lw=0))
ax.plot([0, 17], [0, 0], color=SOFT, lw=0.8, ls=(0, (2, 2)))
ax.plot([10, 10], [-8.5, 8.5], color=SOFT, lw=1, ls=(0, (4, 3)))
arrow(ax, (-6.8, -3), (-0.8, -0.35), SOFT, ls="--", lw=1.1)
dot(ax, (0, 0))
dot(ax, start * 0.95, defender=True)
ax.text(-0.4, 1.2, "receiver", ha="center", fontsize=9, color=SOFT)
ax.text(5.0, 6.9, "her side", ha="center", fontsize=9.5, color=HER)
ax.text(5.0, -4.1, "the other side", ha="center", fontsize=9.5, color=SOFT)
ax.text(10.4, -8.2, "10 m past", fontsize=8.5, color=SOFT, va="bottom")
ax.set_title("How often they got through when she held", fontsize=10.5, loc="left")
bx.set_title("Adjusted difference when she went", fontsize=10.5, loc="left")
for y, name in ((4.1, "her"), (-4.1, "other")):
    ax.text(13.6, y, f"{held[name]:.0f}%", ha="center", va="center", fontsize=15, color=INK)
bx.set_ylim(-8.5, 8.5)
bx.set_box_aspect(17 / 24 * 1.15)     # as tall as the pitch beside it
for y, name in ((4.1, "her side"), (-4.1, "the other side")):
    for dy, league, color in ((1.3, "NWSL", NWSL), (-1.3, "WSL", WSL)):
        r = side.loc[(f"D1 through on {name}: planned", league)]
        bx.errorbar(r["effect"], y + dy, xerr=[[r["effect"] - r["low"]], [r["high"] - r["effect"]]], fmt="o", ms=7, mec="white", color=color, elinewidth=1.6)
        bx.text(4.6, y + dy, league, fontsize=9.5, color=INK, va="center")
bx.axhline(0, color=RULE, lw=1)
bx.axvline(0, color=INK, lw=0.9)
bx.set_xlim(-10, 8)
bx.set_yticks([])
bx.spines["left"].set_visible(False)
bx.set_xlabel("percentage points")
save(fig, "go4_side")

# 2. Every check on one scale, both leagues together ---------------------------------------------------------------------------
t = pd.read_csv(TABLES / "go_tests.csv").query("split == 'All held out'").set_index("test")
s = pd.read_csv(TABLES / "go_sensitivity.csv").set_index("variant")
def table(name):
    return pd.read_csv(TABLES / f"review_{name}.csv").query("league == 'Both'").set_index("check")
defs, more, weighted = table("definitions"), table("followups"), table("overlap")
wald = lambda e, se: (e, e - 1.96 * se, e + 1.96 * se)
own = lambda r: (r["effect"], r["low"], r["high"])
h1 = t.loc["H1 in reach: played through"]
groups = [
    ("Set in advance", INK, "o", [("Main result", wald(h1["effect"], h1["se"])), ("Boosted trees", wald(h1["doubly_robust"], h1["dr_se"]))]),
    ("Done other ways", SOFT, "o", [
        ("Same teams and opponents", wald(*s.loc["Team and opponent fixed effects", ["effect", "se"]])),
        ("Overlap weights", own(weighted.loc["main: overlap-weighted"])),
        ("Pass time guessed at release", own(defs.loc["Travel time predicted at release"])),
        ("Running speed 4 m/s", wald(*s.loc["Running speed 4 m/s", ["effect", "se"]])),
        ("Running speed 6 m/s", wald(*s.loc["Running speed 6 m/s", ["effect", "se"]])),
        ("Stricter version", own(defs.loc["RULE: set, possible, movement controls"])),
        ("Within 3 s of the touch", wald(*s.loc["Played through: 10 m within 3 s", ["effect", "se"]]))]),
    ("Found afterwards", HER, "D", [
        ("Could get within 3 m", wald(*s.loc["In reach means 3 m or less short", ["effect", "se"]])),
        ("3 to 6 m short, within 3 s", own(more.loc["D3 3 to 6 m short, through within 3 s: planned"]))]),
    ("Should be near zero, and aren't", "#c0392b", "X", [
        ("Ground gained before the pass", wald(*t.loc["Falsification 1: ground gained before the pass", ["effect", "se"]])),
        ("Defender too far away", wald(*t.loc["Falsification 2: too far away, played through", ["effect", "se"]]))]),
]
fig, ax = plt.subplots(figsize=(4.7, 3.9))
y, ticks = 0, []
ax.axvspan(h1["effect"] - 1.96 * h1["se"], h1["effect"] + 1.96 * h1["se"], color=RULE, alpha=0.6, lw=0)
for title, color, marker, rows in groups:
    ax.text(-0.62, y, title, transform=ax.get_yaxis_transform(), va="center", fontsize=10.5, color=INK if color == SOFT else color, fontfamily="cmb10")
    for name, (e, lo, hi) in rows:
        y -= 1
        ax.errorbar(e, y, xerr=[[e - lo], [hi - e]], fmt=marker, ms=6.5, mec="white", mew=0.8, color=color, elinewidth=1.5, zorder=3)
        ticks.append((y, name))
    y -= 1.4
ax.axvline(0, color=INK, lw=0.9)
ax.set_yticks(*zip(*ticks), fontsize=9.5)
ax.tick_params(axis="y", length=0)
ax.spines["left"].set_visible(False)
ax.set_ylim(y + 0.7, 0.7)
ax.set_xticks([-12, -8, -4, 0, 4, 8])
ax.set_xlabel("Go minus hold, both leagues (percentage points)")
save(fig, "go2_checks")

print("figures written to", FIGURES)
