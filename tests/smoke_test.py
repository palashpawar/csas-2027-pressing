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
for script in ["02_build_tables.py", "03_fit_value.py", "03b_robustness.py", "04_coordination.py", "05_figures.py"]:
    print(f"--- {script}")
    subprocess.run([sys.executable, str(ROOT / "scripts" / script)], check=True, env=os.environ)

import pandas as pd  # noqa: E402

u = pd.read_parquet(tmp / "data" / "processed" / "uplift.parquet")
own_third = u["x_start"] < -17.5
lo, hi = u.loc[own_third, "tau"].mean(), u.loc[~own_third, "tau"].mean()
print(f"planted effect check: mean tau own third={lo:+.4f} (expect > 0), elsewhere={hi:+.4f} (expect < 0)")
assert lo > 0 > hi, "uplift model did not recover the planted press effect"

import json  # noqa: E402

diag = json.loads((tmp / "outputs" / "tables" / "diagnostics.json").read_text())
print("diagnostics:", {k: round(v, 4) for k, v in diag.items()})
print("smoke test passed; outputs in", tmp)
