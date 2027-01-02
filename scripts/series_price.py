"""Series Price (/betting-tools/series-price/; Chris, Dec 31: "if the Spurs were to meet the Knicks in the finals right now, what
would be the series price in a 7-game series? Who had home court?"; "you could also just say it's a guesstimate").

One playoff game at each team's building is priced first, then every way the series can go is played out (outcomes). The script is
scripts/power_client.js ([data-pwr-series]); this file is the page, its data and the same math for the page's words and the tests. NBA,
NHL, MLB (Chris, Jan 2) and WNBA; College Baseball later. An off-season league uses its final ratings.

Reworked Jan 2 (Chris: "the projected series prices seem ridiculously high... look at past and see how they weigh it"). Checked on 98 real
series against their closing series prices (covers.com's archive; kept here, not on the page): NBA 30 and NHL 30 (2025, 2026), MLB 33 (2024 to
2026), WNBA 5. Given the books' real Game 1 and Game 3 lines, the series math itself was right (off by 3 points of win chance in MLB, 5 in
the NBA). What went in was wrong, so a series no longer uses the power ratings page's numbers:
- Too much weight on the last few weeks: a series is priced on a 90-day half-life (`books`), the scores a quarter (`mix`).
- Title odds (`title`: how much they count; `log`: rating points per log of the odds): what the books think of a team at full strength. They
  more than helped in the NBA and NHL and added nothing in MLB. Tuned on one NBA season, it held on the other (off 10.0 -> 4.5, 8.2 -> 5.3).
- The home edge is bigger in the playoffs (`home`: NBA 3.15 by the real lines, MLB 5.8 with the starters in it).
Average miss before -> after: NBA 9.1 -> 4.7, NHL (2025) 9.3 -> 5.6, MLB 3.9 -> 2.5, WNBA 7.4 -> 2.7 (5 series only). On Jan 2 Spurs-Knicks went
from -831 to about -280, Hurricanes-Oilers from -327 to -220, and Valkyries-Dream from +161 to a coin flip (the books: Valkyries -115). Never price a series that has injuries in it without looking.
"""
import json
import math
import os
import statistics
from collections import defaultdict
from datetime import timedelta

import power_ratings as P
import sports

REL = 'betting-tools/series-price/'
# who is home in each game, the team with home court first: the NBA's and NHL's 2-2-1-1-1, 2-2-1, and the WNBA's 1-1-1
ORDER = {7: 'HHAAHAH', 5: 'HHAAH', 3: 'HAH'}
# baseball: the World Series and the LCS are 2-3-2, the Wild Card is all at the better seed
ORDERS = {'mlb': {7: 'HHAAAHH', 5: 'HHAAH', 3: 'HHH'}}
# how each league's series are priced (see the top of the file)
SERIES = {'nba': {'books': 90, 'mix': 0.25, 'title': 0.75, 'log': 1.8, 'home': 3.0, 'scale': 1},
          'nhl': {'books': 90, 'mix': 0.25, 'title': 0.5, 'log': 6.0, 'home': 4.5, 'scale': 1},
          'mlb': {'books': 90, 'mix': 0.25, 'title': 0, 'log': 0, 'home': 4.5, 'scale': 1.15},
          'wnba': {'books': 90, 'mix': 0.25, 'title': 0.75, 'log': 1.8, 'home': 3.0, 'scale': 1}}
FLOOR = 0.005   # a long shot's title chance counts as at least this: nobody under it has been in the test
# the lengths a league really plays (the first is the one it opens on)
LENGTHS = {'nba': (7, 5, 3), 'nhl': (7, 5, 3), 'mlb': (7, 5, 3), 'wnba': (7, 5, 3)}
OPEN = {'nba': ('sa', 'ny'), 'wnba': ('gs', 'atl')}   # Chris's own question; the others open on the best team of each conference
ROUND = {'nba': 'Every NBA round is best of 7.', 'nhl': 'Every NHL round is best of 7.', 'mlb': 'Best of 3, then best of 5, then best of 7 for the pennant and the World Series.',
         'wnba': 'The WNBA plays best of 3, then best of 5, then a best of 7 final.'}


def outcomes(ph, pa, n=7, won=(0, 0), key=None):
    """{(wins, losses): chance} for the team with home court: ph its chance at home, pa on the road; won: the series so far."""
    need = n // 2 + 1
    st, end = {tuple(won): 1.0}, defaultdict(float)
    for g in ORDERS.get(key, ORDER)[n][sum(won):]:
        p, nx = (ph if g == 'H' else pa), defaultdict(float)
        for (w, l), q in st.items():
            for k, x in (((w + 1, l), q * p), ((w, l + 1), q * (1 - p))):
                (end if need in k else nx)[k] += x
        st = nx
    return dict(end)


def title(key):
    """{team: log of its title chance, the books' cut left in}: the middle price of every book. {} with no odds saved."""
    import futures_pages as F
    p = os.path.join(P.ROOT, 'data_feed', 'futures', f'{key}.json')
    if not SERIES[key]['title'] or not os.path.exists(p):
        return {}
    with open(p, encoding='utf-8') as f:
        prices = json.load(f).get('prices') or {}
    sp, out = P.sport(key), {}
    idx = F.team_index(sp)
    for name, books in prices.items():
        t, v = F.match(sp, idx, name), [P.implied(x) for x in books.values() if x]
        if t and v:
            out[t] = math.log(max(FLOOR, statistics.median(v)))
    return out


def strength(key):
    """{team: how much better than average it would be in a series}, in rating points."""
    c, doc = SERIES[key], P.load(key)
    keep = P.CFG[key]
    P.CFG[key] = {**keep, 'books': c['books'], 'mix': c['mix']}
    try:
        T = P.rate(doc['games'], key, doc['last'] + timedelta(days=1))['teams']
    finally:
        P.CFG[key] = keep
    r, o = {t: c['scale'] * x['power'] for t, x in T.items()}, title(key)
    if len(o) >= 0.8 * len(r):   # title odds for (nearly) the whole league, or none at all
        low = math.log(FLOOR)
        r = {t: (1 - c['title']) * v + c['title'] * c['log'] * o.get(t, low) for t, v in r.items()}
    mean = sum(r.values()) / len(r)
    return {t: v - mean for t, v in r.items()}


def price(key, gap, n=7, won=(0, 0)):
    """(series chance, chance at home, chance on the road) for the team with home court, gap series points better."""
    e = SERIES[key]['home']
    ph, pa = P.chance(key, gap + e), P.chance(key, gap - e)
    return sum(v for (w, l), v in outcomes(ph, pa, n, won, key).items() if w > l), ph, pa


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
        sp, T, R = P.sport(key), strength(key), record(doc)
        by = sorted(T, key=lambda t: -T[t])
        conf = lambda t: str(sp.team(t).get('conference') or '')
        first = OPEN.get(key)
        if not first or not all(t in T for t in first):
            first = (by[0], next((t for t in by[1:] if conf(t) != conf(by[0])), by[1]))
        out[key] = {'name': P.label(key), 'home': SERIES[key]['home'], 'order': ORDERS.get(key, ORDER), 'edge': P.edge(key), 'open': list(first), 'round': ROUND[key],
                    **({'ml': P.PT} if P.is_ml(key) else {'sd': P.CFG[key]['sd']}),
                    'teams': {t: [P.nick(sp, t), round(100 + T[t], 1), round(R.get(t, 0), 3), sp.badge(t, 40, root)] for t in T}}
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
           ("Why don't these ratings match the power ratings pages?", 'A power rating moves with the last few weeks. A series is a bigger question, so this one goes by the whole season, plus the title odds in the NBA, NHL and WNBA. Home also counts for more in the playoffs.'),
           ('Is this what the books would post?', 'It is a projection, not a posted price. The books also look at injuries, matchups and how people are betting, and they add their cut.')]
    steps = (('Price one playoff game', 'We start with the whole season, not just the last few weeks, then add a playoff home edge. Title odds count too, except in baseball.'),
             ('Play out the series', 'We add up every way each team can win it, with each game in the right building.'),
             ('Turn it into a price', 'A 75% chance to win the series is a fair price of -300. The books add their cut.'))
    return (f'<div class="lr hp-sec" data-lr-root="{root}">{T.head("Series Price Calculator", "If they met right now, what would the series price be? Pick two teams and see our best guess.")}'
            '<section class="pwr-how" aria-label="How a series price is made"><h2>How a series price is made</h2><ol>'
            + ''.join(f'<li><b>{i}. {h}</b><span>{x}</span></li>' for i, (h, x) in enumerate(steps, 1)) + '</ol></section>'
            f'<div data-pwr-series>{T.inline("pwr-sdata", D)}<noscript>This tool needs JavaScript.</noscript></div>'
            '<section class="lr-sec lr-text"><div class="pwr-half">'
            f'<div class="st-card pwr-box"><h2>One game or seven?</h2>{why_shorter()}<p>Chance is how often a team wins one game. The rest is its fair price for one game, then a best of 3, 5 and 7. That&rsquo;s why hockey series are shorter prices: most NHL games start near the top of this table.</p></div>'
            f'<div>{T.faq(faq)}</div></div>'
            '<div class="gd-pills">' + ''.join(f'<a class="gd-pill" href="{root}{P.path(k)}">{P.label(k)} Power Ratings</a>' for k in D)
            + f'<a class="gd-pill" href="{root}{P.MYL}">Make Your Own Line</a><a class="gd-pill" href="{root}{T.SDC}">Sudden Death</a></div></section></div>{P.script_tag(root)}')
