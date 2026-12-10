"""
Systems backtest (Chris, Dec 10): a pick's reasons plus the line move.

Every Picks v2 candidate on three seasons (picks_v2.backtest_all with prev2 / prev /
current: as-of-date evidence, qualifying or not) gets the line move on its market from
the 10 AM line to the close (backtest_moves.py's consensus and the Line Check rule):
Agree (the line moved toward the pick), Disagree (away from it) or None.

A spot is sport · segment · market · one reason (Rider, Hot, Due, Spot, Season,
Matchup, Projection...) or the qualified pick itself · Line Check. Graded 1 unit at the
saved closing price (the honest "wait for the move" test); the 10 AM line's grade sits
beside it (what an early bettor got).

Levels (Chris, Dec 10: "15-30-45"): Watch 15-29 bets, System 30-44, Strong 45+, counted
on the past seasons. Every level needs a +5% return on the past seasons, a profit in
each past season with bets, and then a profit on this season, which it never saw.

  python3 scripts/backtest_systems.py /tmp/sys/cand_*.json  ->  data_feed/backtest/systems.json
"""
import json
import os
import sys
from collections import defaultdict
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import backtest_moves as BM  # noqa: E402

ROOT = BM.ROOT
OUT = os.path.join(ROOT, 'data_feed', 'backtest', 'systems.json')
EV = {'E1': 'Season', 'E2': 'Matchup', 'E3': 'Hot', 'E4': 'Rider', 'E5': 'League Trend', 'E6': 'Team Split',
      'E7': 'Due', 'E8': 'Projection', 'E9': 'Starter', 'E10': 'Tonight'}
MKT = {'ml': 'ml', 'ats': 'ats', 'total': 'total'}
LEVELS = ((45, 'Strong'), (30, 'System'), (15, 'Watch'))
MIN_ROI = 0.05


def side_of(m, sel):
    if m == 'total':
        return {'hi': 'over', 'lo': 'under'}.get(sel)
    return sel if sel in ('home', 'away') else None


class Lines:
    """The 10 AM line and the close for a game's segment market, from the Odds API history."""

    def __init__(self):
        self.days, self.seasons = {}, {}

    def day(self, sport, d):
        k = (sport, d)
        if k not in self.days:
            self.days[k] = (BM.load(os.path.join(BM.HIST, sport, f'{d}.json'), {}) or {}).get('games') or {}
        return self.days[k]

    def season_close(self, sport, d, a, h):
        if sport not in self.seasons:
            S = {}
            for f in os.listdir(os.path.join(BM.HIST, sport)):
                if len(f) == 9 and f[:4].isdigit():   # 2025.json
                    S.update((BM.load(os.path.join(BM.HIST, sport, f), {}) or {}).get('games') or {})
            self.seasons[sport] = {k.lower(): v for k, v in S.items()}
        return self.seasons[sport].get(f'{d}|{a}|{h}'.lower()) or {}

    def get(self, sport, d, a, h, seg, m):
        day = self.day(sport, d)
        op = day.get(f'{a}|{h}') or day.get(f'{a}|{h}'.upper()) or {}
        ob = ((op.get('open_am') or {}).get(seg) or {}).get(m) or ((op.get('open') or {}).get(seg) or {}).get(m)
        cb = ((op.get('close') or {}).get(seg) or {}).get(m) or ((self.season_close(sport, d, a, h).get('books') or {}).get(seg) or {}).get(m)
        if not ob or not cb:
            return None
        o, c = BM.consensus(m, ob), BM.consensus(m, cb)
        if not o or not c:
            return None
        return o, c, BM.best_at(m, ob, o[0])


def et_day(start):
    return datetime.fromisoformat(start.replace('Z', '+00:00')).astimezone(BM.ET).date().isoformat()


def annotate(cands):
    L = Lines()
    out = []
    for p in cands:
        m = MKT.get(p['mkt'])
        side = side_of(p['mkt'], p['sel']) if m else None
        lc, size, open_units = 'None', None, None
        if side and p.get('start'):
            d = et_day(p['start'])
            got = L.get(p['sport'], d, p['away'], p['home'], p['seg'], m) or (L.get(p['sport'], p['date'], p['away'], p['home'], p['seg'], m) if p.get('date') != d else None)
            if got is None:
                lc = 'NA'   # no 10 AM line or close saved
            else:
                o, c, op_price = got
                mv = BM.move(m, o, c)
                if mv:
                    sgn, size = mv
                    to = ('home' if sgn > 0 else 'away') if m != 'total' else ('over' if sgn > 0 else 'under')
                    lc = 'Agree' if to == side else 'Disagree'
                # the 10 AM grade: the pick at the 10 AM consensus line and best price
                if op_price and p.get('sc'):
                    try:
                        r = BM.grade(m, side, tuple(p['sc']), op_price)
                        open_units = r[1] if r else None
                    except (KeyError, TypeError):
                        pass
        q = {k: p[k] for k in ('sport', 'season', 'date', 'game', 'seg', 'mkt', 'sel', 'pick', 'price', 'status', 'units', 'tier', 'net', 'tags')}
        q.update(evidence=sorted({EV.get(e, e) for e in p.get('evidence') or []}), qualified=p.get('qualified'),
                 lc=lc, move=size, open_units=open_units)
        out.append(q)
    return out


def agg(rows, key='units'):
    w = sum(1 for r in rows if r['status'] == 'W')
    l = sum(1 for r in rows if r['status'] == 'L')
    p = sum(1 for r in rows if r['status'] == 'P')
    u = sum(r[key] or 0 for r in rows)
    n = w + l + p
    return {'n': n, 'w': w, 'l': l, 'p': p, 'units': round(u, 2), 'roi': round(u / n, 4) if n else None}


def spots(rows):
    """Every spot a candidate belongs to: (reason, line check)."""
    G = defaultdict(list)
    for r in rows:
        reasons = ['Any reason'] + r['evidence'] + (['Qualified pick'] if r['qualified'] else []) + \
                  [t for t in r['tags'] if t in ('Over', 'Under', 'Chalk', 'Plus')]
        for why in reasons:
            for lc in ('Any', r['lc']):
                if lc == 'NA':
                    continue
                G[(r['sport'], r['seg'], r['mkt'], why, lc)].append(r)
    return G


def systems(rows):
    out = []
    for k, rs in spots(rows).items():
        past = [r for r in rs if r['season'] != 'current']
        now = [r for r in rs if r['season'] == 'current']
        t = agg(past)
        per = {s: agg([r for r in past if r['season'] == s]) for s in ('prev2', 'prev') if any(r['season'] == s for r in past)}
        level = next((name for n, name in LEVELS if t['n'] >= n), None)
        ok = bool(level and t['roi'] is not None and t['roi'] >= MIN_ROI and all(v['units'] > 0 for v in per.values()))
        test = agg(now)
        out.append({'sport': k[0], 'seg': k[1], 'mkt': k[2], 'reason': k[3], 'lc': k[4], 'level': level if ok else None,
                    'past': t, 'past_seasons': per, 'now': test, 'now_open': agg([r for r in now if r['open_units'] is not None], 'open_units'),
                    'held': ok and test['n'] > 0 and test['units'] > 0})
    return out


def main(paths):
    cands = []
    for f in paths:
        cands += BM.load(f, []) or []
    rows = annotate(cands)
    sy = systems(rows)
    # the Line Check answer: every qualified pick, Agree vs Disagree vs None, by sport
    lc = {}
    for sp in sorted({r['sport'] for r in rows}):
        q = [r for r in rows if r['sport'] == sp and r['qualified']]
        lc[sp] = {x: {'past': agg([r for r in q if r['lc'] == x and r['season'] != 'current']),
                      'now': agg([r for r in q if r['lc'] == x and r['season'] == 'current'])} for x in ('Agree', 'Disagree', 'None', 'NA')}
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    found = [s for s in sy if s['level']]
    with open(OUT, 'w', encoding='utf-8') as f:
        json.dump({'about': __doc__.strip().split('\n\n')[0], 'built': datetime.now(BM.ET).isoformat(timespec='minutes'),
                   'candidates': len(rows), 'line_check_on_picks': lc,
                   'systems': sorted(found, key=lambda s: (-(s['now']['units'] or 0)))}, f, indent=1)
    print('candidates', len(rows), '| with a line read', sum(1 for r in rows if r['lc'] != 'NA'))
    print('LINE CHECK ON QUALIFIED PICKS')
    for sp, v in lc.items():
        print(' ', sp, ' | '.join(f"{x}: past {a['past']['w']}-{a['past']['l']} {a['past']['roi'] or 0:+.1%}, now {a['now']['w']}-{a['now']['l']} {a['now']['units']:+.1f}u" for x, a in v.items() if x != 'NA'))
    by = defaultdict(lambda: [0, 0])
    for s in found:
        by[s['level']][0] += 1
        by[s['level']][1] += s['held']
    print('found', {k: f'{v[0]} found, {v[1]} held' for k, v in by.items()})
    for s in sorted(found, key=lambda s: -s['now']['units'])[:40]:
        t, n = s['past'], s['now']
        print(f"{s['level']:6} {s['sport']:5} {s['seg']:4} {s['mkt']:5} {s['reason'][:15]:15} {s['lc']:8} past {t['w']}-{t['l']}-{t['p']} {t['roi']:+.1%} | now {n['w']}-{n['l']}-{n['p']} {n['units']:+.1f}u")


if __name__ == '__main__':
    main(sys.argv[1:])
