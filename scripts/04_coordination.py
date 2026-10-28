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
"""
import json

import numpy as np
import pandas as pd

import _path  # noqa: F401

from csas import tracking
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
    parts.append(tracking.coordination_for_match(obe, mid))
    print(f"[{i}/{len(ids)}] match {mid}: {len(parts[-1])} press moments")
coord = pd.concat([p for p in parts if len(p)], ignore_index=True)
coord.to_parquet(PROCESSED / "coordination.parquet")

u = pd.read_parquet(PROCESSED / "uplift.parquet")
m = coord.merge(u[["match_id", "event_id", "frame_end", "def_value", "mu1", "regain", "competition"]],
                on=["match_id", "event_id"], how="inner")
m["residual"] = m["def_value"] - m["mu1"]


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
early = []
for name, col, rows in [("late", "coordination", m.index == m.index),
                        ("early", "coordination_early", m.index == m.index),
                        ("early_long", "coordination_early", long)]:
    s = m[rows].dropna(subset=[col])
    q = pd.qcut(s[col], 5, labels=[1, 2, 3, 4, 5])
    g = s.groupby(q, observed=True)
    t = pd.DataFrame({"n": g.size(), "residual": g["residual"].mean(),
                      "se": g["residual"].std() / np.sqrt(g.size()), "regain_rate": g["regain"].mean()})
    t.columns = pd.MultiIndex.from_product([[name], t.columns])
    early.append(t)
early = pd.concat(early, axis=1)
early.index.name = "coord_q"
early.to_csv(TABLES / "coordination_effect_early.csv")
gap = {k: early[(k, "residual")].iat[-1] - early[(k, "residual")].iat[0] for k in ("late", "early", "early_long")}
gap_se = {k: np.hypot(early[(k, "se")].iat[-1], early[(k, "se")].iat[0]) for k in gap}

print(eff.round(4).to_string())
print(team.round(3).to_string())
print("\nReverse-causality check (quintiles of each score):")
print(early.round(4).to_string())
print("Q5 - Q1 residual: " + "  ".join(f"{k} {gap[k]:+.4f} (z {gap[k] / gap_se[k]:.1f})" for k in gap))
print(f"corr(late, early score) = {m['coordination'].corr(m['coordination_early']):.2f}; "
      f"presses lasting >= 1.5 s: {long.mean():.2f}")
