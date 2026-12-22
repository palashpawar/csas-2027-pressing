"""Read SkillCorner tracking: which player is on which team, and where everyone is at chosen frames."""
import gzip
import json

from .config import RAW


def tracking_file(match_id: int):
    """The match's tracking file, plain or gzipped, or None."""
    return next((p for p in (RAW / str(match_id) / n for n in ("tracking.jsonl", "tracking.jsonl.gz")) if p.exists()), None)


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
    with gzip.open(path, "rt") if str(path).endswith(".gz") else open(path) as fh:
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
