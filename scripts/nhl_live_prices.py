"""Every live NHL price at both intermissions, three seasons (Chris, Jan 1: "spend as much credits as possible and find me
a NHL live betting system"; admin only, the data behind scripts/nhl_live.py).

Like nhl_breaks.py (each break asked for 6 minutes after the league's own period end time), with every market a book posts
then: the game's moneyline, 3-way, puck line, totals, team totals and their alternates, and the next period's.

-> data_feed/oddsapi/nhl_live/{season end year}.json.gz {games: {id: {ends, b1, b2}}}; b1 / b2: {market: {book: [updated,
[outcome, team, point, price]...]}}, outcome a | h | d | o | u, team a | h | ''. Resumable.
Run: python3 scripts/nhl_live_prices.py --max-credits 1500000 [--seasons this,last,third] [--limit 3] [--commit]
"""
import argparse
import gzip
import json
import os
from datetime import datetime, timedelta

import backfill_oddsapi as B
import nhl_breaks as N
import oddsapi as A

OUT = os.path.join(A.OUT_DIR, 'nhl_live')
FILES = {'this': 'sport.json', 'last': 'history-games.json', 'third': 'history-2025.json'}
GAME = ('h2h', 'h2h_3_way', 'spreads', 'totals', 'alternate_totals', 'team_totals', 'alternate_team_totals')
NEXT = ('h2h_{p}', 'h2h_3_way_{p}', 'spreads_{p}', 'totals_{p}', 'alternate_totals_{p}', 'team_totals_{p}')


def compact(data, away, home):
    side = {away: 'a', home: 'h', 'Draw': 'd', 'Tie': 'd', 'Over': 'o', 'Under': 'u'}
    out = {}
    for b in (data or {}).get('bookmakers') or []:
        for m in b.get('markets') or []:
            rows = [[side.get(o.get('name'), '?'), side.get(o.get('description'), ''), o.get('point'), o.get('price')] for o in m.get('outcomes') or []]
            out.setdefault(m['key'], {})[b['key']] = [m.get('last_update') or b.get('last_update')] + rows
    return out


def finals(which):
    got = {}

    def walk(o):
        if isinstance(o, dict):
            if 'als' in o and 'away' in o:
                if o.get('state', 'final') == 'final' and not o.get('post'):
                    got[str(o['id'])] = o
            else:
                for v in o.values():
                    walk(v)
        elif isinstance(o, list):
            for v in o:
                walk(v)
    with open(os.path.join(A.ROOT, 'nhl', FILES[which]), encoding='utf-8') as f:
        walk(json.load(f))
    return got


def load(path):
    try:
        with gzip.open(path, 'rt', encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return {'games': {}}


def season(which, limit, commit):
    games = finals(which)
    year = max(int(g[:4]) for g in games) + 1
    games = {k: g for k, g in games.items() if int(k[:4]) == year - 1}
    path, old = os.path.join(OUT, f'{year}.json.gz'), {}
    try:
        with open(os.path.join(N.OUT, f'{year}.json'), encoding='utf-8') as f:
            old = json.load(f)['games']
    except (OSError, ValueError):
        pass
    saved, days, n = load(path), {}, 0
    for k, g in sorted(games.items(), key=lambda x: x[1]['start']):
        if k not in saved['games']:
            days.setdefault(A.parse(g['start']).astimezone(A.ET).date().isoformat(), []).append((k, g))

    def save(push=False):
        os.makedirs(OUT, exist_ok=True)
        with open(path, 'wb') as raw, gzip.GzipFile(fileobj=raw, mode='wb', mtime=0) as f:
            f.write(json.dumps(saved, separators=(',', ':'), sort_keys=True).encode())
        if push and commit:
            B.git_push()
    try:
        for i, (day, todo) in enumerate(sorted(days.items(), reverse=bool(limit))):
            start = datetime.fromisoformat(day).replace(tzinfo=A.ET)
            snap = A.historical_events('nhl', start + timedelta(hours=10), start, start + timedelta(days=1)) or {}
            ours = [{'id': k, 'away': g['away'], 'home': g['home'], 'start': g['start']} for k, g in todo]
            for e, g, flipped in A.match('nhl', snap.get('data') or [], ours)[0]:
                ends = [A.parse(t) for t in (old.get(g['id']) or {}).get('ends') or []]
                if not ends:
                    try:
                        ends = N.period_ends(N.report(g['id']), A.parse(g['start']))
                    except OSError as err:
                        print(g['id'], 'report failed', err)
                        continue
                if len(ends) < 2 or flipped:
                    print(g['id'], 'no period times', len(ends))
                    continue
                rec = {'away': g['away'], 'home': g['home'], 'ends': [A.iso(t) for t in ends[:2]]}
                for j, b in enumerate(('b1', 'b2')):
                    markets = list(GAME) + [m.format(p=f'p{j + 2}') for m in NEXT]
                    resp = A.historical_event_odds('nhl', e['id'], ends[j] + timedelta(minutes=N.WAIT), markets) or {}
                    rec[b] = compact(resp.get('data'), e['away_team'], e['home_team'])
                if not rec['b1'] and not rec['b2']:
                    print(g['id'], 'no prices')
                    continue
                saved['games'][g['id']] = rec
                n += 1
                if limit:
                    print(g['id'], rec['away'], rec['home'], {b: {m: len(v) for m, v in rec[b].items()} for b in ('b1', 'b2')}, A.used())
                if limit and n >= limit:
                    return
            save(push=i % 60 == 59)
    finally:
        save(push=True)
        print(f'nhl_live {year}: {n} games this run, {len(saved["games"])} saved, {A.used()} credits, {A.remaining()} left', flush=True)


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--max-credits', type=int, default=0)
    p.add_argument('--seasons', default='this,last,third')
    p.add_argument('--limit', type=int, default=0)
    p.add_argument('--commit', action='store_true')
    a = p.parse_args()
    A.BUDGET = a.max_credits
    try:
        for w in a.seasons.split(','):
            season(w, a.limit, a.commit)
    except (A.BudgetExceeded, A.BelowFloor) as err:
        print('stopped:', err)


if __name__ == '__main__':
    main()
