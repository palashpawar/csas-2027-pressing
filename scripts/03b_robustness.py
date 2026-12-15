"""Robustness checks for the press value model. Is "not pressed" really a choice not to press?

Variants (each refits the cross-fitted uplift model from scratch):
  base           the main model (active press vs none)
  no_one_touch   drop one-touch possessions, which are over before anyone can press
  strict         treatment = pressing / counter_press only; possessions with only pressure /
                 recovery press are dropped so the control stays "no active press"
  proximity      add start-of-possession pressure covariates (time to impact, space constraint,
                 reception difficulty, passing-option ease). These are partly caused by an early press,
                 so this variant over-adjusts: read it as a lower bound on the effect
  placebo        treatment = containment ("other") engagement only, control = no engagement at all,
                 actively pressed possessions dropped. Should be well below the base effect
  regain         outcome = the defence has the next possession, no shot first (0/1), instead of def_value
  shot_prevented outcome = no shot for the attacking team within 15 s (0/1)
  counter_shot   outcome = the defending team gets its own shot within 15 s (0/1): does the press pay
                 through the counterattack? Together with shot_prevented these are the two halves of v_net
                 These two don't use the possession-value model, so they test whether the zone pattern
                 is just its 15 s shot horizon favouring presses near the defence's own goal.
                 Their effects are probabilities, so compare their zone *shape* with base, not the level.
  shot_proximity shot_prevented with the proximity covariates: does shot denial survive adjusting for
                 the pressure the carrier was already under?

Usage: .venv/bin/python scripts/03b_robustness.py [variant ...]   (after 02_build_tables.py)
       e.g. `03b_robustness.py regain shot_prevented` runs base plus those two only
Writes outputs/tables/robustness.csv, robustness_zones.csv (mean model uplift tau by zone) and
robustness_zone_ci.csv (doubly robust zone effect = mean AIPW score, with a match-block bootstrap SE);
aggregates only. A partial run
adds the variant names to the file names, e.g. robustness_zones_regain_shot_prevented.csv.
"""
import sys

import numpy as np
import pandas as pd

import _path  # noqa: F401

from csas import rankings, value
from csas.config import PROCESSED, TABLES

FOCUS_TEAMS = ["Portland Thorns W", "Orlando Pride W"]
PROXIMITY = ("time_to_impact_start_id", "space_constraint_start_id",
             "reception_difficulty_start_id", "passing_option_ease_start_id")
X_BANDS = np.linspace(-52.5, 52.5, 7)

d = pd.read_parquet(PROCESSED / "possessions.parquet")
if "has_strict" not in d:
    raise SystemExit("possessions.parquet predates the robustness flags: rerun scripts/02_build_tables.py first")
names = pd.read_parquet(PROCESSED / "pp.parquet").groupby("team_id")["team_shortname"].first().to_dict()
one_touch = d["one_touch"].astype("boolean").fillna(False).astype(bool)

variants = {  # name: (possessions, extra covariates, outcome)
    "base": (d, (), "def_value"),
    "no_one_touch": (d[~one_touch], (), "def_value"),
    "strict": (d[d["has_strict"] | ~d["pressed"]].assign(pressed=lambda x: x["has_strict"]), (), "def_value"),
    "proximity": (d, PROXIMITY, "def_value"),
    "placebo": (d[~d["pressed"]].assign(pressed=lambda x: x["has_other"]), (), "def_value"),
    "regain": (d, (), "regain"),
    "shot_prevented": (d, (), "shot_prevented"),
    "shot_proximity": (d, PROXIMITY, "shot_prevented"),
    "counter_shot": (d.assign(counter_shot=d["shot_against"]), (), "counter_shot"),
}
wanted = sys.argv[1:]
unknown = set(wanted) - set(variants)
if unknown:
    raise SystemExit(f"unknown variant(s) {sorted(unknown)}; choose from {list(variants)}")
if wanted:  # base always runs first: the rank correlations are against it
    variants = {k: v for k, v in variants.items() if k == "base" or k in wanted}

rows, zones, zone_ci, base_teams = [], [], [], None
for name, (dv, extra, outcome) in variants.items():
    u = value.fit_uplift(dv.reset_index(drop=True), outcome=outcome, extra_num=extra)
    teams = rankings.team_table(u, names).set_index("team")
    if base_teams is None:
        base_teams = teams
    common = teams.index.intersection(base_teams.index)
    row = {
        "variant": name,
        "outcome": outcome,
        "n_possessions": len(u),
        "treated_share": u["pressed"].mean(),
        "ate": u["psi"].mean(),
        "ate_se": u["psi"].std(ddof=1) / np.sqrt(len(u)),
        "share_tau_positive": (u["tau"] > 0).mean(),
        "propensity_clipped_share": ((u["e"] <= value.PROP_CLIP[0]) | (u["e"] >= value.PROP_CLIP[1])).mean(),
        "rank_corr_decision_value": teams.loc[common, "decision_value"].corr(base_teams.loc[common, "decision_value"], method="spearman"),
        "rank_corr_press_effect": teams.loc[common, "press_effect"].corr(base_teams.loc[common, "press_effect"], method="spearman"),
    }
    for t in FOCUS_TEAMS:
        key = t.split()[0].lower()
        if t in teams.index:
            row[f"{key}_decision_z"] = teams.loc[t, "decision_value"] / teams.loc[t, "decision_value_se"]
            row[f"{key}_press_effect"] = teams.loc[t, "press_effect"]
            row[f"{key}_decision_rank"] = int(teams["decision_value"].rank(ascending=False)[t])
    rows.append(row)

    band = pd.cut(u["x_start"], X_BANDS, labels=False, include_lowest=True)
    z = u.groupby(band)["tau"].mean().rename(name)
    zones.append(z)
    ci = rankings.match_bootstrap_means(u.assign(band=band), "psi", "band")
    ci = ci.rename(columns={"mean": "aipw", "se_match": "aipw_se_match"})
    ci.insert(0, "tau_mean", z)
    zone_ci.append(ci.assign(variant=name, outcome=outcome))
    print(f"{name:>14}: ate={row['ate']:+.4f} ± {1.96 * row['ate_se']:.4f}  "
          f"tau>0={row['share_tau_positive']:.2f}  n={row['n_possessions']}")

res = pd.DataFrame(rows)
suffix = "_" + "_".join(wanted) if wanted else ""  # a partial run never overwrites the full tables
res.to_csv(TABLES / f"robustness{suffix}.csv", index=False)
zt = pd.concat(zones, axis=1)
zt.index = [f"x {X_BANDS[i]:.0f} to {X_BANDS[i + 1]:.0f}" for i in zt.index.astype(int)]
zt.to_csv(TABLES / f"robustness_zones{suffix}.csv")
zc = pd.concat(zone_ci)
zc.insert(0, "zone", [f"x {X_BANDS[i]:.0f} to {X_BANDS[i + 1]:.0f}" for i in zc.index.astype(int)])
zc.to_csv(TABLES / f"robustness_zone_ci{suffix}.csv", index=False)

pd.set_option("display.width", 200)
print()
print(res.round(4).T.to_string(header=False))
print("\nMean press uplift by attacker x-position (attacking left -> right):")
print(zt.round(4).to_string())
print("\nDoubly robust zone effect with match-bootstrap 95% interval (outcome variants):")
show = zc[zc["variant"].isin(["base", "regain", "shot_prevented", "shot_proximity", "counter_shot"])]
print(show.assign(lo=show["aipw"] - 1.96 * show["aipw_se_match"], hi=show["aipw"] + 1.96 * show["aipw_se_match"])
      .pivot(index="zone", columns="variant", values=["aipw", "lo", "hi"]).round(4).to_string())
