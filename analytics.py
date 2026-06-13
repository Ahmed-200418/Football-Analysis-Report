"""
analytics.py – Comprehensive football match analytics from CSV data.

COMPREHENSIVE METRICS:
  • Possession % overall + per period + possession time
  • Team event counts: passes, shots, turnovers, free kicks
  • Turnover balance: caused vs conceded
  • Per-player action counts + composite score
  • Pass network: edges + node positions
  • Spatial: shot locations, turnovers, passes
  • Period-by-period: possession, passes, turnovers
  • Pass direction angles & categorization
  • Passing triangles & team combinations
"""

import numpy as np
import pandas as pd

N_PERIODS = 6    # split match into 6 equal-frame periods


# ── helpers ───────────────────────────────────────────────────────────────────

def _pct(n, d):
    return round(100 * n / d, 1) if d else 0


def _period_bins(max_frame: int, n: int = N_PERIODS):
    return np.linspace(0, max_frame + 1, n + 1)


# ── 1. possession & time ──────────────────────────────────────────────────────

def possession_overall(sm: pd.DataFrame) -> dict:
    owners = sm[sm['has_ball']].groupby('team').size()
    total  = owners.sum()
    return {t: _pct(owners.get(t, 0), total) for t in [1, 2]}


def possession_by_period(sm: pd.DataFrame) -> dict:
    """Returns {team: [pct_p1 .. pct_p6]}"""
    bins   = _period_bins(sm['frame'].max())
    labels = list(range(1, N_PERIODS + 1))
    s = sm.copy()
    s['period'] = pd.cut(s['frame'], bins=bins, labels=labels,
                         include_lowest=True).astype('Int64')
    result = {t: [] for t in [1, 2]}
    for p in labels:
        seg    = s[s['period'] == p]
        owners = seg[seg['has_ball']].groupby('team').size()
        total  = owners.sum()
        for t in [1, 2]:
            result[t].append(_pct(owners.get(t, 0), total))
    return result


def player_possession_time(sm: pd.DataFrame) -> dict:
    """Calculates possession time in seconds (assuming 10 FPS = 0.1s per frame)."""
    hb = sm[sm['has_ball']]
    res = {1: {}, 2: {}}
    for t in [1, 2]:
        counts = hb[hb['team'] == t]['player_id'].value_counts()
        res[t] = {int(pid): round(frames * 0.1, 1) for pid, frames in counts.items()}
    return res


# ── 2. event counts ───────────────────────────────────────────────────────────

def team_counts(ml: pd.DataFrame) -> dict:
    result = {}
    for t in [1, 2]:
        tm  = ml[ml['team'] == t]
        p   = tm[tm['subtype'] == 'Pass']
        sh  = tm[tm['subtype'] == 'Shot / Save']
        to  = tm[tm['subtype'] == 'Interception / Turnover']
        fk  = tm[tm['subtype'] == 'Free Kick']
        pd_ = p['dist_m'].dropna()
        fwd = int((p['dx'].fillna(0) > 0).sum())
        bwd = int((p['dx'].fillna(0) < 0).sum())
        result[t] = {
            'total_events': len(tm),
            'passes':       len(p),
            'shots':        len(sh),
            'turnovers':    len(to),
            'free_kicks':   len(fk),
            'avg_pass_m':   round(pd_.mean(), 1) if len(pd_) else 0,
            'max_pass_m':   round(pd_.max(),  1) if len(pd_) else 0,
            'fwd_passes':   fwd,
            'bwd_passes':   bwd,
        }
    return result


def events_by_period(ml: pd.DataFrame) -> dict:
    """Returns {team: {subtype: [c_p1 .. c_p6]}}"""
    bins   = _period_bins(ml['frame'].max())
    labels = list(range(1, N_PERIODS + 1))
    m = ml.copy()
    m['period'] = pd.cut(m['frame'], bins=bins, labels=labels,
                         include_lowest=True).astype('Int64')
    subtypes = ['Pass', 'Interception / Turnover', 'Shot / Save', 'Free Kick']
    result   = {}
    for t in [1, 2]:
        result[t] = {}
        tm = m[m['team'] == t]
        for st in subtypes:
            sub = tm[tm['subtype'] == st]
            result[t][st] = [len(sub[sub['period'] == p]) for p in labels]
    return result


def passes_by_period(ml: pd.DataFrame) -> dict:
    ebp = events_by_period(ml)
    return {t: ebp[t]['Pass'] for t in [1, 2]}


def turnovers_by_period(ml: pd.DataFrame) -> dict:
    ebp = events_by_period(ml)
    return {t: ebp[t]['Interception / Turnover'] for t in [1, 2]}


def turnover_balance(ml: pd.DataFrame) -> dict:
    to     = ml[ml['subtype'] == 'Interception / Turnover']
    caused = to.groupby('team').size().to_dict()
    return {
        t: {
            'caused':   caused.get(t, 0),
            'conceded': sum(caused.get(o, 0) for o in [1, 2] if o != t)
        }
        for t in [1, 2]
    }


# ── 3. passing directions & triangles ─────────────────────────────────────────

def pass_directions(ml: pd.DataFrame) -> dict:
    p = ml[ml['subtype'] == 'Pass'].dropna(subset=['dx', 'dy'])
    res = {1: {}, 2: {}}
    for t in [1, 2]:
        tp = p[p['team'] == t].copy()
        tp['angle'] = np.degrees(np.arctan2(tp['dy'], tp['dx']))
        tp['angle_360'] = (tp['angle'] + 360) % 360
        res[t]['angles'] = tp['angle_360'].tolist()
        
        # Categorize
        fwd  = len(tp[(tp['angle_360'] <= 45) | (tp['angle_360'] >= 315)])
        bwd  = len(tp[(tp['angle_360'] >= 135) & (tp['angle_360'] <= 225)])
        lat  = len(tp) - fwd - bwd
        res[t]['distribution'] = {'Forward': fwd, 'Backward': bwd, 'Lateral': lat}
    return res


def passing_triangles(ml: pd.DataFrame) -> dict:
    res = {1: [], 2: []}
    for t in [1, 2]:
        passes = ml[(ml['team'] == t) & (ml['subtype'] == 'Pass')].dropna(subset=['player', 'receiver']).sort_values('frame')
        players = passes['player'].astype(int).tolist()
        receivers = passes['receiver'].astype(int).tolist()
        
        triangles = {}
        for i in range(len(players) - 2):
            p1, r1 = players[i], receivers[i]
            p2, r2 = players[i+1], receivers[i+1]
            p3, r3 = players[i+2], receivers[i+2]
            # A->B->C (where A passes to B, B passes to C)
            if r1 == p2 and r2 == p3:
                tri = f"P{p1} → P{p2} → P{p3}"
                triangles[tri] = triangles.get(tri, 0) + 1
                
        sorted_tri = sorted(triangles.items(), key=lambda x: x[1], reverse=True)[:5]
        res[t] = [{'combo': k, 'count': v} for k, v in sorted_tri]
    return res


# ── player rankings ───────────────────────────────────────────────────────────

def player_activity(ml: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for (t, pid), g in ml.groupby(['team', 'player'], dropna=True):
        p  = g[g['subtype'] == 'Pass']
        sh = g[g['subtype'] == 'Shot / Save']
        to = g[g['subtype'] == 'Interception / Turnover']
        fk = g[g['subtype'] == 'Free Kick']
        rows.append({
            'team': int(t), 'player': int(pid),
            'passes': len(p), 'shots': len(sh),
            'turnovers': len(to), 'free_kicks': len(fk),
            'total_actions': len(g),
            'avg_dist_m': round(g['dist_m'].dropna().mean(), 1)
                          if len(g['dist_m'].dropna()) else 0,
        })
    df = pd.DataFrame(rows)
    df['score'] = (df['passes'] * 1.0 + df['shots'] * 3.5 +
                   df['turnovers'] * 0.5 + df['free_kicks'] * 1.5).round(2)
    return df


def player_rankings(ml: pd.DataFrame) -> dict:
    act = player_activity(ml)
    result = {}
    for t in [1, 2]:
        result[t] = (act[act['team'] == t]
                     .sort_values('score', ascending=False)
                     .reset_index(drop=True))
    return result


# ── pass network & locs ───────────────────────────────────────────────────────

def pass_network(ml: pd.DataFrame, sm: pd.DataFrame, squads: dict) -> dict:
    passes = ml[(ml['subtype'] == 'Pass')].dropna(subset=['player', 'receiver'])
    avg_pos = sm.groupby(['team', 'player_id'])[['player_x', 'player_y']].mean()
    result  = {}
    for t in [1, 2]:
        tp    = passes[passes['team'] == t]
        edges = tp.groupby(['player', 'receiver']).size().reset_index(name='count')
        nodes = {}
        for pid in squads[t]:
            try:
                x, y = avg_pos.loc[(t, pid), ['player_x', 'player_y']]
                nodes[pid] = (float(x), float(y))
            except KeyError:
                pass
        result[t] = {'edges': edges, 'nodes': nodes}
    return result


def shot_locations(ml: pd.DataFrame) -> dict:
    sh = ml[ml['subtype'] == 'Shot / Save'].dropna(subset=['start_x', 'start_y'])
    return {
        t: [{'x': r['start_x'], 'y': r['start_y'],
             'player': int(r['player']) if pd.notna(r['player']) else '?',
             'frame': int(r['frame'])}
            for _, r in sh[sh['team'] == t].iterrows()]
        for t in [1, 2]
    }


def turnover_locations(ml: pd.DataFrame) -> dict:
    to = ml[ml['subtype'] == 'Interception / Turnover'].dropna(
        subset=['start_x', 'start_y'])
    return {
        t: list(zip(to[to['team'] == t]['start_x'],
                    to[to['team'] == t]['start_y']))
        for t in [1, 2]
    }


def pass_locations(ml: pd.DataFrame) -> dict:
    p = ml[ml['subtype'] == 'Pass'].dropna(
        subset=['start_x', 'start_y', 'end_x', 'end_y'])
    return {
        t: [{'x0': r['start_x'], 'y0': r['start_y'],
             'x1': r['end_x'],   'y1': r['end_y']}
            for _, r in p[p['team'] == t].iterrows()]
        for t in [1, 2]
    }


def player_involvement(ml: pd.DataFrame) -> dict:
    """Percentage of team's events involving each player."""
    res = {1: {}, 2: {}}
    
    for t in [1, 2]:
        team = ml[ml['team'] == t]
        total_events = len(team)
        
        if total_events == 0:
            continue
        
        # Count events where player is involved (passer or receiver)
        player_counts = team['player'].value_counts()
        
        for pid, count in player_counts.items():
            if pd.notna(pid):
                res[t][int(pid)] = _pct(count, total_events)
    
    return res


def field_bounds(ml: pd.DataFrame, sm: pd.DataFrame) -> dict:
    ball = sm.dropna(subset=['ball_x', 'ball_y'])
    ball = ball[(ball['ball_x'] > 0) & (ball['ball_x'] < 1200) &
                (ball['ball_y'] > 0) & (ball['ball_y'] < 1200)]
    ev = ml.dropna(subset=['start_x', 'start_y'])
    xs = pd.concat([ev['start_x'], ev['end_x'].dropna(), ball['ball_x']])
    ys = pd.concat([ev['start_y'], ev['end_y'].dropna(), ball['ball_y']])
    return {
        'x_min': float(xs.quantile(0.01)),
        'x_max': float(xs.quantile(0.99)),
        'y_min': float(ys.quantile(0.01)),
        'y_max': float(ys.quantile(0.99)),
    }


# ── master ────────────────────────────────────────────────────────────────────

def build(raw: dict) -> dict:
    ml, sm, squads = raw['ml'], raw['sm'], raw['squads']
    return {
        # meta
        'field_bounds'        : field_bounds(ml, sm),
        'squads'              : squads,
        'frame_range'         : (int(sm['frame'].min()), int(sm['frame'].max())),
        # possession
        'possession'          : possession_overall(sm),
        'possession_periods'  : possession_by_period(sm),
        'possession_time'     : player_possession_time(sm), 
        # events
        'team_counts'         : team_counts(ml),
        'events_by_period'    : events_by_period(ml),
        'passes_by_period'    : passes_by_period(ml),
        'turnovers_by_period' : turnovers_by_period(ml),
        'turnover_balance'    : turnover_balance(ml),
        # advanced sequences & passing
        'pass_directions'     : pass_directions(ml), 
        'triangles'           : passing_triangles(ml), 
        'player_involvement'  : player_involvement(ml),
        # players
        'player_rankings'     : player_rankings(ml),
        'player_activity'     : player_activity(ml),
        # networks / locations
        'pass_network'        : pass_network(ml, sm, squads),
        'shot_locs'           : shot_locations(ml),
        'turnover_locs'       : turnover_locations(ml),
        'pass_locs'           : pass_locations(ml),
        # raw pass-through
        'ml': ml, 'sm': sm,
    }