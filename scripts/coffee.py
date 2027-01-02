"""The Cup of Coffee report (Chris, Dec 30-31: "an internal cup of coffee report for myself from a betting perspective"):
admin's Dashboard, never the public site.

Last night (our picks, Best Bets, parlays, line moves, live betting, outliers), what's hot or due, and today: the games
where the signals agree, the tracked moves, outliers, rest, the day of the week and streaks. Every number is worked out
here from the finals and the closing lines; nothing here changes a pick.

Outliers (OUT, tested Dec 31 on three seasons; the records are recounted every build):
  - College Basketball total 10+ above a team's usual AND its season high: Over;
  - 10+ above a team's usual but NOT its season high (the team has seen it before): Under;
  - NBA favorite laying 12+ more than its usual number: the favorite;
  - College Football total under the season low of both teams: Under;
  - NFL favorite laying 8+ more than its usual number: the favorite.

Written to premium/second_half/coffee.json (the private repo), read through the Worker's /second/get, sport "coffee".
"""
import json
import os
import re
import sys
from collections import defaultdict
from datetime import date as Date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sports  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ET = ZoneInfo('America/New_York')
PREM = os.path.join(ROOT, 'premium')
OUT_FILE = os.path.join(PREM, 'second_half', 'coffee.json')
SEG = {'1q': '1st Quarter', '1h': '1st Half', '1p': '1st Period', '1i': '1st Inning', 'f5': 'First 5', '2h': '2nd Half', 'game': 'Game'}
FIRST = {'nba': ('1q', '1h'), 'wnba': ('1q', '1h'), 'nfl': ('1q', '1h'), 'ncaaf': ('1q', '1h'), 'ncaab': ('1h',), 'nhl': ('1p',), 'mlb': ('1i', 'f5')}
DAILY = ('nba', 'nhl', 'ncaab', 'wnba')
TYPES = {'anchor': 'Anchor (2 teams)', 'trifecta': 'Trifecta (3 teams)', '10xer': '10xer (4 teams)', 'script': 'Game Script (same game)', 'wheel': 'Wheel (round robin)'}
OUT = [   # key, sport, words, the bet
    ('ncaab-high', 'ncaab', 'Total 10+ above a team\'s usual, and its season high', 'Over'),
    ('ncaab-seen', 'ncaab', 'Total 10+ above a team\'s usual, but not its season high', 'Under'),
    ('nba-fav', 'nba', 'Favorite laying 12+ more than its usual number', 'Favorite'),
    ('ncaaf-low', 'ncaaf', 'Total below the season low of both teams', 'Under'),
    ('nfl-fav', 'nfl', 'Favorite laying 8+ more than its usual number', 'Favorite'),
]


def read(path, default=None):
    try:
        with open(path, encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def pay(p):
    p = p if isinstance(p, (int, float)) and p else -110
    return p / 100 if p > 0 else 100 / -p


def add(t, r, p=None, u=None):
    """Count a W / L / P into [w, l, p, units]."""
    t['WLP'.index(r)] += 1
    t[3] = round(t[3] + (u if u is not None else pay(p) if r == 'W' else -1.0 if r == 'L' else 0.0), 2)


def day_of(g):
    return datetime.fromisoformat(g['start'].replace('Z', '+00:00')).astimezone(ET).date()


def games_of(doc):
    """Every game once, oldest first, whatever shape the file keeps them in. A game that sits in the file twice (Dec 30:
    Akron at UMass, a final and a copy that never started) keeps the final."""
    raw, flat = (doc or {}).get('games') or [], []
    for x in (raw.values() if isinstance(raw, dict) else raw):
        if isinstance(x, dict):
            flat.append(x)
        elif isinstance(x, (list, tuple)):
            for y in x:
                flat += [z for z in y if isinstance(z, dict)] if isinstance(y, list) else [y] if isinstance(y, dict) else []
    by = {}
    for g in flat:
        if not g.get('start') or not g.get('away') or not g.get('home'):
            continue
        k = (g['away'], g['home'], str(day_of(g)))
        if k not in by or (g.get('state') == 'final' and by[k].get('state') != 'final'):
            by[k] = g
    return sorted(by.values(), key=lambda g: g['start'])


def lines(g, seg):
    return ((g.get('fo') if seg in ('game', '2h') else g.get('odds')) or {}).get(seg) or {}


def result(g, seg):
    return ((g.get('fr') if seg in ('game', '2h') else g.get('res')) or {}).get(seg) or {}


def of_team(g, t, seg, mk):
    """The team's result: 'su' / 'ats' W L P, 'tot' O U P; None without a line."""
    r = result(g, seg)
    if mk == 'tot':
        return r.get('tot')
    v = r.get(mk)
    if v == 'T':
        v = 'P'
    return v if v is None or g['away'] == t else {'W': 'L', 'L': 'W'}.get(v, v)


class Sport:
    def __init__(self, sp, today):
        self.key, self.slug, self.label = sp['key'], sp['slug'], sports.seo_name(sp) if hasattr(sports, 'seo_name') else sp['label']
        d = read(os.path.join(ROOT, self.slug, 'sport.json' if self.key == 'nhl' else 'data.json'), {}) or {}
        self.teams = d.get('teams') or {}
        self.games = games_of(d)
        self.other = {g[k]: g.get(k + 'Name') for g in self.games for k in ('away', 'home') if g[k] not in self.teams and g.get(k + 'Name')}
        self.final = [g for g in self.games if g.get('state') == 'final' and day_of(g) < today + timedelta(days=1)]
        self.today = [g for g in self.games if day_of(g) == today and g.get('state') not in ('postponed', 'canceled')
                      and (g.get('odds') or (g.get('fo') or {}).get('game')) and (self.key not in sports.MIN_BOOKS or (g.get('nb') or 0) >= 2)]
        self.past = defaultdict(list)
        for g in self.final:
            self.past[g['away']].append(g)
            self.past[g['home']].append(g)

    def name(self, t):
        x = self.teams.get(t) or {}
        return x.get('short') or x.get('name') or self.other.get(t) or str(t).replace('-', ' ').title()

    def match(self, g):
        return f"{self.name(g['away'])} at {self.name(g['home'])}"


def when(g):
    return datetime.fromisoformat(g['start'].replace('Z', '+00:00')).astimezone(ET).strftime('%I:%M %p').lstrip('0')


# ------------------------------------------------------------------ last night
def picks_part(yday):
    import picks_v2
    log = (read(picks_v2.log_path(), {}) or {}).get('picks') or {}
    log = list(log.values()) if isinstance(log, dict) else log
    try:
        import picks_pages
    except Exception:   # noqa: BLE001
        picks_pages = None
    week = (Date.fromisoformat(yday) - timedelta(days=6)).isoformat()
    T, by, per = {'day': [0, 0, 0, 0.0], 'week': [0, 0, 0, 0.0], 'season': [0, 0, 0, 0.0]}, defaultdict(lambda: [0, 0, 0, 0.0]), defaultdict(lambda: [0, 0, 0, 0.0])
    for p in log:
        r = p.get('status')
        if r not in ('W', 'L', 'P'):
            continue
        add(T['season'], r, p.get('price'))
        if week <= p['date'] <= yday:
            add(T['week'], r, p.get('price'))
        if p['date'] == yday:
            add(T['day'], r, p.get('price'))
            add(by[p['sport']], r, p.get('price'))
            if picks_pages:
                try:
                    tags = list(picks_pages.personas(p)) + (['stacked'] if picks_pages.stacked(p) else [])
                except Exception:   # noqa: BLE001 - an old pick without the fields
                    tags = []
                for k in tags:
                    add(per[k], r, p.get('price'))
    return dict(T, sports=dict(by), personas=dict(per)), {p.get('id'): p for p in log}


def best_part(yday):
    import best_bets
    t, rows = [0, 0, 0, 0.0], []
    for a in best_bets.load():
        if a.get('status') == 'live' and a.get('date') == yday:
            for b, r, u in best_bets.graded(a):
                if r:
                    add(t, r, u=u)
                    rows.append([a.get('headline', '').split(' Best Bets')[0].split(':')[-1].strip()[:60], r])
    return {'day': t, 'rows': rows}


def parlay_result(card, log):
    """('W' | 'L' | 'P', units at 1 unit) for a saved parlay, None until every leg that matters is graded. A pushed or voided
    leg drops out and the price is worked out again without it. The Wheel: 26 tickets, 1 unit split evenly across them."""
    st = []
    for l in card.get('legs') or []:
        s = (log.get(l.get('id')) or {}).get('status')
        st.append((s if s in ('W', 'L') else 'P' if s in ('P', 'NA', 'V', 'void') else None, 1 + pay(l.get('price'))))
    if not st:
        return None
    if card.get('type') == 'wheel':
        if any(s is None for s, _ in st):
            return None
        import itertools
        back = 0.0
        for n in range(2, len(st) + 1):
            for c in itertools.combinations(st, n):
                if not any(s == 'L' for s, _ in c):
                    d = 1.0
                    for s, x in c:
                        d *= x if s == 'W' else 1.0
                    back += d
        n = 2 ** len(st) - 1 - len(st)
        u = round((back - n) / n, 2)
        return ('W' if u > 0 else 'L' if u < 0 else 'P'), u
    if any(s == 'L' for s, _ in st):
        return 'L', -1.0
    if any(s is None for s, _ in st):
        return None
    d = 1.0
    for s, x in st:
        d *= x if s == 'W' else 1.0
    return ('W', round(d - 1, 2)) if d > 1 else ('P', 0.0)


def parlays_part(yday, log):
    """Every parlay the site posted (the All set; the persona sets are the same picks filtered), graded at the posted prices."""
    base = os.path.join(PREM, 'parlays')
    if not os.path.isdir(base):
        return None
    tot, day, by, open_, first, seen = [0, 0, 0, 0.0], [0, 0, 0, 0.0], defaultdict(lambda: [0, 0, 0, 0.0]), 0, None, set()
    hits = []
    for key in sorted(os.listdir(base)):
        d = os.path.join(base, key)
        if not os.path.isdir(d):
            continue
        for f in sorted(os.listdir(d)):
            if len(f) != 15 or not f.endswith('.json'):
                continue
            dd = f[:10]
            if dd > yday:
                continue
            for t, cards in (((read(os.path.join(d, f), {}) or {}).get('sets') or {}).get('all') or {}).items():
                for c in cards:
                    k = (dd, t, tuple(sorted(str(l.get('id')) for l in c.get('legs') or [])))
                    if k in seen:   # the same ticket on a sport's page and the multi-sport page counts once
                        continue
                    seen.add(k)
                    r = parlay_result(dict(c, type=t), log)
                    if not r:
                        open_ += 1
                        continue
                    first = min(first or dd, dd)
                    add(tot, r[0], u=r[1])
                    add(by[t], r[0], u=r[1])
                    if dd == yday:
                        add(day, r[0], u=r[1])
                        if r[0] == 'W' and t != 'wheel':
                            hits.append({'type': TYPES.get(t, t), 'price': c.get('price'), 'legs': [l.get('label') for l in c.get('legs') or []]})
    return {'since': first, 'all': tot, 'day': day, 'types': [[TYPES[t], by[t]] for t in TYPES if t in by], 'open': open_,
            'hits': sorted(hits, key=lambda h: -(h['price'] or 0))[:4]}


def moves_part(yday, mv):
    """Yesterday's moves by market (5+ graded), the first four, and the ones on the board now."""
    rows = []
    for k, s in (mv.get('sports') or {}).items():
        for m, a in ((s.get('days') or {}).get(yday) or {}).items():
            if a[0] + a[1] >= 5:
                seg, mk = m.split('|')
                fo = a[0] >= a[1]
                rows.append({'sport': k, 'seg': SEG.get(seg, seg), 'mk': mk, 'do': 'Follow' if fo else 'Fade',
                             'rec': [a[0], a[1], a[2], a[3]] if fo else [a[1], a[0], a[2], a[4]]})
    rows.sort(key=lambda r: -abs(r['rec'][0] - r['rec'][1]))
    four = [0, 0, 0]
    for t in mv.get('signals') or []:
        for r in t.get('log') or []:
            if r.get('d') == yday and r.get('res') in ('W', 'L', 'P'):
                four['WLP'.index(r['res'])] += 1
    now = [{'name': t['name'], 'sport': t['sport'], 'game': r.get('game'), 'bet': r.get('bet'), 'price': r.get('price'), 'st': r.get('st')}
           for t in mv.get('signals') or [] for r in t.get('now') or []]
    return {'rows': rows[:6], 'four': four, 'now': now}


def live_part(yday):
    d = read(os.path.join(PREM, 'second_half', 'halftime_results.json'))
    if not d:
        return None
    by, day, rows = defaultdict(lambda: [0, 0, 0, 0.0]), [0, 0, 0, 0.0], []
    for p in d.get('plays') or []:
        if p.get('day') == yday and p.get('res'):
            add(by[p.get('sport')], p['res'], u=p.get('u') or 0)
            add(day, p['res'], u=p.get('u') or 0)
            rows.append([p.get('game'), p.get('market'), p.get('side'), p.get('line'), p['res']])
    return {'day': day, 'sports': dict(by), 'week': (d.get('windows') or {}).get('last 7 days'), 'season': (d.get('windows') or {}).get('season'),
            'by_sport': d.get('by_sport') or {}, 'rows': rows}


# ------------------------------------------------------------------ hot or due
def due_part(S):
    """Each first segment and game market's last 7 game days against its season: the ones 8+ points off (20+ decided), and runs of 4+ days."""
    out = []
    for sp in S:
        doc = read(os.path.join(ROOT, sp.slug, 'due.json'), {}) or {}
        prem = read(os.path.join(PREM, sp.slug, 'due.json'))
        doc = prem or doc
        cur = next((x for x in doc.get('seasons') or [] if x.get('cur')), None)
        if not cur or doc.get('weekly'):
            continue
        name = {(g['k'], m['id']): (g['label'], m) for g in doc.get('segs') or [] for m in g.get('m') or []}
        for seg, ms in (cur.get('c') or {}).items():
            for mid, x in ms.items():
                if (seg, mid) not in name or not isinstance(x, dict) or not x.get('d'):
                    continue
                if mid == 'ot':   # how often games go to overtime (Chris, Jan 1: "I don't need to know that")
                    continue
                if mid.endswith('_ml') and sp.key != 'nhl':   # favorites win most games: a run of them says nothing
                    continue
                lab, m = name[(seg, mid)]
                days = sorted(x['d'].items())
                last = [sum(v[i] for _, v in days[-7:]) for i in (0, 1)]
                tot = [sum(v[i] for _, v in days) for i in (0, 1)]
                if sum(last) < 20 or sum(tot) < 60:
                    continue
                a, b = 100 * last[0] / sum(last), 100 * tot[0] / sum(tot)
                run, side = 0, None
                for _, v in reversed(days):
                    w = None if v[0] == v[1] else v[0] > v[1]
                    if w is None or (side is not None and w != side):
                        break
                    side, run = w, run + 1
                gap = a - b
                if abs(gap) < 8 and run < 4:
                    continue
                hot = (gap > 0) if abs(gap) >= 8 else side
                i = 0 if hot else 1
                out.append({'sport': sp.key, 'seg': lab, 'k': seg, 'm': mid, 'hot': m['a'] if hot else m['b'], 'due': m['b'] if hot else m['a'], 'name': m.get('s') or '',
                            'last': [last[i], last[1 - i]], 'season': [tot[i], tot[1 - i]], 'run': run if side == hot else 0, 'gap': round(abs(gap), 1),
                            'day': [days[-1][1][i], days[-1][1][1 - i]] if days else None})
    return sorted(out, key=lambda r: (-r['gap'] - 2 * r['run']))[:10]


# ------------------------------------------------------------------ after overtime, after a shutout
REGULAR = {'nba': 4, 'wnba': 4, 'nfl': 4, 'ncaaf': 4, 'ncaab': 2, 'nhl': 3}
AFTER = {'ot': 'After an overtime game', 'so': 'After getting shut out', 'so_by': 'After shutting someone out'}


def after_tags(key, g, home):
    """What a team comes off of: overtime in any sport, a shutout in football."""
    sc = result(g, 'game').get('sc') or [g.get('as'), g.get('hs')]
    out = ['ot'] if g.get('ot') or 'OT' in (g.get('detail') or '') or len(g.get('als') or []) > REGULAR.get(key, 99) else []
    if key in ('nfl', 'ncaaf') and None not in sc:
        out += (['so'] if sc[home] == 0 else []) + (['so_by'] if sc[1 - home] == 0 else [])
    return out


def after_part(S, today):
    """Chris, Jan 1: "what a team does after an overtime game... shutouts in the NFL... the last 3 years". Each team's next
    game, three seasons: the spread and the total (game and first half / period), all of them and with no day off; a total
    counts once a game. `held`: 40+ bets and up in every season. And the teams in the spot today (football: the next 7 days)."""
    rows, now, have = [], [], {sp.key: sp for sp in S}
    for conf in sports.SPORTS:
        key = conf['key']
        if key not in REGULAR or not (key in have or key in ('nfl', 'ncaaf') and conf.get('launched')):
            continue
        sp = have.get(key) or Sport(conf, today)
        d = os.path.join(ROOT, sp.slug)
        files = sorted(f for f in os.listdir(d) if re.fullmatch(r'history-20\d\d\.json', f)) + ['history-games.json' if key == 'nhl' else 'history.json']
        first = '1p' if key == 'nhl' else '1h'
        rec, seen = defaultdict(lambda: defaultdict(lambda: [0, 0, 0, 0.0])), set()
        for n, games in enumerate([games_of(read(os.path.join(d, f))) for f in files] + [sp.games]):
            last = {}
            for g in games:
                if g.get('state') in ('postponed', 'canceled'):
                    continue
                for home, t in enumerate((g['away'], g['home'])):
                    was = last.get(t)
                    tags = after_tags(key, *was) if was else []
                    gap = (day_of(g) - day_of(was[0])).days if was else None
                    if g.get('state') == 'final':
                        for tag in tags:
                            for spot in ('all',) + (('next day',) if gap <= 1 and key not in ('nfl', 'ncaaf') else ()):
                                for seg in ('game', first):
                                    r = result(g, seg)
                                    u = r.get('u') or {}
                                    v = of_team(g, t, seg, 'ats')
                                    if v in ('W', 'L', 'P') and not (key == 'nhl' and seg == first):
                                        add(rec[(tag, spot, seg, 'ats')][n], v, u=(u.get('ats') or [0, 0])[home])
                                    v, once = r.get('tot'), (n, str(g.get('id')), tag, spot, seg)
                                    if v in ('O', 'U', 'P') and once not in seen:
                                        seen.add(once)
                                        x = u.get('tot') or [0, 0]
                                        add(rec[(tag, spot, seg, 'over')][n], {'O': 'W', 'U': 'L'}.get(v, 'P'), u=x[0])
                                        add(rec[(tag, spot, seg, 'under')][n], {'O': 'L', 'U': 'W'}.get(v, 'P'), u=x[1])
                    elif games is sp.games and tags and g.get('state') in ('pre', None) and 0 <= (day_of(g) - today).days <= (6 if key in ('nfl', 'ncaaf') else 0):
                        b = was[0]
                        sc = result(b, 'game').get('sc') or [b.get('as'), b.get('hs')]
                        foe = b['away'] if b['home'] == t else b['home']
                        me, op = (sc[1], sc[0]) if b['home'] == t else (sc[0], sc[1])
                        for tag in tags:
                            now.append({'sport': key, 'kind': tag, 'team': sp.name(t), 'ha': ('vs' if home or g.get('neutral') else 'at'), 'opp': sp.name(g['away'] if home else g['home']),
                                        'st': g['start'], 'when': (day_of(g).strftime('%a, ') if day_of(g) != today else '') + when(g), 'next': gap <= 1,
                                        'last': f"{'beat' if me > op else 'lost to'} {sp.name(foe)} {max(me, op)}-{min(me, op)}{' in overtime' if tag == 'ot' else ''} {day_of(b).strftime('%b')} {day_of(b).day}"})
                    if g.get('state') == 'final':
                        last[t] = (g, home)
        def total(k):
            xs = list(rec[k].values()) if k in rec else []
            return [round(sum(x[i] for x in xs), 2) for i in range(4)], sum(x[3] > 0 for x in xs), len(xs)
        for tag in AFTER:
            for spot in ('all', 'next day'):
                lines_ = []
                for seg in ('game', first):
                    for mk in ('ats', 'over'):
                        m = mk
                        t, up, of = total((tag, spot, seg, mk))
                        if mk == 'over' and t[1] > t[0]:
                            m = 'under'
                            t, up, of = total((tag, spot, seg, 'under'))
                        if t[0] + t[1]:
                            lines_.append({'seg': seg, 'mk': m, 'rec': t, 'up': up, 'of': of, 'held': of >= 3 and up == of and t[0] + t[1] >= 40})
                if lines_:
                    rows.append({'sport': key, 'kind': tag, 'spot': spot, 'lines': lines_})
    return {'rows': rows, 'now': sorted(now, key=lambda r: r['st'])}


# ------------------------------------------------------------------ outliers
def outliers_of(key, games):
    """Walk a season forward: [(rule, game, bet side, line, price, note)] from what each team had seen before that game."""
    need = 5 if key in ('nfl', 'ncaaf') else 6
    tot, spr, out = defaultdict(list), defaultdict(list), []
    for g in games:
        o = lines(g, 'game')
        T, h = o.get('total') or {}, (o.get('ats') or {}).get('home') or {}
        a = (o.get('ats') or {}).get('away') or {}
        t, L, aw, ho = T.get('line'), h.get('line'), g['away'], g['home']
        if t is not None and key in ('ncaab', 'ncaaf') and len(tot[aw]) >= need and len(tot[ho]) >= need:
            dv = [(t - sum(tot[x]) / len(tot[x]), x) for x in (aw, ho)]
            top = max(dv)
            if key == 'ncaab' and top[0] >= 10:
                high = any(t > max(tot[x]) for x in (aw, ho))
                out.append(('ncaab-high' if high else 'ncaab-seen', g, 'over' if high else 'under', t, T.get('over' if high else 'under'), [top[1], round(top[0], 1)]))
            if key == 'ncaaf' and all(t < min(tot[x]) for x in (aw, ho)) and max(d for d, _ in dv) <= -5:
                out.append(('ncaaf-low', g, 'under', t, T.get('under'), [min(dv)[1], round(min(dv)[0], 1)]))
        if L is not None and key in ('nba', 'nfl'):
            side, ln, x, pr = ('home', L, ho, h.get('price')) if L < 0 else ('away', -L, aw, a.get('price'))
            if ln < 0 and len(spr[x]) >= need:
                more = sum(spr[x]) / len(spr[x]) - ln
                if more >= (12 if key == 'nba' else 8):
                    out.append((f'{key}-fav', g, side, ln, pr, [x, round(more, 1)]))
        if g.get('state') == 'final':
            if t is not None:
                tot[aw].append(t)
                tot[ho].append(t)
            if L is not None:
                spr[ho].append(L)
                spr[aw].append(-L)
    return out


def grade(g, side, line):
    sc = result(g, 'game').get('sc')
    if g.get('state') != 'final' or not sc:
        return None
    v = {'over': sc[0] + sc[1] - line, 'under': line - sc[0] - sc[1], 'home': sc[1] + line - sc[0], 'away': sc[0] + line - sc[1]}[side]
    return 'P' if v == 0 else 'W' if v > 0 else 'L'


def outliers_part(S, yday, today):
    rec, per, day, now, last = defaultdict(lambda: [0, 0, 0, 0.0]), defaultdict(dict), [], [], [0, 0, 0, 0.0]
    for sp in S:
        if sp.key not in {o[1] for o in OUT}:
            continue
        for f in ('history-2025.json', 'history.json', None):
            gs = sp.games if f is None else games_of(read(os.path.join(ROOT, sp.slug, f)))
            for rule, g, side, line, price, note in outliers_of(sp.key, gs):
                r = grade(g, side, line)
                row = {'rule': rule, 'sport': sp.key, 'game': sp.match(g), 'time': when(g), 'st': g['start'], 'side': side, 'price': price,
                       'bet': (f'{side.title()} {line:g}' if side in ('over', 'under') else f'{sp.name(g[side])} {line:+g}'), 'why': [sp.name(note[0]), note[1]], 'id': str(g.get('id'))}
                if r:
                    add(rec[rule], r, price)
                    add(per[rule].setdefault(f or 'now', [0, 0, 0, 0.0]), r, price)
                    if f is None and str(day_of(g)) == yday:
                        add(last, r, price)
                        day.append(dict(row, res=r, score=result(g, 'game').get('sc')))
                elif f is None and day_of(g) == today and g.get('state') in ('pre', None):
                    now.append(row)
    rules = [{'key': k, 'sport': s, 'text': t, 'bet': b, 'rec': rec[k], 'up': sum(1 for x in per[k].values() if x[3] > 0), 'of': len(per[k])} for k, s, t, b in OUT if k in rec]
    return {'rules': rules, 'day': day, 'tally': last, 'now': sorted(now, key=lambda r: r['st'])}


# ------------------------------------------------------------------ today
def split(sp, t, keep):
    """{'su', 'ats', 'tot', 'first'} [w, l] over the team's games `keep` picks (tot: Over, Under)."""
    out = {}
    first = FIRST.get(sp.key, ('game',))[-1]
    gs = sp.past[t]
    for name, seg, mk in (('su', 'game', 'su'), ('ats', 'game', 'ats'), ('tot', 'game', 'tot'), ('fats', first, 'ats' if sp.key != 'nhl' else 'su'), ('ftot', first, 'tot')):
        xs = [of_team(g, t, seg, mk) for i, g in enumerate(gs) if keep(i, g, gs)]
        out[name] = [sum(x in ('W', 'O') for x in xs), sum(x in ('L', 'U') for x in xs)]
    return out


def rest_part(S, today):
    rows = []
    for sp in S:
        if sp.key not in DAILY:
            continue
        for g in sp.today:
            off = {}
            for t in (g['away'], g['home']):
                off[t] = (today - day_of(sp.past[t][-1])).days - 1 if sp.past[t] else None
            for t, o in ((g['away'], g['home']), (g['home'], g['away'])):
                if off[t] == 0:
                    r = split(sp, t, lambda i, x, gs: i > 0 and (day_of(x) - day_of(gs[i - 1])).days == 1)
                    kind = 'No rest'
                elif sp.key in ('nba', 'nhl') and (off[t] or 0) >= 3 and (off[o] or 0) < off[t]:
                    r = split(sp, t, lambda i, x, gs: i > 0 and (day_of(x) - day_of(gs[i - 1])).days >= 4)
                    kind = f'{off[t]} days off'
                else:
                    continue
                rows.append({'sport': sp.key, 'team': sp.name(t), 'opp': sp.name(o), 'ha': 'at' if t == g['away'] else 'vs', 'time': when(g), 'kind': kind,
                             'both': off[o] == 0 and off[t] == 0, 'rec': r, 'id': str(g.get('id')), 'st': g['start']})
    return sorted(rows, key=lambda r: (DAILY.index(r['sport']), r['st']))[:24]


def dow_part(S, today):
    best, worst = [], []
    for sp in S:
        if sp.key not in DAILY:
            continue
        for g in sp.today:
            for t in (g['away'], g['home']):
                r = split(sp, t, lambda i, x, gs: day_of(x).weekday() == today.weekday())
                for k, words in (('su', 'straight up'), ('ats', 'puck line' if sp.key == 'nhl' else 'against the spread'), ('tot', 'to the Over')):
                    w, l = r[k]
                    if w + l < 5:
                        continue
                    p = w / (w + l)
                    row = {'sport': sp.key, 'team': sp.name(t), 'rec': [w, l], 'what': words, 'game': sp.match(g), 'time': when(g), 'k': k}
                    if p >= 0.8:
                        best.append(row)
                    elif p <= 0.2:
                        worst.append(dict(row, what='to the Under', rec=[l, w]) if k == 'tot' else row)
    best = best + [r for r in worst if r['k'] == 'tot']
    worst = [r for r in worst if r['k'] != 'tot']
    big = lambda r: (-(r['rec'][0] + r['rec'][1]), r['team'])   # noqa: E731
    return {'day': today.strftime('%A'), 'best': sorted(best, key=big)[:8], 'worst': sorted(worst, key=big)[:8]}


def hour(g):
    return datetime.fromisoformat(g['start'].replace('Z', '+00:00')).astimezone(ET).hour


def early_part(S):
    """Afternoon games (Chris, Dec 31: "5 NHL afternoon games today, 4 in the NBA... what teams do in afternoons"): the count per
    sport before 5 PM ET, the league's afternoon Over and favorites this season, and the teams at 75%+ or 25% and under (5+ games)."""
    out = []
    for sp in S:
        if sp.key not in DAILY:
            continue
        gs = [g for g in sp.today if hour(g) < 17]
        if not gs:
            continue
        old = [g for g in sp.final if hour(g) < 17]
        first = FIRST[sp.key][-1]
        lg = {}
        for name, seg in (('first', first), ('game', 'game')):
            xs = [result(g, seg).get('tot') for g in old]
            lg[name] = [xs.count('O'), xs.count('U')]
        good, bad = [], []
        for g in gs:
            for t in (g['away'], g['home']):
                r = split(sp, t, lambda i, x, _: hour(x) < 17)
                for k, w in (('su', 'straight up'), ('ats', 'puck line' if sp.key == 'nhl' else 'against the spread'), ('tot', 'to the Over'),
                             ('ftot', f'to the Over, {SEG[first]}')):
                    a, b = r[k]
                    if a + b < 5 or (sp.key == 'ncaab' and k == 'su'):
                        continue
                    row = {'team': sp.name(t), 'rec': [a, b], 'what': w, 'game': sp.match(g), 'time': when(g), 'n': a + b}
                    if a / (a + b) >= 0.75:
                        good.append(row)
                    elif a / (a + b) <= 0.25:
                        if k in ('tot', 'ftot'):
                            good.append(dict(row, rec=[b, a], what=w.replace('Over', 'Under')))
                        else:
                            bad.append(row)
        big = lambda r: (-r['rec'][0] / sum(r['rec']) if r in good else r['rec'][0] / sum(r['rec']), -r['n'])   # noqa: E731
        out.append({'sport': sp.key, 'n': len(gs), 'of': len(sp.today), 'seg': SEG[first], 'league': lg,
                    'good': sorted(good, key=big)[:5], 'bad': sorted(bad, key=big)[:4]})
    return out


def streaks_of(sp, t):
    """[(n, side, words, seg, mk)] the team's running streaks of 6+ (a push or a game with no line ends the count)."""
    out = []
    for seg in FIRST.get(sp.key, ()) + ('game',):
        for mk in ('su', 'ats', 'tot'):
            n, s = 0, None
            for g in reversed(sp.past[t]):
                r = of_team(g, t, seg, mk)
                if r not in ('W', 'L', 'O', 'U') or (s and r != s):
                    break
                s, n = r, n + 1
            if n >= 6:
                w = {'O': 'Over', 'U': 'Under'}.get(s) or {('su', 'W'): 'won', ('su', 'L'): 'lost', ('ats', 'W'): 'covered', ('ats', 'L'): 'failed to cover'}[(mk, s)]
                out.append((n, s, w, seg, mk))
    return out


def streaks_part(S):
    rows, seen = [], set()
    for sp in S:
        for g in sp.today:
            for t in (g['away'], g['home']):
                for n, s, w, seg, mk in streaks_of(sp, t):
                    if sp.key == 'ncaab' and mk == 'su':   # a school beating small teams every week isn't news
                        continue
                    rows.append({'sport': sp.key, 'team': sp.name(t), 'n': n, 'what': w, 'seg': SEG[seg], 'mk': mk, 'game': sp.match(g), 'time': when(g), 't': t})
    out = []
    for r in sorted(rows, key=lambda r: -r['n']):
        if (r['sport'], r['t'], r['mk']) in seen:
            continue
        seen.add((r['sport'], r['t'], r['mk']))
        out.append(r)
    return out[:9]


def agree_part(S, outl, mv, dow_day):
    """Games with 2+ different kinds of evidence on one side, most first (nothing on the other side when it's 2): an outlier, a tracked move, a streak, the weekday, no rest."""
    names = defaultdict(dict)
    marks = defaultdict(lambda: defaultdict(list))

    def put(sp, g, side, kind, text):
        if kind not in [k for k, _ in marks[(sp.key, str(g.get('id')))][side]]:
            marks[(sp.key, str(g.get('id')))][side].append((kind, text))
        names[(sp.key, str(g.get('id')))] = {'sport': sp.key, 'game': sp.match(g), 'time': when(g), 'st': g['start'], 'g': g, 'sp': sp}
    out_by = {(r['sport'], r['id']): r for r in outl['now']}
    for sp in S:
        for g in sp.today:
            if g.get('state') not in ('pre', None):
                continue
            o = out_by.get((sp.key, str(g.get('id'))))
            if o:
                put(sp, g, o['side'], 'Outlier', next(x[2] for x in OUT if x[0] == o['rule']))
            for n in mv['now']:
                if n['sport'] == sp.key and n.get('st') and n['st'][:16] == g['start'][:16] and sp.name(g['home']) in (n.get('game') or ''):
                    b = n.get('bet') or ''
                    side = 'over' if b.startswith('Over') else 'under' if b.startswith('Under') else 'home' if b.startswith(sp.name(g['home'])) else 'away'
                    put(sp, g, side, 'Line move', f"{n['name']}: {b}")
            for t, me, ot in ((g['away'], 'away', 'home'), (g['home'], 'home', 'away')):
                for n, s, w, seg, mk in sorted(streaks_of(sp, t), reverse=True):
                    side = 'over' if s == 'O' else 'under' if s == 'U' else me if s == 'W' else ot
                    if mk == 'su' and sp.key != 'nhl':
                        continue
                    put(sp, g, side, 'Streak', f"{sp.name(t)}: {w} {n} straight, {SEG[seg]}")
                if sp.key in DAILY:
                    r = split(sp, t, lambda i, x, gs: day_of(x).weekday() == dow_day)
                    for k, hi, lo in (('ats' if sp.key != 'nhl' else 'su', me, ot), ('tot', 'over', 'under')):
                        w, l = r[k]
                        if w + l >= 5 and (w / (w + l) >= 0.75 or w / (w + l) <= 0.25):
                            up = w > l
                            put(sp, g, hi if up else lo, 'Day of week', f"{sp.name(t)} on {Date(2024, 1, 1 + dow_day).strftime('%A')}s: " + (f'{max(w, l)}-{min(w, l)} to the {"Over" if up else "Under"}' if k == 'tot' else f'{w}-{l}' + ('' if sp.key == 'nhl' else ' against the spread')))
                    if sp.past[t] and (day_of(g) - day_of(sp.past[t][-1])).days == 1:
                        r = split(sp, t, lambda i, x, gs: i > 0 and (day_of(x) - day_of(gs[i - 1])).days == 1)
                        w, l = r['ats' if sp.key != 'nhl' else 'su']
                        if w + l >= 4 and (w / (w + l) >= 0.75 or w / (w + l) <= 0.25):
                            put(sp, g, me if w > l else ot, 'Rest', f'{sp.name(t)} on no rest: {w}-{l}' + ('' if sp.key == 'nhl' else ' against the spread'))
    rows = []
    for k, sides in marks.items():
        for side, ev in sides.items():
            against = len(sides.get({'over': 'under', 'under': 'over', 'home': 'away', 'away': 'home'}[side]) or [])
            if len(ev) < 2 or against >= len(ev) - 1:
                continue
            x = names[k]
            o, sp = lines(x['g'], 'game'), x['sp']
            if side in ('over', 'under'):
                ln, pr = (o.get('total') or {}).get('line'), (o.get('total') or {}).get(side)
                bet = f'{side.title()} {ln:g}' if ln is not None else side.title()
            elif sp.key == 'nhl':
                pr, bet = (o.get('ml') or {}).get(side), sp.name(x['g'][side]) + ' moneyline'
            else:
                q = (o.get('ats') or {}).get(side) or {}
                pr, bet = q.get('price'), sp.name(x['g'][side]) + (f" {q['line']:+g}" if q.get('line') is not None else '')
            rows.append({'sport': x['sport'], 'game': x['game'], 'time': x['time'], 'st': x['st'], 'bet': bet, 'price': pr, 'why': [list(e) for e in ev], 'against': against})
    return sorted(rows, key=lambda r: (-len(r['why']) + r['against'], r['st']))[:6]


def turn_part(now, today):
    """Due to turn (Chris, Jan 2): today's teams with a record far from its prices, the furthest off first, a few a sport (scripts/quarters.py)."""
    d = read(os.path.join(PREM, 'second_half', 'quarters.json'))
    if not d or d.get('today') != str(today):
        import quarters
        d = quarters.build(now, False)
    on = lambda r: day_of({'start': (r.get('now') or r)['st']}) == today

    def few(rows):
        got, n = [], defaultdict(int)
        for r in rows:
            n[r['sport']] += 1
            if n[r['sport']] <= 3:
                got.append(r)
        return got
    return {'careful': few([r for r in d['careful'] if on(r)]), 'due': few([r for r in d['due'] if on(r)]), 'ours': [r for r in d['ours']['now'] if on(r)][:12]}


def build(now=None, write=True):
    now = now or datetime.now(timezone.utc)
    today = now.astimezone(ET).date()
    yday = (today - timedelta(days=1)).isoformat()
    out = {'built': now.strftime('%Y-%m-%dT%H:%M:%SZ'), 'day': yday, 'today': today.isoformat(), 'skipped': []}

    def part(name, f, *a):
        try:
            return f(*a)
        except Exception as e:   # noqa: BLE001 - one part never stops the rest
            out['skipped'].append(f'{name}: {e!r}'[:160])
            return None
    S = []
    for sp in sports.SPORTS:
        if sp.get('launched'):
            x = part(sp['key'], Sport, sp, today)
            if x and (x.today or any(str(day_of(g)) == yday for g in x.final[-120:])):
                S.append(x)
    mv = read(os.path.join(PREM, 'second_half', 'linemoves.json'))
    if not mv:
        import move_tracker
        mv = part('moves file', move_tracker.build, now, False) or {}
    got = part('picks', picks_part, yday)
    out['picks'], log = got if got else (None, {})
    out['best'] = part('best bets', best_part, yday)
    out['parlays'] = part('parlays', parlays_part, yday, log)
    out['moves'] = part('moves', moves_part, yday, mv) or {'rows': [], 'four': [0, 0, 0], 'now': []}
    out['live'] = part('live', live_part, yday)
    out['due'] = part('due', due_part, S) or []
    out['turn'] = part('due to turn', turn_part, now, today) or {}
    out['outliers'] = part('outliers', outliers_part, S, yday, today) or {'rules': [], 'day': [], 'tally': [0, 0, 0, 0.0], 'now': []}
    out['after'] = part('after overtime', after_part, S, today) or {'rows': [], 'now': []}
    out['rest'] = part('rest', rest_part, S, today) or []
    out['early'] = part('afternoon games', early_part, S) or []
    out['dow'] = part('day of week', dow_part, S, today)
    out['streaks'] = part('streaks', streaks_part, S) or []
    out['agree'] = part('agree', agree_part, S, out['outliers'], out['moves'], today.weekday()) or []
    out['slate'] = [[sp.key, len(sp.today)] for sp in S if sp.today]
    if write and os.path.isdir(PREM):
        os.makedirs(os.path.dirname(OUT_FILE), exist_ok=True)
        with open(OUT_FILE, 'w', encoding='utf-8') as f:
            json.dump(out, f, separators=(',', ':'))
    return {'agree': len(out['agree']), 'outliers': len(out['outliers']['now']), 'skipped': out['skipped']} if write else out


if __name__ == '__main__':
    print(build())
