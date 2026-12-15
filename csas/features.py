"""Build the possession-level analysis table.

One row = one opponent player possession (the defending team's decision point).
  treatment  pressed   : at least one active on-ball engagement (pressing / pressure / counter / recovery press)
  outcome    def_value : drop in the attacking team's net possession value v_net (P(shot for) - P(shot against)
                         within 15 s, see possession_value.py) from the start of this possession to the start
                         of the next one, so positive = good for the defence
  robustness regain (the defence has the next possession, and this one did not end in a shot),
             shot_for (attacker shot within 15 s of possession start)
  covariates X         : context known at possession start, chosen to be unaffected by the press itself
"""
import numpy as np
import pandas as pd

from .config import ACTIVE_PRESS, STRICT_PRESS, NEXT_PP_MAX_GAP_FRAMES
from .possession_value import add_possession_value

NUM_COVARIATES = [
    "x_start", "y_start", "minute_start", "p_shot_for", "p_shot_against",
    "n_opponents_ahead_start", "n_teammates_ahead_start", "last_defensive_line_height_start",
    "n_passing_options_at_start", "n_passing_options_ahead_at_start", "score_diff",
]
CAT_COVARIATES = [
    "team_in_possession_phase_type", "third_start", "channel_start", "player_in_possession_position",
    "start_type", "game_state", "period",
]
EXCLUDED_PHASES = {"set_play"}


def _next_possession(pp: pd.DataFrame) -> pd.DataFrame:
    """next_team, and next_v_net: the attacking team's v_net at its start (flipped if possession changed).
    next_v_net is NaN when there is no next possession within NEXT_PP_MAX_GAP_FRAMES (end of period, long stoppage)."""
    pp = pp.sort_values(["match_id", "period", "frame_start"])
    g = pp.groupby(["match_id", "period"], sort=False)
    nxt_v = g["v_net"].shift(-1)
    nxt_team = g["team_id"].shift(-1)
    gap = g["frame_start"].shift(-1) - pp["frame_end"]
    nxt_net = np.where(nxt_team == pp["team_id"], nxt_v, -nxt_v)
    usable = nxt_team.notna() & (gap <= NEXT_PP_MAX_GAP_FRAMES)
    return pd.DataFrame({"next_team": nxt_team, "next_v_net": np.where(usable, nxt_net, np.nan)}, index=pp.index)


def engagement_summary(obe: pd.DataFrame) -> pd.DataFrame:
    """Per possession: was it pressed, by how many, what kind, and what the press flags say."""
    o = obe.copy()
    o["active"] = o["event_subtype"].isin(ACTIVE_PRESS)
    a = o[o["active"]]
    key = "associated_player_possession_event_id"
    agg = a.groupby(["match_id", key]).agg(
        n_pressers=("player_id", "nunique"),
        first_press_type=("event_subtype", "first"),
        in_chain=("pressing_chain", "max"),
        force_backward=("force_backward", "max"),
        beaten=("beaten_by_possession", "max"),
        beaten_movement=("beaten_by_movement", "max"),
        lb_option_affected=("affected_line_breaking_passing_option_id", lambda s: s.notna().any()),
        lb_option_attempted=("affected_line_breaking_passing_option_attempted", "max"),
        press_dist_min=("interplayer_distance_min", "min"),
    ).reset_index()
    o["strict"] = o["event_subtype"].isin(STRICT_PRESS)
    o["containment"] = o["event_subtype"] == "other"
    any_obe = o.groupby(["match_id", key]).agg(
        n_engagements=("event_subtype", "size"),
        has_strict=("strict", "any"),      # team-press types only, for the stricter treatment
        has_other=("containment", "any"),  # containment engagements, for the placebo
    ).reset_index()
    return agg.merge(any_obe, on=["match_id", key], how="outer")


def possession_table(pp: pd.DataFrame, obe: pd.DataFrame) -> pd.DataFrame:
    # Value every possession (set plays included, so restarts can be the "next" possession), then filter.
    v = add_possession_value(pp)
    v = v.join(_next_possession(v))
    d = v[~v["team_in_possession_phase_type"].isin(EXCLUDED_PHASES)].copy()
    d["score_diff"] = d["team_score"] - d["opponent_team_score"]
    d["def_value"] = -(d["next_v_net"] - d["v_net"])
    # From the next possession, not end_type: an intercepted pass ends as "pass", so end_type misses it.
    d["regain"] = (d["next_team"] != d["team_id"]) & (d["end_type"] != "shot")
    d["shot_prevented"] = ~d["shot_for"]  # attacker did not shoot within 15 s

    eng = engagement_summary(obe).rename(columns={"associated_player_possession_event_id": "event_id"})
    # The CSV shares one column set across event types, so possessions carry empty OBE-only columns too.
    d = d.drop(columns=[c for c in eng.columns if c in d.columns and c not in ("match_id", "event_id")])
    d = d.merge(eng, on=["match_id", "event_id"], how="left").copy()  # copy de-fragments the wide frame
    d["pressed"] = d["n_pressers"].fillna(0) > 0
    d["n_pressers"] = d["n_pressers"].fillna(0).astype(int)
    for c in ["has_strict", "has_other", "in_chain", "force_backward", "beaten", "beaten_movement", "lb_option_affected", "lb_option_attempted"]:
        d[c] = d[c].astype("boolean").fillna(False).astype(bool)

    return d.dropna(subset=["def_value"]).reset_index(drop=True)


def design_matrix(d: pd.DataFrame, extra_num: tuple = ()) -> pd.DataFrame:
    X = d[NUM_COVARIATES + list(extra_num)].astype(float).copy()
    for c in CAT_COVARIATES:
        X[c] = d[c].astype("category").cat.codes  # HistGradientBoosting treats these as categorical
    return X
