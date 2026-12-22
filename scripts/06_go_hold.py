"""Go or hold while the pass travels: the whole analysis in analysis_plan.md, league by league.

Usage: .venv/bin/python scripts/06_go_hold.py            (after 01 with --tracking and 02)
       .venv/bin/python scripts/06_go_hold.py --rebuild  re-measure every match instead of using the saved table
Writes data/processed/passes.parquet (row level, git-ignored) and outputs/tables/go_*.csv (aggregates only).
The saved table is rebuilt by itself when the measuring code has changed. Only the matches in matches_used.json are ever used.
"""
import json
import sys

import numpy as np
import pandas as pd

import _path  # noqa: F401

from csas import api, effects as E, measure
from csas.config import PROCESSED, RAW, TABLES
from csas.tracking import tracking_file

EXPLORE, NWSL, WSL = "NWSL exploration", "NWSL held out", "WSL"
PP = ["match_id", "event_id", "period", "frame_start", "frame_end", "team_id", "def_team_id", "player_id", "start_type",
      "end_type", "pass_outcome", "player_targeted_id", "attacking_side", "x_start", "x_end", "y_start", "y_end", "high_pass", "minute_start",
      "player_targeted_xpass_completion", "team_score", "opponent_team_score", "team_in_possession_phase_type",
      "competition"]

d0 = None if "--rebuild" in sys.argv else measure.load(measure.PASSES, needed=False)
if d0 is None:
    pp = pd.read_parquet(PROCESSED / "pp.parquet", columns=PP)
    ids = [m for m in pp["match_id"].unique() if tracking_file(m)]
    ids = sum(api.report_matches(ids), []) or ids            # the test's made-up matches aren't on the list
    d0 = measure.measure(pp, ids)
    explore = set(json.loads((RAW / "tracking_sample.json").read_text()))
    d0["split"] = np.where(d0["match_id"].isin(explore), EXPLORE,
                           np.where(d0["competition"].str.contains("NWSL"), NWSL, WSL))
    measure.save(d0, measure.PASSES)
    print(f"measured {len(d0)} completed passes in {len(ids)} matches")

d = E.decisions(d0)
reach = d["short"] <= E.REACH
far = E.decisions(d0, gap=E.FAR[:2])
far = far[far["short"] > E.FAR[2]]
TESTS = {
    "H1 in reach: played through": (d[reach], "through"),
    "H2 out of reach: played through": (d[~reach], "through"),
    "H3 own third, in reach: shot against": (d[reach & (d["aim_x"] > 17.5)], "shot_against"),
    "Falsification 1: ground gained before the pass": (d[reach & d["gained_before"].notna()], "gained_before"),
    "The same, first version": (d[reach & d["gained_before_old"].notna()], "gained_before_old"),
    "Falsification 2: too far away, played through": (far, "through"),
    "Reported only, in reach: ball won": (d[reach], "won"),
}
SPLITS = {EXPLORE: [EXPLORE], NWSL: [NWSL], WSL: [WSL], "All held out": [NWSL, WSL]}

rows = []
for split, parts in SPLITS.items():
    for test, (q, y) in TESTS.items():
        q = q[q["split"].isin(parts)]
        if q["match_id"].nunique() < 10:
            continue
        raw, raw_se = E.effect(q, y, pd.DataFrame(index=q.index))
        b, se = E.effect(q, y)
        a, a_se, extreme = E.aipw(q, y)
        rows.append({"split": split, "test": test, "matches": q["match_id"].nunique(), "n": len(q),
                     "go_share": q["go"].mean(), "hold_rate": 100 * q.loc[~q["go"], y].mean(), "raw": raw,
                     "raw_se": raw_se, "effect": b, "se": se, "doubly_robust": a, "dr_se": a_se, "extreme": extreme})
res = pd.DataFrame(rows)
res.to_csv(TABLES / "go_tests.csv", index=False)

bins = pd.cut(d["short"], [-15, 0, 3, 6, 9, 16])
curve = []
for split, parts in SPLITS.items():
    for b, q in d[d["split"].isin(parts)].groupby(bins, observed=True):
        if q["go"].sum() >= 100 and (~q["go"]).sum() >= 100:
            m, se = E.effect(q, "through")
            curve.append({"split": split, "from": b.left, "to": b.right, "n": len(q), "effect": m, "se": se})
pd.DataFrame(curve).to_csv(TABLES / "go_curve.csv", index=False)

# Sensitivity, on every held-out match. Each line changes one choice from the plan.
h0 = d0[d0["split"] != EXPLORE]
spot = h0.assign(gap=h0["spot_gap"], rate=h0["spot_rate"], aim_x=h0["spot_x"], aim_y=h0["spot_y"])
VARIANTS = {
    "As planned": (E.decisions(h0), E.REACH),
    "Go at least 3 m/s": (E.decisions(h0, go=3), E.REACH),
    "Every pass: go at 1.5 m/s or more": (E.decisions(h0, go=1.5, hold=1.5), E.REACH),
    "Running speed 4 m/s": (E.decisions(h0, run=4), E.REACH),
    "Running speed 6 m/s": (E.decisions(h0, run=6), E.REACH),
    "In reach means 3 m or less short": (E.decisions(h0), 3),
    "Already moving, up to 2 m/s": (E.decisions(h0, still=2), E.REACH),
    "Off-camera players included": (E.decisions(h0, on_camera=False), E.REACH),
    "Real receiving point, not the aim": (E.decisions(spot), E.REACH),
}
sens = []
for name, (q, cut) in VARIANTS.items():
    q = q[q["short"] <= cut]
    sens.append((name, len(q), *E.effect(q, "through")))
q = E.decisions(h0)
q = q[q["short"] <= E.REACH]
sens.append(("Team and opponent fixed effects", len(q), *E.effect(q, "through", E.context(q, teams=True))))
sens.append(("Controlling for the next two defenders", len(q), *E.effect(q, "through", E.context(q).join(q["others_rate"]))))
for w, m, when in [(3, 10, "cross_s"), (8, 10, "cross_s"), (5, 5, "cross5_s"), (5, 15, "cross15_s")]:
    sens.append((f"Played through: {m} m within {w} s", len(q), *E.effect(q.assign(by=q[when] <= w), "by")))
sens = pd.DataFrame(sens, columns=["variant", "n", "effect", "se"])
sens.to_csv(TABLES / "go_sensitivity.csv", index=False)

pd.set_option("display.width", 250)
pd.set_option("display.max_colwidth", 60)
ci = lambda b, se: [f"{m:+.1f} [{m - 1.96 * s:+.1f}, {m + 1.96 * s:+.1f}]" for m, s in zip(b, se)]
show = res.assign(main=ci(res["effect"], res["se"]), check=ci(res["doubly_robust"], res["dr_se"]))
for split, t in show.groupby("split", sort=False):
    print(f"\n{split}")
    print(t[["test", "matches", "n", "go_share", "hold_rate", "raw", "main", "check", "extreme"]].round(2).to_string(index=False))
pairs = {s: [q[q["split"].isin(parts)] for q in (d[reach], d[~reach])] for s, parts in SPLITS.items()}
h2 = pd.DataFrame({s: E.difference(*p, "through") for s, p in pairs.items()}, index=["difference", "se"]).T
h2.to_csv(TABLES / "go_h2.csv", index_label="split")
print("\nH2, in reach minus out of reach: " + "; ".join(f"{s} {c}" for s, c in zip(h2.index, ci(h2["difference"], h2["se"]))))
print("\nSensitivity, all held-out matches\n" + sens.assign(effect=ci(sens["effect"], sens["se"]))[["variant", "n", "effect"]].to_string(index=False))
