"""The review in review_plan.md: does the main result survive its own definitions, is it one defender or the whole team,
and what does going cost? Everything here was added after the main results were seen, so it is exploratory.

Usage: .venv/bin/python scripts/12_review.py            all parts (after 06 and 11), about two minutes
       .venv/bin/python scripts/12_review.py A          one part: A definitions, B team or defender, C the cost of going, D and E follow-ups
Writes outputs/tables/review_*.csv (aggregates only).
"""
import sys

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression

import _path  # noqa: F401

from csas import effects as E
from csas.config import FPS, PROCESSED, TABLES
from csas.outcomes import PROGRESS_M
from csas.routes import routes

EXPLORE, NWSL, WSL = "NWSL exploration", "NWSL held out", "WSL"
LEAGUES = {"NWSL": [NWSL], "WSL": [WSL], "Both": [NWSL, WSL]}
MOVES = ["speed", "toward_aim", "vx", "block_vx", "spread", "line_x", "cover10"]
CLOSE = 3.0


# --- shared helpers -------------------------------------------------------------------------------------------------
def fuller(q):
    """The planned controls plus how everyone was moving at release."""
    M = q[MOVES].astype(float)
    M = M.fillna(M.median())
    return E.context(q).join(M.assign(toward_aim_sq=M["toward_aim"] ** 2, speed_sq=M["speed"] ** 2))


def danger(q):
    """The fuller controls plus the danger she could see in her own lane at release."""
    return fuller(q).join(q[["lane_att", "lane_run", "lane_def", "any_run"]].astype(float))


def fit(y, T, X, match):
    """Least squares of y on the columns of T and the controls X. Coefficients on T and their match-clustered covariance."""
    X = X.loc[:, X.std() > 0]
    Z = np.column_stack([T, np.ones(len(X)), (X - X.mean()) / X.std()]).astype(float)
    A = np.linalg.pinv(Z.T @ Z)
    b = A @ Z.T @ y
    s = pd.DataFrame((y - Z @ b)[:, None] * Z).groupby(np.asarray(match)).sum().to_numpy()
    k, t = len(s), np.atleast_2d(np.asarray(T).T).shape[0]
    return b[:t], (A @ s.T @ s @ A)[:t, :t] * k / (k - 1)


def row(name, league, q, outcome="through", X=None, **more):
    b, se = E.effect(q, outcome, X)
    return {"check": name, "league": league, "n": len(q), "go_share": q["go"].mean(), "effect": b, "se": se,
            "low": b - 1.96 * se, "high": b + 1.96 * se} | more


def by_league(name, q, outcome="through", controls=None, **more):
    return [row(name, l, k, outcome, None if controls is None else controls(k), **more)
            for l, parts in LEAGUES.items() for k in [q[q["split"].isin(parts)]]]


def show(t, value="check"):
    t = t.assign(ci=[f"{b:+.1f} [{l:+.1f}, {h:+.1f}] n={n}" for b, l, h, n in zip(t["effect"], t["low"], t["high"], t["n"])])
    print(t.pivot_table(index=value, columns="league", values="ci", aggfunc="first", sort=False).to_string())


def load():
    d = pd.read_parquet(PROCESSED / "passes.parquet").merge(pd.read_parquet(PROCESSED / "details.parquet"),
                                                          on=["match_id", "event_id"], validate="1:1")
    d["speed"] = np.hypot(d["vx"], d["vy"])
    # how fast she would have closed on the aim by simply carrying on as she was moving at release
    coast = np.hypot(d["dx"] + d["vx"] * d["flight"] - d["aim_x"], d["dy"] + d["vy"] * d["flight"] - d["aim_y"])
    d["coast_rate"] = (d["gap"] - coast) / d["flight"]
    return d


def far_group(d):
    f = E.decisions(d, gap=E.FAR[:2])
    return f[f["short"] > E.FAR[2]]


# --- A. is "go or hold" measured properly? ----------------------------------------------------------------------------
def anticipated(d):
    """Redo the aim, the distance and the reach with a travel time predicted from what can be seen at release."""
    end = pd.read_parquet(PROCESSED / "pp.parquet", columns=["match_id", "event_id", "y_end"])
    d = d.merge(end, on=["match_id", "event_id"], how="left")
    dist = np.hypot(d["recv_x"] - d["x_end"], d["recv_y"] - d["y_end"])
    high = d["high_pass"].astype("boolean").fillna(False).astype(float)
    xp = d["player_targeted_xpass_completion"].fillna(d["player_targeted_xpass_completion"].median())
    Z = np.column_stack([np.ones(len(d)), dist, dist ** 2, high, high * dist, xp])
    plan = (d["split"] == EXPLORE).to_numpy()
    guess = (Z @ np.linalg.lstsq(Z[plan], d.loc[plan, "flight"], rcond=None)[0]).clip(0.5, 3)
    r2 = np.corrcoef(guess[~plan], d.loc[~plan, "flight"])[0, 1] ** 2
    ax, ay = (d[f"recv_{c}"] + (d[f"aim_{c}"] - d[f"recv_{c}"]) / d["flight"] * guess for c in "xy")
    print(f"   travel time predicted at release explains {r2:.0%} of the real one on the test matches")
    return d.assign(flight=guess, gap=np.hypot(d["dx"] - ax, d["dy"] - ay), aim_x=ax, aim_y=ay,
                    pass_len=np.hypot(ax - d["x_end"], ay - d["y_end"]))


def part_a(d):
    q = E.decisions(d)
    q = q[q["short"] <= E.REACH]
    set_, can = q["go"] | (q["rate"] >= -E.HOLD), q["gap"] >= E.GO * q["flight"]
    h = q[q["split"] != EXPLORE]
    print(f"   holds that are really dropping off: {(h.loc[~h['go'], 'rate'] < -E.HOLD).mean():.1%}; "
          f"cases where going was impossible: {(h['gap'] < E.GO * h['flight']).mean():.1%}; "
          f"goes that carrying on would have produced anyway: {(h.loc[h['go'], 'coast_rate'] >= E.GO).mean():.1%}")
    print(f"   speed at release, any direction: median {h['speed'].median():.1f} m/s, quarter above {h['speed'].quantile(.75):.1f}")
    # what going looks like on the pitch: nobody averages 5 m/s from a standing start
    g = h.assign(band=pd.cut(h["short"], [-15, CLOSE, E.REACH], labels=["3 m or less", "3 to 6 m"]), covered=h["gap"] - h["left_m"])
    pace = g.groupby(["band", "go"], observed=True).agg(n=("go", "size"), start_m=("gap", "median"), pass_s=("flight", "median"), speed=("rate", "median"),
                                                       covered_m=("covered", "median"), left_m=("left_real", "median")).reset_index()
    pace.to_csv(TABLES / "review_pace.csv", index=False)
    print(pace.round(1).to_string(index=False))
    early = anticipated(d)
    e = E.decisions(early)
    rows = [
        *by_league("As planned", q),
        *by_league("Go vs set (holds that didn't back off)", q[set_]),
        *by_league("Go vs drop", q[q["go"] | (q["rate"] < -E.HOLD)]),
        *by_league("Going was possible", q[can]),
        *by_league("Movement controls", q, controls=fuller),
        *by_league("RULE: set, possible, movement controls", q[set_ & can], controls=fuller),
        *by_league("Not already carried there", q[q["coast_rate"] < E.GO], controls=fuller),
        *by_league("Slower than 1.5 m/s in any direction", q[q["speed"] < 1.5], controls=fuller),
        *by_league("Travel time predicted at release", e[e["short"] <= E.REACH]),
    ]
    known, far = q[q["gained_before"].notna()], far_group(d)
    checks = []
    for label, keep in (("", lambda k: k), (", slower than 1.5 m/s", lambda k: k[k["speed"] < 1.5]),
                        (", not already carried", lambda k: k[k["coast_rate"] < E.GO])):
        for c_label, c in (("planned controls", None), ("movement controls", fuller)):
            checks += by_league(f"Ground gained before{label}: {c_label}", keep(known), "gained_before", c)
            checks += by_league(f"Too far away{label}: {c_label}", keep(far), "through", c)
    a, f = pd.DataFrame(rows), pd.DataFrame(checks)
    a.to_csv(TABLES / "review_definitions.csv", index=False)
    f.to_csv(TABLES / "review_falsification.csv", index=False)
    show(a), print(), show(f)


# --- B. one defender, or the whole team? ------------------------------------------------------------------------------
def spline(x, knots):
    """Restricted cubic spline: smooth in the middle, straight beyond the outer knots. Four knots, three columns."""
    c = lambda v: np.clip(v, 0, None) ** 3
    k, span = knots, (knots[-1] - knots[0]) ** 2
    cols = [x] + [(c(x - k[j]) - c(x - k[-2]) * (k[-1] - k[j]) / (k[-1] - k[-2])
                   + c(x - k[-1]) * (k[-2] - k[j]) / (k[-1] - k[-2])) / span for j in range(len(k) - 2)]
    return np.column_stack(cols)


class Joint:
    """One model for every distance. Keeps each match's cross-products so that resampling whole matches is instant."""

    def __init__(self, q, controls=E.context):
        X = controls(q)
        X = X.loc[:, X.std() > 0]
        X = ((X - X.mean()) / X.std()).to_numpy(float)
        s = q["short"].to_numpy(float)
        z = (s - s.mean()) / s.std()
        self.q, self.s, self.go = q, s, q["go"].to_numpy(float)
        self.X = np.column_stack([np.ones(len(q)), X, X * z[:, None]])     # controls may matter differently by distance
        self.y = 100 * q["through"].to_numpy(float)
        self.codes, self.matches = pd.factorize(q["match_id"])

    def products(self, basis):
        Z = np.column_stack([self.go[:, None] * basis, self.X])
        k = Z.shape[1]
        ZZ, Zy, yy = np.zeros((len(self.matches), k, k)), np.zeros((len(self.matches), k)), np.zeros(len(self.matches))
        for m in range(len(self.matches)):
            r = self.codes == m
            ZZ[m], Zy[m], yy[m] = Z[r].T @ Z[r], Z[r].T @ self.y[r], self.y[r] @ self.y[r]
        return ZZ, Zy, yy

    @staticmethod
    def solve(P, w):
        ZZ, Zy, yy = P
        A, c = np.tensordot(w, ZZ, 1), w @ Zy
        b = np.linalg.lstsq(A, c, rcond=None)[0]
        return b, w @ yy - 2 * b @ c + b @ A @ b                          # coefficients and squared error


def part_b_curve(d, n_boot=1000):
    """B2 and B3: does the gap fade with distance, and is 3 m a boundary?"""
    every = E.decisions(d, gap=(3, 35))
    far_ids = far_group(d).index
    grid, out, contrast, cuts = np.arange(-4, 16.01, 0.5), [], [], []
    for c_label, controls in (("planned", E.context), ("movement", fuller)):
        for league, parts in LEAGUES.items():
            q = every[every["split"].isin(parts)]
            J = Joint(q, controls)
            knots = np.quantile(J.s, [.05, .35, .65, .95])
            B = np.column_stack([np.ones(len(q)), spline(J.s, knots)])
            G = np.column_stack([np.ones(len(grid)), spline(grid, knots)])
            near, far = J.s <= CLOSE, q.index.isin(far_ids)
            mid = (J.s > CLOSE) & (J.s <= E.REACH) & (q["gap"] <= E.GAP[1]).to_numpy()
            pick = np.vstack([B[near].mean(0), B[mid].mean(0), B[far].mean(0)])
            P = J.products(B)
            rng = np.random.default_rng(0)
            W = rng.multinomial(len(J.matches), np.full(len(J.matches), 1 / len(J.matches)), size=n_boot).astype(float)
            one = np.ones(len(J.matches))
            b = J.solve(P, one)[0][:4]
            boot = np.array([J.solve(P, w)[0][:4] for w in W])
            curve = boot @ G.T
            lo, hi = np.quantile(curve, [.025, .975], axis=0)
            out += [{"controls": c_label, "league": league, "short": g, "effect": e, "low": l, "high": h}
                    for g, e, l, h in zip(grid, G @ b, lo, hi)]
            e3, b3 = pick @ b, boot @ pick.T
            for name, v, dist in (("close, 3 m or less", e3[0], b3[:, 0]), ("3 to 6 m", e3[1], b3[:, 1]), ("too far away", e3[2], b3[:, 2]),
                                  ("close minus 3 to 6 m", e3[0] - e3[1], b3[:, 0] - b3[:, 1]),
                                  ("close minus too far away", e3[0] - e3[2], b3[:, 0] - b3[:, 2])):
                l, h = np.quantile(dist, [.025, .975])
                contrast.append({"controls": c_label, "check": name, "league": league, "n": len(q), "effect": v, "low": l, "high": h})
            if league == "Both" and c_label == "planned":                      # where would the best single cut-off be?
                tries = np.arange(-4, 10.01, 0.5)
                stacks = [J.products(np.column_stack([np.ones(len(q)), J.s <= t])) for t in tries]
                sse = np.array([[J.solve(P_, w)[1] for P_ in stacks] for w in np.vstack([one, W[:300]])])
                best = tries[sse.argmin(axis=1)]
                cuts.append({"best_cutoff": best[0], "low": np.quantile(best[1:], .025), "high": np.quantile(best[1:], .975)})
                fold = rng.permutation(len(J.matches)) % 5                     # which shape predicts matches left out?
                g, f = (q[c].to_numpy(float) for c in ("gap", "flight"))
                shapes = {"no going term": np.zeros((len(q), 1)), "the same at every distance": np.ones((len(q), 1)),
                          "straight line": np.column_stack([np.ones(len(q)), J.s]),
                          "step at 3 m": np.column_stack([np.ones(len(q)), J.s <= 3]),
                          "step at 6 m": np.column_stack([np.ones(len(q)), J.s <= 6]), "curve": B,
                          "distance and travel time apart": np.column_stack([np.ones(len(q)), g, f, g * f]),
                          "distance alone": np.column_stack([np.ones(len(q)), g]), "travel time alone": np.column_stack([np.ones(len(q)), f]),
                          **{f"straight line, {v} m/s": np.column_stack([np.ones(len(q)), g - v * f]) for v in (3, 4, 6)}}
                for name, basis in shapes.items():
                    P_, wrong = J.products(basis), 0.0
                    for k in range(5):
                        beta = J.solve(P_, (fold != k).astype(float))[0]
                        A, c, yy = (np.tensordot((fold == k).astype(float), v, 1) for v in P_)
                        wrong += yy - 2 * beta @ c + beta @ A @ beta
                    cuts.append({"shape": name, "error_per_pass": wrong / len(q)})
    out, contrast, cuts = map(pd.DataFrame, (out, contrast, cuts))
    base = cuts.loc[cuts["shape"] == "no going term", "error_per_pass"].iloc[0]
    cuts["better_than_no_going_%"] = 100 * (1 - cuts["error_per_pass"] / base)
    out.to_csv(TABLES / "review_curve.csv", index=False)
    contrast.to_csv(TABLES / "review_contrast.csv", index=False)
    cuts.to_csv(TABLES / "review_cutoff.csv", index=False)
    for c, t in contrast.groupby("controls", sort=False):
        print(c, "controls"), show(t)
    print(cuts.round(4).to_string(index=False))
    held_out = every[every["split"] != EXPLORE]
    held_out = held_out.assign(league=np.where(held_out["split"] == "WSL", "WSL", "NWSL"), bin=np.floor(held_out["short"]) + 0.5)
    support = held_out.groupby(["league", "bin", "go"]).size().unstack(fill_value=0).rename(columns={False: "held", True: "went"})
    support[support.min(axis=1) >= 20].reset_index().rename(columns={"bin": "short"}).to_csv(TABLES / "review_support.csv", index=False)


def crossing_time(d, pp):
    """Seconds from the touch until the attack controls the ball 10 m past, before losing it. A carry counts from the moment it
    crosses the line, not from when it began. Infinite if it doesn't happen in a possession that starts within 10 s."""
    pp, parts = pp.sort_values("frame_start"), []
    for key, q in d.groupby(["match_id", "period"]):
        g = pp[(pp["match_id"] == key[0]) & (pp["period"] == key[1])]
        start, end, team, xs, xe = (g[c].to_numpy() for c in ("frame_start", "frame_end", "team_id", "x_start", "x_end"))
        t = []
        for f, own, x in zip(q["touch"], q["team_id"], q["aim_x"] + PROGRESS_M):
            lost = start[(start >= f) & (team != own)]
            ok = (start >= f) & (team == own) & (start < (lost[0] if len(lost) else np.inf)) & (start <= f + 10 * FPS)
            a, b = xs[ok], xe[ok]
            with np.errstate(divide="ignore", invalid="ignore"):
                part = np.where(a >= x, 0, np.where(b >= x, (x - a) / (b - a), np.inf))
            when = np.where(np.isfinite(part), start[ok] + np.where(np.isfinite(part), part, 0) * (end[ok] - start[ok]), np.inf)
            t.append((when.min() - f) / FPS if len(when) else np.inf)
        parts.append(pd.Series(t, index=q.index))
    return pd.concat(parts)


def part_b_time(d, pp):
    """B4: when does the gap open, for defenders who could get close and for those who couldn't?"""
    q, far = E.decisions(d), far_group(d)
    groups = {"close, 3 m or less": q[q["short"] <= CLOSE], "3 to 6 m": q[q["short"].between(CLOSE, E.REACH, inclusive="right")], "too far away": far}
    rows = []
    for g, k in groups.items():
        k = k[k["split"] != EXPLORE]
        k = k.assign(t=crossing_time(k, pp))
        assert (k["through"] | (k["t"] > 5)).all(), "crossing times and outcomes disagree"
        for w in range(1, 11):
            k = k.assign(by=k["t"] <= w)
            rows += [r | {"seconds": w, "hold_rate": 100 * k.loc[~k["go"], "by"].mean()} for r in by_league(g, k, "by")]
    t = pd.DataFrame(rows)
    t.to_csv(TABLES / "review_time.csv", index=False)
    both = t[t["league"] == "Both"]
    print(both.assign(ci=[f"{b:+.1f} [{l:+.1f}, {h:+.1f}] of {r:.0f}" for b, l, h, r in zip(both["effect"], both["low"], both["high"], both["hold_rate"])])
          .pivot(index="seconds", columns="check", values="ci").to_string())


def part_b_team(d):
    """B5: her speed towards the aim next to that of teammates too far away to matter."""
    q = E.decisions(d, go=1.5, hold=1.5)                                          # everyone uncommitted, nothing left out
    q = q[(q["short"] <= E.REACH) & (q["away_n"] >= 1)]
    rows = []
    for c_label, controls in (("planned", E.context), ("movement", fuller)):
        for league, parts in LEAGUES.items():
            k = q[q["split"].isin(parts)]
            T = k[["rate", "away_rate"]].to_numpy(float)
            b, V = fit(100 * k["through"].to_numpy(float), T, controls(k), k["match_id"])
            for i, name in enumerate(("nearest defender, per m/s", "teammates 20 m+ away, per m/s")):
                rows.append({"check": f"{name}, {c_label}", "league": league, "n": len(k), "effect": b[i], "low": b[i] - 1.96 * V[i, i] ** .5,
                             "high": b[i] + 1.96 * V[i, i] ** .5, "sd": T[:, i].std()})
    t = pd.DataFrame(rows)
    t.to_csv(TABLES / "review_teammates.csv", index=False)
    show(t), print("   spread (sd, m/s):", t[t["league"] == "Both"]["sd"].round(2).tolist())
    # and as an extra control on the planned comparison
    k = E.decisions(d)
    k = k[(k["short"] <= E.REACH) & (k["away_n"] >= 1)]
    show(pd.DataFrame(by_league("main result, teammates' movement as a control", k, controls=lambda v: E.context(v).join(v["away_rate"]))))


def part_b_balance(d):
    """B6: overlap, balance before and after weighting, an overlap-weighted estimate, and leaving out teams and matches."""
    q = E.decisions(d)
    groups = {"main": q[(q["short"] <= E.REACH) & (q["split"] != EXPLORE)], "far": far_group(d).query("split != @EXPLORE")}
    smd, est, loo = [], [], []
    for g, k in groups.items():
        X = fuller(k).pipe(lambda x: x.loc[:, x.std() > 0])
        X = (X - X.mean()) / X.std()
        t = k["go"].to_numpy()
        e = LogisticRegression(C=1e6, max_iter=2000).fit(X, t).predict_proba(X)[:, 1]
        w = np.where(t, 1 - e, e)                                                 # overlap weights
        base = k[[*E.CONTEXT, *MOVES]].astype(float)
        base = base.fillna(base.median())
        sd = np.sqrt((base[t].var() + base[~t].var()) / 2)
        diff = lambda wt: (np.average(base[t], axis=0, weights=wt[t]) - np.average(base[~t], axis=0, weights=wt[~t])) / sd
        smd.append(pd.DataFrame({"group": g, "raw": diff(np.ones(len(k))), "weighted": diff(w)}).rename_axis("control").reset_index())
        y = 100 * k["through"].to_numpy(float)
        Z = np.column_stack([t, np.ones(len(k))]).astype(float)
        A = np.linalg.inv((Z * w[:, None]).T @ Z)
        b = A @ (Z * w[:, None]).T @ y
        s = pd.DataFrame(((y - Z @ b) * w)[:, None] * Z).groupby(k["match_id"].to_numpy()).sum().to_numpy()
        se = np.sqrt((A @ s.T @ s @ A)[0, 0])
        est.append({"check": f"{g}: overlap-weighted", "league": "Both", "n": len(k), "effect": b[0], "low": b[0] - 1.96 * se, "high": b[0] + 1.96 * se,
                    "extreme": ((e < .05) | (e > .95)).mean(), "e_go_p10": np.quantile(e[t], .1), "e_go_p90": np.quantile(e[t], .9),
                    "e_hold_p10": np.quantile(e[~t], .1), "e_hold_p90": np.quantile(e[~t], .9)})
        for unit, col in (("team", "def_team_id"), ("opponent", "team_id"), ("match", "match_id")):
            r = np.array([E.effect(k[k[col] != u], "through")[0] for u in k[col].unique()])
            loo.append({"group": g, "left_out": unit, "units": len(r), "full": E.effect(k, "through")[0], "min": r.min(), "max": r.max()})
    smd, est, loo = pd.concat(smd), pd.DataFrame(est), pd.DataFrame(loo)
    smd.to_csv(TABLES / "review_balance.csv", index=False)
    est.to_csv(TABLES / "review_overlap.csv", index=False)
    loo.to_csv(TABLES / "review_leave_one_out.csv", index=False)
    print(smd.assign(raw=smd["raw"].abs(), weighted=smd["weighted"].abs()).groupby("group")[["raw", "weighted"]].agg(["max", "median"]).round(3).to_string())
    print(smd[smd["group"] == "main"].assign(a=lambda t: t["raw"].abs()).nlargest(8, "a")[["control", "raw", "weighted"]].round(2).to_string(index=False))
    print(est.round(2).to_string(index=False)), print(loo.round(1).to_string(index=False))


# --- C. what does going cost? -----------------------------------------------------------------------------------------
def part_c(d, pp):
    q = E.decisions(d)
    q = q[q["short"] <= E.REACH]
    rows = []
    for lane in (7.5, 5, 10):
        r = routes(q, pp, lane)
        for name, y in (("her lane", "lane"), ("elsewhere", "elsewhere")):
            for c_label, c in (("planned", None), ("movement", fuller)) if lane == 7.5 else (("planned", None),):
                rows += [x | {"lane_m": lane, "controls": c_label} for x in by_league(f"through {name}, {lane:g} m lane, {c_label}", r, y, c)]
        if lane == 7.5:
            main = r
    for name, y in (("receiver takes it past", "by_receiver"), ("the attacker she left takes it past", "by_mark"), ("anyone else takes it past", "by_other"),
                    ("the attacker she left gets the ball in 5 s", "mark_ball")):
        rows += by_league(name, main, y)
    t = pd.DataFrame(rows)
    h = main[(main["split"] != EXPLORE) & ~main["go"]]
    print("   when she held (both leagues, %):", (100 * h[["through", "lane", "elsewhere", "by_receiver", "by_mark", "by_other", "mark_ball"]].mean()).round(1).to_dict())
    t.to_csv(TABLES / "review_routes.csv", index=False)
    show(t)

    seen = main[main["ball_a5"].notna()]
    m = seen.assign(ground=(seen["ball_a5"] - seen["aim_x"]) / 100)                 # effect() works in hundredths
    g = pd.DataFrame(by_league("ball position 5 s later, meters towards goal", m, "ground") + by_league("the same, movement controls", m, "ground", fuller))
    g.to_csv(TABLES / "review_ground.csv", index=False)
    show(g)

    # when is holding defensible? five things known at release
    MODS = {"covered: a teammate goal-side within 10 m": main["cover10"] > 0, "another attacker within 5 m of her": main["mark_dist"] <= 5,
            "she starts goal-side": main["goal_side"].astype(bool), "central receiver": main["aim_y"].abs() <= 17, "receiver moving towards goal": main["receiver_vx"] > 1}
    rows = []
    for name, flag in MODS.items():
        for league, parts in LEAGUES.items():
            k = main[main["split"].isin(parts)]
            f, go = flag[k.index].to_numpy(float), k["go"].to_numpy(float)
            b, V = fit(100 * k["through"].to_numpy(float), np.column_stack([go * f, go * (1 - f), f]), E.context(k), k["match_id"])
            se = np.sqrt(V[0, 0] + V[1, 1] - 2 * V[0, 1])
            rows.append({"check": name, "league": league, "n": len(k), "share": f.mean(), "with": b[0], "without": b[1], "effect": b[0] - b[1],
                         "low": b[0] - b[1] - 1.96 * se, "high": b[0] - b[1] + 1.96 * se, "p": 2 * _tail(abs(b[0] - b[1]) / se)})
    t = pd.DataFrame(rows)
    both = t[t["league"] == "Both"].sort_values("p")
    holm = np.maximum.accumulate(np.minimum(1, both["p"].to_numpy() * np.arange(len(both), 0, -1)))
    t.loc[both.index, "holm_p"] = holm
    t.to_csv(TABLES / "review_when.csv", index=False)
    show(t), print(t[t["league"] == "Both"][["check", "share", "with", "without", "p", "holm_p"]].round(3).to_string(index=False))


# --- D. follow-ups written after A to C, before running them (the addendum in review_plan.md) ---------------------------
def part_d(d, pp, n_boot=1000):
    q = E.decisions(d)
    q = routes(q[q["short"] <= E.REACH], pp)
    side = np.sign(q["dy"] - q["aim_y"]) * np.sign(q["cross_y"] - q["aim_y"])
    q = q.assign(her_side=q["through"] & (side > 0), other_side=q["through"] & (side <= 0), t=crossing_time(q, pp))
    set_ = lambda k: k[(k["go"] | (k["rate"] >= -E.HOLD)) & (k["gap"] >= E.GO * k["flight"])]
    wide = q[(q["dy"] - q["aim_y"]).abs() >= 2]
    wide[(wide["split"] != EXPLORE) & ~wide["go"]].agg(her=("her_side", "mean"), other=("other_side", "mean")).max(axis=1).mul(100).rename_axis("side").rename(
        "held").to_csv(TABLES / "review_side_rates.csv")
    late = q[q["short"] > CLOSE].assign(by3=lambda k: k["t"] <= 3)
    close = q[q["short"] <= CLOSE].assign(by3=lambda k: k["t"] <= 3)
    far = routes(far_group(d), pp)
    far = far.assign(t=crossing_time(far, pp))
    rows = []
    for name, k, y in (("D1 through on her side", wide, "her_side"), ("D1 through on the other side", wide, "other_side"),
                       ("D3 3 to 6 m short, through within 3 s", late, "by3"), ("D3 3 m or less, through within 3 s", close, "by3"),
                       ("D4 3 m or less, through within 5 s", close, "through"), ("D4 3 m or less, through her lane", close, "lane"),
                       ("D4 3 to 6 m, through her lane", late, "lane"), ("D4 3 to 6 m, through elsewhere", late, "elsewhere"),
                       ("D2 far group, her lane", far, "lane"), ("D2 far group, elsewhere", far, "elsewhere")):
        rows += by_league(f"{name}: planned", k, y) + by_league(f"{name}: movement", k, y, fuller)
        if name[:2] in ("D3", "D4"):
            rows += by_league(f"{name}: strict", set_(k), y, fuller)
    for s in (1, 3, 5):
        k = far[far["go"] | (far["rate"] >= -E.HOLD)]
        rows += by_league(f"D6 far, set only, within {s} s: planned", k.assign(by=k["t"] <= s), "by")
    trees = []
    for name, k, y in (("D2 her lane", q, "lane"), ("D2 elsewhere", q, "elsewhere"), ("D1 her side", wide, "her_side"), ("D1 other side", wide, "other_side"),
                       ("D3 3 to 6 m short, within 3 s", late, "by3"), ("D4 3 m or less, within 5 s", close, "through")):
        for l, parts in LEAGUES.items():
            v = k[k["split"].isin(parts)]
            b, se, _ = E.aipw(v, y)
            trees.append({"check": f"{name}: boosted trees", "league": l, "n": len(v), "go_share": v["go"].mean(), "effect": b, "se": se,
                          "low": b - 1.96 * se, "high": b + 1.96 * se})
    t = pd.DataFrame(rows + trees)
    t.to_csv(TABLES / "review_followups.csv", index=False)
    show(t)

    # relative drop, her lane against elsewhere, whole matches resampled
    k = q[q["split"] != EXPLORE]
    rng, by, rel = np.random.default_rng(0), {m: g for m, g in k.groupby("match_id")}, []
    X = E.context(k).pipe(lambda x: x.loc[:, x.std() > 0])
    Z = np.column_stack([k["go"], np.ones(len(k)), (X - X.mean()) / X.std()]).astype(float)
    pos = {m: np.flatnonzero((k["match_id"] == m).to_numpy()) for m in by}
    Y = 100 * k[["lane", "elsewhere"]].to_numpy(float)
    ZZ = np.array([Z[i].T @ Z[i] for i in pos.values()])
    ZY = np.array([Z[i].T @ Y[i] for i in pos.values()])
    H = np.array([Y[i][~k["go"].to_numpy()[i]].sum(0) for i in pos.values()])
    N = np.array([(~k["go"].to_numpy()[i]).sum() for i in pos.values()])
    for w in np.vstack([np.ones(len(by)), rng.multinomial(len(by), np.full(len(by), 1 / len(by)), size=n_boot)]):
        b = np.linalg.lstsq(np.tensordot(w, ZZ, 1), np.tensordot(w, ZY, 1), rcond=None)[0][0]
        rel.append(100 * b / (w @ H / (w @ N)))
    rel = np.array(rel)
    rel = np.column_stack([rel, rel[:, 0] - rel[:, 1]])
    lo, hi = np.quantile(rel[1:], [.025, .975], axis=0)
    r = pd.DataFrame({"check": ["relative change, her lane, %", "relative change, elsewhere, %", "difference"], "effect": rel[0], "low": lo, "high": hi})
    r.to_csv(TABLES / "review_relative.csv", index=False)
    print(r.round(1).to_string(index=False))


# --- E. does she hold because danger is coming down her lane? (second addendum) ----------------------------------------
def part_e(d, pp):
    q = E.decisions(d)
    q = routes(q[q["short"] <= E.REACH], pp)
    side = np.sign(q["dy"] - q["aim_y"]) * np.sign(q["cross_y"] - q["aim_y"])
    q = q.assign(her_side=q["through"] & (side > 0), other_side=q["through"] & (side <= 0))
    wide, close, far = q[(q["dy"] - q["aim_y"]).abs() >= 2], q[q["short"] <= CLOSE], routes(far_group(d), pp)
    h = q[q["split"] != EXPLORE]
    print("   goes when an attacker is ahead in her lane, and when not:", (100 * h.groupby(h["lane_att"] > 0)["go"].mean()).round(0).to_dict(),
          "| through her lane when she held:", (100 * h[~h["go"]].groupby(h["lane_att"] > 0)["lane"].mean()).round(0).to_dict())
    print("   her side when she held", (100 * wide.loc[~wide["go"] & (wide["split"] != EXPLORE), ["her_side", "other_side"]].mean()).round(1).to_dict())
    rows = []
    for name, k, y in (("main result", q, "through"), ("her side", wide, "her_side"), ("other side", wide, "other_side"), ("her lane", q, "lane"),
                       ("elsewhere", q, "elsewhere"), ("3 m or less", close, "through"), ("ground gained before", q[q["gained_before"].notna()], "gained_before"),
                       ("too far away", far, "through"), ("too far away, her lane", far, "lane")):
        for c_label, c in (("planned", None), ("movement", fuller), ("movement and danger in her lane", danger)):
            rows += by_league(f"{name}: {c_label}", k, y, c)
    t = pd.DataFrame(rows)
    t.to_csv(TABLES / "review_danger.csv", index=False)
    show(t)


def _tail(z):
    from math import erfc, sqrt
    return 0.5 * erfc(z / sqrt(2))


if __name__ == "__main__":
    pd.set_option("display.width", 250), pd.set_option("display.max_colwidth", 70)
    parts = sys.argv[1:] or ["A", "B1", "B2", "B3", "B4", "C", "D", "E"]
    d = load()
    pp = pd.read_parquet(PROCESSED / "pp.parquet", columns=["match_id", "period", "frame_start", "frame_end", "team_id", "player_id", "x_start", "y_start", "x_end", "y_end"]) if {"B2", "C", "D", "E"} & set(parts) else None
    for p, (title, run) in {"A": ("A. Definitions and falsification checks", lambda: part_a(d)), "B1": ("B. Fade with distance", lambda: part_b_curve(d)),
                            "B2": ("B. When the gap opens", lambda: part_b_time(d, pp)), "B3": ("B. Teammates too far away to matter", lambda: part_b_team(d)),
                            "B4": ("B. Balance and influence", lambda: part_b_balance(d)), "C": ("C. What going costs", lambda: part_c(d, pp)),
                            "D": ("D. Follow-ups, written after A to C", lambda: part_d(d, pp)),
                            "E": ("E. Danger in her lane", lambda: part_e(d, pp))}.items():
        if p in parts:
            print(f"\n{title}"), run()
