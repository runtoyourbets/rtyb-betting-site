"""Power Ratings (Chris, Dec 29): /power-ratings/, /{sport}/power-ratings/ (Power | Totals), Make Your Own Line
(/betting-tools/make-your-own-line/) and the season chart at the bottom of every team page.

100 is the baseline (the middle of the league); the gap between two teams is the point spread on a neutral court. A team's rating is half
"how good the books think they are" (its closing spreads, recent ones counting more) and half "how good they've really
been" (its final scores against who it played). Tested Dec 29 on three seasons: half and half missed the final margin by
less than either one alone (NBA 11.2 points, NFL 10.1; the closing line 10.8 and 9.6), so this is a tool, not a pick maker.
A total works the same way: an average game, plus the points each team adds or takes off. One home edge per league (a team's
own home edge made the lines no better). Plain Python: the refresh has no numpy.

The moneyline (Chris, Dec 31: "show users how the lines are made... keep the baseline of 100 consistent, and then teach people
about probabilities and money lines"): every sport's gap turns into a chance to win and a fair price (chance, fair). Spread
sports go through the bell curve (sd: how far a final lands from the spread, fitted on three seasons of closing spreads against
the same games' no-vig moneylines). Hockey is priced on the moneyline, so its ratings are fitted on the no-vig price itself, on a
scale where a point is about 1% of win chance in a close game (PT).
"""
import hashlib
import html
import json
import math
import os
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone

import front
import sports

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CLIENT = os.path.join(ROOT, 'scripts', 'power_client.js')
NOTES = os.path.join(ROOT, 'content', 'power-notes')   # {slug}.json: {team: [{date, label, text}]}, only what Chris has approved
HUB, MYL = 'power-ratings/', 'betting-tools/make-your-own-line/'
GUIDE = 'betting-guides/power-ratings/'
# books / scores: how fast an old game fades (days to count half); cap: a blowout counts as this many points; hold: how hard a
# team is held near average; warm: days before the season chart starts; miss: how far off the final margin on average (ours, the
# closing line); gap: our side's record against the spread when our number was 3+ points off the books'. Tested Dec 30 on three
# seasons a sport. Chris, Dec 30: "our spreads look too small": they were, by 23% to 39%, from holding teams back twice as hard as
# the scores supported (hold 2) and capping blowouts at 20; now a point here is a point on the closing line (within 6%).
CFG = {'nba': {'books': 21, 'sd': 12.75, 'scores': 40, 'cap': 30, 'hold': 0.5, 'warm': 12, 'miss': ('11.2', '10.9'), 'gap': (526, 536), 'court': 'court', 'n': 30},
       'ncaab': {'books': 21, 'sd': 11.5, 'scores': 60, 'cap': 30, 'hold': 0.25, 'warm': 14, 'miss': ('9.1', '8.9'), 'gap': (875, 782), 'court': 'court', 'n': 365},
       'nfl': {'books': 21, 'sd': 11.0, 'scores': 60, 'cap': 20, 'hold': 0.5, 'warm': 14, 'miss': ('9.9', '9.4'), 'gap': (88, 92), 'court': 'field', 'n': 32},
       'ncaaf': {'books': 21, 'sd': 14.25, 'scores': 60, 'cap': 40, 'hold': 0.5, 'warm': 21, 'miss': ('12.2', '11.9'), 'gap': (318, 291), 'court': 'field', 'n': 138},
       'wnba': {'books': 21, 'sd': 12.0, 'scores': 40, 'cap': 30, 'hold': 0.5, 'warm': 12, 'miss': ('9.9', '9.7'), 'gap': (125, 125), 'court': 'court', 'n': 15},
       # hockey: books on the no-vig moneyline, scores on the goal margin (an overtime win is 1, capped at 3; per: points a goal);
       # mix: how much the scores count; puck: a favorite's chance to win by 2+ from its chance to win (fitted on 3,134 puck lines)
       'nhl': {'ml': True, 'books': 10, 'scores': 60, 'cap': 3, 'hold': 0.1, 'shold': 4, 'mix': 0.25, 'per': 13.75, 'warm': 14, 'court': 'rink', 'edge': 'ice', 'n': 32,
               'puck': (-0.8813, 0.9689), 'said': (61, 70), 'gap': (211, 319),
               'w': {'on': 'on neutral ice', 'off': 'neutral ice', 'unit': 'goals', 'line': 'puck line', 'who': 'goalie', 'name': 'hockey', 'far': 'We don&rsquo;t rate the goalie, so check who is starting.'}},
       # MLB (Chris, Dec 31: "I want to get MLB up there"): the college baseball way, on the moneyline. Tested walk-forward on 6,456 games, 2024 to 2026:
       # our chance is about 3.7 points off the books', log loss .6810 to their .6772, a point here is a point on the price (slope 1.05); 6+ points off
       # the books went 520-738, so never a pick. Run line fitted on 6,653 games. per: points a run, fitted the same way
       'mlb': {'ml': True, 'books': 14, 'scores': 60, 'cap': 10, 'hold': 0.25, 'shold': 20, 'mix': 0.2, 'per': 11.62, 'warm': 21, 'court': 'field', 'edge': 'field', 'n': 30,
               'puck': (-0.5809, 0.8513),
               'w': {'on': 'on a neutral field', 'off': 'a neutral field', 'unit': 'runs', 'line': 'run line', 'who': 'starting pitcher', 'name': 'baseball', 'far': 'We don&rsquo;t rate the starting pitcher, so check who is throwing.'}},
       # college baseball (Chris, Dec 31: "last year's ratings for power conferences?"): priced on the moneyline like hockey. Every lined game counts, but
       # only the power conferences (only) get a rating shown, and 100 is their middle: a smaller school has too few games with odds. Tested on
       # 851 power conference games from Mar 20, 2026: our chance is about 4 points off the books', log loss .6485 to their .6475; run line fitted on 2,545 games
       'ncaabase': {'ml': True, 'books': 14, 'scores': 60, 'cap': 10, 'hold': 0.25, 'shold': 8, 'mix': 0.4, 'per': 11.73, 'warm': 21, 'court': 'field', 'edge': 'field', 'n': 100, 'only': True,
                    'puck': (-0.4601, 0.8074),
                    'w': {'on': 'on a neutral field', 'off': 'a neutral field', 'unit': 'runs', 'line': 'run line', 'who': 'starting pitcher', 'name': 'baseball', 'far': 'We don&rsquo;t rate the starting pitcher, so check who is throwing.'}}}
PT = 25   # hockey's scale: 25 points = 1 on the log-odds scale
KEYS = tuple(CFG)
esc = lambda s: html.escape(str(s), quote=True)
_CACHE = {}


def slug(key):
    return sports.BY_KEY[key]['slug']


def label(key):
    """NBA, College Basketball."""
    return sports.SEO_NAME.get(key) or sports.BY_KEY[key]['label']


def has_page(key):
    return key in CFG and os.path.exists(data_file(key))


def data_file(key):
    return os.path.join(ROOT, slug(key), 'sport.json' if key == 'nhl' else 'data.json')


def path(key):
    return f'{slug(key)}/power-ratings/'


# ------------------------------------------------------------------ the math
def day_of(g):
    """A game's day, Eastern."""
    return datetime.fromisoformat(g['start'].replace('Z', '+00:00')).astimezone(front.ET).date()


def implied(price):
    """The chance a price stands for, the book's cut still in it: -195 is 66.1%."""
    return 100 / (price + 100) if price > 0 else -price / (100 - price)


def fair(p):
    """The moneyline for a chance to win, nobody's cut in it."""
    p = min(0.999, max(0.001, p))
    v = round(100 * p / (1 - p)) if p >= 0.5 else round(100 * (1 - p) / p)
    return 'Even' if v == 100 else f'-{v}' if p > 0.5 else f'+{v}'


def novig(g):
    """The home team's chance by the books' two moneylines, their cut taken out; None with no price."""
    m = ((g.get('fo') or {}).get('game') or {}).get('ml') or {}
    if not m.get('home') or not m.get('away'):
        return None
    a, h = implied(m['away']), implied(m['home'])
    return h / (a + h)


def chance(key, gap):
    """The chance to win for a team this many rating points better."""
    if CFG[key].get('ml'):
        return 1 / (1 + math.exp(-gap / PT))
    return 0.5 * (1 + math.erf(gap / CFG[key]['sd'] / math.sqrt(2)))


def by_two(key, p):
    """Hockey: the favorite's chance to win by 2 or more (-1.5) from its chance to win."""
    a, b = CFG[key]['puck']
    return 1 / (1 + math.exp(-(a + b * math.log(p / (1 - p)))))


def is_ml(key):
    return bool(CFG[key].get('ml'))


def unit(key):
    return CFG[key]['w']['unit'] if is_ml(key) else 'points'


def group(key):
    """Who the ratings cover, in words."""
    return 'the power conferences' if CFG[key].get('only') else label(key).lower() if key in sports.COLLEGE else 'MLB' if key == 'mlb' else 'the ' + label(key)


_ONLY = {}


def only(key):
    """The teams that get a rating on the site; None for every team."""
    if not CFG[key].get('only'):
        return None
    p = data_file(key)
    stamp = os.path.getmtime(p)
    if _ONLY.get(key, (None,))[0] != stamp:
        import line_moves
        with open(p, encoding='utf-8') as f:
            T = json.load(f)['teams']
        _ONLY[key] = (stamp, {t for t, x in T.items() if line_moves.is_power(key, x.get('conference') or '')})
    return _ONLY[key][1]


def edge(key):
    """Home court, home field, home ice."""
    return CFG[key].get('edge', CFG[key]['court'])


def row(g, key=None):
    """(home spread, total, (away, home) final) of the full game; None where it isn't posted or played. Hockey's "spread" is the
    gap its no-vig moneyline stands for, in rating points, so everything after it works the same."""
    if key and is_ml(key):
        p = novig(g)
        o = (g.get('fo') or {}).get('game') or {}
        sc = (g['as'], g['hs']) if g.get('state') == 'final' and g.get('as') is not None else None
        return None if p is None else -PT * math.log(p / (1 - p)), (o.get('total') or {}).get('line'), sc
    o = (g.get('fo') or {}).get('game') or {}
    r = (g.get('fr') or {}).get('game') or {}
    line = ((o.get('ats') or {}).get('home') or {}).get('line')
    return line, (o.get('total') or {}).get('line'), r.get('sc') if g.get('state') == 'final' else None


def _pairs(obs, half, day, signed):
    """The fading games added up once: {team: {opponent: weight}}, each team's own sums (see fit and fit_total)."""
    K, S, H, w = defaultdict(lambda: defaultdict(float)), defaultdict(float), defaultdict(float), defaultdict(float)
    for a, h, v, d, nt in obs:
        k = 0.5 ** ((day - d).days / half)
        K[a][h] += k
        K[h][a] += k
        S[h] += k * v
        S[a] += -k * v if signed else k * v
        w[a] += k
        w[h] += k
        if not nt:
            H[h] += k
            H[a] -= k
    return {t: list(o.items()) for t, o in K.items()}, S, H, w


def fit(obs, half, day, hold=0.5):
    """({team: points better than average}, home edge) from [(away, home, home margin, day, neutral)]."""
    if not obs:
        return {}, 0.0
    K, S, H, w = _pairs(obs, half, day, True)
    hw = sum(v for v in H.values() if v > 0)
    hs, hk = 0.0, 0.0
    for a, h, m, d, nt in obs:
        if not nt:
            k = 0.5 ** ((day - d).days / half)
            hs, hk = hs + k * m, hk + k
    r, edge = dict.fromkeys(K, 0.0), 0.0
    for _ in range(300):   # each pass uses the newest numbers, until nothing moves
        big = 0.0
        for t, opp in K.items():
            v = (S[t] - edge * H[t] + sum(k * r[o] for o, k in opp)) / (w[t] + hold)
            big, r[t] = max(big, abs(v - r[t])), v
        edge = (hs - sum(r[t] * H[t] for t in K)) / hk if hk and hw else 0.0
        if big < 0.002:
            break
    mean = sum(r.values()) / len(r)
    return {t: v - mean for t, v in r.items()}, edge


def fit_total(obs, half, day, hold=0.5):
    """({team: points added to a total}, the average game) from [(away, home, total, day)]."""
    if not obs:
        return {}, 0.0
    K, S, _H, w = _pairs([(*x, True) for x in obs], half, day, False)
    ks = sum(w.values()) / 2
    whole = sum(S.values()) / 2
    avg, T = whole / ks, dict.fromkeys(K, 0.0)
    for _ in range(300):
        big = 0.0
        for t, opp in K.items():
            v = (S[t] - avg * w[t] - sum(k * T[o] for o, k in opp)) / (w[t] + hold)
            big, T[t] = max(big, abs(v - T[t])), v
        avg = (whole - sum(T[t] * w[t] for t in K)) / ks
        if big < 0.002:
            break
    mean = sum(T.values()) / len(T)
    return {t: v - mean for t, v in T.items()}, avg + 2 * mean


def rate(games, key, day):
    """Every team's ratings from the games before `day`."""
    c = CFG[key]
    lines, scores, lt, st = [], [], [], []
    for g, ln, tl, sc, d in games:
        if d >= day:
            break
        a, h, n = g['away'], g['home'], bool(g.get('neutral'))
        lines.append((a, h, -ln, d, n))
        m = sc[1] - sc[0]
        if c.get('ml') and g.get('ot'):   # overtime and shootouts: a 1-goal game, whoever won
            m = 1 if m > 0 else -1
        scores.append((a, h, max(-c['cap'], min(c['cap'], m)) * c.get('per', 1), d, n))
        if tl is not None:
            lt.append((a, h, tl, d))
            st.append((a, h, sum(sc), d))
    A, ha = fit(lines, c['books'], day, c['hold'])
    B, hb = fit(scores, c['scores'], day, c.get('shold', c['hold']))
    TA, ta = fit_total(lt, c['books'], day, c['hold'])
    TB, tb = fit_total(st, c['scores'], day, c.get('shold', c['hold']))
    keep = only(key)
    if keep is not None:   # 100 is the middle of the teams shown; the gaps between them don't change
        cut = lambda r: ({t: v - m for t, v in r.items() if t in keep}, m) if (m := sum(v for t, v in r.items() if t in keep) / max(1, sum(1 for t in r if t in keep))) is not None else None
        A, B = cut(A)[0], cut(B)[0]
        (TA, ma), (TB, mb) = cut(TA), cut(TB)
        ta, tb = ta + 2 * ma, tb + 2 * mb
    mix = c.get('mix', 0.5)
    out = {}
    for t in A:
        p = A[t] * (1 - mix) + B.get(t, 0) * mix
        x = (TA.get(t, 0) + TB.get(t, 0)) / 2
        out[t] = {'power': p, 'books': A[t], 'played': B.get(t, 0), 'total': x, 'tbooks': TA.get(t, 0), 'tplayed': TB.get(t, 0), 'off': (p + x) / 2, 'def': (p - x) / 2}
    return {'teams': out, 'home': ha * (1 - mix) + hb * mix, 'avg': (ta + tb) / 2, 'bavg': ta}


def load(key, now=None):
    """The sport's ratings now, a week ago and week by week. None before enough games."""
    now = now or datetime.now(timezone.utc)
    p = data_file(key)
    if not has_page(key):
        return None
    stamp = (os.path.getmtime(p), now.astimezone(front.ET).date())
    if _CACHE.get(key, (None,))[0] == stamp:
        return _CACHE[key][1]
    with open(p, encoding='utf-8') as f:
        doc = json.load(f)
    seen, games, ahead = set(), [], []
    for rows in doc['games'].values():
        for g in rows:
            if g['id'] in seen or g['home'] not in doc['teams'] or g['away'] not in doc['teams']:
                continue
            seen.add(g['id'])
            if not g.get('fo') and 'game' in (g.get('odds') or {}):   # college baseball: its one segment is the full game
                g['fo'], g['fr'] = g['odds'], g.get('res')
            ln, tl, sc = row(g, key)
            if ln is None:
                continue
            d = day_of(g)
            if sc and d < stamp[1]:   # tonight's finals count tomorrow: the ratings hold still all day, so a game's number never moves under it
                games.append((g, ln, tl, sc, d))
            if d >= stamp[1] - timedelta(days=6) and (only(key) is None or {g['home'], g['away']} <= only(key)):
                ahead.append((g, ln, tl, d))
    games.sort(key=lambda x: x[0]['start'])
    ahead.sort(key=lambda x: x[0]['start'])
    out = None
    if len(games) >= 1.5 * CFG[key]['n']:   # about 3 games a team
        last = games[-1][4]
        end = last + timedelta(days=1)
        now_r, week = rate(games, key, end), rate(games, key, end - timedelta(days=7))
        weeks, d = [], games[0][4] + timedelta(days=CFG[key]['warm'])
        early = rate(games, key, d)['bavg']
        while d < end:
            weeks.append((d, rate(games, key, d)['teams']))
            d += timedelta(days=7)
        if weeks and (end - weeks[-1][0]).days < 3:   # the last full week and today, not two points a day apart
            weeks.pop()
        weeks.append((last, now_r['teams']))
        out = {'now': now_r, 'week': week['teams'], 'weeks': weeks, 'early': early, 'games': games, 'ahead': ahead, 'season': doc.get('seasonLabel') or '',
               'today': stamp[1], 'last': last}
    _CACHE[key] = (stamp, out)
    return out


def pre(doc, key, day):
    """The ratings a game was played on: now's, or that morning's for an earlier day this week (football)."""
    return doc['now'] if day > doc['last'] else rate(doc['games'], key, day)


def parts(R, g):
    """One game by the ratings, in the numbers the pages show, so a page and Make Your Own Line always agree."""
    T, a, h = R['teams'], g['away'], g['home']
    p = {'ra': round(100 + T[a]['power'], 1), 'rh': round(100 + T[h]['power'], 1), 'e': 0.0 if g.get('neutral') else round(R['home'], 1),
         'ta': round(T[a]['total'], 1), 'th': round(T[h]['total'], 1), 'avg': round(R['avg'], 1)}
    m = round(p['rh'] - p['ra'] + p['e'], 1)
    return dict(p, gap=m, spread=half(m), total=half(round(p['avg'] + p['ta'] + p['th'], 1)))


def half(v):
    """To the nearest half point, a quarter up, the way the tool's script rounds."""
    x = int(abs(v) * 2 + 0.5 + 1e-9) / 2
    return x if v >= 0 else -x


def num(v):
    return f'{v:g}'


def an(v):
    return f'{"an" if num(v).startswith(("8", "11", "18")) and not num(v).startswith(("110", "180")) else "a"} {num(v)}'


def pc(p):
    return f'{100 * p:.0f}%'


def a_pc(p):
    """a 75%, an 88%."""
    x = pc(p)
    return f'{"an" if x.startswith("8") or x in ("11%", "18%") else "a"} {x}'


def r100(v):
    return f'{100 + v:.1f}'


def sgn(v):
    v = round(v, 1) + 0.0
    return f'{v:+.1f}' if v else '0.0'


def ats(doc, team):
    """[wins, losses, pushes, the spread's average margin, the real one, games]."""
    w = l = p = 0
    exp, got = [], []
    for g, ln, _tl, sc, _d in doc['games']:
        if team not in (g['home'], g['away']):
            continue
        k = 1 if g['home'] == team else -1
        m = sc[1] - sc[0]
        exp.append(-ln * k)
        got.append(m * k)
        x = (m + ln) * k
        w, l, p = w + (x > 0), l + (x < 0), p + (x == 0)
    n = max(1, len(exp))
    return w, l, p, sum(exp) / n, sum(got) / n, len(exp)


def ou(doc, team):
    """[Overs, Unders, pushes, the posted total's average, the real one]."""
    o = u = p = n = 0
    ln = got = 0.0
    for g, _ln, tl, sc, _d in doc['games']:
        if tl is None or team not in (g['home'], g['away']):
            continue
        x = sum(sc)
        o, u, p, n, ln, got = o + (x > tl), u + (x < tl), p + (x == tl), n + 1, ln + tl, got + x
    return o, u, p, ln / max(1, n), got / max(1, n)


def rec(w, l, p=0):
    return f'{round(100 * w / (w + l)) if w + l else 0}% ({w}-{l}{f"-{p}" if p else ""})'


# ------------------------------------------------------------------ pieces
def sport(key):
    import futures_pages
    return futures_pages.sport(key)


def nick(sp, t):
    x = sp.team(t) or {}
    return x.get('nickname') or x.get('short') or sp.code(t)


def who(sp, t, cap=True):
    """"The Spurs"; college: "Illinois"."""
    return esc(nick(sp, t)) if sp.key in sports.COLLEGE else f'{"The" if cap else "the"} {esc(nick(sp, t))}'


def vb(sp, many, one):
    return one if sp.key in sports.COLLEGE else many


def cell(sp, t, root):
    """The logo and the name, linked: the whole name on a computer (San Antonio Spurs), the code on phones (Chris, Dec 31); college the school."""
    n, f = esc(nick(sp, t)), esc(sp.full_name(t))
    name = f'<span class="pwr-l">{f}</span><span class="pwr-s">{esc(sp.code(t))}</span>' if sp.key not in sports.COLLEGE else f'<span>{n}</span>'
    href = sp.team_href(t, root)
    inner = f'{sp.badge(t, 24, root)}{name}'
    return f'<a class="gm-team pwr-team" href="{href}" title="{f}">{inner}</a>' if href else f'<span class="pwr-team" title="{f}">{inner}</span>'


def over(doc):
    """The season is done: no game left on the board and none in three weeks. The page then holds the final ratings."""
    return not any(x[3] >= doc['today'] for x in doc['ahead']) and (doc['today'] - doc['last']).days > 21


def updated(doc):
    d = doc['last']
    if over(doc):
        return f'Final ratings for the {doc["season"]} season.'
    return f'Through games of {d.strftime("%A, %b")} {d.day}. Updated every day.'


def opens(key, total):
    """How many teams the table opens with on a computer (Chris, Dec 31): every one in the pros; college the top 25, then 10 more a tap."""
    return min(total, TOP) if key in sports.COLLEGE else total


GAMES, MOVES = 10, 10   # rows a side card opens with (Chris, Dec 31: 10 games, then Show all)
TOP, STEP = 25, 10


def table(kind, heads, rows, n, top, col=False):
    """col: college, where the page's script keeps the count, the conference and the search."""
    th = ''.join(f'<th scope="col"{c}>{h}</th>' for h, c in heads)
    return (f'<div class="st-card pwr-card"><table class="pwr-tab pwr-{kind}"{" data-pwr-col" if col else ""}><thead><tr>{th}</tr></thead><tbody>{rows}</tbody></table></div>'
            + (f'<p class="pwr-none" data-pwr-none hidden>No team matches that.</p><button type="button" class="seg-btn pwr-all" data-pwr-ten>Show {STEP} more</button>' if col else '')
            + (f'<button type="button" class="seg-btn pwr-all{" pwr-pho" if top >= n else ""}" data-pwr-all data-top="{top}">Show all teams</button>' if n > 10 and not col else ''))


def find_attrs(key, sp, t):
    """College rows carry their conference and names, for the dropdown and the search."""
    if key not in sports.COLLEGE:
        return ''
    import line_moves
    x = sp.team(t)
    c = x.get('conference') or ''
    tm = ' '.join(str(x.get(k) or '') for k in ('short', 'name', 'code')).lower()
    return f' data-cf="|{"g:p" if line_moves.is_power(key, c) else "g:m"}|{esc(line_moves.conf_short(c))}|" data-tm="{esc(tm)}"'


def finder(key, doc, sp):
    """College: pick a conference or search a team (Chris, Dec 31). It drives both tables; a team keeps its national rank."""
    if key not in sports.COLLEGE:
        return ''
    import conferences, line_moves
    cs = {line_moves.conf_short(sp.team(t).get('conference') or '') for t in doc['now']['teams']} - {''}
    power = [c for c in (line_moves.conf_short(x) for x in conferences.POWER.get(key, [])) if c in cs]
    pw, mid = conferences.GROUPS[key]
    if CFG[key].get('only'):
        return ('<div class="lm-filt"><select class="conf-select" data-pwr-conf aria-label="Conference"><option value="">All power conferences</option>'
                + ''.join(f'<option value="{esc(c)}">{esc(c)}</option>' for c in power)
                + '</select><input type="search" class="lm-q" data-pwr-q placeholder="Find a team" aria-label="Find a team" autocomplete="off"></div>')
    og = lambda lab, xs: (f'<optgroup label="{esc(lab)}">' + ''.join(f'<option value="{esc(c)}">{esc(c)}</option>' for c in xs) + '</optgroup>') if xs else ''
    return ('<div class="lm-filt"><select class="conf-select" data-pwr-conf aria-label="Conference">'
            f'<option value="">All conferences</option><option value="g:p">{esc(pw)}</option><option value="g:m">{esc(mid)}</option>'
            + og(pw, power) + og(mid, sorted(c for c in cs if c not in power)) + '</select>'
            '<input type="search" class="lm-q" data-pwr-q placeholder="Find a team" aria-label="Find a team" autocomplete="off"></div>')


def board(key, doc, sp, root):
    T, W, end = doc['now']['teams'], doc['week'], over(doc)
    rows, top = '', opens(key, len(T))
    for i, t in enumerate(sorted(T, key=lambda t: -T[t]['power']), 1):
        x = T[t]
        q = chance(key, round(x['power'], 1))
        ch = round(x['power'] - W[t]['power'], 1) + 0.0 if t in W else 0.0
        tone = ' pwr-up' if ch >= 0.5 else ' pwr-dn' if ch <= -0.5 else ''
        rows += (f'<tr{" hidden" if i > top else ""}{find_attrs(key, sp, t)}><td class="pwr-n">{i}</td><th scope="row">{cell(sp, t, root)}</th><td class="pwr-p">{r100(x["power"])}</td>'
                 + (f'<td data-l="Win">{pc(q)}</td><td data-l="Price">{fair(q)}</td><td data-l="Total">{sgn(x["total"])}</td>' if is_ml(key) else
                    f'<td data-l="Offense">{r100(x["off"])}</td><td data-l="Defense">{r100(x["def"])}</td><td data-l="Total">{sgn(x["total"])}</td>')
                 + ('' if end else f'<td data-l="This week" class="pwr-w{tone}">{sgn(ch)}</td>') + '</tr>')
    return table('sp', [(h, '') for h in ('#', 'Team', 'Power') + (('Chance to win', 'Projected price') if is_ml(key) else ('Offense', 'Defense')) + ('Total',) + (() if end else ('This week',))], rows, len(T), top, key in sports.COLLEGE)


def totals_board(key, doc, sp, root):
    """Every team by the points it adds to a total (Chris, Dec 29: "a whole column of all the teams, like what we did with power").
    Dec 30: "I don't understand those columns at all" (books early, books now, really played): now the points, what its games
    really average and its Over-Under record, all one size."""
    T = doc['now']['teams']
    rows, top = '', opens(key, len(T))
    for i, t in enumerate(sorted(T, key=lambda t: -T[t]['total']), 1):
        x = T[t]
        o, u, p, _l, real = ou(doc, t)
        side, a, b = ('Even', o, u) if o == u else ('Over', o, u) if o > u else ('Under', u, o)
        rows += (f'<tr{" hidden" if i > top else ""}{find_attrs(key, sp, t)}><td class="pwr-n">{i}</td><th scope="row">{cell(sp, t, root)}</th>'
                 f'<td class="pwr-p {"pwr-ov" if x["total"] > 0 else "pwr-un"}">{sgn(x["total"])}</td>'
                 f'<td data-l="Game average">{real:.1f}</td>'
                 f'<td data-l="Over-Under" class="pwr-r"><span class="nw">{side} {rec(a, b, p)}</span></td></tr>')
    sw = ('<div class="seg-toggle pwr-flip" role="group" aria-label="Sort"><button type="button" class="seg-btn" data-pwr-f="add" aria-pressed="true">Highest</button>'
          '<button type="button" class="seg-btn" data-pwr-f="off" aria-pressed="false">Lowest</button></div>')
    return sw + table('to', [('#', ''), ('Team', ''), (f'{unit(key).capitalize()} added', ''), ('Game average', ''), ('Over-Under', '')], rows, len(T), top, key in sports.COLLEGE)


def slate(key, doc):
    """(heading, today's games with a line, started and final ones too), football this week's; none: the next day with one."""
    G, d0 = doc['ahead'], doc['today']
    if key in ('nfl', 'ncaaf'):
        tue = d0 - timedelta(days=(d0.weekday() - 1) % 7)   # Tuesday to Monday
        wk = lambda s: [x for x in G if s <= x[3] < s + timedelta(days=7)]
        rows = wk(tue)
        if rows:
            return 'This week', rows
        nxt = next((x[3] for x in G if x[3] >= d0), None)
        return ('Next up', wk(nxt - timedelta(days=(nxt.weekday() - 1) % 7))) if nxt else ('', [])
    d1 = next((x[3] for x in G if x[3] >= d0), None)
    if not d1:
        return '', []
    head = 'Tonight' if d1 == d0 else 'Tomorrow' if (d1 - d0).days == 1 else f'{d1.strftime("%A, %b")} {d1.day}'
    return head, [x for x in G if x[3] == d1]


def final(sp, g):
    sc = row(g)[2]
    return f'<small>Final: <span class="nw">{esc(sp.code(g["away"]))} {sc[0]}</span>, <span class="nw">{esc(sp.code(g["home"]))} {sc[1]}</span></small>' if sc else ''


def tool(root, key, g):
    return f'{root}{MYL}#{key}:{g["away"]}:{g["home"]}'


def tonight(key, doc, sp, root, totals=False):
    """Today's matchups (Chris, Dec 31): the day's games, our number next to the odds now, Spread | Total on top, both logos. A game
    stays up all night; a tap opens it in Make Your Own Line. totals: the view it opens on."""
    head, rows = slate(key, doc)
    if key in sports.COLLEGE:   # a long card: the best teams' games first
        T = doc['now']['teams']
        rows = sorted(rows, key=lambda x: -sum(T[t]['power'] for t in (x[0]['home'], x[0]['away']) if t in T))
    side = 'Moneyline' if is_ml(key) else 'Spread'
    off = lambda total: '' if total == totals else ' hidden'
    out = ''
    for n, (g, ln, tl, d) in enumerate(rows, 1):
        a, h = g['away'], g['home']
        p = parts(pre(doc, key, d), g)
        if is_ml(key):
            m = g['fo']['game']['ml']
            fav = h if m['home'] <= m['away'] else a   # the books' favorite, both prices from its side
            q = chance(key, p['gap'])
            ours, odds = fair(q if fav == h else 1 - q), f"{m['home'] if fav == h else m['away']:+d}"
        else:
            fav = h if ln < 0 or (ln == 0 and p['spread'] >= 0) else a   # the books' favorite, both numbers from its side
            k = -1 if fav == h else 1
            tx = lambda v: 'PK' if v == 0 else f'{v:+g}'
            ours, odds = tx(p['spread'] * k), tx(ln * -k)
        # college: the code everywhere, so every game is one line (Chris, Dec 31)
        word = lambda x: (f'<span title="{esc(nick(sp, x))}">{esc(sp.code(x))}</span>' if key in sports.COLLEGE else
                          f'<span class="pwr-l">{esc(nick(sp, x))}</span><span class="pwr-s">{esc(sp.code(x))}</span>')
        t = lambda x, c='': f'<span class="pwr-gt{c}">{sp.badge(x, 20, root)}{word(x)}</span>'
        name = f'<span class="pwr-gm">{t(fav, " pwr-fav")}<i>{"vs" if fav == h else "at"}</i>{t(a if fav == h else h)}</span>'
        cells = lambda o, b, total: f'<td data-g="{int(total)}"{off(total)}>{o}</td><td data-g="{int(total)}" class="pwr-mut"{off(total)}>{b}</td>'
        out += (f'<tr{" hidden" if n > GAMES else ""}><th scope="row"><a href="{tool(root, key, g)}">{name}{final(sp, g)}</a></th>'
                f'{cells(ours, odds, False)}{cells(num(p["total"]), num(tl) if tl is not None else "-", True)}</tr>')
    if not out:
        return ''
    more = f'<button type="button" class="seg-btn pwr-all" data-pwr-rows>Show all {len(rows)} games</button>' if len(rows) > GAMES else ''
    far = ' ' + CFG[key]['w']['far'] if is_ml(key) else ' If we&rsquo;re far apart, check for injuries and rest first.'
    if key == 'ncaaf' and doc['today'].month in (12, 1):
        far = ' In bowl games, a big difference is often players sitting out.'
    title = {'Tonight': 'Today&rsquo;s matchups', 'Tomorrow': 'Tomorrow&rsquo;s matchups', 'This week': 'This week&rsquo;s matchups'}.get(head, f'Matchups, {esc(head)}')
    btn = lambda total, w: f'<button type="button" class="seg-btn" data-pwr-g="{int(total)}" aria-pressed="{str(total == totals).lower()}">{w}</button>'
    note = lambda total, w, x: f'<p data-g="{int(total)}"{off(total)}><b>RTYB</b> is the projected {w} from our ratings. <b>Odds</b> is the current {w}.{x}</p>'
    return (f'<section class="st-card pwr-box pwr-day"><h2>{title}</h2><div class="seg-toggle" role="group" aria-label="Which number">{btn(False, side)}{btn(True, "Total")}</div>'
            f'<table class="pwr-mini pwr-go"><thead><tr><th scope="col">Matchup</th><th scope="col">RTYB</th><th scope="col">Odds</th></tr></thead><tbody>{out}</tbody></table>{more}'
            f'{note(False, side.lower(), " The favorite is listed first." + far)}{note(True, "total", "")}'
            f'<p>Tap a game to change the numbers yourself in <a href="{root}{MYL}#{key}">Make Your Own Line</a>.</p></section>')


def movers(key, doc, sp, root, totals=False):
    """Every team's rating at the start of the season and now, the biggest moves first, Up | Down (Chris, Dec 30: "put open,
    current, just put 2 columns... pills where it says up or down... all the teams"). The same number as the table's."""
    a, b = doc['weeks'][0][1], doc['now']['teams']
    f, show = ('total', sgn) if totals else ('power', r100)
    ch = sorted(((round(b[t][f], 1) - round(a[t][f], 1), t) for t in b if t in a), key=lambda x: -x[0])
    up, dn = [x for x in ch if x[0] >= 0.05], [x for x in ch[::-1] if x[0] <= -0.05]
    if not up or not dn:
        return ''
    def body(xs, k, off):
        return (f'<tbody data-pwr-m="{k}"{" hidden" if off else ""}>' + ''.join(
            f'<tr{" hidden" if i >= MOVES else ""}><th scope="row">{cell(sp, t, root)}</th><td class="pwr-mut">{show(a[t][f])}</td><td>{show(b[t][f])}</td><td class="{"pwr-au" if k == "up" else "pwr-ad"}">{sgn(_c)}</td></tr>'
            for i, (_c, t) in enumerate(xs)) + '</tbody>')
    return (f'<section class="st-card pwr-box pwr-move"><h2>Biggest movers</h2><div class="seg-toggle" role="group" aria-label="Which way"><button type="button" class="seg-btn" data-pwr-ud="up" aria-pressed="true">Up</button>'
            f'<button type="button" class="seg-btn" data-pwr-ud="dn" aria-pressed="false">Down</button></div>'
            f'<table class="pwr-mini"><thead><tr><th scope="col">Team</th><th scope="col">Open</th><th scope="col">{'Final' if over(doc) else '<span class="pwr-l">Current</span><span class="pwr-s">Now</span>'}</th><th scope="col">Change</th></tr></thead>{body(up, "up", False)}{body(dn, "dn", True)}</table>'
            + ('<button type="button" class="seg-btn pwr-all" data-pwr-rows>Show all</button>' if max(len(up), len(dn)) > MOVES else '') +
            f'<p>{began(key, doc)}</p></section>')


def began(key, doc):
    d = doc['weeks'][0][0]
    if CFG[key].get('only'):
        return f'The open rating is from {d.strftime("%b")} {d.day}, once every team had played a few weeks.'
    return f'The open rating is from the start of the {doc["season"]} season.'


def best(key, doc, sp):
    T = doc['now']['teams']
    by = sorted(T, key=lambda t: -T[t]['power'])
    lab, cw = label(key), CFG[key]['court']
    n, N, v = (lambda t: who(sp, t, False)), (lambda t: who(sp, t)), (lambda t: r100(T[t]['power']))
    off, dfn = max(T, key=lambda t: T[t]['off']), max(T, key=lambda t: T[t]['def'])
    gap = T[by[0]]['power'] - T[by[-1]]['power']
    are, have = vb(sp, 'are', 'is'), vb(sp, 'have', 'has')
    ends = (f'{N(off)} {have} the best offense at {r100(T[off]["off"])} and the best defense at {r100(T[dfn]["def"])}.' if off == dfn else
            f'{N(off)} {have} the best offense at {r100(T[off]["off"])}. {N(dfn)} {have} the best defense at {r100(T[dfn]["def"])}.')
    return (f'<section class="fu-about"><h2>Who has the best {lab} power rating?</h2>'
            f'<p>{N(by[0])} {are} first at {v(by[0])}, then {n(by[1])} at {v(by[1])} and {n(by[2])} at {v(by[2])}. {N(by[-1])} {are} last at {v(by[-1])}. '
            + (f'{CFG[key]["w"]["on"].capitalize()}, our ratings give {n(by[0])} {a_pc(chance(key, gap))} chance to beat {n(by[-1])}. That&rsquo;s a fair price of {fair(chance(key, gap))}.</p>{against_ml(key, doc, sp)}</section>' if is_ml(key) else
               f'On a neutral {cw}, our ratings would make {n(by[0])} {an(half(gap))}-point favorite over {n(by[-1])}.</p><p>{ends}</p>{against(doc, sp)}</section>'))


def against(doc, sp):
    """Who the books keep missing on, in two sentences (Chris, Dec 30: "we could put that as a text sentence")."""
    R = {t: ats(doc, t) for t in doc['now']['teams']}
    R = {t: r for t, r in R.items() if r[5] >= 10}
    share = lambda t: R[t][0] / max(1, R[t][0] + R[t][1])
    miss = lambda t: R[t][4] - R[t][3]
    say = lambda v: 'to break even' if abs(v) < 0.05 else f'to {"win" if v > 0 else "lose"} by {abs(v):.1f} a game'
    did = lambda v: 'broken even' if abs(v) < 0.05 else f'{"won" if v > 0 else "lost"} by {abs(v):.1f}'
    hi, lo = max((t for t in R if share(t) >= 0.55), key=miss, default=None), min((t for t in R if share(t) <= 0.45), key=miss, default=None)
    line = lambda t, verb: (f'<p>{who(sp, t)} {vb(sp, "have", "has")} {verb} the spread by the most. The books expected them {say(R[t][3])} and they&rsquo;ve {did(R[t][4])}, '
                            f'covering <b class="nw">{rec(*R[t][:3])}</b>.</p>')
    out = (line(hi, 'beaten') if hi else '') + (line(lo, 'missed') if lo else '')
    return f'<h2>Who keeps beating the spread?</h2>{out}' if out else ''


def wins(doc, team):
    """Hockey: (wins, losses, the wins the books' prices expected)."""
    w = l = 0
    e = 0.0
    for g, ln, _tl, sc, _d in doc['games']:
        if team not in (g['home'], g['away']):
            continue
        k = 1 if g['home'] == team else -1
        e += 1 / (1 + math.exp(ln * k / PT))
        won = (sc[1] - sc[0]) * k > 0
        w, l = w + won, l + (not won)
    return w, l, e


def against_ml(key, doc, sp):
    """The moneyline sports' version of who keeps beating the spread: wins against what the prices expected."""
    R = {t: wins(doc, t) for t in doc['now']['teams']}
    R = {t: r for t, r in R.items() if r[0] + r[1] >= 10}
    if not R:
        return ''
    d = lambda t: R[t][0] - R[t][2]
    hi, lo = max(R, key=d), min(R, key=d)
    tail = ' in the games with odds' if CFG[key].get('only') else ' with overtime counted' if key == 'nhl' else ''
    v = (lambda many, one, past: past if over(doc) else vb(sp, many, one))
    line = lambda t, did: (f'<p>{who(sp, t)} {did} by the most. {vb(sp, "Their", "Its")} prices added up to about {R[t][2]:.0f} wins and {vb(sp, "they", "it")} {v("have", "has", "won")} {R[t][0]}, '
                           f'for a record of <b class="nw">{rec(*R[t][:2])}</b>{tail}.</p>')
    return '<h2>Who keeps beating the price?</h2>' + (line(hi, v("have beaten", "has beaten", "beat") + ' the prices') if d(hi) > 0.5 else '') + (line(lo, v("have fallen", "has fallen", "fell") + ' short of the prices') if d(lo) < -0.5 else '')


# ------------------------------------------------------------------ how a moneyline is made (Chris, Dec 31)
CHART = {'nba': (1, 3, 5, 7, 10, 14), 'wnba': (1, 3, 5, 7, 10, 14), 'ncaab': (1, 3, 5, 7, 10, 15), 'nfl': (1, 3, 6, 7, 10, 14), 'ncaaf': (1, 3, 7, 10, 14, 21),
         'nhl': (0, 5, 10, 15, 20, 25), 'mlb': (0, 5, 10, 15, 20, 30), 'ncaabase': (0, 5, 10, 20, 30, 40)}


def example(key, doc, sp):
    """(away, home, parts, (away, home) prices or None): the day's game our number is closest to the books on, a clear favorite."""
    best = None
    for g, _ln, _tl, d in slate(key, doc)[1]:
        b = novig(g)
        if b is None:
            continue
        p = parts(pre(doc, key, d), g)
        q = chance(key, p['gap'])
        if not 0.55 <= max(q, 1 - q) <= 0.85 or (q > 0.5) != (b > 0.5):
            continue
        off = abs(q - b)
        if key in sports.COLLEGE:   # the best teams' game among the ones we're close on (Chris, Dec 31: "Why is Charlotte -146?")
            R = doc['now']['teams']
            off = (off > 0.03, -sum(R[t]['power'] for t in (g['away'], g['home']) if t in R) if off <= 0.03 else off)
        if best is None or off < best[0]:
            m = g['fo']['game']['ml']
            best = (off, g['away'], g['home'], p, (m['away'], m['home']), bool(g.get('neutral')))
    if best:
        return best[1:]
    T = doc['now']['teams']
    by = sorted(T, key=lambda t: -T[t]['power'])
    h, a = by[0], by[len(by) // 3]
    return a, h, parts(doc['now'], {'away': a, 'home': h}), None, False


def lesson(key, doc, sp, root):
    """Two cards: one real game from the ratings to the price, and the chart that turns any gap into a price."""
    a, h, p, ml, neutral = example(key, doc, sp)
    cw, ic = CFG[key]['court'], edge(key)
    q = chance(key, p['gap'])
    fav, dog = (h, a) if q >= 0.5 else (a, h)
    k = 1 if fav == h else -1
    q = max(q, 1 - q)
    F, D = esc(nick(sp, fav)), esc(nick(sp, dog))
    r = lambda t: p['rh'] if t == h else p['ra']
    price = None if ml is None else ml[1] if fav == h else ml[0]
    other = None if ml is None else ml[0] if fav == h else ml[1]
    tr = lambda n, v, c='': f'<tr{c}><th scope="row">{n}</th><td>{v}</td></tr>'
    rows = (tr(f'{F} rating', f'{r(fav):.1f}') + tr(f'{D} rating', f'{r(dog):.1f}') + tr('The gap', sgn(r(fav) - r(dog)))
            + ('' if neutral else tr(f'Home {ic} edge for {"the " if key not in sports.COLLEGE else ""}{esc(nick(sp, h))}', sgn(p['e'] * k)))
            + tr(f'{F} by' if not is_ml(key) else 'Total gap', f'{abs(p["gap"]):.1f}', ' class="pwr-res"') + tr('Chance to win', f'{100 * q:.1f}%') + tr('Projected moneyline', fair(q), ' class="pwr-res"')
            + (tr('Books&rsquo; price', f'{price:+d}') if price else ''))
    cut = ''
    if price:
        x, y = 100 * implied(price), 100 * implied(other)
        cut = (f'<p><b>The books&rsquo; cut:</b> {price:+d} stands for {x:.1f}% and {other:+d} on {who(sp, dog, False)} stands for {y:.1f}%. That adds up to {x + y:.1f}%, and everything over 100 is theirs. '
               f'Take it out and the books have {who(sp, fav, False)} at {100 * x / (x + y):.1f}%.</p>')
    title = f'Why {"are" if key not in sports.COLLEGE else "is"} {who(sp, fav, False)} {price:+d}?' if price else 'How a moneyline is made'
    chart = ''
    for g in CHART[key]:
        c = chance(key, g)
        first = (str(g) if is_ml(key) else f'-{g}')
        chart += f'<tr><th scope="row">{first}</th><td>{pc(c)}</td><td>{fair(c)}</td><td>{fair(1 - c)}</td></tr>'
    if is_ml(key):
        e, w = by_two(key, q), CFG[key]['w']
        after = (f'<p>The gap is one rating minus the other, with home {ic} added. In a close game, 1 point is about 1% of win chance.</p><p><b>What about the {w["line"]}?</b> It asks one more thing: how often does the favorite win by 2 or more? '
                 f'{who(sp, fav)} {vb(sp, "are", "is")} {pc(q)} to win but only {pc(e)} to win by 2, so -1.5 is a fair {fair(e)} instead of {fair(q)}.</p>')
    else:
        after = ('<p>The bigger the spread, the safer the favorite, and the more you pay to take it straight up. We got these from three seasons of closing spreads and moneylines.</p>')
    return (f'<div class="pwr-half pwr-learn"><section class="st-card pwr-box"><h2>{title}</h2><table class="pwr-mini"><tbody>{rows}</tbody></table>{cut}</section>'
            f'<section class="st-card pwr-box"><h2>{"From the gap to a moneyline" if is_ml(key) else "From a spread to a moneyline"}</h2><table class="pwr-mini pwr-conv"><thead><tr><th scope="col">{"Gap" if is_ml(key) else "Spread"}</th><th scope="col">Chance to win</th>'
            f'<th scope="col">Favorite</th><th scope="col">Underdog</th></tr></thead><tbody>{chart}</tbody></table>{after}'
            f'<p><b>To do it yourself:</b> a 60% team is 60 divided by 40, times 100. That&rsquo;s -150. <a href="{root}betting-guides/moneyline/">More on the moneyline</a></p></section></div>')


def total_example(key, doc, sp):
    """(away, home, parts, the books' total or None): the day's game we're close to the books on, one team adding and one taking off if there is one."""
    best, T = None, doc['now']['teams']
    for g, _ln, tl, d in slate(key, doc)[1]:
        if tl is None:
            continue
        p = parts(pre(doc, key, d), g)
        off = abs(p['total'] - tl)
        k = (off > (1 if unit(key) == 'runs' else 0.5 if is_ml(key) else 2), p['ta'] * p['th'] >= 0, -min(abs(p['ta']), abs(p['th'])) if key not in sports.COLLEGE else -sum(T[t]['power'] for t in (g['away'], g['home'])), off)
        if best is None or k < best[0]:
            best = (k, g['away'], g['home'], p, tl)
    if best:
        return best[1:]
    by = sorted(T, key=lambda t: -T[t]['total'])
    return by[0], by[-1], parts(doc['now'], {'away': by[0], 'home': by[-1]}), None


def total_lesson(key, doc, sp):
    """How a total is made (Chris, Dec 31: "we're showing this. This is how a total is made"): one game added up, then one team in three games."""
    a, h, p, tl = total_example(key, doc, sp)
    lab, T, avg = label(key), doc['now']['teams'], round(doc['now']['avg'], 1)
    many = unit(key)
    tr = lambda n, v, c='': f'<tr{c}><th scope="row">{n}</th><td>{v}</td></tr>'
    does = lambda t, v: f'{who(sp, t)} {vb(sp, "add", "adds") if v >= 0 else vb(sp, "take off", "takes off")}'
    raw = round(p['avg'] + p['ta'] + p['th'], 1)
    math_ = f'{p["avg"]:.1f} {"+" if p["ta"] >= 0 else "-"} {abs(p["ta"]):.1f} {"+" if p["th"] >= 0 else "-"} {abs(p["th"]):.1f} = {raw:.1f}'
    rows = (tr(f'The average {lab} game{" at the end of the season" if over(doc) else ""}', f'{p["avg"]:.1f}') + tr(does(a, p['ta']), sgn(p['ta'])) + tr(does(h, p['th']), sgn(p['th']))
            + tr('Add it up', f'{raw:.1f}') + tr('Projected total', num(p['total']), ' class="pwr-res"') + (tr('Books&rsquo; total', num(tl)) if tl else ''))
    by = sorted(T, key=lambda t: -T[t]['total'])
    x = by[-1]
    v = round(T[x]['total'], 1)
    opp = ''
    for t in (by[0], by[len(by) // 2], by[-2]):
        o = round(T[t]['total'], 1)
        opp += f'<tr><th scope="row">{esc(nick(sp, t))}</th><td>{sgn(o)}</td><td class="pwr-p">{num(half(round(avg + v + o, 1)))}</td></tr>'
    return (f'<div class="pwr-half pwr-learn"><section class="st-card pwr-box"><h2>How a Total (Over-Under) Is Made</h2><p>Start with the average score. Then ask what each team does to it.</p>'
            f'<table class="pwr-mini"><tbody>{rows}</tbody></table><p><b>The math:</b> <span class="nw">{math_}</span>, rounded to the nearest half {many[:-1]}.</p></section>'
            f'<section class="st-card pwr-box"><h2>Same team, three different totals</h2><p>{who(sp, x)} {vb(sp, "take", "takes")} {abs(v):.1f} off the average game, so {vb(sp, "their", "its")} games start at {avg + v:.1f}. Then it depends who {vb(sp, "they", "it")} {vb(sp, "play", "plays")}.</p>'
            f'<table class="pwr-mini pwr-conv3"><thead><tr><th scope="col">Opponent</th><th scope="col">What they do</th><th scope="col">Projected total</th></tr></thead><tbody>{opp}</tbody></table>'
            f'<p><b>To do it yourself:</b> the average game, plus or minus one team, plus or minus the other.</p></section></div>')


def over_under(key, doc, sp):
    """The Totals view's words: the average score first, then the two ends of the table."""
    T, lab = doc['now']['teams'], label(key)
    by = sorted(T, key=lambda t: -T[t]['total'])
    n, N, avg = (lambda t: who(sp, t, False)), (lambda t: who(sp, t)), doc['now']['avg']
    add, take, many = vb(sp, 'add', 'adds'), vb(sp, 'take', 'takes'), unit(key)
    a, b = by[0], by[-1]
    tot = lambda x, y: num(half(round(avg + T[x]['total'] + T[y]['total'], 1)))
    return (f'<section class="fu-about"><h2>Which {lab} teams play the highest scoring games?</h2>'
            f'<p>We always start with the average score. {"The season ended at" if over(doc) else "Right now it&rsquo;s"} {avg:.1f} {many}. {N(a)} {add} the most, {abs(T[a]["total"]):.1f}. {N(b)} {take} off the most, {abs(T[b]["total"]):.1f}.</p>'
            f'<p>Put {n(a)} against {n(by[1])} and our total is {tot(a, by[1])}. {N(b)} against {n(by[-2])} is {tot(b, by[-2])}.</p></section>')


def words(key, doc, sp, root):
    lab = label(key)
    if is_ml(key):
        return (f'<section class="fu-about">'
                + (f'<h2>Why only the power conferences?</h2><p>Books don&rsquo;t post odds on every college baseball game, and smaller schools get the fewest. The SEC, ACC, Big 12 and Big Ten have enough games with odds to rate every team. Their games against smaller schools still count.</p>' if CFG[key].get('only') else '') +
                f'<h2>How we make these ratings</h2><p>{CFG[key]["w"]["name"].capitalize()} is priced on the moneyline, so that&rsquo;s where we start. Most of a team&rsquo;s rating is how good the books think it is, from the moneylines they post with their cut taken out. '
                f'The rest is how good it&rsquo;s really been, from the final scores and who it played. {"An overtime win counts as one goal" if key == "nhl" else "A blowout only counts for so much"}, and recent games count more.</p>'
                f'<p>Use them to understand a price, not as a pick by themselves.</p>'
                f'<h2>Is this how the books do it?</h2><p>Not exactly, and they don&rsquo;t share their formula. But the steps are the same: rate both teams, turn the difference into a chance to win, turn the chance into a price and add a cut. '
                f'Then {CFG[key]["w"]["who"]}s, injuries and the money that comes in move it from there.</p></section>')
    return (f'<section class="fu-about">'
            f'<h2>How we make these ratings</h2><p>Half of a team&rsquo;s rating is how good the books think they are, from the spreads they post. The other half is how good they&rsquo;ve really been, '
            f'from the final scores and who they played. Recent games count more, and a blowout only counts for so much.</p>'
            f'<p>Use them to understand a line, not as a pick by themselves.</p>'
            f'<h2>Power ratings or power rankings?</h2><p>Power rankings put teams in order. Power ratings put a number on every team, so you can take two of them and get a point spread.</p>'
            f'</section>')


def pills(key, root):
    lab = label(key)
    series = f'<a class="gd-pill" href="{root}betting-tools/series-price/#{key}">Series Price</a>' if key in ('nba', 'nhl', 'wnba') else ''
    return (f'<section class="fu-about pwr-keep"><h2>Keep going</h2><div class="gd-pills"><a class="gd-pill" href="{root}{MYL}">Make Your Own Line</a><a class="gd-pill" href="{root}{GUIDE}">How Power Ratings Work</a>'
            f'{series}<a class="gd-pill" href="{root}{slug(key)}/odds/">{lab} Odds</a><a class="gd-pill" href="{root}{slug(key)}/line-moves/">{lab} Line Moves</a>'
            f'<a class="gd-pill" href="{root}{slug(key)}/teams/">{lab} Teams</a><a class="gd-pill" href="{root}{HUB}">All Power Ratings</a></div></section>')


def qa(key, doc, sp):
    T = doc['now']['teams']
    by = sorted(T, key=lambda t: -T[t]['power'])
    lab, cw = label(key), CFG[key]['court']
    a, b = by[0], by[9]
    d = T[a]['power'] - T[b]['power']
    if is_ml(key):
        c = chance(key, d)
        w = CFG[key]['w']
        mid = group(key) if CFG[key].get('only') else 'the league'
        return [(f'What does a 100 power rating mean in {lab.lower() if key in sports.COLLEGE else w["name"]}?', f'100 is the baseline, the middle of {mid}. {w["name"].capitalize()} is priced on the moneyline, so a rating over 100 means a better chance to win. A 110 beats a 100 about 60% of the time {w["on"]}.'),
                ('How do I turn power ratings into a moneyline?', f'Subtract one team from the other, then add home {edge(key)}, which {"was worth" if over(doc) else "is worth"} {doc["now"]["home"]:.1f} {"at the end of the season" if over(doc) else "right now"}. {who(sp, a)} ({r100(T[a]["power"])}) and {who(sp, b, False)} ({r100(T[b]["power"])}) are {d:.1f} apart. '
                 f'{w["on"].capitalize()} that is {a_pc(c)} chance to win, or {fair(c)}.'),
                ('Why is the books\' price higher than the fair price?', 'That is how they make money. Add up what both prices stand for and you get more than 100%. The extra is their cut.'),
                (('Does the rating know who is pitching?', 'No. It is the whole team over the season. A Friday ace and a midweek starter can be very different prices, so check who is throwing before you bet.') if CFG[key].get('only') else
                 ('Does the rating know who is pitching?', 'No. It is the whole team over the season. The starting pitcher can move the price a lot, so check who is throwing before you bet.') if key == 'mlb' else
                 ('Does the rating know who is in goal?', 'No. It is the whole team over the season. A backup goalie can move the price a lot, so check the starters before you bet.')),
                (f'How often are the {lab} power ratings updated?', 'Every day. Last night\'s games are in by the morning, and the numbers hold still until the next day so you can compare them to the price.' if not over(doc) else
                 f'Every day during the season. These are the final {doc["season"]} ratings, and they start fresh when the next season has enough games.')]
    return [(f'What does a 100 power rating mean?', '100 is the baseline, the middle of the league. A 105 is 5 points better than that, and a 95 is 5 points worse.'),
            ('How do I turn power ratings into a point spread?', f'Subtract one team from the other, then add the home {cw} edge. {who(sp, a)} ({r100(T[a]["power"])}) and {who(sp, b, False)} ({r100(T[b]["power"])}) are {d:.1f} points apart on a neutral {cw}. '
             f'The home team gets about {doc["now"]["home"]:.1f} more.'),
            ('How do I turn a point spread into a moneyline?', f'Start with the chance to win. In {lab if key in sports.COLLEGE else "the " + lab}, a 7-point favorite wins about {pc(chance(key, 7))} of the time, and {pc(chance(key, 7))} is a fair price of about {fair(round(chance(key, 7), 2))}. The books charge a little more than that.'),
            (f'How often are the {lab} power ratings updated?', 'Every day. Last night&rsquo;s games are in by the morning, and the numbers hold still until the next day so you can compare them to the line.'.replace('&rsquo;', "'")),
            ('Should I bet every game where the rating and the line disagree?', 'No. A big gap is a reason to look closer. Check injuries, rest and who is playing first.')]


def sport_page(key, doc, root):
    """Chris, Dec 30: the table with the day's games and Biggest movers beside it, the words and the FAQ side by side under them,
    RTYB 101 for how to read it (rtyb101 page key `power`)."""
    sp = sport(key)
    lab, cw = label(key), CFG[key]['court']
    import futures_pages
    vs = f'Chance to win and Projected price are against a 100 team {CFG[key]["w"]["on"]}.<br>' if is_ml(key) else ''
    upd = f'<p class="fu-upd pwr-upd">{esc(updated(doc))}</p>'
    if CFG[key].get('only'):
        cs = 'the SEC, ACC, Big 12 and Big Ten'
        vs += f'100 is the middle of the power conferences.<br>'
    def pane(v, main, totals):
        return (f'<div data-pwr-p="{v}"{" hidden" if totals else ""}><div class="pwr-grid"><div class="pwr-main">{main}{upd if totals or not vs else upd.replace('pwr-upd">', 'pwr-upd">' + vs)}</div>'
                f'<div class="pwr-rail">{tonight(key, doc, sp, root, totals)}{movers(key, doc, sp, root, totals)}</div></div></div>')
    sub = (f'The season is over, so these are the final {doc["season"]} ratings.' if over(doc) else '100 is the baseline. The gap between two teams turns into a chance to win, and that&rsquo;s the moneyline.' if is_ml(key)
           else f'100 is the baseline. The gap between two teams is the point spread on a neutral {cw}.')
    if CFG[key].get('only'):
        sub = f'Every team in {cs}. ' + (f'The season is over, so these are the final {doc["season"]} ratings.' if over(doc) else 'The gap between two teams turns into a chance to win, and that&rsquo;s the moneyline.')
    return (f'<div class="bb-hub tv-page fu-page pwr-page" data-pwr><header class="fu-top"><h1 class="pv-h1 bb-hub-h1">{lab} Power Ratings</h1>'
            f'<p class="ix-sub bb-hub-sub">{sub}</p></header>'
            f'<div class="pwr-bar"><div class="seg-toggle pwr-tabs" role="group" aria-label="View"><button type="button" class="seg-btn" data-pwr-v="spread" aria-pressed="true">{"Moneyline" if is_ml(key) else "Spread"}</button>'
            f'<button type="button" class="seg-btn" data-pwr-v="totals" aria-pressed="false">Totals</button></div>{finder(key, doc, sp)}</div>'
            f'{pane("spread", board(key, doc, sp, root), False)}{pane("totals", totals_board(key, doc, sp, root), True)}'
            f'<div data-pwr-p="spread">{lesson(key, doc, sp, root)}</div><div data-pwr-p="totals" hidden>{total_lesson(key, doc, sp)}</div>'
            f'<div class="pwr-words"><div><div data-pwr-p="spread">{best(key, doc, sp)}</div><div data-pwr-p="totals" hidden>{over_under(key, doc, sp)}</div>{words(key, doc, sp, root)}</div>'
            f'<div>{futures_pages.faq_block(qa(key, doc, sp))}</div></div>{pills(key, root)}</div>{script_tag(root)}')


def names(docs):
    x = [label(k) for k in docs]
    return ', '.join(x[:-1]) + ' and ' + x[-1] if len(x) > 1 else x[0]


def hub_ml(docs):
    """The hub's second half of the lesson: a spread is a chance to win, and so is hockey's gap."""
    c = chance('nba', 7)
    out = f'<p><b>What about the moneyline?</b> Every gap is also a chance to win. A 7-point NBA favorite wins about {pc(c)} of the time, and that&rsquo;s a fair moneyline of about {fair(round(c, 2))}.</p>'
    if 'nhl' in docs:
        sp, T = sport('nhl'), docs['nhl']['now']['teams']
        by = sorted(T, key=lambda t: -T[t]['power'])
        a, b = by[0], by[len(by) // 2]
        q = chance('nhl', T[a]['power'] - T[b]['power'])
        out += (f'<p>Hockey skips the spread and goes straight to the chance. {who(sp, a)} are {r100(T[a]["power"])} and {who(sp, b, False)} are {r100(T[b]["power"])}. On neutral ice that&rsquo;s {a_pc(q)} chance to win, or {fair(q)}.</p>')
    return out


# the index's order (Chris, Dec 31): sports in season first, then the ones on their final ratings, each in this order
HUB_ORDER = ('nba', 'nhl', 'ncaab', 'nfl', 'ncaaf', 'ncaabase', 'wnba', 'mlb')


def hub_page(docs, root):
    import futures_pages
    import icons
    docs = dict(sorted(docs.items(), key=lambda x: (over(x[1]), HUB_ORDER.index(x[0]))))
    cards = ''
    for k, doc in docs.items():
        sp, T = sport(k), doc['now']['teams']
        lab = label(k)
        rows = ''.join(f'<tr><td class="pwr-n">{i}</td><th scope="row">{cell(sp, t, root)}</th><td class="pwr-p">{r100(T[t]["power"])}</td></tr>'
                       for i, t in enumerate(sorted(T, key=lambda t: -T[t]['power'])[:5], 1))
        cards += (f'<section class="st-card pwr-box"><h2>{icons.sport_icon(k)}<a href="{root}{path(k)}">{lab}</a>{f"<small>Final {doc['season']}</small>" if over(doc) else ""}</h2><table class="pwr-mini pwr-hubt"><tbody>{rows}</tbody></table>'
                  f'<p><a href="{root}{path(k)}">All <span class="pwr-l">{lab} Power Ratings</span><span class="pwr-s">{esc(sports.PILL_SHORT.get(k) or lab)}</span> &rarr;</a></p></section>')
    k0 = next(iter(docs))
    sp, T = sport(k0), docs[k0]['now']['teams']
    by = sorted(T, key=lambda t: -T[t]['power'])
    a, b = by[0], by[len(by) // 2]
    faq = [('What are power ratings in betting?', 'A number for every team that says how good it is right now, and 100 is the middle. Take two teams, subtract, add the home edge, and you have a point spread. In hockey and baseball, you have a chance to win and a moneyline.'),
           ('Why is 100 the middle?', 'It keeps every number easy to read. Over 100 is better than the middle of the league, and under 100 is worse. It means the same thing in every sport.'),
           ('Are power ratings the same as power rankings?', 'No. Rankings only give you an order. Ratings tell you how far apart two teams are, and that is what a betting line is.'),
           ('Which sports have power ratings?', f'{names(docs)}. Hockey and baseball are priced on the moneyline, so the gap turns into a chance to win instead of points.')]
    return (f'<div class="bb-hub tv-page fu-page pwr-page"><header class="fu-top"><h1 class="pv-h1 bb-hub-h1">Power Ratings</h1>'
            f'<p class="ix-sub bb-hub-sub">Every team gets a number. 100 is the baseline, and the gap between two teams is what makes the line.</p></header>'
            f'<div class="pwr-hub">{cards}<section class="st-card pwr-box pwr-wide"><h2>How a rating turns into a line</h2>'
            f'<p>{who(sp, a)} {vb(sp, "are", "is")} {r100(T[a]["power"])} and {who(sp, b, False)} {vb(sp, "are", "is")} {r100(T[b]["power"])}. That makes {who(sp, a, False)} about {round(T[a]["power"], 1) - round(T[b]["power"], 1):.1f} points better on a neutral {CFG[k0]["court"]}. '
            f'Give the home team its edge, and that&rsquo;s your line. Now check it against what the books posted.</p>'
            f'{hub_ml(docs)}'
            f'<div class="gd-pills"><a class="gd-pill" href="{root}{MYL}">Make Your Own Line</a><a class="gd-pill" href="{root}{GUIDE}">How Power Ratings Work</a><a class="gd-pill" href="{root}odds/">Odds</a>'
            f'<a class="gd-pill" href="{root}line-moves/">Line Moves</a></div></section></div><div class="pwr-hubfaq">{futures_pages.faq_block(faq)}</div></div>')


def pages(now=None):
    """[(folder, title, description, build(root), sport key or None)]."""
    docs = {k: d for k in KEYS for d in [load(k, now)] if d}
    if not docs:
        return []
    out = [(HUB, 'Power Ratings Today: NBA, NFL, NHL, MLB & College | Run To Your Bets',
            'Power ratings for every NBA, NFL, NHL, MLB, WNBA and college team, updated daily. 100 is the baseline, and the gap between two teams makes the line.',
            lambda root: hub_page(docs, root), None)]
    for k, doc in docs.items():
        sp, T = sport(k), doc['now']['teams']
        lab = label(k)
        by = sorted(T, key=lambda t: -T[t]['power'])
        desc = (f'{lab} power ratings for every team: {nick(sp, by[0])} {"leads" if k in sports.COLLEGE else "lead"} at {r100(T[by[0]]["power"])}. Offense, defense, totals and what each rating says about the point spread.')
        if is_ml(k):
            desc = f'{lab} power ratings for every {"power conference " if CFG[k].get("only") else ""}team: {nick(sp, by[0])} {vb(sp, "lead", "leads")} at {r100(T[by[0]]["power"])}. ' + ('The chance to win, the fair moneyline and more.' if CFG[k].get('only') else 'See each team\'s chance to win, the fair moneyline and how the price is made.')
        out.append((path(k), f'{lab} Power Ratings Today: Every Team\'s {"Moneyline" if is_ml(k) else "Point Spread"} Rating | Run To Your Bets', desc, (lambda root, k=k, doc=doc: sport_page(k, doc, root)), k))
    return out


# ------------------------------------------------------------------ Make Your Own Line
def line_page(root):
    import ride_tools as R
    docs = {k: d for k in HUB_ORDER for d in [load(k)] if d}
    if not docs:
        return ''
    data = {}
    for k, doc in docs.items():
        sp, T = sport(k), doc['now']['teams']
        games = []
        for g, ln, tl, d in slate(k, doc)[1]:
            p = parts(pre(doc, k, d), g)
            games.append([g['away'], g['home'], ln, tl, p['ra'], p['rh'], p['e'], p['ta'], p['th'], p['avg'], *([m['away'], m['home']] if (m := ((g.get('fo') or {}).get('game') or {}).get('ml') or {}).get('home') and m.get('away') else [None, None])])
        data[k] = {'name': label(k), 'home': round(doc['now']['home'], 1), 'avg': round(doc['now']['avg'], 1), 'court': CFG[k]['court'], 'edge': edge(k),
                   **({'ml': PT, 'puck': CFG[k]['puck'], 'w': {x: CFG[k]['w'][x] for x in ('off', 'line', 'who')}} if is_ml(k) else {'sd': CFG[k]['sd']}),
                   'teams': {t: [nick(sp, t), round(100 + x['power'], 1), round(x['total'], 1), sp.badge(t, 40, root)] for t, x in T.items()}, 'games': games}
    faq = [('How do I make my own betting line?', 'Start with a power rating for each team. Subtract one from the other, then give the home team its edge. That is your spread, and in hockey and baseball it is a chance to win. For the total, start with an average game and add what each team does to it.'),
           ('How does a spread turn into a moneyline?', 'Through the chance to win. A 7-point favorite in the NBA wins about 71% of the time, and 71 divided by 29 is a fair price of about -245. The books charge a little more than the fair price, and that is their cut.'),
           ('How much is an injury worth?', 'There is no set number. Move the rating by what you think the player is worth, and watch what it does to the line.'),
           ('What do I do when my line is different from the books?', 'Find out why. It could be an injury, a back-to-back or a team the books see differently. Treat a gap as a question, not a bet.')]
    return (f'<div class="lr hp-sec" data-lr-root="{root}">{R.head("Make Your Own Line", "Pick two teams, move the ratings and see the projected spread, moneyline and total next to the books.")}'
            f'<div data-pwr-line>{R.inline("pwr-data", data)}<noscript>This tool needs JavaScript.</noscript></div>'
            f'<section class="lr-sec lr-text"><h2>How it works</h2><p>Both teams start at our power rating, where 100 is the baseline. The gap between them is the spread on a neutral court or field. That gap is also a chance to win, and the chance is what makes the moneyline.</p>'
            f'<p>Hockey and baseball have no point spread to start from, so the gap goes straight to the chance to win. In a close game, 1 point is about 1%. The puck line and the run line ask how often the favorite wins by 2 or more.</p>'
            f'<p>Somebody hurt? Think a team is better than we do? Move the number and the line moves with it. Pick who&rsquo;s at home, or Neutral for a game like the Super Bowl.</p>'
            f'<div class="gd-pills">' + ''.join(f'<a class="gd-pill" href="{root}{path(k)}">{label(k)} Power Ratings</a>' for k in docs)
            + f'<a class="gd-pill" href="{root}{GUIDE}">How Power Ratings Work</a></div></section>{R.faq(faq)}</div>{script_tag(root)}')


def script_tag(root):
    with open(CLIENT, 'rb') as f:
        v = hashlib.sha1(f.read()).hexdigest()[:8]
    return f'<script src="{root}assets/power.js?v={v}" defer></script>'


def write_script():
    import ride_tools as R
    with open(CLIENT, encoding='utf-8') as f:
        R.save(os.path.join(ROOT, 'assets', 'power.js'), f.read())


# ------------------------------------------------------------------ team pages: the season chart
def notes(key, team):
    p = os.path.join(NOTES, slug(key) + '.json')
    if not os.path.exists(p):
        return []
    with open(p, encoding='utf-8') as f:
        return sorted(json.load(f).get(team) or [], key=lambda n: n['date'])


def chart(ds, bk, pl, marks, w, h, phone):
    vals = bk + pl + [100]
    step = 2 if max(vals) - min(vals) <= 9 else 4
    lo, hi = int(min(vals) // step * step), int(-(-max(vals) // step) * step)
    x0, x1, y0, y1 = 36, w - 48, 14, h - 30
    X = lambda d: x0 + (x1 - x0) * (d - ds[0]).days / max(1, (ds[-1] - ds[0]).days)
    Y = lambda v: y1 - (y1 - y0) * (v - lo) / (hi - lo)
    out = f'<svg class="pwr-svg {"pwr-ph" if phone else "pwr-dk"}" viewBox="0 0 {w} {h}" aria-hidden="true">'
    for v in range(lo, hi + 1, step):
        out += f'<line class="pwr-gl{" pwr-av" if v == 100 else ""}" x1="{x0}" x2="{x1}" y1="{Y(v):.1f}" y2="{Y(v):.1f}"></line><text class="pwr-ax" x="{x0 - 8}" y="{Y(v) + 4:.1f}" text-anchor="end">{v}</text>'
    k = max(1, round(len(ds) / (3 if phone else 7)))
    room = (ds[-1] - ds[0]).days * (0.2 if phone else 0.09)
    for i, d in enumerate(ds):
        if i == len(ds) - 1 or (i % k == 0 and (ds[-1] - d).days > room):
            out += f'<text class="pwr-ax" x="{X(d):.1f}" y="{h - 8}" text-anchor="middle">{d.strftime("%b")} {d.day}</text>'
    ends = [Y(bk[-1]), Y(pl[-1])]
    if abs(ends[0] - ends[1]) < 16:   # the two last numbers never sit on each other
        mid, up = sum(ends) / 2, ends[0] <= ends[1]
        ends = [mid - 8, mid + 8] if up else [mid + 8, mid - 8]
    for ys, c, e in ((bk, 'pwr-lb', ends[0]), (pl, 'pwr-lp', ends[1])):
        out += (f'<polyline class="{c}" points="{" ".join(f"{X(d):.1f},{Y(v):.1f}" for d, v in zip(ds, ys))}"></polyline>'
                f'<text class="pwr-end {c}t" x="{x1 + 8}" y="{e + 5:.1f}">{ys[-1]:.1f}</text>')
    for i, d in enumerate(marks, 1):
        near = min(range(len(ds)), key=lambda j: abs((ds[j] - d).days))
        at = max(ds[0], min(ds[-1], d))
        j = max(0, min(len(ds) - 2, sum(1 for z in ds if z <= at) - 1))
        f = (at - ds[j]).days / max(1, (ds[j + 1] - ds[j]).days) if len(ds) > 1 else 0
        v = bk[j] + (bk[j + 1] - bk[j]) * f if len(ds) > 1 else bk[near]
        out += f'<circle class="pwr-dot" cx="{X(at):.1f}" cy="{Y(v):.1f}" r="10"></circle><text class="pwr-dn" x="{X(at):.1f}" y="{Y(v) + 4:.1f}" text-anchor="middle">{i}</text>'
    return out + '</svg>'


def team_block(key, team, root):
    """The season chart, the last section of a team page ('' for a sport or a team without ratings)."""
    doc = load(key) if key in CFG else None
    if not doc or team not in doc['now']['teams'] or len(doc['weeks']) < 3:
        return ''
    wk = [(d, T[team]) for d, T in doc['weeks'] if team in T]
    if len(wk) < 3:
        return ''
    sp = sport(key)
    ds = [d for d, _ in wk]
    bk, pl = [round(100 + x['books'], 1) for _, x in wk], [round(100 + x['played'], 1) for _, x in wk]
    ns = notes(key, team)
    w, l, p, e, g, _n = (*wins(doc, team)[:2], 0, 0, 0, 0) if is_ml(key) else ats(doc, team)
    x = doc['now']['teams'][team]
    rank = 1 + sum(1 for t in doc['now']['teams'].values() if t['power'] > x['power'])
    nm, lab = esc(nick(sp, team)), label(key)
    say = lambda v, a, b: (a if v >= 0 else b) + f' by {abs(v):.1f} a game'
    if is_ml(key):
        xw = wins(doc, team)[2]
        told = f'{"In the games with odds, the" if CFG[key].get("only") else "The"} prices said they&rsquo;d win <b class="pwr-bk">about {xw:.0f} of {w + l}</b>. They&rsquo;ve really won <b class="pwr-pl">{w}</b>.'
        q = chance(key, round(x['power'], 1))
        more = f' That&rsquo;s {a_pc(q)} chance to beat a 100 team {CFG[key]["w"]["on"]}, a fair price of {fair(q)}.'
    else:
        told = f'The spread said they&rsquo;d <b class="pwr-bk">{say(e, "win", "lose")}</b>. They&rsquo;ve really <b class="pwr-pl">{say(g, "won", "lost")}</b>.'
        more = ''
    marks = [date.fromisoformat(n['date']) for n in ns]
    side = ''
    if ns:
        side = ('<div class="pwr-notes"><h3>What happened</h3><ol>' + ''.join(f'<li><b>{esc(n["label"])}</b><span>{esc(n["text"])}</span></li>' for n in ns) + '</ol></div>')
    better = 'better' if pl[-1] > bk[-1] else 'worse'
    gap = abs(pl[-1] - bk[-1])
    # hockey: the wins line under the chart says it; its goal margin is held back too hard to call better or worse
    read = '' if is_ml(key) else (f'{who(sp, team)} {vb(sp, "have", "has")} played about as well as the books think.' if gap < 1 else f'{who(sp, team)} {vb(sp, "have", "has")} played {gap:.1f} points {better} than the books think.')
    return (f'<section class="mx-sec pwr-season" id="power-rating"><div class="mx-head"><h2>{nm} Power Rating, {esc(doc["season"])} Season</h2></div>'
            f'<p class="pwr-line">Our rating is <b>{r100(x["power"])}</b>, No. {rank} of {len(doc["now"]["teams"])} in {group(key)}. That&rsquo;s {abs(x["power"]):.1f} points {"above" if x["power"] >= 0 else "below"} the 100 baseline.{more} {read}</p>'
            f'<div class="pwr-tiles"><div><span>Books, start of season</span><b class="pwr-bk">{bk[0]:.1f}</b></div><div><span>Books, now</span><b class="pwr-bk">{bk[-1]:.1f}</b></div>'
            f'<div><span>How they&rsquo;ve played</span><b class="pwr-pl">{pl[-1]:.1f}</b></div><div><span>{("Record in games with odds" if CFG[key].get("only") else "Record, overtime counted" if key == "nhl" else "Record, playoffs included" if any(g.get("post") and team in (g["home"], g["away"]) for g, *_ in doc["games"]) else "Record") if is_ml(key) else "Against the spread"}</span><b class="nw">{rec(w, l, p)}</b></div></div>'
            f'<div class="pwr-seas{" pwr-has" if ns else ""}"><div class="st-card pwr-chart"><div class="pwr-key"><span class="pwr-kb">How good the books think they are</span><span class="pwr-kp">How good they&rsquo;ve really been</span></div>'
            f'<div role="img" aria-label="{nm} rating by week. The books went from {bk[0]:.1f} to {bk[-1]:.1f}. Their play went from {pl[0]:.1f} to {pl[-1]:.1f}.">'
            f'{chart(ds, bk, pl, marks, 760 if ns else 1100, 340, False)}{chart(ds, bk, pl, marks, 340, 260, True)}</div>'
            f'<p>{told}</p></div>{side}</div>'
            f'<p class="pwr-more"><a href="{root}{path(key)}">All {lab} power ratings &rarr;</a></p></section>')
