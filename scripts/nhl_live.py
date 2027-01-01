"""Live Betting, hockey (Chris, Jan 1: "I want to get all NHL angles up... I want full unit plays... all the alerts in
there for hockey too"; admin and Telegram only, never the public site).

Two live bets at the 2nd intermission, tested at the prices books really had inside the break (nhl_breaks.py), on the
consensus line (the number most books share, 2+ books, their median price), both seasons:
  lead1 - one team leads by one: the live game Under, when its price is no worse than our fair price. Fair = how often
          games with the same pregame total (within half a goal) and a one-goal lead stayed under, past seasons only.
  lead2 - one team leads by exactly two: the live game Over (the empty net), at 2.5 more goals.
Each has to be up in every season tested with 40+ bets, recounted every build, or it turns itself off.
Plus the RTYB Edge's pregame spots (nhl_edge_today), sent once each.

Tested Jan 1 and left out (about 215 cuts looked at): "2+ points better than fair" after the 2nd made money only at the
single best price (187-149, -1.2u at the shared line); the moneyline after the 1st lost at the shared line; 0-0 after
the 1st, live Under 4.5: 48-29 this season, but results went 112-120 last season; 5+ goals in the 1st: no steady side.

build() -> premium/second_half/nhl.json and the 'nhl' entry of halftime_feed.json (the Worker's nhlScan).
"""
import json
import os
import statistics
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ET = ZoneInfo('America/New_York')
BREAKS = os.path.join(ROOT, 'data_feed', 'oddsapi', 'nhl_breaks')
EDGE = os.path.join(ROOT, 'premium', 'edge', 'nhl.json')
RULE_MIN = 40
MORE = (1.5, 2.5, 3.5)     # goals still allowed by the live line
POOL = 100                 # past games a fair price needs
NAMES = {'lead1': 'One-goal lead after the 2nd: live Under', 'lead2': 'Two-goal lead after the 2nd: live Over'}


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


def call(lead, more, c, fair):
    """('lead1' | 'lead2', side) or None."""
    if lead == 1 and fair is not None and prob(c['under']) <= fair:
        return 'lead1', 'under'
    if lead == 2 and more == 2.5:
        return 'lead2', 'over'
    return None


def backtest(seasons):
    """{rule: {season: [w, l, units]}}, each season's fair prices from the seasons before it only."""
    out = {k: {} for k in NAMES}
    for f in sorted(os.listdir(BREAKS)) if os.path.isdir(BREAKS) else []:
        if not f[:4].isdigit():
            continue
        year = int(f[:4]) - 1
        past = pool(g for y, gs in seasons.items() if y < year for g in gs.values())
        for gid, b in ((_read(os.path.join(BREAKS, f), {}) or {}).get('games') or {}).items():
            g = (seasons.get(year) or {}).get(gid)
            total = pregame_total(g) if g else None
            if total is None:
                continue
            fresh = {k: v for k, v in ((b.get('b2') or {}).get('totals') or {}).items() if (v.get('at') or '') >= b['ends'][1]}
            c = consensus(fresh)
            if not c:
                continue
            goals, lead = break_state(g)
            hit = call(lead, c['line'] - goals, c, fair_under(past, total, c['line'] - goals) if lead == 1 else None)
            if hit:
                won = (g['as'] + g['hs'] > c['line']) == (hit[1] == 'over')
                t = out[hit[0]].setdefault(f'{year}-{(year + 1) % 100:02d}', [0, 0, 0.0])
                t[0 if won else 1] += 1
                t[2] = round(t[2] + (pay(c[hit[1]]) if won else -1), 4)
    return out


def rules_of(back):
    out = []
    for k, per in back.items():
        ps = list(per.values())
        w, l, u = sum(p[0] for p in ps), sum(p[1] for p in ps), round(sum(p[2] for p in ps), 1)
        if len(ps) > 1 and all(p[2] > 0 for p in ps) and w + l >= RULE_MIN:
            out.append({'kind': 'nhl', 'key': k, 'market': 'under' if k == 'lead1' else 'over', 'name': NAMES[k], 'rec': [w, l, u]})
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


def slate(doc, rows, now):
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
                        'hfull': name(g['home']), 'afull': name(g['away']), 'total': total, 'fair': fair})
    return out


def build(now=None):
    """The feed entry for the Worker; also writes premium/second_half/nhl.json for the admin."""
    now = now or datetime.now(timezone.utc)
    seasons = defaultdict(dict)
    for f in ('history-2025.json', 'history-games.json', 'sport.json'):
        for k, g in finals(os.path.join(ROOT, 'nhl', f)).items():
            seasons[int(k[:4])][k] = g
    back = backtest(seasons)
    doc = _read(os.path.join(ROOT, 'nhl', 'sport.json'), {}) or {}
    edge = _read(EDGE, {}) or {}
    rules = rules_of(back)
    games = slate(doc, pool(g for gs in seasons.values() for g in gs.values()), now)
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
