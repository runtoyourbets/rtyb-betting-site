"""Series Price (/betting-tools/series-price/; Chris, Dec 31: "if the Spurs were to meet the Knicks in the finals right now, what
would be the series price in a 7-game series? Who had home court?"; "you could also just say it's a guesstimate").

The power ratings price one game at each team's building (power_ratings.chance), then every way the series can go is played out
(outcomes). The script is scripts/power_client.js ([data-pwr-series]); this file is the page, its data and the same math for the
page's words and the tests. NBA, NHL and WNBA (its final ratings until May); MLB and College Baseball when they have ratings.

Checked Dec 31 against real series (kept here, not on the page): 51 NBA and WNBA series, 2024 to 2026: the favorite was said to win
75% (NBA) and 67% (WNBA) and won 70% and 71%. 2026 Finals: ours Spurs -195, the books -205. Against the 2026 first round's prices the
NBA was off by about 8 points of win chance (most of it two series, Cavaliers-Raptors and Lakers-Rockets) and the NHL by about 8,
ours closer to even. Never price a series that has injuries in it without looking.
"""
import json
import os
from collections import defaultdict

import power_ratings as P
import sports

REL = 'betting-tools/series-price/'
# who is home in each game, the team with home court first: the NBA's and NHL's 2-2-1-1-1, 2-2-1, and the WNBA's 1-1-1
ORDER = {7: 'HHAAHAH', 5: 'HHAAH', 3: 'HAH'}
# the lengths a league really plays (the first is the one it opens on)
LENGTHS = {'nba': (7, 5, 3), 'nhl': (7, 5, 3), 'wnba': (7, 5, 3)}
OPEN = {'nba': ('sa', 'ny')}   # Chris's own question; the others open on the best team of each conference
ROUND = {'nba': 'Every NBA round is best of 7.', 'nhl': 'Every NHL round is best of 7.',
         'wnba': 'The WNBA plays best of 3, then best of 5, then a best of 7 final.'}


def outcomes(ph, pa, n=7, won=(0, 0)):
    """{(wins, losses): chance} for the team with home court: ph its chance at home, pa on the road; won: the series so far."""
    need = n // 2 + 1
    st, end = {tuple(won): 1.0}, defaultdict(float)
    for g in ORDER[n][sum(won):]:
        p, nx = (ph if g == 'H' else pa), defaultdict(float)
        for (w, l), q in st.items():
            for k, x in (((w + 1, l), q * p), ((w, l + 1), q * (1 - p))):
                (end if need in k else nx)[k] += x
        st = nx
    return dict(end)


def price(key, gap, n=7, won=(0, 0)):
    """(series chance, chance at home, chance on the road) for the team with home court, gap rating points better."""
    e = round(P.load(key)['now']['home'], 1)
    ph, pa = P.chance(key, gap + e), P.chance(key, gap - e)
    return sum(v for (w, l), v in outcomes(ph, pa, n, won).items() if w > l), ph, pa


def record(doc):
    """{team: share of its games won}: the better one gets home court unless you change it."""
    w, n = defaultdict(int), defaultdict(int)
    for g, _ln, _tl, sc, _d in doc['games']:
        for t, won in ((g['home'], sc[1] > sc[0]), (g['away'], sc[0] > sc[1])):
            w[t] += won
            n[t] += 1
    return {t: w[t] / n[t] for t in n}


def data(root):
    out = {}
    for key in LENGTHS:
        doc = P.load(key) if key in P.CFG else None
        if not doc:
            continue
        sp, T, R = P.sport(key), doc['now']['teams'], record(doc)
        by = sorted(T, key=lambda t: -T[t]['power'])
        conf = lambda t: str(sp.team(t).get('conference') or '')
        first = OPEN.get(key)
        if not first or not all(t in T for t in first):
            first = (by[0], next((t for t in by[1:] if conf(t) != conf(by[0])), by[1]))
        out[key] = {'name': P.label(key), 'home': round(doc['now']['home'], 1), 'edge': P.edge(key), 'open': list(first), 'round': ROUND[key],
                    **({'ml': P.PT} if P.is_ml(key) else {'sd': P.CFG[key]['sd']}),
                    'teams': {t: [P.nick(sp, t), round(100 + T[t]['power'], 1), round(R.get(t, 0), 3), sp.badge(t, 40, root)] for t in T}}
    return out


def why_shorter():
    """The same one-game favorite, one game against seven, and the two leagues' best against their 5th best."""
    rows = ''
    for c in (0.55, 0.60, 0.65, 0.70, 0.75):
        s = {n: sum(v for (w, l), v in outcomes(c, c, n).items() if w > l) for n in ORDER}
        rows += f'<tr><th scope="row">{P.pc(c)}</th><td>{P.fair(c)}</td><td>{P.fair(s[3])}</td><td>{P.fair(s[5])}</td><td>{P.fair(s[7])}</td></tr>'
    return ('<table class="pwr-mini pwr-ser"><thead><tr><th scope="col">Chance</th><th scope="col">1 game</th><th scope="col">Of 3</th><th scope="col">Of 5</th><th scope="col">Of 7</th></tr></thead>'
            f'<tbody>{rows}</tbody></table>')


def page(root):
    import ride_tools as T
    D = data(root)
    if not D:
        return ''
    faq = [('How is a series price calculated?', 'Start with the chance to win one game at home and one game on the road. Then play out every way the series can go, add up the ones each team wins, and turn that chance into a price.'),
           ('Why is a series price bigger than the price of one game?', 'The better team gets more chances to prove it. A team that wins 60% of its games against you wins a best of 7 about 71% of the time.'),
           ('Why are NHL series prices shorter than NBA series prices?', 'Single hockey games are closer to 50-50. The favorite wins less often, so even seven games leave the underdog a real chance.'),
           ('Is this what the books would post?', 'It is a projection, not a posted price. The books also look at injuries, matchups and how people are betting, and they add their cut.')]
    return (f'<div class="lr hp-sec" data-lr-root="{root}">{T.head("Series Price Calculator", "If they met right now, what would the series price be? Pick two teams and see our best guess.")}'
            f'<div data-pwr-series>{T.inline("pwr-sdata", D)}<noscript>This tool needs JavaScript.</noscript></div>'
            '<section class="lr-sec lr-text"><h2>How a series price is made</h2><div class="pwr-half"><div>'
            f'<p><b>1. Price one game.</b> We start with our <a href="{root}{P.HUB}">power ratings</a>. The gap between the two teams, plus the home edge, is a chance to win at home. Take the edge away and you have the road game.</p>'
            '<p><b>2. Play out the series.</b> There are only so many ways to get to 4 wins. We add up the chance of every one, with each game in the right building.</p>'
            '<p><b>3. Turn it into a price.</b> A 75% chance to win the series is a fair price of -300. The books add their cut, so the favorite usually costs more.</p>'
            '<p>It&rsquo;s a best guess. We don&rsquo;t know who will be hurt or which goalie gets hot, so move a team&rsquo;s rating if you do.</p></div>'
            f'<div class="st-card pwr-box"><h2>One game or seven?</h2>{why_shorter()}<p>Chance is how often a team wins one game. The rest is its fair price for one game, then a best of 3, 5 and 7. That&rsquo;s why hockey series are shorter prices: most NHL games start near the top of this table.</p></div></div>'
            '<div class="gd-pills">' + ''.join(f'<a class="gd-pill" href="{root}{P.path(k)}">{P.label(k)} Power Ratings</a>' for k in D)
            + f'<a class="gd-pill" href="{root}{P.MYL}">Make Your Own Line</a><a class="gd-pill" href="{root}{T.SDC}">Sudden Death</a></div></section>{T.faq(faq)}{T.FOOT}</div>{P.script_tag(root)}')
