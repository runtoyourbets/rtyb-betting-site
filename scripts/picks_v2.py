"""
Picks engine v2 (Chris's spec, Dec 1, 2026): picks from the site's own
trend data, tagged, tiered and graded publicly at the posted price.
Replaces scripts/picks.py (its log is archived as picks_log_v1.json).

Every threshold is in config/picks_rules.json.

A candidate is one (game, segment, market, side) with a current price.
Evidence (points for this side; the same evidence for the other side of
the market counts against it; net = for - against):
  E1 Season form, per team, best one: Team Trends Season badge (2), else
     the team's matchup lean, 60%+ over 5+ games (1)
  E2 Matchup badge: Fireworks -> Over / Yes / YRFI, Lockdown -> Under / No /
     NRFI, Mismatch -> the strong team, Stalemate -> Tie (1)
  E3 Hot, per team: Team Trends Last 10 badge (1)
  E4 Rider, per team: the current streak in this segment and market,
     3+ (NCAAB 5+) -> 1, 5+ -> 2
  E5 League Trend: a scripts/trends.py card for the slate backs it (2)
  E6 Team split, at most 2: Team Trends Home / Road / Day badge, or the
     team's Situational Results record in tonight's spot, 70%+ over 6+ (1 each)
  E7 Due: the league market for the segment runs 10+ points under its
     season rate for this side over the last 7 days (football: the last
     completed week), 15+ games (1)
  E8 Projection (totals): the teams' season scoring averages against the
     line (1)
  E9 Starter: MLB NRFI / YRFI from both probable starters' team NRFI %;
     NHL 1P from the goalie's team 1P record in his starts, 5+ starts (1)
  Collide (config collide, off: Chris, Dec 8): drop a pick a team-level trend of
     either team points against; backtested flat (same win %, fewer picks).
  E10 Tonight's number (Chris, Dec 8), spreads (config tonight.markets): each
     team's last 10 in this segment recounted at its spread tonight, 70%+ one way
     over 6+ decided. mode 'veto' (live): no points; a pick is dropped when a team's
     recount points the other way. A Rider (E4) counts only if half its streak
     still covers tonight's line. (As a point, or on totals, it lost units in the backtest.)
Angle tags: Rider (E4), Hot (E3), Due (E7), Spot (E5, E6); a pick needs one.
Market tags: Over, Under, Chalk, Plus.
Kills: no price or started; Chalk worse than -200 (segments) / -250 (full
game); Plus longer than +400; a Tie needs Stalemate or Knotted Up and no
Fireworks on the 1P total; an NHL backup goalie drops his team's E1 / E3 /
E4 on 1P markets; MLB waits for its odds feed.
Tiers: A net 6+, B 4-5; at most 2 per game and 12 per sport per day.

The log (picks_log_v2.json) keeps every pick at its posted line and price;
a posted pick is never withdrawn (its reasons and records keep up until the
game starts; nothing posts until last night's games are final); it is graded at that price once its
segment is final, with the closing price and CLV saved.

  python3 scripts/picks_v2.py dry [YYYY-MM-DD]     today's picks, printed, nothing saved
  python3 scripts/picks_v2.py backtest [sport ...]  both seasons, as-of-date evidence, graded at the close
"""
import glob
import json
import os
import re
import subprocess
import sys
import tempfile
from collections import defaultdict
from datetime import date as Date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sports  # noqa: E402
import trends as TR  # noqa: E402
from grading import win_units  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ET = ZoneInfo('America/New_York')
RULES_PATH = os.path.join(ROOT, 'config', 'picks_rules.json')
LOG_PATH = os.path.join(ROOT, 'picks_log_v2.json')            # the public record: picks whose game has started
PRIVATE_LOG = os.path.join(ROOT, 'premium', 'picks_log_v2.json')   # every pick (Premium lockdown, Dec 11; private repo)


def log_path():
    """The log to read: the private one (every pick, today's too) when the build has it, else the public record."""
    return PRIVATE_LOG if os.path.exists(PRIVATE_LOG) else LOG_PATH


def public_log(log, now):
    """The public record (Dec 11): today's picks leave it until their game starts, so the repo and the site
    never show a pick before puck drop / tip-off; each one joins it with its posted time, line and price."""
    stamp = now.strftime('%Y-%m-%dT%H:%M')
    keep = {k: p for k, p in (log.get('picks') or {}).items()
            if p.get('status') not in ('pending', None) or p.get('close') or (p.get('start') or '9999')[:16] <= stamp}
    return dict({k: v for k, v in log.items() if k != 'late'}, picks=keep)   # `late` (skipped picks) stays private
NODE_HELPER = os.path.join(ROOT, 'scripts', 'picks_v2_node.js')
FULL = ('game', '2h')
SIT_MARKETS = {'nba': ['ats', 'tot', 'su'], 'wnba': ['ats', 'tot', 'su'], 'ncaab': ['ats', 'tot'],
               'nhl': ['su', 'tot', 'btts'], 'mlb': ['su', 'ats', 'tot', 'rfi'], 'ncaabase': ['su', 'ats', 'tot'], 'nfl': ['su', 'ats', 'tot'], 'ncaaf': ['su', 'ats', 'tot']}
OPP = {'away': 'home', 'home': 'away', 'hi': 'lo', 'lo': 'hi', 'tie': None}
# Spot is off for now (Chris, Dec 1): a League Trend still backs a lean, as a reason, with no tag
ANGLE_TAG = {'E3': 'Hot', 'E4': 'Rider', 'E7': 'Due'}
TAGS = ['Over', 'Under', 'Chalk', 'Plus', 'Rider', 'Hot', 'Due', 'Fresh', 'Tired', 'Home Cooking', 'Road Weary']

# The situational narratives (Chris, Dec 1): a Situational Results spot today's game fits,
# as (narrative, the words after the record). Spots outside these four don't count.
SPOTS = {
    # Fresh: more rest than usual, or than the opponent
    'Rest advantage': ('Fresh', 'with a rest advantage'),
    'Rested': ('Fresh', 'with more rest than the opponent'),
    '2+ days rest': ('Fresh', 'on 2+ days of rest'),
    'After 4+ days off': ('Fresh', 'after 4+ days off'),
    'After bye': ('Fresh', 'coming off a bye'),
    'After an off day': ('Fresh', 'after an off day'),
    'Opponent on 2nd leg of back-to-back': ('Fresh', 'when the opponent is on the 2nd night of a back-to-back'),
    'Opponent on back-to-back': ('Fresh', 'when the opponent is on a back-to-back'),
    # Tired: less rest, a busy stretch
    'Back-to-back, 2nd leg': ('Tired', 'on the 2nd night of a back-to-back'),
    'Back-to-back team': ('Tired', 'on a back-to-back when the opponent is not'),
    'Back-to-back': ('Tired', 'on a back-to-back'),
    '3 games in 4 nights': ('Tired', 'in a 3rd game in 4 nights'),
    'Rest disadvantage': ('Tired', 'with less rest than the opponent'),
    'Tired': ('Tired', 'with less rest than the opponent'),
    'Short week': ('Tired', 'on a short week'),
    'After Monday night': ('Tired', 'after playing Monday night'),
    '2nd game in 3 days': ('Tired', 'in a 2nd game in 3 days'),
    'Day game after a night game': ('Tired', 'in a day game after a night game'),
    '2nd game of a doubleheader': ('Tired', 'in the 2nd game of a doubleheader'),
    # Home Cooking
    'Home': ('Home Cooking', 'at home'),
    'First home game after a road trip': ('Home Cooking', 'in its first home game after a road trip'),
    'First home game after a 3+ game road trip': ('Home Cooking', 'in its first home game after a road trip'),
    # Road Weary
    'Away': ('Road Weary', 'on the road'),
    '3rd+ game of a road trip': ('Road Weary', 'in the 3rd+ game of a road trip'),
    '2nd straight road game': ('Road Weary', 'in a 2nd straight road game'),
    'Last game of a road trip': ('Road Weary', 'in the last game of a road trip'),
    'Crossed 2+ time zones': ('Road Weary', 'after crossing 2+ time zones'),
    'At altitude': ('Road Weary', 'at altitude'),
    'At altitude (Denver)': ('Road Weary', 'at altitude in Denver'),
    'At altitude (Coors Field)': ('Road Weary', 'at Coors Field'),
}
# a side bet's story points one way: Fresh / Home Cooking back a team that does well there,
# Tired / Road Weary fade a team that does badly there (totals: either way)
SPOT_UP = {'Fresh', 'Home Cooking'}
SPOT_LETTER = {'ml': 'W', 'ats': 'W', 'total': 'O', 'btts': 'Y', 'rfi': 'N'}


def rules():
    with open(RULES_PATH, encoding='utf-8') as f:
        return json.load(f)


def read_json(path, default=None):
    try:
        with open(path, encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def num(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool)


def implied(p):
    return -p / (-p + 100) if p < 0 else 100 / (p + 100)


# ------------------------------------------------------------------ data
def data_path(sp):
    return os.path.join(ROOT, sp['slug'], 'sport.json' if sp['key'] == 'nhl' else 'data.json')


def load_doc(sp, which='current'):
    """The season's games in data.json's shape; last season's from
    history.json (NHL history-games.json) with this season's teams and
    segments."""
    cur = read_json(data_path(sp), {}) or {}
    if which == 'current':
        return cur
    if which == 'prev2':   # the season before last (history-{season}.json; the systems backtest, Dec 10)
        older = sorted(glob.glob(os.path.join(ROOT, sp['slug'], 'history-20*.json')))
        hist = read_json(older[-1], {}) or {} if older else {}
    else:
        hist = read_json(os.path.join(ROOT, sp['slug'], 'history-games.json' if sp['key'] == 'nhl' else 'history.json'), {}) or {}
    doc = dict(cur)
    doc['games'] = hist.get('games') or {}
    doc['season'], doc['seasonLabel'] = hist.get('season'), hist.get('seasonLabel')
    doc.pop('totalCuts', None)   # this season's cuts; last season's thirds aren't saved
    return doc


def seg_odds(g, k):
    return ((g.get('fo') if k in FULL else g.get('odds')) or {}).get(k) or {}


def seg_res(g, k):
    return ((g.get('fr') if k in FULL else g.get('res')) or {}).get(k)


def markets_of(sp, doc):
    """[(seg, market)] a pick can be on: the first segments' markets, then the full game."""
    out = [(m[0], m[1]) for m in doc.get('markets') or []]
    if any(s.get('key') == 'game' for s in doc.get('fullRun') or []):
        out += [('game', 'ml'), ('game', 'ats'), ('game', 'total')]
    return out


def et_date(iso):
    return datetime.fromisoformat(iso.replace('Z', '+00:00')).astimezone(ET).date().isoformat()


def started(g, now):
    if g.get('state') in ('in', 'final', 'post'):
        return True
    return bool(g.get('start')) and datetime.fromisoformat(g['start'].replace('Z', '+00:00')) <= now


# ----------------------------------------------------- candidates and prices
def options(g, k, m):
    """[(sel, line, price)] for one segment market: sel away / home (sides),
    hi / lo (Over / Yes / YRFI, Under / No / NRFI), tie (3-way)."""
    o = seg_odds(g, k)
    out = []
    if m == 'ml':
        for s in ('away', 'home'):
            p = (o.get('ml') or {}).get(s)
            if num(p):
                out.append((s, None, p))
    elif m == 'ats':
        for s in ('away', 'home'):
            x = (o.get('ats') or {}).get(s) or {}
            if num(x.get('line')) and num(x.get('price')):
                out.append((s, x['line'], x['price']))
    elif m == 'total':
        t = o.get('total') or {}
        for s, key in (('hi', 'over'), ('lo', 'under')):
            if num(t.get(key)) and num(t.get('line')):
                out.append((s, t['line'], t[key]))
    elif m == 'btts':
        b = o.get('btts') or {}
        for s, key in (('hi', 'yes'), ('lo', 'no')):
            if num(b.get(key)):
                out.append((s, None, b[key]))
    elif m == 'rfi':
        r = o.get('nrfi_yrfi') or {}
        for s, key in (('hi', 'yrfi'), ('lo', 'nrfi')):
            if num(r.get(key)):
                out.append((s, None, r[key]))
    elif m == 'ml3':
        p = (o.get('ml3') or {}).get('draw')
        if num(p):
            out.append(('tie', None, p))
    return out


def result(g, k, m, sel):
    """W / L / P for a pick on a finished segment, or None (not graded)."""
    r = seg_res(g, k)
    if not r or not r.get('sc') or r.get('na'):
        return None
    if m in ('ml', 'ats'):
        v = r.get('su' if m == 'ml' else 'ats')
        if v in (None, 'NA'):
            return None
        if sel == 'home':
            v = {'W': 'L', 'L': 'W'}.get(v, v)
        return 'P' if v in ('T', 'P') else v
    if m == 'ml3':
        v = r.get('su')
        return None if v in (None, 'NA') else 'W' if v in ('T', 'P') else 'L'
    key = {'total': 'tot', 'btts': 'btts', 'rfi': 'rfi'}[m]
    v = r.get(key)
    if v in (None, 'NA'):
        return None
    hi = v in ('O', 'Y')
    if v == 'P':
        return 'P'
    return 'W' if hi == (sel == 'hi') else 'L'


def units(res, price):
    if res == 'W':
        return round(win_units(price), 4)
    return -1.0 if res == 'L' else 0.0


# --------------------------------------------------------- the season state
class Season:
    """Every team's results, scoring, starters and the league's market rates,
    built game by game in start order; snap(d) reads them as of day d."""

    def __init__(self, sp, doc):
        self.sp, self.doc, self.key = sp, doc, sp['key']
        self.weekly = sp.get('schedule') == 'week'
        self.games = sorted((g for gs in (doc.get('games') or {}).values() for g in gs
                             if g.get('start') and g.get('state') not in ('postponed', 'canceled')),
                            key=lambda g: (g['start'], str(g['id'])))
        for g in self.games:
            g['_d'] = et_date(g['start'])
        self.mk = markets_of(sp, doc)
        self.teams = doc.get('teams') or {}

    def before(self, d):
        return [g for g in self.games if g['_d'] < d and g.get('state') == 'final']

    # a team's letters in one market, oldest first
    @staticmethod
    def letter(g, k, m, side):
        r = seg_res(g, k)
        if not r or not r.get('sc') or r.get('na'):
            return None
        if m in ('ml', 'ats'):
            v = r.get('su' if m == 'ml' else 'ats')
            if v in (None, 'NA'):
                return None
            if m == 'ats' and not seg_odds(g, k).get('ats'):
                return None
            return {'W': 'L', 'L': 'W'}.get(v, v) if side == 'home' else v
        if m == 'ml3':
            v = r.get('su')
            return None if v in (None, 'NA') else ('T' if v in ('T', 'P') else 'X')
        v = r.get({'total': 'tot', 'btts': 'btts', 'rfi': 'rfi'}[m])
        if v in (None, 'NA'):
            return None
        if m == 'total' and not (seg_odds(g, k).get('total') or {}).get('line') and not (r.get('u') or {}).get('tot'):
            return None
        return v

    def snap(self, d):
        """{seqs: {slug: {(k, m): [letter]}}, scored: {slug: {k: [for, against]}},
        starts: {slug: {starter id: [games]}}, goalie_use: {slug: {id: n}}, games: [final before d]}"""
        seqs = defaultdict(lambda: defaultdict(list))
        scored = defaultdict(lambda: defaultdict(list))
        starts = defaultdict(lambda: defaultdict(list))
        prev = self.before(d)
        college = self.key in ('ncaab', 'ncaaf', 'ncaabase')
        for g in prev:
            for side, i in (('away', 0), ('home', 1)):
                slug, opp = g[side], g['home' if side == 'away' else 'away']
                if college and (slug not in self.teams):
                    continue
                for k, m in self.mk + ([('1p', 'ml3')] if self.key == 'nhl' else []):
                    x = self.letter(g, k, m, side)
                    if x:
                        seqs[slug][(k, m)].append(x)
                for k in {k for k, _ in self.mk}:
                    r = seg_res(g, k)
                    if r and r.get('sc') and not r.get('na'):
                        scored[slug][k].append((r['sc'][i], r['sc'][1 - i]))
                p = g.get('ag' if side == 'away' else 'hg') or g.get('asp' if side == 'away' else 'hsp')
                if p and p.get('id') is not None:
                    starts[slug][str(p['id'])].append((g, side))
        return {'seqs': seqs, 'scored': scored, 'starts': starts, 'games': prev}


HIT = {'ml': 'W', 'ats': 'W', 'total': 'O', 'btts': 'Y', 'rfi': 'Y'}
MISS = {'ml': 'L', 'ats': 'L', 'total': 'U', 'btts': 'N', 'rfi': 'N'}


def lean(m, seq, R):
    """'W' / 'L' (sides) or 'O' / 'U' ... the team's lean, or None (sport.js leanOf)."""
    if m == 'ml3':
        if len(seq) >= R['stalemate']['min_games'] and seq.count('T') / len(seq) >= R['stalemate']['rate']:
            return 'T'
        return None
    a, b = seq.count(HIT[m]), seq.count(MISS[m])
    y = len(seq) if m == 'ml' else a + b
    if y < R['lean']['min_games']:
        return None
    x, kind = (a, HIT[m]) if a >= b else (b, MISS[m])
    return kind if x / y >= R['lean']['rate'] else None


def streak(seq):
    """(letter, length) of the current run; a tie or push ends a run."""
    if not seq or seq[-1] in ('T', 'P', 'X'):
        return None, 0
    n = 0
    for x in reversed(seq):
        if x != seq[-1]:
            break
        n += 1
    return seq[-1], n


def sel_of(m, team_side, letter):
    """The pick a team's letter points at: a side (W -> the team, L -> its
    opponent), hi (O / Y), lo (U / N), tie."""
    if letter is None:
        return None
    if m in ('ml', 'ats'):
        return team_side if letter == 'W' else OPP[team_side] if letter == 'L' else None
    if m == 'ml3':
        return 'tie' if letter == 'T' else None
    return 'hi' if letter in ('O', 'Y') else 'lo' if letter in ('U', 'N') else None


def favorite(o):
    return TR.favorite(o)


# ------------------------------------------------------------- league Due
def due_items(season, d, R, snap, cur_wk=None):
    """{(k, m): {sel_kind: ...}}: for each segment market, the league
    dimensions running 10+ points under their season rate in the window
    (dims: 'hi' (Over / Yes / YRFI), 'home', 'fav'; 'lo', 'away', 'dog' the other way)."""
    if season.weekly:
        wks = sorted({g.get('wk') for g in snap['games'] if g.get('wk') and g.get('wk') != cur_wk}, key=lambda w: (int(str(w).split('-')[0]), int(str(w).split('-')[-1])) if '-' in str(w) else (0, 0))
        last = wks[-1] if wks else None
        win = [g for g in snap['games'] if g.get('wk') == last]
    else:
        lo = (Date.fromisoformat(d) - timedelta(days=R['due']['window_days'])).isoformat()
        win = [g for g in snap['games'] if g['_d'] >= lo]
    out = {}
    for k, m in season.mk:
        def rates(games):
            dims = defaultdict(lambda: [0, 0])
            for g in games:
                r = seg_res(g, k)
                o = seg_odds(g, k)
                if not r or not r.get('sc') or r.get('na'):
                    continue
                if m in ('total', 'btts', 'rfi'):
                    v = r.get({'total': 'tot', 'btts': 'btts', 'rfi': 'rfi'}[m])
                    if v in ('O', 'Y'):
                        dims['hi'][0] += 1
                    elif v in ('U', 'N'):
                        dims['hi'][1] += 1
                elif m in ('ml', 'ats'):
                    if not (o.get('ats') if m == 'ats' else o.get('ml')):
                        continue
                    v = r.get('su' if m == 'ml' else 'ats')
                    if v not in ('W', 'L'):
                        continue
                    dims['home'][0 if v == 'L' else 1] += 1
                    f = favorite(o)
                    if f:
                        dims['fav'][0 if (v == 'W') == (f == 'away') else 1] += 1
            return dims
        s, w = rates(snap['games']), rates(win)
        res = {}
        for dim in s:
            sa, sb = s[dim]
            wa, wb = w[dim]
            if sa + sb == 0 or wa + wb < R['due']['min_games']:
                continue
            sr, wr = sa / (sa + sb), wa / (wa + wb)
            if wr <= sr - R['due']['gap'] + 1e-9:
                res[dim] = (wr, sr, wa, wb)
            elif wr >= sr + R['due']['gap'] - 1e-9:
                res[{'hi': 'lo', 'home': 'away', 'fav': 'dog'}[dim]] = (1 - wr, 1 - sr, wb, wa)
        if res:
            out[(k, m)] = res
    return out


# -------------------------------------------------------------- evidence
SEGW = {'1q': '1st quarter', '1h': '1st half', '1p': '1st period', '1i': '1st inning', 'f5': 'first five', 'game': 'game', '2h': '2nd half'}


def seg_word(k):
    return SEGW.get(k, k)


def seg_words(k):
    w = seg_word(k)
    return w if w == 'first five' else w + 's'


def did(m, letter, k):
    """What a team's letter means, as a verb phrase: 'covered the 1st-quarter spread'."""
    sw = seg_word(k)
    adj = sw.replace(' ', '-')
    if k == 'game':   # the full game reads plainly: 'covered', 'gone Under', 'won'
        return {'ml': {'W': 'won', 'L': 'lost'}, 'ats': {'W': 'covered', 'L': 'failed to cover'},
                'total': {'O': 'gone Over', 'U': 'gone Under'}}.get(m, {}).get(letter, sw)
    if m == 'ml':
        return f'won the {sw}' if letter == 'W' else f'lost the {sw}'
    if m == 'ats':
        return f'covered the {adj} spread' if letter == 'W' else f'failed to cover the {adj} spread'
    if m == 'total':
        return f'gone Over in the {sw}' if letter == 'O' else f'gone Under in the {sw}'
    if m == 'btts':
        return f'seen both teams score in the {sw}' if letter == 'Y' else f'seen a team held scoreless in the {sw}'
    if m == 'rfi':
        return 'seen a run in the 1st inning' if letter == 'Y' else 'kept the 1st inning scoreless'
    if m == 'ml3':
        return f'been tied after the {sw}'
    return sw


def run_word(m, letter, k, n):
    """'won 6 straight 1st quarters', 'gone Under in 5 straight 1st quarters'."""
    sws = 'games' if k == 'game' else seg_words(k)
    if m == 'ml':
        return f"{'won' if letter == 'W' else 'lost'} {n} straight {sws}"
    if m == 'ats':
        verb = 'covered' if letter == 'W' else 'failed to cover'
        return f"{verb} {n} straight" if k == 'game' else f"{verb} {n} straight {seg_word(k).replace(' ', '-')} spreads"
    if m == 'total':
        return f"gone {'Over' if letter == 'O' else 'Under'} in {n} straight {sws}"
    if m == 'btts':
        return f"{'seen both teams score' if letter == 'Y' else 'seen a team held scoreless'} in {n} straight {sws}"
    if m == 'rfi':
        return f"{'seen a 1st-inning run' if letter == 'Y' else 'kept the 1st inning scoreless'} in {n} straight games"
    return f'{n} straight'


BADGE_LETTER = {'fireworks': {'total': 'O', 'rfi': 'Y'}, 'lockdown': {'total': 'U', 'rfi': 'N'},
                'steamroller': 'W', 'dumpster_fire': 'W', 'trading_blows': 'Y', 'clean_sheet': 'N', 'knotted_up': 'T'}


def badge_say(code, c, window):
    """A Team Trends card as a sentence: 'WSH has gone Over in the 1st period in 18 of 24 this season (75%).'"""
    b = BADGE_LETTER.get(c['id'])
    letter = b.get(c['m']) if isinstance(b, dict) else b
    n = c['w'] + c['l']
    just = 'just ' if c['id'] == 'dumpster_fire' else ''
    return f"{code} has {did(c['m'], letter, c['k'])} in {just}{c['w']} of {n} {window} ({round(c['rate'] * 100)}%)."


DIM_WORD = {'hi': {'total': 'Overs', 'btts': 'BTTS Yes', 'rfi': 'YRFIs'}, 'lo': {'total': 'Unders', 'btts': 'BTTS No', 'rfi': 'NRFIs'},
            'home': 'home teams', 'away': 'road teams', 'fav': 'favorites', 'dog': 'underdogs'}


def league_say(c):
    """'League trend: non-conference games have gone Over, 40-33 (55%) this season.'
    (game angles are titled 'Over: non-conference games'; side angles 'Fade big underdogs')"""
    rec = f"{c['w']}-{c['l']} ({round(c['rate'] * 100)}%) this season"
    if ': ' in c['title']:
        word, rest = c['title'].split(': ', 1)
        verb = 'ended tied' if word == 'Tie' else f'gone {word}'
        return f"League trend: {rest} have {verb}, {rec}."
    first, _, rest = c['title'].partition(' ')
    return f"League trend: {({'Back': 'backing', 'Fade': 'fading'}.get(first, first.lower()))} {rest} is {rec}."


def at_line(rows, m, line):
    """A team's segment scores [(for, against)] recounted at tonight's line:
    letters W / L / P (its spread, line from its side) or O / U / P (the total)."""
    out = []
    for f, a in rows:
        v = (f - a + line) if m == 'ats' else (f + a - line)
        out.append('P' if v == 0 else ({'ats': 'W', 'total': 'O'}[m] if v > 0 else {'ats': 'L', 'total': 'U'}[m]))
    return out


def tonight_line(g, k, m, side):
    """Tonight's line for the team's side (spread) or the game's total, or None."""
    o = seg_odds(g, k)
    if m == 'ats':
        return num(((o.get('ats') or {}).get(side) or {}).get('line'))
    if m == 'total':
        return num((o.get('total') or {}).get('line'))
    return None


def evidence(season, g, d, snap, node, cards, due, R):
    """{(k, m): [item]} for one game; item = {e, sel, pts, team, text, say}:
    say is the plain-English line the Picks page shows."""
    key = season.key
    P = R['points']
    drop = set(R.get('drop_evidence') or [])
    out = defaultdict(list)
    seqs = snap['seqs']
    code = {s: ((season.teams.get(g[s]) or {}).get('code') or str(g[s]).upper()[:4]) for s in ('away', 'home')}
    gid = str(g['id'])
    tt = [c for c in node.get('tt') or [] if c['g'] == gid]
    sit = [c for c in node.get('sit') or [] if c['g'] == gid] if 'E6' not in drop else []

    def tt_sel(c):
        if c['bs']:
            return c['bs']
        return {'O': 'hi', 'Y': 'hi', 'U': 'lo', 'N': 'lo', 'T': 'tie'}.get(c['bk'])

    def pct(x):
        return f"{round(x * 100)}%"

    def add(items, e, sel, pts, team, text, say, tag=None):
        if e not in drop and sel:
            items.append({'e': e, 'sel': sel, 'pts': pts, 'team': team, 'text': text, 'say': say, 'tag': tag})

    pairs = list(season.mk) + ([('1p', 'ml3')] if key == 'nhl' else [])
    for k, m in pairs:
        items = out[(k, m)]
        leans = {}
        for side in ('away', 'home'):
            T = code[side]
            seq = seqs.get(g[side], {}).get((k, m), [])
            leans[side] = lean(m, seq, R)
            # E1: the Season badge, else the lean
            badge = [c for c in tt if c['side'] == side and c['k'] == k and c['m'] == m and c['w0'] == 'season']
            if badge:
                c = badge[0]
                add(items, 'E1', tt_sel(c), P['season_badge'], side,
                    f"{T} {k.upper()} {m}, season badge {pct(c['rate'])} ({c['w']}-{c['l']}) {c['units']:+.2f}u", badge_say(T, c, 'this season'))
            elif leans[side]:
                a = seq.count(leans[side])
                add(items, 'E1', sel_of(m, side, leans[side]), P['season_lean'], side,
                    f"{T} {k.upper()} {m}, leans {leans[side]} {a} of {len(seq)}", f"{T} has {did(m, leans[side], k)} in {a} of {len(seq)} this season.")
            # E3: Last 10
            for c in tt:
                if c['side'] == side and c['k'] == k and c['m'] == m and c['w0'] == 'last10':
                    add(items, 'E3', tt_sel(c), P['hot'], side,
                        f"{T} {k.upper()} {m}, Last 10 {pct(c['rate'])} ({c['w']}-{c['l']}) {c['units']:+.2f}u",
                        badge_say(T, c, 'games').replace(f" of {c['w'] + c['l']} games", ' of its last 10'))
            # E4: the streak
            x, n = streak(seq)
            mn = R['rider']['min_by_sport'].get(key, R['rider']['min'])
            TN = R.get('tonight') or {}
            tl = tonight_line(g, k, m, side) if TN and m in TN.get('markets', ('ats', 'total')) else None
            rows = snap['scored'].get(g[side], {}).get(k, [])
            if n >= mn and tl is not None and len(rows) >= n:
                # the streak at tonight's number: at least half of it must still clear
                held = at_line(rows[-n:], m, tl).count(x)
                if held < n * TN.get('rider_hold', 0.5):
                    n = 0
            if n >= mn:
                add(items, 'E4', sel_of(m, side, x), P['rider_long'] if n >= R['rider']['long'] else P['rider'], side,
                    f"{T} {k.upper()} {m}, {n} straight {x}", f"{T} has {run_word(m, x, k, n)}.")
                if items and items[-1]['e'] == 'E4':
                    items[-1]['n'] = n   # the streak's length (Picks Edge buckets)
            # E10: the last 10 recounted at tonight's number (Chris, Dec 8)
            if tl is not None and TN:
                last = at_line(rows[-TN['window']:], m, tl)
                hit = 'W' if m == 'ats' else 'O'
                miss = 'L' if m == 'ats' else 'U'
                a, b = last.count(hit), last.count(miss)
                if a + b >= TN['min_games']:
                    r = a / (a + b)
                    x10 = hit if r >= TN['rate'] else miss if r <= 1 - TN['rate'] else None
                    if x10:
                        c10 = a if x10 == hit else b
                        lw = f"{'+' if tl > 0 else ''}{tl:g}" if m == 'ats' else f"{tl:g}"
                        say = (f"At tonight's {lw}, {T} would have {did(m, x10, k)} in {c10} of its last {a + b}."
                               if m == 'ats' else
                               f"At tonight's total of {lw}, {T}'s last {a + b}{'' if k == 'game' else ' ' + seg_words(k)} went {'Over' if x10 == 'O' else 'Under'} {c10} times.")
                        add(items, 'E10', sel_of(m, side, x10), P.get('tonight', 0), side,
                            f"{T} {k.upper()} {m}, last {a + b} at tonight's {lw}: {c10} {x10}", say)
            # E6: the Situational Results spots today's game fits, as the Fresh / Tired /
            # Home Cooking / Road Weary narratives (Chris, Dec 1)
            for c in sit:
                if c['team'] != side or c['k'] != k or c['mk'] != m or c['label'] not in SPOTS:
                    continue
                tag, words = SPOTS[c['label']]
                hi = c['pct'] >= R['situational']['rate']
                if m in ('ml', 'ats') and hi != (tag in SPOT_UP):
                    continue
                s = (side if hi else OPP[side]) if m in ('ml', 'ats') else ('hi' if hi else 'lo')
                if m == 'rfi':   # the board's NRFI %: high = NRFI
                    s = 'lo' if hi else 'hi'
                w, l = (int(x) for x in str(c['rec']).split('-')[:2])
                just = 'just ' if w < l else ''
                add(items, 'E6', s, P['team_split'], side, f"{T} {k.upper()} {m}, {c['label']} {c['rec']}",
                    f"{T} has {did(m, SPOT_LETTER.get(m, 'W'), k)} in {just}{w} of {w + l} {words}.", tag)
        # E2: the matchup badge
        a, h = leans['away'], leans['home']
        if a and h:
            if m in ('total', 'btts', 'rfi') and a == h:
                word = 'Fireworks' if a in ('O', 'Y') else 'Lockdown'
                lean_w = {'O': 'Over', 'U': 'Under', 'Y': 'Yes', 'N': 'No'}[a]
                add(items, 'E2', sel_of(m, 'away', a), P['matchup_badge'], None, f"{word} {k.upper()} {m}",
                    f"Matchup: both teams lean {lean_w}{'' if k == 'game' else ' in the ' + seg_word(k)} ({word}).")
            elif m in ('ml', 'ats') and a != h and 'T' not in (a, h):
                strong = 'away' if a == 'W' else 'home'
                add(items, 'E2', strong, P['matchup_badge'], None, f"Mismatch {k.upper()} {m}, {code[strong]}",
                    f"Matchup: {code[strong]} usually {'wins' if m == 'ml' else 'covers'}{'' if k == 'game' else ' the ' + seg_word(k)} and {code[OPP[strong]]} usually doesn't (Mismatch).")
            elif m == 'ml3' and a == h == 'T':
                add(items, 'E2', 'tie', P['matchup_badge'], None, f"Stalemate {k.upper()}",
                    f"Matchup: both teams' {seg_words(k)} end tied 40%+ of the time (Stalemate).")
        # E5: League Trends
        for c in cards:
            if c['seg'] != k or c['mk'] != m:
                continue
            for x in c['games']:
                if str(x['id']) != gid:
                    continue
                s = x.get('side') or {'over': 'hi', 'yes': 'hi', 'under': 'lo', 'no': 'lo', 'tie': 'tie'}.get(x.get('bet'))
                add(items, 'E5', s, P['league_trend'], None, f"League: {c['title']} {round(c['rate'] * 100)}% ({c['w']}-{c['l']}) {c['units']:+.2f}u",
                    league_say(c))
        # E7: Due
        dd = due.get((k, m)) or {}
        o = seg_odds(g, k)
        f = favorite(o)
        for dim, (wr, sr, wa, wb) in dd.items():
            if dim in ('hi', 'lo', 'home', 'away'):
                s = dim
            elif f:
                s = f if dim == 'fav' else OPP[f]
            else:
                continue
            dw = DIM_WORD[dim]
            dw = dw.get(m, dw['total']) if isinstance(dw, dict) else dw
            span = 'last week' if season.weekly else 'over the last 7 days'
            add(items, 'E7', s, P['due'], None, f"Due: league {k.upper()} {m} {dim} {pct(wr)} lately vs {pct(sr)} season",
                f"Due: league-wide, {'full-game' if k == 'game' else seg_word(k)} {dw} have hit {pct(wr)} {span}, against {pct(sr)} on the season.")
        # E8: the projection (totals)
        if m == 'total':
            line = (o.get('total') or {}).get('line')
            sc = snap['scored']
            A, H = sc.get(g['away'], {}).get(k, []), sc.get(g['home'], {}).get(k, [])
            mn = R['projection']['min_games']
            if num(line) and len(A) >= mn and len(H) >= mn:
                af, aa = sum(x[0] for x in A) / len(A), sum(x[1] for x in A) / len(A)
                hf, ha = sum(x[0] for x in H) / len(H), sum(x[1] for x in H) / len(H)
                proj = (af + ha) / 2 + (hf + aa) / 2
                s = None
                if key == 'nhl' and k == '1p':
                    nh = R['projection']['nhl_1p']
                    s = 'hi' if proj >= nh['over_at'] else 'lo' if proj <= nh['under_at'] else None
                else:
                    mg = (R['projection']['margin'].get(key) or {}).get(k)
                    if mg is not None:
                        s = 'hi' if proj - line >= mg else 'lo' if line - proj >= mg else None
                add(items, 'E8', s, P['projection'], None, f"Projection {k.upper()} {proj:.1f} vs {line:g}",
                    f"Season scoring averages project {proj:.1f}{'' if k == 'game' else ' in the ' + seg_word(k)}, against a total of {line:g}.")
        # E9: starters
        if (key in ('mlb', 'ncaabase') and m == 'rfi') or (key == 'nhl' and k == '1p' and m == 'ml'):
            st = R['starter']
            vals = {}
            for side in ('away', 'home'):
                p = g.get(('asp' if side == 'away' else 'hsp') if key in ('mlb', 'ncaabase') else ('ag' if side == 'away' else 'hg'))
                gs = snap['starts'].get(g[side], {}).get(str((p or {}).get('id')), [])
                if not p or len(gs) < st['min_starts']:
                    continue
                name = p.get('last') or p.get('name')
                if key in ('mlb', 'ncaabase'):
                    rs = [(seg_res(x, '1i') or {}).get('rfi') for x, _ in gs]
                    rs = [r for r in rs if r in ('Y', 'N')]
                    if len(rs) >= st['min_starts']:
                        vals[side] = (rs.count('N') / len(rs), name)
                else:
                    ws = [Season.letter(x, '1p', 'ml', sd) for x, sd in gs]
                    w, l = ws.count('W'), ws.count('L')
                    if w + l >= st['min_starts']:
                        v = w / (w + l)
                        if v >= st['hi'] or v <= st['lo']:
                            add(items, 'E9', side if v >= st['hi'] else OPP[side], P['starter'], side,
                                f"{code[side]} 1P {w}-{l} with {name} in goal", f"With {name} in goal, {code[side]} is {w}-{l} in 1st periods.")
            if key in ('mlb', 'ncaabase') and len(vals) == 2:
                rates = [v for v, _ in vals.values()]
                txt = ' and '.join(f"{n} {pct(v)}" for v, n in vals.values())
                s = 'lo' if min(rates) >= st['hi'] else 'hi' if max(rates) <= st['lo'] else None
                add(items, 'E9', s, P['starter'], None, 'Both starters NRFI ' + txt, f"NRFI rate in the probable starters' outings: {txt}.")
    return out


def backup_teams(season, g, snap, live):
    """NHL: the sides whose starter isn't the team's most-used goalie (confirmed only when live)."""
    out = set()
    if season.key != 'nhl':
        return out
    for side in ('away', 'home'):
        p = g.get('ag' if side == 'away' else 'hg')
        if not p or p.get('id') is None or (live and p.get('status') != 'confirmed'):
            continue
        use = snap['starts'].get(g[side], {})
        if not use:
            continue
        top = max(use, key=lambda i: len(use[i]))
        if str(p['id']) != top:
            out.add(side)
    return out


def score(items, sel, R):
    """(points, [items]) for one pick: E5 once, E6 at most team_split_max, E7 once, E9 once."""
    mine = [x for x in items if x['sel'] == sel]
    seen, keep, e6 = set(), [], 0
    for x in sorted(mine, key=lambda x: -x['pts']):
        if x['e'] in ('E5', 'E7', 'E9', 'E2', 'E8'):
            if x['e'] in seen:
                continue
            seen.add(x['e'])
        if x['e'] == 'E6':
            if e6 >= R['points']['team_split_max']:
                continue
            e6 += x['pts']
        if x['e'] == 'E10':   # one per team
            if ('E10', x['team']) in seen:
                continue
            seen.add(('E10', x['team']))
        if x['e'] in ('E1',):   # one per team
            if ('E1', x['team']) in seen:
                continue
            seen.add(('E1', x['team']))
        keep.append(x)
    return sum(x['pts'] for x in keep), keep


def market_tags(m, sel, line, price):
    t = []
    if m in ('total', 'btts', 'rfi'):
        t.append('Over' if sel == 'hi' else 'Under')
        if price >= 100:
            t.append('Plus')
    elif m == 'ats':
        t.append('Chalk' if line < 0 or (line == 0 and price < 0) else 'Plus')
    else:
        t.append('Chalk' if price < 0 else 'Plus')
    return t


# the spread's name: Puck Line (NHL), Run Line (MLB), Spread everywhere else (Chris, Dec 1)
LINE_WORD = {'nhl': 'Puck Line', 'mlb': 'Run Line', 'ncaabase': 'Run Line'}


def line_words(text, key):
    """A sentence in the sport's words: 'spread' becomes 'puck line' (NHL) / 'run line' (MLB);
    an older pick's 'PL' / 'RL' is written out."""
    w = LINE_WORD.get(key)
    if not text or not w:
        return text
    text = re.sub(r'\bspread(s?)\b', lambda x: w.lower() + x.group(1), text)
    text = re.sub(r'\bSpread(s?)\b', lambda x: w + x.group(1), text)
    return re.sub(r'\b(PL|RL)\b', w, text)


def pick_word(season, g, k, m, sel, line):
    code = {s: ((season.teams.get(g[s]) or {}).get('code') or str(g[s]).upper()[:4]) for s in ('away', 'home')}
    seg = 'Game' if k == 'game' else k.upper()
    if m in ('ml', 'ats'):
        lw = '' if m == 'ml' else f" {'+' if line > 0 else ''}{line:g}"
        return f"{code[sel]} {seg} {'ML' if m == 'ml' else LINE_WORD.get(season.key, 'Spread')}{lw}"
    if m == 'ml3':
        return f"{seg} Tie (3-Way)"
    if m == 'btts':
        return f"{seg} BTTS {'Yes' if sel == 'hi' else 'No'}"
    if m == 'rfi':
        return 'YRFI' if sel == 'hi' else 'NRFI'
    return f"{seg} {'Over' if sel == 'hi' else 'Under'} {line:g}"


def evaluate(season, games, d, snap, node, cards, R, now=None, live=False, everything=False):
    """The qualifying picks on a day's games (before the per-game / per-day caps).
    everything=True (Picks Edge, Dec 4): every priced option with evidence on either side, qualifying or not
    ('qualified' says which), for the research view; the live picks never pass it."""
    due = due_items(season, d, R, snap, next((g.get('wk') for g in games if g.get('wk')), None))
    out = []
    for g in games:
        if live and started(g, now):
            continue
        ev = evidence(season, g, d, snap, node, cards, due, R)
        backups = backup_teams(season, g, snap, live)
        for (k, m), items in ev.items():
            if backups and k == '1p':
                items = [x for x in items if not (x['team'] in backups and x['e'] in ('E1', 'E3', 'E4'))]
            for sel, line, price in options(g, k, m):
                caps = R['caps']
                if price < (caps['chalk_game'] if k == 'game' else caps['chalk_segment']) or price > caps['plus_max']:
                    continue
                if sel == 'tie':
                    stale = any(x['e'] == 'E2' and x['sel'] == 'tie' for x in items)
                    knot = any(c for c in node.get('tt') or [] if c['g'] == str(g['id']) and c['m'] == 'ml3' and c['id'] == 'knotted_up')
                    fire = any(x['e'] == 'E2' and x['sel'] == 'hi' for x in ev.get((k, 'total'), []))
                    if not (stale or knot) or fire:
                        continue
                TN = R.get('tonight') or {}
                if TN.get('mode') == 'veto':
                    # tonight's number as a check, not a point (Chris, Dec 8): a pick whose
                    # team recount at tonight's line points the other way is dropped
                    if any(x['e'] == 'E10' and x['sel'] == OPP.get(sel) for x in items):
                        continue
                    scored_items = [x for x in items if x['e'] != 'E10']
                else:
                    scored_items = items
                pf, keep = score(scored_items, sel, R)
                pa, against = score(scored_items, OPP.get(sel), R) if OPP.get(sel) else (0, [])
                CL = R.get('collide') or {}
                if m in CL.get('markets', []) and any(x.get('team') and x['e'] in CL.get('evidence', []) for x in against):
                    # trends collide (Chris, Dec 8): a team's own trend points the other way
                    continue
                net = pf - pa
                angles = sorted({x.get('tag') or ANGLE_TAG[x['e']] for x in keep if x.get('tag') or x['e'] in ANGLE_TAG},
                                key=TAGS.index)
                qualified = net >= R['tiers']['B'] and bool(angles)
                if not qualified and not (everything and (keep or against)):
                    continue
                tags = market_tags(m, sel, line, price) + angles
                rider = any(x['e'] == 'E4' for x in keep)
                if rider and not against:
                    align = 'Aligned'
                elif any(x['e'] in ('E4', 'E7') for x in against):
                    align = 'Split'
                else:
                    align = 'Mixed'
                out.append({
                    'id': f"{season.key}|{g['id']}|{k}|{m}|{sel}", 'sport': season.key, 'date': d, 'game': str(g['id']),
                    'start': g.get('start'), 'away': g['away'], 'home': g['home'], 'seg': k, 'mkt': m, 'sel': sel,
                    'pick': pick_word(season, g, k, m, sel, line), 'line': line, 'price': price,
                    'tier': 'A' if net >= R['tiers']['A'] else 'B', 'net': net, 'for': pf, 'against': pa,
                    'tags': tags, 'align': align, 'agree': len(keep),
                    'lines': [x['text'] for x in sorted(keep, key=lambda x: -x['pts'])[:3]],
                    # the narrative: the reasons in plain English, strongest first; the best case for the other side
                    'says': list(dict.fromkeys(x['say'] for x in sorted(keep, key=lambda x: (-x['pts'], x['e'])))),   # a sentence once
                    'other': next((x['say'] for x in sorted(against, key=lambda x: (-x['pts'], x['e']))), None),
                    'evidence': [x['e'] for x in keep], 'evidence_against': [x['e'] for x in against],
                    **({'qualified': qualified, 'ev_pts': [[x['e'], x['pts']] for x in keep], 'ev_pts_against': [[x['e'], x['pts']] for x in against],
                        'rider_n': max([x.get('n') or 0 for x in keep if x['e'] == 'E4'] or [0]),
                        'rider_n_against': max([x.get('n') or 0 for x in against if x['e'] == 'E4'] or [0])} if everything else {}),
                })
    return out


def side_key(p):
    """The side a pick backs: a team (away / home, any market) or a market's side (total Over, BTTS Yes, the tie)."""
    return p['sel'] if p['sel'] in ('away', 'home') else f"{p['mkt']}-{p['sel']}"


def cap(picks, R, taken=None):
    """At most per_game picks a game and per_sport_day a sport a day (highest net, then the earliest start)."""
    taken = taken or []
    per_game, per_day = defaultdict(int), defaultdict(int)
    for p in taken:
        per_game[(p['sport'], p['game'])] += 1
        per_day[(p['sport'], p['date'])] += 1
    out = []
    for p in sorted(picks, key=lambda p: (-p['net'], p['start'] or '', p['id'])):
        if per_game[(p['sport'], p['game'])] >= R['per_game'] or per_day[(p['sport'], p['date'])] >= R['per_sport_day']:
            continue
        # one side per market per game
        if any(q['game'] == p['game'] and q['seg'] == p['seg'] and q['mkt'] == p['mkt'] for q in out + taken if q['sport'] == p['sport']):
            continue
        # one pick per game per side (Chris, Dec 14: Merrimack got 1H spread, game spread and game ML, all lost):
        # the strongest pick on each team and on each total side, across segments and markets
        if R.get('one_per_side') and any(q['game'] == p['game'] and side_key(q) == side_key(p) for q in out + taken if q['sport'] == p['sport']):
            continue
        per_game[(p['sport'], p['game'])] += 1
        per_day[(p['sport'], p['date'])] += 1
        out.append(p)
    return out


# --------------------------------------------------------- Node + League Trends
def run_node(sp, data_file, markets, dates, with_sit=True):
    if not dates:
        return {}
    tmp = tempfile.mkdtemp(prefix='picks_v2_')
    fin, fout = os.path.join(tmp, 'in.json'), os.path.join(tmp, 'out.json')
    R = rules()
    with open(fin, 'w', encoding='utf-8') as f:
        json.dump({'sport': sp['key'], 'data': data_file, 'markets': markets, 'dates': dates, 'sit': with_sit and 'E6' not in (R.get('drop_evidence') or []),
                   'sitMarkets': SIT_MARKETS.get(sp['key'], []), 'sitRate': R['situational']['rate'], 'sitMin': R['situational']['min_games']}, f)
    subprocess.run(['node', NODE_HELPER, fin, fout], check=True)
    return read_json(fout, {}) or {}


def tt_markets(sp):
    return [[m[0], m[1]] for m in (read_json(os.path.join(ROOT, sp['slug'], 'trends.json'), {}) or {}).get('markets') or [] if m[1] != 'tt']


class League:
    """trends.py's cards for a slate, as of its first day."""

    def __init__(self, sp, doc):
        self.sp, self.doc = sp, doc
        self.G = TR.prepare(sp, doc)
        self.T = TR.tips()
        self.groups = {key: (first, gs) for key, first, gs in TR.slates(sp, self.G)}
        self.of = {}
        for key, (first, gs) in self.groups.items():
            for G in gs:
                self.of[str(G['g']['id'])] = key
        self.cache = {}

    def cards(self, game_ids):
        out = []
        for key in {self.of.get(str(i)) for i in game_ids} - {None}:
            if key not in self.cache:
                first, gs = self.groups[key]
                self.cache[key] = [c for c in TR.generate(self.sp, self.doc, self.G, gs, first, self.T) if c['mk'] != 'tt']   # team totals: not Picks yet (Dec 6)
            out += self.cache[key]
        return out


# --------------------------------------------------------------- backtest
def backtest(keys, out_path=None):
    R = rules()
    report = {'picks': []}
    for key in keys:
        sp = sports.BY_KEY[key]
        for which in ('prev', 'current'):
            doc = load_doc(sp, which)
            season = Season(sp, doc)
            lg = League(sp, doc)
            days = sorted({g['_d'] for g in season.games if g.get('state') == 'final'})
            tmp = tempfile.mkdtemp(prefix='picks_v2_bt_')
            dfile = os.path.join(tmp, 'data.json')
            with open(dfile, 'w', encoding='utf-8') as f:
                json.dump(doc, f)
            t0 = datetime.now()
            node = run_node(sp, dfile, tt_markets(sp), days)
            print(f"{key} {which}: {len(days)} days, node {(datetime.now() - t0).seconds}s", flush=True)
            n = 0
            for d in days:
                games = [g for g in season.games if g['_d'] == d and g.get('state') == 'final']
                snap = season.snap(d)
                cards = lg.cards([g['id'] for g in games])
                picks = cap(evaluate(season, games, d, snap, node.get(d) or {}, cards, R), R)
                for p in picks:
                    g = next(x for x in games if str(x['id']) == p['game'])
                    r = result(g, p['seg'], p['mkt'], p['sel'])
                    p['season'] = which
                    p['status'] = r or 'NA'
                    p['units'] = units(r, p['price']) if r else 0.0
                    report['picks'].append(p)
                    n += 1
            print(f"{key} {which}: {n} picks", flush=True)
    if out_path:
        with open(out_path, 'w', encoding='utf-8') as f:
            json.dump(report, f)
    return report


def backtest_all(keys, out_path=None, seasons=('prev', 'current')):
    """Picks Edge (Dec 4): every candidate on every final game of both seasons, graded at the saved price.
    seasons=('prev2', 'prev', 'current'): three seasons (the systems backtest, Dec 10)."""
    R = rules()
    out = []
    for key in keys:
        sp = sports.BY_KEY[key]
        for which in seasons:
            doc = load_doc(sp, which)
            season = Season(sp, doc)
            lg = League(sp, doc)
            days = sorted({g['_d'] for g in season.games if g.get('state') == 'final'})
            if not days:
                continue
            tmp = tempfile.mkdtemp(prefix='picks_v2_bt_')
            dfile = os.path.join(tmp, 'data.json')
            with open(dfile, 'w', encoding='utf-8') as f:
                json.dump(doc, f)
            node = run_node(sp, dfile, tt_markets(sp), days)
            for d in days:
                games = [g for g in season.games if g['_d'] == d and g.get('state') == 'final']
                snap = season.snap(d)
                cards = lg.cards([g['id'] for g in games])
                for p in evaluate(season, games, d, snap, node.get(d) or {}, cards, R, everything=True):
                    g = next(x for x in games if str(x['id']) == p['game'])
                    r = result(g, p['seg'], p['mkt'], p['sel'])
                    if not r:
                        continue
                    for k in ('says', 'other', 'lines'):
                        p.pop(k, None)
                    p['season'], p['status'], p['units'] = which, r, units(r, p['price'])
                    p['sc'] = (seg_res(g, p['seg']) or {}).get('sc')   # [away, home]: for grading at another line
                    out.append(p)
            print(f"{key} {which}: {len(days)} days, {sum(1 for p in out if p['sport'] == key and p['season'] == which)} candidates", flush=True)
    if out_path:
        with open(out_path, 'w', encoding='utf-8') as f:
            json.dump(out, f, separators=(',', ':'))
    return out


def summarize(picks, keyf):
    agg = defaultdict(lambda: [0, 0, 0, 0.0])
    for p in picks:
        for k in keyf(p):
            a = agg[k]
            if p['status'] == 'W':
                a[0] += 1
            elif p['status'] == 'L':
                a[1] += 1
            elif p['status'] == 'P':
                a[2] += 1
            a[3] += p['units']
    return {k: {'w': a[0], 'l': a[1], 'p': a[2], 'units': round(a[3], 2),
                'pct': round(a[0] / (a[0] + a[1]), 3) if a[0] + a[1] else None} for k, a in agg.items()}


# ----------------------------------------------------------------- live
def live_sports(R, now):
    out = []
    for key in R['sports']:
        sp = sports.BY_KEY.get(key)
        if not sp or not sports.is_launched(key) or not sports.in_season(sp, now.astimezone(ET).date()):
            continue
        if key in ('mlb', 'ncaabase') and not any(os.path.exists(os.path.join(ROOT, 'data_feed', src, f'{key}.json')) for src in ('unabated', 'oddsapi')):
            continue   # MLB: no picks until its odds feed is live
        out.append(sp)
    return out


STUCK = timedelta(hours=12)   # a game still not final this long after its start never holds the picks


def held(season, g, d, now):
    """True while last night isn't over (Chris, Dec 30: a pick posted at midnight said "SEA 13 straight" while Seattle was
    still playing the game that ended it). Daily sports: every earlier day's game in the sport is final first, so the team,
    league and Due numbers are all complete. Football posts days ahead: both teams' earlier games are final first."""
    teams = {g['away'], g['home']}
    for h in season.games:
        if h['_d'] >= d or h.get('state') == 'final':
            continue
        if season.weekly and not teams & {h['away'], h['home']}:
            continue
        if now - datetime.fromisoformat(h['start'].replace('Z', '+00:00')) < STUCK:
            return True
    return False


# what a pick says, never what it is: the bet, its line, price and posted time stay as posted
WORDS = ('tier', 'net', 'for', 'against', 'tags', 'align', 'agree', 'lines', 'says', 'other', 'evidence', 'evidence_against')


def freshen(q, p):
    """A posted pick still to start gets today's reasons and records (Chris, Dec 30): a football pick posted days ahead, or
    one from before a late game ended, never shows an old streak."""
    changed = [k for k in WORDS if k in p and q.get(k) != p[k]]
    for k in changed:
        q[k] = p[k]
    return bool(changed)


def todays_picks(now, R=None):
    """[pick] that qualify now on games still to start (daily sports today,
    football the next 7 days), before the caps. None until last night is final (held)."""
    R = R or rules()
    out = []
    for sp in live_sports(R, now):
        doc = load_doc(sp)
        season = Season(sp, doc)
        today = now.astimezone(ET).date()
        days = [(today + timedelta(days=i)).isoformat() for i in range(7 if season.weekly else 1)]
        ready = {d: [g for g in season.games if g['_d'] == d and not started(g, now) and not held(season, g, d, now)] for d in days}
        days = [d for d in days if ready[d]]
        if not days:
            continue
        node = run_node(sp, data_path(sp), tt_markets(sp), days)
        lg = League(sp, doc)
        for d in days:
            games = ready[d]
            snap = season.snap(d)
            cards = lg.cards([g['id'] for g in games])
            for p in evaluate(season, games, d, snap, node.get(d) or {}, cards, R, now=now, live=True):
                p['posted'] = now.strftime('%Y-%m-%dT%H:%MZ')
                out.append(p)
    return out


def too_late(p, R, cache=None):
    """How far the line had already moved our way before we post, when that clears the bar (config moved_our_way); else None.
    Chris, Dec 30: those picks took the worse number and went 40% (34-52, -20.1u) in December; a line that moved against us,
    or not at all, is fine (52-50 and 327-291). Spreads and totals of the spread sports only, what the test covered."""
    c = R.get('moved_our_way') or {}
    bar = (c.get('bar') or {}).get(p.get('seg'))
    if not c.get('on') or not bar or p.get('mkt') not in ('ats', 'total') or p['sport'] not in (c.get('sports') or ()) or p['date'] < c.get('from', ''):
        return None
    f = os.path.join(ROOT, sports.BY_KEY[p['sport']]['slug'], 'odds', f"{p['date']}.json")
    cache = {} if cache is None else cache
    if f not in cache:
        cache[f] = {(str(g.get('away')).lower(), str(g.get('home')).lower()): g for g in (read_json(f, {}) or {}).get('games') or []}
    g = cache[f].get((str(p['away']).lower(), str(p['home']).lower())) or {}
    import linecheck
    o = linecheck._merge(g, 'open', p['seg']).get(p['mkt']) if g else None
    if p['mkt'] == 'ats':
        o = (o or {}).get(p['sel']) or {}
        o = o[0] if isinstance(o, (list, tuple)) and o else o.get('line') if isinstance(o, dict) else None
    else:
        o = (o or {}).get('line')
    if not num(o) or not num(p.get('line')):
        return None
    # our side's number got worse: a spread went down for our team, a total went up on an Over or down on an Under
    d = (o - p['line']) if p['mkt'] == 'ats' else (p['line'] - o) if p['sel'] == 'hi' else (o - p['line'])
    return round(d, 1) if d >= bar else None


def update(now=None):
    """The build's step: post new picks (posted picks never change), save the
    closing line and CLV once a game starts, grade finished ones."""
    now = now or datetime.now(timezone.utc)
    R = rules()
    log = read_json(log_path(), None) or {'v': 2, 'picks': {}}
    taken = list(log['picks'].values())
    today = todays_picks(now, R)
    # a posted pick's reasons and records keep up until its game starts; the bet itself never changes
    for p in today:
        q = log['picks'].get(p['id'])
        if q and q.get('status') in ('pending', None):
            freshen(q, p)
    new, late, files = [], log.setdefault('late', {}), {}
    for p in today:
        if p['id'] in log['picks']:
            continue
        d = too_late(p, R, files)
        if d is None:
            late.pop(p['id'], None)   # it came back: it can post again
            new.append(p)
        else:   # not posted; kept in the private log so the morning report can say how these would have done
            late[p['id']] = dict({k: p.get(k) for k in ('id', 'sport', 'game', 'date', 'start', 'away', 'home', 'seg', 'mkt', 'sel', 'line', 'price', 'pick', 'posted')}, moved=d)
    fresh = cap(new, R, taken)
    for p in fresh:
        p['status'] = 'pending'
        log['picks'][p['id']] = p
    # close, CLV and grades
    docs = {}
    for p in log['picks'].values():
        if p.get('status') not in ('pending', None) and p.get('close'):
            continue
        sp = sports.BY_KEY[p['sport']]
        if p['sport'] not in docs:
            docs[p['sport']] = {str(g['id']): g for gs in (load_doc(sp).get('games') or {}).values() for g in gs}
        g = docs[p['sport']].get(p['game'])
        if not g or not started(g, now):
            continue
        if not p.get('close'):
            for sel, line, price in options(g, p['seg'], p['mkt']):
                if sel == p['sel']:
                    p['close'] = {'line': line, 'price': price}
                    p['clv'] = round(implied(price) - implied(p['price']), 4)
                    if num(line) and num(p.get('line')):
                        p['clv_line'] = round((p['line'] - line) if p['mkt'] == 'ats' else (line - p['line']) if p['sel'] == 'hi' else (p['line'] - line), 2)
        if p['status'] == 'pending' and g.get('state') == 'final':
            r = result(g, p['seg'], p['mkt'], p['sel'])
            if r:
                p['status'], p['units'] = r, units(r, p['price'])
            elif g.get('state') in ('postponed', 'canceled'):
                p['status'], p['units'] = 'NA', 0.0
    if os.path.isdir(os.path.dirname(PRIVATE_LOG)):   # the refresh checks out the private repo here
        with open(PRIVATE_LOG, 'w', encoding='utf-8') as f:
            json.dump(log, f, indent=1, sort_keys=True)
    with open(LOG_PATH, 'w', encoding='utf-8') as f:
        json.dump(public_log(log, now), f, indent=1, sort_keys=True)
    return log, fresh


def records(picks, now):
    """W-L-P and units by tag, tier, alignment and sport + segment, for Today / This week / Season."""
    today = now.astimezone(ET).date()
    monday = today - timedelta(days=today.weekday())
    graded = [p for p in picks if p.get('status') in ('W', 'L', 'P')]
    spans = {'today': [p for p in graded if p['date'] == today.isoformat()],
             'week': [p for p in graded if p['date'] >= monday.isoformat()], 'season': graded}
    return {s: {'tag': summarize(ps, lambda p: p['tags']), 'tier': summarize(ps, lambda p: [p['tier']]),
                'align': summarize(ps, lambda p: [p['align']]), 'sport_seg': summarize(ps, lambda p: [f"{p['sport']} {p['seg']}"])}
            for s, ps in spans.items()}


if __name__ == '__main__':
    cmd = sys.argv[1] if len(sys.argv) > 1 else 'dry'
    if cmd == 'dry':
        at = datetime.now(timezone.utc)
        if len(sys.argv) > 2:
            at = datetime.fromisoformat(sys.argv[2] + 'T10:00:00-05:00').astimezone(timezone.utc)
        R = rules()
        ps = cap(todays_picks(at, R), R)
        print(json.dumps(ps, indent=1))
    elif cmd == 'backtest':
        keys = sys.argv[2:] or ['nba', 'nhl', 'ncaab', 'nfl', 'ncaaf']
        backtest(keys, os.path.join(tempfile.gettempdir(), 'picks_v2_backtest.json'))
