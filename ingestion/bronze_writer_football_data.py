"""
Reads football-data.org raw JSON and writes typed Parquet to:
  data/bronze/football_data/standings.parquet
  data/bronze/football_data/matches.parquet
  data/bronze/football_data/scorers.parquet

Usage:
    python ingestion/bronze_writer_football_data.py
"""

import json
from pathlib import Path
from datetime import datetime, timezone

import polars as pl
from rich.console import Console

console = Console()

RAW_DIR    = Path("data/raw/football_data")
BRONZE_DIR = Path("data/bronze/football_data")

LEAGUES = ["PL", "PD", "BL1", "SA", "FL1", "CL"]


def now_utc() -> str:
    return datetime.now(timezone.utc).isoformat()


# Standings
def write_standings() -> None:
    rows = []
    ingested_at = now_utc()

    for code in LEAGUES:
        path = RAW_DIR / code / "standings.json"
        if not path.exists():
            console.print(f"[yellow]No standings for {code}[/yellow]")
            continue

        data = json.loads(path.read_text(encoding="utf-8"))
        comp = data.get("competition", {})
        season = data.get("season", {})

        for standing_group in data.get("standings", []):
            stage = standing_group.get("stage", "")
            stype = standing_group.get("type", "TOTAL")

            for entry in standing_group.get("table", []):
                team = entry.get("team", {})
                rows.append({
                    "league_code":       code,
                    "league_name":       comp.get("name"),
                    "season_id":         season.get("id"),
                    "season_start_date": str(season.get("startDate", "")),
                    "season_end_date":   str(season.get("endDate", "")),
                    "stage":             stage,
                    "standing_type":     stype,
                    "position":          entry.get("position"),
                    "team_id":           team.get("id"),
                    "team_name":         team.get("name"),
                    "team_short_name":   team.get("shortName"),
                    "played":            entry.get("playedGames"),
                    "won":               entry.get("won"),
                    "drawn":             entry.get("draw"),
                    "lost":              entry.get("lost"),
                    "goals_for":         entry.get("goalsFor"),
                    "goals_against":     entry.get("goalsAgainst"),
                    "goal_diff":         entry.get("goalDifference"),
                    "points":            entry.get("points"),
                    "form":              entry.get("form"),
                    "ingested_at":       ingested_at,
                })

    if not rows:
        console.print("[red]No standings data found[/red]")
        return

    df = pl.DataFrame(rows)
    out = BRONZE_DIR / "standings.parquet"
    out.parent.mkdir(parents=True, exist_ok=True)
    df.write_parquet(out)
    console.print(f"[green]standings -> {out} ({len(df)} rows)[/green]")


# Matches
def write_matches() -> None:
    rows = []
    ingested_at = now_utc()

    for code in LEAGUES:
        path = RAW_DIR / code / "matches_recent.json"
        if not path.exists():
            continue

        data = json.loads(path.read_text(encoding="utf-8"))
        comp = data.get("competition", {})

        for m in data.get("matches", []):
            home = m.get("homeTeam", {})
            away = m.get("awayTeam", {})
            score = m.get("score", {})
            full  = score.get("fullTime", {})
            half  = score.get("halfTime", {})

            rows.append({
                "league_code":       code,
                "league_name":       comp.get("name"),
                "match_id":          m.get("id"),
                "utc_date":          str(m.get("utcDate", "")),
                "status":            m.get("status"),
                "matchday":          m.get("matchday"),
                "stage":             m.get("stage"),
                "home_team_id":      home.get("id"),
                "home_team_name":    home.get("name"),
                "home_team_short":   home.get("shortName"),
                "away_team_id":      away.get("id"),
                "away_team_name":    away.get("name"),
                "away_team_short":   away.get("shortName"),
                "home_score":        full.get("home"),
                "away_score":        full.get("away"),
                "home_ht_score":     half.get("home"),
                "away_ht_score":     half.get("away"),
                "winner":            score.get("winner"),
                "ingested_at":       ingested_at,
            })

    if not rows:
        console.print("[red]No match data found[/red]")
        return

    df = pl.DataFrame(rows)
    out = BRONZE_DIR / "matches.parquet"
    out.parent.mkdir(parents=True, exist_ok=True)
    df.write_parquet(out)
    console.print(f"[green]live matches -> {out} ({len(df)} rows)[/green]")


# Scorers
def write_scorers() -> None:
    rows = []
    ingested_at = now_utc()

    for code in LEAGUES:
        path = RAW_DIR / code / "scorers.json"
        if not path.exists():
            continue

        data = json.loads(path.read_text(encoding="utf-8"))
        comp = data.get("competition", {})
        season = data.get("season", {})

        for entry in data.get("scorers", []):
            player = entry.get("player", {})
            team   = entry.get("team", {})
            rows.append({
                "league_code":   code,
                "league_name":   comp.get("name"),
                "season_id":     season.get("id"),
                "player_id":     player.get("id"),
                "player_name":   player.get("name"),
                "player_dob":    str(player.get("dateOfBirth", "")),
                "nationality":   player.get("nationality"),
                "position":      player.get("position"),
                "team_id":       team.get("id"),
                "team_name":     team.get("name"),
                "goals":         entry.get("goals"),
                "assists":       entry.get("assists"),
                "penalties":     entry.get("penalties"),
                "played_matches":entry.get("playedMatches"),
                "ingested_at":   ingested_at,
            })

    if not rows:
        console.print("[red]No scorers data found[/red]")
        return

    df = pl.DataFrame(rows)
    out = BRONZE_DIR / "scorers.parquet"
    out.parent.mkdir(parents=True, exist_ok=True)
    df.write_parquet(out)
    console.print(f"[green]scorers -> {out} ({len(df)} rows)[/green]")


# Entry point
def run() -> None:
    console.rule("Football-Data.org Bronze Writer")
    write_standings()
    write_matches()
    write_scorers()
    console.print("\n[bold green]Football-data.org bronze layer complete.[/bold green]")


if __name__ == "__main__":
    run()