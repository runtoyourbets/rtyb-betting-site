"""Sudden Death (Chris, Dec 28: "should I bet team X to win the Super Bowl, or roll the moneyline?"): the future's price
against rolling every winning moneyline, for one-and-done playoffs only: the NFL, the College Football Playoff and March
Madness (never the NBA, NHL or MLB: they play series). Each round's price: the books' own once they post the game, else
our guess: a rating per team from this season's spreads (recent games count more), the bracket played out a few thousand
times, the average win chance in that round turned into a price with the book's cut in it.
Last year's champions: content/tools/champions.json (the closing moneylines we saved; the future's price from the day).
"""
import json
import math
import os
import random
import sys
from collections import defaultdict
from datetime import date as Date, datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import front  # noqa: E402
import sports  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KINDS = {'nfl': 'nfl', 'ncaaf': 'cfp', 'ncaab': 'mm'}   # our sport -> the tournament
NAMES = {'nfl': 'NFL', 'cfp': 'CFP', 'mm': 'March Madness'}
PRIZE = {'nfl': 'Super Bowl', 'cfp': 'National Championship', 'mm': 'National Championship'}
RUNS = {'nfl': 4000, 'cfp': 4000, 'mm': 2000}
SD = {'nfl': 13.0, 'cfp': 15.5, 'mm': 10.8}    # points between a spread and the result: turns a spread into a win chance
HOME = {'nfl': 1.7, 'cfp': 2.5, 'mm': 3.0}
# BetOnline's posted limits (help.betonline.ag, Wagering Limits): futures, then a moneyline that round
LIMIT = {'nfl': (1000, 20000, 'a weekend NFL moneyline'), 'cfp': (1000, 5000, 'a weekend college football moneyline'),
         'mm': (1000, 2000, 'a college basketball moneyline')}


def phi(x):
    return 0.5 * (1 + math.erf(x / 2 ** 0.5))


def implied(a):
    return 100 / (a + 100) if a > 0 else -a / (100 - a)


def payout(a):
    return a / 100 if a > 0 else 100 / -a


def american(p):
    """A win chance as a price, the book's cut in it."""
    p = min(0.99, max(0.01, p + 0.05 * p * (1 - p)))
    v = max(100, 100 * p / (1 - p) if p >= 0.5 else 100 * (1 - p) / p)
    v = int(round(v / 5) * 5 if v < 1000 else round(v / 50) * 50)
    return -v if p >= 0.5 and v != 100 else v


def games_of(doc):
    out = []
    for v in (doc.get('games') or {}).values() if isinstance(doc.get('games'), dict) else []:
        out += v
    return out


def game_ml(x):
    m = (((x.get('fo') or {}).get('game') or {}).get('ml')) or {}
    a, h = m.get('away'), m.get('home')
    return (a, h) if isinstance(a, (int, float)) and isinstance(h, (int, float)) else None


def ratings(games, hfa, today):
    """{team: points better than average} fitted to the game spreads; a game's weight halves every 5 weeks."""
    ob = []
    for x in games:
        try:
            line = x['fo']['game']['ats']['home']['line']
        except (KeyError, TypeError):
            continue
        if line is None:
            continue
        ago = max(0, (today - Date.fromisoformat(x['start'][:10])).days)
        ob.append((x['away'], x['home'], -line - (0 if x.get('neutral') else hfa), 0.5 ** (ago / 35)))
    r = defaultdict(float)
    for _ in range(150):
        n, w = defaultdict(float), defaultdict(float)
        for a, h, m, k in ob:
            n[h] += k * (m + r[a])
            n[a] += k * (r[h] - m)
            w[h] += k
            w[a] += k
        for t in w:
            r[t] = 0.5 * r[t] + 0.5 * n[t] / (w[t] + 0.03)
    return r


class Bracket:
    """One tournament played out many times: each team's price per round and who it would likely meet."""

    def __init__(self, kind, r, games):
        self.kind, self.r = kind, r
        self.rng = random.Random(7)   # the same bracket every build until the numbers change
        self.p = defaultdict(lambda: defaultdict(list))
        self.opp = defaultdict(lambda: defaultdict(lambda: defaultdict(int)))
        self.real = {}   # (team, round) -> (price, opponent): the books have posted it
        self.known = {frozenset((x['away'], x['home'])): x for x in games if x.get('post')}

    def play(self, a, h, k, home=0.0):
        x = self.known.get(frozenset((a, h)))
        if x and x.get('state') == 'final' and x.get('hs') is not None and x['hs'] != x['as']:
            return x['home'] if x['hs'] > x['as'] else x['away']   # already played: no price left to take
        ml = game_ml(x) if x else None
        if ml:
            pa, ph = implied(ml[0]), implied(ml[1])
            p = ph / (pa + ph)
            self.real[(x['home'], k)], self.real[(x['away'], k)] = (int(ml[1]), x['away']), (int(ml[0]), x['home'])
            if x['home'] != h:
                p = 1 - p
        else:
            p = phi((self.r[h] - self.r[a] + home) / SD[self.kind])
        self.p[h][k].append(p)
        self.p[a][k].append(1 - p)
        self.opp[h][k][a] += 1
        self.opp[a][k][h] += 1
        return h if self.rng.random() < p else a

    def rounds(self, t, labels, short, reached):
        out = []
        for i, lab in enumerate(labels):
            ps = self.p[t].get(i)
            if not ps:
                continue
            if (t, i) in self.real and len(self.opp[t][i]) == 1:
                pr, o = self.real[(t, i)]
                out.append([lab, pr, short(o), 1])
                continue
            o = max(sorted(self.opp[t][i]), key=lambda z: self.opp[t][i][z])
            sure = self.opp[t][i][o] / len(ps) > 0.995
            out.append([lab, american(sum(ps) / len(ps)), short(o), 0 if sure else 2])   # 2: the most likely opponent
        return out


def nfl_seeds(doc, games, r):
    """{'A': [7 slugs], 'N': [7 slugs]}: the real bracket once the Wild Card games are set, else the standings today
    (our own tie-breaker is the rating, so ties can differ from the league's)."""
    T = doc['teams']
    rec = defaultdict(lambda: [0.0, 0])
    for x in games:
        if x.get('state') == 'final' and not x.get('post') and x.get('hs') is not None:
            tie = x['as'] == x['hs']
            for t, w in ((x['away'], x['as'] > x['hs']), (x['home'], x['hs'] > x['as'])):
                rec[t][0] += 0.5 if tie else float(w)
                rec[t][1] += 1
    key = lambda t: (-(rec[t][0] / rec[t][1] if rec[t][1] else 0), -r[t])
    out = {}
    for c in ('A', 'N'):
        ts = [t for t in T if str(T[t].get('division') or '').startswith(c + 'FC')]
        dv = defaultdict(list)
        for t in ts:
            dv[T[t]['division']].append(t)
        win = sorted((min(v, key=key) for v in dv.values()), key=key)
        seeds = win + sorted((t for t in ts if t not in win), key=key)[:3]
        wc = [x for x in games if x.get('post') and 'wild card' in str(x.get('note') or '').lower() and x['home'] in ts and x['away'] in ts]
        if len(wc) == 3:
            wc.sort(key=lambda x: key(x['home']))
            used = {t for x in wc for t in (x['home'], x['away'])}
            seeds = [min((t for t in ts if t not in used), key=key)] + [x['home'] for x in wc] + [x['away'] for x in reversed(wc)]
        out[c] = seeds
    return out


def play_nfl(b, doc, games):
    seeds = nfl_seeds(doc, games, b.r)
    if any(len(s) != 7 for s in seeds.values()):
        return []
    for _ in range(RUNS['nfl']):
        champs = []
        for s in seeds.values():
            ix = s.index
            left = sorted([s[0]] + [b.play(s[8 - i], s[i - 1], 0, HOME['nfl']) for i in (2, 3, 4)], key=ix)
            left = sorted([b.play(left[3], left[0], 1, HOME['nfl']), b.play(left[2], left[1], 1, HOME['nfl'])], key=ix)
            champs.append(b.play(left[1], left[0], 2, HOME['nfl']))
        b.play(champs[0], champs[1], 3)
    return seeds['A'] + seeds['N']


def play_cfp(b, doc, games):
    q = [x for x in games if 'Playoff Quarterfinal' in str(x.get('note') or '') and x['home'] in b.r and x['away'] in b.r]
    if len(q) != 4:
        return []
    q.sort(key=lambda x: min(x.get('ar') or 99, x.get('hr') or 99))   # the byes: 1 meets 4's side, 2 meets 3's
    for _ in range(RUNS['cfp']):
        w = [b.play(x['away'], x['home'], 0) for x in q]
        b.play(b.play(w[3], w[0], 1), b.play(w[2], w[1], 1), 2)
    return [t for x in q for t in (x['away'], x['home'])]


def play_mm(b, doc, games):
    if any("NCAA Men's Basketball Championship" in str(x.get('note') or '') and x['home'] in doc['teams'] and x['away'] in doc['teams'] for x in games):   # (ESPN lists the empty slots all season)
        return []   # the real bracket is out: our guess steps aside (the real one still has to be wired in)
    n = defaultdict(int)
    for x in games:
        if ((x.get('fo') or {}).get('game') or {}).get('ats'):
            n[x['away']] += 1
            n[x['home']] += 1
    rk = sorted((t for t in doc['teams'] if n[t] >= 5), key=lambda t: -b.r[t])
    if len(rk) < 90:
        return []
    f = rk[:52] + rk[70:82]   # the last 12 seeds come from the small conferences
    lines = [f[i * 4:i * 4 + 4] if i % 2 == 0 else f[i * 4:i * 4 + 4][::-1] for i in range(16)]
    order = [1, 16, 8, 9, 5, 12, 4, 13, 6, 11, 3, 14, 7, 10, 2, 15]
    slots = [lines[s - 1][j] for j in (0, 3, 1, 2) for s in order]
    for _ in range(RUNS['mm']):
        left = slots
        for k in range(6):
            left = [b.play(left[i + 1], left[i], k) for i in range(0, len(left), 2)]
    return f[:16]


ROUNDS = {'nfl': ['Wild Card', 'Divisional', 'Conference title', 'Super Bowl'], 'cfp': ['Quarterfinal', 'Semifinal', 'Title game'],
          'mm': ['1st Round', '2nd Round', 'Sweet 16', 'Elite 8', 'Final Four', 'Title game']}


def note(kind, teams):
    real = any(z[3] == 1 for t in teams for z in t['r'])
    if kind == 'mm':
        return 'There is no bracket yet, so we built one from our own ratings. Change any price you like.'
    if real:
        return 'Games marked "posted" are the books\' own prices. The rest are our guess, so change any you like.'
    if kind == 'nfl':
        return ('Matchups are what the bracket would be if the playoffs started today; a 1 seed skips the Wild Card round. The prices '
                'are our guess, so change any you like.')
    return 'The prices are our guess, so change any you like.'


def build(key, now_utc=None):
    """One tournament for the page: {name, prize, teams: [{n, f (future), b (book), r: [[round, price, opponent, 0 | 1 posted
    | 2 likely]]}], note, limits, champ}, or None when there's nothing left to roll."""
    import futures_pages as F
    kind = KINDS[key]
    sp = F.sport(key)
    doc = sp.doc
    games = games_of(doc)
    today = (now_utc or datetime.now(timezone.utc)).astimezone(front.ET).date()
    rows, fdoc = F.rows_of(key)
    out = []
    if rows and games:
        r = ratings(games, HOME[kind], today)
        b = Bracket(kind, r, games)
        ids = {'nfl': play_nfl, 'cfp': play_cfp, 'mm': play_mm}[kind](b, doc, games)
        price = {s: (p, bk) for _n, s, p, bk, _w, _by in rows if s}
        nm = lambda t: (doc['teams'].get(t) or {}).get('short') or t
        for t in ids:
            if t not in price:
                continue   # no future left on them: they're out
            rs = b.rounds(t, ROUNDS[kind], nm, None)
            if rs:
                out.append({'n': nm(t), 'f': int(price[t][0]), 'b': F.book_name(fdoc, price[t][1]), 'r': rs})
        out.sort(key=lambda t: (t['f'], t['n']))
    if len(out) < 2:
        return None
    lim = LIMIT[kind]
    return {'name': NAMES[kind], 'prize': PRIZE[kind], 'teams': out, 'note': note(kind, out), 'flim': lim[0], 'glim': lim[1], 'gwhat': lim[2],
            'champ': champions().get(kind), 'early': kind == 'mm'}


def champions():
    try:
        with open(os.path.join(ROOT, 'content', 'tools', 'champions.json'), encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def rolled(prices, start=100.0):
    for a in prices:
        start *= 1 + payout(a)
    return start


_BUILT = {}


def all_built(now_utc=None):
    """{kind: tournament} for the launched sports, worked out once a build."""
    if not _BUILT:
        live = {s['key'] for s in sports.SPORTS if s.get('launched')}
        for k, kind in KINDS.items():
            if k not in live:
                continue
            try:
                t = build(k, now_utc)
            except Exception as e:   # noqa: BLE001  a bad bracket never stops the futures pages
                print(f'Sudden Death {k}: skipped ({e!r})')
                t = None
            if t:
                _BUILT[kind] = t
    return _BUILT
