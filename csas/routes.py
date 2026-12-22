"""How the attack got past: through the lane the defender left, or somewhere else? (added in the December 22 review)"""
import numpy as np
import pandas as pd

from .config import FPS
from .outcomes import WINDOW_S

LANE_M = 7.5       # her lane: this far either side of where she stood at release


def routes(d: pd.DataFrame, pp: pd.DataFrame, lane_m=LANE_M) -> pd.DataFrame:
    """Splits every played-through pass by where and by whom, from the same crossing that made it count (outcomes.crossings), so
    lane + elsewhere = through, and by_receiver + by_mark + by_other = through.

    lane         the ball crossed the line within lane_m of where the nearest defender stood when the pass was played
    by_receiver  the receiver had it there; by_mark: the attacker the defender was nearest to did
    mark_ball    the attacker the defender was nearest to gets the ball within 5 s, before it is lost
    """
    t, by = d["through"], d["cross_by"]
    d = d.assign(lane=t & ((d["cross_y"] - d["dy"]).abs() <= lane_m), by_receiver=t & (by == d["receiver_id"]),
                 by_mark=t & (by == d["mark_id"]) & (by != d["receiver_id"]), mark_ball=False)
    d["elsewhere"], d["by_other"] = t & ~d["lane"], t & ~d["by_receiver"] & ~d["by_mark"]
    pp = pp.sort_values("frame_start")
    for key, q in d.groupby(["match_id", "period"]):
        g = pp[(pp["match_id"] == key[0]) & (pp["period"] == key[1])]
        start, team, who = (g[c].to_numpy() for c in ("frame_start", "team_id", "player_id"))
        for i, touch, own, mark in zip(q.index, q["touch"], q["team_id"], q["mark_id"]):
            after = (start >= touch) & (start <= touch + WINDOW_S * FPS)
            d.loc[i, "mark_ball"] = (who[after & (np.cumsum(after & (team != own)) == 0)] == mark).any()
    return d
