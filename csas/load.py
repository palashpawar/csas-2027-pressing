"""Read the per-match dynamic-event CSVs into two tidy tables: player possessions and on-ball engagements."""
import json

import numpy as np
import pandas as pd

from .config import OBE_TYPE_IDS, OBE_TYPE_NAMES, PROCESSED, RAW

BOOL_MAP = {"True": True, "False": False, "TRUE": True, "FALSE": False, "true": True, "false": False}


def _coerce_bools(df: pd.DataFrame) -> pd.DataFrame:
    for col in df.columns[df.dtypes == object]:
        vals = set(df[col].dropna().unique()[:10])
        if vals and vals <= set(BOOL_MAP):
            df[col] = df[col].map(BOOL_MAP).astype("boolean")
    return df


def match_meta(match_id: int) -> dict:
    """Competition, home/away teams and a player -> team map from match.json."""
    p = RAW / str(match_id) / "match.json"
    if not p.exists():
        return {"match_id": match_id}
    m = json.loads(p.read_text())
    comp = (m.get("competition_edition") or {}).get("name") or (m.get("competition") or {}).get("name")
    return {
        "match_id": match_id,
        "competition": comp,
        "date": m.get("date_time"),
        "home_team_id": (m.get("home_team") or {}).get("id"),
        "away_team_id": (m.get("away_team") or {}).get("id"),
        "home_team": (m.get("home_team") or {}).get("short_name"),
        "away_team": (m.get("away_team") or {}).get("short_name"),
    }


def load_match(match_id: int) -> tuple[pd.DataFrame, pd.DataFrame]:
    df = pd.read_csv(RAW / str(match_id) / "dynamic_events.csv", low_memory=False)
    df = _coerce_bools(df)
    df["match_id"] = match_id
    is_obe = df["event_type_id"].isin(OBE_TYPE_IDS) | df["event_type"].isin(OBE_TYPE_NAMES)
    pp = df[df["event_type"] == "player_possession"].copy()  # copy also de-fragments the wide frame
    obe = df[is_obe].copy()
    return pp, obe


def build_tables(match_ids: list[int]) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Concatenate every match and write data/processed/{pp,obe,matches}.parquet."""
    pps, obes, metas = [], [], []
    for mid in match_ids:
        if not (RAW / str(mid) / "dynamic_events.csv").exists():
            continue
        pp, obe = load_match(mid)
        pps.append(pp)
        obes.append(obe)
        metas.append(match_meta(mid))
    pp = pd.concat(pps, ignore_index=True).copy()
    obe = pd.concat(obes, ignore_index=True)
    meta = pd.DataFrame(metas)

    # Defending team for each possession = the other team in the match.
    pp = pp.merge(meta[["match_id", "home_team_id", "away_team_id", "competition"]], on="match_id", how="left")
    pp["def_team_id"] = np.where(pp["team_id"] == pp["home_team_id"], pp["away_team_id"], pp["home_team_id"])
    pp = pp.drop(columns=["home_team_id", "away_team_id"])

    pp.to_parquet(PROCESSED / "pp.parquet")
    obe.to_parquet(PROCESSED / "obe.parquet")
    meta.to_parquet(PROCESSED / "matches.parquet")
    return pp, obe, meta


def read_tables():
    return (pd.read_parquet(PROCESSED / "pp.parquet"),
            pd.read_parquet(PROCESSED / "obe.parquet"),
            pd.read_parquet(PROCESSED / "matches.parquet"))
