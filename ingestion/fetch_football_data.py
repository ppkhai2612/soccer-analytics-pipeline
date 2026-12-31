"""
Fetches recent match results, standings, and top scorers from
football-data.org (free tier). Covers the top 5 European leagues
plus Champions League with live/current season data.

Free tier: 10 requests/minute, no credit card required.
Get your key at: https://www.football-data.org/client/register

Usage:
    python ingestion/fetch_football_data.py --api-key YOUR_KEY
    python ingestion/fetch_football_data.py --api-key YOUR_KEY --league PL
"""

import argparse
import json
import time
from pathlib import Path

import requests
from rich.console import Console

console = Console()

BASE_URL = "https://api.football-data.org/v4"

# Free tier competitions
LEAGUES = {
    "PL":  "Premier League",
    "PD":  "La Liga",
    "BL1": "Bundesliga",
    "SA":  "Serie A",
    "FL1": "Ligue 1",
    "CL":  "Champions League",
}

RAW_DIR = Path("data/raw/football_data")


def get(endpoint: str, api_key: str) -> dict:
    """Make a rate-limited GET request to football-data.org."""
    url = f"{BASE_URL}{endpoint}"
    headers = {"X-Auth-Token": api_key}
    resp = requests.get(url, headers=headers, timeout=15)

    if resp.status_code == 429:
        console.print("[yellow]Rate limited — waiting 60s...[/yellow]")
        time.sleep(60)
        return get(endpoint, api_key)

    resp.raise_for_status()
    time.sleep(6.5)  # stay under 10 req/min for free tier
    return resp.json()


def save(data: dict, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2), encoding="utf-8")


def fetch_league(code: str, api_key: str) -> None:
    name = LEAGUES.get(code, code)
    console.rule(f"{name} ({code})")

    # Standings
    console.print("  Fetching standings...")
    try:
        standings = get(f"/competitions/{code}/standings", api_key)
        save(standings, RAW_DIR / code / "standings.json")
        console.print(f"  [green]standings -> {RAW_DIR / code / 'standings.json'}[/green]")
    except Exception as e:
        console.print(f"  [red]standings failed: {e}[/red]")

    # Recent matches
    console.print("  Fetching recent matches...")
    try:
        matches = get(f"/competitions/{code}/matches?status=FINISHED", api_key)
        save(matches, RAW_DIR / code / "matches_recent.json")
        n = len(matches.get("matches", []))
        console.print(f"  [green]matches ({n}) -> {RAW_DIR / code / 'matches_recent.json'}[/green]")
    except Exception as e:
        console.print(f"  [red]matches failed: {e}[/red]")

    # Top scorers
    console.print("  Fetching top scorers...")
    try:
        scorers = get(f"/competitions/{code}/scorers?limit=20", api_key)
        save(scorers, RAW_DIR / code / "scorers.json")
        console.print(f"  [green]scorers -> {RAW_DIR / code / 'scorers.json'}[/green]")
    except Exception as e:
        console.print(f"  [red]scorers failed: {e}[/red]")


def main() -> None:
    parser = argparse.ArgumentParser(description="Fetch football-data.org data")
    parser.add_argument("--api-key", required=True, help="football-data.org API key")
    parser.add_argument("--league", default="all", help="League code (PL/PD/BL1/SA/FL1/CL) or 'all'")
    args = parser.parse_args()

    codes = list(LEAGUES.keys()) if args.league == "all" else [args.league.upper()]

    for code in codes:
        fetch_league(code, args.api_key)

    console.print("\n[bold green]Done. Football-data.org raw data saved.[/bold green]")


if __name__ == "__main__":
    main()