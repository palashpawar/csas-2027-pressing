"""Tracking-based press coordination for every pressed possession, then team aggregates.

Usage: .venv/bin/python scripts/04_coordination.py   (needs tracking downloaded with 01 --tracking)
If data/raw/tracking_sample.json exists (01 --sample), only those matches are used.
Writes data/processed/coordination.parquet (row-level, git-ignored) and
outputs/tables/team_coordination.csv + coordination_effect.csv (aggregates).

Reverse-causality check: the main metrics are measured up to 1.5 s after the press starts, so they can partly
reflect its outcome. coordination_effect_early.csv compares, by quintile:
  late        the main coordination score
  early       a score built only from the moment the press starts (n_closing_pre, lane_cover_0, -hull_area_0)
  early_long  the early score, on presses whose possession lasts >= 1.5 s after the press starts
If the gradient survives in early and early_long, coordination is not just a by-product of the outcome.
regain_resid = regain - the regain rate an average press would get in that context (mu1 of a cross-fitted
regain model, same covariates as the value model), so coordinated presses in easy spots get no credit.
coordination_gaps.csv: Q5 - Q1 gaps with two standard errors, one treating presses as independent and one from a
match-block bootstrap (whole matches resampled), since presses in the same match share opponent and game state.
"""
import json

import numpy as np
import pandas as pd

import _path  # noqa: F401

from csas import coordination, value
from csas.config import PROCESSED, RAW, TABLES

ids = json.loads((RAW / "match_ids.json").read_text())
sample_file = RAW / "tracking_sample.json"
if sample_file.exists():  # use only the balanced sample, not stray trial downloads
    ids = json.loads(sample_file.read_text())
    print(f"using the tracking sample: {len(ids)} matches")
obe = pd.read_parquet(PROCESSED / "obe.parquet", columns=[  # only what press_moments needs; also avoids a
    "match_id", "event_subtype", "frame_start", "team_id",  # fragmented-frame warning per match
    "associated_player_possession_event_id", "player_in_possession_id"])
parts = []
for i, mid in enumerate(ids, 1):
    if not (RAW / str(mid) / "tracking.jsonl").exists():
        continue
    parts.append(coordination.coordination_for_match(obe, mid))
    print(f"[{i}/{len(ids)}] match {mid}: {len(parts[-1])} press moments")
coord = pd.concat([p for p in parts if len(p)], ignore_index=True)
coord.to_parquet(PROCESSED / "coordination.parquet")

u = pd.read_parquet(PROCESSED / "uplift.parquet")
m = coord.merge(u[["match_id", "event_id", "frame_end", "def_value", "mu1", "regain", "competition"]],
                on=["match_id", "event_id"], how="inner")
m["residual"] = m["def_value"] - m["mu1"]
# Context-adjusted regain: what an average press would win here, from a regain model fitted on all possessions.
ur = value.fit_uplift(pd.read_parquet(PROCESSED / "possessions.parquet"), outcome="regain")
m = m.merge(ur[["match_id", "event_id", "mu1"]].rename(columns={"mu1": "regain_expected"}),
            on=["match_id", "event_id"], how="left")
m["regain_resid"] = m["regain"].astype(float) - m["regain_expected"]


def score(cols_signs):
    """Mean of z-scored metrics (sign -1 flips a metric where smaller is more coordinated)."""
    z = [sign * (m[c] - m[c].mean()) / m[c].std() for c, sign in cols_signs]
    return pd.concat(z, axis=1).mean(axis=1)


m["coordination"] = score([("n_closing", 1), ("lane_cover", 1), ("hull_shrink", 1)])
m["coordination_early"] = score([("n_closing_pre", 1), ("lane_cover_0", 1), ("hull_area_0", -1)])

names = pd.read_parquet(PROCESSED / "pp.parquet").groupby("team_id")["team_shortname"].first()
team = m.groupby("def_team_id").agg(
    team=("def_team_id", lambda s: names.get(s.iat[0])), competition=("competition", "first"),
    presses=("event_id", "size"), coordination=("coordination", "mean"),
    n_closing=("n_closing", "mean"), lane_cover=("lane_cover", "mean"), hull_shrink=("hull_shrink", "mean"),
    residual=("residual", "mean"), regain_rate=("regain", "mean"),
).sort_values("coordination", ascending=False)
team.to_csv(TABLES / "team_coordination.csv")

# Does coordination pay? Residual press value by coordination quintile.
m["coord_q"] = pd.qcut(m["coordination"], 5, labels=[1, 2, 3, 4, 5])
eff = m.groupby("coord_q", observed=True).agg(n=("residual", "size"), residual=("residual", "mean"),
                                              se=("residual", lambda s: s.std() / np.sqrt(len(s))),
                                              regain_rate=("regain", "mean"))
eff.to_csv(TABLES / "coordination_effect.csv")

long = (m["frame_end"] - m["frame_press"]) >= 15  # possession still alive 1.5 s after the press starts
BOOT = 2000
early, quintiles = [], {}
for name, col, rows in [("late", "coordination", m.index == m.index),
                        ("early", "coordination_early", m.index == m.index),
                        ("early_long", "coordination_early", long)]:
    s = m[rows].dropna(subset=[col])
    q = pd.qcut(s[col], 5, labels=[1, 2, 3, 4, 5])
    quintiles[name] = (s, q)
    g = s.groupby(q, observed=True)
    t = pd.DataFrame({"n": g.size(), "residual": g["residual"].mean(),
                      "se": g["residual"].std() / np.sqrt(g.size()), "regain_rate": g["regain"].mean(),
                      "regain_resid": g["regain_resid"].mean(),
                      "regain_resid_se": g["regain_resid"].std() / np.sqrt(g.size())})
    t.columns = pd.MultiIndex.from_product([[name], t.columns])
    early.append(t)
early = pd.concat(early, axis=1)
early.index.name = "coord_q"
early.to_csv(TABLES / "coordination_effect_early.csv")


def q_gap(k, col, se_col):
    g = early[(k, col)].iat[-1] - early[(k, col)].iat[0]
    return g, g / np.hypot(early[(k, se_col)].iat[-1], early[(k, se_col)].iat[0])


def boot_gap_se(s, q, col, n_boot=BOOT, seed=0):
    """SE of the Q5 - Q1 gap when whole matches are resampled (quintile cut-offs held fixed).
    Per-match sums and counts in Q1 and Q5 are weighted by how often each match is drawn."""
    top, bot = s[q == 5].groupby("match_id")[col].agg(["sum", "size"]), s[q == 1].groupby("match_id")[col].agg(["sum", "size"])
    ids = np.array(sorted(set(s["match_id"])))
    T, B = top.reindex(ids, fill_value=0).to_numpy(float), bot.reindex(ids, fill_value=0).to_numpy(float)
    W = np.random.default_rng(seed).multinomial(len(ids), np.full(len(ids), 1 / len(ids)), size=n_boot)
    gaps = (W @ T[:, 0]) / (W @ T[:, 1]) - (W @ B[:, 0]) / (W @ B[:, 1])
    return np.nanstd(gaps, ddof=1)


variants = ("late", "early", "early_long")
gap_rows = []
for k in variants:
    s, q = quintiles[k]
    for label, col, se_col in [("value", "residual", "se"), ("regain", "regain_resid", "regain_resid_se")]:
        g, z = q_gap(k, col, se_col)
        bse = boot_gap_se(s, q, col)
        gap_rows.append({"score": k, "outcome": label, "gap_q5_q1": g, "se_independent": g / z,
                         "se_match_bootstrap": bse, "z_independent": z, "z_match_bootstrap": g / bse,
                         "n_matches": s["match_id"].nunique()})
gaps = pd.DataFrame(gap_rows)
gaps.to_csv(TABLES / "coordination_gaps.csv", index=False)

print(eff.round(4).to_string())
print(team.round(3).to_string())
print("\nReverse-causality check (quintiles of each score):")
print(early.round(4).to_string())
print(f"\nQ5 - Q1 gaps (match-block bootstrap, {BOOT} draws):")
print(gaps.round(4).to_string(index=False))
print(f"corr(late, early score) = {m['coordination'].corr(m['coordination_early']):.2f}; "
      f"presses lasting >= 1.5 s: {long.mean():.2f}")
