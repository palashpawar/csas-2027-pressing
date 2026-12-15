"""Does pressing still pay once we know how close the defenders already were?

An unpressed carrier may just be one nobody was near, which is not a choice. On the matches with tracking, this
refits both shot outcomes without and with the distance to the two nearest outfield defenders 1 s before the
carrier got the ball. Compare the two columns with each other, not with the 161-match results.

Decision rule, set before running: with distance, is the 95% interval for shot_prevented in the own third above zero?
  yes  "When should a team press?" stays the headline
  no   the headline moves to coordination ("What makes a press work?")
  If the clipped share jumps, or the estimate holds but its interval widens past zero, it is inconclusive:
  download tracking for every match (01 --tracking without --sample) and rerun.

Usage: .venv/bin/python scripts/03d_defender_distance.py   (after 02, with tracking downloaded)
Writes outputs/tables/defender_distance.csv (aggregates only).
"""
import numpy as np
import pandas as pd

import _path  # noqa: F401

from csas import coordination, rankings, value
from csas.config import PROCESSED, RAW, TABLES

X_BANDS = np.linspace(-52.5, 52.5, 7)
REGIONS = ["Opponent's box", "Opponent's third", "Opponent's half", "Own half", "Own third", "Own box"]

d = pd.read_parquet(PROCESSED / "possessions.parquet")
ids = [m for m in d["match_id"].unique() if (RAW / str(m) / "tracking.jsonl").exists()]
dist = pd.concat([coordination.defender_distance(d, m) for m in ids])
d = d[d["match_id"].isin(ids)].merge(dist, on=["match_id", "event_id"], how="left").reset_index(drop=True)
print(f"{len(ids)} matches, {len(d)} possessions, {d['dist1'].notna().mean():.1%} with distances")
print("\nPress rate by distance to the nearest defender (near 0 or 1 = no fair comparison there):")
print(d.groupby(pd.cut(d["dist1"], [0, 2, 4, 6, 10, 100]), observed=True)["pressed"].agg(["mean", "size"]).round(3).to_string())

rows = []
for name, col in [("shot_prevented", "shot_prevented"), ("counter_shot", "shot_against")]:
    for adj, extra in [("without", ()), ("with distance", ("dist1", "dist2"))]:
        u = value.fit_uplift(d, outcome=col, extra_num=extra)
        clipped = ((u["e"] <= value.PROP_CLIP[0]) | (u["e"] >= value.PROP_CLIP[1])).mean()
        u["region"] = pd.cut(u["x_start"], X_BANDS, labels=REGIONS, include_lowest=True).astype(str)
        z = rankings.match_bootstrap_means(u, "psi", "region").reindex(REGIONS).reset_index()
        rows.append(z.assign(outcome=name, adjust=adj, clipped_share=clipped))
res = pd.concat(rows)
res.to_csv(TABLES / "defender_distance.csv", index=False)

lo, hi = res["mean"] - 1.96 * res["se_match"], res["mean"] + 1.96 * res["se_match"]
res["cell"] = [f"{100 * m:+.2f} [{100 * a:+.2f}, {100 * b:+.2f}]" for m, a, b in zip(res["mean"], lo, hi)]
for name, r in res.groupby("outcome", sort=False):
    print(f"\n{name} (pts):")
    print(r.pivot(index="region", columns="adjust", values="cell").reindex(index=REGIONS, columns=["without", "with distance"]).to_string())
    print("propensity clipped: " + "  ".join(f"{a} {c:.1%}" for a, c in r.groupby("adjust", sort=False)["clipped_share"].first().items()))
