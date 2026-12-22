"""Numbers the report quotes that are not in the planned tables. Parts 1 and 3 were added AFTER the
held-out results were seen, so they are exploratory.

Usage: .venv/bin/python scripts/09_after_the_fact.py   (after 06; prints aggregates only)
"""
import numpy as np
import pandas as pd

import _path  # noqa: F401

from csas import effects as E, measure

d0 = measure.load(measure.PASSES)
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

leagues = (q[q["split"] == s] for s in ("NWSL held out", "WSL"))
print(f"   NWSL minus WSL: {ci(E.difference(*leagues, 'through'))}")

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

print("3. How strong would something unmeasured have to be? (Cinelli & Hazlett 2020, all held-out, in reach)")
LABEL = {"gap": "distance", "flight": "travel time", "momentum": "already moving", "team_push": "team already pressing", "aim_x": "pitch position"}


def rss(y, Z):
    return ((y - Z @ np.linalg.lstsq(Z, y, rcond=None)[0]) ** 2).sum()


def hidden_factor(k):
    """What the main estimate becomes if a hidden factor were as strong as each control, and twice and three times that."""
    X = E.context(k)
    X = ((X - X.mean()) / X.std()).assign(const=1.0)
    y, t, XX = 100 * k["through"].to_numpy(float), k["go"].to_numpy(float), X.to_numpy()
    est, se = E.effect(k, "through")
    dof = len(k) - XX.shape[1] - 1
    full_y, full_t = rss(y, np.column_stack([t, XX])), rss(t, XX)
    f = abs(est) * np.sqrt(full_t / full_y)                       # partial f of going with the outcome
    rv = (np.sqrt(f ** 4 + 4 * f ** 2) - f ** 2) / 2
    rows = []
    for c in E.CONTEXT:
        rest = X.drop(columns=[c] + [s for s in (c + "_sq", "gap_x_flight") if s in X and (s != "gap_x_flight" or c in ("gap", "flight"))]).to_numpy()
        rt = 1 - full_t / rss(t, rest)                            # share of going the control explains, given the rest
        ry = 1 - full_y / rss(y, np.column_stack([t, rest]))      # share of the outcome, given going and the rest
        for times in (1, 2, 3):
            dz = times * rt / (1 - rt)
            zx = times * rt ** 2 / ((1 - times * rt) * (1 - rt))
            yz = ((np.sqrt(times) + np.sqrt(zx)) / np.sqrt(1 - zx)) ** 2 * ry / (1 - ry)
            bias = np.sqrt(yz * dz / (1 - dz)) * np.sqrt(full_y / full_t)
            rows.append({"control": LABEL.get(c, c), "times": times, "going": rt, "outcome": ry, "left": est + bias,
                         "high": est + bias + 1.96 * se * np.sqrt((1 - yz) / (1 - dz) * dof / (dof - 1))})
    return est, rv, pd.DataFrame(rows)


est, rv, table = hidden_factor(q)
print(f"   to erase {est:+.1f} points it would need to explain {100 * rv:.1f}% of what's left in both going and being played through")
top = table[table["times"] == 1].sort_values("left", ascending=False).head(6)
print((top.assign(going=100 * top["going"], outcome=100 * top["outcome"]).round(2)).to_string(index=False))
worst = top["control"].iloc[0]
print(table[table["control"] == worst][["control", "times", "left", "high"]].round(2).to_string(index=False))
