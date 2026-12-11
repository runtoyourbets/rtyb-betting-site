"""
RTYB Edge, NHL pregame model (Chris, Dec 11): our xG (scripts/nhl_xg.py) turned into a price for every
1st-period and full-game market, and the backtest of "model vs market" gaps.

Each team's expected goals tonight, from what was known before puck drop only:
  rate      its xG for and against per game: half the last 10, half the season so far (5+ games;
            before that, last season's, pulled halfway to the league average)
  matchup   away = away xGF x home xGA / league xG, home ice x HOME on the home side
  scale     league goals / league xG over the games before tonight (the model's level drifts by season)
  goalies   each starter's goals saved above expected per game (all his starts since 2023-24 before
            tonight), shrunk: n / (n + 25), taken off the other side's goals
  1st period  the league's 1st-period share of goals so far
Then Poisson for both teams: 1P team totals, 1P O/U, BTTS, 1P 2-way and 3-way moneylines; game
total, team totals, moneyline (a tie split by the teams' rates for OT), puck line.

The backtest: every game of 2024-25, 2025-26 and this season with a saved line (nhl/history-2025.json,
history-games.json, sport.json: the lines the site grades), each side of each market priced by the
model against the market's no-vig price; a side whose gap is 3+ points is a bet, graded at the saved
price. Buckets by the gap. The bar (as the Dec 10 systems): profit in both past seasons, then this one.

  python3 scripts/nhl_edge.py backtest    ->  data_feed/backtest/nhl_edge.json
"""
import gzip
import json
import math
import os
import sys
from collections import defaultdict, deque

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
XG = os.path.join(ROOT, 'data_feed', 'nhl_xg', 'games.json')
SHOTS = os.path.join(ROOT, 'data_feed', 'nhl_shots')
LINES = [('nhl/history-2025.json', '20242025'), ('nhl/history-games.json', '20252026'), ('nhl/sport.json', '20262027')]
PAST, NOW = ('20242025', '20252026'), '20262027'
HOME = 1.04
SHRINK_G = 25
GAPS = (0.03, 0.05, 0.08)
WINDOW, MIN_SEASON = 10, 5


def pois(l, k):
    return math.exp(-l) * l ** k / math.factorial(k)


def over(l, line):
    return 1 - sum(pois(l, k) for k in range(int(math.floor(line)) + 1))


def grid(a, h, n=12):
    return [[pois(a, i) * pois(h, j) for j in range(n)] for i in range(n)]


def implied(p):
    return 100 / (p + 100) if p > 0 else -p / (-p + 100)


def novig(*prices):
    q = [implied(p) for p in prices]
    s = sum(q)
    return [x / s for x in q]


def payout(p):
    return p / 100 if p > 0 else 100 / -p


def goalie_starts():
    """{game id: {home: goalie id, away: goalie id}}: who was in net for the first shot each side faced."""
    out = {}
    for f in sorted(os.listdir(SHOTS)):
        with gzip.open(os.path.join(SHOTS, f), 'rt', encoding='utf-8') as fh:
            for gid, g in json.load(fh)['games'].items():
                st = {}
                for r in g['s']:
                    if r[8]:
                        side = 'away' if r[3] else 'home'   # a home shot faces the away goalie
                        st.setdefault(side, r[8])
                    if len(st) == 2:
                        break
                out[gid] = st
    return out


def prices(la, lh, s1):
    """The model's probabilities, keyed like the saved lines: ('1p'|'game', market, side, line)."""
    a1, h1 = la * s1, lh * s1
    p = {}
    for seg, a, h in (('1p', a1, h1), ('game', la, lh)):
        G = grid(a, h)
        win = sum(G[i][j] for i in range(12) for j in range(12) if i > j)
        loss = sum(G[i][j] for i in range(12) for j in range(12) if j > i)
        tie = 1 - win - loss
        p[(seg, 'tt', 'away')] = a
        p[(seg, 'tt', 'home')] = h
        p[(seg, 'tot',)] = a + h
        if seg == '1p':
            p[('1p', 'ml2', 'away')] = win / (win + loss)
            p[('1p', 'ml3')] = (win, tie, loss)
            p[('1p', 'btts')] = (1 - math.exp(-a)) * (1 - math.exp(-h))
        else:
            share = a / (a + h)
            p[('game', 'ml', 'away')] = win + tie * share
            p[('game', 'margin')] = G
    return p


def bets(model, seg_lines, game_lines):
    """[(market label, model p, market p, price, settle(away goals, home goals, 1p away, 1p home) -> 1/0/-1)]"""
    out = []
    o1, og = seg_lines or {}, game_lines or {}
    for seg, L in (('1p', o1), ('game', og)):
        for side in ('away', 'home'):
            t = (L.get('tt') or {}).get(side)
            if t and t.get('over') and t.get('under') and t.get('line') is not None:
                lam, line = model[(seg, 'tt', side)], t['line']
                po = over(lam, line)
                mo, mu = novig(t['over'], t['under'])
                idx = (2 if seg == '1p' else 0) + (0 if side == 'away' else 1)
                f = (lambda idx, line: lambda *s: (s[idx] > line) - (s[idx] < line))(idx, line)
                tag = f"{'1P' if seg == '1p' else 'Game'} team total {line:g}"
                out.append((tag + ' Over', po, mo, t['over'], f))
                out.append((tag + ' Under', 1 - po, mu, t['under'], (lambda f: lambda *s, f=f: -f(*s))(f)))
        t = L.get('total')
        if t and t.get('over') and t.get('under') and t.get('line') is not None:
            line = t['line']
            lam = model[(seg, 'tot')]
            po = over(lam, line) if line != int(line) else None
            if po is not None:
                mo, mu = novig(t['over'], t['under'])
                k = (2, 3) if seg == '1p' else (0, 1)
                f = (lambda k, line: lambda *s: ((s[k[0]] + s[k[1]]) > line) - ((s[k[0]] + s[k[1]]) < line))(k, line)
                tag = f"{'1P' if seg == '1p' else 'Game'} total {line:g}"
                out.append((tag + ' Over', po, mo, t['over'], f))
                out.append((tag + ' Under', 1 - po, mu, t['under'], (lambda f: lambda *s, f=f: -f(*s))(f)))
    b = o1.get('btts')
    if b and b.get('yes') and b.get('no'):
        my, mn = novig(b['yes'], b['no'])
        py = model[('1p', 'btts')]
        f = lambda *s: 1 if (s[2] > 0 and s[3] > 0) else -1
        out.append(('1P BTTS Yes', py, my, b['yes'], f))
        out.append(('1P BTTS No', 1 - py, mn, b['no'], lambda *s, f=f: -f(*s)))
    m = o1.get('ml')
    if m and m.get('away') and m.get('home'):
        ma, mh = novig(m['away'], m['home'])
        pa = model[('1p', 'ml2', 'away')]
        f = lambda *s: (s[2] > s[3]) - (s[2] < s[3])
        out.append(('1P moneyline (2-way) away', pa, ma, m['away'], f))
        out.append(('1P moneyline (2-way) home', 1 - pa, mh, m['home'], lambda *s, f=f: -f(*s)))
    m3 = o1.get('ml3')
    if m3 and m3.get('away') and m3.get('draw') and m3.get('home'):
        na, nd, nh = novig(m3['away'], m3['draw'], m3['home'])
        w, t_, l = model[('1p', 'ml3')]
        out.append(('1P 3-way away', w, na, m3['away'], lambda *s: 1 if s[2] > s[3] else -1))
        out.append(('1P 3-way tie', t_, nd, m3['draw'], lambda *s: 1 if s[2] == s[3] else -1))
        out.append(('1P 3-way home', l, nh, m3['home'], lambda *s: 1 if s[3] > s[2] else -1))
    m = og.get('ml')
    if m and m.get('away') and m.get('home'):
        ma, mh = novig(m['away'], m['home'])
        pa = model[('game', 'ml', 'away')]
        f = lambda *s: 1 if s[0] > s[1] else -1
        out.append(('Moneyline away', pa, ma, m['away'], f))
        out.append(('Moneyline home', 1 - pa, mh, m['home'], lambda *s, f=f: -f(*s)))
    a = og.get('ats')
    if a and (a.get('away') or {}).get('price') and (a.get('home') or {}).get('price'):
        la = a['away'].get('line')
        if la in (-1.5, 1.5):
            G = model[('game', 'margin')]
            # P(away - home > -la): away covers its line
            pa = sum(G[i][j] for i in range(12) for j in range(12) if (i - j) + la > 0)
            ma, mh = novig(a['away']['price'], a['home']['price'])
            f = (lambda la: lambda *s: 1 if (s[0] - s[1]) + la > 0 else -1)(la)
            out.append((f'Puck line away {la:+g}', pa, ma, a['away']['price'], f))
            out.append((f'Puck line home {-la:+g}', 1 - pa, mh, a['home']['price'], lambda *s, f=f: -f(*s)))
    return out


def run(want_model=False):
    with open(XG) as f:
        XGG = json.load(f)
    starts = goalie_starts()
    lines = {}
    for path, season in LINES:
        with open(os.path.join(ROOT, path)) as f:
            for d, gs in json.load(f)['games'].items():
                for g in gs:
                    lines[f"{d}|{g['away']}|{g['home']}"] = g
    games = sorted(XGG.items(), key=lambda x: (x[1]['d'], x[0]))
    hist = defaultdict(lambda: deque(maxlen=WINDOW))
    seas = defaultdict(lambda: [0.0, 0.0, 0])          # (season, team) -> xgf, xga, n
    prev_rate = {}                                      # team -> (xgf, xga) last season
    league = defaultdict(lambda: [0.0, 0.0, 0.0, 0])   # season -> goals, xg, 1p goals, team-games
    gsax = defaultdict(lambda: [0.0, 0])               # goalie -> xg faced - goals, starts
    rows = []
    cur_season = None
    for gid, g in games:
        s = g['season']
        if s != cur_season:
            if cur_season:
                prev_rate = {t: (v[0] / v[2], v[1] / v[2]) for (ss, t), v in seas.items() if ss == cur_season and v[2]}
            cur_season = s
        L = league[s] if league[s][3] >= 200 else league.get(str(int(s[:4]) - 1) + s[:4]) or [3.0, 3.1, 0.9, 1]
        lx = L[1] / L[3] if L[3] else 3.1
        scale = L[0] / L[1] if L[1] else 1.0
        s1 = L[2] / L[0] if L[0] else 0.29
        st = starts.get(gid, {})

        def rate(t):
            h, v = hist[(s, t)], seas[(s, t)]
            if v[2] >= MIN_SEASON and h:
                f10 = sum(x[0] for x in h) / len(h)
                a10 = sum(x[1] for x in h) / len(h)
                return 0.5 * f10 + 0.5 * v[0] / v[2], 0.5 * a10 + 0.5 * v[1] / v[2]
            pr = prev_rate.get(t)
            return ((pr[0] + lx) / 2, (pr[1] + lx) / 2) if pr else (lx, lx)

        def gadj(gl):
            v = gsax.get(gl)
            if not v or not v[1]:
                return 0.0
            return (v[0] / v[1]) * v[1] / (v[1] + SHRINK_G)

        key = f"{g['d']}|{g['a']}|{g['h']}"
        if key in lines and s in PAST + (NOW,):
            fa, aa = rate(g['a'])
            fh, ah = rate(g['h'])
            la = max(0.3, fa * ah / lx * scale / math.sqrt(HOME) - gadj(st.get('home')))
            lh = max(0.3, fh * aa / lx * scale * math.sqrt(HOME) - gadj(st.get('away')))
            ln = lines[key]
            res = (g['away'].get('g', 0), g['home'].get('g', 0), g['away'].get('g1', 0), g['home'].get('g1', 0))
            # shootout: the NHL API's final already counts the winner's extra goal, as the books grade
            for label, pm, mk, price, settle in bets(prices(la, lh, s1), (ln.get('odds') or {}).get('1p'), (ln.get('fo') or {}).get('game')):
                r = settle(*res)
                rows.append({'s': s, 'm': label, 'gap': pm - mk, 'u': payout(price) if r > 0 else (-1.0 if r < 0 else 0.0), 'r': r})
        # then learn from tonight
        for side, opp, t in (('home', 'away', g['h']), ('away', 'home', g['a'])):
            me, op = g[side], g[opp]
            hist[(s, t)].append((me.get('xg', 0), op.get('xg', 0)))
            v = seas[(s, t)]
            v[0] += me.get('xg', 0)
            v[1] += op.get('xg', 0)
            v[2] += 1
            lg = league[s]
            lg[0] += me.get('g', 0)
            lg[1] += me.get('xg', 0)
            lg[2] += me.get('g1', 0)
            lg[3] += 1
        for side in ('home', 'away'):
            gl = st.get(side)
            if gl:
                faced = g['away' if side == 'home' else 'home']   # the shots this goalie faced
                v = gsax[gl]
                v[0] += faced.get('xg', 0) - faced.get('g', 0)
                v[1] += 1
    if not want_model:
        return rows
    # tonight: the same model on everything played so far (nhl_edge_today.py)
    s = cur_season
    L = league[s] if league[s][3] >= 200 else [3.0, 3.1, 0.9, 1]
    lx, scale, s1 = L[1] / L[3], L[0] / L[1], L[2] / L[0]

    def rate_now(t):
        h, v = hist[(s, t)], seas[(s, t)]
        if v[2] >= MIN_SEASON and h:
            return (0.5 * sum(x[0] for x in h) / len(h) + 0.5 * v[0] / v[2],
                    0.5 * sum(x[1] for x in h) / len(h) + 0.5 * v[1] / v[2])
        pr = prev_rate.get(t)
        return ((pr[0] + lx) / 2, (pr[1] + lx) / 2) if pr else (lx, lx)

    def gadj_now(gl):
        v = gsax.get(gl)
        return (v[0] / v[1]) * v[1] / (v[1] + SHRINK_G) if v and v[1] else 0.0

    def model(away, home, away_goalie=None, home_goalie=None):
        fa, aa = rate_now(away)
        fh, ah = rate_now(home)
        la = max(0.3, fa * ah / lx * scale / math.sqrt(HOME) - gadj_now(home_goalie))
        lh = max(0.3, fh * aa / lx * scale * math.sqrt(HOME) - gadj_now(away_goalie))
        return prices(la, lh, s1), la, lh
    return rows, model


def market_group(label):
    return label.replace(' away', '').replace(' home', '').rsplit(' ', 1)[0] if label.startswith('Puck line') else \
        label.replace(' away', '').replace(' home', '')


def report(rows):
    out = defaultdict(lambda: defaultdict(lambda: {'n': 0, 'w': 0, 'l': 0, 'p': 0, 'u': 0.0}))
    for r in rows:
        for lo in GAPS:
            if r['gap'] >= lo:
                for k in (market_group(r['m']), 'ALL'):
                    x = out[(k, lo)][r['s']]
                    x['n'] += 1
                    x['w'] += r['r'] > 0
                    x['l'] += r['r'] < 0
                    x['p'] += r['r'] == 0
                    x['u'] += r['u']
    res = []
    for (mk, lo), by in sorted(out.items()):
        def fmt(s):
            x = by.get(s)
            return dict(x, roi=round(x['u'] / x['n'], 4), u=round(x['u'], 2)) if x and x['n'] else None
        row = {'market': mk, 'gap': lo, 'seasons': {s: fmt(s) for s in PAST + (NOW,)}}
        ss = row['seasons']
        row['held'] = bool(all(ss.get(s) and ss[s]['u'] > 0 for s in PAST) and ss.get(NOW) and ss[NOW]['u'] > 0)
        res.append(row)
    return res


if __name__ == '__main__':
    rows = run()
    rep = report(rows)
    os.makedirs(os.path.join(ROOT, 'data_feed', 'backtest'), exist_ok=True)
    with open(os.path.join(ROOT, 'data_feed', 'backtest', 'nhl_edge.json'), 'w') as f:
        json.dump({'about': 'RTYB Edge NHL pregame model vs the market (scripts/nhl_edge.py)', 'bets_priced': len(rows), 'rows': rep}, f, indent=1)
    for r in rep:
        def c(s):
            x = r['seasons'][s]
            return f"{x['w']}-{x['l']}-{x['p']} {x['u']:+.1f}u {x['roi']*100:+.1f}%" if x else '-'
        print(('* ' if r['held'] else '  ') + f"{r['market']:32s} gap {int(r['gap']*100)}+  24-25 {c('20242025'):24s} 25-26 {c('20252026'):24s} now {c('20262027')}")
