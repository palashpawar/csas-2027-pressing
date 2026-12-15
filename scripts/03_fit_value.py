"""Fit the cross-fitted press uplift model and write aggregate rankings.

Usage: .venv/bin/python scripts/03_fit_value.py
Writes outputs/tables/{diagnostics.json, team_rankings.csv, player_rankings.csv, zone_uplift.csv}.
Row-level predictions stay in data/processed/uplift.parquet (git-ignored).
"""
import json

import pandas as pd

import _path  # noqa: F401

from csas import features, rankings, value
from csas.config import PROCESSED, TABLES

d = features.possession_table(pd.read_parquet(PROCESSED / "pp.parquet"), pd.read_parquet(PROCESSED / "obe.parquet"))
d.to_parquet(PROCESSED / "possessions.parquet")  # the other earlier-project scripts read this
obe = pd.read_parquet(PROCESSED / "obe.parquet")
u = value.fit_uplift(d)
u.to_parquet(PROCESSED / "uplift.parquet")

diag = value.diagnostics(u) | value.robustness(d)
(TABLES / "diagnostics.json").write_text(json.dumps(diag, indent=2))

pp = pd.read_parquet(PROCESSED / "pp.parquet")
names = pp.groupby("team_id")["team_shortname"].first().to_dict()
teams = rankings.team_table(u, names)
teams.to_csv(TABLES / "team_rankings.csv")
players = rankings.player_table(obe, u)
players["team"] = players["team_id"].map(names)
players.to_csv(TABLES / "player_rankings.csv")
rankings.zone_uplift(u).to_csv(TABLES / "zone_uplift.csv", index=False)

print(json.dumps(diag, indent=2))
print(teams[["team", "competition", "press_rate", "decision_value", "press_effect_eb"]].round(4).to_string())
