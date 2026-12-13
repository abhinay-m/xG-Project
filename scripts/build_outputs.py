"""Rebuild all project analytical outputs from tracked OpenPlay raw files."""

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import pandas as pd

from src.calibration import calibration_table, finishing_uncertainty, write_calibration_table
from src.canonical_matches import to_dim_match
from src.canonical_people import to_dim_player
from src.canonical_shots import to_fact_shots, write_fact_shots
from src.context_analysis import manager_performance, premier_league_team_benchmark, write_context_table
from src.finishing import aggregate_finishing, write_finishing_table
from src.game_state_analysis import aggregate_game_state, state_exposure, write_game_state_table
from src.player_analysis import player_chance_creation, player_shooting, write_player_table
from src.score_state import reconstruct_score_state
from src.shot_location import add_shot_location_features, write_shot_location_table
from src.team_scope import MANCHESTER_UNITED_TEAM_ID, TARGET_SEASONS


RAW = ROOT / "data" / "raw" / "openplay"
PROCESSED = ROOT / "data" / "processed"
DERIVED = ROOT / "data" / "derived"
LABELS = {code: f"20{code[:2]}/{code[2:]}" for code in TARGET_SEASONS}


def main() -> None:
    raw_matches = pd.read_parquet(RAW / "matches.parquet")
    raw_shots = pd.read_parquet(RAW / "shots.parquet")
    dim_player = to_dim_player(pd.read_parquet(RAW / "players.parquet"))
    target_matches = raw_matches[raw_matches["comp"].eq("eng") & raw_matches["season"].isin(TARGET_SEASONS)]
    dim_match = to_dim_match(target_matches)
    united_shots = raw_shots[raw_shots["comp"].eq("eng") & raw_shots["season"].isin(TARGET_SEASONS) & raw_shots["team_id"].eq(MANCHESTER_UNITED_TEAM_ID)]
    fact = to_fact_shots(united_shots, dim_match, dim_player)
    write_fact_shots(fact, PROCESSED / "fact_shots.parquet")

    event_columns = ["match_id", "event_id", "event_id_sub", "expanded_minute", "minute", "second", "period", "team_id", "type", "is_goal", "q_GoalDisallowed", "q_OwnGoal"]
    score_parts = []
    exposure_parts = []
    united_matches = dim_match[dim_match.home_team_id.eq(MANCHESTER_UNITED_TEAM_ID) | dim_match.away_team_id.eq(MANCHESTER_UNITED_TEAM_ID)]
    for code in TARGET_SEASONS:
        events = pd.read_parquet(RAW / f"events_eng_{code}.parquet", columns=event_columns)
        scope = united_matches[united_matches.season.eq(LABELS[code])]
        scoped_events = events[events.match_id.isin(scope.source_match_id)]
        score_parts.append(reconstruct_score_state(scoped_events, fact[fact.season.eq(LABELS[code])], dim_match))
        exposure_parts.append(state_exposure(scoped_events, scope, MANCHESTER_UNITED_TEAM_ID))
    scored = pd.concat(score_parts, ignore_index=True)
    write_fact_shots(scored, PROCESSED / "fact_shots_with_score_state.parquet")
    write_shot_location_table(add_shot_location_features(fact), DERIVED / "shot_location.parquet")
    write_finishing_table(aggregate_finishing(scored), DERIVED / "finishing_by_season.parquet")
    write_game_state_table(aggregate_game_state(scored, pd.concat(exposure_parts, ignore_index=True)), DERIVED / "game_state_by_season.parquet")
    write_player_table(player_shooting(fact), DERIVED / "player_shooting.parquet")
    write_player_table(player_chance_creation(fact), DERIVED / "player_chance_creation.parquet")
    write_context_table(manager_performance(fact), DERIVED / "manager_performance.parquet")
    write_context_table(premier_league_team_benchmark(raw_shots, raw_matches), DERIVED / "premier_league_team_benchmark.parquet")
    write_calibration_table(calibration_table(fact), DERIVED / "xg_calibration.parquet")
    write_calibration_table(finishing_uncertainty(fact), DERIVED / "finishing_uncertainty.parquet")
    print(f"Rebuilt {len(scored):,} scored shots and all analytical outputs.")


if __name__ == "__main__":
    main()
