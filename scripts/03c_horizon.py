"""Sensitivity of the two-channel finding to the shot horizon (10, 15 and 20 s).

The possession value and the shot outcomes all count shots within a fixed window (15 s in the main analysis).
For each horizon this rebuilds the possession table with that window, refits the uplift model for the main
outcome and the two channel outcomes, and reports the doubly robust effect overall and by pitch zone, with
match-block bootstrap SEs. If the channels keep their shape across horizons, the 15 s choice isn't driving them.

Usage: .venv/bin/python scripts/03c_horizon.py [seconds ...]   (default 10 15 20; after 02_build_tables.py)
Writes outputs/tables/horizon_sensitivity.csv (aggregates only). Takes roughly 4 minutes per horizon.
"""
import sys

import numpy as np
import pandas as pd

import _path  # noqa: F401

from csas import features, possession_value, rankings, value
from csas.config import FPS, PROCESSED, TABLES

X_BANDS = np.linspace(-52.5, 52.5, 7)
REGIONS = ["Opponent's box", "Opponent's third", "Opponent's half", "Own half", "Own third", "Own box"]
OUTCOMES = {"def_value": "def_value", "shot_prevented": "shot_prevented", "counter_shot": "shot_against"}

horizons = [int(h) for h in sys.argv[1:]] or [10, 15, 20]
pp = pd.read_parquet(PROCESSED / "pp.parquet")
obe = pd.read_parquet(PROCESSED / "obe.parquet")

rows = []
for h in horizons:
    possession_value.HORIZON_FRAMES = h * FPS  # read at call time by future_shot_labels
    d = features.possession_table(pp, obe)
    for name, col in OUTCOMES.items():
        u = value.fit_uplift(d.assign(_y=d[col].astype(float)).reset_index(drop=True), outcome="_y")
        band = pd.cut(u["x_start"], X_BANDS, labels=False, include_lowest=True)
        overall = rankings.match_bootstrap_means(u.assign(all=0), "psi", "all").iloc[0]
        rows.append({"horizon_s": h, "outcome": name, "zone": "all", "region": "all",
                     "aipw": overall["mean"], "se_match": overall["se_match"], "n": overall["n"]})
        z = rankings.match_bootstrap_means(u.assign(band=band), "psi", "band")
        for b, r in z.iterrows():
            b = int(b)
            rows.append({"horizon_s": h, "outcome": name, "zone": f"x {X_BANDS[b]:.0f} to {X_BANDS[b + 1]:.0f}",
                         "region": REGIONS[b], "aipw": r["mean"], "se_match": r["se_match"], "n": r["n"]})
    print(f"horizon {h} s done: press rate {d['pressed'].mean():.3f}, possessions {len(d)}")

res = pd.DataFrame(rows)
res.to_csv(TABLES / "horizon_sensitivity.csv", index=False)

# Effects in probability points (def_value is in value units, also x100 for readability), est [95% interval].
res["cell"] = [f"{100 * a:+.2f} [{100 * (a - 1.96 * s):+.2f}, {100 * (a + 1.96 * s):+.2f}]"
               for a, s in zip(res["aipw"], res["se_match"])]
order = ["all"] + REGIONS
pd.set_option("display.width", 250)
for name in OUTCOMES:
    t = res[res["outcome"] == name].pivot(index="region", columns="horizon_s", values="cell").reindex(order)
    print(f"\n{name} (x100), by horizon in seconds:")
    print(t.to_string())
