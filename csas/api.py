"""Thin wrapper over the SkillCorner client: list what the account can access and download match files.

Credentials come from SKILLCORNER_USERNAME / SKILLCORNER_PASSWORD (loaded from .env by config).
Nothing here prints event or tracking content, only ids, names and counts.
"""
import hashlib
import json
import time
from collections import Counter

import numpy as np

from skillcorner.client import SkillcornerClient

from .config import RAW, ROOT


# (connect, read) seconds. Read is the longest silence allowed mid-download, not the total time.
# 300 s leaves room for the server to prepare a full-match tracking file before it starts sending.
# Without a timeout a stalled request hangs forever.
TIMEOUT = (15, 300)


def client() -> SkillcornerClient:
    c = SkillcornerClient()
    request = c.session.request

    def request_with_timeout(*args, **kwargs):
        kwargs.setdefault("timeout", TIMEOUT)
        return request(*args, **kwargs)

    c.session.request = request_with_timeout
    c._ensure_authenticated()  # it otherwise waits for its own first request, which streaming bypasses
    return c


def competition_editions(c: SkillcornerClient) -> list[dict]:
    """Competition editions this account can access."""
    return c.get_competition_editions(params={"user": "true"})


def matches(c: SkillcornerClient, edition_id: int) -> list[dict]:
    return c.get_matches(params={"competition_edition": edition_id})


def match_dir(match_id: int):
    d = RAW / str(match_id)
    d.mkdir(parents=True, exist_ok=True)
    return d


def download_match(c: SkillcornerClient, match_id: int, tracking: bool = False, retries: int = 3) -> dict:
    """Download metadata + dynamic events (+ tracking) for one match. Skips files already on disk.

    Each file is written to a .part file and renamed only when complete, so an interrupted download
    is never mistaken for a cached one. Tracking is skipped for matches without dynamic events.
    """
    d = match_dir(match_id)
    jobs = [
        ("match.json", lambda path: _save_json(c.get_match(match_id=match_id), path)),
        ("dynamic_events.csv", lambda path: c.save_dynamic_events(
            match_id=match_id, filepath=str(path), params={"file_format": "csv"})),
    ]
    if tracking:
        jobs.append(("tracking.jsonl", lambda path: _stream_tracking(c, match_id, path)))

    status = {}
    for name, job in jobs:
        final, part = d / name, d / (name + ".part")
        if final.exists() and final.stat().st_size > 0:
            status[name] = "cached"
            continue
        if name == "tracking.jsonl" and not (d / "dynamic_events.csv").exists():
            status[name] = "skipped (no events)"
            continue
        for attempt in range(retries):
            try:
                part.unlink(missing_ok=True)  # the client opens in exclusive-create mode
                job(part)
                part.replace(final)
                status[name] = "ok"
                break
            except Exception as e:  # network / 429 / 5xx: back off and retry
                part.unlink(missing_ok=True)
                code = getattr(getattr(e, "response", None), "status_code", None)
                status[name] = f"error: {type(e).__name__}" + (f" {code}" if code else "")
                if code in (403, 404):  # not available for this match; retrying won't help
                    break
                time.sleep(2 ** attempt * 3)
    return status


def _stream_tracking(c: SkillcornerClient, match_id: int, path) -> None:
    """Stream the raw JSON Lines to disk. The client's own save parses the whole file into memory and rewrites it."""
    r = c.session.get(f"https://skillcorner.com/api/match/{match_id}/tracking/", stream=True,
                      params={"file_format": "jsonl", "data_version": 3})
    r.raise_for_status()
    with open(path, "wb") as fh:
        for chunk in r.iter_content(1 << 20):
            fh.write(chunk)
    if path.stat().st_size != int(r.headers.get("Content-Length", path.stat().st_size)):
        raise IOError("tracking download ended early")


def fingerprint(match_id: int) -> str:
    return hashlib.sha256(str(match_id).encode()).hexdigest()[:12]


def report_matches(match_ids: list[int]) -> tuple[list[int], list[int]]:
    """The matches the report used, among these ids: (the 50 used for planning, the 205 used for the test).
    matches_used.json lists them as fingerprints, so the code folder carries no SkillCorner ids."""
    used = json.loads((ROOT / "matches_used.json").read_text())
    return tuple([m for m in match_ids if fingerprint(m) in set(used[k])] for k in ("planning", "test"))


def balanced_sample(match_ids: list[int], n: int, seed: int = 0, n_periods: int = 5) -> list[int]:
    """Pick n matches (with dynamic events on disk) so every team appears about equally often
    and the picks are spread over the season. Uses only match.json metadata (teams, kickoff date).

    Greedy: repeatedly take the match whose two teams and season period are least covered so far,
    breaking ties in a seeded random order, so the same seed always gives the same sample.
    """
    rng = np.random.default_rng(seed)
    cand = []
    for mid in match_ids:
        d = RAW / str(mid)
        if not (d / "dynamic_events.csv").exists() or not (d / "match.json").exists():
            continue
        m = json.loads((d / "match.json").read_text())
        cand.append((mid, (m.get("home_team") or {}).get("id"), (m.get("away_team") or {}).get("id"),
                     m.get("date_time") or ""))
    if n >= len(cand):
        return [c[0] for c in cand]
    cand = [cand[i] for i in rng.permutation(len(cand))]
    order = sorted(range(len(cand)), key=lambda i: cand[i][3])  # chronological rank -> season period
    period = {i: r * n_periods // len(cand) for r, i in enumerate(order)}
    n_teams = len({t for c in cand for t in c[1:3]})
    team_target, period_target = 2 * n / n_teams, n / n_periods

    teams, periods, picked, left = Counter(), Counter(), [], list(range(len(cand)))
    for _ in range(n):
        best = min(left, key=lambda i: (teams[cand[i][1]] + teams[cand[i][2]]) / team_target
                   + periods[period[i]] / period_target)  # min keeps the first (random) on ties
        left.remove(best)
        mid, h, a, _ = cand[best]
        teams[h] += 1
        teams[a] += 1
        periods[period[best]] += 1
        picked.append(mid)
    return picked


def _save_json(obj, path):
    path.write_text(json.dumps(obj))
