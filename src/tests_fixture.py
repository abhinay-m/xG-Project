import pandas as pd


def shot_fixture() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "comp": ["eng"], "season": ["2425"], "match_id": [123],
            "event_id": [2], "event_id_sub": [0], "period": ["FirstHalf"],
            "minute": [7], "second": [47], "expanded_minute": [7],
            "team_id": [32], "team": ["Man Utd"], "is_home": [True],
            "opponent_id": [10], "player_id": [11], "player": ["Example"],
            "result": ["SavedShot"], "is_goal": [False], "is_own_goal": [False],
            "is_blocked": [False], "is_penalty": [False], "is_shootout": [False],
            "is_disallowed": [False], "x": [86.7], "y": [27.8],
            "distance_m": [20.5], "visible_angle": [0.24], "xg": [0.05],
            "xg_model": ["openplay_xg_v1"], "assist_player_id": [None],
            "assist_player": [None], "assist_type": [None], "body_part": ["Right Foot"],
            "play_pattern": ["Regular Play"], "shot_zone": ["Box Right"],
        }
    )
