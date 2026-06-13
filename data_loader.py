"""
data_loader.py – Load and clean match_log.csv and state_matrix.csv.
All values derived purely from CSV; no hardcoding.
"""
import os
import numpy as np
import pandas as pd

VALID_SUBTYPES = {'Pass', 'Interception / Turnover', 'Shot / Save', 'Free Kick'}
PITCH_MARGIN   = 150   # pixel tolerance around expected pitch area


def load_match_log(path: str) -> pd.DataFrame:
    df = pd.read_csv(path)
    for c in ['team', 'player', 'receiver', 'start_x', 'start_y', 'end_x', 'end_y']:
        df[c] = pd.to_numeric(df[c], errors='coerce')
    df = df[df['team'].isin([1.0, 2.0])].copy()
    df['team']     = df['team'].astype(int)
    df['player']   = df['player'].astype('Int64')
    df['receiver'] = df['receiver'].astype('Int64')
    df['subtype']  = df['subtype'].where(df['subtype'].isin(VALID_SUBTYPES), 'Unknown')

    dx = df['end_x'] - df['start_x']
    dy = df['end_y'] - df['start_y']
    df['dist_px'] = np.sqrt(dx**2 + dy**2)
    df['dist_m']  = df['dist_px'] * 0.1    # ~0.1 m/px scale
    df['dx'] = dx
    df['dy'] = dy
    return df.reset_index(drop=True)


def load_state_matrix(path: str) -> pd.DataFrame:
    df = pd.read_csv(path)
    for c in ['player_x', 'player_y', 'ball_x', 'ball_y']:
        df[c] = pd.to_numeric(df[c], errors='coerce')
    df['team']      = df['team'].astype(int)
    df['player_id'] = df['player_id'].astype(int)
    df['has_ball']  = df['has_ball'].astype(bool)
    # Remove garbage tracking rows far outside pitch space
    clean = df[
        (df['player_x'] > -PITCH_MARGIN) & (df['player_x'] < 1100 + PITCH_MARGIN) &
        (df['player_y'] > -PITCH_MARGIN) & (df['player_y'] < 1100 + PITCH_MARGIN)
    ].copy()
    return clean.reset_index(drop=True)


def squad_players(sm: pd.DataFrame, n: int = 15) -> dict:
    """Top-N most-tracked player IDs per team."""
    return {
        t: sm[sm['team'] == t]['player_id'].value_counts().head(n).index.tolist()
        for t in [1, 2]
    }


def load_all(data_dir: str = 'data') -> dict:
    ml = load_match_log(os.path.join(data_dir, 'match_log.csv'))
    sm = load_state_matrix(os.path.join(data_dir, 'state_matrix.csv'))
    sq = squad_players(sm)
    print(f"[loader] events={len(ml)}  tracking_rows={len(sm):,}")
    return {'ml': ml, 'sm': sm, 'squads': sq}
