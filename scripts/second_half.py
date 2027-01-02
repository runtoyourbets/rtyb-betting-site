"""2nd Half Spots (Chris, Dec 19; "CD's Live Betting Data Tool" handoff): admin only, never the public site.

How each team does in the 2nd half against the books' own 2nd-half line (saved at halftime in every odds file's
`half`), or, when no 2nd-half line was saved, against the baseline: the closing full-game line minus the closing
1st-half line. The result is the final minus the halftime score (overtime counts in the 2nd half, as books settle it).

From those, per sport:
  - every team's 2nd-half spread and totals records (season, last 10, last 5) with the average margin against the
    number and the splits (home / road / neutral, favorite / underdog for the game, leading / trailing at the half);
  - today's spots (football: this week's): Back, Fade, Over, Under (a tendency: the season and the last 10 agree), and
    Chris's Due lists (the last 5 ran one way, the rest of the season the other: due to balance out);
  - a walk-forward backtest of every list on every past day (only the games before that day count), by season, graded
    at the real 2nd-half line and price, with how often the halftime line moved past the baseline the list's way;
  - the results log: each day's spots kept as they were built and graded once the game is final.

Written to premium/second_half/{key}.json (the private repo; the Worker's /second/get hands it to admin). Sports with a
saved 2nd-half line only (basketball and football); hockey and baseball come later on a baseline (game minus 1st
period / First 5). Settings: config/second_half.json.
"""
import json
import os
import re
import statistics
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ET = ZoneInfo('America/New_York')
OUT = os.path.join(ROOT, 'premium', 'second_half')
SPORTS = {'ncaab': 'college-basketball', 'nba': 'nba', 'nfl': 'nfl', 'ncaaf': 'college-football', 'wnba': 'wnba'}
LABEL = {'ncaab': 'College Basketball', 'nba': 'NBA', 'nfl': 'NFL', 'ncaaf': 'College Football', 'wnba': 'WNBA'}
WEEKLY = {'nfl', 'ncaaf'}
DEFAULTS = {
    'min_games': 8, 'min_games_football': 5,
    'tend_pct': 0.60,          # Back / Over: season and last 10 at 60%+ (Fade / Under: 40% or less)
    'due_last': 5, 'due_max_wins': 1,   # Due: the last 5 went 1-4 or worse one way...
    'due_rest_pct': 0.50, 'due_rest_min': 5,   # ...while the rest of the season was .500 or better the other way
}
LISTS = ['back', 'fade', 'over', 'under', 'due_back', 'due_fade', 'due_over', 'due_under']
LIST_NAME = {'back': 'Back', 'fade': 'Fade', 'over': 'Over', 'under': 'Under', 'due_back': 'Due: back',
             'due_fade': 'Due: fade', 'due_over': 'Due: Over', 'due_under': 'Due: Under'}


def _read(path, default=None):
    try:
        with open(path, encoding='utf-8') as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return default


def settings():
    s = dict(DEFAULTS)
    s.update(_read(os.path.join(ROOT, 'config', 'second_half.json'), {}) or {})
    return s


def season_of(key, day):
    """'2025-26' style for winter sports (July split), the year for the WNBA."""
    y = int(day[:4])
    if key == 'wnba':
        return str(y)
    start = y if day[5:7] >= '07' else y - 1
    return f'{start}-{str(start + 1)[2:]}'


def pay(p):
    try:
        p = float(p)
    except (TypeError, ValueError):
        p = -110.0
    if not p:
        p = -110.0
    return p / 100 if p > 0 else 100 / -p


def _ats(seg):
    a = (seg or {}).get('ats') or {}
    h, w = a.get('home') or {}, a.get('away') or {}
    return h.get('line'), h.get('price'), w.get('price')


def _tot(seg):
    t = (seg or {}).get('total') or {}
    return t.get('line'), t.get('over'), t.get('under')


CONS_MIN = 2            # books that must share the number (Chris, Dec 27: "a consensus line... it has to be 2 to 3 books")


def consensus(rows):
    """[(line, price a, price b)] one per book -> (line, median price a, median price b, books on it, books in all): the
    number most books have, at least CONS_MIN of them; a tie goes to the one nearest the middle of the market. None
    when no two books agree. The Worker's htCons does the same at halftime."""
    rows = [r for r in rows if r[0] is not None]
    if not rows:
        return None
    mid, n = statistics.median(r[0] for r in rows), Counter(r[0] for r in rows)
    top = max(n.values())
    if top < CONS_MIN:
        return None
    line = min((x for x, k in n.items() if k == top), key=lambda x: (abs(x - mid), x))
    at = [r for r in rows if r[0] == line]

    def price(i):
        xs = sorted((r[i] for r in at if r[i]), key=pay)
        return xs[(len(xs) - 1) // 2] if xs else None
    return line, price(1), price(2), top, len(rows)


def _cons_2h(g):
    """(spread consensus from the home side, total consensus) from each book's saved 2nd-half line."""
    bk = ((g.get('half') or {}).get('books') or {}).get('2h') or {}

    def v(x, *ks):
        for k in ks:
            x = (x or {}).get(k)
        return x
    return (consensus([(v(b, 'home', 'line'), v(b, 'home', 'price'), v(b, 'away', 'price')) for b in (bk.get('ats') or {}).values()]),
            consensus([(v(b, 'line'), v(b, 'over', 'price'), v(b, 'under', 'price')) for b in (bk.get('total') or {}).values()]))


def neutral_index(slug):
    """(away, home, start) and (away, home) -> neutral, from the season files ESPN fills."""
    idx = {}
    for name in ('history-2025.json', 'history.json', 'data.json'):
        doc = _read(os.path.join(ROOT, slug, name), {}) or {}
        for day, gs in (doc.get('games') or {}).items():
            for g in gs or []:
                n = bool(g.get('neutral'))
                idx[(g.get('away'), g.get('home'), g.get('start'))] = n
                idx.setdefault((g.get('away'), g.get('home')), n)
    return idx


def rows(key, today=None):
    """Every team-game with a 2nd-half number: [dict], both teams of each game, oldest first.
    A game still to play gets a row with no result (the slate)."""
    slug = SPORTS[key]
    odir = os.path.join(ROOT, slug, 'odds')
    neu = neutral_index(slug)
    out, tots, seen = [], defaultdict(list), set()   # tots: (season, team) -> its game totals so far
    for f in sorted(os.listdir(odir)) if os.path.isdir(odir) else []:
        if not re.fullmatch(r'\d{4}-\d{2}-\d{2}\.json', f):
            continue
        day = f[:-5]
        if today and day > (today + timedelta(days=7)).isoformat():
            continue
        se, pend = season_of(key, day), []
        for g in (_read(os.path.join(odir, f), {}) or {}).get('games') or []:
            full = ((g.get('full') or {}).get('best') or {}).get('game')
            first = (g.get('best') or {}).get('1h')
            half = ((g.get('half') or {}).get('best') or {}).get('2h')
            gh, _, _ = _ats(full)
            fh, _, _ = _ats(first)
            gt, _, _ = _tot(full)
            ft, _, _ = _tot(first)
            base_h = (gh - fh) if gh is not None and fh is not None else None
            base_t = (gt - ft) if gt is not None and ft is not None else None
            lh, ph, pa = _ats(half)
            lt, po, pu = _tot(half)
            ca, ct = _cons_2h(g)
            pre = pregame(key, g, gt, [tots[(se, g.get(k))] for k in ('away', 'home')])
            gk = (day, g.get('away'), g.get('home'))
            if gt is not None and gk not in seen:
                seen.add(gk)
                pend.append((g.get('away'), g.get('home'), gt))
            sc = g.get('score') or {}
            s1, s2 = sc.get('1h'), sc.get('2h')
            final = g.get('state') == 'final' and s2 and s1 and None not in s2 and None not in s1
            if final and lh is None and base_h is None and lt is None and base_t is None:
                continue
            if not final and gh is None and gt is None:
                continue
            n = neu.get((g.get('away'), g.get('home'), g.get('start')), neu.get((g.get('away'), g.get('home')), False))
            for side in ('home', 'away'):
                me, op = (g['home'], g['away']) if side == 'home' else (g['away'], g['home'])
                sgn = 1 if side == 'home' else -1
                r = {'d': day, 'season': season_of(key, day), 'id': f"{day}|{g['away']}|{g['home']}", 'st': g.get('start'),
                     'team': me, 'opp': op, 'side': side, 'ha': 'neutral' if n else side,
                     'gfav': (gh * sgn < 0) if gh is not None else None,
                     'gline': (gh * sgn) if gh is not None else None, 'gtot': gt,
                     'line1h': (fh * sgn) if fh is not None else None, 'tot1h': ft,
                     'base': (base_h * sgn) if base_h is not None else None, 'btot': base_t,
                     'line': (lh * sgn) if lh is not None else None, 'tot': lt, 'real': lh is not None,
                     'price': ph if side == 'home' else pa, 'oprice': pa if side == 'home' else ph, 'po': po, 'pu': pu,
                     # the consensus 2nd-half line (2+ books): what the rules, the backtest and every record use
                     'cline': ca[0] * sgn if ca else None, 'cprice': (ca[1] if side == 'home' else ca[2]) if ca else None,
                     'coprice': (ca[2] if side == 'home' else ca[1]) if ca else None, 'cbooks': ca[3] if ca else 0,
                     'ctot': ct[0] if ct else None, 'cpo': ct[1] if ct else None, 'cpu': ct[2] if ct else None,
                     'ctbooks': ct[3] if ct else 0,
                     'final': bool(final), 'pre': pre}
                if final:
                    i, j = (1, 0) if side == 'home' else (0, 1)
                    r['m2'] = s2[i] - s2[j]                 # the team's 2nd-half margin
                    r['t2'] = s2[0] + s2[1]                 # 2nd-half points
                    r['half'] = s1[i] - s1[j]               # the team's lead at the half
                    use = r['line'] if r['line'] is not None else r['base']
                    if use is not None:
                        v = r['m2'] + use
                        r['ats'] = 'W' if v > 0 else 'L' if v < 0 else 'P'
                        r['am'] = round(v, 1)
                    tl = r['tot'] if r['tot'] is not None else r['btot']
                    if tl is not None:
                        v = r['t2'] - tl
                        r['ou'] = 'O' if v > 0 else 'U' if v < 0 else 'P'
                        r['om'] = round(v, 1)
                out.append(r)
        for a, h, t in pend:   # after the day's games: a total never counts toward its own average
            tots[(se, a)].append(t)
            tots[(se, h)].append(t)
    return out


# ---- Tagged 2nd half plays (Chris, Dec 30: "these are also outlier games, or these are also line move games") ----
# What a game looked like before it started, joined to the halftime number. From about 300 cuts over two seasons, so
# some of it is luck; a tag that stops making money in either season drops out on its own (rules_of).
# Jan 1 (Chris said yes): every rule was run on games it had never seen (three seasons of halftime lines, hoops_live_prices.py).
# TRACKED: recounted every build, never sent (College Basketball's outlier Under went 53-45, +0.5u there). NBA 2H Over after the
# 1st half total moved up (17-18) is gone. FLOOR: the fewest points better a side needs (NBA 4+ was 197-163, +0.9u; 5+ 113-75).
TRACKED = {('ncaab', 'high')}
FLOOR = {('nba', 'side'): 5}
OUT_MIN, OUT_TOTAL = 6, 155   # an outlier needs 6+ earlier games; College Basketball's total 155+
TAGS = [   # sport, tag, market, points better than the baseline it needs, the name
    ('ncaab', 'high', 'under', 0, 'Second Wind, outlier: total 10+ above a team\'s usual, not a season high'),
    ('nba', 'still', 'side', 5, 'Second Wind, line move: the spread never moved before the game'),   # 4 -> 5, Jan 1 (see FLOOR)
    ('ncaaf', 'down', 'over', 1, 'Second Wind, line move: the total moved down'),
]


def pregame(key, g, gt, past):
    """[tag] a game carries before it starts. past: each team's earlier game totals this season."""
    if key not in ('ncaab', 'nba', 'ncaaf'):
        return []
    if key == 'ncaab':
        if gt is None or gt < OUT_TOTAL:
            return []
        q = [p for p in past if len(p) >= OUT_MIN]
        return ['high'] if any(gt - sum(p) / len(p) >= 10 for p in q) and not any(gt > max(p) for p in q) else []
    import move_tracker
    mv = {(s, m): x['d'] for s, m, x, _ in move_tracker.moves(key, g)}
    t = [mv.get((s, 'total')) for s in ('1h', 'game')]
    if key == 'nba':
        return (['still'] if gt is not None and not any(mv.get((s, 'ats')) for s in ('1h', 'game')) else []) + (['up1h'] if t[0] == 1 else [])
    return ['down'] if -1 in t and 1 not in t else []


def tag_rules(key, rs):
    """[rule] for the Worker: each of the sport's tags that made money in every season (RULE_MIN+ decisions)."""
    out = []
    for k, tag, mk, need, name in TAGS:
        if k != key:
            continue
        per, seen = defaultdict(lambda: [0, 0, 0.0]), set()
        for r in rs:
            if not r['final'] or tag not in (r.get('pre') or []) or (mk != 'side' and r['side'] != 'home'):
                continue
            if (r['id'], r['side']) in seen:
                continue
            seen.add((r['id'], r['side']))
            g = grade({'list': 'back' if mk == 'side' else mk}, r)
            if not g or g[0] not in 'WL' or g[3] is None or g[3] < need:
                continue
            t = per[r['season']]
            t[0 if g[0] == 'W' else 1] += 1
            t[2] += g[1]
        ok, w, l, u = _held(list(per.values()))
        if ok and w + l >= RULE_MIN:
            out.append({'kind': 'tag', 'tag': tag, 'market': mk, 'min': need, 'name': name, 'rec': [w, l, u]})
    return out


def rec(xs, k='ats'):
    """[wins, losses, pushes, avg margin] for 'ats' (W / L) or 'ou' (O / U)."""
    hit, miss = ('W', 'L') if k == 'ats' else ('O', 'U')
    ms = [x['am' if k == 'ats' else 'om'] for x in xs if x.get(k)]
    return [sum(1 for x in xs if x.get(k) == hit), sum(1 for x in xs if x.get(k) == miss),
            sum(1 for x in xs if x.get(k) == 'P'), round(sum(ms) / len(ms), 1) if ms else None]


def pct(r):
    return r[0] / (r[0] + r[1]) if (r[0] + r[1]) else None


def profile(past):
    """A team's 2nd-half profile from its graded games (oldest first)."""
    l10, l5 = past[-10:], past[-5:]
    rest = past[:-5]
    split = {}
    for name, f in (('home', lambda x: x['ha'] == 'home'), ('road', lambda x: x['ha'] == 'away'),
                    ('neutral', lambda x: x['ha'] == 'neutral'), ('favorite', lambda x: x['gfav'] is True),
                    ('underdog', lambda x: x['gfav'] is False), ('leading at half', lambda x: (x.get('half') or 0) > 0),
                    ('trailing at half', lambda x: (x.get('half') or 0) < 0)):
        xs = [x for x in past if f(x)]
        if xs:
            split[name] = {'ats': rec(xs), 'ou': rec(xs, 'ou')}
    return {'n': len(past), 'ats': {'season': rec(past), 'l10': rec(l10), 'l5': rec(l5), 'rest': rec(rest)},
            'ou': {'season': rec(past, 'ou'), 'l10': rec(l10, 'ou'), 'l5': rec(l5, 'ou'), 'rest': rec(rest, 'ou')},
            'split': split,
            'recent': [{'d': x['d'], 'opp': x['opp'], 'ha': x['ha'], 'line': x['line'] if x['line'] is not None else x['base'],
                        'real': x['real'], 'm2': x['m2'], 'ats': x.get('ats'), 'tot': x['tot'] if x['tot'] is not None else x['btot'],
                        't2': x['t2'], 'ou': x.get('ou'), 'half': x['half']} for x in reversed(l10)]}


def flags(p, s, key):
    """The lists a team's profile puts it on."""
    need = s['min_games_football'] if key in WEEKLY else s['min_games']
    if p['n'] < need:
        return []
    out = []
    hi, lo = s['tend_pct'], 1 - s['tend_pct']
    for k, up, dn in (('ats', 'back', 'fade'), ('ou', 'over', 'under')):
        se, l10 = pct(p[k]['season']), pct(p[k]['l10'])
        if se is not None and l10 is not None:
            if se >= hi and l10 >= hi:
                out.append(up)
            elif se <= lo and l10 <= lo:
                out.append(dn)
        l5, rest = p[k]['l5'], p[k]['rest']
        rp = pct(rest)
        if rp is not None and rest[0] + rest[1] >= s['due_rest_min'] and l5[0] + l5[1] >= 4:
            if l5[0] <= s['due_max_wins'] and rp >= s['due_rest_pct']:
                out.append('due_back' if k == 'ats' else 'due_over')      # cold lately, fine before: due to bounce back
            elif l5[1] <= s['due_max_wins'] and (1 - rp) >= s['due_rest_pct']:
                out.append('due_fade' if k == 'ats' else 'due_under')     # hot lately, not before: due to cool off
    return out


def grade(spot, r):
    """(result W / L / P, units, the halftime line agreed with the list, points better than the baseline) at the
    consensus 2nd-half line and price; None when no two books shared a number."""
    lst = spot['list']
    if lst in ('back', 'due_back', 'fade', 'due_fade'):
        if r.get('cline') is None:
            return None
        back = lst in ('back', 'due_back')
        v = (r['m2'] + r['cline']) * (1 if back else -1)
        price = r['cprice'] if back else r['coprice']
        edge = None if r['base'] is None else (r['cline'] - r['base']) * (1 if back else -1)
    else:
        if r.get('ctot') is None:
            return None
        over = lst in ('over', 'due_over')
        v = (r['t2'] - r['ctot']) * (1 if over else -1)
        price = r['cpo'] if over else r['cpu']
        edge = None if r['btot'] is None else (r['ctot'] - r['btot']) * (-1 if over else 1)
    res = 'W' if v > 0 else 'L' if v < 0 else 'P'
    u = pay(price) if res == 'W' else (-1.0 if res == 'L' else 0.0)
    return res, round(u, 2), (None if edge is None else edge < 0), (round(edge, 1) if edge is not None else None)


def tally(graded):
    w = sum(1 for g in graded if g[0] == 'W')
    l = sum(1 for g in graded if g[0] == 'L')
    p = sum(1 for g in graded if g[0] == 'P')
    ag = [g[2] for g in graded if g[2] is not None]
    out = {'w': w, 'l': l, 'p': p, 'u': round(sum(g[1] for g in graded), 2),
           'clv': round(100 * sum(ag) / len(ag)) if ag else None, 'clv_n': len(ag)}
    # Dec 20 (Chris): the halftime number vs the baseline. Better = the 2nd-half line gave the list's side more than the
    # baseline (the line moved AGAINST it); the backtest says that's where the money is, not where the line "agreed".
    for k, f in (('bn', lambda e: e > 0), ('wn', lambda e: e < 0)):
        gs = [g for g in graded if len(g) > 3 and g[3] is not None and f(g[3])]
        out[k] = [sum(1 for g in gs if g[0] == 'W'), sum(1 for g in gs if g[0] == 'L'), round(sum(g[1] for g in gs), 2)]
    return out


def by_team(rs):
    t = defaultdict(list)
    for r in rs:
        t[(r['season'], r['team'])].append(r)
    return t


def bet_side(lst, r):
    """The side a list bets in one game: home | away | over | under, so two teams' lists on the same bet count once."""
    if 'back' in lst or 'fade' in lst:
        other = 'away' if r['side'] == 'home' else 'home'
        return r['side'] if 'back' in lst else other
    return 'over' if 'over' in lst else 'under'


def backtest(key, rs, s):
    """Every past day, every list: the spots the rules gave from the games before that day, graded."""
    teams = by_team([r for r in rs if r['final']])
    out = defaultdict(lambda: defaultdict(list))
    recent, seen = [], set()   # one bet a game (Dec 27): both teams on the Over list is still one Over
    for (season, team), xs in teams.items():
        xs.sort(key=lambda r: (r['d'], r['st'] or ''))
        for i, r in enumerate(xs):
            past = [x for x in xs[:i] if x.get('ats') or x.get('ou')]
            if not past:
                continue
            for lst in flags(profile(past), s, key):
                g, k = grade({'list': lst}, r), (lst, r['id'], bet_side(lst, r))
                if g and k not in seen:
                    seen.add(k)
                    out[lst][season].append(g)
                    recent.append((r['d'], lst, g))
    res = {lst: {season: tally(v) for season, v in sorted(out[lst].items())} for lst in LISTS}
    last = max((d for d, _, _ in recent), default=None)
    if last:
        cut = (datetime.fromisoformat(last) - timedelta(days=30)).date().isoformat()
        for lst in LISTS:
            res[lst]['last 30 days'] = tally([g for d, l, g in recent if l == lst and d > cut])
    return res


THRESH = (1, 2, 3, 4, 5)


def angles(key, rs):
    """Every game, no list: bet the side or total whenever the halftime number is N+ points better than the baseline
    (Chris, Dec 20). {market: {N: {season: [w, l, u]}}}; market side | over | under."""
    out = {m: {n: defaultdict(lambda: [0, 0, 0.0]) for n in THRESH} for m in ('side', 'over', 'under')}
    for r in rs:
        if not r['final']:
            continue
        cand = []
        if r['cline'] is not None and r['base'] is not None:
            cand.append(('side', 'back', r['cline'] - r['base']))
        if r['side'] == 'home' and r['ctot'] is not None and r['btot'] is not None:
            cand += [('over', 'over', r['btot'] - r['ctot']), ('under', 'under', r['ctot'] - r['btot'])]
        for m, lst, e in cand:
            g = None
            for n in THRESH:
                if e >= n:
                    g = g or grade({'list': lst}, r)
                    if g and g[0] in 'WL':
                        t = out[m][n][r['season']]
                        t[0 if g[0] == 'W' else 1] += 1
                        t[2] = round(t[2] + g[1], 2)
    return {m: {str(n): dict(v) for n, v in d.items()} for m, d in out.items()}


OPP = {'back': 'fade', 'fade': 'back', 'over': 'under', 'under': 'over'}


def fade_leaders(key, rs, s, nm=None):
    """Chris, Dec 27 ("that's what we'll be looking to fade... we want to view all of these"): bet AGAINST every team on a
    tendency list (60%+ for the season and its last 10), only the games before that day counting, one bet a game.
    -> ({spread | total: {season: {all, better}}}, each [w, l, u]; better = the fade also got a better number than the
    baseline), and this season's fades at a better number, shaped like a play, for the Results calendar. Tracked, never
    sent: a fade is no play until its angle is up every season (rules_of)."""
    out, seen, log = {'spread': {}, 'total': {}}, set(), []
    nm = nm or {}
    done = [r for r in rs if r['final']]
    now = max((r['season'] for r in done), default=None)

    def name(t):
        return (nm.get(t) or [t])[0]
    for (season, _), xs in by_team(done).items():
        xs.sort(key=lambda r: (r['d'], r['st'] or ''))
        for i, r in enumerate(xs):
            past = [x for x in xs[:i] if x.get('ats') or x.get('ou')]
            for lst in flags(profile(past), s, key) if past else ():
                if lst not in OPP:
                    continue
                bet, side = OPP[lst], bet_side(OPP[lst], r)
                g = grade({'list': bet}, r)
                if not g or (r['id'], side) in seen:
                    continue
                seen.add((r['id'], side))
                spread, better = lst in ('back', 'fade'), (g[3] or 0) > 0
                if g[0] != 'P':
                    t = out['spread' if spread else 'total'].setdefault(season, {'all': [0, 0, 0.0], 'better': [0, 0, 0.0]})
                    for k in ('all', 'better') if better else ('all',):
                        t[k][0 if g[0] == 'W' else 1] += 1
                        t[k][2] = round(t[k][2] + g[1], 2)
                if better and season == now:
                    home, away = (r['team'], r['opp']) if r['side'] == 'home' else (r['opp'], r['team'])
                    if spread:
                        mine = bet == 'back'
                        line, price, n = (r['cline'] if mine else -r['cline']), (r['cprice'] if mine else r['coprice']), r['cbooks']
                        text = f"{name(home if side == 'home' else away)} 2H {line:+g}"
                    else:
                        line, price, n = r['ctot'], (r['cpo'] if side == 'over' else r['cpu']), r['ctbooks']
                        text = f'2H {side.title()} {line:g}'
                    log.append({'day': r['d'], 'at': r['st'], 'id': r['id'], 'sport': key, 'market': 'side' if spread else side,
                                'side': side, 'bet': text, 'line': line, 'price': price, 'books': n, 'edge': g[3], 'size': 1,
                                'res': g[0], 'u': g[1], 'score2h': [r['t2'], r['m2'] if r['side'] == 'home' else -r['m2']],
                                'game': f'{name(away)} @ {name(home)}', 'fades': name(r['team'])})
    log.sort(key=lambda x: (x['day'], x['at'] or ''))
    return out, log


def leaders(key, rs):
    """Teams (and college conferences) against the real 2nd-half line, each season: who the halftime number misses."""
    doc = _read(os.path.join(ROOT, SPORTS[key], 'data.json'), {}) or {}
    conf = {t: (v or {}).get('conference') for t, v in (doc.get('teams') or {}).items()}
    T = defaultdict(lambda: defaultdict(lambda: [0, 0]))
    C = defaultdict(lambda: defaultdict(lambda: [0, 0]))
    for r in rs:
        if not (r['final'] and r['real']):
            continue
        if r.get('ats') in ('W', 'L'):
            T[(r['team'], 'ats')][r['season']][0 if r['ats'] == 'W' else 1] += 1
        if r.get('ou') in ('O', 'U') and r['tot'] is not None:
            T[(r['team'], 'ou')][r['season']][0 if r['ou'] == 'O' else 1] += 1
            c = conf.get(r['team'])
            if r['side'] == 'home' and c and c == conf.get(r['opp']):
                C[c][r['season']][0 if r['ou'] == 'O' else 1] += 1
    teams = {'ats': [], 'ou': []}
    for (t, m), v in T.items():
        teams[m].append({'team': t, 'conf': conf.get(t), 'seasons': dict(v)})
    confs = [{'conf': c, 'seasons': dict(v)} for c, v in C.items()] if key in ('ncaab', 'ncaaf') else []
    return {'teams': teams, 'confs': confs}


def today_spots(key, rs, s, now):
    """Today's (football: this week's) games still to play, each team's lists and profile."""
    td = now.astimezone(ET).date()
    if key in WEEKLY:
        start = td - timedelta(days=(td.weekday() - 1) % 7)   # Tuesday to Monday
        days = {(start + timedelta(days=i)).isoformat() for i in range(7)}
    else:
        days = {td.isoformat()}
    teams = by_team([r for r in rs if r['final']])
    slate = [r for r in rs if r['d'] in days and not r['final']]
    spots, prof = [], {}
    for r in slate:
        past = [x for x in sorted(teams.get((r['season'], r['team']), []), key=lambda x: x['d']) if x['d'] < r['d']]
        past = [x for x in past if x.get('ats') or x.get('ou')]
        if not past:
            continue
        p = profile(past)
        prof[r['team']] = p
        for lst in flags(p, s, key):
            spots.append({'list': lst, 'd': r['d'], 'st': r['st'], 'id': r['id'], 'team': r['team'], 'opp': r['opp'],
                          'ha': r['ha'], 'gline': r['gline'], 'gtot': r['gtot'], 'line1h': r['line1h'], 'tot1h': r['tot1h'],
                          'base': r['base'], 'btot': r['btot'],
                          'ats': {k: p['ats'][k] for k in ('season', 'l10', 'l5', 'rest')},
                          'ou': {k: p['ou'][k] for k in ('season', 'l10', 'l5', 'rest')}})
    spots.sort(key=lambda x: (LISTS.index(x['list']), x['st'] or ''))
    return spots, prof


def log_update(key, spots, rs, now):
    """premium/second_half/log_{key}.json: each day's spots as built (kept once its game starts), graded when final."""
    path = os.path.join(OUT, f'log_{key}.json')
    log = _read(path, {}) or {}
    days = log.setdefault('days', {})
    started = lambda sp: sp.get('st') and datetime.fromisoformat(sp['st'].replace('Z', '+00:00')) <= now
    for sp in spots:
        lst = days.setdefault(sp['d'], [])
        k = (sp['id'], sp['team'], sp['list'])
        old = next((x for x in lst if (x['id'], x['team'], x['list']) == k), None)
        if old is None:
            lst.append(dict(sp))
        elif not started(old):
            old.update(sp)
    byk = {(r['id'], r['team']): r for r in rs if r['final']}
    for d, lst in days.items():
        for sp in lst:
            r = byk.get((sp['id'], sp['team']))
            if r and 'res' not in sp:
                g = grade(sp, r)
                sp['res'] = g[0] if g else None
                if g:
                    sp['u'], sp['agree'], sp['edge'] = g[1], g[2], g[3]
                sp['line2h'], sp['tot2h'], sp['half'], sp['m2'], sp['t2'] = r['line'], r['tot'], r['half'], r['m2'], r['t2']
    # drop never-started spots from a day the slate dropped them (a line pulled), keep the rest
    os.makedirs(OUT, exist_ok=True)
    with open(path, 'w', encoding='utf-8') as fh:
        json.dump(log, fh, separators=(',', ':'))
    graded = [(sp['res'], sp.get('u', 0), sp.get('agree'), sp.get('edge')) for lst in days.values() for sp in lst if sp.get('res')]
    by = defaultdict(list)
    for lst in days.values():
        for sp in lst:
            if sp.get('res'):
                by[sp['list']].append((sp['res'], sp.get('u', 0), sp.get('agree'), sp.get('edge')))
    recent = sorted((sp for lst in days.values() for sp in lst), key=lambda x: (x['d'], x.get('st') or ''), reverse=True)[:60]
    return {'overall': tally(graded), 'lists': {k: tally(v) for k, v in by.items()}, 'recent': recent}


def names(key):
    doc = _read(os.path.join(ROOT, SPORTS[key], 'data.json'), {}) or {}
    t = doc.get('teams') or {}
    out = {}
    for slug, v in t.items():
        out[slug] = [v.get('short') or v.get('name') or slug, v.get('code') or slug[:4].upper(), v.get('name') or v.get('short') or slug]
    for slug, c in (doc.get('otherCodes') or {}).items():
        out.setdefault(slug, [c, c])
    return out


def live_slate(key, rs, now):
    """Today's (football: this week's) games still to finish, home side, for the admin's Live calculator (Chris, Dec 20:
    "a lot of books don't put out 2nd halves, just live numbers"): the pregame lines the 2nd-half baseline comes from."""
    td = now.astimezone(ET).date()
    if key in WEEKLY:
        start = td - timedelta(days=(td.weekday() - 1) % 7)
        days = {(start + timedelta(days=i)).isoformat() for i in range(7)}
    else:
        days = {td.isoformat(), (td - timedelta(days=1)).isoformat()}   # yesterday too: a late game still on after midnight
    out = []
    for r in rs:
        if r['d'] in days and not r['final'] and r['side'] == 'home' and (r['base'] is not None or r['btot'] is not None):
            out.append({k: r[k] for k in ('d', 'st', 'id', 'team', 'opp', 'ha', 'gline', 'gtot', 'line1h', 'tot1h', 'base', 'btot', 'pre')})
    out.sort(key=lambda x: x['st'] or '')
    return out


def build_sport(key, now=None, keep=None, rs_keep=None):
    now = now or datetime.now(timezone.utc)
    s = settings()
    rs = rows(key, now.astimezone(ET).date())
    if not rs:
        return None
    spots, prof = today_spots(key, rs, s, now)
    nm = names(key)
    fade_rec, fades = fade_leaders(key, rs, s, nm)
    doc = {'sport': key, 'label': LABEL[key], 'built': now.isoformat(timespec='minutes'),
           'day': now.astimezone(ET).date().isoformat(), 'weekly': key in WEEKLY, 'settings': s,
           'lists': LIST_NAME, 'spots': spots, 'profiles': prof, 'names': nm,
           'backtest': backtest(key, rs, s), 'log': log_update(key, spots, rs, now),
           'angles': angles(key, rs), 'leaders': leaders(key, rs), 'fade_leaders': fade_rec, 'fades': fades, 'live': live_slate(key, rs, now), 'tag_rules': tag_rules(key, rs),
           'games': {'final': sum(1 for r in rs if r['final']) // 2,
                     'real_line': sum(1 for r in rs if r['final'] and r['real']) // 2,
                     'consensus': sum(1 for r in rs if r['final'] and (r['cline'] is not None or r['ctot'] is not None)) // 2}}
    if key == 'nba':   # The Stack (Chris, Jan 1): every pregame signal on the total, counted
        try:
            import stack
            sig = stack.signals(key, lambda t: (nm.get(t) or [t])[0])
            doc['stack_rules'], doc['stack'], doc['stack_by'] = stack.with_tested(*stack.half_rule(rs, sig, pay), rs, sig, pay)
            for g in doc['live']:
                g['sig'] = stack.card(sig.get(tuple(g['id'].split('|'))))
        except Exception as e:   # noqa: BLE001
            print(f'The Stack: skipped ({e!r})')
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, f'{key}.json'), 'w', encoding='utf-8') as fh:
        json.dump(doc, fh, separators=(',', ':'))
    if keep is not None:
        keep[key] = doc
    if rs_keep is not None:
        rs_keep[key] = rs
    return len(spots)


# ---- Halftime Plays (Chris, Dec 20: "yes, build it out for all sports... with halves") ----
# The admin Worker (worker/rtyb-admin-worker.js halftimeScan, every 2 minutes) reads premium/second_half/halftime_feed.json:
# today's games with their 2nd-half baselines, today's list spots and the rules that passed the backtest in every
# season. At halftime it pulls the live lines (The Odds API: each book's 2nd-half line and the live full-game line,
# turned into the rest of the game), calls PLAY or PASS, pings Chris on Telegram and saves premium/halftime/{day}.json.
# The build grades those files into premium/second_half/halftime_results.json.
ESPN = {'ncaab': 'basketball/mens-college-basketball', 'nba': 'basketball/nba', 'wnba': 'basketball/wnba',
        'nfl': 'football/nfl', 'ncaaf': 'football/college-football'}
ODDSAPI = {'ncaab': 'basketball_ncaab', 'nba': 'basketball_nba', 'wnba': 'basketball_wnba',
           'nfl': 'americanfootball_nfl', 'ncaaf': 'americanfootball_ncaaf'}
RULE_MIN = 40          # decisions a rule needs across its seasons
HALF_DIR = os.path.join(ROOT, 'premium', 'halftime')


def _held(per):
    """[(w, l, u)] per season -> (held every season, total w, l, u)."""
    per = [p for p in per if p and (p[0] + p[1])]
    w, l, u = sum(p[0] for p in per), sum(p[1] for p in per), round(sum(p[2] for p in per), 1)
    return (len(per) > 1 and all(p[2] > 0 for p in per)), w, l, u


def rules_of(doc):
    """The proven rules for one sport: list rules (a list's spots at a better number) and any-game rules (every game
    N+ points better), each up in every season with RULE_MIN+ decisions."""
    out = []
    for lst, bys in (doc.get('backtest') or {}).items():
        per = [v.get('bn') for k, v in bys.items() if k != 'last 30 days']
        ok, w, l, u = _held(per)
        if ok and w + l >= RULE_MIN:
            out.append({'kind': 'list', 'list': lst, 'name': LIST_NAME.get(lst, lst), 'min': 0.5, 'rec': [w, l, u]})
    for m, byn in (doc.get('angles') or {}).items():
        for n in sorted(byn, key=float):
            if float(n) < FLOOR.get((doc.get('sport'), m), 0):
                continue
            ok, w, l, u = _held(list(byn[n].values()))
            if ok and w + l >= RULE_MIN:
                out.append({'kind': 'any', 'market': m, 'min': float(n), 'rec': [w, l, u],
                            'name': {'side': 'Side', 'over': 'Over', 'under': 'Under'}[m] + f' {n}+ points better'})
                break   # the smallest size that holds; bigger edges only add to it
    return out + [r for r in doc.get('tag_rules') or [] if (doc.get('sport'), r['tag']) not in TRACKED] + (doc.get('stack_rules') or [])


def halftime_feed(docs, now):
    """premium/second_half/halftime_feed.json for the Worker."""
    feed = {'built': now.isoformat(timespec='minutes'), 'day': now.astimezone(ET).date().isoformat(), 'sports': {}}
    for key, doc in docs.items():
        games = doc.get('live') or []
        if not games:
            continue
        nm = doc.get('names') or {}
        spots = defaultdict(list)
        for sp in doc.get('spots') or []:
            spots[sp['id']].append({'list': sp['list'], 'team': sp['team']})
        feed['sports'][key] = {
            'label': LABEL[key], 'espn': ESPN[key], 'oddsapi': ODDSAPI[key], 'rules': rules_of(doc),
            'games': [{'id': g['id'], 'd': g['d'], 'st': g['st'], 'home': g['team'], 'away': g['opp'],
                       'hn': (nm.get(g['team']) or [g['team']])[0], 'an': (nm.get(g['opp']) or [g['opp']])[0],
                       'hfull': (nm.get(g['team']) or [None, None, None])[-1], 'afull': (nm.get(g['opp']) or [None, None, None])[-1],
                       'base': g['base'], 'btot': g['btot'], 'gline': g['gline'], 'gtot': g['gtot'],
                       'tags': g.get('pre') or [], 'sig': g.get('sig'), 'spots': spots.get(g['id'], [])} for g in games]}
    try:   # hockey (Chris, Jan 1): the breaks
        import nhl_live
        feed['sports']['nhl'] = nhl_live.build(now)
    except Exception as e:   # noqa: BLE001
        print(f'hockey live betting: skipped ({e!r})')
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, 'halftime_feed.json'), 'w', encoding='utf-8') as fh:
        json.dump(feed, fh, separators=(',', ':'))
    return feed


def clean_plays(plays):
    """No hockey bets from before the game (Chris, Jan 2: they aren't live bets), and a game counts once: a halftime that ran
    past midnight was called again in the next day's file (Timberwolves @ Nuggets, Dec 28-29). The first day's call stays."""
    first = {}
    for p in plays:
        k = (p.get('sport'), p['id'])
        first[k] = min(first.get(k, p['day']), p['day'])
    return [p for p in plays if p.get('market') != 'pre' and p['day'] == first[(p.get('sport'), p['id'])]]


def halftime_results(rs_by, now):
    """Grade the Worker's plays (premium/halftime/{day}.json) at the consensus 2nd-half line against the finals; premium/second_half/halftime_results.json."""
    plays, credits = [], {}
    if os.path.isdir(HALF_DIR):
        for f in sorted(os.listdir(HALF_DIR)):
            if re.fullmatch(r'\d{4}-\d{2}-\d{2}\.json', f):
                doc = _read(os.path.join(HALF_DIR, f), {}) or {}
                if doc.get('credits'):   # the Worker's Odds API credits that day (Chris, Dec 20)
                    credits[f[:-5]] = doc['credits']
                for gid, g in (doc.get('games') or {}).items():
                    for pl in g.get('plays') or []:
                        plays.append(dict(pl, sport=g.get('sport'), id=gid, day=f[:-5], game=g.get('label'), at=g.get('at')))
    plays = clean_plays(plays)
    byk = {}
    for key, rs in rs_by.items():
        for r in rs:
            if r['final'] and r['side'] == 'home':
                byk[(key, r['id'])] = r
    import nhl_live
    nhl_live.grade_all(plays)   # hockey plays are graded on the game itself
    for pl in plays:
        r = byk.get((pl.get('sport'), pl['id']))
        if not r:
            continue
        side = pl.get('side')
        if not pl.get('cons'):   # called before Dec 27 at the best single book: graded at the consensus line instead
            pl['one_book'] = {'line': pl.get('line'), 'price': pl.get('price'), 'book': pl.get('book'), 'edge': pl.get('edge')}
            if pl.get('market') == 'side':
                c = None if r['cline'] is None else (r['cline'] if side == 'home' else -r['cline'],
                                                     r['cprice'] if side == 'home' else r['coprice'], r['cbooks'])
                base = None if r['base'] is None else (r['base'] if side == 'home' else -r['base'])
            else:
                c = None if r['ctot'] is None else (r['ctot'], r['cpo'] if side == 'over' else r['cpu'], r['ctbooks'])
                base = r['btot']
            if not c:
                pl['no_cons'] = 1
                continue
            pl['line'], pl['price'], pl['books'] = c
            pl['edge'] = None if base is None else round((c[0] - base) * (-1 if side == 'over' else 1), 1)
        line, price = pl.get('line'), pl.get('price')
        if pl.get('market') == 'side':
            v = (r['m2'] if side == 'home' else -r['m2']) + line
        else:
            v = (r['t2'] - line) if pl.get('market') == 'over' else (line - r['t2'])
        res = 'W' if v > 0 else 'L' if v < 0 else 'P'
        u = pay(price) if res == 'W' else (-1.0 if res == 'L' else 0.0)
        pl['res'], pl['u'] = res, round(u * float(pl.get('size') or 1), 2)
        pl['score2h'] = r['t2'], r['m2']
    try:   # right side or wrong side, with 2:00 left (Chris, Jan 2)
        import late_grade
        late_grade.apply(plays, byk, SPORTS)
    except Exception as e:   # noqa: BLE001
        print(f'late grades: skipped ({e!r})')

    def tal(xs):
        g = [x for x in xs if x.get('res')]
        return [sum(1 for x in g if x['res'] == 'W'), sum(1 for x in g if x['res'] == 'L'), sum(1 for x in g if x['res'] == 'P'),
                round(sum(x['u'] for x in g), 2)]
    td = now.astimezone(ET).date()
    win = {'today': lambda d: d == td.isoformat(), 'last 7 days': lambda d: d >= (td - timedelta(days=6)).isoformat(),
           'season': lambda d: True}
    out = {'built': now.isoformat(timespec='minutes'),
           'windows': {k: tal([p for p in plays if f(p['day'])]) for k, f in win.items()},
           'by_rule': {k: tal([p for p in plays if p.get('rule') == k]) for k in sorted({p.get('rule') for p in plays if p.get('rule')})},
           'by_sport': {k: tal([p for p in plays if p.get('sport') == k]) for k in sorted({p.get('sport') for p in plays if p.get('sport')})},
           'plays': sorted(plays, key=lambda p: (p['day'], p.get('at') or ''), reverse=True)[:1500],
           'credits': {k: sum((c.get('used') or 0) for d, c in credits.items() if f(d)) for k, f in
                       dict(win, **{'this month': lambda d: d[:7] == td.isoformat()[:7]}).items()}}
    with open(os.path.join(OUT, 'halftime_results.json'), 'w', encoding='utf-8') as fh:
        json.dump(out, fh, separators=(',', ':'))
    return out


def build(now=None):
    """Every sport with a 2nd-half line, in season or not (the backtest still reads); one never stops the rest."""
    now = now or datetime.now(timezone.utc)
    out, docs, rs_by = {}, {}, {}
    for key in SPORTS:
        try:
            out[key] = build_sport(key, now, keep=docs, rs_keep=rs_by)
        except Exception as e:   # noqa: BLE001
            out[key] = f'skipped ({e!r})'
    for f, args in ((halftime_feed, (docs, now)), (halftime_results, (rs_by, now))):
        try:
            f(*args)
        except Exception as e:   # noqa: BLE001
            out[f.__name__] = f'skipped ({e!r})'
    return out


if __name__ == '__main__':
    print(build())
