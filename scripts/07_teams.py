"""Which teams hold when they could go? Descriptive, on every tracked match, in reach only.

A team's go rate is compared with what an average defender in its league does in the same situations. It is only worth
showing if it repeats: a team's rate in a random half of its matches should predict its rate in the other half.

Usage: .venv/bin/python scripts/07_teams.py   (after 06)
Writes outputs/tables/go_teams.csv and go_reliability.csv (team aggregates only).
"""
import numpy as np
import pandas as pd

import _path  # noqa: F401

from csas import effects as E
from csas.config import PROCESSED, TABLES
from csas.rankings import match_bootstrap_means

d = E.decisions(pd.read_parquet(PROCESSED / "passes.parquet"))
d = d[d["short"] <= E.REACH].reset_index(drop=True)
names = pd.read_parquet(PROCESSED / "pp.parquet", columns=["team_id", "team_shortname"]).groupby("team_id")["team_shortname"].first()

rng = np.random.default_rng(0)
teams, reliability = [], []
for league, q in d.groupby("competition"):
    X = E.context(q)
    X = X.loc[:, X.std() > 0]
    Z = np.column_stack([np.ones(len(X)), (X - X.mean()) / X.std()])
    y = 100 * q["go"].to_numpy(float)
    q = q.assign(over=y - Z @ np.linalg.lstsq(Z, y, rcond=None)[0])   # points above the expected go rate
    t = match_bootstrap_means(q, "over", "def_team_id").rename(columns={"mean": "go_over_expected", "se_match": "se"})
    held = q[~q["go"]].groupby("def_team_id")
    t["go_rate"] = 100 * q.groupby("def_team_id")["go"].mean()
    t["held_in_reach_per_match"] = held.size() / t["n_matches"]
    t["of_which_played_through"] = held["through"].sum() / t["n_matches"]
    teams.append(t.reset_index().assign(league=league))

    by = q.groupby(["def_team_id", "match_id"])["over"].agg(["sum", "size"]).reset_index()
    r = []
    for _ in range(500):
        half = by.groupby("def_team_id")["match_id"].transform(lambda s: rng.permutation(len(s)) < len(s) / 2)
        a, b = (by[k].groupby("def_team_id")[["sum", "size"]].sum() for k in (half, ~half))
        r.append(np.corrcoef(a["sum"] / a["size"], b["sum"] / b["size"])[0, 1])
    r = np.mean(r)
    reliability.append({"league": league, "split_half_r": r, "full_season_reliability": 2 * r / (1 + r)})

teams = pd.concat(teams)
teams.insert(0, "team", teams["def_team_id"].map(names))
teams = teams.drop(columns="def_team_id").sort_values(["league", "go_over_expected"])
teams.to_csv(TABLES / "go_teams.csv", index=False)
reliability = pd.DataFrame(reliability)
reliability.to_csv(TABLES / "go_reliability.csv", index=False)
print(teams.round(2).to_string(index=False))
print(reliability.round(2).to_string(index=False))
