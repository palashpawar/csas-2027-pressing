"""Measure every pass of the given matches, and refuse to reuse a saved table after the code behind it has changed."""
import hashlib
import sys
from pathlib import Path

import pandas as pd
from joblib import Parallel, delayed

from . import approach, config, outcomes, tracking

PASSES, DETAILS = config.PROCESSED / "passes.parquet", config.PROCESSED / "details.parquet"


def fingerprint(*also) -> str:
    code = [Path(m.__file__) for m in (approach, config, outcomes, tracking)] + [Path(__file__), *also]
    return hashlib.sha256(b"".join(p.read_bytes() for p in code)).hexdigest()[:12]


def save(d: pd.DataFrame, path: Path, *also):
    d.attrs["made_by"] = fingerprint(*also)
    d.to_parquet(path)


def load(path: Path, *also, needed=True):
    """The saved table. If it's missing or older than the code: stop, or return None when it isn't needed."""
    d = pd.read_parquet(path) if path.exists() else None
    if d is not None and d.attrs.get("made_by") == fingerprint(*also):
        return d
    return sys.exit(f"{path.name} is missing or older than the code. Run 06, then 11.") if needed else None


def one(pp: pd.DataFrame) -> pd.DataFrame:
    """One match, from possessions and tracking to one row per completed pass."""
    match_id = pp["match_id"].iloc[0]
    passes = approach.completed_passes(pp)
    wanted = {f + o for f in passes["release"] for o in (-5, 0)} | set(passes["touch"])
    for a, b in zip(pp["frame_start"], pp["frame_end"]):
        wanted.update(range(a, b + 1))
    frames = tracking.read_frames(tracking.tracking_file(match_id), wanted)
    d = passes.merge(approach.approaches(passes, match_id, frames), on=["match_id", "event_id"])
    return outcomes.outcomes(d, pp, outcomes.control(pp, frames))


def measure(pp: pd.DataFrame, ids: list) -> pd.DataFrame:
    return pd.concat(Parallel(n_jobs=6)(delayed(one)(pp[pp["match_id"] == m]) for m in ids), ignore_index=True)
