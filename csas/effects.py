"""Does going pay? Adjusted differences between going and holding, with standard errors clustered by match.

`effect` is the main estimate: a linear regression on everything known when the pass was played. `aipw` is the check
that the answer does not depend on that linear form. Both compare defenders in similar situations; neither can rule
out something the defender saw and the data does not record.
"""
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier, HistGradientBoostingRegressor
from sklearn.model_selection import GroupKFold

GO, HOLD = 2.0, 1.0      # metres per second made up towards the receiving point while the ball travels
STILL = 1.0              # not committed yet: slower than this towards or away from the receiver before release
RUN = 5.0                # m/s: "metres short" = distance left at the touch after running at this speed
REACH = 6.0              # in reach: at most this many metres short
GAP = (3.0, 20.0)        # closer than this is already marking; further is somebody else's player
FAR = (16.0, 35.0, 8.0)  # falsification: this far away, and more than 8 m short

CONTEXT = ["gap", "flight", "gap2", "momentum", "team_push", "block_x", "cover", "goal_side", "mark_dist", "mates10",
           "receiver_vx", "aim_x", "aim_y_abs", "x_start", "pass_len", "ball_speed", "forward", "high_pass",
           "player_targeted_xpass_completion", "since_regain", "lead", "minute_start"]


def decisions(d: pd.DataFrame, go=GO, hold=HOLD, run=RUN, gap=GAP, still=STILL, on_camera=True) -> pd.DataFrame:
    """Eligible passes where an uncommitted defender clearly went or clearly held. In-between is left out."""
    d = d[d["gap"].between(*gap) & (d["momentum"].abs() <= still) & (d["on_camera"] | (not on_camera))]
    d = d.assign(short=d["gap"] - run * d["flight"], go=d["rate"] >= go, aim_y_abs=d["aim_y"].abs(),
                 ball_speed=d["pass_len"] / d["flight"], forward=d["aim_x"] - d["x_start"])
    return d[(d["rate"] >= go) | (d["rate"] <= hold)]


def context(d: pd.DataFrame, teams: bool = False) -> pd.DataFrame:
    X = d[CONTEXT].astype(float)
    X = X.fillna(X.median())
    for c in ["gap", "flight", "momentum", "team_push", "aim_x"]:
        X[c + "_sq"] = X[c] ** 2
    X["gap_x_flight"] = X["gap"] * X["flight"]
    if teams:
        X = X.join([pd.get_dummies(d[c], prefix=c, drop_first=True, dtype=float) for c in ("team_id", "def_team_id")])
    return X


def _effect(d, outcome, X):
    """The difference go - hold, and how far each match pulls it."""
    X = context(d) if X is None else X
    X = X.loc[:, X.std() > 0]
    Z = np.column_stack([d["go"], np.ones(len(d)), (X - X.mean()) / X.std()]).astype(float)
    y = 100 * d[outcome].to_numpy(float)
    A = np.linalg.pinv(Z.T @ Z)
    b = A @ Z.T @ y
    return b[0], pd.Series((y - Z @ b) * (Z @ A[0])).groupby(d["match_id"].to_numpy()).sum()


def _se(pull):
    return np.sqrt((pull ** 2).sum() * len(pull) / (len(pull) - 1))


def effect(d: pd.DataFrame, outcome: str, X: pd.DataFrame | None = None) -> tuple[float, float]:
    """(difference go - hold, SE) in percentage points. Pass an empty X for the unadjusted difference."""
    b, pull = _effect(d, outcome, X)
    return b, _se(pull)


def difference(d1, d2, outcome: str, X1=None, X2=None) -> tuple[float, float]:
    """(effect in d1 - effect in d2, SE). The two groups come from the same matches, so each match's pulls are netted first."""
    (b1, pull1), (b2, pull2) = _effect(d1, outcome, X1), _effect(d2, outcome, X2)
    return b1 - b2, _se(pull1.sub(pull2, fill_value=0))


def aipw(d: pd.DataFrame, outcome: str, folds: int = 5) -> tuple[float, float, float]:
    """Cross-fitted doubly robust version with boosted trees, folds split by match. Also the share of extreme
    propensities: situations where nearly everyone goes or nearly everyone holds."""
    X, t, y = d[CONTEXT].astype(float).to_numpy(), d["go"].to_numpy(), 100 * d[outcome].to_numpy(float)
    g = d["match_id"].to_numpy()
    kw = dict(max_iter=150, learning_rate=0.05, max_leaf_nodes=15, min_samples_leaf=100, random_state=0)
    mu1, mu0, e = (np.empty(len(d)) for _ in range(3))
    for tr, te in GroupKFold(folds).split(X, t, g):
        mu1[te] = HistGradientBoostingRegressor(**kw).fit(X[tr][t[tr]], y[tr][t[tr]]).predict(X[te])
        mu0[te] = HistGradientBoostingRegressor(**kw).fit(X[tr][~t[tr]], y[tr][~t[tr]]).predict(X[te])
        e[te] = HistGradientBoostingClassifier(**kw).fit(X[tr], t[tr]).predict_proba(X[te])[:, 1]
    extreme = ((e < 0.05) | (e > 0.95)).mean()
    e = e.clip(0.05, 0.95)
    psi = mu1 - mu0 + t * (y - mu1) / e - ~t * (y - mu0) / (1 - e)
    s = pd.DataFrame({"psi": psi - psi.mean(), "g": g}).groupby("g")["psi"].sum()
    return psi.mean(), np.sqrt((s ** 2).sum() * len(s) / (len(s) - 1)) / len(d), extreme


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
