"""Combine the per-match CSVs into data/processed/{pp,obe,matches}.parquet.

Usage: .venv/bin/python scripts/02_build_tables.py
Prints row counts only.
"""
import json

import _path  # noqa: F401

from csas import load
from csas.config import RAW

ids = json.loads((RAW / "match_ids.json").read_text())
pp, obe, meta = load.build_tables(ids)
print(f"matches={meta['match_id'].nunique()} player_possessions={len(pp)} engagements={len(obe)}")
