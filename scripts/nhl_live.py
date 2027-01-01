"""Live Betting, hockey (Chris, Jan 1: "find me a NHL live betting system... I want full unit plays... all the alerts in
there for hockey too"; admin and Telegram only, never the public site).

Three live bets, tested at every price books had inside the intermissions of three seasons (nhl_live_prices.py, 3,134
games, 13 markets; about 14,000 cuts looked at), on the consensus line (the number most books share, 2+ books, their median):
  lead1  - one-goal lead after the 2nd: the live game Under, when its price is no worse than fair. Fair = how often games
           with the same pregame total (within half a goal) and a one-goal lead stayed under, the other seasons only.
  down2a - a team down two after the 1st: its team total Over, at 1.5 more goals.
  down2b - a team down two after the 2nd: its team total Over, at half a goal more.
  stack1 - one-goal lead after the 1st and The Stack (scripts/stack.py) is net 2+ for the Under: the live game Under.
  tired2 - one-goal lead after the 2nd and a team played last night: the live game Under at any price -300 or better.
Each has to be up in every season with 40+ bets, recounted every build, or it turns itself off. Plus the RTYB Edge's
pregame spots (nhl_edge_today), sent once each.

lead2 (two-goal lead after the 2nd: live Over) was on for an hour on Jan 1: up in two seasons, then the third one pulled
went 147-168, -18.6u. Off. Also out, all three seasons at the shared line: 0-0 after the 1st, Under 4.5 (102-80, 103-108,
52-32); two goals in the 1st, 2nd period Over 1.5 (171-115 but -15.8u, 246-103, 112-52); 5+ goals in the 1st (53-54 Over);
any moneyline after the 1st. Shots and expected goals in the game add nothing the live price doesn't already have.

build() -> premium/second_half/nhl.json and the 'nhl' entry of halftime_feed.json (the Worker's nhlScan).
"""
import gzip
import json
import os
import statistics
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import stack

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ET = ZoneInfo('America/New_York')
PRICES = os.path.join(ROOT, 'data_feed', 'oddsapi', 'nhl_live')
EDGE = os.path.join(ROOT, 'premium', 'edge', 'nhl.json')
RULE_MIN = 40
MORE = (1.5, 2.5, 3.5)     # goals still allowed by the live line
POOL = 100                 # past games a fair price needs
NAMES = {'lead1': 'One-goal lead after the 2nd: live Under', 'down2a': 'Down two after the 1st: that team Over',
         'down2b': 'Down two after the 2nd: that team Over', 'stack1': 'The Stack, one-goal lead after the 1st: live Under',
         'tired2': 'One-goal lead after the 2nd, a team on no rest: live Under', 'lead2': 'Two-goal lead after the 2nd: live Over'}
MARKET = {'lead1': 'under', 'stack1': 'under', 'tired2': 'under', 'down2a': 'over', 'down2b': 'over', 'lead2': 'over'}


def _read(path, default=None):
    try:
        with open(path, encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def finals(path):
    """{id: game} of a file's finished regular season games."""
    got = {}

    def walk(o):
        if isinstance(o, dict):
            if 'als' in o and 'away' in o:
                if o.get('state', 'final') == 'final' and not o.get('post') and len(o['als'] or []) >= 3:
                    got[str(o['id'])] = o
            else:
                for v in o.values():
                    walk(v)
        elif isinstance(o, list):
            for v in o:
                walk(v)
    walk(_read(path, {}))
    return got


def prob(price):
    return 100 / (price + 100) if price > 0 else -price / (100 - price)


def pay(price):
    return price / 100 if price > 0 else 100 / -price


def american(p):
    p = min(max(p, 0.01), 0.99)
    return round(100 * (1 - p) / p) if p < 0.5 else -round(100 * p / (1 - p))


def pregame_total(g):
    return (((g.get('fo') or {}).get('game') or {}).get('total') or {}).get('line')


def break_state(g):
    """(goals so far, the lead) after two periods."""
    a, h = sum(g['als'][:2]), sum(g['hls'][:2])
    return a + h, abs(a - h)


def pool(games):
    """[(pregame total, goals after the 2nd)] of one-goal games."""
    out = []
    for g in games:
        t = pregame_total(g)
        if t is not None:
            n, d = break_state(g)
            if d == 1:
                out.append((t, g['as'] + g['hs'] - n))
    return out


def fair_under(rows, total, more):
    near = [r for t, r in rows if abs(t - total) <= 0.5]
    return sum(r < more for r in near) / len(near) if len(near) >= POOL else None


def consensus(rows):
    """{book: {line, over, under}} -> the shared half-goal line at its median prices, or None (the Worker's htCons)."""
    rows = [r for r in rows.values() if r.get('line') is not None and r['line'] % 1 == 0.5 and r.get('over') and r.get('under')]
    if not rows:
        return None
    n = defaultdict(int)
    for r in rows:
        n[r['line']] += 1
    top = max(n.values())
    if top < 2:
        return None
    mid = statistics.median(r['line'] for r in rows)
    line = sorted((x for x in n if n[x] == top), key=lambda x: (abs(x - mid), x))[0]
    at = [r for r in rows if r['line'] == line]

    def price(k):
        return sorted((r[k] for r in at), key=pay)[(len(at) - 1) // 2]
    return {'line': line, 'over': price('over'), 'under': price('under'), 'books': top}


def call_total(lead, more, c, fair):
    """The live game total after the 2nd period: [(rule, side)]."""
    if lead == 1 and fair is not None and prob(c['under']) <= fair:
        return [('lead1', 'under')]
    return [('lead2', 'over')] if lead == 2 and more == 2.5 else []


def quotes(rec, brk, market, team=''):
    """{book: {line, over, under}} of one saved market, only prices updated after the period ended."""
    out, end = {}, rec['ends'][0 if brk == 'b1' else 1]
    for book, v in ((rec.get(brk) or {}).get(market) or {}).items():
        d = {r[0]: r for r in v[1:] if r[1] == team}
        if (v[0] or '') >= end and 'o' in d and 'u' in d and d['o'][2] is not None:
            out[book] = {'line': d['o'][2], 'over': d['o'][3], 'under': d['u'][3]}
    return out


def season_prices(year):
    try:
        with gzip.open(os.path.join(PRICES, f'{year + 1}.json.gz'), 'rt', encoding='utf-8') as f:
            return json.load(f).get('games') or {}
    except (OSError, ValueError):
        return {}


def tired(s):
    return bool(s) and s['v'].get('rest') == -1


def stacked(s):
    return bool(s) and -sum(s['v'].values()) >= 2


def backtest(seasons, votes=None):
    """{rule: {season: [w, l, units]}}; each season's fair prices come from the other seasons only."""
    out, votes = {k: {} for k in NAMES}, votes or {}
    for year, games in sorted(seasons.items()):
        rest = pool(g for y, gs in seasons.items() if y != year for g in gs.values())

        def count(k, won, price):
            t = out[k].setdefault(f'{year}-{(year + 1) % 100:02d}', [0, 0, 0.0])
            t[0 if won else 1] += 1
            t[2] = round(t[2] + (pay(price) if won else -1), 4)
        for gid, rec in season_prices(year).items():
            g = games.get(gid)
            if not g:
                continue
            total, (goals, lead) = pregame_total(g), break_state(g)
            c = consensus(quotes(rec, 'b2', 'totals'))
            if c:
                fair = fair_under(rest, total, c['line'] - goals) if lead == 1 and total is not None else None
                if lead == 1 and tired(votes.get(gid)) and -300 <= c['under'] <= 250:
                    count('tired2', g['as'] + g['hs'] < c['line'], c['under'])
                for k, side in call_total(lead, c['line'] - goals, c, fair):
                    count(k, (g['as'] + g['hs'] > c['line']) == (side == 'over'), c[side])
            if abs(g['als'][0] - g['hls'][0]) == 1 and stacked(votes.get(gid)):
                c = consensus(quotes(rec, 'b1', 'totals'))
                if c and -300 <= c['under'] <= 250:
                    count('stack1', g['as'] + g['hs'] < c['line'], c['under'])
            for brk, n, k, more in (('b1', 1, 'down2a', 1.5), ('b2', 2, 'down2b', 0.5)):
                a, h = sum(g['als'][:n]), sum(g['hls'][:n])
                if abs(a - h) != 2:
                    continue
                team, now, end = ('a', a, g['as']) if a < h else ('h', h, g['hs'])
                c = consensus(quotes(rec, brk, 'team_totals', team))
                if c and c['line'] - now == more:
                    count(k, end > c['line'], c['over'])
    return out


def rules_of(back):
    out = []
    for k, per in back.items():
        ps = list(per.values())
        w, l, u = sum(p[0] for p in ps), sum(p[1] for p in ps), round(sum(p[2] for p in ps), 1)
        if len(ps) > 1 and all(p[2] > 0 for p in ps) and w + l >= RULE_MIN:
            out.append({'kind': 'nhl', 'key': k, 'market': MARKET[k], 'name': NAMES[k], 'rec': [w, l, u]})
    return out


def pregame(edge, now):
    """Tonight's Edge spots as plays; two that pull opposite ways on a team are left out."""
    day, out = now.astimezone(ET).date().isoformat(), []
    for x in (edge or {}).get('spots') or []:
        if x.get('date') != day or x.get('conflict') or x.get('price') is None or not x.get('start'):
            continue
        out.append({'id': str(x['game']), 'st': x['start'], 'sys': x['system'], 'team': x['team'],
                    'bet': x['bet'], 'line': x.get('line'), 'price': x['price'], 'name': x['name'], 'record': x['record'], 'story': x['story'],
                    'wait': x['system'] == 'ml1p' and not (x.get('goalies') or {}).get('confirmed')})
    return out


def grade(pl, g):
    """(result, units, what happened) of a saved play against its final game."""
    side, line = pl.get('side') or '', pl.get('line')
    if pl.get('market') == 'pre':
        home = pl.get('team') == g['home']
        p1, op1 = (g['hls'][0], g['als'][0]) if home else (g['als'][0], g['hls'][0])
        if pl['sys'] == 'ml1p':
            v, what = p1 - op1, f'1st period {p1}-{op1}'
        elif pl['sys'] == 'hot5':
            n = g['hs'] if home else g['as']
            v, what = line - n, f'{n} goals'
        else:
            v, what = (p1 - line) * (1 if pl['sys'] == 'shutout' else -1), f'{p1} in the 1st period'
    elif pl.get('team'):   # a live team total
        n = g['hs'] if pl['team'] == g['home'] else g['as']
        v, what = (n - line) * (1 if side.endswith('over') else -1), f"Final {g['as']}-{g['hs']}"
    else:
        n = g['as'] + g['hs']
        v, what = (n - line) * (1 if side == 'over' else -1), f"Final {g['as']}-{g['hs']}"
    res = 'W' if v > 0 else 'L' if v < 0 else 'P'
    return res, round(pay(pl['price']) if res == 'W' else -1.0 if res == 'L' else 0.0, 2), what


def grade_all(plays):
    """Grade every hockey play in place (second_half.halftime_results)."""
    mine = [p for p in plays if p.get('sport') == 'nhl']
    if not mine:
        return
    games = finals(os.path.join(ROOT, 'nhl', 'sport.json'))
    for p in mine:
        g = games.get(str(p['id']).split('|')[0])
        if g:
            p['res'], p['u'], p['what'] = grade(p, g)


def slate(doc, rows, now, votes=None):
    """Yesterday's and today's games not final yet, each with its fair Under at 1.5, 2.5 and 3.5 more goals."""
    teams, today, out = doc.get('teams') or {}, now.astimezone(ET).date(), []

    def name(code):
        t = teams.get(code) or {}
        return t.get('name') or code
    for d in ((today - timedelta(days=1)).isoformat(), today.isoformat()):
        for g in (doc.get('games') or {}).get(d) or []:
            if g.get('state') not in ('pre', 'in') or not g.get('start'):
                continue
            total = pregame_total(g)
            fair = {str(m): round(p, 4) for m in MORE for p in [fair_under(rows, total, m) if total is not None else None] if p is not None}
            out.append({'id': str(g['id']), 'd': d, 'st': g['start'], 'home': g['home'], 'away': g['away'],
                        'hfull': name(g['home']), 'afull': name(g['away']), 'total': total, 'fair': fair,
                        'sig': stack.card((votes or {}).get(str(g['id'])))})
    return out


def build(now=None):
    """The feed entry for the Worker; also writes premium/second_half/nhl.json for the admin."""
    now = now or datetime.now(timezone.utc)
    seasons = defaultdict(dict)
    for f in ('history-2025.json', 'history-games.json', 'sport.json'):
        for k, g in finals(os.path.join(ROOT, 'nhl', f)).items():
            seasons[int(k[:4])][k] = g
    doc = _read(os.path.join(ROOT, 'nhl', 'sport.json'), {}) or {}
    short = {k: (v.get('short') or v.get('name') or k) for k, v in (doc.get('teams') or {}).items() if isinstance(v, dict)}
    votes = {s['id']: s for s in stack.signals('nhl', lambda t: short.get(t, t)).values()}
    back = backtest(seasons, votes)
    edge = _read(EDGE, {}) or {}
    rules = rules_of(back)
    games = slate(doc, pool(g for gs in seasons.values() for g in gs.values()), now, votes)
    feed = {'kind': 'nhl', 'label': 'NHL', 'espn': 'hockey/nhl', 'oddsapi': 'icehockey_nhl', 'rules': rules, 'games': games, 'pre': pregame(edge, now)}
    out = {'sport': 'nhl', 'label': 'NHL', 'built': now.isoformat(timespec='minutes'), 'names': NAMES, 'backtest': back,
           'on': [r['key'] for r in rules], 'live': games, 'pre': feed['pre'], 'systems': edge.get('systems') or {}}
    path = os.path.join(ROOT, 'premium', 'second_half', 'nhl.json')
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8') as fh:
        json.dump(out, fh, separators=(',', ':'))
    return feed


if __name__ == '__main__':
    print(json.dumps(build(), indent=1)[:4000])
