"""
Polars schema definitions for Bronze layer type enforcement.
All raw JSON fields are cast to these types before writing Parquet.

Note: statsbombpy pre-flattens all nested dicts, so columns are already
flat (e.g., pass_length, shot_statsbomb_xg) rather than nested objects.
"""

import polars as pl

COMPETITIONS_SCHEMA = {
    "competition_id": pl.Int32,
    "season_id": pl.Int32,
    "country_name": pl.Utf8,
    "competition_name": pl.Utf8,
    "competition_gender": pl.Utf8,
    "season_name": pl.Utf8,
}

MATCHES_SCHEMA = {
    "match_id": pl.Int32,
    "match_date": pl.Utf8,
    "kick_off": pl.Utf8,
    "competition_id": pl.Int32,
    "season_id": pl.Int32,
    "home_team_name": pl.Utf8,  # statsbombpy outputs team names, not IDs
    "away_team_name": pl.Utf8,
    "home_score": pl.Int32,
    "away_score": pl.Int32,
    "match_status": pl.Utf8,
    "stadium_name": pl.Utf8,
    "referee_name": pl.Utf8,
    "competition_stage_name": pl.Utf8,
}

# Columns present in every event (statsbombpy flat format)
EVENT_CORE_SCHEMA = {
    "id": pl.Utf8,
    "match_id": pl.Int32,
    "index": pl.Int32,
    "period": pl.Int32,
    "timestamp": pl.Utf8,
    "minute": pl.Int32,
    "second": pl.Int32,
    "type": pl.Utf8,
    "possession": pl.Int32,
    "possession_team": pl.Utf8,
    "possession_team_id": pl.Int32,
    "play_pattern": pl.Utf8,
    "team": pl.Utf8,
    "team_id": pl.Int32,
    "player": pl.Utf8,
    "player_id": pl.Float64,  # nullable (no player for some event types)
    "position": pl.Utf8,
    "location_x": pl.Float64,
    "location_y": pl.Float64,
    "duration": pl.Float64,
    "under_pressure": pl.Boolean,
    "off_camera": pl.Boolean,
    "out": pl.Boolean,
    "ingested_at": pl.Utf8,
}

# Pass-specific columns
EVENTS_PASS_SCHEMA = {
    "pass_length": pl.Float64,
    "pass_angle": pl.Float64,
    "pass_end_location": pl.Utf8,  # stored as "[x, y]" string
    "pass_outcome": pl.Utf8,
    "pass_recipient": pl.Utf8,
    "pass_recipient_id": pl.Float64,
    "pass_height": pl.Utf8,
    "pass_body_part": pl.Utf8,
    "pass_type": pl.Utf8,
    "pass_technique": pl.Utf8,
    "pass_cross": pl.Boolean,
    "pass_switch": pl.Boolean,
    "pass_through_ball": pl.Boolean,
    "pass_shot_assist": pl.Boolean,
    "pass_goal_assist": pl.Boolean,
    "pass_aerial_won": pl.Boolean,
}

# Shot-specific columns
EVENTS_SHOT_SCHEMA = {
    "shot_statsbomb_xg": pl.Float64,
    "shot_outcome": pl.Utf8,
    "shot_technique": pl.Utf8,
    "shot_body_part": pl.Utf8,
    "shot_type": pl.Utf8,
    "shot_end_location": pl.Utf8,
    "shot_first_time": pl.Boolean,
    "shot_open_goal": pl.Boolean,
    "shot_deflected": pl.Boolean,
    "shot_key_pass_id": pl.Utf8,
    "shot_aerial_won": pl.Boolean,
}

# Carry-specific columns
EVENTS_CARRY_SCHEMA = {
    "carry_end_location": pl.Utf8,
}

# Dribble-specific columns
EVENTS_DRIBBLE_SCHEMA = {
    "dribble_outcome": pl.Utf8,
    "dribble_overrun": pl.Boolean,
    "dribble_nutmeg": pl.Boolean,
    "dribble_no_touch": pl.Boolean,
}

# Duel-specific columns
EVENTS_DUEL_SCHEMA = {
    "duel_type": pl.Utf8,
    "duel_outcome": pl.Utf8,
}

# Clearance-specific columns
EVENTS_CLEARANCE_SCHEMA = {
    "clearance_aerial_won": pl.Boolean,
    "clearance_body_part": pl.Utf8,
    "clearance_head": pl.Boolean,
    "clearance_left_foot": pl.Boolean,
    "clearance_right_foot": pl.Boolean,
}

# Interception-specific columns
EVENTS_INTERCEPTION_SCHEMA = {
    "interception_outcome": pl.Utf8,
}

# Goalkeeper-specific columns
EVENTS_GOALKEEPER_SCHEMA = {
    "goalkeeper_type": pl.Utf8,
    "goalkeeper_outcome": pl.Utf8,
    "goalkeeper_position": pl.Utf8,
    "goalkeeper_technique": pl.Utf8,
    "goalkeeper_body_part": pl.Utf8,
    "goalkeeper_end_location": pl.Utf8,
}

# Substitution columns
EVENTS_SUBSTITUTION_SCHEMA = {
    "substitution_replacement": pl.Utf8,
    "substitution_replacement_id": pl.Float64,
    "substitution_outcome": pl.Utf8,
}

# Full events schema — merge all sub-schemas
EVENTS_FULL_SCHEMA = {
    **EVENT_CORE_SCHEMA,
    **EVENTS_PASS_SCHEMA,
    **EVENTS_SHOT_SCHEMA,
    **EVENTS_CARRY_SCHEMA,
    **EVENTS_DRIBBLE_SCHEMA,
    **EVENTS_DUEL_SCHEMA,
    **EVENTS_CLEARANCE_SCHEMA,
    **EVENTS_INTERCEPTION_SCHEMA,
    **EVENTS_GOALKEEPER_SCHEMA,
    **EVENTS_SUBSTITUTION_SCHEMA,
}

LINEUPS_SCHEMA = {
    "match_id": pl.Int32,
    "team_id": pl.Int32, # warning
    "team_name": pl.Utf8,
    "player_id": pl.Int32,
    "player_name": pl.Utf8,
    "player_nickname": pl.Utf8,
    "jersey_number": pl.Int32,
    "country_name": pl.Utf8,
    "ingested_at": pl.Utf8,
}