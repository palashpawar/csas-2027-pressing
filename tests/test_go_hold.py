"""Known-answer test for the go/hold analysis, on made-up matches. Needs no challenge data.

Usage: .venv/bin/python tests/test_go_hold.py   (two to three minutes)
The made-up world: going lowers the chance of being played through by 15 points, in reach only, and only on the defender's
own side of the receiver. Many attacks that aren't played through in time get there late, on a carry that ends 15 seconds after the
touch: counting those would hide most of the effect. Defenders also go more often when the attack is far from goal, where passes are easier to play through. So the raw comparison is wrong
and the adjusted one should be right.
"""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
tmp = Path(tempfile.mkdtemp(prefix="go_hold_"))
os.environ.update(CSAS_DATA=str(tmp / "data"), CSAS_OUTPUTS=str(tmp / "outputs"))
sys.path.insert(0, str(ROOT))
from csas.config import PROCESSED, RAW, TABLES  # noqa: E402

rng = np.random.default_rng(0)
EFFECT = -15.0


def make_match(mid: int, league: str, n: int = 260) -> list[dict]:
    """n separate three-touch moves: passer, receiver, then whatever happens next."""
    (RAW / str(mid)).mkdir(parents=True)
    attack, defense = 1 + 2 * (mid % 6), 2 + 2 * (mid % 6)
    side = {p: attack if p < 11 else defense for p in range(22)}          # 0 and 11 are goalkeepers
    (RAW / str(mid) / "match.json").write_text(json.dumps({"players": [
        {"id": p, "team_id": t, "player_role": {"acronym": "GK" if p % 11 == 0 else "CM"}} for p, t in side.items()]}))
    rows, frames, f = [], [], 100
    for k in range(n):
        flight, gap = rng.integers(8, 21), rng.uniform(4, 19)
        recv = np.array([rng.uniform(-40, 25), rng.uniform(-20, 20)])
        p_go = 1 / (1 + np.exp(0.06 * recv[0]))                 # go more often far from the defended goal
        go = rng.random() < p_go
        in_reach = gap - 0.5 * flight <= 6
        angle = rng.uniform(0, 2 * np.pi)
        d0 = recv + gap * np.array([np.cos(angle), np.sin(angle)])
        half, luck = (0.50 - 0.005 * recv[0]) / 2, rng.random()    # each side of the receiver gets half of the plays through
        on_hers = luck < half + (EFFECT / 100 if go and in_reach else 0)
        through = on_hers or luck > 1 - half
        past = recv[1] + 8 * np.sign(d0[1] - recv[1]) * (1 if on_hers else -1)
        speed = rng.uniform(2.5, 4.5) if go else rng.uniform(-0.5, 0.8)
        pos = {p: rng.uniform([-50, -30], [50, 30]) for p in side}
        for p in range(12, 22):                                 # other defenders stay out of it
            while np.hypot(*(pos[p] - recv)) < 21:
                pos[p] = rng.uniform([-50, -34], [50, 34])
        pos[1], pos[2], pos[12] = recv - [15, 0], recv, d0
        release, touch = f + 10, f + 10 + int(flight)
        for t in (release - 5, release, touch):
            P = dict(pos)
            if t == touch:
                P[12] = d0 + (recv - d0) / gap * min(speed * flight / 10, gap)
            frames.append({"frame": int(t), "ball_data": {"x": 0.0, "y": 0.0}, "player_data": [
                {"player_id": p, "x": float(v[0]), "y": float(v[1]), "is_detected": True} for p, v in P.items()]})
        base = {"match_id": mid, "period": 1, "team_in_possession_phase_type": "create", "attacking_side": "left_to_right",
                "competition": league, "team_shortname": "Made-up team", "high_pass": False, "minute_start": k // 3, "team_score": 0, "opponent_team_score": 0,
                "player_targeted_xpass_completion": 0.8, "start_type": "pass_reception"}
        nxt_team = attack if through or rng.random() < 0.6 else defense
        for j, (a, b, player, team, x, end) in enumerate([
                (f, release, 1, attack, recv[0] - 15, "pass"), (touch, touch + 10, 2, attack, recv[0], "pass"),
                (touch + 20, touch + (30 if through else 150), 3, nxt_team, recv[0] + (14 if through else -5), "pass")]):
            late = j == 2 and not through
            rows.append(base | {"event_id": f"{mid}_{k}_{j}", "frame_start": int(a), "frame_end": int(b), "player_id": player, "y_start": past if j == 2 else recv[1], "y_end": past if j == 2 else recv[1],
                                "team_id": team, "def_team_id": attack + defense - team, "x_start": x, "x_end": x + 19 * late, "end_type": end,
                                "pass_outcome": "successful" if j == 0 else "unsuccessful", "player_targeted_id": 2.0})
        f = touch + 250
    (RAW / str(mid) / "tracking.jsonl").write_text("".join(json.dumps(r) + "\n" for r in frames))
    return rows


matches = [(m, "NWSL" if m < 40 else "WSL") for m in range(1, 61)]
pd.DataFrame([r for m in matches for r in make_match(*m)]).to_parquet(PROCESSED / "pp.parquet")
(RAW / "tracking_sample.json").write_text(json.dumps(list(range(1, 11))))
run = lambda script, *parts: [sys.executable, "-W", "ignore", str(ROOT / "scripts" / script), *parts]
for script in ("06_go_hold.py", "07_teams.py", "11_details.py"):
    subprocess.run(run(script), check=True, env=os.environ)
together = [subprocess.Popen(run("12_review.py", *parts), env=os.environ | {"OMP_NUM_THREADS": "2"}) for parts in (("A", "B1", "C"), ("B2", "B3", "B4", "E"), ("D",))]
assert not any([p.wait() for p in together]), "part of the review failed"
subprocess.run(run("08_go_figures.py"), check=True, env=os.environ)

r = pd.read_csv(TABLES / "go_tests.csv").set_index(["split", "test"])
h1, h2 = (r.loc[("All held out", t)] for t in ("H1 in reach: played through", "H2 out of reach: played through"))
assert abs(h1["effect"] - EFFECT) < 2.5 * h1["se"], "main estimate missed the planted effect"
assert abs(h1["doubly_robust"] - EFFECT) < 2.5 * h1["dr_se"], "doubly robust estimate missed the planted effect"
assert h1["raw"] - EFFECT > 2 * h1["raw_se"], "the planted confounding should fool the raw comparison"
assert abs(h2["effect"]) < 2.5 * h2["se"], "found an effect out of reach where none was planted"
gap = pd.read_csv(TABLES / "go_h2.csv").set_index("split").loc["All held out"]
assert abs(gap["difference"] - (h1["effect"] - h2["effect"])) < 1e-9, "H2 line does not match the two effects"

side = pd.read_csv(TABLES / "review_followups.csv").set_index(["check", "league"])
for where, planted in (("her side", EFFECT), ("the other side", 0)):
    e = side.loc[(f"D1 through on {where}: planned", "Both")]
    assert abs(e["effect"] - planted) < 2.5 * e["se"], f"the review missed what was planted on {where}"

# The locked 3-meter test: refuses while nothing is new, then finds the planted effect once 50 matches count as new
step = [sys.executable, "-W", "ignore", str(ROOT / "scripts" / "10_new_matches.py")]
refused = subprocess.run(step, env=os.environ, capture_output=True, text=True)
assert refused.returncode and "nothing was analyzed" in refused.stderr, "ran the next test without new matches"
seen = pd.read_parquet(PROCESSED / "passes.parquet")
seen[seen["match_id"] <= 10].to_parquet(PROCESSED / "passes.parquet")
said = subprocess.run(step, check=True, env=os.environ, capture_output=True, text=True).stdout
print(said)
assert "close: CONFIRMED" in said and "line: NOT CONFIRMED" in said, "the planted effect is the same at 3 and at 6 m"
n = pd.read_csv(TABLES / "next_test.csv").iloc[0]
assert n["matches"] == 50 and abs(n["effect"] - EFFECT) < 2.5 * n["se"], "the next test missed the planted effect"
assert subprocess.run(step, env=os.environ, capture_output=True).returncode, "ran the next test twice"
print("figures in", tmp / "outputs" / "figures")
print(f"\npassed: planted {EFFECT:+.0f}, raw {h1['raw']:+.1f}, main {h1['effect']:+.1f}, doubly robust {h1['doubly_robust']:+.1f}; "
      f"her side {side.loc[('D1 through on her side: planned', 'Both'), 'effect']:+.1f}, other side {side.loc[('D1 through on the other side: planned', 'Both'), 'effect']:+.1f}")
