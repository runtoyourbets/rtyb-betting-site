"""Line Moves tracker (Chris, Dec 28-29: "are we tracking these... something we can use with all of our picks?"): admin
only, never the public site.

Every move that clears the site's bar (linecheck.qualifies) in every finished game, last season and this one:
  - records: per sport, segment and market, following the move (the side the line moved toward) and fading it, at the
    closing line and the best closing price, 1 unit each, day by day;
  - the four (SIGNALS): the moves that made money in both seasons when they were picked on Dec 28, from about 190 cuts,
    so some of it is luck. `new` counts only games from SINCE on, the ones nobody had seen when they were picked;
  - today's games (football: this week's) where one of the four is on right now;
  - every move (Chris, Dec 30: "I'd like to see all the line moves... some of them will go into the top 4 and some won't"):
    `all`, one row per sport, segment and market (totals also Up only / Down only), the way that made money (follow or fade),
    each season, since SINCE, and the games on the board now for the ones up in both seasons;
  - our picks: with the move, against it, no move, and the ones that fit or go against one of the four.

Written to premium/second_half/linemoves.json (the private repo; admin's Line Moves tab reads it through the Worker's
/second/get, sport "linemoves", so the Worker needs no change). Nothing here changes a pick.
"""
import glob
import json
import os
import sys
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import line_moves as L  # noqa: E402
import linecheck  # noqa: E402
import sports  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ET = ZoneInfo('America/New_York')
OUT = os.path.join(ROOT, 'premium', 'second_half', 'linemoves.json')
SINCE = '2026-12-29'
# key, sport, segment, market, follow (1) or fade (-1), only moves this way (1 up / home, -1 down / away, None both), the name
SIGNALS = [
    ('nba1q', 'nba', '1q', 'ats', 1, None, 'NBA 1st Quarter spread', 'Follow the move'),
    ('nbaunder', 'nba', 'game', 'total', 1, -1, 'NBA game total, moving down', 'Follow it: bet the Under'),
    ('nfl1h', 'nfl', '1h', 'total', -1, None, 'NFL 1st Half total', 'Fade the move'),
    ('nhl1p', 'nhl', '1p', 'total', 1, None, 'NHL 1st Period total', 'Follow the move'),
]
CALENDAR = {'mlb', 'wnba', 'ncaabase'}   # a season inside one calendar year
MARKETS = ('ats', 'total', 'ml')
WEEKLY = {'nfl', 'ncaaf'}
MIN_SEASON = 30   # a move needs this many decided games in each season to be ranked
TOP = 4


def season(key, d):
    y, m = int(d[:4]), int(d[5:7])
    if key in CALENDAR:
        return str(y)
    y = y if m >= 8 else y - 1
    return f'{y}-{str(y + 1)[2:]}'


def win(p):
    p = p if isinstance(p, (int, float)) and p else -110
    return p / 100 if p > 0 else 100 / -p


def unit(r, p):
    return 0.0 if r == 'P' else win(p) if r == 'W' else -1.0


def flip(r):
    return {'W': 'L', 'L': 'W'}.get(r, r)


def price(best, m, up):
    """The best price now on the side the move went toward (up: home / Over)."""
    b = best.get(m) or {}
    return linecheck._price(b.get('over' if up else 'under') if m == 'total' else b.get('home' if up else 'away') or {})


def moves(key, g):
    """[(seg, market, move, best row)] for one odds-file game, only the moves over the bar."""
    out = []
    for seg, ms in linecheck.game_moves(g, key, {}).items():
        for m in MARKETS:
            x = ms.get(m)
            if x and x.get('d') and not (m == 'ml' and key in L.NO_ML):
                out.append((seg, m, x, linecheck._merge(g, 'best', seg)))
    return out


def signal_of(key, seg, m, d):
    """(signal, the side to bet as +1 home / Over, -1 away / Under) for a move, or None."""
    for s in SIGNALS:
        if s[1:4] == (key, seg, m) and s[5] in (None, d):
            return s, d * s[4]
    return None


def bet_words(g, m, side, x, names):
    if m == 'total':
        return f"{'Over' if side > 0 else 'Under'} {x['n'][0]:g}"
    t = names.get(g['home' if side > 0 else 'away'], g['home' if side > 0 else 'away'].upper())
    if m == 'ml':
        return f'{t} ML'
    line = x['n'][0] * side
    return f"{t} {'PK' if not line else format(line, '+g')}"


def add(t, r, uf, ua):
    t[{'W': 0, 'L': 1, 'P': 2}[r]] += 1
    t[3] = round(t[3] + uf, 2)
    t[4] = round(t[4] + ua, 2)


def names_of(slug):
    try:
        with open(os.path.join(ROOT, slug, 'data.json' if slug != 'nhl' else 'sport.json'), encoding='utf-8') as f:
            return {k: (v.get('short') or v.get('name') or k) for k, v in (json.load(f).get('teams') or {}).items() if isinstance(v, dict)}
    except (OSError, ValueError, AttributeError):
        return {}


def side_of(sel):
    return 1 if sel in ('home', 'over', 'hi') else -1 if sel in ('away', 'under', 'lo') else 0


def ranked(tally, now_rows, newest):
    """Every move with games in it, best first: the ones up in both seasons, then the rest by units. `newest`: {sport: its
    newest season}. Only the best row of a market takes a top-4 place (a total and its Down only are one move)."""
    out = []
    for (key, seg, m, way), t in tally.items():
        ss = sorted(t['s'], reverse=True)[:2]
        this, last = t['s'][ss[0]], (t['s'][ss[1]] if len(ss) > 1 else None)
        if ss[0] != newest.get(key):
            continue
        tot = [this[3] + (last[3] if last else 0), this[4] + (last[4] if last else 0)]
        follow = tot[0] >= tot[1]
        i = 3 if follow else 4
        enough = last is not None and min(this[0] + this[1], last[0] + last[1]) >= MIN_SEASON
        out.append({'sport': key, 'seg': seg, 'm': m, 'dir': way, 'do': 'follow' if follow else 'fade', 'labels': ss,
                    'this': this, 'last': last, 'new': t['new'], 'u': round(tot[0] if follow else tot[1], 2),
                    'both': bool(enough and this[i] > 0 and last[i] > 0), 'few': not enough,
                    'watch': any(x[1:4] == (key, seg, m) and {None: '', 1: 'up', -1: 'down'}[x[5]] == way for x in SIGNALS)})
    out.sort(key=lambda r: (not r['both'], r['few'], -r['u']))
    seen, n = set(), 0
    for r in out:
        k = (r['sport'], r['seg'], r['m'])
        if r['both'] and k not in seen and n < TOP:
            n += 1
            r['top'] = n
        seen.add(k)
        if r['both']:
            side = 1 if r['do'] == 'follow' else -1
            r['now'] = [row(side) for d, row in now_rows.get(k, []) if r['dir'] in ('', 'up' if d > 0 else 'down')]
    return out


GROUPS = ('with', 'none', 'against', 'fits', 'opposite')
SHOW = 150   # graded games kept in each group's list


def picks_block(index, log, names_for=None, since=None):
    """Our picks by what the line did from the open to the start, and against the first four. For each group: `split` (our
    pick at the posted line), `at` (`now` / `fade`: our pick, and the other side, at the closing number and best price: what's
    on the board right before the start), and the games (Chris, Dec 30: "I want to see that 7 and 2... then it just says 5
    pending"): `open` still to finish (from `since` on), `rows` graded, newest first. A row's g lists its groups."""
    split = {k: [0, 0, 0, 0.0] for k in GROUPS}
    at = {k: {'now': [0, 0, 0, 0.0], 'fade': [0, 0, 0, 0.0]} for k in GROUPS}
    sport_rows, rows, pending = {}, [], []

    def count(t, res, u):
        t[{'W': 0, 'L': 1, 'P': 2}[res]] += 1
        t[3] = round(t[3] + u, 2)

    for p in log:
        m = {'spread': 'ats'}.get(p.get('mkt'), p.get('mkt'))
        side = side_of(p.get('sel'))
        if m not in MARKETS or not side:
            continue
        g = index.get((p['sport'], p['date'], str(p.get('away') or '').lower(), str(p.get('home') or '').lower()))
        if not g:
            continue
        x = (linecheck.game_moves(g, p['sport'], {}).get(p['seg']) or {}).get(m) or {}
        d = x.get('d') or 0
        sig = signal_of(p['sport'], p['seg'], m, d) if d else None
        lab = 'none' if not d else 'with' if d == side else 'against'
        four = None if not sig else 'fits' if sig[1] == side else 'opposite'
        groups = [k for k in (lab, four) if k]
        best, nm = linecheck._merge(g, 'best', p['seg']), (names_for(p['sport']) if names_for else {})
        row = {'d': p['date'], 'sp': p['sport'], 'pick': p.get('pick'), 'price': p.get('price'), 'g': groups, 'sg': p['seg'],
               'game': f"{nm.get(g['away'], g['away'].upper())} @ {nm.get(g['home'], g['home'].upper())}", 'st': p.get('start') or g.get('start'), 'o': x.get('o'), 'n': x.get('n'),
               'kind': x.get('kind'), 'tot': int(m == 'total')}
        sides = {'now': side, 'fade': -side} if d else {}
        for k, sd in sides.items():
            row[k] = {'bet': bet_words(g, m, sd, x, nm), 'price': price(best, m, sd > 0)}
        res = p.get('status')
        if res in ('W', 'L', 'P'):
            u = unit(res, p.get('price'))
            row.update(res=res, u=round(u, 2))
            for k in groups:
                count(split[k], res, u)
            r = L.grade(m, x, (g.get('score') or {}).get(p['seg'])) if d else None
            for k, sd in (sides.items() if r else ()):
                rr = r if d == sd else flip(r)
                row[k].update(res=rr, u=round(unit(rr, row[k]['price']), 2))
                for q in groups:
                    count(at[q][k], rr, unit(rr, row[k]['price']))
            if r:
                by = sport_rows.setdefault(p['sport'], {}).setdefault(lab, {'pick': [0, 0, 0, 0.0], 'fade': [0, 0, 0, 0.0]})
                count(by['pick'], res, u)
                count(by['fade'], row['fade']['res'], unit(row['fade']['res'], row['fade']['price']))
            rows.append(row)
        elif res in ('pending', None) and p['date'] >= (since or ''):
            pending.append(row)
    rows.sort(key=lambda r: (r['d'], r['st'] or ''), reverse=True)
    seen, keep = {}, []
    for r in rows:
        if any(seen.get(k, 0) < SHOW for k in r['g']):
            keep.append(r)
        for k in r['g']:
            seen[k] = seen.get(k, 0) + 1
    return {'split': split, 'at': at, 'sports': sport_rows, 'rows': keep, 'open': sorted(pending, key=lambda r: r['st'] or '')}


def build(now=None, write=True):
    now = now or datetime.now(timezone.utc)
    today = now.astimezone(ET).date()
    out = {'built': now.strftime('%Y-%m-%dT%H:%M:%SZ'), 'since': SINCE, 'sports': {}, 'signals': []}
    sig = {s[0]: {'key': s[0], 'sport': s[1], 'name': s[6], 'rule': s[7], 'seasons': {}, 'new': [0, 0, 0, 0.0], 'log': [], 'now': []} for s in SIGNALS}
    import picks_v2
    log = (picks_v2.read_json(picks_v2.log_path(), {}) or {}).get('picks') or {}
    log = list(log.values()) if isinstance(log, dict) else log
    tally, ahead_rows, newest, name_cache = {}, {}, {}, {}

    def names_for(key):
        if key not in name_cache:
            name_cache[key] = names_of(next(x['slug'] for x in sports.SPORTS if x['key'] == key))
        return name_cache[key]
    ours = {(p['sport'], p['date']) for p in log}   # only these days' games stay in memory
    index = {}
    for sp in sports.SPORTS:
        key, slug = sp['key'], sp['slug']
        recs, days, names = {}, {}, None
        for f in sorted(glob.glob(os.path.join(ROOT, slug, 'odds', '20*.json'))):
            d = os.path.basename(f)[:10]
            try:
                with open(f, encoding='utf-8') as fh:
                    games = json.load(fh).get('games') or []
            except (OSError, ValueError):
                continue
            s = season(key, d)
            for g in games:
                if not g.get('away') or not g.get('home'):
                    continue
                if (key, d) in ours:
                    index[(key, d, g['away'].lower(), g['home'].lower())] = g
                if key in L.NEED_BOOKS and (L._books(g) or 0) < L.NEED_BOOKS[key]:
                    continue
                final = g.get('state') == 'final'
                ahead = g.get('state') not in ('final', 'live') and (g.get('start') or '') > out['built'] and d <= (today + timedelta(days=6 if key in WEEKLY else 0)).isoformat()
                if not final and not ahead:
                    continue
                for seg, m, x, best in moves(key, g):
                    hit = signal_of(key, seg, m, x['d'])
                    r = None
                    if final:
                        r = L.grade(m, x, (g.get('score') or {}).get(seg))
                        if r is None:
                            continue
                        uf, ua = unit(r, price(best, m, x['d'] > 0)), unit(flip(r), price(best, m, x['d'] < 0))
                        add(recs.setdefault(s, {}).setdefault(f'{seg}|{m}', [0, 0, 0, 0.0, 0.0]), r, uf, ua)
                        add(days.setdefault(d, {}).setdefault(f'{seg}|{m}', [0, 0, 0, 0.0, 0.0]), r, uf, ua)
                        newest[key] = max(newest.get(key, ''), s)
                        for way in ('',) + ((('up' if x['d'] > 0 else 'down'),) if m == 'total' else ()):
                            t = tally.setdefault((key, seg, m, way), {'s': {}, 'new': [0, 0, 0, 0.0, 0.0]})
                            add(t['s'].setdefault(s, [0, 0, 0, 0.0, 0.0]), r, uf, ua)
                            if d >= SINCE:
                                add(t['new'], r, uf, ua)
                    else:
                        def mk(way, d=d, g=g, seg=seg, m=m, x=x, best=best, key=key):
                            nm, side = names_for(key), way * (1 if x['d'] > 0 else -1)
                            return {'d': d, 'st': g.get('start'), 'game': f"{nm.get(g['away'], g['away'].upper())} @ {nm.get(g['home'], g['home'].upper())}",
                                    'bet': bet_words(g, m, side, x, nm), 'price': price(best, m, side > 0), 'o': x['o'], 'n': x['n'],
                                    'kind': x['kind'], 'tot': int(m == 'total'), 'seg': seg, 'sp': key}
                        ahead_rows.setdefault((key, seg, m), []).append((x['d'], mk))
                    if not hit:
                        continue
                    if names is None:
                        names = names_of(slug)
                    (k, side), t = (hit[0][0], hit[1]), sig[hit[0][0]]
                    pr = price(best, m, side > 0)
                    row = {'d': d, 'st': g.get('start'), 'game': f"{names.get(g['away'], g['away'].upper())} @ {names.get(g['home'], g['home'].upper())}",
                           'bet': bet_words(g, m, side, x, names), 'price': pr, 'o': x['o'], 'n': x['n'], 'kind': x['kind'], 'tot': int(m == 'total'), 'seg': seg}
                    if not final:
                        t['now'].append(row)
                        continue
                    res = r if hit[0][4] > 0 else flip(r)
                    u = unit(res, pr)
                    for tal in [t['seasons'].setdefault(s, [0, 0, 0, 0.0])] + ([t['new']] if d >= SINCE else []):
                        tal[{'W': 0, 'L': 1, 'P': 2}[res]] += 1
                        tal[3] = round(tal[3] + u, 2)
                    t['log'].append(dict(row, res=res, u=round(u, 2)))
        if recs:
            last = sorted(days)[-45:]
            out['sports'][key] = {'label': sp.get('label') or key.upper(), 'seasons': recs, 'days': {d: days[d] for d in last}}
    cur = {k: season(sig[k]['sport'], today.isoformat()) for k in sig}
    for k, t in sig.items():
        t['log'] = [r for r in sorted(t['log'], key=lambda r: (r['d'], r['st'] or ''), reverse=True) if season(t['sport'], r['d']) == cur[k]][:80]
        t['now'].sort(key=lambda r: r['st'] or '')
        out['signals'].append(t)
    out['all'] = ranked(tally, ahead_rows, newest)
    out['picks'] = picks_block(index, log, names_for, (today - timedelta(days=1)).isoformat())
    out['picks']['from'] = min((p['date'] for p in log if p.get('date')), default=None)
    if write:
        os.makedirs(os.path.dirname(OUT), exist_ok=True)
        with open(OUT, 'w', encoding='utf-8') as f:
            json.dump(out, f, separators=(',', ':'))
    return {'sports': len(out['sports']), 'now': sum(len(t['now']) for t in out['signals'])} if write else out


if __name__ == '__main__':
    print(build())
