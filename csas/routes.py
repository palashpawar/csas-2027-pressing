"""How the attack got past: through the lane the defender left, or somewhere else? (added in the December 22 review)"""
import numpy as np
import pandas as pd

from .config import FPS
from .outcomes import PROGRESS_M, WINDOW_S

LANE_M = 7.5       # her lane: this far either side of where she stood at release


def routes(d: pd.DataFrame, pp: pd.DataFrame, lane_m=LANE_M) -> pd.DataFrame:
    """Splits every played-through pass by where and by whom. Uses the same possessions as outcomes.outcomes, so
    lane + elsewhere = through, and by_receiver + by_mark + by_other = through.

    cross_y      where the ball crossed the line 10 m beyond the aim
    lane         it crossed within lane_m of where the nearest defender stood when the pass was played
    by_receiver  the receiver carried it over herself; by_mark: the attacker the defender was nearest to did it or received it there
    mark_ball    the attacker the defender was nearest to has the ball within 5 s, before it is lost
    """
    pp = pp.sort_values("frame_start")
    parts = []
    for key, q in d.groupby(["match_id", "period"]):
        g = pp[(pp["match_id"] == key[0]) & (pp["period"] == key[1])]
        start, team, who = (g[c].to_numpy() for c in ("frame_start", "team_id", "player_id"))
        xs, ys, xe, ye = (g[c].to_numpy() for c in ("x_start", "y_start", "x_end", "y_end"))
        rows = []
        for r in q.itertuples(index=False):
            after = start >= r.touch
            theirs = start[after & (team != r.team_id)]
            lost = theirs[0] if len(theirs) else np.inf
            ours = np.flatnonzero(after & (team == r.team_id) & (start < lost) & (start <= r.touch + WINDOW_S * FPS))
            line, last, y, by = r.aim_x + PROGRESS_M, None, np.nan, np.nan
            for i in ours:
                for px, py in ((xs[i], ys[i]), (xe[i], ye[i])):
                    if px >= line:
                        w = 1.0 if last is None or last[0] >= line else (line - last[0]) / (px - last[0])
                        y, by = (py if last is None else last[1] + w * (py - last[1])), who[i]
                        break
                    last = (px, py)
                if by == by:
                    break
            rows.append((y, by == by and abs(y - r.dy) <= lane_m, by == r.receiver_id, by == r.mark_id and by != r.receiver_id,
                         (who[ours] == r.mark_id).any(), by == by))
        parts.append(pd.DataFrame(rows, index=q.index, columns=["cross_y", "lane", "by_receiver", "by_mark", "mark_ball", "crossed"]))
    out = d.join(pd.concat(parts))
    assert (out["crossed"] == out["through"]).all(), "routes and outcomes disagree on who was played through"
    out["elsewhere"] = out["through"] & ~out["lane"]
    out["by_other"] = out["through"] & ~out["by_receiver"] & ~out["by_mark"]
    return out.drop(columns="crossed")
