"""Our own possession value, used because this delivery has no possession_epv_* columns.

For each player possession at frame t we label, from what actually happened next:
  shot_for    the team in possession has a possession ending in a shot within HORIZON of t (same period)
  shot_against the other team does
Two cross-fitted classifiers (folds grouped by match) predict these from the state at possession start.
V_net = P(shot_for) - P(shot_against) is the net value of the state for the team in possession, the same
quantity SkillCorner's EPV fields would have given (P(score) - P(concede)), with shots in place of goals.
"""
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.model_selection import GroupKFold

from .config import FPS

HORIZON_FRAMES = 15 * FPS

STATE_NUM = ["x_start", "y_start", "n_opponents_ahead_start", "n_teammates_ahead_start",
             "last_defensive_line_height_start", "n_passing_options_at_start", "n_passing_options_ahead_at_start"]
STATE_CAT = ["team_in_possession_phase_type", "third_start", "channel_start", "start_type"]


def future_shot_labels(pp: pd.DataFrame) -> pd.DataFrame:
    """shot_for / shot_against within HORIZON_FRAMES after each possession's start."""
    out = pd.DataFrame(index=pp.index, data={"shot_for": False, "shot_against": False})
    for _, g in pp.groupby(["match_id", "period"], sort=False):
        g = g.sort_values("frame_start")
        shots = g[g["end_type"] == "shot"]
        if shots.empty:
            continue
        sf, st = shots["frame_end"].to_numpy(), shots["team_id"].to_numpy()
        f0 = g["frame_start"].to_numpy()[:, None]
        in_window = (sf[None, :] >= f0) & (sf[None, :] <= f0 + HORIZON_FRAMES)
        same = st[None, :] == g["team_id"].to_numpy()[:, None]
        out.loc[g.index, "shot_for"] = (in_window & same).any(axis=1)
        out.loc[g.index, "shot_against"] = (in_window & ~same).any(axis=1)
    return out


def _state(pp: pd.DataFrame) -> pd.DataFrame:
    X = pp[STATE_NUM].astype(float).copy()
    for c in STATE_CAT:
        X[c] = pp[c].astype("category")
    return X


def _clf():
    return HistGradientBoostingClassifier(max_iter=300, learning_rate=0.05, max_leaf_nodes=31,
                                          min_samples_leaf=200, l2_regularization=1.0,
                                          categorical_features="from_dtype", random_state=0)


def add_possession_value(pp: pd.DataFrame, n_folds: int = 5) -> pd.DataFrame:
    """Adds shot_for, shot_against, p_shot_for, p_shot_against and v_net (all at possession start)."""
    pp = pp.copy()
    pp[["shot_for", "shot_against"]] = future_shot_labels(pp)
    X = _state(pp)
    groups = pp["match_id"].to_numpy()
    n_folds = min(n_folds, pp["match_id"].nunique())
    for label in ["shot_for", "shot_against"]:
        y = pp[label].to_numpy()
        pred = np.full(len(pp), np.nan)
        for train, test in GroupKFold(n_splits=n_folds).split(X, y, groups):
            pred[test] = _clf().fit(X.iloc[train], y[train]).predict_proba(X.iloc[test])[:, 1]
        pp["p_" + label] = pred
    pp["v_net"] = pp["p_shot_for"] - pp["p_shot_against"]
    return pp
