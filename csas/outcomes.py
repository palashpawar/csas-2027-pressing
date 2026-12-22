"""What happens after the first touch, and one thing that happened before the pass. See corrections.md, 1 and 2."""
import numpy as np
import pandas as pd

from .config import FPS

WINDOW_S = 5             # ball won / played through
PROGRESS_M = 10          # played through: controlled this far beyond where the receiver was heading at release
OTHER_M = (5, 15)        # the same for the sensitivity checks
SHOT_S = 15              # shots, either team
LONGEST_S = 10           # crossings later than this aren't looked for


def control(pp: pd.DataFrame, frames: dict) -> pd.DataFrame:
    """Who was on the ball and where, at every frame of every possession in one match. The attack goes towards +x.

    Positions are the tracked position of the player in possession. Where a frame is missing, the known positions on either
    side are joined with a straight line; the event data's start and end points are known positions too.
    """
    parts = []
    for r in pp.sort_values(["period", "frame_start"]).itertuples(index=False):
        s = 1.0 if r.attacking_side == "left_to_right" else -1.0
        t = np.arange(r.frame_start, r.frame_end + 1)
        known = {r.frame_start: (r.x_start, r.y_start), r.frame_end: (r.x_end, r.y_end)}
        for f in t:
            if f in frames and r.player_id in frames[f]["players"]:
                x, y = frames[f]["players"][r.player_id]
                known[f] = (x * s, y * s)
        at = sorted(f for f in known if known[f][0] == known[f][0])          # drop missing coordinates
        x, y = (np.interp(t, at, [known[f][i] for f in at]) if at else np.full(len(t), np.nan) for i in (0, 1))
        parts.append(pd.DataFrame({"period": r.period, "frame": t, "team_id": r.team_id, "player_id": r.player_id, "x": x, "y": y}))
    return pd.concat(parts, ignore_index=True)


def crossings(d: pd.DataFrame, ball: pd.DataFrame, progress_m=PROGRESS_M) -> pd.DataFrame:
    """The first frame in which the attack controls the ball progress_m or more beyond the aim, before the other team has it.

    cross_s   seconds from the touch to that frame; infinite if it doesn't come within LONGEST_S
    cross_y   where the ball crossed the line on the way there; cross_by: who was on it at that frame
    """
    out = pd.DataFrame({"cross_s": np.inf, "cross_y": np.nan, "cross_by": np.nan}, index=d.index)
    for period, q in d.groupby("period"):
        g = ball[ball["period"] == period]
        frame, team, who, x, y = (g[c].to_numpy() for c in ("frame", "team_id", "player_id", "x", "y"))
        for i, touch, own, line in zip(q.index, q["touch"], q["team_id"], q["aim_x"] + progress_m):
            a, b = np.searchsorted(frame, touch), np.searchsorted(frame, touch + LONGEST_S * FPS, side="right")
            theirs = np.flatnonzero(team[a:b] != own)
            if len(theirs):
                b = a + np.searchsorted(frame[a:b], frame[a + theirs[0]])    # strictly before they have it
            hit = np.flatnonzero(x[a:b] >= line)
            if len(hit):
                k = a + hit[0]
                w = 1.0 if k == a else (line - x[k - 1]) / (x[k] - x[k - 1])
                at = y[k] if k == a else y[k - 1] + w * (y[k] - y[k - 1])
                out.loc[i] = (frame[k] - touch) / FPS, at, who[k]
    return out


def gained_before(d: pd.DataFrame, ball: pd.DataFrame, seconds=WINDOW_S, gain_m=10) -> pd.Series:
    """1 if the ball was gain_m or more further forward at release than exactly `seconds` earlier, 0 if not. Missing if the other
    team has had it since. Going can't have caused it. With a pass in the air, the ball is on the line between the two players."""
    out = pd.Series(np.nan, index=d.index)
    for period, q in d.groupby("period"):
        g = ball[ball["period"] == period]
        frame, team, x = (g[c].to_numpy() for c in ("frame", "team_id", "x"))
        spell = np.cumsum(np.r_[True, team[1:] != team[:-1]])
        for i, release, x_end in zip(q.index, q["release"], q["x_end"]):
            then, k = release - seconds * FPS, np.searchsorted(frame, release, side="right") - 1
            j = np.searchsorted(frame, then, side="right") - 1
            if j >= 0 and spell[j] == spell[k]:
                out[i] = float(x_end - np.interp(then, frame[j:j + 2], x[j:j + 2]) >= gain_m)
    return out


def outcomes(d: pd.DataFrame, pp: pd.DataFrame, ball: pd.DataFrame) -> pd.DataFrame:
    """Everything above for the passes d of one match, plus:

    through       played through: cross_s is within WINDOW_S
    won           the defending team has a possession that starts within WINDOW_S of the touch
    shot_against  the attackers shoot within SHOT_S; shot_for: the defending team does
    """
    d = d.join(crossings(d, ball)).join(pd.concat([crossings(d, ball, m)["cross_s"].rename(f"cross{m}_s") for m in OTHER_M], axis=1))
    d["through"], d["gained_before"] = d["cross_s"] <= WINDOW_S, gained_before(d, ball)
    for c in ("won", "shot_against", "shot_for"):
        d[c] = False
    for period, q in d.groupby("period"):
        g = pp[pp["period"] == period]
        start, end, team, shot = (g[c].to_numpy() for c in ("frame_start", "frame_end", "team_id", "end_type"))
        for i, f, t in zip(q.index, q["touch"], q["team_id"]):
            s = (shot == "shot") & (end >= f) & (end <= f + SHOT_S * FPS)
            d.loc[i, ["won", "shot_against", "shot_for"]] = (((start >= f) & (start <= f + WINDOW_S * FPS) & (team != t)).any(),
                                                             (s & (team == t)).any(), (s & (team != t)).any())
    return d
