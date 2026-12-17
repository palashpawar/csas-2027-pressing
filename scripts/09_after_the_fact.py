"""Numbers the report quotes that are not in the planned tables. The check in part 1 was added AFTER the held-out
results were seen, so it is exploratory.

Usage: .venv/bin/python scripts/09_after_the_fact.py   (after 06; prints aggregates only)
"""
import numpy as np
import pandas as pd

import _path  # noqa: F401

from csas import effects as E
from csas.config import PROCESSED

d0 = pd.read_parquet(PROCESSED / "passes.parquet")
d0 = d0[d0["split"] != "NWSL exploration"]
q = E.decisions(d0)
out, q = q[q["short"] > E.REACH], q[q["short"] <= E.REACH]
ci = lambda t: f"{t[0]:+.1f} [{t[0] - 1.96 * t[1]:+.1f}, {t[0] + 1.96 * t[1]:+.1f}]"

print("1. Does ground gained before the pass explain the main result? (passes where it is known)")
known = q[q["gained_before"].notna()]
for name, k in [("NWSL", known[known["split"] == "NWSL held out"]), ("WSL", known[known["split"] == "WSL"]), ("both", known)]:
    X = E.context(k)
    earlier = k.assign(go=k["gained_before"].astype(bool))
    print(f"   {name}: n {len(k)}, as planned {ci(E.effect(k, 'through'))}, with it as a control "
          f"{ci(E.effect(k, 'through', X.assign(gained=k['gained_before'].astype(float))))}; "
          f"earlier gain on later played through {ci(E.effect(earlier, 'through'))}")

print("2. Describing the cases")
every = E.decisions(d0, still=99)
every = every[every["short"] <= E.REACH]
for lo in (2, 3):
    print(f"   already closing at {lo} m/s or more: {100 * every.loc[every['momentum'] >= lo, 'go'].mean():.0f}% go")
print(f"   uncommitted, in reach: {100 * q['go'].mean():.0f}% go; median flight {q['flight'].median():.1f} s, gap {q['gap'].median():.0f} m")
passes = d0[d0["gap"].between(*E.GAP) & d0["on_camera"]]
print(f"   aim to real receiving point, median {np.hypot(passes['aim_x'] - passes['spot_x'], passes['aim_y'] - passes['spot_y']).median():.1f} m; on camera {100 * d0['on_camera'].mean():.0f}%")
holds = q[~q["go"]]
tm = q.groupby(["match_id", "def_team_id"]).ngroups
print(f"   holds in reach per team per match {len(holds) / tm:.0f}, of which played through {holds['through'].sum() / tm:.1f}")
near = holds[holds["short"] <= 3]
print(f"   holds with 3 m or less to go {len(near) / tm:.0f}, of which played through {near['through'].sum() / tm:.1f}")
