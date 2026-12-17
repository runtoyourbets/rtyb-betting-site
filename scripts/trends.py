"""
League Trends cards for every sport's Trends page (Chris's Trends spec, the
sport-families rule in CLAUDE.md). Written to {slug}/trends.json and drawn
by assets/sport.js; Matchup Trends and Streak Trends are counted in the
browser from the games themselves.

Works on games in the shared sport shape (data.json's games, or NHL's
nhl/sport.json from nhl_sport.py): res[k] from the away side with u[market]
units, odds[k] the closing prices.

A trend is an angle (content/definitions.json: side angles like "teams
off a loss", game angles like "divisional games") plus one bet in one
segment. It gets a card on a date when:
  - its sample (graded games before the date) has at least
    RULES['min_games'] decisions (ties and pushes don't count),
  - its hit rate is at least RULES['min_edge'] above the league rate for the
    same bet (50% for a side's moneyline or spread; the league's own rate
    for totals, BTTS, the 3-way and NRFI/YRFI),
  - its units are positive, and
  - at least one game on the date fits it.
Cards are ordered by edge over the league rate, biggest first.

Side angles have two bets: Back (the team in the spot) and Fade (its
opponent). A game only counts for a side angle when exactly one team fits.

Each slate (a date, or an NFL / NCAAF week) is generated from games before
it and frozen in trends_log/cards/{sport}.json once its first game starts,
so past dates show the cards that were up that day; the page grades them
from the games.
"""
import hashlib
import re
import json
import os
from datetime import date as Date, datetime
from zoneinfo import ZoneInfo

import definitions
import oddsapi
import sports

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ET = ZoneInfo('America/New_York')
LOG_DIR = os.path.join(ROOT, 'trends_log', 'cards')
# Premium lockdown (Dec 11): the frozen log holds every card, so it lives in the private repo
# (premium/, the refresh's checkout of runtoyourbets/rtyb-premium); the public copy is read once and removed
PRIVATE_LOG_DIR = os.path.join(ROOT, 'premium', 'trends_log', 'cards')
PREMIUM_DIR = os.path.join(ROOT, 'premium')

# Tune here.
RULES = {
    'min_games': 20,      # decisions in the sample
    'min_edge': 0.05,     # hit rate over the league rate for the same bet
    'shown': 8,           # cards before "Show more trends" (the page reads this)
    'backfill_days': 21,  # past slates generated on a first run, counted back from the latest game
    # Conference Trends (Chris, Dec 17): college sports' League & Conference Trends. The same angles and bets, on one
    # conference's teams; a smaller sample (a conference plays fewer games), the same edge, the best per conference
    'conf_min_games': 15,
    'conf_per': 2,
    'conf_days': 3,   # open slates this many days ahead get conference cards (each run regenerates them: ~1s a slate)
}
COLLEGE = ('ncaab', 'ncaaf', 'ncaabase')
CONF_V = 2   # (2, Dec 17: only games on the board) a slate's conference cards' version: an entry without it gets them added once
LOG_VERSION = 2   # 2: cards carry the tooltip's 'last' line (and 'avg' on 3-way cards), no row facts

# A loss by this much or more is a "blowout" (the tooltips say 3+ goals for NHL)
BIG_LOSS = {'nhl': 3, 'nfl': 14, 'ncaaf': 17, 'nba': 10, 'wnba': 10, 'ncaab': 10, 'mlb': 4, 'ncaabase': 5}
SCORE_WORD = {'nhl': 'goals', 'mlb': 'runs', 'ncaabase': 'runs'}
MARKET_TAG = {'ml': 'ML', 'ats': 'Spread', 'total': 'O/U', 'btts': 'BTTS', 'ml3': '3-way', 'rfi': '', 'tt': 'TT'}
SPREAD_WORD = {'mlb': 'run line', 'ncaabase': 'run line', 'nhl': 'puck line'}
DOW = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']


# the full game, after the first segments (its results and closing lines
# are the games' Full Run block: res / odds['game'] here, from fr / fo)
GAME_SEG = {'key': 'game', 'tag': 'Game', 'label': 'Full Game'}
# the spread sports' 2nd Half (Chris, Nov 29): graded on the halftime line (fr / fo '2h'); bettable at halftime
H2_SEG = {'key': '2h', 'tag': '2H', 'label': '2nd Half'}


def seg_list(sp):
    """The segments trends are built for: the first ones, then the full game,
    then (spread sports) the 2nd half."""
    fr = {s.get('key') for s in sp.get('full_run') or []}
    return list(sp['segments']) + ([GAME_SEG] if 'game' in fr else []) + ([H2_SEG] if '2h' in fr and sp['family'] != 'period' else [])


def tips():
    """The tooltip text (content/definitions.json, Live entries only)."""
    return definitions.tooltips()


def text_version(T):
    """The trends' wording, as a short hash: a Definitions edit re-words frozen slates (same records)."""
    words = json.dumps([T.get('side_angles'), T.get('game_angles')], sort_keys=True, ensure_ascii=False)
    return hashlib.md5(words.encode('utf-8')).hexdigest()[:8]


def et_date(iso):
    return datetime.fromisoformat(iso.replace('Z', '+00:00')).astimezone(ET).date().isoformat()


def fmt_units(u):
    return f"{'+' if u > 0 else ''}{u:.2f}u"


def fmt_price(p):
    return f"{'+' if p > 0 else ''}{int(p) if float(p).is_integer() else p}"


def implied(p):
    return -p / (-p + 100) if p < 0 else 100 / (p + 100)


def favorite(o):
    """'away' / 'home' by a segment's shorter moneyline, else its spread line."""
    ml = (o or {}).get('ml') or {}
    a, h = ml.get('away'), ml.get('home')
    if isinstance(a, (int, float)) and isinstance(h, (int, float)) and implied(a) != implied(h):
        return 'away' if implied(a) > implied(h) else 'home'
    line = (((o or {}).get('ats') or {}).get('away') or {}).get('line')
    if isinstance(line, (int, float)) and line != 0:
        return 'away' if line < 0 else 'home'
    return None


def flip(r):
    return {'W': 'L', 'L': 'W'}.get(r, r)


def fbu(r):
    return 0.9091 if r == 'W' else -1.0 if r == 'L' else 0.0


def other(side):
    return 'home' if side == 'away' else 'away'


# ---------------------------------------------------------------- games

def prepare(sp, doc):
    """Every game in start order with each side's rest days and previous game:
    G = {g, date, k-independent context}."""
    teams = doc.get('teams') or {}
    big = BIG_LOSS.get(sp['key'], 10)
    college = sp['key'] in ('ncaaf', 'ncaab', 'ncaabase')
    games = sorted((g for gs in (doc.get('games') or {}).values() for g in gs
                    if g.get('state') not in ('postponed', 'canceled') and g.get('start')),
                   key=lambda g: (g['start'], str(g['id'])))
    last, out = {}, []
    tts = sorted(tt_segs(sp))
    allowed, ttlast, ttmeet, lines = {}, {}, {}, {k: [] for k in tts}   # team totals' running context (Dec 6)
    for g in games:
        if any((g.get('fr') or {}).get(x) or (g.get('fo') or {}).get(x) for x in ('game', '2h')):
            # the full game and the 2nd half ride as more segments (copies: data.json keeps its shape)
            g = dict(g, res=dict(g.get('res') or {}), odds=dict(g.get('odds') or {}))
            for x in ('game', '2h'):
                if (g.get('fr') or {}).get(x):
                    g['res'][x] = g['fr'][x]
                if (g.get('fo') or {}).get(x):
                    g['odds'][x] = g['fo'][x]
        d = et_date(g['start'])
        G = {'g': g, 'date': d, 'sides': {}}
        for side in ('away', 'home'):
            prev = last.get(g[side])
            rest = (Date.fromisoformat(d) - Date.fromisoformat(prev['date'])).days - 1 if prev else None
            G['sides'][side] = {'side': side, 'slug': g[side], 'rest': rest, 'prev': prev}
            opp = g[other(side)]
            # team totals (Dec 6), per segment, before this game: what the opponent
            # allows on average (5+ games), the team's last team total result, and
            # its result in the last meeting with this opponent
            G['sides'][side]['tt'] = {k: {'oppAllow': (allowed[opp][k][0] / allowed[opp][k][1]) if allowed.get(opp, {}).get(k, [0, 0])[1] >= 5 else None,
                                          'prev': ttlast.get(g[side], {}).get(k), 'meet': ttmeet.get((g[side], opp), {}).get(k)} for k in tts}
        ta, th = teams.get(g['away']) or {}, teams.get(g['home']) or {}
        if not college and sp['key'] != 'wnba' and ta.get('division') and ta.get('division') == th.get('division'):
            G['type'] = 'div'
        elif ta.get('conference') and ta.get('conference') == th.get('conference'):
            G['type'] = 'conf'
        else:
            G['type'] = 'nonconf'
        for k in tts:
            r = (g.get('res') or {}).get(k) or {}
            o = ((g.get('odds') or {}).get(k) or {}).get('tt') or {}
            for side in ('away', 'home'):
                ln = (o.get(side) or {}).get('line')
                if isinstance(ln, (int, float)):
                    lines[k].append(ln)
            if not r.get('sc') or r.get('na'):
                continue
            for i, side in enumerate(('away', 'home')):
                me, opp = g[side], g[other(side)]
                a = allowed.setdefault(me, {}).setdefault(k, [0, 0])
                a[0] += r['sc'][1 - i]
                a[1] += 1
                t = (r.get('tt') or [None, None])[i]
                if t in ('O', 'U', 'P'):
                    ttlast.setdefault(me, {})[k] = t
                    ttmeet.setdefault((me, opp), {})[k] = t
        if g.get('state') == 'final' and isinstance(g.get('as'), (int, float)) and isinstance(g.get('hs'), (int, float)):
            for side, mine, theirs in (('away', g['as'], g['hs']), ('home', g['hs'], g['as'])):
                last[g[side]] = {'date': d, 'mine': mine, 'theirs': theirs, 'opp': g[other(side)],
                                 'lost': mine < theirs, 'big': theirs - mine >= big, 'shutout': mine == 0 and theirs > 0}
        out.append(G)
    # high / low team totals: the season's thirds of each segment's posted team totals
    cuts = {k: (sorted(v)[len(v) // 3], sorted(v)[2 * len(v) // 3]) for k, v in lines.items() if len(v) >= 30}
    for G in out:
        G['ttcuts'] = cuts
    return out


def code(doc, slug):
    t = (doc.get('teams') or {}).get(slug) or {}
    return t.get('code') or (doc.get('otherCodes') or {}).get(slug) or (t.get('short') or slug).upper()[:4]


# ----------------------------------------------------------------- bets

def tt_segs(sp):
    """The segments with team totals (oddsapi.TT, Dec 5)."""
    return set(oddsapi.TT.get(sp['key']) or {})


def bets_for(sp, k):
    """The bets one segment's trends can make: [(market, kind, bet)], kind
    'side' (back / fade a team) or 'game' (over / under / yes / no / tie).
    Team totals (Chris, Dec 6) are side bets with a bet: a side angle bets
    the team in the spot's total (Back) or its opponent's (Fade); a game
    angle bets both teams' totals."""
    period = sp['family'] == 'period'
    tt = [('tt', 'side', 'over'), ('tt', 'side', 'under')] if k in tt_segs(sp) else []
    if k in ('game', '2h'):   # spread, moneyline, total (NHL / MLB: puck / run line)
        return [('ats', 'side', None), ('ml', 'side', None), ('total', 'game', 'over'), ('total', 'game', 'under')] + tt
    out = []
    for seg, m, _, _ in sp['family_markets']:
        if seg != k:
            continue
        if m in ('ml', 'ats'):
            out.append((m, 'side', None))
        elif m == 'ml3' and period:
            out += [('ml3', 'game', 'tie')]   # Tie · 3-Way: the Tie bet only (the side 3-way mirrors the ML)
        elif m == 'total':
            out += [('total', 'game', 'over'), ('total', 'game', 'under')]
        elif m == 'btts':
            out += [('btts', 'game', 'yes'), ('btts', 'game', 'no')]
        elif m == 'rfi':
            out += [('rfi', 'game', 'yes'), ('rfi', 'game', 'no')]
    return out + tt


def side_result(g, k, market, side, bet=None):
    """(W / L / P, units or None) for a bet on one side, or None (no grade).
    Team totals: `bet` over / under on that side's own total."""
    r = (g.get('res') or {}).get(k)
    if not r or not r.get('sc') or r.get('na'):
        return None
    u = r.get('u') or {}
    i = 0 if side == 'away' else 1
    if market == 'tt':
        t = (r.get('tt') or [None, None])[i]
        if t in (None, 'NA'):
            return None
        x = 'P' if t == 'P' else 'W' if (t == 'O') == (bet == 'over') else 'L'
        units = (u.get('tt') or [None] * 4)[2 * i + (0 if bet == 'over' else 1)]
        return x, (units if units is not None else fbu(x))
    if market == 'ml3':
        su = r.get('su')
        if su in (None, 'NA') or not u.get('ml3'):
            return None   # graded at 3-way prices only
        mine = su if side == 'away' else flip(su)
        return ('W' if mine == 'W' else 'L'), u['ml3'][i]
    key = 'su' if market == 'ml' else 'ats'
    x = r.get(key)
    if x in (None, 'NA'):
        return None
    x = x if side == 'away' else flip(x)
    x = 'P' if x in ('T', 'P') else x
    units = u[key][i] if u.get(key) else (fbu(x) if key == 'ats' else None)
    return x, units


def game_result(g, k, market, bet):
    r = (g.get('res') or {}).get(k)
    if not r or not r.get('sc') or r.get('na'):
        return None
    u = r.get('u') or {}
    if market == 'ml3':
        su = r.get('su')
        if su in (None, 'NA') or not u.get('ml3'):
            return None
        return ('W' if su in ('T', 'P') else 'L'), u['ml3'][2]
    if market == 'total':
        t = r.get('tot')
        if t in (None, 'NA'):
            return None
        x = {'O': 'W', 'U': 'L'}.get(t, 'P') if bet == 'over' else {'O': 'L', 'U': 'W'}.get(t, 'P')
        i = 0 if bet == 'over' else 1
        return x, (u['tot'][i] if u.get('tot') else fbu(x))
    if market == 'btts':
        b = r.get('btts')
        if b not in ('Y', 'N'):
            return None
        x = 'W' if (b == 'Y') == (bet == 'yes') else 'L'
        return x, (u['btts'][0 if bet == 'yes' else 1] if u.get('btts') else None)
    if market == 'rfi':
        b = r.get('rfi')
        if b not in ('Y', 'N'):
            return None
        x = 'W' if (b == 'Y') == (bet == 'yes') else 'L'
        return x, (u['rfi'][0 if bet == 'yes' else 1] if u.get('rfi') else None)
    return None


class Rec:
    __slots__ = ('w', 'l', 't', 'units', 'priced', 'last', 'prices', 'log')

    def __init__(self):
        self.w = self.l = self.t = self.priced = 0
        self.units = 0.0
        self.last = None
        self.prices = []   # 3-way bets: the price taken, for "at avg +205"
        self.log = []      # (G, the bet's side or None, W / L / P, bet): the info circle's split and recent games (Dec 17)

    def add(self, res, units, price=None):
        if isinstance(price, (int, float)):
            self.prices.append(price)
        if res == 'W':
            self.w += 1
        elif res == 'L':
            self.l += 1
        else:
            self.t += 1
        if units is not None:
            self.units += units
            self.priced += 1

    @property
    def n(self):
        return self.w + self.l

    @property
    def rate(self):
        return self.w / self.n if self.n else None


# --------------------------------------------------------------- angles

def show_last_ids(T):
    """The trends whose "Last time" line shows (each angle's show_last
    switch in the tooltips file, off by default; the line is still built)."""
    return sorted(aid for grp in ('side_angles', 'game_angles') for aid, x in (T.get(grp) or {}).items()
                  if isinstance(x, dict) and x.get('show_last'))


def side_angles(sp):
    """[(id, test(G, c, fav, price))] -- c is one side's context."""
    def rest_edge(G):
        a, h = G['sides']['away']['rest'], G['sides']['home']['rest']
        return a is not None and h is not None and a != h
    A = [
        ('home_fav', lambda G, c, f, p: c['side'] == 'home' and f == 'home'),
        ('road_dog', lambda G, c, f, p: c['side'] == 'away' and f == 'home'),
        ('home_dog', lambda G, c, f, p: c['side'] == 'home' and f == 'away'),
        ('road_fav', lambda G, c, f, p: c['side'] == 'away' and f == 'away'),
        ('tier1', lambda G, c, f, p: p is not None and p <= -150),
        ('tier2', lambda G, c, f, p: p is not None and -150 < p <= -101),
        ('tier3', lambda G, c, f, p: p is not None and (100 <= p <= 149 or p == -100)),
        ('tier4', lambda G, c, f, p: p is not None and p >= 150),
        ('off_loss', lambda G, c, f, p: bool(c['prev'] and c['prev']['lost'])),
        ('off_loss3', lambda G, c, f, p: bool(c['prev'] and c['prev']['big'])),
        ('off_shutout', lambda G, c, f, p: bool(c['prev'] and c['prev']['shutout'])),
    ]
    if sp['key'] not in ('mlb', 'ncaabase', 'nfl', 'ncaaf'):
        A += [
            ('b2b', lambda G, c, f, p: c['rest'] == 0 and G['sides'][other(c['side'])]['rest'] != 0),
            ('b2b_opp', lambda G, c, f, p: c['rest'] != 0 and G['sides'][other(c['side'])]['rest'] == 0),
        ]
    if sp['key'] not in ('mlb', 'ncaabase'):
        A += [
            ('rested', lambda G, c, f, p: rest_edge(G) and c['rest'] > G['sides'][other(c['side'])]['rest']),
            ('tired', lambda G, c, f, p: rest_edge(G) and c['rest'] < G['sides'][other(c['side'])]['rest']),
        ]
    return A


def tt_angles(sp):
    """Team totals only (Chris, Dec 6): [(id, test(G, c, k))], k the segment."""
    def line(G, c, k):
        return ((((G['g'].get('odds') or {}).get(k) or {}).get('tt') or {}).get(c['side']) or {}).get('line')

    def ctx(c, k):
        return (c.get('tt') or {}).get(k) or {}

    def allows(G, c, k, more):
        ln, a = line(G, c, k), ctx(c, k).get('oppAllow')
        return isinstance(ln, (int, float)) and a is not None and (a > ln if more else a < ln)

    def size(G, c, k, high):
        ln, cut = line(G, c, k), (G.get('ttcuts') or {}).get(k)
        return isinstance(ln, (int, float)) and cut is not None and (ln >= cut[1] if high else ln <= cut[0])
    return [
        ('tt_opp_more', lambda G, c, k: allows(G, c, k, True)),
        ('tt_opp_less', lambda G, c, k: allows(G, c, k, False)),
        ('tt_meet_over', lambda G, c, k: ctx(c, k).get('meet') == 'O'),
        ('tt_meet_under', lambda G, c, k: ctx(c, k).get('meet') == 'U'),
        ('tt_off_over', lambda G, c, k: ctx(c, k).get('prev') == 'O'),
        ('tt_off_under', lambda G, c, k: ctx(c, k).get('prev') == 'U'),
        ('tt_high', lambda G, c, k: size(G, c, k, True)),
        ('tt_low', lambda G, c, k: size(G, c, k, False)),
    ]


TT_ANGLE_TEXT = {   # the words until the Definitions tool has its own entries
    'tt_opp_more': ('Teams facing a defense that allows more than their total', "The opponent's average allowed in the {segment} is above the team's total."),
    'tt_opp_less': ('Teams facing a defense that allows less than their total', "The opponent's average allowed in the {segment} is below the team's total."),
    'tt_meet_over': ('Teams that went Over their total in the last meeting', 'The team went Over its {segment} team total the last time these two played.'),
    'tt_meet_under': ('Teams that went Under their total in the last meeting', 'The team went Under its {segment} team total the last time these two played.'),
    'tt_off_over': ('Teams off a team total Over', 'The team went Over its {segment} team total in its last game.'),
    'tt_off_under': ('Teams off a team total Under', 'The team went Under its {segment} team total in its last game.'),
    'tt_high': ('Teams with a high team total', "The team's {segment} total is in the top third of the league's this season."),
    'tt_low': ('Teams with a low team total', "The team's {segment} total is in the bottom third of the league's this season."),
}


def game_angles(sp):
    """[(id, test(G, fav))]"""
    def rest(G, s):
        return G['sides'][s]['rest']
    types = ['conf', 'nonconf'] if sp['key'] in ('ncaaf', 'ncaab', 'ncaabase', 'wnba') else ['div', 'conf', 'nonconf']
    A = [(t, (lambda t: lambda G, f: G['type'] == t)(t)) for t in types]
    A += [
        ('off_loss_game', lambda G, f: any(c['prev'] and c['prev']['lost'] for c in G['sides'].values())),
        ('off_loss3_game', lambda G, f: any(c['prev'] and c['prev']['big'] for c in G['sides'].values())),
        ('off_shutout_game', lambda G, f: any(c['prev'] and c['prev']['shutout'] for c in G['sides'].values())),
        ('home_fav_game', lambda G, f: f == 'home'),
        ('home_dog_game', lambda G, f: f == 'away'),
    ]
    if sp['key'] not in ('mlb', 'ncaabase'):
        A += [
            ('rest_edge', lambda G, f: None not in (rest(G, 'away'), rest(G, 'home')) and rest(G, 'away') != rest(G, 'home')),
            ('even_rest', lambda G, f: None not in (rest(G, 'away'), rest(G, 'home')) and rest(G, 'away') == rest(G, 'home')),
        ]
        if sp['key'] not in ('nfl', 'ncaaf'):
            A.append(('b2b_game', lambda G, f: rest(G, 'away') == 0 or rest(G, 'home') == 0))
    return A


# ------------------------------------------------------------- the words

def angle_text(sp, T, group, aid, k=None):
    """(title, meaning) from the tooltips file, with this sport's segment
    ({segment}) and blowout size ({blowout_margin}: "3 goals", "10 points")."""
    t = dict(T[group][aid]) if aid in T.get(group, {}) else dict(zip(('title', 'meaning'), TT_ANGLE_TEXT[aid]))
    big, word = BIG_LOSS.get(sp['key'], 10), SCORE_WORD.get(sp['key'], 'points')
    for f in ('title', 'meaning'):
        t[f] = (t.get(f) or '').replace('{segment}', seg_words(sp, k) if k else 'opening segment').replace('{blowout_margin}', f'{big} {word}')
    if sp['key'] in ('mlb',):
        t['title'] = {'conf': 'League games', 'nonconf': 'Interleague games'}.get(aid, t['title'])
    return t['title'], t['meaning']


def tag(sp, k, market):
    seg = next(s for s in seg_list(sp) if s['key'] == k)
    if market == 'rfi':
        return 'NRFI'
    if market == 'total' and sp['key'] == 'nhl' and k != 'game':
        return f"{seg['tag']} O/U"
    if sp['key'] in sports.GAME_ONLY:   # one segment, the full game (College Baseball): no segment tag; the spread is the Run Line
        return 'Run Line' if market == 'ats' else MARKET_TAG[market]
    return f"{seg['tag']} {MARKET_TAG[market]}"


def game_bet_word(sp, k, market, bet, line=None):
    if market == 'total':
        w = 'Over' if bet == 'over' else 'Under'
        if sp['key'] == 'nhl' and k != 'game':
            return f'{w} 1.5'
        return f'{w} {line:g}' if isinstance(line, (int, float)) else w
    if market == 'btts':
        return 'BTTS Yes' if bet == 'yes' else 'BTTS No'
    if market == 'rfi':
        return 'YRFI' if bet == 'yes' else 'NRFI'
    return 'Tie'


def seg_words(sp, k):
    return next(s for s in seg_list(sp) if s['key'] == k)['label'].lower().replace('first five innings', 'first five')


def last_line(sp, doc, G, aid, c, k, market, kind, bet, side):
    """The tooltip's last game that fit, in the tooltips file's formats:
    side 'Last time: Nov 8, SJ was +165 vs VGK. VGK won the 1st period 2-0.'
    game 'Last time: Nov 8, BOS @ DET. The 1st period ended 1-1: tied.'"""
    g = G['g']
    d = Date.fromisoformat(G['date'])
    day = f"{d.strftime('%b')} {d.day}"
    a, h = g['res'][k]['sc']
    sw = seg_words(sp, k)
    A, H = code(doc, g['away']), code(doc, g['home'])
    if market == 'tt':   # "Last time: Nov 8, BOS @ DET. BOS scored 28 in the 1st quarter: Over 27.5."
        me = c['side'] if c else side
        line = ((((g.get('odds') or {}).get(k) or {}).get('tt') or {}).get(me) or {}).get('line')
        t = (g['res'][k].get('tt') or [None, None])[0 if me == 'away' else 1]
        lt = f" {line:g}" if isinstance(line, (int, float)) else ''
        res = {'O': f'Over{lt}', 'U': f'Under{lt}'}.get(t, f'landed on{lt}')
        return f"Last time: {day}, {A} @ {H}. {A if me == 'away' else H} scored {a if me == 'away' else h} in the {sw}: {res}."
    if kind == 'side':
        me = c['side'] if c else side
        o = (g.get('odds') or {}).get(k) or {}
        p = ((o.get('ats') or {}).get(me) or {}).get('line') if market == 'ats' else (o.get('ml') or {}).get(me)
        team, opp = (A, H) if me == 'away' else (H, A)
        fact = f"{team} was {fmt_price(p)} vs {opp}" if isinstance(p, (int, float)) else f"{team} played {opp}"
        won = f"The {sw} ended tied {a}-{h}" if a == h else f"{A if a > h else H} won the {sw} {max(a, h)}-{min(a, h)}"
        return f"Last time: {day}, {fact}. {won}."
    return f"Last time: {day}, {A} @ {H}. The {sw} ended {a}-{h}: {outcome(doc, g, k, market)}."


def outcome(doc, g, k, market):
    """The bet's plain outcome: 'Over 1.5', 'both teams scored', 'tied'."""
    r = g['res'][k]
    a, h = r['sc']
    if market == 'total':
        line = (((g.get('odds') or {}).get(k) or {}).get('total') or {}).get('line')
        lt = f" {line:g}" if isinstance(line, (int, float)) else ''
        return {'O': f'Over{lt}', 'U': f'Under{lt}'}.get(r.get('tot'), f'landed on{lt}' if lt else 'a push')
    if market == 'btts':
        return 'both teams scored' if r.get('btts') == 'Y' else 'not both teams scored'
    if market == 'rfi':
        return 'a run scored' if r.get('rfi') == 'Y' else 'no run scored'
    return 'tied' if a == h else f"{code(doc, g['away'] if a > h else g['home'])} won"


# ------------------------------------------------------------- the cards

def generate(sp, doc, G_all, slate, before_date, T, bar=None, scope=None):
    """Cards for one slate (its games), from graded games before before_date.
    bar: the test a record must pass (qualify; scripts/offseason.py passes
    its own for a whole season's records). scope: a set of team slugs (one
    conference, conf_cards): a side angle counts only when the team in the spot
    is one of them, a game angle only when one of them plays; the league rate
    stays the whole league's."""
    bar = bar or qualify
    pool = [G for G in G_all if G['date'] < before_date]
    if scope is not None:
        slate = [G for G in slate if G['g']['away'] in scope or G['g']['home'] in scope]
    cards = []
    for seg in seg_list(sp):
        k = seg['key']
        graded = [G for G in pool if ((G['g'].get('res') or {}).get(k) or {}).get('sc')]
        if not graded:
            continue
        league_graded = graded
        if scope is not None:
            graded = [G for G in graded if G['g']['away'] in scope or G['g']['home'] in scope]
        for market, kind, bet in bets_for(sp, k):
            # the league rate for the same bet
            lg = Rec()
            for G in league_graded:
                if kind == 'side':
                    for s in ('away', 'home'):
                        x = side_result(G['g'], k, market, s, bet)
                        if x:
                            lg.add(*x)
                else:
                    x = game_result(G['g'], k, market, bet)
                    if x:
                        lg.add(*x)
            if lg.rate is None:
                continue
            base = lg.rate
            if kind == 'side':
                if market not in ('ml3', 'tt'):
                    base = 0.5   # every game has a winner and a loser (team totals: the league's own Over / Under rate)
                angles = side_angles(sp) + ([(aid, (lambda t, k: lambda G, c, f, p: t(G, c, k))(t, k)) for aid, t in tt_angles(sp)] if market == 'tt' else [])
                for aid, test in angles:
                    def one(G):
                        o = (G['g'].get('odds') or {}).get(k) or {}
                        f = favorite(o)
                        fits = [c for c in G['sides'].values()
                                if test(G, c, f, ((o.get('ml') or {}).get(c['side'])))]
                        return fits[0] if len(fits) == 1 and (scope is None or fits[0]['slug'] in scope) else None
                    tonight = [(G, one(G)) for G in slate]
                    tonight = [x for x in tonight if x[1]]
                    if not tonight:
                        continue
                    back, fade = Rec(), Rec()
                    for G in graded:
                        c = one(G)
                        if not c:
                            continue
                        for rec, s in ((back, c['side']), (fade, other(c['side']))):
                            x = side_result(G['g'], k, market, s, bet)
                            if x:
                                rec.add(*x, price=ml3_price(G['g'], k, s) if market == 'ml3' else None)
                                rec.last = (G, c, s)
                                rec.log.append((G, s, x[0], bet))
                    for direction, rec in (('Back', back), ('Fade', fade)):
                        if direction == 'Fade' and aid.startswith('tt_'):
                            continue   # the team-total angles are about the team's own number: no opponent card
                        card = bar(rec, base)
                        if not card:
                            continue
                        title, meaning = angle_text(sp, T, 'side_angles', aid, k)
                        G0, c0, s0 = rec.last
                        if market == 'tt':   # "Team total Over: teams off a loss" / "Opponent team total Under: ..."
                            word = 'Over' if bet == 'over' else 'Under'
                            head = f"Team total {word}{': ' if direction == 'Back' else ' vs '}{title[0].lower()}{title[1:]}"
                        else:
                            head = f'{direction} {title[0].lower()}{title[1:]}'
                        card.update({
                            'id': f'{aid}:{k}:{market}:{direction.lower()}' + (f':{bet}' if market == 'tt' else ''), 'angle': aid, 'seg': k, 'mk': market,
                            'tag': tag(sp, k, market), 'dir': direction,
                            'title': head, 'meaning': meaning,
                            'last': last_line(sp, doc, G0, aid, c0, k, market, 'side', bet, s0),
                            'games': [dict({'id': G['g']['id'], 'side': c['side'] if direction == 'Back' else other(c['side'])}, **({'bet': bet} if market == 'tt' else {}))
                                      for G, c in tonight]})
                        if rec.prices:
                            card['avg'] = round(sum(rec.prices) / len(rec.prices))
                        card['info'] = info(sp, doc, rec, k, market, aid)
                        cards.append(card)
                if market == 'tt':
                    # game angles (division, conference, rest...): both teams' totals, each a decision
                    for aid, test in game_angles(sp):
                        def gfits(G):
                            return test(G, favorite((G['g'].get('odds') or {}).get(k)))
                        tonight = [G for G in slate if gfits(G)]
                        if not tonight:
                            continue
                        rec = Rec()
                        for G in graded:
                            if gfits(G):
                                for s in ('away', 'home'):
                                    x = side_result(G['g'], k, market, s, bet)
                                    if x:
                                        rec.add(*x)
                                        rec.last = (G, None, s)
                                        rec.log.append((G, s, x[0], bet))
                        card = bar(rec, base)
                        if not card:
                            continue
                        title, meaning = angle_text(sp, T, 'game_angles', aid, k)
                        G0, _, s0 = rec.last
                        card.update({
                            'id': f'{aid}:{k}:tt:{bet}', 'angle': aid, 'seg': k, 'mk': market,
                            'tag': tag(sp, k, market), 'dir': None,
                            'title': f"Team totals {'Over' if bet == 'over' else 'Under'}: {title[0].lower()}{title[1:]}", 'meaning': meaning,
                            'last': last_line(sp, doc, G0, aid, None, k, market, 'side', bet, s0),
                            'games': [{'id': G['g']['id'], 'side': s, 'bet': bet} for G in tonight for s in ('away', 'home')]})
                        card['info'] = info(sp, doc, rec, k, market, aid)
                        cards.append(card)
            else:
                for aid, test in game_angles(sp):
                    def fits(G):
                        return test(G, favorite((G['g'].get('odds') or {}).get(k)))
                    tonight = [G for G in slate if fits(G)]
                    if not tonight:
                        continue
                    rec = Rec()
                    for G in graded:
                        if fits(G):
                            x = game_result(G['g'], k, market, bet)
                            if x:
                                rec.add(*x, price=ml3_price(G['g'], k, 'draw') if market == 'ml3' else None)
                                rec.last = G
                                rec.log.append((G, None, x[0], bet))
                    card = bar(rec, base)
                    if not card:
                        continue
                    title, meaning = angle_text(sp, T, 'game_angles', aid, k)
                    word = game_bet_word(sp, k, market, bet)
                    G0 = rec.last
                    card.update({
                        'id': f'{aid}:{k}:{market}:{bet}', 'angle': aid, 'seg': k, 'mk': market,
                        'tag': tag(sp, k, market), 'dir': None,
                        'title': f'{word}: {title[0].lower()}{title[1:]}', 'meaning': meaning,
                        'last': last_line(sp, doc, G0, aid, None, k, market, 'game', bet, None),
                        'games': [{'id': G['g']['id'], 'bet': bet,
                                   'label': game_bet_word(sp, k, market, bet, (((G['g'].get('odds') or {}).get(k) or {}).get('total') or {}).get('line'))}
                                  for G in tonight]})
                    if rec.prices:
                        card['avg'] = round(sum(rec.prices) / len(rec.prices))
                    card['info'] = info(sp, doc, rec, k, market, aid)
                    cards.append(card)
    # Mirror angles make the same bet on the same games ("Back home
    # favorites" = "Fade road underdogs"): keep one, worded as Back
    cards.sort(key=lambda c: (-(c['rate'] - c['base']), -(c['units'] or 0), c['dir'] != 'Back', c['id']))
    seen, out = set(), []
    for c in cards:
        sig = (c['seg'], c['mk'], c['w'], c['l'], c['t'], c['units'],
               tuple(sorted((str(x['id']), x.get('side') or x.get('bet')) for x in c['games'])))
        if sig not in seen:
            seen.add(sig)
            out.append(c)
    return out


# ------------------------------------------------------- the info circle (Chris, Dec 17: canvas "Trend info circle", option C)
INFO_RECENT = 10
INFO_V = 1   # a frozen slate's cards get their info once
HOME_ROAD_ANGLES = ('home_fav', 'road_dog', 'home_dog', 'road_fav')


def bet_text(doc, g, k, market, side, bet):
    """The bet as it stood: "UCF +7.5", "UCF -120", "o141.5", "UCF TT o3.5", "Tie"."""
    o = ((g.get('odds') or {}).get(k)) or {}
    who = code(doc, g[side]) if side else ''
    if market == 'ats':
        ln = ((o.get('ats') or {}).get(side) or {}).get('line')
        return f"{who} {'+' if isinstance(ln, (int, float)) and ln > 0 else ''}{fmt_num(ln)}".strip() if ln is not None else who
    if market == 'ml':
        p = (o.get('ml') or {}).get(side)
        return f'{who} {fmt_price(p)}' if isinstance(p, (int, float)) else f'{who} ML'
    if market == 'total':
        ln = (o.get('total') or {}).get('line')
        w = 'o' if bet == 'over' else 'u'
        return f'{w}{fmt_num(ln)}' if ln is not None else ('Over' if bet == 'over' else 'Under')
    if market == 'tt':
        ln = ((o.get('tt') or {}).get(side) or {}).get('line')
        w = 'o' if bet == 'over' else 'u'
        return f'{who} TT {w}{fmt_num(ln)}' if ln is not None else f"{who} TT {'Over' if bet == 'over' else 'Under'}"
    if market == 'ml3':
        return 'Tie' if not side else f'{who} 3-way'
    if market == 'btts':
        return 'BTTS ' + ('Yes' if bet in ('yes', 'Y', 'over') else 'No')
    return who or market


def fmt_num(x):
    return ('%g' % x) if isinstance(x, (int, float)) else ''


def info(sp, doc, rec, k, market, aid):
    """{split: [[key, w, l], [key, w, l]], recent: [{d, a, h, s, r, sc, b}]} for the card's (i).
    The split: college, conference vs non-conference games; pro side bets, home vs road; game bets and
    the home / road favorite / underdog angles, the last 30 days vs before."""
    log = sorted(rec.log, key=lambda e: (e[0]['g']['start'], str(e[0]['g']['id'])))
    if not log:
        return None
    if sp['key'] in COLLEGE and aid not in ('conf', 'nonconf', 'div'):
        keys, pick = ('nonconf', 'conf'), (lambda G, s: 'conf' if G.get('type') == 'conf' else 'nonconf')
    elif log[0][1] is not None and aid not in HOME_ROAD_ANGLES:   # pro side bets (and college conference-game ones)
        keys, pick = ('home', 'road'), (lambda G, s: 'home' if s == 'home' else 'road')
    else:   # game bets, and angles already about home / road and favorite / underdog: lately vs before
        cut = Date.fromordinal(Date.fromisoformat(log[-1][0]['date']).toordinal() - 30).isoformat()
        keys, pick = ('l30', 'prior'), (lambda G, s: 'l30' if G['date'] > cut else 'prior')
    tally = {x: [0, 0] for x in keys}
    for G, s, r, bet in log:
        if r in ('W', 'L'):
            tally[pick(G, s)][0 if r == 'W' else 1] += 1
    recent = []
    for G, s, r, bet in reversed(log[-INFO_RECENT:]):
        g = G['g']
        res = (g.get('res') or {}).get(k) or {}
        recent.append({'d': G['date'][5:].replace('-', '/'), 'a': code(doc, g['away']), 'h': code(doc, g['home']),
                       's': {'away': 'a', 'home': 'h'}.get(s), 'r': r, 'sc': res.get('sc'),
                       'b': bet_text(doc, g, k, market, s, bet), 'c': 1 if G.get('type') == 'conf' else 0})
    return {'split': [[x, tally[x][0], tally[x][1]] for x in keys], 'recent': recent}


def conf_qualify(rec, base):
    """qualify with the conference sample (RULES conf_min_games)."""
    if rec.n < RULES['conf_min_games'] or rec.rate is None or not rec.priced:
        return None
    if rec.rate < base + RULES['min_edge'] - 1e-9 or rec.units <= 0:
        return None
    return {'w': rec.w, 'l': rec.l, 't': rec.t, 'rate': round(rec.rate, 4), 'base': round(base, 4),
            'units': round(rec.units, 2), 'n': rec.n}


def conf_cards(sp, doc, G_all, slate, before_date, T):
    """Conference Trends for one slate (Chris, Dec 17; college only): for each conference with a team on the slate,
    every angle on its teams' games (generate's scope), the best RULES['conf_per'] by edge. Each card carries
    scope 'conf', conf (the short name) and cslug (its page, when it has one)."""
    if sp['key'] not in COLLEGE:
        return []
    import conferences
    teams = doc.get('teams') or {}
    members = {}
    for slug, t in teams.items():
        if t.get('conference') and 'Independent' not in t['conference']:
            members.setdefault(t['conference'], set()).add(slug)
    pages = {full: (slug, short) for slug, short, full in (conferences.LAUNCH.get(sp['key']) or [])}
    on = {teams.get(G['g'][s], {}).get('conference') for G in slate for s in ('away', 'home')}
    by_id = {str(G['g']['id']): G['g'] for G in slate}
    need = sports.MIN_BOOKS.get(sp['key']) or 0

    def on_board(g, k):
        if not g or g.get('nb', need) < need:
            return False
        o = ((g.get('odds') or {}).get(k)) or {}
        return any(v is not None and (not isinstance(v, dict) or any(y is not None for y in v.values())) for v in o.values())
    out = []
    for name in sorted(c for c in on if c in members):
        slug, short = pages.get(name) or (conferences.conf_slug(name), re.sub(r' Conference$', '', name))
        got = generate(sp, doc, G_all, slate, before_date, T, bar=conf_qualify, scope=members[name])
        got = [c for c in got if c['mk'] != 'ml']   # college moneylines never show in All (sport.js trAllCards): don't spend a slot
        # only games the page shows (sport.js lined; sports.MIN_BOOKS: 2+ books): a card whose games are all hidden goes
        got = [dict(c, games=[x for x in c['games'] if on_board(by_id.get(str(x['id'])), c['seg'])]) for c in got]
        got = [c for c in got if c['games']]
        for c in got[:RULES['conf_per']]:
            c = dict(c, id=f"c:{slug}:{c['id']}", scope='conf', conf=short, cfull=name)
            if name in pages:
                c['cslug'] = slug
            out.append(c)
    return out


def ml3_price(g, k, side):
    """The 3-way price on one outcome (away / home / draw)."""
    return ((((g.get('odds') or {}).get(k) or {}).get('ml3')) or {}).get(side)


def qualify(rec, base):
    """The card's numbers when a record clears the bar, else None."""
    if rec.n < RULES['min_games'] or rec.rate is None or not rec.priced:
        return None
    if rec.rate < base + RULES['min_edge'] - 1e-9 or rec.units <= 0:
        return None
    return {'w': rec.w, 'l': rec.l, 't': rec.t, 'rate': round(rec.rate, 4), 'base': round(base, 4),
            'units': round(rec.units, 2), 'n': rec.n}


# ------------------------------------------------------------ the slates

def slates(sp, G_all):
    """[(key, first date, games)]: by date, or by week for NFL / NCAAF."""
    groups = {}
    for G in G_all:
        key = (G['g'].get('wk') or None) if sp.get('schedule') == 'week' else G['date']
        if key:
            groups.setdefault(key, []).append(G)
    out = [(key, min(G['date'] for G in gs), gs) for key, gs in groups.items()]
    return sorted(out, key=lambda x: (x[1], x[0]))


def update(sp, doc, now_utc, log_path=None):
    """{slate key: {cards, frozen}} for the page; open slates regenerate,
    and a slate freezes once its first game starts."""
    old_public = None
    if not log_path:
        log_path = os.path.join(PRIVATE_LOG_DIR, f"{sp['key']}.json")
        old_public = os.path.join(LOG_DIR, f"{sp['key']}.json")
    read_from = log_path if os.path.exists(log_path) or not old_public else old_public
    try:
        with open(read_from, encoding='utf-8') as f:
            log = json.load(f)
    except (OSError, ValueError):
        log = {}
    if log.get('v') != LOG_VERSION:
        log = {'v': LOG_VERSION, 'slates': {}}
    T = tips()
    G_all = prepare(sp, doc)
    groups = slates(sp, G_all)
    today = now_utc.astimezone(ET).date().isoformat()
    latest = max((d for _, d, _ in groups), default=today)
    floor = (Date.fromisoformat(min(latest, today)).toordinal() - RULES['backfill_days'])
    keep = {}
    near = Date.fromordinal(Date.fromisoformat(today).toordinal() + RULES['conf_days']).isoformat()   # conference cards: the next few days only
    yday = Date.fromordinal(Date.fromisoformat(today).toordinal() - (7 if sp.get('schedule') == 'week' else 1)).isoformat()
    for key, d, slate in groups:
        entry = log['slates'].get(key)
        for c in (entry or {}).get('cards') or []:   # frozen before the market tags said "Spread"
            c['tag'] = c['tag'].replace(' ATS', ' Spread')
        if entry is None and Date.fromisoformat(d).toordinal() < floor:
            continue
        starts = [G['g']['start'] for G in slate]
        started = d < today or now_utc >= datetime.fromisoformat(min(starts).replace('Z', '+00:00'))
        if entry is not None and not entry.get('frozen') and started:
            entry = {'cards': entry['cards'], 'frozen': True, 'tv': text_version(T), 'cv': entry.get('cv'), 'iv': entry.get('iv')}   # the cards that were up when it started
        elif entry is None or not entry.get('frozen'):
            entry = {'cards': generate(sp, doc, G_all, slate, d, T), 'frozen': started, 'tv': text_version(T), 'iv': INFO_V}
        elif entry.get('tv') != text_version(T):   # tooltip wording changed: new words, same records
            fresh = {c['id']: c for c in generate(sp, doc, G_all, slate, d, T)}
            for c in entry['cards']:
                f = fresh.get(c['id'])
                if f:
                    c.update(title=f['title'], meaning=f['meaning'], last=f.get('last'))
            entry['tv'] = text_version(T)
        if sp['key'] in COLLEGE and d <= near and (not entry.get('frozen') or entry.get('cv') != CONF_V):
            # an open slate gets fresh ones each run; a frozen one from before Conference Trends gets them once
            entry['cards'] = [c for c in entry['cards'] if c.get('scope') != 'conf'] + conf_cards(sp, doc, G_all, slate, d, T)
            entry['cv'] = CONF_V
        if yday <= d <= near and entry.get('frozen') and entry.get('iv') != INFO_V:
            # a slate frozen before the info circle: its cards get their split and games once, from the same games
            fresh = {c['id']: c for c in generate(sp, doc, G_all, slate, d, T) + conf_cards(sp, doc, G_all, slate, d, T)}
            for c in entry.get('cards') or []:
                if c.get('id') in fresh and fresh[c['id']].get('info'):
                    c['info'] = fresh[c['id']]['info']
            entry['iv'] = INFO_V
        if not (yday <= d <= near):   # the info circle's games: only the days people open (Dec 17; keeps trends.json small)
            for c in entry.get('cards') or []:
                c.pop('info', None)
        keep[key] = entry
    log['slates'] = keep
    os.makedirs(os.path.dirname(log_path), exist_ok=True)
    with open(log_path, 'w', encoding='utf-8') as f:
        json.dump(log, f, separators=(',', ':'))
    if old_public and os.path.exists(old_public):
        os.remove(old_public)   # the public copy (before Dec 11)
    return keep


LAST_SEASON_MAX = 24   # last season's strongest cards on the Trends page's "See last season's trends"


def last_season(sp, hist):
    """Last season's League Trends (history.json, the shared shape): the
    strongest cards over the whole season, without game rows, for the
    Trends page when nothing qualifies yet. None without a history."""
    if not isinstance((hist or {}).get('games'), dict):
        return None
    G = prepare(sp, hist)
    def bar(rec, base):   # the usual bar, but history.json has no prices: units only when every game had one
        if rec.n < RULES['min_games'] or rec.rate is None or rec.rate < base + RULES['min_edge'] - 1e-9:
            return None
        return {'w': rec.w, 'l': rec.l, 't': rec.t, 'rate': round(rec.rate, 4), 'base': round(base, 4),
                'units': round(rec.units, 2) if rec.priced >= rec.n else None, 'n': rec.n}
    keep = ('id', 'angle', 'seg', 'mk', 'tag', 'dir', 'title', 'meaning', 'w', 'l', 't', 'rate', 'base', 'units', 'n')
    cards = [{k: c[k] for k in keep if k in c} for c in generate(sp, hist, G, G, '9999-12-31', tips(), bar=bar)]
    return {'label': str(hist.get('seasonLabel') or hist.get('season') or ''), 'cards': cards[:LAST_SEASON_MAX]}


def page_doc(sp, doc, now_utc, log_path=None):
    """{slug}/trends.json: the cards per slate, the rules and the tooltips."""
    T = tips()
    return {'sport': sp['key'], 'shown': RULES['shown'], 'slates': update(sp, doc, now_utc, log_path),
            'markets': [[seg, m, label] for seg, m, label, _ in sp['family_markets']] + (
                [['game', m, label] for m, label in ((('ml', 'Moneyline'), ('ats', 'Spread'), ('total', 'Total')) if sp['family'] == 'period'
                                                     else (('ats', 'Spread'), ('total', 'Total'), ('ml', 'Moneyline')))]
                if GAME_SEG in seg_list(sp) else []) + (
                [['2h', m, label] for m, label in (('ats', 'Spread'), ('total', 'Total'), ('ml', 'Moneyline'))] if H2_SEG in seg_list(sp) else []) + (
                [[k, 'tt', 'Team Total'] for k in [x['key'] for x in seg_list(sp)] if k in tt_segs(sp)]),
            'segments': {s['key']: seg_words(sp, s['key']) for s in seg_list(sp)},
            'tips': {k: T[k] for k in ('matchup_labels', 'streaks', 'record_line', 'team_trends') if k in T} | {'fade': (T.get('direction') or {}).get('Fade', ''),
                                                                                                 'show_last': show_last_ids(T)}}


# ---------------------------------------------------------------- Premium lockdown (Dec 11)
# The public {slug}/trends.json keeps each slate's free League Trends whole (the first cards of the
# page's default view: All, sorted by %; config/access.json sport.trends.league's Free count) and turns
# every other card into a stand-in ({pv, seg, mk, tag, games: [{id, side}]}: no angle, record, units
# or bet). The whole file goes to premium/{slug}/trends.json; a Premium member's browser gets it from
# the Worker (/premium/file). The build itself reads the whole file (read_doc).
STUB_KEEP = ('seg', 'mk', 'tag', 'scope', 'conf', 'cfull', 'cslug')
ALL_NO_ML3 = 8   # sport.js allCards: a 3-way card never in the first 8


def default_order(cards, college):
    """The cards in the Trends page's default view, in order (sport.js trAllCards: % then units)."""
    xs = [c for c in cards if not (college and c.get('mk') == 'ml')]
    xs = sorted(xs, key=lambda c: (-(c.get('rate') or 0), -(c.get('units') or 0)))
    rest = [c for c in xs if c.get('mk') != 'ml3']
    one = next((c for c in xs if c.get('mk') == 'ml3' and c.get('dir')), None)
    if one and len(rest) >= ALL_NO_ML3:
        rank = len([c for c in xs[:xs.index(one)] if c.get('mk') != 'ml3'])
        rest.insert(max(ALL_NO_ML3, rank), one)
    return rest


def stub_card(c, i):
    out = {k: c[k] for k in STUB_KEEP if k in c}
    out['pv'] = i + 1
    out['games'] = [{'id': x.get('id'), 'side': x.get('side')} for x in c.get('games') or []]
    return out


def public_doc(doc, college, free=None):
    if free is None:
        import premium
        free = premium.free_count('sport.trends.league')
    out = dict(doc)
    slates_out = {}
    for key, slate in (doc.get('slates') or {}).items():
        cards = slate.get('cards') or []
        keep = {id(c) for c in default_order(cards, college)[:free]}
        slates_out[key] = dict(slate, cards=[c if id(c) in keep else stub_card(c, i) for i, c in enumerate(cards)])
    out['slates'] = slates_out
    return out


def write_doc(sp, slug_dir, doc, write_json):
    """The whole trends.json to premium/{slug}/, the public one next to the pages."""
    write_json(os.path.join(PREMIUM_DIR, sp['slug'], 'trends.json'), doc)
    write_json(os.path.join(slug_dir, 'trends.json'), public_doc(doc, sp['key'] in ('ncaab', 'ncaaf', 'ncaabase')))


def read_doc(slug_dir):
    """The whole trends.json for the build: the private copy when there is one."""
    slug = os.path.basename(os.path.normpath(slug_dir))
    for p in (os.path.join(PREMIUM_DIR, slug, 'trends.json'), os.path.join(slug_dir, 'trends.json')):
        try:
            with open(p, encoding='utf-8') as f:
                return drop_stubs(json.load(f))
        except (OSError, ValueError):
            continue
    return {}


def drop_stubs(doc):
    """Only the public file to hand (no private checkout: the grading tests, a local build): its stand-ins
    are no cards, so they go, and the build works on the free cards alone."""
    if not isinstance(doc, dict) or not doc.get('slates'):
        return doc
    return dict(doc, slates={k: dict(v, cards=[c for c in v.get('cards') or [] if not c.get('pv')])
                             for k, v in doc['slates'].items()})
