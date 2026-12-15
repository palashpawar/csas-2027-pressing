"""End-to-end smoke test on synthetic data: build tables, fit the uplift model, rank, coordinate, plot.

Usage: .venv/bin/python tests/smoke_test.py
Runs in a temporary folder; never reads data/ or writes outputs/.
"""
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

tmp = Path(tempfile.mkdtemp(prefix="csas_smoke_"))
os.environ["CSAS_DATA"] = str(tmp / "data")
os.environ["CSAS_OUTPUTS"] = str(tmp / "outputs")

from tests.synthetic import make_dataset  # noqa: E402  (after env vars are set)

make_dataset(tmp / "data" / "raw")
for script in ["02_build_tables.py", "03_fit_value.py", "03b_robustness.py", "03d_defender_distance.py", "04_coordination.py", "05_figures.py"]:
    print(f"--- {script}")
    subprocess.run([sys.executable, str(ROOT / "scripts" / script)], check=True, env=os.environ)

import pandas as pd  # noqa: E402

u = pd.read_parquet(tmp / "data" / "processed" / "uplift.parquet")
own_third = u["x_start"] < -17.5
lo, hi = u.loc[own_third, "tau"].mean(), u.loc[~own_third, "tau"].mean()
print(f"planted effect check: mean tau own third={lo:+.4f} (expect > 0), elsewhere={hi:+.4f} (expect < 0)")
assert lo > 0 > hi, "uplift model did not recover the planted press effect"

import json  # noqa: E402

# A regain is the defence having the next possession: intercepted passes count, shots do not.
assert u.loc[u["end_type"] == "possession_loss", "regain"].all()
assert 0 < u.loc[u["end_type"] == "pass", "regain"].mean() < 1
assert not u.loc[u["end_type"] == "shot", "regain"].any()

# Distances by hand: carrier 1 at the origin, defenders 5 m and 10 m away; the keeper and a teammate are ignored.
from csas import coordination  # noqa: E402

m = tmp / "data" / "raw" / "1"
m.mkdir()
roles = {1: ("A", "CF"), 2: ("A", "CM"), 11: ("B", "GK"), 12: ("B", "CB"), 13: ("B", "LB")}
(m / "match.json").write_text(json.dumps({"players": [
    {"id": i, "team_id": t, "player_role": {"acronym": r}} for i, (t, r) in roles.items()]}))
xy = {1: (0, 0), 2: (1, 0), 11: (0, 2), 12: (6, 8), 13: (3, 4)}
(m / "tracking.jsonl").write_text(json.dumps(
    {"frame": 50, "player_data": [{"player_id": i, "x": x, "y": y} for i, (x, y) in xy.items()]}))
dist = coordination.defender_distance(pd.DataFrame({"match_id": [1], "event_id": ["e"], "frame_start": [60],
                                                "player_id": [1], "def_team_id": ["B"]}), 1).iloc[0]
assert (dist["dist1"], dist["dist2"]) == (5, 10)

diag = json.loads((tmp / "outputs" / "tables" / "diagnostics.json").read_text())
print("diagnostics:", {k: round(v, 4) for k, v in diag.items()})
print("smoke test passed; outputs in", tmp)
