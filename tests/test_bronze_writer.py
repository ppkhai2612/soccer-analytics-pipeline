"""
Tests for the Bronze writer — validates schema enforcement and flattening logic.
Uses the statsbombpy pre-flattened format (no nested dicts).
"""

import json
import sys
from pathlib import Path

import polars as pl
import pytest

sys.path.insert(0, str(Path(__file__).parent.parent / "ingestion"))
from bronze_writer import _flatten_event_row


# Sample event in the statsbombpy pre-flattened format
SAMPLE_EVENT = {
    "id": "abc-123",
    "index": 5,
    "period": 1,
    "timestamp": "00:03:12.500",
    "minute": 3,
    "second": 12,
    "type": "Pass",
    "possession": 10,
    "possession_team": "Barcelona",
    "possession_team_id": 217,
    "play_pattern": "Regular Play",
    "team": "Barcelona",
    "team_id": 217,
    "player": "Lionel Messi",
    "player_id": 5503,
    "position": "Right Wing",
    "location": [60.3, 40.1],
    "duration": 0.8,
    "under_pressure": None,
    "off_camera": None,
    "out": None,
    # Pass-specific flat columns
    "pass_length": 12.5,
    "pass_angle": 1.23,
    "pass_end_location": [72.1, 35.0],
    "pass_outcome": None,  # None = completed pass
    "pass_recipient": "Xavi",
    "pass_recipient_id": 5211,
    "pass_height": "Ground Pass",
    "pass_body_part": "Right Foot",
    "pass_type": None,
    "pass_technique": None,
    "pass_cross": None,
    "pass_switch": None,
    "pass_through_ball": None,
    "pass_shot_assist": None,
    "pass_goal_assist": None,
    "pass_aerial_won": None,
    # Shot columns (all None for a pass event)
    "shot_statsbomb_xg": None,
    "shot_outcome": None,
    "shot_technique": None,
    "shot_body_part": None,
    "shot_type": None,
    "shot_end_location": None,
    "shot_first_time": None,
    "shot_open_goal": None,
    "shot_deflected": None,
    "shot_key_pass_id": None,
    "shot_aerial_won": None,
    # Others null
    "carry_end_location": None,
    "dribble_outcome": None,
    "dribble_overrun": None,
    "dribble_nutmeg": None,
    "dribble_no_touch": None,
    "duel_type": None,
    "duel_outcome": None,
    "clearance_aerial_won": None,
    "clearance_body_part": None,
    "clearance_head": None,
    "clearance_left_foot": None,
    "clearance_right_foot": None,
    "interception_outcome": None,
    "goalkeeper_type": None,
    "goalkeeper_outcome": None,
    "goalkeeper_position": None,
    "goalkeeper_technique": None,
    "goalkeeper_body_part": None,
    "goalkeeper_end_location": None,
    "substitution_replacement": None,
    "substitution_replacement_id": None,
    "substitution_outcome": None,
}

SHOT_EVENT = {
    **SAMPLE_EVENT,
    "id": "shot-456",
    "type": "Shot",
    "location": [108.0, 40.0],
    "shot_statsbomb_xg": 0.32,
    "shot_outcome": "Goal",
    "shot_technique": "Normal",
    "shot_body_part": "Right Foot",
    "shot_type": "Open Play",
    "shot_end_location": [120.0, 38.0, 1.2],
    "shot_first_time": True,
    "pass_length": None,
    "pass_end_location": None,
    "pass_recipient": None,
    "pass_recipient_id": None,
}


def test_flatten_event_basic_fields():
    row = _flatten_event_row(SAMPLE_EVENT, match_id=12345, ingested_at="2024-01-01T00:00:00Z")
    assert row["id"] == "abc-123"
    assert row["match_id"] == 12345
    assert row["minute"] == 3
    assert row["type"] == "Pass"
    assert row["player"] == "Lionel Messi"
    assert row["team"] == "Barcelona"
    assert row["possession_team_id"] == 217


def test_flatten_event_location():
    row = _flatten_event_row(SAMPLE_EVENT, match_id=12345, ingested_at="2024-01-01T00:00:00Z")
    assert row["location_x"] == pytest.approx(60.3)
    assert row["location_y"] == pytest.approx(40.1)


def test_flatten_event_pass_fields():
    row = _flatten_event_row(SAMPLE_EVENT, match_id=12345, ingested_at="2024-01-01T00:00:00Z")
    assert row["pass_length"] == pytest.approx(12.5)
    assert row["pass_recipient"] == "Xavi"
    assert row["pass_recipient_id"] == 5211
    # end_location is serialized as JSON string
    end_loc = json.loads(row["pass_end_location"])
    assert end_loc == [72.1, 35.0]


def test_flatten_event_shot_xg():
    row = _flatten_event_row(SHOT_EVENT, match_id=99, ingested_at="2024-01-01T00:00:00Z")
    assert row["shot_statsbomb_xg"] == pytest.approx(0.32)
    assert row["shot_outcome"] == "Goal"
    assert row["shot_first_time"] is True


def test_flatten_event_missing_location():
    event = {**SAMPLE_EVENT, "location": None}
    row = _flatten_event_row(event, match_id=1, ingested_at="2024-01-01T00:00:00Z")
    assert row["location_x"] is None
    assert row["location_y"] is None


def test_flatten_event_missing_player():
    event = {**SAMPLE_EVENT, "player": None, "player_id": None}
    row = _flatten_event_row(event, match_id=1, ingested_at="2024-01-01T00:00:00Z")
    assert row["player"] is None
    assert row["player_id"] is None


def test_null_location_list_columns():
    """pass_end_location / carry_end_location when None should produce None strings."""
    row = _flatten_event_row(SAMPLE_EVENT, match_id=1, ingested_at="2024-01-01T00:00:00Z")
    assert row["carry_end_location"] is None
    assert row["shot_end_location"] is None


def test_polars_dataframe_creation():
    rows = [
        _flatten_event_row(SAMPLE_EVENT, match_id=i, ingested_at="2024-01-01T00:00:00Z")
        for i in range(5)
    ]
    df = pl.DataFrame(rows)
    assert len(df) == 5
    assert "location_x" in df.columns
    assert "pass_end_location" in df.columns
    assert "shot_statsbomb_xg" in df.columns