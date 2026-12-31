"""
Downloads StatsBomb open data for a given competition/season and saves
raw JSON to data/raw/. This is Layer 0 — files are never modified here.

Usage:
    python ingestion/fetch_statsbomb.py --competition 11 --season 26
    python ingestion/fetch_statsbomb.py --list-competitions
"""

import argparse
from pathlib import Path

import pandas as pd
from rich.console import Console
from rich.table import Table
from statsbombpy import sb

console = Console()

RAW_DIR = Path("data/raw")


def list_competitions() -> None:
    comps = sb.competitions()
    table = Table(title="Available StatsBomb Competitions")
    table.add_column("competition_id", style="cyan")
    table.add_column("season_id", style="cyan")
    table.add_column("competition_name", style="green")
    table.add_column("season_name", style="yellow")
    table.add_column("country", style="magenta")

    for _, row in comps.iterrows():
        table.add_row(
            str(row["competition_id"]),
            str(row["season_id"]),
            row["competition_name"],
            row["season_name"],
            row["country_name"],
        )
    console.print(table)


def save_competitions(comps: pd.DataFrame) -> None:
    out = RAW_DIR / "competitions.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    comps.to_json(out, orient="records", indent=2)
    console.print(f"[green]Saved competitions -> {out}[/green]")


def save_matches(matches: pd.DataFrame, competition_id: int, season_id: int) -> None:
    out = RAW_DIR / "matches" / str(competition_id) / f"{season_id}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    matches.to_json(out, orient="records", indent=2)
    console.print(f"[green]Saved matches ({len(matches)}) -> {out}[/green]")


def save_events(events: pd.DataFrame, match_id: int) -> None:
    out = RAW_DIR / "events" / f"{match_id}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    events.to_json(out, orient="records", indent=2)


def save_lineups(lineups: pd.DataFrame, match_id: int) -> None:
    out = RAW_DIR / "lineups" / f"{match_id}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    lineups.to_json(out, orient="records", indent=2)


def fetch(competition_id: int, season_id: int) -> list[int]:
    console.rule(f"Fetching competition={competition_id} season={season_id}")

    # Competitions
    comps = sb.competitions()
    save_competitions(comps)

    # Matches
    console.print("Fetching match list...")
    matches = sb.matches(competition_id=competition_id, season_id=season_id)
    save_matches(matches, competition_id, season_id)

    match_ids = matches["match_id"].tolist()
    console.print(f"Found [bold]{len(match_ids)}[/bold] matches")

    # Events + Lineups per match
    for i, match_id in enumerate(match_ids, 1):
        console.print(f"  [{i}/{len(match_ids)}] match_id={match_id}")

        events_path = RAW_DIR / "events" / f"{match_id}.json"
        if not events_path.exists():
            events = sb.events(match_id=match_id)
            save_events(events, match_id)
        
        lineups_path = RAW_DIR / "lineups" / f"{match_id}.json"
        if not lineups_path.exists():
            lineups = sb.lineups(match_id=match_id)
            # lineups returns a dict of team_name → DataFrame; flatten it
            lineup_rows = []
            for team_name, df in lineups.items():
                df = df.copy()
                df["team_name"] = team_name
                lineup_rows.append(df)
            flat_lineups = pd.concat(lineup_rows, ignore_index=True)
            save_lineups(flat_lineups, match_id)

    console.print(f"\n[bold green]Done. Raw data in {RAW_DIR}/[/bold green]")
    return match_ids


def main() -> None:
    parser = argparse.ArgumentParser(description="Fetch StatsBomb open data")
    parser.add_argument("--competition", type=int, help="Competition ID")
    parser.add_argument("--season", type=int, help="Season ID")
    parser.add_argument(
        "--list-competitions",
        action="store_true",
        help="Print all available competitions and exit",
    )
    args = parser.parse_args()

    if args.list_competitions:
        list_competitions()
        return

    if not args.competition or not args.season:
        parser.error("--competition and --season are required unless --list-competitions")

    fetch(args.competition, args.season)
    

if __name__ == "__main__":
    main()