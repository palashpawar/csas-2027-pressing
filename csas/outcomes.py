"""What happens after the first touch. Nothing before the touch is counted, so the decision always comes first."""
import numpy as np
import pandas as pd

from .config import FPS

WINDOW_S = 5       # ball won / played through
PROGRESS_M = 10    # played through: controlled possession this far beyond where the receiver was heading at release
SHOT_S = 15        # shots, either team


def outcomes(d: pd.DataFrame, pp: pd.DataFrame, window_s=WINDOW_S, progress_m=PROGRESS_M, shot_s=SHOT_S) -> pd.DataFrame:
    """Adds won, through, shot_against, shot_for (0/1). d needs match_id, period, touch, team_id, aim_x.

    won           the defending team has a possession that starts within window_s of the touch
    through       before losing it, the attackers control the ball progress_m or more nearer goal within window_s
    shot_against  the attackers shoot within shot_s; shot_for: the defending team does
    """
    pp = pp.sort_values("frame_start")
    parts = []
    for key, q in d.groupby(["match_id", "period"]):
        g = pp[(pp["match_id"] == key[0]) & (pp["period"] == key[1])]
        start, end, team = g["frame_start"].to_numpy(), g["frame_end"].to_numpy(), g["team_id"].to_numpy()
        reach, shot = g[["x_start", "x_end"]].max(axis=1).to_numpy(), g["end_type"].eq("shot").to_numpy()
        rows = []
        for f, t, x in zip(q["touch"], q["team_id"], q["aim_x"]):
            after = start >= f
            theirs = start[after & (team != t)]
            lost = theirs[0] if len(theirs) else np.inf
            ours = after & (team == t) & (start < lost) & (start <= f + window_s * FPS)
            s = shot & (end >= f) & (end <= f + shot_s * FPS)
            rows.append((lost <= f + window_s * FPS, (reach[ours] >= x + progress_m).any(),
                         (s & (team == t)).any(), (s & (team != t)).any()))
        parts.append(pd.DataFrame(rows, index=q.index, columns=["won", "through", "shot_against", "shot_for"]))
    return d.join(pd.concat(parts))
