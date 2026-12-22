"""Small worked cases for the timing and place of what happens after the first touch. Needs no challenge data.

Usage: .venv/bin/python tests/test_outcomes.py   (a few seconds)
In every case the first touch is at 0 s, the attack (team 1) goes towards +x, and the aim is at x = 0, so the line is at x = 10.
"""
import json
import os
import sys
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
os.environ.update(CSAS_DATA=tempfile.mkdtemp(prefix="outcomes_"), CSAS_OUTPUTS=tempfile.mkdtemp(prefix="outcomes_"))
sys.path.insert(0, str(ROOT))
from csas import effects as E, measure  # noqa: E402
from csas.approach import completed_passes  # noqa: E402
from csas.outcomes import control, crossings, gained_before, outcomes  # noqa: E402
from csas.routes import routes  # noqa: E402

T0 = 1000                                                              # frame of the first touch


def run(start, end, x0, x1, team=1, who=7, y0=0.0, y1=0.0, period=1, side="left_to_right", end_type="pass"):
    """One possession, in seconds from the touch."""
    return dict(match_id=1, period=period, frame_start=T0 + round(10 * start), frame_end=T0 + round(10 * end), team_id=team, player_id=who,
                x_start=float(x0), x_end=float(x1), y_start=float(y0), y_end=float(y1), attacking_side=side, end_type=end_type)


def tracked(who, path, start, end, skip=(), sign=1):
    """Tracking for one player. path(t) gives x, or (x, y), at second t."""
    out = {}
    for f in range(T0 + round(10 * start), T0 + round(10 * end) + 1):
        if f not in skip:
            x, y = np.broadcast_to(path((f - T0) / 10), 2) if np.ndim(path(0)) else (path((f - T0) / 10), 0.0)
            out[f] = {"players": {who: (sign * x, sign * y)}}
    return out


def after(*runs, frames=None, aim=0.0, period=1, **more):
    """Everything outcomes.py and routes.py say about one pass."""
    pp = pd.DataFrame(runs)
    d = pd.DataFrame([dict(match_id=1, period=period, release=T0 - 10, touch=T0, team_id=1, aim_x=aim, x_end=0.0, receiver_id=7, mark_id=8, dy=0.0) | more])
    return routes(outcomes(d, pp, control(pp, frames or {})), pp).iloc[0]


def test_window():
    for second, counts in ((4.9, True), (5.0, True), (5.1, False), (13.0, False)):
        r = after(run(0, 2 * second, 0, 20.001))                       # a steady carry that gets to 10 m at this second
        assert r["through"] == counts, second
        assert r["cross_s"] == (second if second <= 10 else np.inf)
    assert not after(run(0, 13, 0, 13))["through"]                     # the reviewer's case: 4 to 5 m after 5 s, 10 m later on


def test_starts_inside_ends_outside():
    assert after(run(0, 1, 0, 0), run(4, 9, 8, 18, who=8))["cross_s"] == 5.0
    assert not after(run(0, 1, 0, 0), run(4.5, 9.5, 8, 18, who=8))["through"]
    assert after(run(0, 1, 0, 0), run(5, 6, 12, 12, who=8))["through"] and not after(run(0, 1, 0, 0), run(5.1, 6, 12, 12, who=8))["through"]


def test_distance():
    assert after(run(0, 2, 0, 10))["through"] and not after(run(0, 2, 0, 9.9))["through"] and not after(run(0, 5, 0, 9))["through"]
    r = after(run(0, 6, 0, 18))                                        # 3 m/s: 5 m at 1.7 s, 10 m at 3.4 s, 15 m at 5.0 s
    assert (r["cross5_s"], r["cross_s"], r["cross15_s"]) == (1.7, 3.4, 5.0)
    assert after(run(0, 2, 6, 12), aim=3.0)["cross_s"] == np.inf       # she ran on: the line stays 10 m past the aim, not past her


def test_losing_it():
    ours, theirs = run(3, 4, 12, 12, who=8), run(1.5, 2, 0, 0, team=2, who=20)
    assert after(run(0, 1, 0, 0), ours)["through"] and not after(run(0, 1, 0, 0), theirs, ours)["through"]
    assert after(run(0, 1, 0, 12), theirs)["through"]                  # past the line, then lost: it still counts
    assert not after(run(0, 1, 0, 0), run(2, 3, 12, 12, team=2, who=20))["through"]      # played over the line, but they got it


def test_pass_over_the_line():
    r = after(run(0, 1, 0, 5), run(3, 4, 15, 15, who=8, y0=10, y1=10))
    assert r["cross_s"] == 3.0 and r["cross_by"] == 8                  # counts when controlled, not when it flew over
    assert abs(r["cross_y"] - 5) < 1e-9 and r["by_mark"]               # halfway along the pass
    assert not after(run(0, 4, 0, 5), run(5.1, 6, 15, 15, who=8))["through"]             # still in the air at 5 s


def test_first_crossing_counts():
    r = after(run(0, 1, 0, 12, y1=12), run(2, 3, 0, 0, who=8), run(4, 5, 20, 20, who=9, y0=-20, y1=-20))
    assert abs(r["cross_s"] - 0.9) < 1e-9 and r["by_receiver"] and r["cross_y"] > 0


def test_there_and_back():
    there_and_back = lambda t: 12 - 3 * abs(t - 4)                     # 12 m at 4 s, back to 0 at 8 s
    carry = run(0, 8, 0, 0)
    assert after(carry, frames=tracked(7, there_and_back, 0, 8))["cross_s"] == 3.4
    assert after(carry)["cross_s"] == np.inf                           # what start and end points alone would miss
    late = tracked(7, lambda t: 0.5 * t if t < 6 else 3 + 6 * (t - 6), 0, 8)              # slow, then a burst
    assert not after(run(0, 8, 0, 15), frames=late)["through"] and after(run(0, 7, 0, 15))["through"]     # a straight line would say yes


def test_missing_frames():
    steady = lambda t: 2.5 * t
    whole = after(run(0, 6, 0, 15), frames=tracked(7, steady, 0, 6))["cross_s"]
    holes = after(run(0, 6, 0, 15), frames=tracked(7, steady, 0, 6, skip=set(range(T0, T0 + 61, 2)) | set(range(T0 + 35, T0 + 45))))["cross_s"]
    assert whole == holes == 4.0


def test_direction_and_period():
    run_on = lambda t: (3 * t, 2 * t)
    a = after(run(0, 5, 0, 15, y1=10), frames=tracked(7, run_on, 0, 5))
    b = after(run(0, 5, 0, 15, y1=10, side="right_to_left"), frames=tracked(7, run_on, 0, 5, sign=-1))
    assert a["cross_s"] == b["cross_s"] == 3.4 and abs(a["cross_y"] - b["cross_y"]) < 1e-9 and abs(a["cross_y"] - 20 / 3) < 1e-9
    assert not after(run(0, 1, 0, 0), run(2, 3, 15, 15, who=8, period=2))["through"]


def test_lane():
    for y, lane in ((7.0, True), (8.0, False), (-7.0, True)):
        r = after(run(0, 2, 0, 12, y0=y, y1=y))
        assert r["lane"] == lane and r["elsewhere"] == (not lane)
    late = after(run(0, 6, 0, 11))                                     # crosses, but after 5 s: no side, no lane
    assert late["cross_s"] > 5 and not (late["lane"] or late["elsewhere"] or late["by_receiver"])
    assert after(run(0, 1, 0, 0), run(2, 3, 1, 1, who=8))["mark_ball"] and not after(run(0, 1, 0, 0), run(1.2, 1.4, 0, 0, team=2, who=20), run(2, 3, 1, 1, who=8))["mark_ball"]


def test_ground_gained_before():
    """The pass is released at -1 s from x = 20, so the 5 s before it start at -6 s."""
    def gain(*runs):
        pp = pd.DataFrame(runs)
        return gained_before(pd.DataFrame([dict(period=1, release=T0 - 10, x_end=20.0)]), control(pp, {})).iloc[0]
    assert gain(run(-9, -1, -4, 20)) == 1.0 and gain(run(-13, -1, 2, 20)) == 0.0          # 3 m/s; 1.5 m/s, which gains 7.5 m in 5 s
    assert gain(run(-9, -7, 0, 0, who=8), run(-5, -1, 16, 20)) == 1.0                     # in the air at -6 s, at x = 8
    assert gain(run(-9, -7, 9, 9, who=8), run(-5, -1, 16, 20)) == 0.0                     # the same, at x = 12.5
    assert np.isnan(gain(run(-5, -1, 0, 20))) and np.isnan(gain(run(-9, -5.5, 0, 0, team=2, who=20), run(-5, -1, 0, 20)))

    # The first version measured from the start of the possession running at -6 s, so the 1.5 m/s carry counted as a gain
    more = dict(start_type="pass_reception", pass_outcome="successful", player_targeted_id=8, team_in_possession_phase_type="create",
                team_score=0, opponent_team_score=0)
    pp = pd.DataFrame([run(-13, -1, 2, 20) | more | {"event_id": "a"}, run(0, 1, 30, 30, who=8) | more | {"event_id": "b"}])
    assert completed_passes(pp)["gained_before_old"].tolist() == [1.0]


def random_move(rng):
    """Up to eight possessions with bent, partly missing tracking."""
    runs, frames, t = [], {}, 0.0
    for k in range(rng.integers(2, 9)):
        length, team = rng.integers(3, 40) / 10, 1 if k == 0 or rng.random() < 0.8 else 2
        x0, x1, bend = rng.uniform(-8, 16), rng.uniform(-8, 22), rng.uniform(-8, 8)
        who, y0, y1 = int(rng.integers(7, 12)) + 20 * (team == 2), *rng.uniform(-30, 30, 2)
        path = lambda s, a=t, n=length: (x0 + (x1 - x0) * (s - a) / n + bend * np.sin(np.pi * (s - a) / n), y0 + (y1 - y0) * (s - a) / n)
        n = round(10 * length)
        frames |= tracked(who, path, t, t + length, skip=set(T0 + round(10 * t) + rng.integers(1, n, n // 5)) if n > 5 else ())
        runs.append(run(t, t + length, x0, x1, team, who, y0, y1))
        t = round(t + length + rng.integers(1, 20) / 10, 1)
    return runs, frames


def test_against_a_slow_reference():
    """800 random moves against a frame-by-frame walk written separately, and the rules that must always hold."""
    rng, seen = np.random.default_rng(0), 0
    for _ in range(800):
        runs, frames = random_move(rng)
        r, slow, last = after(*runs, frames=frames), np.inf, None
        ball = control(pd.DataFrame(runs), frames)
        for row in ball.itertuples():
            if row.team_id != 1 or row.frame > T0 + 100:
                break
            if row.x >= 10:
                slow = (row.frame - T0) / 10
                at = row.y if last is None else last.y + (10 - last.x) / (row.x - last.x) * (row.y - last.y)
                assert abs(at - r["cross_y"]) < 1e-9 and row.player_id == r["cross_by"]
                break
            last = row
        assert r["cross_s"] == slow and r["through"] == (slow <= 5)
        lost = min([p["frame_start"] for p in runs if p["team_id"] == 2], default=np.inf)
        assert r["cross_s"] == np.inf or T0 + 10 * r["cross_s"] < lost                    # never after losing it
        assert r["cross5_s"] <= r["cross_s"] <= r["cross15_s"]                            # 15 m past means 10 m past
        assert r["lane"] + r["elsewhere"] == r["by_receiver"] + r["by_mark"] + r["by_other"] == r["through"]
        seen += np.isfinite(slow)
    assert 200 < seen < 700                                                               # both answers came up often
    # within 3 s means within 5 s means within 8 s: one crossing time answers all three


def test_shared_matches():
    """The same cases in both groups: the difference is exactly zero, so its standard error is too. Treating the groups as
    unrelated would say otherwise. With no match in common the two agree."""
    rng = np.random.default_rng(0)
    d = pd.DataFrame({"match_id": np.repeat(np.arange(40), 30), "go": rng.random(1200) < 0.5, "y": rng.random(1200) < 0.3})
    none = pd.DataFrame(index=d.index)
    assert np.allclose(E.difference(d, d, "y", none, none), 0)
    a, b = d[d["match_id"] < 20], d[d["match_id"] >= 20]
    (e1, s1), (e2, s2), (e, s) = E.effect(a, "y", none.loc[a.index]), E.effect(b, "y", none.loc[b.index]), E.difference(a, b, "y", none.loc[a.index], none.loc[b.index])
    assert np.isclose(e, e1 - e2) and np.isclose(s, np.hypot(s1, s2), rtol=0.03)


def test_stale_table_is_refused():
    measure.save(pd.DataFrame({"a": [1]}), measure.PASSES)
    assert len(measure.load(measure.PASSES)) == 1
    pd.DataFrame({"a": [1]}).to_parquet(measure.PASSES)                                   # saved by some other version of the code
    assert measure.load(measure.PASSES, needed=False) is None


def test_split():
    used = json.loads((ROOT / "matches_used.json").read_text())
    assert (len(set(used["planning"])), len(set(used["test"])), len(set(used["planning"]) & set(used["test"]))) == (50, 205, 0)


if __name__ == "__main__":
    tests = [(n, f) for n, f in list(globals().items()) if n.startswith("test_")]
    for name, f in tests:
        f(), print("ok  ", name[5:].replace("_", " "))
    print(f"passed: {len(tests)} groups")
