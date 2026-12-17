"""Download match metadata and dynamic events (and optionally tracking) for the given editions.

Usage:
  .venv/bin/python scripts/01_download.py --editions 123 456            # events only (~2-5 MB/match)
  .venv/bin/python scripts/01_download.py --editions 123 456 --tracking  # + tracking (~100+ MB/match)
  .venv/bin/python scripts/01_download.py --editions 123 456 --tracking --report   # tracking for the report's 255 matches only
  .venv/bin/python scripts/01_download.py --editions 123 --tracking --sample 50   # how the 50 planning matches were first drawn:
      balanced across teams and the season, seeded. The draw depends on which matches are out, so use --report to repeat the report.
  Both write the planning matches to data/raw/tracking_sample.json, which 06 reads.
  add --limit 5 for a quick trial. Re-running skips finished files and resumes interrupted ones;
  tracking is only fetched for matches that have dynamic events.
Prints progress counts only.
"""
import argparse
import json
from collections import Counter

import _path  # noqa: F401

from csas import api
from csas.config import RAW

ap = argparse.ArgumentParser()
ap.add_argument("--editions", type=int, nargs="+", required=True)
ap.add_argument("--tracking", action="store_true")
ap.add_argument("--limit", type=int, default=None)
ap.add_argument("--sample", type=int, default=None, help="with --tracking: only this many matches, balanced by team")
ap.add_argument("--seed", type=int, default=0)
ap.add_argument("--report", action="store_true", help="with --tracking: only the matches the report used, with its planning/test split")
args = ap.parse_args()

c = api.client()
ids = []
for ed in args.editions:
    found = [m["id"] for m in api.matches(c, ed)]
    print(f"edition {ed}: {len(found)} matches" + ("  <- check the id with 00_list_editions.py" if not found else ""))
    ids += found
(RAW / "match_ids.json").write_text(json.dumps(ids))  # always the full list, even with --limit: 02 reads it
ids = ids[: args.limit] if args.limit else ids

tracked = set(ids)
if args.tracking and args.report:
    planning, test = api.report_matches(ids)
    (RAW / "tracking_sample.json").write_text(json.dumps(planning))
    print(f"matches the report used: {len(planning)} of 50 for planning, {len(test)} of 205 for the test")
    tracked = set(planning + test)
elif args.tracking and args.sample:
    # The sampler needs each match's metadata, so fetch metadata + events first (cached files are skipped).
    for mid in ids:
        api.download_match(c, mid)
    sample = api.balanced_sample(ids, args.sample, seed=args.seed)
    (RAW / "tracking_sample.json").write_text(json.dumps(sample))
    per_team = Counter()
    for mid in sample:
        m = json.loads((RAW / str(mid) / "match.json").read_text())
        per_team.update([m["home_team"]["id"], m["away_team"]["id"]])
    print(f"tracking sample: {len(sample)} matches, {min(per_team.values())}-{max(per_team.values())} per team "
          f"({len(per_team)} teams), seed {args.seed}")
    tracked = set(sample)

failed = 0
for i, mid in enumerate(ids, 1):
    st = api.download_match(c, mid, tracking=args.tracking and mid in tracked)
    bad = [k for k, v in st.items() if v.startswith("error")]
    failed += bool(bad)
    print(f"[{i}/{len(ids)}] match {mid}: " + ", ".join(f"{k}={v}" for k, v in st.items()))
print(f"done: {len(ids)} matches, {failed} with errors")
