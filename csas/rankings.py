"""Team and player rankings built from the uplift table. Outputs are aggregates only.

Team metrics (as the defending team):
  press_rate       share of opponent possessions pressed (frequency)
  press_effect     mean AIPW score over the team's pressed possessions: value its presses added vs not pressing
  decision_value   mean tau * (pressed - e): pressing more than an average team where pressing helps,
                   and less where it hurts. 0 = league-average decisions; > 0 = smarter choices
  regain_rate / beaten_rate / lb_deterred   disruption vs space-conceded side of the ledger
Player metrics (per active engagement): press_residual (did the press beat an average press in that
context), shrunk toward 0 with empirical Bayes so small samples don't top the table.
"""
import numpy as np
import pandas as pd

from .config import ACTIVE_PRESS, MIN_PLAYER_ENGAGEMENTS, MIN_TEAM_POSSESSIONS, SEASON_MATCHES


def eb_shrink(mean: pd.Series, var: pd.Series, n: pd.Series) -> pd.Series:
    """Normal-normal empirical Bayes: shrink group means toward the pooled mean by their noise."""
    se2 = var / n
    grand = np.average(mean, weights=n)
    tau2 = max(np.var(mean) - se2.mean(), 1e-12)
    return grand + (tau2 / (tau2 + se2)) * (mean - grand)


def match_bootstrap_means(d: pd.DataFrame, value: str, by: str, n_boot: int = 2000, seed: int = 0) -> pd.DataFrame:
    """Mean of `value` per group with a match-block bootstrap SE (whole matches resampled, so possessions
    in the same match, which share opponent and game state, are not treated as independent)."""
    d = d.dropna(subset=[value, by])
    S = d.pivot_table(index="match_id", columns=by, values=value, aggfunc="sum", fill_value=0.0)
    C = d.pivot_table(index="match_id", columns=by, values=value, aggfunc="count", fill_value=0.0)
    W = np.random.default_rng(seed).multinomial(len(S), np.full(len(S), 1 / len(S)), size=n_boot)
    with np.errstate(invalid="ignore", divide="ignore"):
        boot = (W @ S.to_numpy()) / (W @ C.to_numpy())
    return pd.DataFrame({"mean": S.sum() / C.sum(), "se_match": np.nanstd(boot, axis=0, ddof=1),
                         "n": C.sum(), "n_matches": (C > 0).sum()}, index=S.columns)


def season_matches(competition: str) -> float:
    for key, n in SEASON_MATCHES.items():
        if key in str(competition):
            return n
    return np.nan


def att_by_group(u: pd.DataFrame, by: str) -> pd.DataFrame:
    """Doubly-robust effect of pressing on the possessions each group actually pressed, with delta-method SE."""
    def one(s):
        t = s["pressed"].astype(float)
        att = s["psi_att"].sum() / t.sum()
        se = (s["psi_att"] - t * att).std() * np.sqrt(len(s)) / t.sum()
        return pd.Series({"press_effect": att, "press_effect_se": se, "n_pressed": t.sum()})
    return u.groupby(by)[["pressed", "psi_att"]].apply(one)


def team_table(u: pd.DataFrame, team_names: dict) -> pd.DataFrame:
    u = u.assign(dec=u["tau"] * (u["pressed"].astype(float) - u["e"]))
    pressed = u[u["pressed"]]
    g = u.groupby("def_team_id")
    gp = pressed.groupby("def_team_id")
    att = att_by_group(u, "def_team_id")
    t = pd.DataFrame({
        "competition": g["competition"].first(),
        "opp_possessions": g.size(),
        "matches": g["match_id"].nunique(),
        "press_rate": g["pressed"].mean(),
        "expected_press_rate": g["e"].mean(),
        "decision_value": g["dec"].mean(),
        "decision_value_se": g["dec"].std() / np.sqrt(g.size()),
        "press_effect": att["press_effect"],
        "press_effect_se": att["press_effect_se"],
        "def_value_pressed": gp["def_value"].mean(),
        "regain_rate_pressed": gp["regain"].mean(),
        "disrupt_rate_pressed": gp["disrupt"].mean(),
        "force_backward_rate": gp["force_backward"].mean(),
        "beaten_rate": gp["beaten"].mean(),
        "lb_attempted_when_affected": pressed[pressed["lb_option_affected"]].groupby("def_team_id")["lb_option_attempted"].mean(),
        "chain_share": gp["in_chain"].mean(),
        "multi_presser_share": gp["n_pressers"].apply(lambda s: (s >= 2).mean()),
    })
    t = t[t["opp_possessions"] >= MIN_TEAM_POSSESSIONS]
    # Decision value scaled to a season: per-possession value x opponent possessions in a full season.
    # Units are those of v_net (15 s net shot probability), so the total reads roughly as net shots.
    t["decision_value_se_match"] = match_bootstrap_means(u, "dec", "def_team_id")["se_match"]
    per_season = t["opp_possessions"] / t["matches"] * t["competition"].map(season_matches)
    t["season_impact"] = t["decision_value"] * per_season
    t["season_impact_se"] = t["decision_value_se_match"] * per_season
    # eb_shrink takes (mean, unit variance, n); passing var = se^2 and n = 1 shrinks by the SE directly.
    t["press_effect_eb"] = eb_shrink(t["press_effect"], t["press_effect_se"] ** 2, pd.Series(1.0, index=t.index))
    t.insert(0, "team", t.index.map(team_names))
    return t.sort_values("decision_value", ascending=False)


def player_table(obe: pd.DataFrame, u: pd.DataFrame) -> pd.DataFrame:
    """Credit each active engagement with its possession's press_residual and tau."""
    a = obe[obe["event_subtype"].isin(ACTIVE_PRESS)][
        ["match_id", "associated_player_possession_event_id", "player_id", "player_name", "team_id",
         "player_position", "event_subtype", "stop_possession_danger", "reduce_possession_danger",
         "force_backward", "beaten_by_possession"]]
    a = a.merge(u[["match_id", "event_id", "press_residual", "tau", "regain", "competition"]],
                left_on=["match_id", "associated_player_possession_event_id"],
                right_on=["match_id", "event_id"], how="inner")
    g = a.groupby("player_id")
    p = pd.DataFrame({
        "player": g["player_name"].first(),
        "team_id": g["team_id"].agg(lambda s: s.mode().iat[0]),
        "position": g["player_position"].agg(lambda s: s.mode().iat[0]),
        "competition": g["competition"].first(),
        "engagements": g.size(),
        "matches": g["match_id"].nunique(),
        "residual_mean": g["press_residual"].mean(),
        "residual_var": g["press_residual"].var(),
        "mean_tau_when_pressing": g["tau"].mean(),   # does the player choose good moments to press?
        "regain_rate": g["regain"].mean(),
        "danger_stopped_rate": g["stop_possession_danger"].mean(),
        "danger_reduced_rate": g["reduce_possession_danger"].mean(),
        "force_backward_rate": g["force_backward"].mean(),
        "beaten_rate": g["beaten_by_possession"].mean(),
    })
    p["engagements_per_match"] = p["engagements"] / p["matches"]
    p = p[p["engagements"] >= MIN_PLAYER_ENGAGEMENTS]
    p["press_value_eb"] = eb_shrink(p["residual_mean"], p["residual_var"], p["engagements"])
    return p.sort_values("press_value_eb", ascending=False)


def zone_uplift(u: pd.DataFrame, nx: int = 6, ny: int = 4) -> pd.DataFrame:
    """Mean tau by pitch zone (from the attacker's view, attacking left -> right) and phase."""
    z = u.assign(
        zx=pd.cut(u["x_start"], np.linspace(-52.5, 52.5, nx + 1), labels=False, include_lowest=True),
        zy=pd.cut(u["y_start"], np.linspace(-34, 34, ny + 1), labels=False, include_lowest=True),
    )
    return (z.groupby(["zx", "zy"]).agg(tau=("tau", "mean"), press_rate=("pressed", "mean"), n=("tau", "size"))
             .reset_index())
