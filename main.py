"""
main.py – Entry point for Wyscout-style CSV-driven Match Report.

Usage:
    python main.py [--data-dir data] [--charts-dir charts] [--output output/match_report.pdf]
"""
import argparse, os, sys

from data_loader      import load_all
from analytics        import build
from visualizations   import generate_all
from report_generator import generate_report


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--data-dir',   default='data')
    p.add_argument('--charts-dir', default='charts')
    p.add_argument('--output',     default=os.path.join('output', 'match_report.pdf'))
    args = p.parse_args()

    print('=' * 60)
    print('  Wyscout-Style CSV Football Report Generator')
    print('=' * 60)

    print('\n[1/4] Loading CSV data…')
    try:
        raw = load_all(args.data_dir)
    except Exception as e:
        print(f'  ERROR: {e}'); sys.exit(1)

    print('\n[2/4] Computing analytics…')
    summary = build(raw)
    tc = summary['team_counts']
    for t in [1, 2]:
        print(f'  Team {t}: {tc[t]["total_events"]} events  '
              f'({tc[t]["passes"]} passes, {tc[t]["shots"]} shots, '
              f'{tc[t]["turnovers"]} turnovers)')

    print(f'\n[3/4] Generating charts → {args.charts_dir}')
    charts = generate_all(summary, args.charts_dir)

    print(f'\n[4/4] Building PDF → {args.output}')
    os.makedirs(os.path.dirname(args.output) or '.', exist_ok=True)
    generate_report(summary, charts, args.output)

    print(f'\n{"="*60}')
    print(f'  SUCCESS: {args.output}')
    print(f'{"="*60}\n')


if __name__ == '__main__':
    main()