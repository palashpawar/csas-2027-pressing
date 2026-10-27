"""Tracking-based press coordination for every pressed possession, then team aggregates.

Usage: .venv/bin/python scripts/04_coordination.py   (needs tracking downloaded with 01 --tracking)
If data/raw/tracking_sample.json exists (01 --sample), only those matches are used.
Writes data/processed/coordination.parquet (row-level, git-ignored) and
outputs/tables/team_coordination.csv + coordination_effect.csv (aggregates).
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
obe = pd.read_parquet(PROCESSED / "obe.parquet")
parts = []
for i, mid in enumerate(ids, 1):
    if not (RAW / str(mid) / "tracking.jsonl").exists():
        continue
    parts.append(tracking.coordination_for_match(obe, mid))
    print(f"[{i}/{len(ids)}] match {mid}: {len(parts[-1])} press moments")
coord = pd.concat([p for p in parts if len(p)], ignore_index=True)
coord.to_parquet(PROCESSED / "coordination.parquet")

u = pd.read_parquet(PROCESSED / "uplift.parquet")
m = coord.merge(u[["match_id", "event_id", "def_value", "mu1", "regain", "competition"]],
                on=["match_id", "event_id"], how="inner")
m["residual"] = m["def_value"] - m["mu1"]
for c in ["n_closing", "lane_cover", "hull_shrink"]:
    m[c + "_z"] = (m[c] - m[c].mean()) / m[c].std()
m["coordination"] = m[["n_closing_z", "lane_cover_z", "hull_shrink_z"]].mean(axis=1)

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
print(eff.round(4).to_string())
print(team.round(3).to_string())
