"""The Stack (Chris, Jan 1: "use all of our data... this is your day of the week angle, this is your Due Factor, they're trailing
and the line fits, it's a line move play... this ultimate system"; admin and Telegram only).

Each signal points a game's total one way before it starts, a fixed direction, one vote a signal:
  due       last 5 went 1-4 or worse one way, the rest of the season .500+ that way: due to go back
  dow       a team's Over-Under on this weekday, 4+ games at 70%+ one way
  form      60%+ one way this season and over the last 10
  streak    4+ straight one way
  rest      a team played last night: Under
  afterOT   a team's last game went to overtime: Under
  outlier   the total is well off a team's usual: back toward it
  move      the total moved over the site's bar: with the move
  line      basketball at the half only: the 2nd-half line is 1+ point better than it should be (against: 1+ worse)
Net = signals for - signals against. Tested Jan 1 on hockey at both breaks (three seasons) and every halftime sport (two): more
agreement wins more on TOTALS in the NHL and the NBA only. Nothing on sides, and nothing in college basketball or football.
Shuffling the signals between games: luck did as well 0.1% of the time (NHL after the 1st, net 3+) and 0.9% (NBA, net 2+).
NBA on games it had never seen (Jan 1, all of 2024-25 and about 1,000 more from 2025-26): 162-113, +24.8u, up in all three seasons (luck
0.6%); after the 1st and 3rd quarters it lost. All three seasons: Under 137-80, +36.5u, Over 100-84, +1.1u (TESTED): counted apart.
Our own pick on the game is shown, never counted: with it the score did a little worse.
"""
import json
import os
import re
from collections import defaultdict
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ET = ZoneInfo('America/New_York')
SLUG = {'nhl': 'nhl', 'nba': 'nba'}
FILES = {'nhl': ('history-2025.json', 'history-games.json', 'sport.json'), 'nba': ('history-2025.json', 'history.json', 'data.json')}
OFF = {'nhl': 0.4, 'nba': 7}       # how far off a team's usual total counts
NET = 2
DAYS = ('Mondays', 'Tuesdays', 'Wednesdays', 'Thursdays', 'Fridays', 'Saturdays', 'Sundays')


def sign(x):
    return (x > 0) - (x < 0)


def votes(past, weekday):
    """{signal: +1 Over / -1 Under} from a team's finished games [(weekday, went Over)], oldest first."""
    x, out = [v for _, v in past], {}
    if len(x) >= 10:
        last, rest = sum(x[-5:]), sum(x[:-5]) / len(x[:-5])
        if last <= 1 and rest >= 0.5:
            out['due'] = 1
        elif last >= 4 and rest <= 0.5:
            out['due'] = -1
        year, ten = sum(x) / len(x), sum(x[-10:]) / 10
        if min(year, ten) >= 0.6:
            out['form'] = 1
        elif max(year, ten) <= 0.4:
            out['form'] = -1
    same = [v for w, v in past if w == weekday]
    if len(same) >= 4:
        p = sum(same) / len(same)
        if p >= 0.7 or p <= 0.3:
            out['dow'] = 1 if p >= 0.7 else -1
    if len(x) >= 4 and len(set(x[-4:])) == 1:
        out['streak'] = 1 if x[-1] else -1
    return out


def words(k, team, v, past, weekday):
    side, x = ('Over', 'Under')[v < 0], [o for _, o in past]
    if k == 'due':
        n = sum(x[-5:])
        return f"{team} due for an {side} (last 5: {n} Over, {5 - n} Under)"
    if k == 'dow':
        same = [o for w, o in past if w == weekday]
        n = sum(o == (v > 0) for o in same)
        return f'{team} {side}s on {DAYS[weekday]}: {n}-{len(same) - n}'
    if k == 'form':
        n = sum(o == (v > 0) for o in x)
        return f'{team} {side}s this season: {n}-{len(x) - n}'
    n = 1
    while n < len(x) and x[-1 - n] == x[-1]:
        n += 1
    return f'{team} {n} straight {side}s'


def poss(t):
    return t + ("'" if t.endswith('s') else "'s")


def total_moves(key):
    """{(day, away, home): +1 up / -1 down} where the game total moved over the bar."""
    import move_tracker
    out, d = {}, os.path.join(ROOT, SLUG[key], 'odds')
    for f in os.listdir(d) if os.path.isdir(d) else []:
        if not re.fullmatch(r'\d{4}-\d\d-\d\d\.json', f):
            continue
        try:
            with open(os.path.join(d, f), encoding='utf-8') as fh:
                games = json.load(fh).get('games') or []
        except (OSError, ValueError):
            continue
        for g in games:
            for seg, m, x, _ in move_tracker.moves(key, g):
                if (seg, m) == ('game', 'total'):
                    out[(f[:10], g['away'], g['home'])] = sign(x['d'])
    return out


def our_picks(key):
    for p in ('premium/picks_log_v2.json', 'picks_log_v2.json'):
        try:
            with open(os.path.join(ROOT, p), encoding='utf-8') as f:
                d = json.load(f)
        except (OSError, ValueError):
            continue
        rows = d if isinstance(d, list) else d.get('picks') or []
        rows = rows if isinstance(rows, list) else list(rows.values())
        return {(p['date'], p['away'], p['home']): p['sel'] for p in rows if isinstance(p, dict) and p.get('sport') == key and p.get('mkt') == 'total' and p.get('sel') in ('over', 'under')}
    return {}


def signals(key, name=None):
    """{(day, away, home): {'v': {signal: +1 / -1}, 'w': [[+1 / -1, words]], 'id', 'season'}} for every game, played or not,
    each from what was known before it."""
    import coffee
    name, moved, picks, out = name or (lambda t: t), total_moves(key), our_picks(key), {}
    for n, f in enumerate(FILES[key]):
        past, totals, last = defaultdict(list), defaultdict(list), {}
        for g in coffee.games_of(coffee.read(os.path.join(ROOT, SLUG[key], f))):
            if g.get('state') in ('postponed', 'canceled'):
                continue
            day, line = coffee.day_of(g), (coffee.lines(g, 'game').get('total') or {}).get('line')
            wd, tally, said = day.weekday(), defaultdict(int), []

            def add(k, v, text):
                tally[k] += v
                said.append([v, text, k])
            for t in (g['away'], g['home']):
                for k, v in votes(past[t], wd).items():
                    add(k, v, words(k, name(t), v, past[t], wd))
                if t in last:
                    if (day - coffee.day_of(last[t])).days <= 1:
                        add('rest', -1, f'{name(t)} played last night')
                    if 'ot' in coffee.after_tags(key, last[t], 0):
                        add('afterOT', -1, f'{name(t)} coming off overtime')
                if line is not None and len(totals[t]) >= 6:
                    off = line - sum(totals[t]) / len(totals[t])
                    if abs(off) >= OFF[key]:
                        add('outlier', -sign(off), f"Total is {abs(off):.1f} {'above' if off > 0 else 'below'} the {poss(name(t))} usual")
            k = (str(day), g['away'], g['home'])
            if moved.get(k):
                add('move', moved[k], f"Total moved {'up' if moved[k] > 0 else 'down'}")
            v = {a: sign(b) for a, b in tally.items() if b}
            out[k] = {'v': v, 'w': [[s, x] for s, x, a in said if v.get(a) == s], 'id': str(g.get('id')), 'season': n, 'pick': picks.get(k)}
            if g.get('state') == 'final':
                r = coffee.result(g, 'game').get('tot')
                for t in (g['away'], g['home']):
                    if r in ('O', 'U'):
                        past[t].append((wd, r == 'O'))
                    if line is not None:
                        totals[t].append(line)
                    last[t] = g
    return out


def net(sig, side):
    """Signals for the side minus signals against it."""
    return sum((sig or {}).get('v', {}).values()) * (1 if side == 'over' else -1)


def half_rule(rs, sig, pay, sides=('over', 'under')):
    """The NBA 2nd-half total, net 2+ with the line's own vote: the rule for the Worker, or None; and the seasons."""
    per = {}
    for r in rs:
        s = sig.get(tuple(r['id'].split('|')))
        if not r['final'] or r['side'] != 'home' or r['ctot'] is None or not s:
            continue
        off = 0 if r['btot'] is None or abs(r['ctot'] - r['btot']) < 1 else sign(r['ctot'] - r['btot'])
        for side, price in (('over', r['cpo']), ('under', r['cpu'])):
            if side not in sides:
                continue
            z = 1 if side == 'over' else -1
            v = (r['t2'] - r['ctot']) * z
            if price and v and net(s, side) - off * z >= NET:
                t = per.setdefault(r['season'], [0, 0, 0.0])
                t[0 if v > 0 else 1] += 1
                t[2] = round(t[2] + (pay(price) if v > 0 else -1), 2)
    w, l, u = (round(sum(t[i] for t in per.values()), 1) for i in range(3))
    on = len(per) > 1 and all(t[2] > 0 for t in per.values()) and w + l >= 40
    return ([{'kind': 'stack', 'market': m, 'min': NET, 'name': 'The Stack', 'rec': [int(w), int(l), u]} for m in ('over', 'under')] if on else []), per


SINCE = '2027-01-01'   # the three-season test stops the night before; later games add to it
TESTED = {'over': {'2024-25': [58, 53, -3.4], '2025-26': [23, 16, 3.2], '2026-27': [19, 15, 1.2]},
          'under': {'2024-25': [64, 39, 15.7], '2025-26': [28, 18, 5.4], '2026-27': [45, 23, 15.4]}}


def with_tested(rules, per, rs, sig, pay):
    """The NBA rule's record as shown: the three-season test plus the games since, Over and Under apart. (rules, {season}, {side: {season}})"""
    by = {m: {y: list(v) for y, v in t.items()} for m, t in TESTED.items()}
    for side in by:
        new = half_rule([r for r in rs if r['d'] >= SINCE], sig, pay, (side,))[1]
        for y, v in new.items():
            t = by[side].setdefault(y, [0, 0, 0.0])
            by[side][y] = [t[0] + v[0], t[1] + v[1], round(t[2] + v[2], 2)]
    tot = {y: [round(sum(by[m].get(y, [0, 0, 0])[i] for m in by), 2) for i in range(3)] for y in sorted(set().union(*by.values()))}
    for r in rules:
        v = list(by[r['market']].values())
        r['rec'] = [sum(x[0] for x in v), sum(x[1] for x in v), round(sum(x[2] for x in v), 1)]
    return rules, tot, by


def card(s):
    return None if not s else {'v': s['v'], 'w': s['w'], 'pick': s.get('pick')}


if __name__ == '__main__':
    today = datetime.now(timezone.utc).astimezone(ET).date().isoformat()
    for sport in SLUG:
        for k, s in signals(sport).items():
            if k[0] == today:
                print(sport, k, sum(s['v'].values()), s['v'], [x[1] for x in s['w']], s['pick'])
