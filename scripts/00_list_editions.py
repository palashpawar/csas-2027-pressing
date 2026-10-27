"""List the competition editions this account can access and how many matches each has.

Usage:
  .venv/bin/python scripts/00_list_editions.py                    # editions tied to this account
  .venv/bin/python scripts/00_list_editions.py --search "Super League" WSL
      searches every edition by name (no account filter) and tries to count matches for each hit
Prints ids and names only. Pick the NWSL 2025 and FAWSL 2024/25 ids for step 01.
"""
import argparse

import _path  # noqa: F401

from csas import api

ap = argparse.ArgumentParser()
ap.add_argument("--search", nargs="+", default=None, help="case-insensitive name fragments")
args = ap.parse_args()

c = api.client()
if args.search:
    eds = c.get_competition_editions()
    terms = [s.lower() for s in args.search]
    eds = [e for e in eds if any(t in (e.get("name") or "").lower() for t in terms)]
else:
    eds = api.competition_editions(c)

for ed in eds:
    try:
        n = f"{len(api.matches(c, ed['id']))} matches"
    except Exception as e:
        n = f"no access: {type(e).__name__}"
    print(f'{ed["id"]:>6}  {ed.get("name")}  ({n})')
