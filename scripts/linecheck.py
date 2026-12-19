"""
Line Check (Chris, Dec 9): did tonight's line move the same way as the card's
bet (Agree) or the other way (Disagree)? No real move, no badge (Chris, Dec 9).

Every refresh writes {slug}/linecheck.json: for each game from yesterday to a
week ahead, each segment and market, the opening line (the odds files' `open`),
the line now (`best`) and the move. The badge itself is drawn in the browser
(scripts/linecheck_client.js, part of assets/access.js) for any element with
data-lc="slug|gameId|seg|market|pick" (front.lc_attr builds it).

A move (the same rules as the line-move study, data_feed/linecheck_records.json):
  spread, total, team total: the line moved half a point or more; on the same
      number, the no-vig price moved 2% or more
  moneyline: the no-vig win chance moved 2% or more
Direction: +1 = toward the home team (spread, moneyline) or up / to the Over
(total, team total); -1 the other way; 0 no move (no badge).
"""
import json
import os
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import sports

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RECORDS = os.path.join(ROOT, 'data_feed', 'linecheck_records.json')
ET = ZoneInfo('America/New_York')
MARKETS = ('ats', 'ml', 'total', 'tt')
LINE_STEP, PRICE_STEP = 0.5, 0.02
BACK, AHEAD = 1, 8   # days around today (ET)


def _imp(p):
    if not isinstance(p, (int, float)) or p == 0:
        return None
    return 100 / (p + 100) if p > 0 else -p / (-p + 100)


def novig(a, b):
    """a's no-vig chance from the two prices, or None."""
    x, y = _imp(a), _imp(b)
    return None if x is None or y is None else x / (x + y)


def _price(x):
    """A price stored as a number or {"price": n}."""
    return x.get('price') if isinstance(x, dict) else x


def _merge(og, which, seg):
    """{market: row} for a segment: the full game's own block plus any game
    markets kept at the top (NHL's team totals)."""
    top = ((og.get(which) or {}).get(seg)) or {}
    if seg != 'game':
        return dict(top)
    full = (((og.get('full') or {}).get(which) or {}).get('game')) or {}
    out = dict(full)
    out.update({k: v for k, v in top.items() if k not in out})
    return out


def _bucket(size, price=False, ml=False):
    """The records' size label (data_feed/linecheck_records.json)."""
    if ml:
        return '2-4%' if size < 0.04 else '4%+'
    if price:
        return 'price ' + ('2-4%' if size < 0.04 else '4%+')
    return '0.5-1' if size <= 1 else '1.5+'


def line_move(m, o, n, fixed=False):
    """One market's move from its open row o to its row now n (a team total:
    one team's row). None when either side is missing. fixed: the spread is
    always 1.5 (Puck Line, Run Line): a -1.5 / +1.5 flip is the books' best
    price switching sides, not a move."""
    if m == 'ml':
        po, pn = novig(_price(o.get('home')), _price(o.get('away'))), novig(_price(n.get('home')), _price(n.get('away')))
        if po is None or pn is None:
            return None
        mv = pn - po
        d = 1 if mv >= PRICE_STEP else -1 if mv <= -PRICE_STEP else 0
        return {'o': [_price(o.get('away')), _price(o.get('home'))], 'n': [_price(n.get('away')), _price(n.get('home'))],
                'd': d, 'pct': round(abs(mv) * 100), 'kind': 'price', 'b': _bucket(abs(mv), ml=True) if d else None}
    if m == 'ats':
        oh, nh = o.get('home') or {}, n.get('home') or {}
        ol, nl = oh.get('line'), nh.get('line')
        if ol is None or nl is None:
            return None
        out = {'o': [ol, _price(oh)], 'n': [nl, _price(nh)]}
        mv = nl - ol   # the home line going down = the home team more favored
        if fixed and ol != nl:
            return dict(out, d=0)
        if abs(mv) >= LINE_STEP:
            return dict(out, d=1 if mv < 0 else -1, pts=abs(mv), kind='line', b=_bucket(abs(mv)))
        po = novig(_price(oh), _price(o.get('away') or {}))
        pn = novig(_price(nh), _price(n.get('away') or {}))
        if ol == nl and po is not None and pn is not None and abs(pn - po) >= PRICE_STEP:
            return dict(out, d=1 if pn > po else -1, pct=round(abs(pn - po) * 100), kind='price', b=_bucket(abs(pn - po), price=True))
        return dict(out, d=0)
    # total, team total: up = +1
    ol, nl = o.get('line'), n.get('line')
    if ol is None or nl is None:
        return None
    out = {'o': [ol, _price(o.get('over')), _price(o.get('under'))], 'n': [nl, _price(n.get('over')), _price(n.get('under'))]}
    mv = nl - ol
    if abs(mv) >= LINE_STEP:
        return dict(out, d=1 if mv > 0 else -1, pts=abs(mv), kind='line', b=_bucket(abs(mv)))
    po, pn = novig(_price(o.get('over')), _price(o.get('under'))), novig(_price(n.get('over')), _price(n.get('under')))
    if ol == nl and po is not None and pn is not None and abs(pn - po) >= PRICE_STEP:
        lab = _bucket(abs(pn - po), price=True) + (' to Over' if pn > po else ' to Under')
        return dict(out, d=1 if pn > po else -1, pct=round(abs(pn - po) * 100), kind='price', b=lab)
    return dict(out, d=0)


# What counts as a move (Chris, Dec 19): the bar shrinks with the share of the game a segment covers; where a sport's
# lines barely move in points (hockey, baseball) the price is what counts. Moneylines and same-number price moves: 4%+
# in no-vig win chance, but 2% on hockey's 1st period total and team total (its lines hardly move; Dec 19 records).
LINE_BAR = {
    'basket': {'game': 1.5, '1h': 1.0, '2h': 1.0, '1q': 0.5},
    'football': {'game': 1.5, '1h': 1.0, '2h': 1.0, '1q': 0.5},
    'nhl': {'game': 0.5, '1p': 0.5},
    'baseball': {'game': 0.5, 'f5': 0.5, '1i': 0.5},
}
KIND = {'nba': 'basket', 'wnba': 'basket', 'ncaab': 'basket', 'nfl': 'football', 'ncaaf': 'football', 'nhl': 'nhl',
        'mlb': 'baseball', 'ncaabase': 'baseball'}
KEY_NUMBERS = {'game': (3, 7), '1h': (3,)}   # football spreads: any move across these counts


def price_bar(key, seg, m):
    return 0.02 if key == 'nhl' and seg == '1p' and m in ('total', 'tt') else 0.04


def qualifies(key, seg, m, x):
    """True when a move clears the bar for its sport, segment and market (Chris, Dec 19)."""
    if not x or not x.get('d'):
        return False
    if x.get('kind') == 'price' or m == 'ml':
        return (x.get('pct') or 0) >= round(price_bar(key, seg, m) * 100)
    kind = KIND.get(key, 'basket')
    bar = (LINE_BAR.get(kind) or {}).get(seg, 1.0)
    if m == 'tt':
        bar = max(0.5, bar / 2)   # a team total is about half a game total
    pts = x.get('pts') or 0
    if pts >= bar:
        return True
    if kind == 'football' and m == 'ats':
        lo, hi = sorted((abs(x['o'][0]), abs(x['n'][0])))
        return any(lo <= k <= hi and lo != hi for k in KEY_NUMBERS.get(seg, ()))
    return False


def records():
    try:
        with open(RECORDS, encoding='utf-8') as f:
            return json.load(f).get('records') or {}
    except (OSError, ValueError):
        return {}


def _rec(recs, key, seg, m, b):
    if not b:
        return None
    if m == 'tt' and seg == '1q' and b == '1.5+':
        return None   # a 1st Quarter team total "moving" 1.5+ is an alternate line, not a move
    r = (((recs.get(key) or {}).get(seg) or {}).get(m) or {}).get(b)
    return [r['w'], r['l'], r['p'], r['u']] if r else None


def game_moves(og, key, recs):
    fixed = sports.FAMILY.get(key) == 'period'
    """{seg: {market: move}} for one odds-file game."""
    out = {}
    segs = [s for s in (og.get('open') or {}) if s != 'game'] + ['game']
    for seg in segs:
        op, nw = _merge(og, 'open', seg), _merge(og, 'best', seg)
        row = {}
        for m in MARKETS:
            o, n = op.get(m), nw.get(m)
            if not isinstance(o, dict) or not isinstance(n, dict):
                continue
            if m == 'tt':
                sides = {}
                for side in ('away', 'home'):
                    if isinstance(o.get(side), dict) and isinstance(n.get(side), dict):
                        x = line_move('total', o[side], n[side])
                        if x:
                            if x.get('d') and not qualifies(key, seg, 'tt', x):
                                x['d'] = 0
                            x['r'] = _rec(recs, key, seg, 'tt', x.get('b')) if x.get('d') else None
                            sides[side] = x
                if sides:
                    row['tt'] = sides
                continue
            x = line_move(m, o, n, fixed=fixed)
            if x:
                if x.get('d') and not qualifies(key, seg, m, x):
                    x['d'] = 0   # under the bar (Chris, Dec 19): no move, no badge
                x['r'] = _rec(recs, key, seg, m, x.get('b')) if x.get('d') else None
                row[m] = x
        if row:
            out[seg] = row
    return out


def _read(path):
    try:
        with open(path, encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def sport_file(sp, now_utc, recs, root=ROOT):
    """{slug}/linecheck.json's content for one sport, or None (no data)."""
    base = os.path.join(root, sp['slug'])
    doc = _read(os.path.join(base, 'sport.json' if sp['key'] == 'nhl' else 'data.json'))   # front.Sport's file
    if not doc:
        return None
    today = now_utc.astimezone(ET).date()
    days = [(today + timedelta(days=i)).isoformat() for i in range(-BACK, AHEAD + 1)]
    codes = dict(doc.get('otherCodes') or {})
    for slug, t in (doc.get('teams') or {}).items():
        if isinstance(t, dict) and t.get('code'):
            codes[slug] = t['code']
    games = {}
    for d in days:
        day_games = (doc.get('games') or {}).get(d) or []
        if not day_games:
            continue
        odds = _read(os.path.join(base, 'odds', f'{d}.json')) or {}
        by_pair = {(x.get('away'), x.get('home')): x for x in odds.get('games') or []}
        for g in day_games:
            og = by_pair.get((g.get('away'), g.get('home')))
            if not og:
                continue
            mv = game_moves(og, sp['key'], recs)
            if mv:
                games[str(g['id'])] = {'a': codes.get(g['away']) or g['away'].upper()[:4], 'h': codes.get(g['home']) or g['home'].upper()[:4],
                                       'as': g['away'], 'hs': g['home'], 'st': g.get('start'), 'day': d, 'nb': g.get('nb'),
                                       'm': mv}   # as / hs / st / day / nb: Top Moves (Chris, Dec 10; sport.js topMoves)
    # Top Moves (Chris, Dec 10; scripts/topmoves_client.js) draws logos on Home and the hubs
    # without the sport's data file: each team's logo kind (svg: NHL; d: light + dark png;
    # l: one png; none: a badge in its color)
    teams, other = doc.get('teams') or {}, doc.get('otherLogos') or {}
    logos, names = {}, {}
    for g in games.values():
        for slug in (g['as'], g['hs']):
            t = teams.get(slug) or {}
            kind = 'svg' if t.get('svg') else (t.get('logo') or other.get(slug) or '')
            logos[slug] = [kind, t.get('color') or '']
            nick = nickname(t)
            if nick:
                names[slug] = nick   # every team's nickname, college too (Top Moves; Chris, Dec 10)
    return {'generated': now_utc.strftime('%Y-%m-%dT%H:%MZ'), 'sport': sp['key'], 'slug': sp['slug'], 'games': games, 'logos': logos,
            'names': names}


def nickname(t):
    """A team's nickname: pro teams' short name (Bruins); college: the full name less the school
    (Idaho State Bengals -> Bengals). None when there's nothing to go on."""
    name, short = (t.get('name') or '').strip(), (t.get('short') or '').strip()
    if short and name.startswith(short) and len(name) > len(short):
        return name[len(short):].strip()
    return short or None


def write_all(now_utc=None, root=ROOT):
    """Every sport's linecheck.json (hidden sports too, so they're ready). Returns {key: games}."""
    now_utc = now_utc or datetime.now(timezone.utc)
    recs, out = records(), {}
    for sp in sports.SPORTS:
        data = sport_file(sp, now_utc, recs, root)
        if data is None:
            continue
        with open(os.path.join(root, sp['slug'], 'linecheck.json'), 'w', encoding='utf-8', newline='\n') as f:
            json.dump(data, f, separators=(',', ':'))
        out[sp['key']] = len(data['games'])
    return out


if __name__ == '__main__':
    print(write_all())
