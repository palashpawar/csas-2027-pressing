"""Combine the per-match CSVs into data/processed/{pp,obe,matches}.parquet and the possession table.

Usage: .venv/bin/python scripts/02_build_tables.py
Prints row counts only.
"""
import json

import _path  # noqa: F401

from csas import features, load
from csas.config import PROCESSED, RAW

ids = json.loads((RAW / "match_ids.json").read_text())
pp, obe, meta = load.build_tables(ids)
d = features.possession_table(pp, obe)
d.to_parquet(PROCESSED / "possessions.parquet")
print(f"matches={meta['match_id'].nunique()} player_possessions={len(pp)} engagements={len(obe)} "
      f"analysis_possessions={len(d)} press_rate={d['pressed'].mean():.3f}")
