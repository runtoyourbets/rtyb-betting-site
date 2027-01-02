"""Quarterly Reports (Chris, Jan 2: "who we expect regression from, who we expect to bounce back... incorporate it across the board and
every day... hey, be careful here, this is due to turn the other way"; admin only, private repo second_half/quarters.json, the Worker's
/second/get, sport "quarters").

Every team's record in every market against what the prices said it should be. Running hot: FAR points or more over the price all season,
in both halves of its games. Running cold (moneyline, spread): the same the other way, due to bounce back. A cold Over is a hot Under.
Today's games with one of those teams go on the Careful list, and our picks and Best Bets that lean on one are named.

Tested Jan 2 (test(), data_feed/backtest/quarters.json; up to three seasons a sport): a record that far over its price is nearly all gone
by the next game (`carry`: the share that stays, mostly 0 to 20%). 23,321 next games on the hot side: 11,868-11,453 (51%), -576u; taking the
other side every time lost too (-1,064u). So the record is a warning, never a bet by itself. `held`: the few markets where betting the turn
(or staying with it) was up in every season on 60+ games; about 230 were looked at, so some of it is luck. Best: NHL puck line, teams that
keep losing it (84-53, +32.2u); NBA 1st half Over, teams that keep going Under (54-35, +15.4u).
Our own picks are not blocked by it: to Jan 1 the ones leaning on a hot record went 237-193 (+9.6u), the rest 415-393 (-44.9u).
"""
import json
import os
from collections import defaultdict
from datetime import date as Date, datetime, timezone

import coffee as C

OUT_FILE = os.path.join(C.PREM, 'second_half', 'quarters.json')
TEST_FILE = os.path.join(C.ROOT, 'data_feed', 'backtest', 'quarters.json')
FAR, EACH = 0.12, 0.05      # this far over the price for the season, and at least this far in each half of its games
SINCE = '2027-01-02'        # the fair test: what happened after we started saying it
SEGS = {'nhl': ('1p', 'game'), 'nba': ('1q', '1h', 'game'), 'wnba': ('1q', '1h', 'game'), 'ncaab': ('1h', 'game'), 'nfl': ('1q', '1h', 'game'),
        'ncaaf': ('1q', '1h', 'game'), 'mlb': ('1i', 'f5', 'game')}
LENGTH = {'nhl': 84, 'nba': 82, 'wnba': 50, 'ncaab': 31, 'nfl': 17, 'ncaaf': 12, 'mlb': 162}
NEED = {'nhl': 20, 'nba': 20, 'wnba': 12, 'ncaab': 10, 'nfl': 8, 'ncaaf': 8, 'mlb': 40}   # games before a team can be on a list
PAST = {'nhl': ('history-2025.json', 'history-games.json'), 'mlb': ('history-2024.json', 'history.json'), 'wnba': ('history.json',)}
NO_ML = ('ncaab', 'ncaaf')  # college moneylines aren't part of the site's numbers
SEG = C.SEG


def slug(key):
    return next(s['slug'] for s in C.sports.SPORTS if s['key'] == key)


def chance(p):
    return 100 / (p + 100) if p > 0 else -p / (100 - p)


def bets(g, seg, i, key=None, live=False):
    """{market: (won, its price, the other side's price, line)} for the team in spot i (0 away, 1 home); won None before the game."""
    o, r = C.lines(g, seg), C.result(g, seg)
    sc = r.get('sc') or ((g['als'][0], g['hls'][0]) if seg == '1p' and g.get('als') else (g['as'], g['hs']) if seg == 'game' and g.get('as') is not None else None)
    if not sc and not live:
        return {}
    s, q, out = ('away', 'home')[i], ('home', 'away')[i], {}
    f, a = (sc[i], sc[1 - i]) if sc else (0, 0)

    def put(m, v, p1, p2, line=None):
        if p1 and p2 and (v or live):
            out[m] = (None if live else v > 0, p1, p2, line)
    if key not in NO_ML:
        put('ml', f - a, (o.get('ml') or {}).get(s), (o.get('ml') or {}).get(q))
    at = o.get('ats') or {}
    h, k = at.get(s) or {}, at.get(q) or {}
    if h.get('line') is not None and seg != '1p':
        put('ats', f - a + h['line'], h.get('price'), k.get('price'), h['line'])
    t = o.get('total') or {}
    if t.get('line') is not None:
        put('over', f + a - t['line'], t.get('over'), t.get('under'), t['line'])
    tt = (o.get('tt') or {}).get(s) or {}
    if tt.get('line') is not None:
        put('tt', f - tt['line'], tt.get('over'), tt.get('under'), tt['line'])
    b = o.get('btts') or {}
    put('btts', 1 if sc and min(sc) > 0 else -1, b.get('yes'), b.get('no'))
    return out


def far(past, need):
    """How far a record is over (+) or under (-) its prices, when it's far enough in both halves of the games; else None."""
    n = len(past)
    if n < need:
        return None
    d = [x - e for x, e in past]
    a, b, z = sum(d[:n // 2]) / (n // 2), sum(d[n // 2:]) / (n - n // 2), sum(d) / n
    return z if abs(z) >= FAR and min(a * (1 if z > 0 else -1), b * (1 if z > 0 else -1)) >= EACH else None


def walk(key, games):
    """Every finished game with what each team's record was before it: [(game, seg, market, team, past, (won, price, other, line))]; the
    records after the last one."""
    past, out = defaultdict(list), []
    for g in games:
        if g.get('state') != 'final' or g.get('post'):
            continue
        new = [(seg, m, t, v) for seg in SEGS[key] for i, t in enumerate((g['away'], g['home'])) for m, v in bets(g, seg, i, key).items()]
        for seg, m, t, v in new:
            out.append((g, seg, m, t, past[t, seg, m][:], v))
        for seg, m, t, v in new:
            past[t, seg, m].append((v[0], chance(v[1]) / (chance(v[1]) + chance(v[2]))))
    return out, past


def test(keys=None):
    """The numbers in TEST_FILE: how much of a record carries into the next game, and the next game's record on the hot side and on the
    cold team. Run by hand (about a minute): python3 scripts/quarters.py --test"""
    out = {}
    for key in keys or SEGS:
        S, rec, yr = defaultdict(lambda: [0.0, 0.0]), defaultdict(lambda: [0, 0, 0.0, 0.0]), defaultdict(lambda: defaultdict(lambda: [0.0, 0.0]))
        for f in (*PAST.get(key, ('history-2025.json', 'history.json')), 'sport.json' if key == 'nhl' else 'data.json'):
            d = C.read(os.path.join(C.ROOT, slug(key), f))
            for _g, seg, m, _t, past, (won, p1, p2, _l) in walk(key, C.games_of(d))[0] if d else []:
                if len(past) < NEED[key]:
                    continue
                e = chance(p1) / (chance(p1) + chance(p2))
                z = sum(x - y for x, y in past) / len(past)
                S[seg, m][0] += z * (won - e)
                S[seg, m][1] += z * z
                v = far(past, NEED[key])
                if v is None:
                    continue
                under = v < 0 and m in ('over', 'tt', 'btts')
                x = rec[seg, m, 'hot' if v > 0 else 'under' if under else 'cold']
                win, pr, ot = (not won, p2, p1) if under else (won, p1, p2)
                x[0 if win else 1] += 1
                x[2] += C.pay(pr) if win else -1
                x[3] += C.pay(ot) if not win else -1
                y = yr[seg, m, 'hot' if v > 0 else 'under' if under else 'cold'][f]
                y[0] += C.pay(pr) if win else -1
                y[1] += C.pay(ot) if not win else -1
        held = {}
        for k, y in yr.items():
            if len(y) > 1 and rec[k][0] + rec[k][1] >= 60:
                for i, w in enumerate(('same', 'turn')):
                    if all(v[i] > 0 for v in y.values()) and rec[k][2 + i] >= 5:
                        held['|'.join(k)] = w if k[2] != 'cold' else {'same': 'turn', 'turn': 'same'}[w]
        out[key] = {'held': held, 'carry': {'|'.join(k): round(a / b, 2) for k, (a, b) in S.items() if b}, 'next': {'|'.join(k): [x[0], x[1], round(x[2], 1), round(x[3], 1)] for k, x in rec.items()}}
    with open(TEST_FILE, 'w', encoding='utf-8') as f:
        json.dump(out, f, indent=1, sort_keys=True)
    return out


WORD = {'ml': 'moneyline', 'over': ('Over', 'Under'), 'tt': ('team total Over', 'team total Under'), 'btts': ('both teams to score', 'both teams to score, No')}


def word(key, seg, m, over=True):
    w = WORD.get(m) or ({'nhl': 'puck line', 'mlb': 'run line'}.get(key, 'spread'))
    w = w if isinstance(w, str) else w[0 if over else 1]
    return w if seg == 'game' and m != 'over' else f'{"Game" if seg == "game" else SEG[seg]} {w}'


def at(g, today):
    d = C.day_of(g)
    return C.when(g) if d == today else f'{d:%a} {C.when(g)}'


def rec_of(past, over):
    w = sum(1 for x, _ in past if x)
    return [w, len(past) - w] if over else [len(past) - w, w]


def sport_part(sp, tested):
    """One sport: where the season is, the two lists and today's games."""
    key, T = sp.key, tested.get(sp.key) or {}
    done, past = walk(key, [g for g in sp.games])
    q = LENGTH[key] / 4
    n = sorted(len([1 for g in sp.past[t] if not g.get('post')]) for t in sp.teams if sp.past.get(t))
    mid = n[len(n) // 2] if n else 0
    keep = lambda seg, m: max(0.0, min(0.35, (T.get('carry') or {}).get(f'{seg}|{m}', 0)))
    week = key in ('nfl', 'ncaaf')   # football: this week's games, not just today's
    soon = [g for g in sp.games if 0 <= (C.day_of(g) - sp.day).days <= 6 and ((g.get('odds') or g.get('fo')) and (g.get('nb') or 2) >= 2)] if week else sp.today
    play = {t: g for g in reversed(soon) for t in (g['away'], g['home']) if g.get('state') in ('pre', None)}
    lists, hot = {'cool': [], 'bounce': []}, {}
    for (t, seg, m), rows in past.items():
        v = far(rows, NEED[key])
        if v is None or t not in sp.teams:
            continue
        side2 = m in ('over', 'tt', 'btts')
        over = v > 0 or not side2
        way = 'cool' if v > 0 or side2 else 'bounce'
        d = abs(v) if over and v > 0 or side2 else v
        qs = [rec_of(rows[int(round(i * q)):int(round((i + 1) * q))], over) for i in range(4) if len(rows) > int(round(i * q))]
        e = sum(x for _, x in rows) / len(rows)
        kind = f"{seg}|{m}|{'under' if not over else 'hot' if v > 0 else 'cold'}"
        r = {'t': t, 'team': sp.name(t), 'seg': seg, 'mk': m, 'over': over, 'bet': word(key, seg, m, over), 'rec': rec_of(rows, over), 'qs': qs, 'far': round(100 * abs(v)),
             'fair': round(100 * (e if over else 1 - e)), 'next': (T.get('next') or {}).get(kind), 'held': (T.get('held') or {}).get(kind)}
        r['exp'] = round(100 * ((e if over else 1 - e) + keep(seg, m) * d))
        g = play.get(t)
        b = bets(g, seg, 0 if g['away'] == t else 1, key, live=True).get(m) if g else None
        if b:
            p1, p2 = (b[1], b[2]) if over else (b[2], b[1])
            nv = chance(p1) / (chance(p1) + chance(p2))
            r['now'] = {'id': str(g['id']), 'game': sp.match(g), 'time': at(g, sp.day), 'st': g['start'], 'price': p1, 'line': b[3], 'exp': round(100 * (nv + keep(seg, m) * d)), 'be': round(100 * chance(p1))}
        elif g:
            r['plays'] = at(g, sp.day)
        lists[way].append(r)
        hot[t, seg, m, over] = (way, r)
    for w in lists:
        lists[w].sort(key=lambda r: ('now' not in r, -r['far']))
    # since we started: the next game of everything on the lists
    since = {'cool': [0, 0, 0, 0.0], 'bounce': [0, 0, 0, 0.0]}
    flags = {}
    for g, seg, m, t, rows, (won, p1, p2, _l) in done:
        v = far(rows, NEED[key])
        if v is None or t not in sp.teams:
            continue
        side2 = m in ('over', 'tt', 'btts')
        over = v > 0 or not side2
        way = 'cool' if v > 0 or side2 else 'bounce'
        flags[str(g['id']), seg, m, t, over] = way
        if str(C.day_of(g)) >= SINCE:
            C.add(since[way], 'W' if won == over else 'L', p1 if over else p2)
    return {'sport': key, 'label': sp.label, 'played': mid, 'of': LENGTH[key], 'quarter': min(4, int(mid / q) + 1), 'cool': lists['cool'][:60], 'bounce': lists['bounce'][:40],
            'n': [len(lists['cool']), len(lists['bounce'])], 'since': since}, hot, flags


def board(parts, way):
    """The games to come: one row a team, its furthest-off record first, its other ones under `also`."""
    rows = []
    for s in parts:
        by = {}
        for r in s[way]:
            if r.get('held') == 'same':   # staying with these has paid every season: no warning (the full list still has them)
                continue
            if r.get('now') and r['t'] in by:
                by[r['t']]['also'].append([r['bet'], r['rec']])
            elif r.get('now'):
                by[r['t']] = {'sport': s['sport'], 'also': [], **{k: r[k] for k in ('t', 'team', 'bet', 'rec', 'fair', 'far', 'mk', 'seg', 'over', 'next', 'held', 'now')}}
        rows += list(by.values())[:25]
    return rows


def side_of(g, seg, mkt, sel, ou=None):
    """A pick's (market, [(team, over)]) the way the lists name them."""
    sel = str(sel or '')
    over = (ou or sel) in ('over', 'hi', 'yes')
    if mkt in ('ml', 'ats'):
        return mkt, [(g[sel], True), (g['home' if sel == 'away' else 'away'], None)] if sel in ('away', 'home') else []
    if mkt in ('total', 'btts'):
        return {'total': 'over'}.get(mkt, mkt), [(g['away'], over), (g['home'], over)]
    who = 'away' if mkt in ('att', 'tta', 'tt_away') or sel == 'away' else 'home' if mkt in ('htt', 'tth', 'tt_home') or sel == 'home' else None
    return 'tt', [(g[who], over)] if who else []


def leans(g, seg, mkt, sel, ou, look):
    """[the list rows a pick leans on ('cool': backing a hot side), backs to bounce ('bounce'), or goes against ('against')]."""
    m, ts = side_of(g, seg, mkt, sel, ou)
    out = []
    for t, over in ts:
        if over is None:   # the other team, moneyline or spread: hot there means we're against it
            if look(t, seg, m, True) == 'cool':
                out.append(('against', t))
            continue
        w = look(t, seg, m, over)
        if w:
            out.append((w, t))
        elif m in ('over', 'tt', 'btts') and look(t, seg, m, not over) == 'cool':
            out.append(('against', t))
    return out


def our_bets(sps, hots, flags, today):
    """Today's picks and Best Bets that lean on a hot record, and how those picks have done all season."""
    import picks_v2 as V
    G = {(k, str(g['id'])): g for k, sp in sps.items() for g in sp.games}
    log = C.read(V.log_path()) or {}
    rows = log if isinstance(log, list) else log.get('picks') or []
    rows = list(rows.values()) if isinstance(rows, dict) else rows
    tally, now = {k: [0, 0, 0, 0.0] for k in ('hot', 'against', 'rest')}, []
    for p in rows:
        g = G.get((p.get('sport'), str(p.get('game'))))
        if not g:
            continue
        final = g.get('state') == 'final'
        look = (lambda t, seg, m, o, k=p['sport'], i=str(g['id']): flags[k].get((i, seg, m, t, o))) if final else (lambda t, seg, m, o, k=p['sport']: (hots[k].get((t, seg, m, o)) or (None,))[0])
        w = leans(g, p['seg'], p['mkt'], p['sel'], None, look)
        kind = 'hot' if any(x == 'cool' for x, _ in w) else 'against' if any(x == 'against' for x, _ in w) else 'rest'
        if final:
            r = p.get('status')   # graded at the line we posted
            if r in ('W', 'L', 'P'):
                C.add(tally[kind], r, p.get('price'))
        elif kind == 'hot' and p.get('date') == today:
            t = next(t for x, t in w if x == 'cool')
            m, ts = side_of(g, p['seg'], p['mkt'], p['sel'])
            r = hots[p['sport']][t, p['seg'], m, next(o for u, o in ts if u == t)][1]
            now.append({'what': 'Pick', 'sport': p['sport'], 'game': sps[p['sport']].match(g), 'time': at(g, sps[p['sport']].day), 'st': g['start'], 'bet': p.get('pick'), 'price': p.get('price'), 'why': [r['team'], r['bet'], r['rec'], r['fair']]})
    d = os.path.join(C.ROOT, 'content', 'best-bets')
    for f in sorted(os.listdir(d)):
        if today not in f:
            continue
        a = C.read(os.path.join(d, f)) or {}
        g = G.get((a.get('sport'), str(a.get('game'))))
        if a.get('status') != 'live' or not g or g.get('state') == 'final':
            continue
        for b in a.get('bets') or []:
            mk, sel = b['mk'], b['side']
            for w, t in leans(g, b['seg'], mk, sel, b.get('ou'), lambda t, seg, m, o, k=a['sport']: (hots[k].get((t, seg, m, o)) or (None,))[0]):
                if w == 'cool':
                    m, ts = side_of(g, b['seg'], mk, sel, b.get('ou'))
                    r = hots[a['sport']][t, b['seg'], m, next(o for u, o in ts if u == t)][1]
                    now.insert(0, {'what': 'Best Bet', 'sport': a['sport'], 'game': sps[a['sport']].match(g), 'time': C.when(g), 'st': g['start'], 'bet': r['bet'] if m in ('over', 'btts') else f"{r['team']} {r['bet']}", 'price': b.get('price'), 'why': [r['team'], r['bet'], r['rec'], r['fair']]})
    return {'now': now, 'tally': tally}


def build(now=None, write=True):
    now = now or datetime.now(timezone.utc)
    today = now.astimezone(C.ET).date()
    tested, out, sps, hots, flags, skipped = C.read(TEST_FILE, {}) or {}, [], {}, {}, {}, []
    for s in C.sports.SPORTS:
        if not s.get('launched') or s['key'] not in SEGS:
            continue
        try:
            sp = C.Sport(s, today)
            sp.day = today
            if not any(g.get('state') in ('pre', None) and C.day_of(g) >= today for g in sp.games):   # the season is over
                continue
            part, hots[sp.key], flags[sp.key] = sport_part(sp, tested)
            sps[sp.key] = sp
            out.append(part)
        except Exception as e:   # noqa: BLE001 - one sport never stops the rest
            skipped.append(f"{s['key']}: {e!r}"[:160])
    careful, due = board(out, 'cool'), board(out, 'bounce')
    try:
        ours = our_bets(sps, hots, flags, str(today))
    except Exception as e:   # noqa: BLE001
        ours = {'now': [], 'tally': {}}
        skipped.append(f'our bets: {e!r}'[:160])
    doc = {'built': now.strftime('%Y-%m-%dT%H:%M:%SZ'), 'today': str(today), 'since': SINCE, 'sports': out, 'careful': careful, 'due': due, 'ours': ours, 'skipped': skipped}
    if write and os.path.isdir(C.PREM):
        os.makedirs(os.path.dirname(OUT_FILE), exist_ok=True)
        with open(OUT_FILE, 'w', encoding='utf-8') as f:
            json.dump(doc, f, separators=(',', ':'))
    return {'careful': len(careful), 'due': len(due), 'ours': len(ours['now']), 'skipped': skipped} if write else doc


if __name__ == '__main__':
    import sys
    if '--test' in sys.argv:
        for k, v in test().items():
            print(k, v)
    else:
        print(build())
