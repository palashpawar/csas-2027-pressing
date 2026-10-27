"""Press value model: does pressing this possession, in this context, help the defence?

Cross-fitted (folds grouped by match) gradient-boosted models give, for each possession:
  mu1(x)  expected def_value if pressed       mu0(x)  expected def_value if not pressed
  e(x)    propensity: P(pressed | x)          tau(x) = mu1 - mu0, the context-specific press uplift
and the doubly-robust (AIPW) score psi, whose mean over any group is an estimate of the average effect
of pressing for that group.
"""
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier, HistGradientBoostingRegressor
from sklearn.model_selection import GroupKFold

from .features import CAT_COVARIATES, design_matrix

PROP_CLIP = (0.02, 0.98)


def _reg():
    return HistGradientBoostingRegressor(max_iter=300, learning_rate=0.05, max_leaf_nodes=31,
                                         min_samples_leaf=200, l2_regularization=1.0,
                                         categorical_features="from_dtype", random_state=0)


def _clf():
    return HistGradientBoostingClassifier(max_iter=300, learning_rate=0.05, max_leaf_nodes=31,
                                          min_samples_leaf=200, l2_regularization=1.0,
                                          categorical_features="from_dtype", random_state=0)


def _as_categorical(X: pd.DataFrame) -> pd.DataFrame:
    X = X.copy()
    for c in CAT_COVARIATES:
        X[c] = X[c].astype("category")
    return X


def fit_uplift(d: pd.DataFrame, outcome: str = "def_value", n_folds: int = 5, extra_num: tuple = ()) -> pd.DataFrame:
    X = _as_categorical(design_matrix(d, extra_num))
    t = d["pressed"].to_numpy()
    y = d[outcome].astype(float).to_numpy()
    groups = d["match_id"].to_numpy()

    mu0, mu1, e = (np.full(len(d), np.nan) for _ in range(3))
    n_folds = min(n_folds, d["match_id"].nunique())
    for train, test in GroupKFold(n_splits=n_folds).split(X, y, groups):
        tr1, tr0 = train[t[train]], train[~t[train]]
        mu1[test] = _reg().fit(X.iloc[tr1], y[tr1]).predict(X.iloc[test])
        mu0[test] = _reg().fit(X.iloc[tr0], y[tr0]).predict(X.iloc[test])
        e[test] = _clf().fit(X.iloc[train], t[train]).predict_proba(X.iloc[test])[:, 1]

    e = np.clip(e, *PROP_CLIP)
    out = d.copy()
    out["mu0"], out["mu1"], out["e"] = mu0, mu1, e
    out["tau"] = mu1 - mu0
    out["psi"] = out["tau"] + t * (y - mu1) / e - (~t) * (y - mu0) / (1 - e)
    # Numerator of the doubly-robust effect on the pressed (ATT); sum over a group / its press count.
    out["psi_att"] = t * (y - mu0) - (~t) * e / (1 - e) * (y - mu0)
    # Residual of a press against what an average press would have produced here: the executor's credit.
    out["press_residual"] = np.where(t, y - mu1, np.nan)
    return out


def robustness(d: pd.DataFrame) -> dict:
    """Average press effect on the hard outcomes, which don't depend on the possession-value model."""
    res = {}
    for name, col in [("regain", "regain"), ("shot_prevented", "shot_prevented")]:
        u = fit_uplift(d, outcome=col)
        res[f"ate_{name}"] = float(u["psi"].mean())
        res[f"ate_{name}_se"] = float(u["psi"].std(ddof=1) / np.sqrt(len(u)))
    return res


def diagnostics(u: pd.DataFrame) -> dict:
    """Overlap and calibration checks worth reporting alongside the results."""
    t = u["pressed"]
    return {
        "n_matches": int(u["match_id"].nunique()),
        "n_possessions": int(len(u)),
        "press_rate": float(t.mean()),
        "ate_aipw": float(u["psi"].mean()),
        "ate_aipw_se": float(u["psi"].std(ddof=1) / np.sqrt(len(u))),
        "naive_diff": float(u.loc[t, "def_value"].mean() - u.loc[~t, "def_value"].mean()),
        "share_tau_positive": float((u["tau"] > 0).mean()),
        "propensity_clipped_share": float(((u["e"] <= PROP_CLIP[0]) | (u["e"] >= PROP_CLIP[1])).mean()),
        "mu1_mae_pressed": float((u.loc[t, "def_value"] - u.loc[t, "mu1"]).abs().mean()),
        "mu0_mae_unpressed": float((u.loc[~t, "def_value"] - u.loc[~t, "mu0"]).abs().mean()),
    }
