"""Live basketball prices at the breaks, three seasons (Chris, Jan 1: "go ahead, and you could go with the college basketball
while you're at it too"; admin only, the data behind the next live betting tests).

Each game's play-by-play (the SportsDataverse release; every play has a wall clock) gives the real time of each break:
the NBA's end of the 1st quarter, halftime and end of the 3rd, College Basketball's halftime. The odds snapshot at that time
comes from The Odds API's history (one every 5 minutes, so `ts` says when it was really taken). Both teams' box score
at each break is saved beside it, so nothing needs the play-by-play again.

-> data_feed/oddsapi/hoops_live/{sport}-{season end year}.json.gz {games: {id: {away, home, q1, h, q3}}}; a break: {end, next,
ts, m: {market: {book: rows}} as nhl_live_prices.compact}; stats-{sport}-{year}.json.gz {id: {away, home, w: {period: [first,
last]}, s: {period: {a, h}}}}, running totals in STATS' order. Resumable. Needs pandas and pyarrow (the job installs them).
Run: python3 scripts/hoops_live_prices.py --sport nba --max-credits 680000 [--seasons last,third,this] [--limit 3] [--commit]
"""
import argparse
import gzip
import json
import os
import tempfile
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta

import backfill_oddsapi as B
import nhl_live_prices as L
import oddsapi as A

OUT = os.path.join(A.OUT_DIR, 'hoops_live')
PBP = 'https://github.com/sportsdataverse/sportsdataverse-data/releases/download/{rel}/play_by_play_{year}.parquet'
REL = {'nba': 'espn_nba_pbp', 'ncaab': 'espn_mens_college_basketball_pbp'}
SLUG = {'nba': 'nba', 'ncaab': 'college-basketball'}
FILES = {'this': ('data.json', 2027), 'last': ('history.json', 2026), 'third': ('history-2025.json', 2025)}
GAME = ['h2h', 'spreads', 'totals', 'team_totals']
HALF = ['spreads_h2', 'totals_h2']
BREAKS = {   # break: (the period that just ended, markets)
    'nba': {'q1': (1, GAME + ['spreads_q2', 'totals_q2']), 'h': (2, GAME + HALF + ['team_totals_h2', 'spreads_q3', 'totals_q3']),
            'q3': (3, GAME + ['spreads_q4', 'totals_q4'])},
    'ncaab': {'h': (1, GAME + HALF)}}
STATS = ('pts', 'fg2m', 'fg2a', 'rimm', 'rima', 'fg3m', 'fg3a', 'ftm', 'fta', 'oreb', 'dreb', 'tov', 'foul')
HALF_WAIT = 9      # minutes into halftime: the 2nd half lines are up by then
WORKERS = 6


def ask_at(end, nxt, half):
    """When to ask: 9 minutes into halftime; a quarter break is shorter than the 5 minutes between snapshots, so at its end."""
    return min(end + timedelta(minutes=HALF_WAIT), nxt) if half else nxt


def tally(row, t):
    """One play into a team's running totals (STATS' order)."""
    kind, made, worth = str(row['type_text'] or ''), bool(row['scoring_play']), row['score_value'] or 0
    low, pts = kind.lower(), row['points_attempted']
    if made:
        t[0] += int(worth)
    if 'freethrow' in low.replace(' ', ''):   # college writes MadeFreeThrow
        t[7] += made
        t[8] += 1
    elif bool(row['shooting_play']):
        three = pts == 3 or (made and worth == 3) or 'three point' in str(row['text'] or '').lower()
        i = 5 if three else 1
        t[i] += made
        t[i + 1] += 1
        if not three and any(w in low for w in ('layup', 'dunk', 'tip')):
            t[3] += made
            t[4] += 1
    elif 'offensive rebound' in low:
        t[9] += 1
    elif 'defensive rebound' in low:
        t[10] += 1
    elif 'turnover' in low:
        t[11] += 1
    elif 'foul' in low:
        t[12] += 1


def stats(sport, year, want):
    """{game id: {w, s}} for the games we want, from the season's play-by-play."""
    import pandas as pd
    import pyarrow.parquet as pq
    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, 'p.parquet')
        urllib.request.urlretrieve(PBP.format(rel=REL[sport], year=year), path)
        f = pq.ParquetFile(path)
        cols = ['game_id', 'period_number', 'wallclock', 'type_text', 'text', 'scoring_play', 'score_value', 'shooting_play',
                'points_attempted', 'team_id', 'home_team_id']
        have = set(f.schema.names)
        print(f'{sport} {year} play-by-play: {f.metadata.num_rows} plays; missing columns {[c for c in cols if c not in have]}', flush=True)
        run, out = {}, {}
        for batch in f.iter_batches(batch_size=200_000, columns=[c for c in cols if c in have]):
            d = batch.to_pandas()
            for c in cols:
                if c not in d:
                    d[c] = None
            d = d[d.game_id.astype('int64').astype(str).isin(want)]
            for c in ('score_value', 'points_attempted', 'team_id', 'period_number'):
                d[c] = pd.to_numeric(d[c], errors='coerce')
            d = d.astype(object).where(d.notna(), None)
            for r in d.to_dict('records'):
                g, p = str(int(r['game_id'])), int(r['period_number'] or 0)
                x = out.setdefault(g, {'w': {}, 's': {}})
                t = run.setdefault(g, {'a': [0] * len(STATS), 'h': [0] * len(STATS)})
                if r['wallclock']:
                    w = A.iso(pd.Timestamp(r['wallclock']).to_pydatetime())
                    lo, hi = x['w'].get(p, (w, w))
                    x['w'][p] = (min(lo, w), max(hi, w))
                if r['team_id'] is not None:
                    tally(r, t['h' if int(r['team_id']) == int(r['home_team_id']) else 'a'])
                x['s'][p] = {k: list(v) for k, v in t.items()}
    return out


def save(path, doc):
    os.makedirs(OUT, exist_ok=True)
    with open(path, 'wb') as raw, gzip.GzipFile(fileobj=raw, mode='wb', mtime=0) as f:
        f.write(json.dumps(doc, separators=(',', ':'), sort_keys=True).encode())


def games_of(sport, name):
    """Finished games that had a closing line."""
    with open(os.path.join(A.ROOT, SLUG[sport], name), encoding='utf-8') as f:
        doc = json.load(f)
    return {str(g['id']): g for gs in doc['games'].values() for g in gs or [] if g.get('state') == 'final' and (g.get('odds') or g.get('fo'))}


def pull(sport, e, rec, flip):
    """One game's breaks."""
    out = {}
    for b, (p, markets) in BREAKS[sport].items():
        end, nxt = (rec['w'].get(p) or [None, None])[1], (rec['w'].get(p + 1) or [None])[0]
        if not end or not nxt or not timedelta(0) < A.parse(nxt) - A.parse(end) < timedelta(minutes=45):
            continue
        r = A.historical_event_odds(sport, e['id'], ask_at(A.parse(end), A.parse(nxt), b == 'h'), markets) or {}
        sides = (e['home_team'], e['away_team']) if flip else (e['away_team'], e['home_team'])
        m = L.compact(r.get('data'), *sides)
        if m:
            out[b] = {'end': end, 'next': nxt, 'ts': r.get('timestamp'), 'm': m}
    return out


def season(sport, which, limit, commit):
    name, year = FILES[which]
    games = games_of(sport, name)
    path, spath = (os.path.join(OUT, f'{x}{sport}-{year}.json.gz') for x in ('', 'stats-'))
    saved = L.load(path)
    st = stats(sport, year, set(games))
    full = {k: {'away': games[k]['away'], 'home': games[k]['home'], **v} for k, v in st.items()}
    save(spath, full)
    todo = {}
    for k, g in games.items():
        if k not in saved['games'] and len((full.get(k) or {}).get('w') or {}) > 1:
            todo.setdefault(A.parse(g['start']).astimezone(A.ET).date().isoformat(), []).append(g)
    left = sum(map(len, todo.values()))
    print(f'{sport} {year}: {len(games)} games, {len(full)} with play-by-play, {left} to pull', flush=True)
    n, pool = 0, ThreadPoolExecutor(WORKERS)
    try:
        for i, (day, gs) in enumerate(sorted(todo.items(), reverse=True)):
            start, pairs = datetime.fromisoformat(day).replace(tzinfo=A.ET), []
            wait = [{'id': str(g['id']), 'away': g['away'], 'home': g['home'], 'start': g['start'], 'away_name': g.get('awayName'),
                     'home_name': g.get('homeName')} for g in gs]
            for hour in (10, 17):   # a game listed late in the day is in the second look
                if wait:
                    snap = A.historical_events(sport, start + timedelta(hours=hour), start, start + timedelta(hours=30)) or {}
                    got = A.match(sport, snap.get('data') or [], wait)[0]
                    pairs += got
                    ids = {g['id'] for _, g, _ in got}
                    wait = [g for g in wait if g['id'] not in ids]
            if limit:
                pairs = pairs[:limit - n]
            jobs = [(g, pool.submit(pull, sport, e, full[g['id']], flip)) for e, g, flip in pairs]
            stop = None
            for g, j in jobs:
                try:
                    got = j.result()
                except (A.BudgetExceeded, A.BelowFloor) as err:
                    stop = err
                    continue
                if got:
                    saved['games'][g['id']] = {'away': g['away'], 'home': g['home'], **got}
                    n += 1
                    if limit:
                        print(g['id'], g['away'], g['home'], {b: (x['end'], x['ts'], {m: len(v) for m, v in x['m'].items()}) for b, x in got.items()}, full[g['id']]['s'])
            if stop:
                raise stop
            if limit and n >= limit:
                return
            if i % 30 == 29:
                save(path, saved)
                if commit:
                    B.git_push()
                print(f'{day}: {n} games, {A.used()} credits', flush=True)
    finally:
        pool.shutdown()
        save(path, saved)
        if commit:
            B.git_push()
        print(f'hoops_live {sport} {year}: {n} games this run, {len(saved["games"])} saved, {A.used()} credits, {A.remaining()} left', flush=True)


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--sport', choices=sorted(REL), required=True)
    p.add_argument('--max-credits', type=int, default=0)
    p.add_argument('--seasons', default='last,third,this')
    p.add_argument('--limit', type=int, default=0)
    p.add_argument('--commit', action='store_true')
    a = p.parse_args()
    A.BUDGET, rows = a.max_credits, A.log_usage
    spent = {'c': 0}
    A.log_usage = lambda path, sport, credits, left: spent.update(c=spent['c'] + credits, left=left)   # one row a season, not 20,000
    try:
        for w in a.seasons.split(','):
            try:
                season(a.sport, w, a.limit, a.commit)
            finally:
                rows('/historical hoops_live', a.sport, spent['c'], spent.get('left'))
                spent['c'] = 0
                if a.commit:
                    B.git_push()
    except (A.BudgetExceeded, A.BelowFloor) as err:
        print('stopped:', err)


if __name__ == '__main__':
    main()
