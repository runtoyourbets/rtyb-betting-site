"""
Systems / Edge Plays backtest (Chris, Dec 10): what the line move from the morning line
to the close says, every sport, segment and market, three seasons.

  open  = the 10 AM ET line on game day (football: two days before), the Odds API
          history's day files: `open_am` (this season, where the live open is kept as
          `open`) else `open` (past seasons' opens backfill is the 10 AM line)
  close = the closing line, the Odds API history's season files (`books` for the
          consensus, `segments` for the price the bet is graded at)
  score = data_seed/games/{sport}/{season}.json line scores (NHL: data_seed/nhl_*_games.json
          and schedule_data.json for this season)

A move (the Line Check rule, scripts/linecheck.py): a spread or total line moving
half a point or more, else the no-vig price on the same number moving 2%+;
moneyline: the no-vig win chance moving 2%+. Every move is bet two ways at the
closing price, 1 unit: Follow (the side the line moved to) and Fade (the other).

Rules are found on the past seasons and tested on the latest one (in-season sports:
this season; off-season sports: their last full season), which they never saw.

python3 scripts/backtest_moves.py  ->  data_feed/backtest/moves.json + a printed summary
"""
import glob
import json
import os
import statistics
from collections import defaultdict
from datetime import datetime
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HIST = os.path.join(ROOT, 'data_feed', 'oddsapi', 'history')
OUT = os.path.join(ROOT, 'data_feed', 'backtest', 'moves.json')
ET = ZoneInfo('America/New_York')

# segment -> periods in it (None: the final score)
SEGS = {
    'nba': {'1q': 1, '1h': 2, 'game': None}, 'wnba': {'1q': 1, '1h': 2, 'game': None},
    'nfl': {'1q': 1, '1h': 2, 'game': None}, 'ncaaf': {'1q': 1, '1h': 2, 'game': None},
    'ncaab': {'1h': 1, 'game': None}, 'nhl': {'1p': 1, 'game': None},
    'mlb': {'f5': 5, 'game': None}, 'ncaabase': {'game': None},
}
SEASONS = {'nba': [2025, 2026, 2027], 'ncaab': [2025, 2026, 2027], 'nhl': [2025, 2026, 2027],
           'nfl': [2024, 2025, 2026], 'ncaaf': [2024, 2025, 2026],
           'mlb': [2024, 2025, 2026], 'wnba': [2024, 2025, 2026], 'ncaabase': [2025, 2026]}
MARKETS = ('ats', 'total', 'ml')
LINE_STEP, PRICE_STEP = 0.5, 0.02


def load(p, d=None):
    try:
        with open(p, encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return d


def price(x):
    return x.get('price') if isinstance(x, dict) else x


def imp(p):
    if not isinstance(p, (int, float)) or p == 0:
        return None
    return 100 / (p + 100) if p > 0 else -p / (-p + 100)


def novig(a, b):
    x, y = imp(a), imp(b)
    return None if x is None or y is None else x / (x + y)


def units(p):
    """Win units for 1 unit risked at American price p."""
    return p / 100 if p > 0 else 100 / -p


def consensus(market, books):
    """(line, home / over no-vig) from {book: row}: the line most books post, the
    median no-vig there. Moneyline: (None, home no-vig)."""
    if not books:
        return None
    if market == 'ml':
        nv = [novig(price(r.get('home')), price(r.get('away'))) for r in books.values() if isinstance(r, dict)]
        nv = [x for x in nv if x is not None]
        return (None, statistics.median(nv)) if nv else None
    by = defaultdict(list)
    for r in books.values():
        try:
            if market == 'ats':
                ln = r['home']['line']
                nv = novig(price(r['home']), price(r['away']))
            else:
                ln = r['line']
                nv = novig(price(r['over']), price(r['under']))
        except (KeyError, TypeError):
            continue
        if ln is not None and nv is not None:
            by[ln].append(nv)
    if not by:
        return None
    ln = max(by, key=lambda x: len(by[x]))
    return ln, statistics.median(by[ln])


def best_at(market, books, line):
    """The best price on each side at the consensus line: the price the bet is graded at."""
    best = {}
    for r in books.values():
        try:
            if market == 'ml':
                rows = {'home': price(r['home']), 'away': price(r['away'])}
            elif market == 'ats':
                if r['home']['line'] != line:
                    continue
                rows = {'home': price(r['home']), 'away': price(r['away'])}
            else:
                if r['line'] != line:
                    continue
                rows = {'over': price(r['over']), 'under': price(r['under'])}
        except (KeyError, TypeError):
            continue
        for k, p in rows.items():
            if isinstance(p, (int, float)) and p != 0 and (k not in best or p > best[k]):
                best[k] = p
    if len(best) < 2:
        return None
    if market == 'ml':
        return best
    if market == 'ats':
        return {'home': {'line': line, 'price': best['home']}, 'away': {'line': -line, 'price': best['away']}}
    return {'line': line, 'over': best['over'], 'under': best['under']}


def move(market, o, c):
    """(direction, bucket): +1 toward the home team / the Over, -1 the other way."""
    if market != 'ml' and o[0] != c[0]:
        d = c[0] - o[0]
        if abs(d) < LINE_STEP:
            return None
        sgn = (-1 if d > 0 else 1) if market == 'ats' else (1 if d > 0 else -1)   # a home line going down = toward home
        a = abs(d)
        return sgn, 'line 0.5' if a <= 0.5 else 'line 1' if a <= 1 else 'line 1.5-2' if a <= 2 else 'line 2.5+'
    dp = c[1] - o[1]
    if abs(dp) < PRICE_STEP:
        return None
    a = abs(dp)
    tag = ('ml ' if market == 'ml' else 'price ') + ('2-4%' if a < 0.04 else '4-7%' if a < 0.07 else '7%+')
    return (1 if dp > 0 else -1), tag


def games(sport, season):
    """[{date, away, home, ls: (away periods, home periods), final: (a, h)}]"""
    out = []
    if sport == 'nhl':
        rows = []
        if season == 2027:
            sched = (load(os.path.join(ROOT, 'schedule_data.json'), {}) or {}).get('games') or {}
            for d, gs in sched.items():
                for g in gs:
                    if g.get('awayFinal') is not None and g.get('state') in ('OFF', 'FINAL'):
                        rows.append(dict(g, date=d))
        else:
            rows = load(os.path.join(ROOT, 'data_seed', f'nhl_{season - 1}_{str(season)[2:]}_games.json'), []) or []
        for g in rows:
            if g.get('awayFinal') is None or g.get('awayP1') is None:
                continue
            out.append({'date': g['date'], 'away': g['away'], 'home': g['home'],
                        'ls': ([g.get('awayP1')], [g.get('homeP1')]), 'final': (g['awayFinal'], g['homeFinal'])})
        return out
    d = load(os.path.join(ROOT, 'data_seed', 'games', sport, f'{season}.json'), {}) or {}
    for g in (d.get('games') or {}).values():
        if not g.get('final') or g.get('away_score') is None:
            continue
        out.append({'date': g['date'], 'away': g['away'], 'home': g['home'],
                    'ls': (g.get('away_ls') or [], g.get('home_ls') or []), 'final': (g['away_score'], g['home_score'])})
    return out


def seg_score(g, n):
    if n is None:
        return g['final']
    a, h = g['ls']
    if len(a) < n or len(h) < n or any(not isinstance(x, (int, float)) for x in a[:n] + h[:n]):
        return None
    return sum(a[:n]), sum(h[:n])


def grade(market, side, sc, close):
    """(result W/L/P, units) for side ('home'/'away'/'over'/'under') at the closing line and price."""
    a, h = sc
    if market == 'ml':
        p = close.get(side)
        if a == h:
            return 'P', 0.0
        won = (h > a) == (side == 'home')
    elif market == 'ats':
        p = price(close[side])
        m = (h - a) + close['home']['line'] if side == 'home' else (a - h) + close['away']['line']
        if m == 0:
            return 'P', 0.0
        won = m > 0
    else:
        p = price(close[side])
        t = a + h - close['line']
        if t == 0:
            return 'P', 0.0
        won = (t > 0) == (side == 'over')
    if not isinstance(p, (int, float)) or p == 0:
        return None
    return ('W', units(p)) if won else ('L', -1.0)


def fav_side(market, close):
    if market == 'ats':
        ln = close['home']['line']
        return 'home' if ln < 0 else 'away' if ln > 0 else None
    if market == 'ml':
        h, a = close.get('home'), close.get('away')
        nv = novig(h, a)
        return None if nv is None or nv == 0.5 else 'home' if nv > 0.5 else 'away'
    return None


def run():
    bets = []   # one row a move: the follow and the fade
    cover = {}
    for sport, segs in SEGS.items():
        for season in SEASONS[sport]:
            close_f = (load(os.path.join(HIST, sport, f'{season}.json'), {}) or {}).get('games') or {}
            days = {}
            n_games = n_open = 0
            for g in games(sport, season):
                key = f"{g['date']}|{g['away']}|{g['home']}"
                cl = close_f.get(key) or {}
                n_games += 1
                if g['date'] not in days:
                    days[g['date']] = (load(os.path.join(HIST, sport, f"{g['date']}.json"), {}) or {}).get('games') or {}
                op = days[g['date']].get(f"{g['away']}|{g['home']}") or {}
                if op.get('open_am') or op.get('open'):
                    n_open += 1
                for seg, n in segs.items():
                    sc = seg_score(g, n)
                    if sc is None:
                        continue
                    for m in MARKETS:
                        # the 10 AM line (this season's open_am), else the open; this season's
                        # close is the refresh's capture in the day file, past seasons' the backfill's
                        ob = ((op.get('open_am') or {}).get(seg) or {}).get(m) or ((op.get('open') or {}).get(seg) or {}).get(m)
                        cb = ((op.get('close') or {}).get(seg) or {}).get(m) or ((cl.get('books') or {}).get(seg) or {}).get(m)
                        if not ob or not cb:
                            continue
                        o, c = consensus(m, ob), consensus(m, cb)
                        if not o or not c:
                            continue
                        cp = best_at(m, cb, c[0])
                        if not cp:
                            continue
                        mv = move(m, o, c)
                        if not mv:
                            continue
                        sgn, bucket = mv
                        to = ('home' if sgn > 0 else 'away') if m != 'total' else ('over' if sgn > 0 else 'under')
                        other = {'home': 'away', 'away': 'home', 'over': 'under', 'under': 'over'}[to]
                        try:
                            f, d = grade(m, to, sc, cp), grade(m, other, sc, cp)
                        except (KeyError, TypeError):
                            continue
                        if not f or not d:
                            continue
                        fs = fav_side(m, cp)
                        bets.append({'sport': sport, 'season': season, 'seg': seg, 'market': m, 'bucket': bucket,
                                     'to': to, 'tofav': None if fs is None else ('fav' if to == fs else 'dog'),
                                     'date': g['date'], 'game': key, 'follow': f, 'fade': d})
            cover[f'{sport} {season}'] = {'games': n_games, 'with_open': n_open}
    return bets, cover


def agg(rows, side):
    w = sum(1 for r in rows if r[side][0] == 'W')
    l = sum(1 for r in rows if r[side][0] == 'L')
    p = sum(1 for r in rows if r[side][0] == 'P')
    u = sum(r[side][1] for r in rows)
    n = w + l + p
    return {'n': n, 'w': w, 'l': l, 'p': p, 'units': round(u, 2), 'roi': round(u / n, 4) if n else None,
            'pct': round(w / (w + l), 4) if w + l else None}


def systems(bets, min_n=50, min_roi=0.05):
    """Group by sport / segment / market / bucket (and toward fav / dog); find the
    rules on the training seasons, grade them on the test season."""
    latest = {s: max(v) for s, v in SEASONS.items()}
    groups = defaultdict(list)
    for b in bets:
        for split in ['all'] + ([b['tofav']] if b['tofav'] else []):   # every move, then toward the favorite / the dog
            groups[(b['sport'], b['seg'], b['market'], b['bucket'], split)].append(b)
    out = []
    for k, rows in groups.items():
        sport = k[0]
        train = [r for r in rows if r['season'] != latest[sport]]
        test = [r for r in rows if r['season'] == latest[sport]]
        for side in ('follow', 'fade'):
            t = agg(train, side)
            per = {s: agg([r for r in train if r['season'] == s], side) for s in sorted({r['season'] for r in train})}
            ok = (t['n'] >= min_n and t['roi'] is not None and t['roi'] >= min_roi
                  and len(per) >= 1 and all(v['units'] > 0 for v in per.values()))
            out.append({'sport': sport, 'seg': k[1], 'market': k[2], 'bucket': k[3], 'split': k[4], 'side': side,
                        'train': t, 'train_seasons': {str(s): v for s, v in per.items()}, 'test': agg(test, side), 'rule': ok})
    return out


def main():
    bets, cover = run()
    sy = systems(bets)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    rules = [s for s in sy if s['rule']]
    with open(OUT, 'w', encoding='utf-8') as f:
        json.dump({'about': __doc__.strip().split('\n\n')[0], 'built': datetime.now(ET).isoformat(timespec='minutes'),
                   'coverage': cover, 'moves': len(bets), 'systems': sy}, f, indent=1)
    print('coverage:', json.dumps(cover))
    print('moves:', len(bets), '| rules found:', len(rules))
    tot = defaultdict(lambda: [0, 0, 0, 0.0])
    for r in sorted(rules, key=lambda x: -(x['train']['roi'] or 0)):
        t, s = r['train'], r['test']
        print(f"{r['sport']:8} {r['seg']:4} {r['market']:5} {r['bucket']:11} {r['split']:3} {r['side']:6} "
              f"train {t['w']}-{t['l']}-{t['p']} {t['roi']:+.1%} | test {s['w']}-{s['l']}-{s['p']} {s['units']:+.1f}u "
              + (f"{s['roi']:+.1%}" if s['roi'] is not None else '-'))
        if r['split'] == 'all':
            x = tot[r['sport']]
            x[0] += s['w']; x[1] += s['l']; x[2] += s['p']; x[3] += s['units']
    print('test totals (all-moves rules):', {k: f'{v[0]}-{v[1]}-{v[2]} {v[3]:+.1f}u' for k, v in tot.items()})


if __name__ == '__main__':
    main()
