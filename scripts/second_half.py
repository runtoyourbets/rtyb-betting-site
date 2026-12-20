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
from collections import defaultdict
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
    out = []
    for f in sorted(os.listdir(odir)) if os.path.isdir(odir) else []:
        if not re.fullmatch(r'\d{4}-\d{2}-\d{2}\.json', f):
            continue
        day = f[:-5]
        if today and day > (today + timedelta(days=7)).isoformat():
            continue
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
                     'final': bool(final)}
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
    """(result W / L / P, units, the halftime line agreed with the list) at the real 2nd-half line; None without one."""
    lst = spot['list']
    if lst in ('back', 'due_back', 'fade', 'due_fade'):
        if not r['real'] or not r.get('ats'):
            return None
        back = lst in ('back', 'due_back')
        res = r['ats'] if back else {'W': 'L', 'L': 'W', 'P': 'P'}[r['ats']]
        price = r['price'] if back else r['oprice']
        agree = None if r['base'] is None else ((r['line'] < r['base']) if back else (r['line'] > r['base']))
        edge = None if r['base'] is None else ((r['line'] - r['base']) if back else (r['base'] - r['line']))
    else:
        if r['tot'] is None or not r.get('ou'):
            return None
        over = lst in ('over', 'due_over')
        res = 'P' if r['ou'] == 'P' else ('W' if (r['ou'] == 'O') == over else 'L')
        price = r['po'] if over else r['pu']
        agree = None if r['btot'] is None else ((r['tot'] > r['btot']) if over else (r['tot'] < r['btot']))
        edge = None if r['btot'] is None else ((r['btot'] - r['tot']) if over else (r['tot'] - r['btot']))
    u = pay(price) if res == 'W' else (-1.0 if res == 'L' else 0.0)
    return res, round(u, 2), agree, (round(edge, 1) if edge is not None else None)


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


def backtest(key, rs, s):
    """Every past day, every list: the spots the rules gave from the games before that day, graded."""
    teams = by_team([r for r in rs if r['final']])
    out = defaultdict(lambda: defaultdict(list))
    recent = []
    for (season, team), xs in teams.items():
        xs.sort(key=lambda r: (r['d'], r['st'] or ''))
        for i, r in enumerate(xs):
            past = [x for x in xs[:i] if x.get('ats') or x.get('ou')]
            if not past:
                continue
            for lst in flags(profile(past), s, key):
                g = grade({'list': lst}, r)
                if g:
                    out[lst][season].append(g)
                    recent.append((r['d'], lst, g))
    res = {lst: {season: tally(v) for season, v in sorted(out[lst].items())} for lst in LISTS}
    last = max((d for d, _, _ in recent), default=None)
    if last:
        cut = (datetime.fromisoformat(last) - timedelta(days=30)).date().isoformat()
        for lst in LISTS:
            res[lst]['last 30 days'] = tally([g for d, l, g in recent if l == lst and d > cut])
    return res


THRESH = (1, 2, 3, 4)


def angles(key, rs):
    """Every game, no list: bet the side or total whenever the halftime number is N+ points better than the baseline
    (Chris, Dec 20). {market: {N: {season: [w, l, u]}}}; market side | over | under."""
    out = {m: {n: defaultdict(lambda: [0, 0, 0.0]) for n in THRESH} for m in ('side', 'over', 'under')}
    for r in rs:
        if not r['final']:
            continue
        cand = []
        if r['real'] and r['base'] is not None and r.get('ats'):
            cand.append(('side', 'back', r['line'] - r['base']))
        if r['side'] == 'home' and r['tot'] is not None and r['btot'] is not None and r.get('ou'):
            cand += [('over', 'over', r['btot'] - r['tot']), ('under', 'under', r['tot'] - r['btot'])]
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
        out[slug] = [v.get('short') or v.get('name') or slug, v.get('code') or slug[:4].upper()]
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
            out.append({k: r[k] for k in ('d', 'st', 'id', 'team', 'opp', 'ha', 'gline', 'gtot', 'line1h', 'tot1h', 'base', 'btot')})
    out.sort(key=lambda x: x['st'] or '')
    return out


def build_sport(key, now=None):
    now = now or datetime.now(timezone.utc)
    s = settings()
    rs = rows(key, now.astimezone(ET).date())
    if not rs:
        return None
    spots, prof = today_spots(key, rs, s, now)
    doc = {'sport': key, 'label': LABEL[key], 'built': now.isoformat(timespec='minutes'),
           'day': now.astimezone(ET).date().isoformat(), 'weekly': key in WEEKLY, 'settings': s,
           'lists': LIST_NAME, 'spots': spots, 'profiles': prof, 'names': names(key),
           'backtest': backtest(key, rs, s), 'log': log_update(key, spots, rs, now),
           'angles': angles(key, rs), 'leaders': leaders(key, rs), 'live': live_slate(key, rs, now),
           'games': {'final': sum(1 for r in rs if r['final']) // 2,
                     'real_line': sum(1 for r in rs if r['final'] and r['real']) // 2}}
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, f'{key}.json'), 'w', encoding='utf-8') as fh:
        json.dump(doc, fh, separators=(',', ':'))
    return len(spots)


def build(now=None):
    """Every sport with a 2nd-half line, in season or not (the backtest still reads); one never stops the rest."""
    out = {}
    for key in SPORTS:
        try:
            out[key] = build_sport(key, now)
        except Exception as e:   # noqa: BLE001
            out[key] = f'skipped ({e!r})'
    return out


if __name__ == '__main__':
    print(build())
