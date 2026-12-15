"""Generate fake SkillCorner-shaped files (same columns as the spec, random values) for the smoke test.

Nothing here comes from the real data. A known press effect is planted in how play moves on, so the uplift model can be checked:
pressing helps the defence in the attacker's own third (x_start < -17.5) and hurts it elsewhere.
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd

PHASES = ["build_up", "create", "finish", "transition", "chaotic", "direct", "set_play"]
PRESS_TYPES = ["pressing", "pressure", "counter_press", "recovery_press", "other"]
POSITIONS = ["GK", "LB", "LCB", "RCB", "RB", "DM", "LM", "CM", "RM", "AM", "CF"]


def make_match(raw: Path, match_id: int, home: int, away: int, rng, n_pp: int = 600, tracking: bool = False):
    d = raw / str(match_id)
    d.mkdir(parents=True, exist_ok=True)
    players = [{"id": team * 100 + k, "team_id": team,
                "player_role": {"acronym": POSITIONS[k]}} for team in (home, away) for k in range(11)]
    (d / "match.json").write_text(json.dumps({
        "competition_edition": {"name": "NWSL 2025" if match_id % 2 else "FAWSL 2024/2025"},
        "date_time": "2025-04-01T19:00:00Z",
        "home_team": {"id": home, "short_name": f"Team {home}"},
        "away_team": {"id": away, "short_name": f"Team {away}"},
        "players": players,
    }))

    # Play is simulated as a chain of possessions so a press changes what happens next:
    #   pressed in the attacker's own third -> usually a high turnover (good for the defence)
    #   pressed elsewhere                   -> often bypassed, attackers jump forward (bad for the defence)
    # Shots come from possessions high up the pitch, so the possession-value model has something to learn.
    rows, frame = [], 100
    team, x = home, -30.0
    for i in range(n_pp):
        opp = away if team == home else home
        p_press = 1 / (1 + np.exp(-(-0.4 - 0.02 * x)))  # teams press more high up the pitch
        pressed = rng.random() < p_press
        u = rng.random()
        if x > 30 and u < 0.25:
            end, nxt_team, nxt_x = "shot", opp, -45.0
        elif pressed and x < -17.5:
            end, nxt_team, nxt_x = ("possession_loss", opp, -x) if u < 0.55 else ("pass", team, x + 5)
        elif pressed:
            # Same turnover rate as no press, but 60% of the time the press is bypassed for a big gain.
            end, nxt_team, nxt_x = (("possession_loss", opp, -x) if u < 0.15 else
                                    ("pass", team, x + 22) if u < 0.75 else ("pass", team, x + 5))
        else:
            end, nxt_team, nxt_x = ("possession_loss", opp, -x) if u < 0.15 else ("pass", team, x + rng.uniform(0, 10))
        if end == "possession_loss" and rng.random() < 0.5:
            end = "pass"  # intercepted: end_type alone cannot tell this from a completed pass
        dur = int(rng.integers(5, 40))
        pp_id = f"{match_id}_{i}"
        rows.append({
            "event_id": pp_id, "index": len(rows), "match_id": match_id, "frame_start": frame, "frame_end": frame + dur,
            "period": 1 if i < n_pp // 2 else 2, "minute_start": i * 90 // n_pp, "event_type_id": 8,
            "event_type": "player_possession", "event_subtype": None, "player_id": team * 100 + int(rng.integers(1, 11)),
            "player_name": "P", "team_id": team, "team_shortname": f"Team {team}",
            "player_in_possession_position": rng.choice(POSITIONS[1:]), "x_start": x, "y_start": rng.uniform(-34, 34),
            "third_start": "defensive_third" if x < -17.5 else "middle_third" if x < 17.5 else "attacking_third",
            "channel_start": rng.choice(["wide_left", "half_space_left", "center", "half_space_right", "wide_right"]),
            "team_in_possession_phase_type": rng.choice(PHASES, p=[.25, .3, .15, .1, .1, .05, .05]),
            "start_type": "pass_reception", "end_type": end, "game_state": "Drawing",
            "team_score": 0, "opponent_team_score": 0,
            "n_opponents_ahead_start": int(rng.integers(3, 10)), "n_teammates_ahead_start": int(rng.integers(0, 6)),
            "last_defensive_line_height_start": rng.uniform(20, 50), "n_passing_options_at_start": int(rng.integers(0, 6)),
            "n_passing_options_ahead_at_start": int(rng.integers(0, 4)),
            "one_touch": bool(rng.random() < 0.2),
            "time_to_impact_start_id": int(rng.integers(1, 5)), "space_constraint_start_id": int(rng.integers(1, 5)),
            "reception_difficulty_start_id": int(rng.integers(1, 5)), "passing_option_ease_start_id": int(rng.integers(1, 5)),
        })
        if pressed or rng.random() < 0.1:
            for k in range(int(rng.integers(1, 3))):
                rows.append({
                    "event_id": f"{pp_id}_e{k}", "match_id": match_id, "frame_start": frame + k, "frame_end": frame + dur,
                    "period": rows[-1 - k]["period"] if k == 0 else rows[-1]["period"], "event_type_id": 9,
                    "event_type": "on_ball_engagement",
                    "event_subtype": rng.choice(PRESS_TYPES[:4]) if pressed else "other",
                    "player_id": opp * 100 + int(rng.integers(1, 11)), "player_name": f"D{opp}-{k}", "team_id": opp,
                    "player_position": rng.choice(POSITIONS[1:]), "player_in_possession_id": rows[-1 - k]["player_id"] if k == 0 else rows[-2]["player_id"],
                    "associated_player_possession_event_id": pp_id, "pressing_chain": bool(rng.random() < 0.4),
                    "force_backward": bool(rng.random() < 0.15), "beaten_by_possession": bool(rng.random() < 0.1),
                    "beaten_by_movement": bool(rng.random() < 0.05), "stop_possession_danger": bool(rng.random() < 0.03),
                    "reduce_possession_danger": bool(rng.random() < 0.05),
                    "affected_line_breaking_passing_option_id": f"{pp_id}_po" if rng.random() < 0.3 else None,
                    "affected_line_breaking_passing_option_attempted": rng.choice([True, False, None]),
                    "interplayer_distance_min": rng.uniform(0.3, 6),
                })
        frame += dur + int(rng.integers(1, 15))
        team, x = nxt_team, float(np.clip(nxt_x, -50, 50))
    pd.DataFrame(rows).to_csv(d / "dynamic_events.csv", index=False)

    if tracking:
        obe = [r for r in rows if r["event_type_id"] == 9]
        frames = sorted({r["frame_start"] + o for r in obe for o in (-5, 0, 5, 10, 15)}
                        | {r["frame_start"] - 10 for r in rows if r["event_type_id"] == 8})
        recs = [{"frame": f, "period": 1, "ball_data": {"x": 0.0, "y": 0.0, "z": 0.0},
                 "player_data": [{"player_id": p["id"], "x": float(rng.uniform(-50, 50)),
                                  "y": float(rng.uniform(-30, 30)), "is_detected": True} for p in players]}
                for f in frames]
        with open(d / "tracking.jsonl", "w") as fh:
            if match_id % 2:  # the indented JSON array the SkillCorner client really saves
                fh.write(json.dumps(recs, indent=2))
            else:              # true JSON Lines
                fh.write("".join(json.dumps(r) + "\n" for r in recs))


def make_dataset(raw: Path, n_matches: int = 40, seed: int = 0) -> list[int]:
    rng = np.random.default_rng(seed)
    ids = []
    for m in range(n_matches):
        home, away = rng.choice(np.arange(1, 9), 2, replace=False)
        mid = 9000 + m
        make_match(raw, mid, int(home), int(away), rng, tracking=m < 3)
        ids.append(mid)
    (raw / "match_ids.json").write_text(json.dumps(ids))
    return ids
