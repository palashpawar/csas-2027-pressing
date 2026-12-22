"""The 3-meter test locked in next_test.md, on matches released after the main analysis.

Usage: .venv/bin/python scripts/10_new_matches.py   (after rerunning 01 with --tracking, then 02, for the new matches)
Runs once, on at least 50 matches that are not in data/processed/passes.parquet. Writes outputs/tables/next_test.csv.
"""
import sys

import numpy as np
import pandas as pd

import _path  # noqa: F401

from csas import api, effects as E, measure
from csas.config import PROCESSED, TABLES
from csas.tracking import tracking_file

CLOSE, NEED = 3.0, 50
out = TABLES / "next_test.csv"
if out.exists():
    sys.exit(f"Already run: {out}. The plan allows one run.")
pp = pd.read_parquet(PROCESSED / "pp.parquet")
used = set(pd.read_parquet(measure.PASSES, columns=["match_id"])["match_id"]).union(*api.report_matches(list(pp["match_id"].unique())))
ids = [m for m in pp["match_id"].unique() if m not in used and tracking_file(m)]
if len(ids) < NEED:
    sys.exit(f"{len(ids)} new matches with events and tracking. The plan needs {NEED}, so nothing was analyzed.")

d = E.decisions(measure.measure(pp, ids))
d["league"] = np.where(d["competition"].str.contains("NWSL"), "NWSL", "WSL")

rows, both = [], {}
for league, q in [("Both", d), *d.groupby("league")]:
    if q["match_id"].nunique() < 10:
        continue
    for band, k in (("close", q[q["short"] <= CLOSE]), ("3 to 6 m", q[(q["short"] > CLOSE) & (q["short"] <= E.REACH)])):
        X = E.context(k)
        gained = X.assign(gained=k["gained_before"].astype(float).fillna(0), gained_known=k["gained_before"].notna().astype(float))
        for controls, Z in (("as planned", X), ("plus ground gained before", gained)):
            b, se = E.effect(k, "through", Z)
            if league == "Both":
                both.setdefault(controls, []).append((k, Z))
            rows.append({"league": league, "band": band, "controls": controls, "matches": k["match_id"].nunique(),
                         "n": len(k), "effect": b, "se": se, "low": b - 1.96 * se, "high": b + 1.96 * se})
t = pd.DataFrame(rows)
t.to_csv(out, index=False)
print(t.round(1).to_string(index=False))
b = t[t["league"] == "Both"].set_index(["band", "controls"])
diff = {c: E.difference(k1, k2, "through", Z1, Z2) for c, ((k1, Z1), (k2, Z2)) in both.items()}
print("\nclose minus 3 to 6 m: " + "; ".join(f"{c} {v:+.1f} (upper limit {v + 1.96 * se:+.1f})" for c, (v, se) in diff.items()))
print("1. Going helps when close:", "CONFIRMED" if (b.loc["close", "high"] < 0).all() else "NOT CONFIRMED")
print("2. 3 meters is the dividing line:", "CONFIRMED" if all(v + 1.96 * se < 0 for v, se in diff.values()) else "NOT CONFIRMED")
