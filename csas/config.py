"""Paths and constants shared by every step of the pipeline."""
import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")

# CSAS_DATA / CSAS_OUTPUTS let the synthetic smoke test run without touching the real folders.
DATA = Path(os.environ.get("CSAS_DATA", ROOT / "data"))
RAW = DATA / "raw"            # one folder per match: dynamic_events.csv, match.json, tracking.jsonl
PROCESSED = DATA / "processed"
OUTPUTS = Path(os.environ.get("CSAS_OUTPUTS", ROOT / "outputs"))
FIGURES = OUTPUTS / "figures"
TABLES = OUTPUTS / "tables"   # aggregate tables only (team / player level)

for p in (RAW, PROCESSED, FIGURES, TABLES):
    p.mkdir(parents=True, exist_ok=True)

FPS = 10

# On-ball engagement subtypes that are an active decision to press the ball carrier.
# "other" (jockeying, holding position, contested duels) is containment, not pressing.
ACTIVE_PRESS = {"pressing", "pressure", "counter_press", "recovery_press"}
# Stricter, team-press-only definition used in the robustness check.
STRICT_PRESS = {"pressing", "counter_press"}
OBE_TYPE_IDS = {9}
OBE_TYPE_NAMES = {"on_ball_engagement", "defensive_engagement"}

# Player-possession end types that mean the defence won or knocked the ball loose.
REGAIN_END = {"direct_regain", "indirect_regain", "possession_loss"}
DISRUPT_END = {"direct_disruption", "indirect_disruption", "clearance"}

# The next possession only counts as "what the press led to" if it starts within this window.
# 30 s covers throw-ins and most restarts, so presses that force the ball out of play are kept.
NEXT_PP_MAX_GAP_FRAMES = 30 * FPS

# Regular-season matches per team, to scale per-possession effects to a season (matched on competition name).
SEASON_MATCHES = {"NWSL": 26, "WSL": 22}

# Minimum sample before a team / player appears in a ranking.
MIN_TEAM_POSSESSIONS = 500
MIN_PLAYER_ENGAGEMENTS = 60
