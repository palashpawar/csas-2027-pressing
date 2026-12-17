"""The 3-meter test locked in next_test.md, on matches released after the main analysis.

Usage: .venv/bin/python scripts/10_new_matches.py   (after rerunning 01 with --tracking, then 02, for the new matches)
Runs once, on at least 50 matches that are not in data/processed/passes.parquet. Writes outputs/tables/next_test.csv.
"""
import sys

import numpy as np
import pandas as pd

import _path  # noqa: F401

from csas import approach, effects as E, outcomes
from csas.config import PROCESSED, RAW, TABLES

CLOSE, NEED = 3.0, 50
out = TABLES / "next_test.csv"
if out.exists():
    sys.exit(f"Already run: {out}. The plan allows one run.")
used = set(pd.read_parquet(PROCESSED / "passes.parquet", columns=["match_id"])["match_id"])
pp = pd.read_parquet(PROCESSED / "pp.parquet")
ids = [m for m in pp["match_id"].unique() if m not in used and (RAW / str(m) / "tracking.jsonl").exists()]
if len(ids) < NEED:
    sys.exit(f"{len(ids)} new matches with events and tracking. The plan needs {NEED}, so nothing was analyzed.")

pp = pp[pp["match_id"].isin(ids)]
passes = approach.completed_passes(pp)
measured = pd.concat([approach.approaches(passes, m) for m in ids], ignore_index=True)
d = E.decisions(outcomes.outcomes(passes.merge(measured, on=["match_id", "event_id"]), pp))
d["league"] = np.where(d["competition"].str.contains("NWSL"), "NWSL", "WSL")

rows = []
for league, q in [("Both", d), *d.groupby("league")]:
    if q["match_id"].nunique() < 10:
        continue
    for band, k in (("close", q[q["short"] <= CLOSE]), ("3 to 6 m", q[(q["short"] > CLOSE) & (q["short"] <= E.REACH)])):
        X = E.context(k)
        gained = X.assign(gained=k["gained_before"].astype(float).fillna(0), gained_known=k["gained_before"].notna().astype(float))
        for controls, Z in (("as planned", X), ("plus ground gained before", gained)):
            b, se = E.effect(k, "through", Z)
            rows.append({"league": league, "band": band, "controls": controls, "matches": k["match_id"].nunique(),
                         "n": len(k), "effect": b, "se": se, "low": b - 1.96 * se, "high": b + 1.96 * se})
t = pd.DataFrame(rows)
t.to_csv(out, index=False)
print(t.round(1).to_string(index=False))
b = t[t["league"] == "Both"].set_index(["band", "controls"])
diff = b.loc["close", "effect"] - b.loc["3 to 6 m", "effect"]
diff_high = diff + 1.96 * np.hypot(b.loc["close", "se"], b.loc["3 to 6 m", "se"])
print("\nclose minus 3 to 6 m: " + "; ".join(f"{k} {v:+.1f} (upper limit {diff_high[k]:+.1f})" for k, v in diff.items()))
print("1. Going helps when close:", "CONFIRMED" if (b.loc["close", "high"] < 0).all() else "NOT CONFIRMED")
print("2. 3 meters is the dividing line:", "CONFIRMED" if (diff_high < 0).all() else "NOT CONFIRMED")
