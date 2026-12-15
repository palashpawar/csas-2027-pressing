"""The decision studied in the report: a pass is on its way to an opponent. Does the nearest defender close them down
while the ball travels, or hold?

One row per completed open-play pass. The clock has two ticks, both from the event data: `release` (the passer's
possession ends) and `touch` (the receiver's begins). Context is measured at release or in the half-second before it.
The decision is what the defender does between the two ticks. Outcomes (csas/outcomes.py) count only from the touch.
Coordinates are flipped so the team in possession attacks towards +x, matching the event data.
"""
import numpy as np
import pandas as pd

from .config import FPS, RAW
from .tracking import goalkeepers, player_teams, read_frames


def completed_passes(pp: pd.DataFrame) -> pd.DataFrame:
    """Open-play passes whose intended receiver has the next possession, 0.5 to 3 s after release."""
    p = pp.sort_values(["match_id", "period", "frame_start"])
    nxt = p.groupby(["match_id", "period"])[["frame_start", "player_id", "start_type"]].shift(-1)
    p = p.assign(release=p["frame_end"], touch=nxt["frame_start"], receiver_id=nxt["player_id"])
    p["flight"] = (p["touch"] - p["release"]) / FPS
    won_ball = p["team_id"].ne(p.groupby(["match_id", "period"])["team_id"].shift())
    spell = won_ball.cumsum()
    p["since_regain"] = (p["release"] - p.groupby(spell)["frame_start"].transform("first")) / FPS
    p["lead"] = p["team_score"] - p["opponent_team_score"]
    # Falsification outcome: ground gained in the 5 s before the pass. Going cannot have caused it.
    earlier = pd.merge_asof(p.assign(t=p["release"] - 5 * FPS, spell=spell).sort_values("t"),
                            p.assign(t=p["frame_start"], spell=spell, x0=p["x_start"])[["t", "match_id", "period", "spell", "x0"]].sort_values("t"),
                            on="t", by=["match_id", "period", "spell"])
    p = p.merge(earlier[["match_id", "event_id", "x0"]], on=["match_id", "event_id"], how="left")
    p["gained_before"] = np.where(p["x0"].isna(), np.nan, p["x_end"] - p["x0"] >= 10)
    keep = (p["end_type"].eq("pass") & p["pass_outcome"].eq("successful") & (p["receiver_id"] == p["player_targeted_id"])
            & p["flight"].between(0.5, 3) & p["team_in_possession_phase_type"].ne("set_play"))
    return p[keep].astype({"touch": int, "release": int})


def approaches(passes: pd.DataFrame, match_id: int) -> pd.DataFrame:
    """Context and decision of the defender nearest to the receiver at release, for one match.

    aim          where the receiver is heading: their position at release carried on at their speed for the flight.
                 Known at release, so unlike the actual receiving point it cannot be a response to the defender
    gap          metres from the defender to the aim; aim_x, aim_y = the aim; pass_len = passer to aim
    rate         the decision: metres per second made up towards the aim while the ball travels
    spot_*       the same measured to the actual receiving point, for a sensitivity check only
    momentum     m/s the defender was already moving towards the receiver before release
    team_push    the same for the average of the other outfield defenders: is the whole team already pressing?
    others_rate  metres per second the next two defenders make up during the flight (co-movement, not context)
    block_x      average position of the outfield defenders; cover = how many of the others are goal-side
    goal_side    the defender starts between the receiver and their own goal line
    mark_dist    distance from the defender to the nearest other attacker: who is left if they go
    on_camera    both players were seen on the broadcast at release and at the touch, not filled in by the tracker
    mates10      attackers within 10 m of the receiver; receiver_vx = the receiver's speed towards goal
    """
    teams, gks = player_teams(match_id), goalkeepers(match_id)
    m = passes[passes["match_id"] == match_id]
    frames = read_frames(RAW / str(match_id) / "tracking.jsonl",
                         {f + o for f in m["release"] for o in (-5, 0)} | set(m["touch"]))
    rows = []
    for r in m.itertuples(index=False):
        F = [frames.get(f) for f in (r.release - 5, r.release, r.touch)]
        if any(f is None for f in F):
            continue
        before, now, touch = (f["players"] for f in F)
        if any(r.receiver_id not in f for f in (before, now, touch)) or r.player_id not in now:
            continue
        defs = [p for p in now if teams.get(p) == r.def_team_id and p not in gks and p in before and p in touch]
        if len(defs) < 3:
            continue
        s = 1.0 if r.attacking_side == "left_to_right" else -1.0
        W, N, T = (np.array([f[p] for p in defs]) * s for f in (before, now, touch))
        R0, R, spot = (np.array(f[r.receiver_id]) * s for f in (before, now, touch))
        i = np.argsort(np.hypot(*(N - R).T))[:3]          # nearest three to the receiver at release
        aim = R + (R - R0) / 0.5 * r.flight
        towards = (R - N) / np.maximum(np.hypot(*(R - N).T), 1e-6)[:, None]
        push = ((N - W) * towards).sum(axis=1) / 0.5
        gap, spot_gap = np.hypot(*(N - aim).T), np.hypot(*(N - spot).T)
        rate = (gap - np.hypot(*(T - aim).T)) / r.flight
        spot_rate = (spot_gap - np.hypot(*(T - spot).T)) / r.flight
        mates = np.array([now[p] for p in now if teams.get(p) == r.team_id and p != r.receiver_id]) * s
        rest = np.delete(np.arange(len(defs)), i[0])
        rows.append({
            "match_id": match_id, "event_id": r.event_id, "defender_id": defs[i[0]],
            "gap": gap[i[0]], "spot_gap": spot_gap[i[0]], "spot_rate": spot_rate[i[0]], "rate": rate[i[0]], "others_rate": rate[i[1:]].mean(),
            "gap2": np.hypot(*(N[i[1]] - R)), "momentum": push[i[0]], "team_push": push[rest].mean(),
            "block_x": N[:, 0].mean(), "cover": int((N[rest, 0] > R[0]).sum()), "goal_side": bool(N[i[0], 0] > R[0]),
            "mark_dist": np.hypot(*(mates - N[i[0]]).T).min() if len(mates) else np.nan,
            "mates10": int((np.hypot(*(mates - R).T) <= 10).sum()) if len(mates) else 0,
            "on_camera": all({defs[i[0]], r.receiver_id} <= f["on_camera"] for f in F[1:]),
            "receiver_vx": (R[0] - R0[0]) / 0.5, "aim_x": aim[0], "aim_y": aim[1], "spot_x": spot[0], "spot_y": spot[1], "recv_x": R[0], "recv_y": R[1],
            "pass_len": np.hypot(*(np.array(now[r.player_id]) * s - aim)),
        })
    return pd.DataFrame(rows)
