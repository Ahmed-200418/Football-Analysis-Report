"""
visualizations.py – Wyscout-style charts generated purely from CSV data.

Includes all original visualisations plus new advanced charts:
  • Pass Directions (Radial Plot)
  • Player Possession (Bar Chart)
"""
import os, warnings
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.colors import LinearSegmentedColormap
warnings.filterwarnings('ignore')

# ── palette ───────────────────────────────────────────────────────────────────
BG      = '#0d1117'
SURF    = '#161b22'
GRID    = '#21262d'
TEXT    = '#e6edf3'
MUTED   = '#8b949e'
T1      = '#7B5EA7'   # purple
T2      = '#4CA3DD'   # blue
ACCENT  = '#f0a500'   # gold (best performer)
P_BG    = '#1a3a1a'   # pitch green
P_LINE  = 'white'

TC = {1: T1, 2: T2}
TN = {1: 'Team 1', 2: 'Team 2'}
PL = ['P1', 'P2', 'P3', 'P4', 'P5', 'P6']

plt.rcParams.update({
    'figure.facecolor': BG, 'axes.facecolor': BG,
    'axes.edgecolor': GRID, 'axes.labelcolor': TEXT,
    'xtick.color': TEXT, 'ytick.color': TEXT, 'text.color': TEXT,
    'grid.color': GRID, 'font.family': 'DejaVu Sans',
})


# ── pitch ─────────────────────────────────────────────────────────────────────

def _pitch(ax, b):
    """Draw simplified football pitch inside pixel bounds b."""
    x0, x1 = b['x_min'], b['x_max']
    y0, y1 = b['y_min'], b['y_max']
    w, h   = x1 - x0, y1 - y0
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    r      = min(w, h) * 0.09

    ax.set_facecolor(P_BG)
    ax.add_patch(mpatches.Rectangle((x0, y0), w, h, lw=2, ec=P_LINE, fc=P_BG, zorder=1))
    ax.plot([cx, cx], [y0, y1], P_LINE, lw=1, alpha=0.8, zorder=2)
    ax.add_patch(plt.Circle((cx, cy), r, fill=False, ec=P_LINE, lw=1, alpha=0.8, zorder=2))
    ax.plot(cx, cy, 'o', color=P_LINE, ms=3, zorder=2)
    
    bw, bh = w * 0.15, h * 0.40
    for bx in [x0, x1 - bw]:
        ax.add_patch(mpatches.Rectangle((bx, cy - bh / 2), bw, bh, lw=1, ec=P_LINE, fc='none', zorder=2))
        
    sw, sh2 = bw * 0.4, h * 0.18
    for bx in [x0, x1 - sw]:
        ax.add_patch(mpatches.Rectangle((bx, cy - sh2 / 2), sw, sh2, lw=1, ec=P_LINE, fc='none', zorder=2))
        
    gw, gh = w * 0.01, h * 0.09
    for gx in [x0 - gw, x1]:
        ax.add_patch(mpatches.Rectangle((gx, cy - gh / 2), gw, gh, lw=1, ec=P_LINE, fc='none', zorder=2))
        
    for px in [x0 + bw * 0.75, x1 - bw * 0.75]:
        ax.plot(px, cy, 'o', color=P_LINE, ms=3, zorder=2)

    ax.set_xlim(x0 - w * 0.06, x1 + w * 0.06)
    ax.set_ylim(y0 - h * 0.06, y1 + h * 0.06)
    ax.set_aspect('equal')
    ax.axis('off')


def _save(fig, path):
    fig.savefig(path, dpi=130, bbox_inches='tight',
                facecolor=BG, edgecolor='none')
    plt.close(fig)
    return path


# ── original visuals ──────────────────────────────────────────────────────────

def chart_period_metrics(s: dict, charts_dir: str) -> str:
    poss     = s['possession_periods']
    passes   = s['passes_by_period']
    to       = s['turnovers_by_period']
    ebp      = s['events_by_period']

    to_rate = {t: [] for t in [1, 2]}
    for t in [1, 2]:
        for pi in range(6):
            total = sum(ebp[t][st][pi] for st in ebp[t])
            rate  = round(100 * to[t][pi] / max(total, 1), 1)
            to_rate[t].append(rate)

    datasets = [
        ('Ball Possession %',       poss,    '%'),
        ('Passes / Period',         passes,  ''),
        ('Turnovers / Period',      to,      ''),
        ('Turnover Rate %',         to_rate, '%'),
    ]

    fig, axes = plt.subplots(2, 2, figsize=(12, 8))
    fig.patch.set_facecolor(BG)

    for ax, (title, data, unit) in zip(axes.flat, datasets):
        ax.set_facecolor(BG)
        for t in [1, 2]:
            vals = data[t]
            ax.plot(PL, vals, 'o-', color=TC[t], lw=2, ms=6, label=TN[t], zorder=4)
            for xi, yv in enumerate(vals):
                ax.annotate(f'{yv}{unit}', (PL[xi], yv),
                            textcoords='offset points', xytext=(0, 7),
                            ha='center', fontsize=7.5, color=TC[t])
        ax.axvline(2.5, color=MUTED, ls='--', lw=0.7, alpha=0.5)
        ax.set_title(title, fontsize=10, fontweight='bold', color=TEXT, pad=6)
        ax.grid(alpha=0.15); ax.tick_params(labelsize=8)
        ax.legend(fontsize=8, facecolor=SURF, edgecolor='none', loc='upper right')

    fig.suptitle('Period-by-Period Metrics', fontsize=13, fontweight='bold', color=TEXT, y=1.01)
    plt.tight_layout(pad=1.5)
    return _save(fig, os.path.join(charts_dir, 'period_metrics.png'))


def chart_team_stats(s: dict, charts_dir: str) -> str:
    tc  = s['team_counts']
    pos = s['possession']
    tb  = s['turnover_balance']

    stats = [
        ('Shots',             tc[1]['shots'],       tc[2]['shots']),
        ('Free Kicks',        tc[1]['free_kicks'],  tc[2]['free_kicks']),
        ('Possession %',      pos[1],               pos[2]),
        ('Total Passes',      tc[1]['passes'],      tc[2]['passes']),
        ('Fwd Passes',        tc[1]['fwd_passes'],  tc[2]['fwd_passes']),
        ('Bwd Passes',        tc[1]['bwd_passes'],  tc[2]['bwd_passes']),
        ('Avg Pass (m)',      tc[1]['avg_pass_m'],  tc[2]['avg_pass_m']),
        ('Turnovers Won',     tb[1]['caused'],      tb[2]['caused']),
        ('Turnovers Lost',    tb[1]['conceded'],    tb[2]['conceded']),
        ('Total Events',      tc[1]['total_events'],tc[2]['total_events']),
    ]

    labels = [s[0] for s in stats]
    v1 = [s[1] for s in stats]
    v2 = [s[2] for s in stats]

    fig, ax = plt.subplots(figsize=(10, 6))
    y = np.arange(len(labels))
    h = 0.35
    b1 = ax.barh(y + h/2, v1, h, color=T1, alpha=0.85, label=TN[1], zorder=3)
    b2 = ax.barh(y - h/2, v2, h, color=T2, alpha=0.85, label=TN[2], zorder=3)
    for bar, val in [(b1, v1), (b2, v2)]:
        clr = T1 if bar is b1 else T2
        for b, vv in zip(bar, val):
            if vv > 0:
                ax.text(b.get_width() + max(v1 + v2) * 0.01,
                        b.get_y() + b.get_height() / 2,
                        str(vv), va='center', fontsize=8.5,
                        color=clr, fontweight='bold')

    ax.set_yticks(y); ax.set_yticklabels(labels, fontsize=9.5)
    ax.set_title('Team Stats Comparison', fontsize=13, fontweight='bold', pad=10)
    ax.legend(facecolor=SURF, edgecolor='none', fontsize=10)
    ax.grid(axis='x', alpha=0.15, zorder=0)
    ax.set_axisbelow(True)
    plt.tight_layout()
    return _save(fig, os.path.join(charts_dir, 'team_stats.png'))


def chart_player_scores(s: dict, team: int, charts_dir: str) -> str:
    df = s['player_rankings'][team]
    if df.empty:
        return ''

    df = df.sort_values('score')
    labels = [f'P{int(r["player"])}' for _, r in df.iterrows()]
    scores = list(df['score'])
    max_s  = max(scores) if scores else 1
    colors = [ACCENT if sc == max_s else TC[team] for sc in scores]

    fig, ax = plt.subplots(figsize=(9, max(3, len(labels) * 0.52)))
    y = np.arange(len(labels))
    ax.barh(y, scores, color=colors, alpha=0.92, zorder=3)
    for yi, (lbl, sc) in enumerate(zip(labels, scores)):
        ax.text(sc + max_s * 0.012, yi, str(sc),
                va='center', fontsize=8.5, color=TEXT, fontweight='bold')
    ax.set_yticks(y); ax.set_yticklabels(labels, fontsize=8.5)
    ax.set_xlabel('Composite Score', fontsize=10)
    ax.set_title(f'{TN[team]} — Player Performance Scores', fontsize=12, fontweight='bold', pad=8)
    ax.grid(axis='x', alpha=0.15, zorder=0)
    ax.set_axisbelow(True)
    plt.tight_layout()
    return _save(fig, os.path.join(charts_dir, f'player_scores_t{team}.png'))


def chart_shot_map(s: dict, team: int, charts_dir: str) -> str:
    b     = s['field_bounds']
    shots = s['shot_locs'][team]
    fig, ax = plt.subplots(figsize=(10, 7))
    _pitch(ax, b)
    if shots:
        xs = [sh['x'] for sh in shots]
        ys = [sh['y'] for sh in shots]
        ax.scatter(xs, ys, s=140, color=TC[team], edgecolors='white', lw=0.8, zorder=5, alpha=0.92)
        for i, sh in enumerate(shots, 1):
            ax.text(sh['x'], sh['y'], str(i), ha='center', va='center',
                    fontsize=7, fontweight='bold', color='white', zorder=6)
    ax.set_title(f'{TN[team]} — Shot Map', fontsize=13, fontweight='bold', color=TEXT, pad=8)
    return _save(fig, os.path.join(charts_dir, f'shot_map_t{team}.png'))


def chart_pass_network(s: dict, team: int, charts_dir: str) -> str:
    b     = s['field_bounds']
    net   = s['pass_network'][team]
    nodes = net['nodes']
    edges = net['edges']
    if not nodes or edges.empty:
        return ''

    max_cnt = int(edges['count'].max())
    fig, ax  = plt.subplots(figsize=(10, 7))
    _pitch(ax, b)

    for _, row in edges.iterrows():
        p1, p2, cnt = int(row['player']), int(row['receiver']), int(row['count'])
        if p1 not in nodes or p2 not in nodes:
            continue
        x1, y1 = nodes[p1]; x2, y2 = nodes[p2]
        lw = 1.0 + 4.0 * cnt / max(max_cnt, 1)
        ax.plot([x1, x2], [y1, y2], color=TC[team], lw=lw, alpha=0.55, zorder=3)

    involvement = {pid: 0 for pid in nodes}
    for _, row in edges.iterrows():
        p1, p2 = int(row['player']), int(row['receiver'])
        cnt    = int(row['count'])
        involvement[p1] = involvement.get(p1, 0) + cnt
        involvement[p2] = involvement.get(p2, 0) + cnt

    for pid, (x, y) in nodes.items():
        size = 80 + involvement.get(pid, 0) * 18
        ax.scatter(x, y, s=size, color=TC[team], edgecolors='white', lw=1.2, zorder=5)
        ax.text(x, y, str(pid), ha='center', va='center', fontsize=7, fontweight='bold', color='white', zorder=6)

    ax.set_title(f'{TN[team]} — Pass Network', fontsize=13, fontweight='bold', color=TEXT, pad=8)
    return _save(fig, os.path.join(charts_dir, f'pass_network_t{team}.png'))


def chart_turnover_analysis(s: dict, charts_dir: str) -> str:
    tb = s['turnover_balance']
    tc = s['team_counts']
    fig, axes = plt.subplots(1, 2, figsize=(12, 5))

    for ax, team in zip(axes, [1, 2]):
        caused   = tb[team]['caused']
        conceded = tb[team]['conceded']
        total_to = caused + conceded

        cats   = ['Turnovers\nWon', 'Turnovers\nLost', 'Passes\nFwd', 'Passes\nBwd']
        totals = [total_to, total_to, tc[team]['passes'], tc[team]['passes']]
        wons   = [caused, conceded, tc[team]['fwd_passes'], tc[team]['bwd_passes']]
        pcts   = [round(100 * w / max(t, 1), 0) for w, t in zip(wons, totals)]

        x = np.arange(len(cats))
        ax.bar(x, totals, color=TC[team], alpha=0.30, label='Total', zorder=3)
        ax.bar(x, wons,   color=TC[team], alpha=0.90, label='Value', zorder=4)
        for xi, (t, w, pct) in enumerate(zip(totals, wons, pcts)):
            ax.text(xi, t + max(totals) * 0.03, f'{int(pct)}%',
                    ha='center', fontsize=9, color=TEXT, fontweight='bold')

        ax.set_xticks(x); ax.set_xticklabels(cats, fontsize=8.5)
        ax.set_title(f'{TN[team]} — Turnover & Pass Analysis', fontsize=11, fontweight='bold', pad=8)
        ax.legend(fontsize=8, facecolor=SURF, edgecolor='none')
        ax.grid(axis='y', alpha=0.15, zorder=0)
        ax.set_axisbelow(True)

    plt.tight_layout()
    return _save(fig, os.path.join(charts_dir, 'turnover_analysis.png'))


def chart_ball_losses(s: dict, team: int, charts_dir: str) -> str:
    b    = s['field_bounds']
    locs = s['turnover_locs'][team]
    fig, ax = plt.subplots(figsize=(10, 7))
    _pitch(ax, b)
    if locs:
        xs, ys = zip(*locs)
        ax.scatter(xs, ys, s=55, color=TC[team], edgecolors='white', lw=0.4, alpha=0.78, zorder=5)
    ax.set_title(f'{TN[team]} — Losses', fontsize=13, fontweight='bold', color=TEXT, pad=8)
    return _save(fig, os.path.join(charts_dir, f'ball_losses_t{team}.png'))


def chart_pass_map(s: dict, team: int, charts_dir: str) -> str:
    b      = s['field_bounds']
    passes = s['pass_locs'][team]
    fig, ax = plt.subplots(figsize=(10, 7))
    _pitch(ax, b)
    for p in passes:
        ax.annotate('', xy=(p['x1'], p['y1']), xytext=(p['x0'], p['y0']),
                    arrowprops=dict(arrowstyle='->', color=TC[team], lw=1.1, alpha=0.55), zorder=4)
        ax.scatter(p['x0'], p['y0'], s=14, color=TC[team], alpha=0.6, zorder=5)
    ax.set_title(f'{TN[team]} — Passes', fontsize=13, fontweight='bold', color=TEXT, pad=8)
    return _save(fig, os.path.join(charts_dir, f'pass_map_t{team}.png'))


def chart_heatmap(s: dict, team: int, charts_dir: str) -> str:
    b      = s['field_bounds']
    sm     = s['sm']
    squad  = s['squads'][team]
    t_data = sm[(sm['team'] == team) & (sm['player_id'].isin(squad))]

    fig, ax = plt.subplots(figsize=(10, 7))
    _pitch(ax, b)
    if len(t_data) > 20:
        xc = t_data['player_x'].clip(b['x_min'], b['x_max'])
        yc = t_data['player_y'].clip(b['y_min'], b['y_max'])
        h, xe, ye = np.histogram2d(xc, yc, bins=40)
        h = h.T
        cmap = LinearSegmentedColormap.from_list('h', ['#00000000', TC[team]], N=256)
        ax.imshow(h, origin='lower', aspect='auto', extent=[xe[0], xe[-1], ye[0], ye[-1]],
                  cmap=cmap, alpha=0.72, zorder=3)
    ax.set_title(f'{TN[team]} — Position Heatmap', fontsize=13, fontweight='bold', color=TEXT, pad=8)
    return _save(fig, os.path.join(charts_dir, f'heatmap_t{team}.png'))


def chart_pass_directions(s: dict, charts_dir: str) -> str:
    """Polar plot of pass direction angles."""
    fig, axes = plt.subplots(1, 2, figsize=(10, 5), subplot_kw={'projection': 'polar'})
    fig.patch.set_facecolor(BG)
    for ax, t in zip(axes, [1, 2]):
        ax.set_facecolor(BG)
        angles = s['pass_directions'][t]['angles']
        if angles:
            rads = np.radians(angles)
            bins = np.linspace(0, 2*np.pi, 24)
            counts, _ = np.histogram(rads, bins=bins)
            ax.bar(bins[:-1], counts, width=2*np.pi/24, bottom=0.0, color=TC[t], alpha=0.8, edgecolor=SURF)
        ax.set_title(f'{TN[t]} Angles', color=TEXT, pad=15, fontsize=12, fontweight='bold')
        ax.tick_params(colors=MUTED)
        ax.grid(color=GRID)
    plt.tight_layout()
    return _save(fig, os.path.join(charts_dir, 'pass_directions.png'))


def chart_player_possession(s: dict, charts_dir: str) -> str:
    fig, axes = plt.subplots(1, 2, figsize=(12, 6))
    for ax, t in zip(axes, [1, 2]):
        data = s['possession_time'][t]
        if not data: continue
        sorted_data = sorted(data.items(), key=lambda x: x[1])[-10:] # Top 10
        labels = [f"P{pid}" for pid, _ in sorted_data]
        vals = [v for _, v in sorted_data]
        
        ax.barh(labels, vals, color=TC[t], alpha=0.85)
        for i, v in enumerate(vals):
            ax.text(v + max(vals)*0.01, i, f"{v}s", va='center', color=TEXT, fontsize=9)
            
        ax.set_title(f'{TN[t]} - Top Possession Time', color=TEXT, fontweight='bold')
        ax.set_xlabel('Seconds on Ball', color=MUTED)
        ax.grid(axis='x', alpha=0.15)
    plt.tight_layout()
    return _save(fig, os.path.join(charts_dir, 'player_possession.png'))


# ── Master Runner ─────────────────────────────────────────────────────────────

def generate_all(s: dict, charts_dir: str) -> dict:
    os.makedirs(charts_dir, exist_ok=True)
    c = {}
    print('  [viz] Period metrics…')
    c['period_metrics']  = chart_period_metrics(s, charts_dir)
    print('  [viz] Team stats bar…')
    c['team_stats']      = chart_team_stats(s, charts_dir)
    print('  [viz] Turnover analysis…')
    c['turnover_analysis'] = chart_turnover_analysis(s, charts_dir)
    
    for t in [1, 2]:
        print(f'  [viz] Player scores T{t}…')
        c[f'player_scores_t{t}'] = chart_player_scores(s, t, charts_dir)
        print(f'  [viz] Shot map T{t}…')
        c[f'shot_map_t{t}']      = chart_shot_map(s, t, charts_dir)
        print(f'  [viz] Pass network T{t}…')
        c[f'pass_network_t{t}']  = chart_pass_network(s, t, charts_dir)
        print(f'  [viz] Ball losses T{t}…')
        c[f'ball_losses_t{t}']   = chart_ball_losses(s, t, charts_dir)
        print(f'  [viz] Pass map T{t}…')
        c[f'pass_map_t{t}']      = chart_pass_map(s, t, charts_dir)
        print(f'  [viz] Heatmap T{t}…')
        c[f'heatmap_t{t}']       = chart_heatmap(s, t, charts_dir)

    print('  [viz] Advanced Pass Directions…')
    c['pass_directions']   = chart_pass_directions(s, charts_dir)
    print('  [viz] Advanced Player Possession…')
    c['player_possession'] = chart_player_possession(s, charts_dir)

    print(f'  [viz] {len(c)} charts done.')
    return c