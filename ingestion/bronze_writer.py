"""
Reads raw JSON files from data/raw/ and writes typed Parquet files to
data/bronze/. This is the type-enforcement boundary — schema errors are
caught here before any dbt model runs.

Note: statsbombpy returns pre-flattened DataFrames, so all nested fields
are already flat columns (e.g., pass_length, shot_statsbomb_xg).

Usage:
    python ingestion/bronze_writer.py --competition 11 --season 26
"""

import argparse
import json
from pathlib import Path
from datetime import datetime, timezone

import polars as pl
from rich.console import Console

from schema_definitions import (
    COMPETITIONS_SCHEMA,
    MATCHES_SCHEMA,
    EVENTS_FULL_SCHEMA,
    LINEUPS_SCHEMA,
)

console = Console()

RAW_DIR = Path("data/raw")
BRONZE_DIR = Path("data/bronze")


def now_utc() -> str:
    return datetime.now(timezone.utc).isoformat()


# Competitions
def write_competitions() -> None:
    path = RAW_DIR / "competitions.json"
    if not path.exists():
        console.print("[yellow]competitions.json not found, skipping[/yellow]")
        return

    df = pl.read_json(path)

    cols_to_keep = [c for c in COMPETITIONS_SCHEMA if c in df.columns]
    df = df.select(cols_to_keep).cast(
        {k: v for k, v in COMPETITIONS_SCHEMA.items() if k in cols_to_keep}
    )

    out = BRONZE_DIR / "competitions" / "competitions.parquet"
    out.parent.mkdir(parents=True, exist_ok=True)
    df.write_parquet(out)
    console.print(f"[green]competitions -> {out} ({len(df)} rows)[/green]")


# Matches
def write_matches(competition_id: int, season_id: int) -> list[int]:
    path = RAW_DIR / "matches" / str(competition_id) / f"{season_id}.json"
    if not path.exists():
        raise FileNotFoundError(f"Matches file not found: {path}")

    import pandas as pd
    raw = pd.read_json(path)

    # statsbombpy pre-flattens matches: home_team/away_team are strings (names),
    # competition/season are strings like "Spain - La Liga" / "2015/2016".
    # Team IDs must be derived from the events table during transformation.
    flat_rows = []
    for _, row in raw.iterrows():
        r = row.to_dict()
        flat = {
            "match_id": r.get("match_id"),
            "match_date": str(r.get("match_date", "")),
            "kick_off": str(r.get("kick_off", "")),
            "competition_id": competition_id,
            "season_id": season_id,
            "home_team_name": r.get("home_team"),
            "away_team_name": r.get("away_team"),
            "home_score": r.get("home_score"),
            "away_score": r.get("away_score"),
            "match_status": r.get("match_status"),
            "stadium_name": r.get("stadium", {}).get("name") if isinstance(r.get("stadium"), dict) else r.get("stadium"),
            "referee_name": r.get("referee", {}).get("name") if isinstance(r.get("referee"), dict) else r.get("referee"),
            "competition_stage_name": r.get("competition_stage", {}).get("name") if isinstance(r.get("competition_stage"), dict) else r.get("competition_stage"),
        }
        flat_rows.append(flat)

    df = pl.DataFrame(flat_rows)
    cast_map = {k: v for k, v in MATCHES_SCHEMA.items() if k in df.columns}
    df = df.cast(cast_map)

    out = BRONZE_DIR / "matches" / "matches.parquet"
    out.parent.mkdir(parents=True, exist_ok=True)

    if out.exists():
        existing = pl.read_parquet(out)
        df = pl.concat([existing, df]).unique(subset=["match_id"])

    df.write_parquet(out)
    console.print(f"[green]matches -> {out} ({len(df)} rows)[/green]")
    return df["match_id"].to_list()


# Events
def _parse_location(row: dict, prefix: str = "") -> tuple[float | None, float | None]:
    """Extract x, y from a location column that may be a list or None."""
    col = f"{prefix}location" if prefix else "location"
    val = row.get(col)
    if val is None:
        return None, None
    if isinstance(val, list) and len(val) >= 2:
        return val[0], val[1]
    return None, None


def _flatten_event_row(row: dict, match_id: int, ingested_at: str) -> dict:
    """
    Flatten one raw event dict (statsbombpy pre-flattened format) into
    a Bronze-ready dict matching EVENTS_FULL_SCHEMA.
    """
    loc_x, loc_y = _parse_location(row)

    flat: dict = {
        "id": row.get("id"),
        "match_id": match_id,
        "index": row.get("index"),
        "period": row.get("period"),
        "timestamp": str(row.get("timestamp", "") or ""),
        "minute": row.get("minute"),
        "second": row.get("second"),
        "type": row.get("type"),
        "possession": row.get("possession"),
        "possession_team": row.get("possession_team"),
        "possession_team_id": row.get("possession_team_id"),
        "play_pattern": row.get("play_pattern"),
        "team": row.get("team"),
        "team_id": row.get("team_id"),
        "player": row.get("player"),
        "player_id": row.get("player_id"),
        "position": row.get("position"),
        "location_x": loc_x,
        "location_y": loc_y,
        "duration": row.get("duration"),
        "under_pressure": row.get("under_pressure"),
        "off_camera": row.get("off_camera"),
        "out": row.get("out"),
        "ingested_at": ingested_at,
        # Pass columns
        "pass_length": row.get("pass_length"),
        "pass_angle": row.get("pass_angle"),
        "pass_end_location": json.dumps(row["pass_end_location"]) if row.get("pass_end_location") else None,
        "pass_outcome": row.get("pass_outcome"),
        "pass_recipient": row.get("pass_recipient"),
        "pass_recipient_id": row.get("pass_recipient_id"),
        "pass_height": row.get("pass_height"),
        "pass_body_part": row.get("pass_body_part"),
        "pass_type": row.get("pass_type"),
        "pass_technique": row.get("pass_technique"),
        "pass_cross": row.get("pass_cross"),
        "pass_switch": row.get("pass_switch"),
        "pass_through_ball": row.get("pass_through_ball"),
        "pass_shot_assist": row.get("pass_shot_assist"),
        "pass_goal_assist": row.get("pass_goal_assist"),
        "pass_aerial_won": row.get("pass_aerial_won"),
        # Shot columns
        "shot_statsbomb_xg": row.get("shot_statsbomb_xg"),
        "shot_outcome": row.get("shot_outcome"),
        "shot_technique": row.get("shot_technique"),
        "shot_body_part": row.get("shot_body_part"),
        "shot_type": row.get("shot_type"),
        "shot_end_location": json.dumps(row["shot_end_location"]) if row.get("shot_end_location") else None,
        "shot_first_time": row.get("shot_first_time"),
        "shot_open_goal": row.get("shot_open_goal"),
        "shot_deflected": row.get("shot_deflected"),
        "shot_key_pass_id": row.get("shot_key_pass_id"),
        "shot_aerial_won": row.get("shot_aerial_won"),
        # Carry columns
        "carry_end_location": json.dumps(row["carry_end_location"]) if row.get("carry_end_location") else None,
        # Dribble columns
        "dribble_outcome": row.get("dribble_outcome"),
        "dribble_overrun": row.get("dribble_overrun"),
        "dribble_nutmeg": row.get("dribble_nutmeg"),
        "dribble_no_touch": row.get("dribble_no_touch"),
        # Duel columns
        "duel_type": row.get("duel_type"),
        "duel_outcome": row.get("duel_outcome"),
        # Clearance columns
        "clearance_aerial_won": row.get("clearance_aerial_won"),
        "clearance_body_part": row.get("clearance_body_part"),
        "clearance_head": row.get("clearance_head"),
        "clearance_left_foot": row.get("clearance_left_foot"),
        "clearance_right_foot": row.get("clearance_right_foot"),
        # Interception columns
        "interception_outcome": row.get("interception_outcome"),
        # Goalkeeper columns
        "goalkeeper_type": row.get("goalkeeper_type"),
        "goalkeeper_outcome": row.get("goalkeeper_outcome"),
        "goalkeeper_position": row.get("goalkeeper_position"),
        "goalkeeper_technique": row.get("goalkeeper_technique"),
        "goalkeeper_body_part": row.get("goalkeeper_body_part"),
        "goalkeeper_end_location": json.dumps(row["goalkeeper_end_location"]) if row.get("goalkeeper_end_location") else None,
        # Substitution columns
        "substitution_replacement": row.get("substitution_replacement"),
        "substitution_replacement_id": row.get("substitution_replacement_id"),
        "substitution_outcome": row.get("substitution_outcome"),
    }

    return flat


def write_events(match_ids: list[int]) -> None:
    ingested_at = now_utc()
    all_rows = []

    for i, match_id in enumerate(match_ids, 1):
        path = RAW_DIR / "events" / f"{match_id}.json"
        if not path.exists():
            console.print(f"[yellow]  Events missing for match {match_id}, skipping[/yellow]")
            continue

        print(f"Reading file: {path}")

        raw_events = json.loads(path.read_text(encoding="utf-8"))
        for row in raw_events:
            all_rows.append(_flatten_event_row(row, match_id, ingested_at))

        if i % 10 == 0:
            console.print(f"  Processed {i}/{len(match_ids)} matches...")

    if not all_rows:
        console.print("[red]No events to write[/red]")
        return

    # Provide schema explicitly to avoid type inference failures when early
    # rows have all-null columns that later receive bool/float values.
    polars_schema = {
        k: v for k, v in EVENTS_FULL_SCHEMA.items()
    }
    df = pl.DataFrame(all_rows, schema=polars_schema, infer_schema_length=0)

    out = BRONZE_DIR / "events" / "events.parquet"
    out.parent.mkdir(parents=True, exist_ok=True)
    df.write_parquet(out, compression="snappy")

    console.print(f"[green]events -> {out} ({len(df):,} rows)[/green]")


# Lineups
def write_lineups(match_ids: list[int]) -> None:
    ingested_at = now_utc()
    all_rows = []

    for match_id in match_ids:
        path = RAW_DIR / "lineups" / f"{match_id}.json"
        if not path.exists():
            continue

        raw = json.loads(path.read_text(encoding="utf-8"))
        for row in raw:
            country = row.get("country") or {}
            all_rows.append({
                "match_id": match_id,
                "team_id": row.get("team_id"),
                "team_name": row.get("team_name"),
                "player_id": row.get("player_id"),
                "player_name": row.get("player_name"),
                "player_nickname": row.get("player_nickname"),
                "jersey_number": row.get("jersey_number"),
                "country_name": country.get("name") if isinstance(country, dict) else None,
                "ingested_at": ingested_at,
            })

    if not all_rows:
        console.print("[yellow]No lineup data found[/yellow]")
        return

    df = pl.DataFrame(all_rows)
    cast_map = {k: v for k, v in LINEUPS_SCHEMA.items() if k in df.columns}
    df = df.cast(cast_map)

    out = BRONZE_DIR / "lineups" / "lineups.parquet"
    out.parent.mkdir(parents=True, exist_ok=True)
    df.write_parquet(out, compression="snappy")
    console.print(f"[green]lineups -> {out} ({len(df):,} rows)[/green]")


# Entry point
def run(competition_id: int, season_id: int) -> None:
    console.rule("Bronze Writer")
    write_competitions()
    match_ids = write_matches(competition_id, season_id)
    console.print(f"\nWriting events for {len(match_ids)} matches...")
    write_events(match_ids)
    write_lineups(match_ids)
    console.print("\n[bold green]Bronze layer complete.[/bold green]")


def main() -> None:
    parser = argparse.ArgumentParser(description="Write Bronze Parquet from raw JSON")
    parser.add_argument("--competition", type=int, required=True)
    parser.add_argument("--season", type=int, required=True)
    args = parser.parse_args()
    run(args.competition, args.season)


if __name__ == "__main__":
    main()