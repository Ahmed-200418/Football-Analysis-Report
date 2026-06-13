"""
report_generator.py – Wyscout-style PDF report generated entirely from CSV data.

Page layout dynamically includes both the original pages and the new advanced insights:
  Cover, Dynamics, Team Stats, Player Stats (T1/T2), Shot Analysis (T1/T2),
  Pass Network, Turnovers, Ball Losses, Pass Maps, Heatmaps,
  NEW: Pass Directions, Player Possession, Passing Triangles
  Analytics Summary, Glossary
"""
import os
from datetime import datetime

from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.units import cm
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Image,
    Table, TableStyle, PageBreak, HRFlowable
)

PAGE_W, PAGE_H = A4

# ── colour constants ──────────────────────────────────────────────────────────
C_BG      = colors.HexColor('#0d1117')
C_SURF    = colors.HexColor('#161b22')
C_BORDER  = colors.HexColor('#30363d')
C_BANNER  = colors.HexColor('#5B2D8E')   # purple section banner
C_T1      = colors.HexColor('#7B5EA7')
C_T2      = colors.HexColor('#4CA3DD')
C_ACCENT  = colors.HexColor('#f0a500')
C_TEXT    = colors.HexColor('#e6edf3')
C_MUTED   = colors.HexColor('#8b949e')
C_WHITE   = colors.white
C_GREEN   = colors.HexColor('#7ed321')

TC = {1: C_T1, 2: C_T2}
TN = {1: 'Team 1', 2: 'Team 2'}


# ── style factory ─────────────────────────────────────────────────────────────

def S(name, **kw):
    return ParagraphStyle(name, **kw)

def _styles():
    return {
        'report_label': S('rl', fontSize=8, textColor=C_MUTED, fontName='Helvetica', alignment=TA_LEFT),
        'match_title': S('mt', fontSize=10, textColor=C_MUTED, fontName='Helvetica-Bold', alignment=TA_CENTER, letterSpacing=3),
        'score_team': S('st', fontSize=22, fontName='Helvetica-Bold', alignment=TA_CENTER, textColor=C_WHITE),
        'score_num': S('sn', fontSize=48, fontName='Helvetica-Bold', alignment=TA_CENTER, textColor=C_WHITE),
        'section_banner': S('sb', fontSize=14, fontName='Helvetica-Bold', textColor=C_WHITE, alignment=TA_CENTER, spaceBefore=2, spaceAfter=4),
        'sub_header': S('sh', fontSize=11, fontName='Helvetica-Bold', textColor=C_T1, spaceBefore=6, spaceAfter=3),
        'sub_header2': S('sh2', fontSize=11, fontName='Helvetica-Bold', textColor=C_T2, spaceBefore=6, spaceAfter=3),
        'body': S('b', fontSize=9, fontName='Helvetica', textColor=C_TEXT, leading=13),
        'caption': S('cap', fontSize=8, fontName='Helvetica-Oblique', textColor=C_MUTED, alignment=TA_CENTER, spaceAfter=4),
        'insight': S('ins', fontSize=9, fontName='Helvetica', textColor=C_TEXT, leading=14, leftIndent=8, spaceAfter=3),
        'glossary': S('gl', fontSize=8.5, fontName='Helvetica', textColor=C_TEXT, leading=13, spaceAfter=2),
        'footer': S('ft', fontSize=7, fontName='Helvetica', textColor=C_MUTED),
    }


# ── helpers ───────────────────────────────────────────────────────────────────

def _hr():
    return HRFlowable(width='100%', thickness=1, color=C_BORDER, spaceAfter=4, spaceBefore=2)

def _banner(text, styles):
    t = Table([[Paragraph(text, styles['section_banner'])]], colWidths=[PAGE_W - 3 * cm])
    t.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), C_BANNER),
        ('TOPPADDING',    (0, 0), (-1, -1), 6),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
    ]))
    return t

def _img(path, width_cm, height_cm=None):
    if path and os.path.exists(path):
        return Image(path, width=width_cm * cm, height=height_cm * cm if height_cm else None)
    return Spacer(1, 2 * cm)

def _centered_img(path, width_cm, height_cm=None):
    img = _img(path, width_cm, height_cm)
    t   = Table([[img]], colWidths=[PAGE_W - 3 * cm])
    t.setStyle(TableStyle([('ALIGN', (0, 0), (-1, -1), 'CENTER')]))
    return t

def _dark_table(headers, rows, col_widths=None, t1_rows=None, t2_rows=None):
    hs  = ParagraphStyle('th', fontSize=8.5, textColor=C_WHITE, fontName='Helvetica-Bold', alignment=TA_CENTER)
    cs  = ParagraphStyle('td', fontSize=8, textColor=C_TEXT, fontName='Helvetica', alignment=TA_CENTER)
    hdr = [Paragraph(str(h), hs) for h in headers]
    data = [hdr] + [[Paragraph(str(c), cs) for c in row] for row in rows]

    if col_widths is None:
        cw = (PAGE_W - 3 * cm) / len(headers)
        col_widths = [cw] * len(headers)

    tbl = Table(data, colWidths=col_widths, repeatRows=1)
    cmd = [
        ('BACKGROUND',     (0, 0),  (-1, 0),  C_BORDER),
        ('ROWBACKGROUNDS', (0, 1),  (-1, -1), [C_SURF, C_BG]),
        ('GRID',           (0, 0),  (-1, -1), 0.3, C_BORDER),
        ('TOPPADDING',     (0, 0),  (-1, -1), 4),
        ('BOTTOMPADDING',  (0, 0),  (-1, -1), 4),
        ('LEFTPADDING',    (0, 0),  (-1, -1), 4),
        ('RIGHTPADDING',   (0, 0),  (-1, -1), 4),
    ]
    if t1_rows:
        for ri in t1_rows: cmd.append(('TEXTCOLOR', (0, ri + 1), (-1, ri + 1), C_T1))
    if t2_rows:
        for ri in t2_rows: cmd.append(('TEXTCOLOR', (0, ri + 1), (-1, ri + 1), C_T2))
    tbl.setStyle(TableStyle(cmd))
    return tbl

def _stat_row(label, v1, v2):
    ls = ParagraphStyle('sl', fontSize=8.5, textColor=C_MUTED, fontName='Helvetica', alignment=TA_LEFT)
    vs = ParagraphStyle('sv', fontSize=9, textColor=C_TEXT, fontName='Helvetica-Bold', alignment=TA_CENTER)
    return [Paragraph(str(v1), vs), Paragraph(label, ls), Paragraph(str(v2), vs)]


# ── page background ───────────────────────────────────────────────────────────

def _on_page(canvas, doc, styles):
    canvas.saveState()
    canvas.setFillColor(C_BG)
    canvas.rect(0, 0, PAGE_W, PAGE_H, fill=1, stroke=0)

    canvas.setFillColor(C_SURF)
    canvas.rect(0, PAGE_H - 28, PAGE_W, 28, fill=1, stroke=0)

    canvas.setFont('Helvetica-Bold', 8)
    canvas.setFillColor(C_T1)
    canvas.drawString(14, PAGE_H - 18, 'MATCH REPORT')

    canvas.setFont('Helvetica', 8)
    canvas.setFillColor(C_MUTED)
    canvas.drawCentredString(PAGE_W / 2, PAGE_H - 18, 'Team 1  vs  Team 2  |  Tracking Data Report')
    canvas.drawRightString(PAGE_W - 14, PAGE_H - 18, f'Page {doc.page}  |  CSV Analytics Report')

    canvas.setFillColor(C_MUTED)
    canvas.setFont('Helvetica', 7)
    canvas.drawString(14, 10, f'Generated by Football Analytics Pipeline  |  {datetime.now():%Y-%m-%d %H:%M}')
    canvas.drawRightString(PAGE_W - 14, 10, 'CSV-Driven Match Report')
    canvas.restoreState()


# ── original sections ─────────────────────────────────────────────────────────

def _page_cover(story, s, styles):
    pos  = s['possession']
    tc   = s['team_counts']
    fr   = s['frame_range']

    story.append(Spacer(1, 1.2 * cm))
    story.append(Paragraph('MATCH REPORT', styles['match_title']))
    story.append(Paragraph('CSV TRACKING DATA', styles['match_title']))
    story.append(Spacer(1, 0.3 * cm))
    story.append(_hr())
    story.append(Spacer(1, 0.4 * cm))

    cws = [(PAGE_W - 3 * cm) / 3] * 3
    row = Table([[
        Paragraph('Team 1',  ParagraphStyle('t1', fontSize=22, fontName='Helvetica-Bold', textColor=C_T1, alignment=TA_CENTER)),
        Paragraph('–', ParagraphStyle('vs', fontSize=18, fontName='Helvetica', textColor=C_MUTED, alignment=TA_CENTER)),
        Paragraph('Team 2', ParagraphStyle('t2', fontSize=22, fontName='Helvetica-Bold', textColor=C_T2, alignment=TA_CENTER)),
    ]], colWidths=cws)
    row.setStyle(TableStyle([('ALIGN', (0,0),(-1,-1),'CENTER'), ('VALIGN',(0,0),(-1,-1),'MIDDLE')]))
    story.append(row)
    story.append(Spacer(1, 0.5 * cm))

    meta = [
        ['Frame Range',   f"{fr[0]:,} – {fr[1]:,}"],
        ['Total Events',  str(sum(tc[t]['total_events'] for t in [1,2]))],
        ['Possession T1', f"{pos[1]:.1f}%"],
        ['Possession T2', f"{pos[2]:.1f}%"],
        ['Data Sources',  'match_log.csv  |  state_matrix.csv'],
        ['Report Date',   datetime.now().strftime('%B %d, %Y')],
    ]
    mt = Table(meta, colWidths=[5 * cm, 9 * cm])
    mt.setStyle(TableStyle([
        ('BACKGROUND',    (0,0),(0,-1), C_SURF),
        ('BACKGROUND',    (1,0),(1,-1), C_BG),
        ('TEXTCOLOR',     (0,0),(0,-1), C_MUTED),
        ('TEXTCOLOR',     (1,0),(1,-1), C_TEXT),
        ('FONTNAME',      (0,0),(-1,-1),'Helvetica'),
        ('FONTSIZE',      (0,0),(-1,-1), 9.5),
        ('ALIGN',         (0,0),(-1,-1),'CENTER'),
        ('VALIGN',        (0,0),(-1,-1),'MIDDLE'),
        ('TOPPADDING',    (0,0),(-1,-1), 6),
        ('BOTTOMPADDING', (0,0),(-1,-1), 6),
        ('GRID',          (0,0),(-1,-1), 0.5, C_BORDER),
    ]))
    story.append(mt)
    story.append(PageBreak())


def _page_dynamics(story, charts, styles):
    story.append(_banner('MATCH DYNAMICS', styles))
    story.append(Spacer(1, 0.2 * cm))
    story.append(Paragraph('Period-by-Period Metrics', styles['sub_header']))
    story.append(Spacer(1, 0.1 * cm))
    if 'period_metrics' in charts:
        story.append(_centered_img(charts['period_metrics'], 16, 10))
    story.append(PageBreak())


def _page_team_stats(story, s, charts, styles):
    story.append(_banner('TEAM STATISTICS', styles))
    story.append(Spacer(1, 0.3 * cm))

    tc  = s['team_counts']
    pos = s['possession']
    tb  = s['turnover_balance']

    hs = ParagraphStyle('th', fontSize=9, textColor=C_TEXT, fontName='Helvetica-Bold', alignment=TA_CENTER)
    hdr_row = [Paragraph('', hs),
               Paragraph('Team 1', ParagraphStyle('h1', fontSize=9, textColor=C_T1, fontName='Helvetica-Bold', alignment=TA_CENTER)),
               Paragraph('Team 2', ParagraphStyle('h2', fontSize=9, textColor=C_T2, fontName='Helvetica-Bold', alignment=TA_CENTER))]

    rows = [hdr_row]
    def cat_row(label):
        ls = ParagraphStyle('cl', fontSize=8.5, textColor=C_ACCENT, fontName='Helvetica-Bold')
        return [Paragraph(label, ls), Paragraph('', ls), Paragraph('', ls)]

    rows.append(cat_row('EVENTS'))
    rows.append(_stat_row('Total Events',    tc[1]['total_events'], tc[2]['total_events']))
    rows.append(_stat_row('Possession %',    f"{pos[1]:.1f}%",     f"{pos[2]:.1f}%"))
    rows.append(_stat_row('Shots',           tc[1]['shots'],        tc[2]['shots']))
    rows.append(_stat_row('Free Kicks',      tc[1]['free_kicks'],   tc[2]['free_kicks']))
    rows.append(cat_row('PASSING'))
    rows.append(_stat_row('Total Passes',    tc[1]['passes'],       tc[2]['passes']))
    rows.append(_stat_row('Forward Passes',  tc[1]['fwd_passes'],   tc[2]['fwd_passes']))
    rows.append(_stat_row('Backward Passes', tc[1]['bwd_passes'],   tc[2]['bwd_passes']))
    rows.append(_stat_row('Avg Pass (m)',    tc[1]['avg_pass_m'],   tc[2]['avg_pass_m']))
    rows.append(cat_row('TRANSITIONS'))
    rows.append(_stat_row('Turnovers Won',   tb[1]['caused'],        tb[2]['caused']))
    rows.append(_stat_row('Turnovers Lost',  tb[1]['conceded'],      tb[2]['conceded']))

    cws = [(PAGE_W - 3 * cm) * x for x in [0.4, 0.3, 0.3]]
    tbl = Table(rows, colWidths=cws)
    tbl.setStyle(TableStyle([
        ('ROWBACKGROUNDS', (0, 0), (-1, -1), [C_SURF, C_BG]),
        ('GRID',           (0, 0), (-1, -1), 0.3, C_BORDER),
        ('TOPPADDING',     (0, 0), (-1, -1), 4),
        ('BOTTOMPADDING',  (0, 0), (-1, -1), 4),
        ('LEFTPADDING',    (0, 0), (-1, -1), 6),
        ('RIGHTPADDING',   (0, 0), (-1, -1), 6),
    ]))
    story.append(tbl)
    story.append(Spacer(1, 0.4 * cm))

    if 'team_stats' in charts:
        story.append(_centered_img(charts['team_stats'], 15, 7.5))
        story.append(Paragraph('Team Stats Comparison', styles['caption']))

    story.append(PageBreak())


def _player_stats_page(story, s, charts, team, styles):
    tname = TN[team]
    sh_style = styles['sub_header'] if team == 1 else styles['sub_header2']
    story.append(_banner(f'PLAYER STATISTICS — {tname.upper()}', styles))
    story.append(Spacer(1, 0.2 * cm))

    act  = s['player_activity']
    t_act = act[act['team'] == team].sort_values('total_actions', ascending=False)

    headers = ['#', 'Player', 'Passes', 'Shots', 'Turnovers', 'Free Kicks', 'Total', 'Avg Dist (m)', 'Score']
    rows = []
    for i, (_, r) in enumerate(t_act.iterrows(), 1):
        rows.append([
            i, f"P{int(r['player'])}", int(r['passes']), int(r['shots']),
            int(r['turnovers']), int(r['free_kicks']), int(r['total_actions']),
            r['avg_dist_m'], r['score'],
        ])

    cw_base = (PAGE_W - 3 * cm) / 9
    story.append(_dark_table(headers, rows, col_widths=[cw_base * 0.6, cw_base * 0.9] + [cw_base * 0.8] * 7))
    story.append(Spacer(1, 0.3 * cm))
    story.append(Paragraph('Performance Ratings', sh_style))

    k = f'player_scores_t{team}'
    if k in charts:
        story.append(_centered_img(charts[k], 14, 6))
    story.append(PageBreak())


def _shot_analysis_page(story, s, charts, team, styles):
    shots  = s['shot_locs'][team]
    tname  = TN[team]
    sh_sty = styles['sub_header'] if team == 1 else styles['sub_header2']

    story.append(_banner('SHOT ANALYSIS', styles))
    story.append(Paragraph(f'{tname} Shots', sh_sty))

    total = len(shots)
    kpis = [['Total', 'Shots'], [str(total), '']]
    kpi_t = Table(kpis, colWidths=[(PAGE_W - 3 * cm) / 2] * 2)
    kpi_t.setStyle(TableStyle([
        ('BACKGROUND', (0,0),(-1,-1), C_SURF), ('TEXTCOLOR', (0,0),(-1,-1), C_TEXT),
        ('FONTNAME', (0,0),(-1,-1), 'Helvetica-Bold'), ('FONTSIZE', (0,0),(-1,-1), 14),
        ('ALIGN', (0,0),(-1,-1), 'CENTER'), ('TOPPADDING', (0,0),(-1,-1), 6),
        ('BOTTOMPADDING', (0,0),(-1,-1), 6), ('GRID', (0,0),(-1,-1), 0.5, C_BORDER),
    ]))
    story.append(kpi_t)
    story.append(Spacer(1, 0.2 * cm))

    k = f'shot_map_t{team}'
    if k in charts:
        story.append(_centered_img(charts[k], 14, 8.5))
        story.append(Paragraph(f'{tname} — Shot Map', styles['caption']))

    if shots:
        story.append(Spacer(1, 0.2 * cm))
        headers = ['#', 'Player', 'Frame']
        rows    = [[i, f"P{sh['player']}", sh['frame']] for i, sh in enumerate(shots, 1)]
        story.append(_dark_table(headers, rows, col_widths=[(PAGE_W - 3 * cm) / 3] * 3))

    story.append(PageBreak())


def _pass_network_page(story, s, charts, styles):
    story.append(_banner('PASS NETWORK', styles))
    story.append(Paragraph('Node size = pass involvement.  Edge thickness = pass frequency.', styles['caption']))
    story.append(Spacer(1, 0.2 * cm))
    
    for team in [1, 2]:
        story.append(Paragraph(TN[team], styles['sub_header'] if team == 1 else styles['sub_header2']))
        k = f'pass_network_t{team}'
        if k in charts:
            story.append(_centered_img(charts[k], 14, 8.5))
        story.append(Spacer(1, 0.5 * cm))
        
    story.append(PageBreak())


def _turnover_page(story, s, charts, styles):
    story.append(_banner('TURNOVER ANALYSIS', styles))
    story.append(Spacer(1, 0.2 * cm))
    if 'turnover_analysis' in charts:
        story.append(_centered_img(charts['turnover_analysis'], 16, 8))
        story.append(Paragraph('Turnovers and pass directional breakdown', styles['caption']))
    story.append(PageBreak())


def _ball_losses_page(story, s, charts, styles):
    story.append(_banner('BALL LOSSES', styles))
    story.append(Spacer(1, 0.2 * cm))
    
    for team in [1, 2]:
        story.append(Paragraph(f'{TN[team]} - BALL LOSSES', styles['sub_header'] if team == 1 else styles['sub_header2']))
        k = f'ball_losses_t{team}'
        if k in charts:
            story.append(_centered_img(charts[k], 14, 8.5))
        story.append(Spacer(1, 0.5 * cm))
        
    story.append(PageBreak())


def _pass_maps_page(story, s, charts, styles):
    story.append(_banner('PASSES', styles))
    story.append(Spacer(1, 0.2 * cm))
    
    for team in [1, 2]:
        story.append(Paragraph(f'{TN[team]} - PASSES', styles['sub_header'] if team == 1 else styles['sub_header2']))
        k = f'pass_map_t{team}'
        if k in charts:
            story.append(_centered_img(charts[k], 14, 8.5))
        story.append(Spacer(1, 0.5 * cm))
        
    story.append(PageBreak())


def _heatmaps_page(story, s, charts, styles):
    story.append(_banner('POSITION HEATMAPS', styles))
    story.append(Spacer(1, 0.1 * cm))
    for team in [1, 2]:
        story.append(Paragraph(f'{TN[team]} - POSITION HEATMAP', styles['sub_header'] if team == 1 else styles['sub_header2']))
        k = f'heatmap_t{team}'
        if k in charts:
            story.append(_centered_img(charts[k], 14, 8.5))
    story.append(PageBreak())


# ── NEW: advanced sections ────────────────────────────────────────────────────

def _pass_direction_page(story, s, charts, styles):
    story.append(_banner('PASSING DIRECTION ANALYSIS', styles))
    story.append(Spacer(1, 0.2 * cm))
    story.append(Paragraph('Pass Angle Distribution', styles['sub_header']))
    if 'pass_directions' in charts:
        story.append(_centered_img(charts['pass_directions'], 16, 7))
    
    headers = ['Direction', 'Team 1', 'Team 2']
    d1 = s['pass_directions'][1]['distribution']
    d2 = s['pass_directions'][2]['distribution']
    rows = [[k, d1[k], d2[k]] for k in ['Forward', 'Backward', 'Lateral']]
    
    story.append(Spacer(1, 0.5 * cm))
    story.append(_dark_table(headers, rows))
    story.append(PageBreak())


def _player_possession_page(story, s, charts, styles):
    story.append(_banner('PLAYER POSSESSION TIME', styles))
    story.append(Spacer(1, 0.2 * cm))
    if 'player_possession' in charts:
        story.append(_centered_img(charts['player_possession'], 16, 8))
    story.append(PageBreak())


def _passing_triangles_page(story, s, styles):
    story.append(_banner('PASSING TRIANGLES', styles))
    for t in [1, 2]:
        story.append(Paragraph(f"{TN[t]} - Top Combinations", styles['sub_header'] if t == 1 else styles['sub_header2']))
        rows = [['Combination', 'Occurrences']] + [[tri['combo'], tri['count']] for tri in s['triangles'][t]]
        story.append(_dark_table(rows[0], rows[1:]))
        story.append(Spacer(1, 0.5 * cm))
    story.append(PageBreak())


# ── summary & glossary ────────────────────────────────────────────────────────

def _analytics_summary(story, s, styles):
    story.append(_banner('ANALYTICS SUMMARY & KEY INSIGHTS', styles))
    story.append(Spacer(1, 0.3 * cm))

    tc   = s['team_counts']
    pos  = s['possession']
    tb   = s['turnover_balance']
    rnk  = s['player_rankings']

    poss_leader    = 1 if pos[1] > pos[2] else 2
    pass_leader    = 1 if tc[1]['passes'] > tc[2]['passes'] else 2
    shot_leader    = 1 if tc[1]['shots'] > tc[2]['shots'] else 2

    insights = []
    i = 1
    
    insights.append((i, f"<b>Possession Control:</b> {TN[poss_leader]} controlled {pos[poss_leader]:.1f}% of possession."))
    i += 1
    
    insights.append((i, f"<b>Passing Game:</b> {TN[pass_leader]} executed {tc[pass_leader]['passes']} passes."))
    i += 1
    
    best_t1 = rnk[1].iloc[0] if not rnk[1].empty else None
    best_t2 = rnk[2].iloc[0] if not rnk[2].empty else None
    if best_t1 is not None and best_t2 is not None:
        insights.append((i, f"<b>Key Performers:</b> Team 1: P{int(best_t1['player'])} ({int(best_t1['total_actions'])} actions). Team 2: P{int(best_t2['player'])} ({int(best_t2['total_actions'])} actions)."))
        i += 1
    
    if tc[1]['shots'] > 0 or tc[2]['shots'] > 0:
        insights.append((i, f"<b>Shot Volume:</b> {TN[shot_leader]} took {tc[shot_leader]['shots']} shots."))
        i += 1
    
    insights.append((i, f"<b>Defensive Balance:</b> {TN[1]} won {tb[1]['caused']} turnovers vs {tb[1]['conceded']} lost. {TN[2]} won {tb[2]['caused']} vs {tb[2]['conceded']} lost."))
    i += 1

    ns  = ParagraphStyle('num', fontSize=9, fontName='Helvetica-Bold', textColor=C_T1)
    for num, text in insights:
        p_sty = ParagraphStyle('ins_p', fontSize=8.5, fontName='Helvetica', textColor=C_TEXT, leading=13, leftIndent=8)
        row = Table([[Paragraph(f'{num:02d}', ns), Paragraph(text, p_sty)]],
                    colWidths=[1 * cm, PAGE_W - 4 * cm])
        row.setStyle(TableStyle([('VALIGN', (0, 0), (-1, -1), 'TOP'), ('TOPPADDING', (0, 0), (-1, -1), 3)]))
        story.append(row)

    story.append(PageBreak())


def _glossary(story, styles):
    story.append(_banner('GLOSSARY & DEFINITIONS', styles))
    story.append(Spacer(1, 0.3 * cm))

    terms = [
        ('Possession %',       'Derived from state_matrix tracking data frames.'),
        ('Turnover Won',       'An Interception/Turnover event where the team gains possession.'),
        ('Composite Score',    'Weighted player index: Passes×1.0 + Shots×3.5 + TOs×0.5 + FKs×1.5.'),
        ('Passing Triangle',   'A recurring A → B → C passing network loop.'),
        ('Field Bounds',       'Pixel coordinates derived from match_log and state_matrix tracking data.'),
    ]

    for term, defn in terms:
        t_sty = ParagraphStyle('gt', fontSize=9, fontName='Helvetica-Bold', textColor=C_TEXT)
        d_sty = ParagraphStyle('gd', fontSize=8, fontName='Helvetica', textColor=C_MUTED)
        row = Table([[Paragraph(term, t_sty), Paragraph(defn, d_sty)]], colWidths=[4 * cm, PAGE_W - 7 * cm])
        row.setStyle(TableStyle([('TOPPADDING', (0,0),(-1,-1), 3), ('BOTTOMPADDING', (0,0),(-1,-1), 3)]))
        story.append(row)
        story.append(HRFlowable(width='100%', thickness=0.3, color=C_BORDER, spaceAfter=2))


# ── main builder ──────────────────────────────────────────────────────────────

def generate_report(s: dict, charts: dict, output_path: str):
    os.makedirs(os.path.dirname(output_path) or '.', exist_ok=True)
    styles = _styles()

    doc = SimpleDocTemplate(
        output_path, pagesize=A4,
        leftMargin=1.5*cm, rightMargin=1.5*cm,
        topMargin=1.5*cm, bottomMargin=1.5*cm,
    )

    story = []

    _page_cover(story, s, styles)
    _page_dynamics(story, charts, styles)
    _page_team_stats(story, s, charts, styles)
    _player_stats_page(story, s, charts, 1, styles)
    _player_stats_page(story, s, charts, 2, styles)
    _shot_analysis_page(story, s, charts, 1, styles)
    _shot_analysis_page(story, s, charts, 2, styles)
    _pass_network_page(story, s, charts, styles)
    _turnover_page(story, s, charts, styles)
    _ball_losses_page(story, s, charts, styles)
    _pass_maps_page(story, s, charts, styles)
    _heatmaps_page(story, s, charts, styles)
    
    # New Advanced Pages
    _pass_direction_page(story, s, charts, styles)
    _player_possession_page(story, s, charts, styles)
    _passing_triangles_page(story, s, styles)
    
    _analytics_summary(story, s, styles)
    _glossary(story, styles)

    def on_page(canvas, doc):
        _on_page(canvas, doc, styles)

    doc.build(story, onFirstPage=on_page, onLaterPages=on_page)
    print(f'[report] Saved: {output_path}')