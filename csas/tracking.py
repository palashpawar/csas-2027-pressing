"""Press coordination from 10 Hz tracking, measured around the first active engagement of each pressed possession.

For each press moment f0 (frame_start of the first active engagement) we read frames f0-5 ... f0+15:
  n_closing     defenders (excluding the GK) whose velocity toward the ball over f0 -> f0+5 is > 2 m/s
  lane_cover    share of the carrier's teammates within 35 m whose passing lane has a defender within 2 m (at f0+10)
  hull_shrink   drop in the defending outfield convex-hull area over f0 -> f0+15 (m^2): the block squeezing together
These are measured after the press starts, so they can partly reflect its outcome (defenders converge on a ball
about to be won; the block stretches after a long ball). The early-window versions use nothing after f0:
  n_closing_pre defenders closing on the ball at > 2 m/s over f0-5 -> f0, the half-second before the press
  lane_cover_0  lane_cover at f0
  hull_area_0   defending outfield convex-hull area at f0 (smaller = more compact)
Tracking coordinates are raw (not normalised by attacking direction); none of these metrics depend on direction.
Only frames near press moments are parsed, so a 90-minute file streams in well under a minute.
read_frames accepts both true JSON Lines and the indented JSON array the SkillCorner client actually saves.
"""
import json

import numpy as np
import pandas as pd
from scipy.spatial import ConvexHull, QhullError

from .config import ACTIVE_PRESS, FPS, RAW

OFFSETS = (-5, 0, 5, 10, 15)
LANE_RADIUS = 2.0
OPTION_RANGE = 35.0
CLOSING_SPEED = 2.0


def player_teams(match_id: int) -> dict:
    m = json.loads((RAW / str(match_id) / "match.json").read_text())
    return {p["id"]: p["team_id"] for p in m.get("players", [])}


def goalkeepers(match_id: int) -> set:
    m = json.loads((RAW / str(match_id) / "match.json").read_text())
    return {p["id"] for p in m.get("players", []) if (p.get("player_role") or {}).get("acronym") == "GK"}


def _frame_record(rec: dict) -> dict:
    ball = rec.get("ball_data") or {}
    return {
        "ball": (ball.get("x"), ball.get("y")),
        "players": {p["player_id"]: (p["x"], p["y"]) for p in rec.get("player_data", [])
                    if p.get("x") is not None},
        "on_camera": {p["player_id"] for p in rec.get("player_data", []) if p.get("is_detected")},
    }


def _leading_int(s: str):
    s = s.lstrip()
    n = len(s) - len(s.lstrip("0123456789"))
    return int(s[:n]) if n else None


def read_frames(path, wanted: set) -> dict:
    """frame -> {"ball": (x, y), "players": {player_id: (x, y)}} for the wanted frames only.

    Handles both layouts: true JSON Lines (one frame per line), and the indented JSON array the
    SkillCorner client writes when it saves a jsonl response (each frame opens with a "  {" line,
    "frame" is its first key, and it closes with "  }" or "  },"). Unwanted frames are skipped
    without being parsed, so a 140 MB match file streams in seconds and never sits in memory whole.
    """
    out = {}
    with open(path) as fh:
        first = fh.readline()
        fh.seek(0)
        if first.strip() == "[":
            buf, skip = None, False
            for line in fh:
                if line.startswith("  {"):
                    buf, skip = [line], False
                elif buf is None:
                    continue
                elif line.startswith("  }"):
                    if not skip:
                        buf.append("}")
                        rec = json.loads("".join(buf))
                        if rec.get("frame") in wanted:
                            out[rec["frame"]] = _frame_record(rec)
                    buf = None
                elif not skip:
                    if line.startswith('    "frame":') and _leading_int(line[12:]) not in wanted:
                        skip, buf = True, []
                    else:
                        buf.append(line)
            return out

        for line in fh:
            # Cheap pre-filter on the frame number before full JSON parsing.
            i = line.find('"frame":', 0, 40)
            if i >= 0 and _leading_int(line[i + 8:]) not in wanted:
                continue
            rec = json.loads(line)
            if rec.get("frame") in wanted:
                out[rec["frame"]] = _frame_record(rec)
    return out


def _point_segment_dist(p, a, b):
    ab, ap = b - a, p - a
    t = np.clip(ap @ ab / max(ab @ ab, 1e-9), 0, 1)
    return np.linalg.norm(p - (a + t * ab))


def _hull_area(pts):
    if len(pts) < 3:
        return np.nan
    try:
        return ConvexHull(pts).volume  # in 2-D, "volume" is the area
    except QhullError:
        return np.nan


def _n_closing(P_from, P_to, defenders, ball) -> int:
    """Defenders moving toward the ball faster than CLOSING_SPEED between two frames 0.5 s apart."""
    n = 0
    for pid in defenders:
        if pid in P_from and pid in P_to:
            v = (np.array(P_to[pid]) - np.array(P_from[pid])) / 0.5
            to_ball = ball - np.array(P_from[pid])
            dist = np.linalg.norm(to_ball)
            if dist > 0 and v @ to_ball / dist > CLOSING_SPEED:
                n += 1
    return n


def _lane_cover(P, carrier, def_team, defenders, teams) -> float:
    """Share of the carrier's teammates within OPTION_RANGE whose passing lane has a defender within LANE_RADIUS."""
    if carrier not in P:
        return np.nan
    c = np.array(P[carrier])
    opts = [np.array(P[a]) for a in P if a != carrier and teams.get(a) not in (None, def_team)
            and np.linalg.norm(np.array(P[a]) - c) <= OPTION_RANGE]
    dpos = [np.array(P[d]) for d in defenders if d in P]
    if not opts or not dpos:
        return np.nan
    return float(np.mean([any(_point_segment_dist(d, c, o) <= LANE_RADIUS for d in dpos) for o in opts]))


def defender_distance(pp: pd.DataFrame, match_id: int) -> pd.DataFrame:
    """Distance (m) from the next carrier to the two nearest outfield defenders, 1 s before each possession starts,
    so the press cannot have caused it. Possessions whose carrier is not tracked are left out."""
    teams, gks = player_teams(match_id), goalkeepers(match_id)
    p = pp[pp["match_id"] == match_id]
    before = p["frame_start"].astype(int) - FPS
    frames = read_frames(RAW / str(match_id) / "tracking.jsonl", set(before))
    rows = []
    for event_id, f, carrier, def_team in zip(p["event_id"], before, p["player_id"], p["def_team_id"]):
        P = frames.get(f, {}).get("players", {})
        if carrier in P:
            d = sorted(np.hypot(*np.subtract(P[q], P[carrier])) for q in P if teams.get(q) == def_team and q not in gks)
            rows.append((match_id, event_id, *(d + [np.nan, np.nan])[:2]))
    return pd.DataFrame(rows, columns=["match_id", "event_id", "dist1", "dist2"])


def press_moments(obe: pd.DataFrame, match_id: int) -> pd.DataFrame:
    a = obe[(obe["match_id"] == match_id) & obe["event_subtype"].isin(ACTIVE_PRESS)].copy()
    return (a.sort_values("frame_start")
             .groupby("associated_player_possession_event_id", as_index=False)
             .first()[["associated_player_possession_event_id", "frame_start", "team_id", "player_in_possession_id"]])


def coordination_for_match(obe: pd.DataFrame, match_id: int) -> pd.DataFrame:
    path = RAW / str(match_id) / "tracking.jsonl"
    if not path.exists():
        return pd.DataFrame()
    moments = press_moments(obe, match_id)
    teams, gks = player_teams(match_id), goalkeepers(match_id)
    wanted = {int(f) + o for f in moments["frame_start"] for o in OFFSETS}
    frames = read_frames(path, wanted)

    rows = []
    for m in moments.itertuples(index=False):
        f0 = int(m.frame_start)
        fr = {o: frames.get(f0 + o) for o in OFFSETS}
        if any(fr[o] is None for o in OFFSETS if o >= 0) or fr[0]["ball"][0] is None:
            continue
        def_team, carrier = m.team_id, m.player_in_possession_id
        P0, P5, P10, P15 = (fr[o]["players"] for o in (0, 5, 10, 15))
        ball0 = np.array(fr[0]["ball"], float)
        defenders = [pid for pid in P0 if teams.get(pid) == def_team and pid not in gks]

        n_closing_pre = np.nan
        if fr[-5] is not None:
            n_closing_pre = _n_closing(fr[-5]["players"], P0, defenders, ball0)
        a0 = _hull_area(np.array([P0[d] for d in defenders if d in P0]))
        a15 = _hull_area(np.array([P15[d] for d in defenders if d in P15]))
        rows.append({
            "match_id": match_id,
            "event_id": m.associated_player_possession_event_id,
            "def_team_id": def_team,
            "frame_press": f0,
            "n_closing": _n_closing(P0, P5, defenders, ball0),
            "lane_cover": _lane_cover(P10, carrier, def_team, defenders, teams),
            "hull_shrink": a0 - a15,
            "n_closing_pre": n_closing_pre,
            "lane_cover_0": _lane_cover(P0, carrier, def_team, defenders, teams),
            "hull_area_0": a0,
            "n_def_visible": len(defenders),
        })
    return pd.DataFrame(rows)
