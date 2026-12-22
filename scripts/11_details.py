"""Extra measurements for the December 22 review (review_plan.md): where the defender stood, how she was moving, who she
left, how the rest of the defense moved, and where the ball was before and after.

Usage: .venv/bin/python scripts/11_details.py   (after 06; reads tracking.jsonl or tracking.jsonl.gz, six matches at a time)
Adds nothing to and changes nothing in passes.parquet. Writes data/processed/details.parquet (row level, git-ignored).
"""
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

import _path  # noqa: F401

from csas.config import FPS, PROCESSED, RAW
from csas.routes import LANE_M
from csas.tracking import goalkeepers, player_teams, read_frames

BEFORE, AFTER = range(-5, 0), range(1, 11)      # whole seconds from release, and from the touch, at which I note the ball
AWAY = 20.0                                     # teammates this far from the aim can't be part of the same press


def details(d: pd.DataFrame, match_id: int) -> pd.DataFrame:
    """One row per pass already in passes.parquet. Everything is flipped so the attack goes towards +x.

    dx, dy        where the nearest defender stood at release
    vx, vy        how she was moving in the half-second before release, m/s
    toward_aim    the same, straight towards the aim. passes.parquet has it towards where the receiver stood
    left_m        meters from the aim at the touch; left_real: from where the receiver really was
    mark_id       the attacker nearest to her at release, not the receiver: who she leaves if she goes
    cover10       other defenders goal-side of the aim and within 10 m of it
    block_vx      how fast the outfield defenders were dropping (+) or stepping up (-) before release, on average
    spread        how spread out they were: root mean square distance from their center
    line_x        the deepest outfield defender
    away_rate     m/s towards the aim during the flight, averaged over teammates 20 m or more from it
    lane_att      attackers ahead of the aim and within 7.5 m either side of her: danger she could see coming her way
    lane_run      m/s towards goal of the quickest of them (0 if none); any_run: of the quickest attacker ahead of the aim, anywhere
    lane_def      her teammates in that same lane, goal-side of the aim
    ball_*        ball x at whole seconds before release (b) and after the touch (a)
    """
    folder = RAW / str(match_id)
    path = next(p for p in (folder / "tracking.jsonl", folder / "tracking.jsonl.gz") if p.exists())
    teams, gks = player_teams(match_id), goalkeepers(match_id)
    d = d[d["match_id"] == match_id]
    wanted = {f + o for f in d["release"] for o in (-5, 0, *(FPS * t for t in BEFORE))}
    wanted |= {f + FPS * t for f in d["touch"] for t in (0, *AFTER)}
    frames, rows = read_frames(path, wanted), []
    for r in d.itertuples(index=False):
        before, now, touch = (frames[f]["players"] for f in (r.release - 5, r.release, r.touch))
        s = 1.0 if r.attacking_side == "left_to_right" else -1.0
        aim, me = np.array([r.aim_x, r.aim_y]), r.defender_id
        defs = [p for p in now if teams.get(p) == r.def_team_id and p not in gks and p in before and p in touch]
        W, N, T = (np.array([f[p] for p in defs]) * s for f in (before, now, touch))
        i = defs.index(me)
        v = (N - W) / 0.5
        rest = np.arange(len(defs)) != i
        away = rest & (np.hypot(*(N - aim).T) >= AWAY)
        closed = (np.hypot(*(N - aim).T) - np.hypot(*(T - aim).T)) / r.flight
        mates = [p for p in now if teams.get(p) == r.team_id and p != r.receiver_id]
        M = np.array([now[p] for p in mates]) * s
        V = np.array([np.array(now[p]) - before.get(p, now[p]) for p in mates]).reshape(-1, 2) * s / 0.5
        ahead = M[:, 0] > aim[0] if mates else np.zeros(0, bool)
        inlane = ahead & (np.abs(M[:, 1] - N[i, 1]) <= LANE_M) if mates else ahead
        near = int(np.hypot(*(M - N[i]).T).argmin()) if mates else None
        ball = {f"ball_{k}{abs(t)}": (frames.get(f + FPS * t) or {"ball": (None, None)})["ball"][0]
                for k, f, ts in (("b", r.release, BEFORE), ("a", r.touch, AFTER)) for t in ts}
        rows.append({
            "match_id": match_id, "event_id": r.event_id, "dx": N[i, 0], "dy": N[i, 1], "vx": v[i, 0], "vy": v[i, 1],
            "toward_aim": v[i] @ (aim - N[i]) / max(np.hypot(*(aim - N[i])), 1e-6),
            "left_m": np.hypot(*(T[i] - aim)), "left_real": np.hypot(*(T[i] - np.array(touch[r.receiver_id]) * s)),
            "mark_id": mates[near] if mates else np.nan, "mark_x": M[near, 0] if mates else np.nan,
            "cover10": int(((N[rest, 0] > aim[0]) & (np.hypot(*(N[rest] - aim).T) <= 10)).sum()),
            "block_vx": v[rest, 0].mean(), "spread": np.sqrt(((N - N.mean(axis=0)) ** 2).sum(axis=1).mean()),
            "lane_att": int(inlane.sum()), "lane_run": V[inlane, 0].max(initial=0), "any_run": V[ahead, 0].max(initial=0),
            "lane_def": int((rest & (N[:, 0] > aim[0]) & (np.abs(N[:, 1] - N[i, 1]) <= LANE_M)).sum()),
            "line_x": N[:, 0].max(), "away_rate": closed[away].mean() if away.any() else np.nan, "away_n": int(away.sum()),
            **{k: np.nan if x is None else x * s for k, x in ball.items()},
        })
    return pd.DataFrame(rows)


if __name__ == "__main__":
    d = pd.read_parquet(PROCESSED / "passes.parquet")
    ids = list(d["match_id"].unique())[: int(sys.argv[1]) if len(sys.argv) > 1 else None]
    with ProcessPoolExecutor(6) as ex:
        out = pd.concat(ex.map(details, [d[d["match_id"] == m] for m in ids], ids), ignore_index=True)
    if len(ids) == d["match_id"].nunique():
        assert len(out) == len(d), "a pass was lost"
        out.to_parquet(PROCESSED / "details.parquet")
    print(f"{len(ids)} matches, {len(out)} passes; ball seen 5 s before {out['ball_b5'].notna().mean():.0%}, 5 s after {out['ball_a5'].notna().mean():.0%}")
