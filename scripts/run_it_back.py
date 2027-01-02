"""
Run It Back (Chris, Dec 15): last night's games in one read, every sport, by the Run To Your Bets Betting Staff.
"Missed yesterday's action? Let's run it back."

Code finds the stories (no AI guessing): easy money (the biggest covers), bad beats (a spread or total missed by 1
or less, or flipped in the final 2:00), dogs that won outright, totals that missed the most, swings (a half or
period that flipped the game: 60 in the 1st half, 120 in the 2nd; 5 goals in the 1st period, 1 after; a comeback
from down at the half), late moments (the NHL's goals in the final 2:00 and empty-net goals that decided the puck
line or the total, from our own play-by-play; basketball and football's final 2:00 from ESPN's, scripts/
fetch_espn_pbp.py) and the night's top players. Claude writes the headline, the dek and 2-3 lines per sport from
those facts only; every number on the page comes from code. The top Hot right now card closes it, with a line
that today's picks are up (no picks record).

  content/run-it-back/{night}.json   {night, status draft | live | skip | redraft, headline, dek,
                                      sports: {key: {on, lines: [..]}}, facts: {key: {...}}, hot, made,
                                      drafted: {model, at}, published}
  /run-it-back/{night}/              the live ones (approved in admin's Run It Back tab); /run-it-back/ the archive

The draft is made once every game of the night is final, from 12:00 AM ET (DRAFT_AT; Chris, Dec 17: live at midnight, or as soon as the night's last game is final if that's later). It goes live on its own
once it passes checks() (Chris, Dec 16; switched on Dec 17); if a check fails it stays a draft with 'held' set,
Chris gets a Telegram ping and approves it in admin. "redraft" (admin) rewrites the words on the next refresh and keeps the facts.
"""
import glob
import gzip
import json
import os
import re
import sys
from datetime import date as Date, datetime, timedelta, timezone
from html import escape as esc

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sports  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIR = os.path.join(ROOT, 'content', 'run-it-back')
HUB = 'run-it-back/'
DRAFT_AT = (0, 0)   # ET: from midnight, once the last game is final (Chris, Dec 17; was 6:30 AM)
MODEL = 'claude-opus-5-5'
LEAD = "Missed yesterday's action? Let's run it back."
BYLINE = 'By RTYB Betting Staff'   # Chris, Dec 16: no need to spell it out
# what counts as big, per sport (points; NHL goals)
BIG_COVER = {'nba': 15, 'wnba': 12, 'ncaab': 15, 'nfl': 14, 'ncaaf': 17, 'nhl': 3, 'mlb': 4, 'ncaabase': 5}
BIG_TOTAL = {'nba': 18, 'wnba': 14, 'ncaab': 18, 'nfl': 13, 'ncaaf': 17, 'nhl': 3, 'mlb': 4, 'ncaabase': 6}
COMEBACK = {'nba': 10, 'wnba': 8, 'ncaab': 8, 'nfl': 10, 'ncaaf': 10}
CLOSE = 1.0          # a bad beat: missed by this or less
BOX_N = 3
# Chris's walkthrough, Dec 15
COLLAPSE = {'nba': 15, 'wnba': 12, 'ncaab': 12, 'nfl': 10, 'ncaaf': 14}     # led at the half, outscored by this after
SURGE_PTS = {'nba': 70, 'wnba': 55, 'ncaab': 50, 'nfl': 21, 'ncaaf': 28}   # a 2nd half this big
SURGE_BY = {'nba': 12, 'wnba': 10, 'ncaab': 12, 'nfl': 14, 'ncaaf': 17}    # or won the 2nd half by this much
GLARING = 0.75       # a conference side at 75%+ ...
GLARING_N = 3        # ... over 3+ games
DOW_MIN = 4          # Day of Week: 4+ games on that weekday to mention
MATINEE_ET = 17      # a game starting before 5 PM ET
STREAK_MIN = 5       # Streaks (Chris, Dec 28): 5+ straight, still going or ended that night
STREAK_N, ENDED_N, IMPROVED_N = 4, 2, 2   # rows: still going, ended, football's season records
IMPROVED_PCT, IMPROVED_MIN = 0.7, 8       # "Jaguars improved to 11-4 (ML)": 70%+ over 8+ games
NAMED_NIGHTS = {('ncaab', 0): 'Big Monday', ('ncaab', 1): 'Super Tuesday'}   # January to March only
NAMED_MONTHS = (1, 2, 3)


def et_now(now_utc=None):
    import front
    return (now_utc or datetime.now(timezone.utc)).astimezone(front.ET)


def path_of(night):
    return os.path.join(DIR, f'{night}.json')


def read(night):
    try:
        with open(path_of(night), encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def save(doc):
    import hyphens
    os.makedirs(DIR, exist_ok=True)
    with open(path_of(doc['night']), 'w', encoding='utf-8') as f:
        f.write(hyphens.plain(json.dumps(doc, indent=1, ensure_ascii=False)) + '\n')


def fmt(x):
    x = float(x)
    return str(int(x)) if x == int(x) else f'{x:.1f}'


def signed(x):
    return ('+' if x > 0 else '') + fmt(x)


# Chris, Dec 17: every record is told from the side that won it, with its % ("underdogs went 26-18 ATS (59%)",
# never "favorites went 18-26")
OPPOSITE = {'Favorites': 'Underdogs', 'Home': 'Road teams', 'Over': 'Under', 'BTTS Yes': 'BTTS No'}


def framed(label, rec):
    """('Favorites (ATS)', '6-7-0') -> 'Underdogs 7-6 ATS (54%)'; ('Over/Under', '8-5-0') -> 'Over 8-5 (62%)'."""
    try:
        w, l = (int(v) for v in str(rec).split('-')[:2])
    except ValueError:
        return None
    if not w + l or label.startswith('Tie'):
        return None
    m = re.match(r'^(.*?)\s*\((.*?)\)\s*$', label)
    who, mk = (m.group(1), m.group(2)) if m else (label, '')
    line = ''
    if who.startswith('O/U') or who.startswith('Over'):
        line = who.split(' ', 1)[1] if who.startswith('O/U') and ' ' in who else ''
        who, mk = 'Over', ''
    if w == l and who == 'Over':   # Chris, Dec 28: "Totals went 6-6", never "the Over and the Under went 6-6"
        return f"{'Over-Under ' + line if line else 'Totals'} {w}-{l} (50%)"
    if l > w:
        who = OPPOSITE.get(who) or OPPOSITE.get(who.replace(' teams', ''))
        if not who:
            return None
        w, l = l, w
    who = 'Home teams' if who == 'Home' else who
    if mk == 'ML':   # Chris, Dec 19: "Favorites (ML) 26-6 (81%)", not "straight up"
        who, mk = f'{who} (ML)', ''
    word = {'ATS': 'ATS', 'ML': '(ML)', 'Puck Line': 'on the puck line', 'Run Line': 'on the run line'}.get(mk, mk)
    return f"{who}{' ' + line if line else ''} {w}-{l}{' ' + word if word else ''} ({round(100 * w / (w + l))}%)"


def streak_words(key, team, kind, seg, m, v, kd, n, vals):
    """{'text', 'sub', 'pill'} of a Streaks row: "Bruins went Over 1.5 again in the 1st Period", "Over is 30-9 (77%)
    this season", "17 straight"."""
    at = {'home': ' at home', 'away': ' on the road'}.get(v, '')
    of, inn = (f' the {seg}', f' in the {seg}') if seg else ('', '')
    num = ' 1.5' if key == 'nhl' and seg else ''
    line = {'nhl': 'puck line', 'mlb': 'run line', 'ncaabase': 'run line'}.get(key)
    cover = f' the {line}{inn}' if line else of
    ou = {'O': 'Over', 'U': 'Under'}.get(kd)
    did = {'su': f"{'won' if kd == 'W' else 'lost'}{of} again", 'ats': f"{'covered' if kd == 'W' else 'failed to cover'}{cover} again",
           'tot': f'went {ou}{num} again{inn}', 'tt': f'went {ou} their team total again{inn}',
           'btts': f"hit BTTS {'Yes' if kd == 'Y' else 'No'} again{inn}", 'rfi': f"hit {'YRFI' if kd == 'Y' else 'NRFI'} again"}[m]
    pre = f'{seg} ' if seg else ''
    run = {'su': f"{pre}{'wins' if kd == 'W' else 'losses'}", 'ats': f"{pre}{'covers' if kd == 'W' else 'games without a cover'}",
           'tot': f'{pre}{ou}{num}' + ('' if num else 's'), 'tt': f'{pre}team total {ou}s',
           'btts': f"{pre}BTTS {'Yes' if kd == 'Y' else 'No'}", 'rfi': 'YRFI' if kd == 'Y' else 'NRFI'}[m]
    # the season's record in that market, home or road only when the run is
    if m in ('su', 'ats'):
        w, l, p = (sum(x in c for x in vals) for c in (('W',), ('L',), ('T', 'P')))
        mk = '(ML)' if m == 'su' else f'on the {line}' if line else 'ATS'
        rec = f"{w}-{l}{f'-{p}' if p else ''} {mk}{inn}{at}"
        sub = f"{'Improved' if vals[-1] == 'W' else 'Fell' if vals[-1] == 'L' else 'Now'}{'' if vals[-1] not in 'WL' else ' to'} {rec} this season"
    else:
        yes, no = ('O', 'U') if m in ('tot', 'tt') else ('Y', 'N')
        a, b = vals.count(yes), vals.count(no)
        top, x, y = (yes, a, b) if a >= b else (no, b, a)
        word = {'O': 'Over', 'U': 'Under'}.get(top) or {'btts': {'Y': 'BTTS Yes', 'N': 'BTTS No'}, 'rfi': {'Y': 'YRFI', 'N': 'NRFI'}}[m][top]
        sub = f"{'Team total ' if m == 'tt' else ''}{word}{num if m == 'tot' else ''} is {x}-{y} ({round(100 * x / (x + y))}%){inn}{at} this season"
    if kind == 'improved':
        w, l = vals.count('W'), vals.count('L')
        return {'text': f'{team} improved to {rec}', 'sub': 'This season', 'pill': f'{round(100 * w / (w + l))}%'}
    if kind == 'ended':
        return {'text': f"{team}{chr(39) if team.endswith('s') else chr(39) + 's'} run of {run}{at} is over", 'sub': sub, 'pill': f'Ended at {n}'}
    return {'text': f'{team} {did}{at}', 'sub': sub, 'pill': f'{n} straight'}


# Points an Over still needs with 2:00 left before it counts as a late one (Chris, Jan 2: "do the math on it... they needed 1
# point"): games score 9 or 10 in those two minutes (112 games, Dec 30 to Jan 1), so a short gap was going Over anyway.
LATE_NEED = {'nba': 7, 'wnba': 7, 'ncaab': 7, 'nfl': 4, 'ncaaf': 4}
LATE_SAY = ('Under {line} had {room} points to spare with 2:00 left. They scored {got}',
            'Needed {need} points in the last two minutes to go Over {line} and got {got}',
            '{got} points in the final 2:00 took it from {pts} to {end}, past {line}',
            'Sitting on {pts} late, then a {got}-point finish sent it Over {line}')   # in turn, so no two rows read the same


def secs(clock):
    """'1:34' or '31.0' -> seconds left."""
    try:
        m, _, s = str(clock).rpartition(':')
        return 60 * int(m or 0) + float(s)
    except ValueError:
        return 999


def play_words(text):
    """ESPN's play as a person says it: "Dominick Barlow's free throw"; None when it isn't one we know."""
    own = lambda n: n.strip() + ("'" if n.strip().endswith('s') else "'s")
    two = ' and a two-point conversion' if re.search(r'two-point conversion\)', text or '', re.I) and 'fail' not in text.lower() else ''
    m = re.match(r'(.+?) (\d+) Yd pass from ([^(]+?)\s*(?:\(|$)', text or '', re.I)
    if m:
        return f"{own(m[3])} {m[2]}-yard touchdown pass to {m[1]}{two}"
    m = re.match(r'(.+?) (\d+) Yd (?:run|rush)', text or '', re.I)
    if m:
        return f"{own(m[1])} {m[2]}-yard touchdown run{two}"
    m = re.match(r'(.+?) (\d+) Yd field goal', text or '', re.I)
    if m:
        return f"{own(m[1])} {m[2]}-yard field goal"
    m = re.match(r'(.+?) makes (.+)', text or '')
    if m:
        what = re.sub(r'\(.*', '', m[2])
        for k, w in (('free throw', 'free throw'), ('three point', 'three'), ('dunk', 'dunk'), ('layup', 'layup'), ('jump', 'jumper')):
            if k in what:
                return f'{own(m[1])} {w}'
        return f'{own(m[1])} basket'
    return None


def price(p):
    return '-' if p is None else (f'+{int(p)}' if p > 0 else str(int(p)))


# ------------------------------------------------------------------ the facts
class Night:
    def __init__(self, key, night):
        import front
        self.key, self.night = key, night
        self.sp = sports.BY_KEY[key]
        self.S = front.Sport(self.sp)
        self.night_games = self.S.games(night)
        self.games = [g for g in self.night_games if g.get('state') == 'final' and ((g.get('fo') or {}).get('game'))]
        self.first = (self.S.segments or self.sp['segments'])[0]
        self.pbp = self._pbp()
        self.nhl = self._nhl() if key == 'nhl' else {}

    def name(self, slug):
        t = self.S.team(slug)
        return t.get('short') or t.get('name') or (self.S.doc.get('otherTeams') or {}).get(slug) or self.S.code(slug)

    def _pbp(self):
        try:
            with open(os.path.join(ROOT, 'data_feed', 'pbp', self.key, f'{self.night}.json'), encoding='utf-8') as f:
                return json.load(f).get('games') or {}
        except (OSError, ValueError):
            return {}

    def _nhl(self):
        out = {}
        for p in sorted(glob.glob(os.path.join(ROOT, 'data_feed', 'nhl_shots', '*.json.gz')))[-1:]:
            try:
                games = json.load(gzip.open(p)).get('games') or {}
            except (OSError, ValueError):
                continue
            for gid, g in games.items():
                if g.get('d') == self.night:
                    out[gid] = g
        for gid, g in self.pbp.items():   # the night's own file, there right after the last game (nhl_pbp.night)
            out[gid] = {**out.get(gid, {}), **g}
        return out

    # one game, everything a story needs
    def game(self, g):
        fo = (g.get('fo') or {}).get('game') or {}
        a, h, sa, sh = g['away'], g['home'], g.get('as'), g.get('hs')
        out = {'id': str(g.get('id')), 'away': a, 'home': h, 'an': self.name(a), 'hn': self.name(h), 'as': sa, 'hs': sh,
               'note': (g.get('note') or '').split(' - ')[0].strip() or None, 'tags': [], 'start': g.get('start'),
               'ranks': [g.get('ar'), g.get('hr')], 'res': g.get('res') or {}, 'als': g.get('als'), 'hls': g.get('hls'),
               'conf': [self.S.team(a).get('conference'), self.S.team(h).get('conference')]}
        if g.get('neutral'):
            out['neutral'] = True   # no real home team (Chris, Jan 1)
        if sa is None or sh is None:
            return out
        al = ((fo.get('ats') or {}).get('away') or {}).get('line')
        if isinstance(al, (int, float)):
            cov = (sa - sh) + al   # > 0: the away side covered by that much
            fav = 'away' if al < 0 else 'home'
            out['spread'] = {'away_line': al, 'cover': cov, 'fav': fav,
                             'covered': 'away' if cov > 0 else 'home' if cov < 0 else 'push'}
        tl = (fo.get('total') or {}).get('line')
        if isinstance(tl, (int, float)):
            out['total'] = {'line': tl, 'pts': sa + sh, 'diff': sa + sh - tl}
        ml = fo.get('ml') or {}
        if isinstance(ml.get('away'), (int, float)) and isinstance(ml.get('home'), (int, float)):
            dog = 'away' if ml['away'] > ml['home'] else 'home'
            win = 'away' if sa > sh else 'home' if sh > sa else None
            out['ml'] = {'away': ml['away'], 'home': ml['home'], 'dog': dog, 'winner': win}
        # the first segment and the halves
        r1 = (g.get('res') or {}).get(self.first['key']) or {}
        if r1.get('sc'):
            out['first'] = {'seg': self.first['label'], 'sc': r1['sc'], 'su': r1.get('su'), 'ats': r1.get('ats'), 'tot': r1.get('tot')}
        r2 = ((g.get('fr') or {}).get('2h') or {}).get('sc')
        h1 = ((g.get('res') or {}).get('1h') or {}).get('sc')
        if h1 and r2:
            out['halves'] = [h1, r2]
        if self.key == 'nhl':
            self._nhl_game(g, out)
        p = self.pbp.get(out['id'])
        if p:
            out['pre2'] = p.get('pre2')
            out['late'] = p.get('late') or []
            out['leaders'] = p.get('leaders') or []
            if self.key != 'nhl':
                out['finish'] = self.finish(out)
        self._tags(out)
        return out

    def _nhl_game(self, g, out):
        als, hls = g.get('als') or [], g.get('hls') or []
        out['p1'] = [als[0], hls[0]] if als and hls else [None, None]   # 'ag' / 'hg' are the goalies
        code = {self.S.code(g['away']): 'away', self.S.code(g['home']): 'home'}
        hit = next((x for x in self.nhl.values() if code.get(x.get('a')) == 'away' and code.get(x.get('h')) == 'home'), None)
        if not hit:   # the NHL's codes differ from ours for a few teams (SJS / SJ ...): match on the final instead
            hit = next((x for x in self.nhl.values() if x.get('as') == g.get('as') and x.get('hs') == g.get('hs')
                        and (code.get(x.get('a')) == 'away' or code.get(x.get('h')) == 'home')), None)
        if not hit:
            return
        names = hit.get('n') or {}
        out['note'] = out.get('note') or hit.get('ev')   # the Winter Classic...
        goals = []
        sa = sh = 0
        for r in hit.get('s') or []:
            if r[2] != 3:
                continue
            home = r[3] == 1
            sh, sa = (sh + 1, sa) if home else (sh, sa + 1)
            per, t = r[0], r[1]
            left = max(0, 1200 - t) if per <= 3 else max(0, 300 - t)
            goals.append({'per': per, 'left': left, 'side': 'home' if home else 'away', 'en': r[8] == 0,
                          'score': [sa, sh], 'who': names.get(str(r[9])) or None})
        out['goals'] = goals
        out['finish'] = self.finish(out)

    def finish(self, x):
        """How a close game ended, from the play-by-play, for the writer (Chris, Jan 1: "make these a little bit more
        original... Utah scored 2 late goals"): hockey's goals in the 3rd and overtime, the last scores of the final 2:00
        elsewhere. Only games within 2 goals, 6 points in basketball or 8 in football, and any that went past regulation."""
        final = lambda a, h: f"{x['an']} {a}, {x['hn']} {h}"
        gap = abs(x['as'] - x['hs'])
        if self.key == 'nhl':
            gs = [g for g in x.get('goals') or [] if g['per'] >= 3]
            if gap > 2 and not any(g['per'] > 3 for g in gs):
                return []
            out = []
            for g in gs:
                m, s = divmod(int(g['left']), 60)
                when = f"with {m}:{s:02d} left in the 3rd" if g['per'] == 3 else 'in overtime'
                who = f" by {g['who']}" if g['who'] else ''
                out.append(f"{self.side_name(x, g['side'])} {'empty-net goal' if g['en'] else 'goal'}{who} {when}: {final(*g['score'])}")
            return out
        late = x.get('late') or []
        reg = 2 if self.key == 'ncaab' else 4
        if gap > (8 if self.key in ('nfl', 'ncaaf') else 6) and not any(r[0] > reg for r in late):
            return []
        return [f"{r[1]} left in {'overtime' if r[0] > reg else 'regulation'}: {r[4]} ({final(r[2], r[3])})" for r in late[-4:] if r[4]]

    def _tags(self, x):
        k = self.key
        sp, tot, ml = x.get('spread'), x.get('total'), x.get('ml')
        if sp and sp['covered'] != 'push':
            m = abs(sp['cover'])
            if m >= BIG_COVER.get(k, 15):
                x['tags'].append('easy')
            if m <= CLOSE:
                x['tags'].append('beat_spread')
        if tot and tot['diff'] != 0:
            if abs(tot['diff']) >= BIG_TOTAL.get(k, 15):
                x['tags'].append('total_big')
            if abs(tot['diff']) <= CLOSE:
                x['tags'].append('beat_total')
        if ml and ml['winner'] == ml['dog'] and ml[ml['dog']] >= 120:
            x['tags'].append('dog')
        hv = x.get('halves')
        if hv:
            t1, t2 = sum(hv[0]), sum(hv[1])
            if t1 and t2 and (t2 >= 1.4 * t1 or t1 >= 1.4 * t2) and abs(t2 - t1) >= (8 if k in ('nfl', 'ncaaf') else 20):
                x['tags'].append('half_flip')
            lead1 = hv[0][0] - hv[0][1]
            final = x['as'] - x['hs']
            if lead1 and final and (lead1 > 0) != (final > 0) and abs(lead1) >= COMEBACK.get(k, 99):
                x['tags'].append('comeback')
        if k == 'nhl':
            p1 = x.get('p1') or [None, None]
            if None not in p1:
                g1, rest = sum(p1), x['as'] + x['hs'] - sum(p1)
                if (g1 >= 4 and rest <= 1) or (g1 == 0 and rest >= 5):
                    x['tags'].append('period_flip')
            goals = x.get('goals') or []
            if any(gl['per'] >= 3 and gl['left'] <= 120 and gl['per'] <= 3 for gl in goals) or any(gl['per'] == 4 for gl in goals):
                x['tags'].append('late')
            if any(gl['en'] for gl in goals):
                x['tags'].append('empty_net')
        if x.get('pre2') and (sp or tot):
            a2, h2 = x['pre2']
            if sp and sp['covered'] != 'push':
                before = (a2 - h2) + sp['away_line']
                if before and (before > 0) != (sp['cover'] > 0):
                    turn = self.turn(x, lambda a, h: (a - h) + sp['away_line'] > 0)
                    if abs(before) >= 3 or (turn and secs(turn[1]) <= 30):   # a cushion gone, or gone at the buzzer
                        x['tags'].append('late_cover_flip')
            if tot and tot['diff'] > 0 and a2 + h2 < tot['line']:
                need = int(tot['line'] - a2 - h2) + 1
                if need >= LATE_NEED.get(k, 7):   # fewer than that was going Over anyway
                    x['tags'].append('late_over')
                    x['late_need'] = need
            if ml and ml.get('winner') and a2 != h2 and ((a2 > h2) != (ml['winner'] == 'away')):
                x['tags'].append('late_winner_flip')

    def turn(self, x, side):
        """The scoring play of the final 2:00 that settled it: the last time side(away, home) changed, or None."""
        was, hit = side(*x['pre2']), None
        for p in x.get('late') or []:
            now = side(p[2], p[3])
            if now != was:
                was, hit = now, p
        return hit

    # ---- Chris's walkthrough (Dec 15): the Results box, then the angles he reads every night
    def results(self):
        """The Matchups / Home Results box, every segment, frozen with the draft."""
        import front
        out = []
        for k in front.result_segments(self.S):
            try:
                rows = front.result_rows(self.S, self.night_games, k, college_ml=True)
            except Exception:   # noqa: BLE001
                rows = []
            if rows:
                out.append({'k': k, 'name': front.seg_name(self.S, k),
                            'rows': [{'label': x.label, 'rec': x.rec(), 'pct': x.pct, 'u': round(x.u, 2), 'n': x.n} for x in rows]})
        return out

    def won(self, sc, side):
        return sc[0] > sc[1] if side == 'away' else sc[1] > sc[0]

    def pairings(self, xs):
        """Favorite + Over, Favorite + Under, Dog + Over, Dog + Under (the game's spread and total; NHL the puck line)."""
        out = {'Favorite + Over': [], 'Favorite + Under': [], 'Dog + Over': [], 'Dog + Under': []}
        for x in xs:
            sp, tot = x.get('spread'), x.get('total')
            if not sp or not tot or sp['covered'] == 'push' or not tot['diff']:
                continue
            fav = sp['fav']
            who = (x['an'] if fav == 'away' else x['hn']) if sp['covered'] == fav else (x['hn'] if fav == 'away' else x['an'])
            key = ('Favorite' if sp['covered'] == fav else 'Dog') + (' + Over' if tot['diff'] > 0 else ' + Under')
            out[key].append(who)
        return {k: v for k, v in out.items() if v}

    def segment_stories(self, xs):
        """Boat races (won every segment), came up short, 2nd-half collapses and surges."""
        k = self.key
        segs = [s['key'] for s in (self.S.segments or self.sp['segments']) if s['key'] not in ('game', '2h')]
        boat, short, collapse, surge, flip1 = [], [], [], [], []
        best_boat = None
        for x in xs:
            res, h2 = x.get('res') or {}, (x.get('halves') or [None, None])[1]
            scs = [(res.get(sk) or {}).get('sc') for sk in segs]
            final = [x['as'], x['hs']]
            for side in ('away', 'home'):
                name = x['an'] if side == 'away' else x['hn']
                if scs and all(scs) and all(self.won(sc, side) for sc in scs) and self.won(final, side) and (h2 is None or self.won(h2, side)):
                    boat.append(name)
                    i = 0 if side == 'away' else 1
                    by = final[i] - final[1 - i]
                    sp = x.get('spread')
                    line = (sp['away_line'] if side == 'away' else -sp['away_line']) if sp else None
                    if not best_boat or by > best_boat['by']:
                        best_boat = {'team': name, 'slug': x[side], 'by': by, 'line': line,
                                     'opponent': x['hn'] if side == 'away' else x['an']}
            h1 = (res.get('1h') or {}).get('sc')
            if h1 and h2:
                for side, i in (('away', 0), ('home', 1)):
                    o = 1 - i
                    name = x['an'] if side == 'away' else x['hn']
                    lead = h1[i] - h1[o]
                    after = h2[i] - h2[o]
                    opp = x['hn'] if side == 'away' else x['an']
                    if lead > 0 and -after >= COLLAPSE.get(k, 99):
                        collapse.append({'team': name, 'opponent': opp, 'where': 'at' if side == 'away' else 'vs', 'led_half_by': lead,
                                         'second_half': f'{h2[i]}-{h2[o]}', 'final': f'{final[i]}-{final[o]}', 'won': self.won(final, side)})
                    if h2[i] >= SURGE_PTS.get(k, 999) or after >= SURGE_BY.get(k, 999):
                        surge.append({'team': name, 'second_half_pts': h2[i], 'outscored_by': after})
                sp = x.get('spread')
                if sp and sp['covered'] != 'push':
                    fav = sp['fav']
                    i = 0 if fav == 'away' else 1
                    need = abs(sp['away_line'])
                    if h1[i] - h1[1 - i] >= need and sp['covered'] != fav:
                        short.append({'team': x['an'] if fav == 'away' else x['hn'], 'opponent': x['hn'] if fav == 'away' else x['an'],
                                      'led_half_by': h1[i] - h1[1 - i], 'line': -need, 'won_by': final[i] - final[1 - i],
                                      'final': f"{final[i]}-{final[1 - i]}"})
            r1 = (res.get(self.first['key']) or {}).get('sc')
            if r1 and r1[0] != r1[1] and final[0] != final[1] and (r1[0] > r1[1]) != (final[0] > final[1]):
                w1 = x['an'] if r1[0] > r1[1] else x['hn']
                flip1.append({'won_first': w1, 'first': f'{max(r1)}-{min(r1)}', 'lost_game': True})
        return {'boat_races': boat, 'best_boat': best_boat, 'came_up_short': short, 'collapses': collapse, 'surges': surge, 'first_segment_winner_lost': flip1}

    def nhl_stories(self, xs):
        import front
        out = {'first_period_scorers': None, 'matinee': None, 'comebacks': [], 'held_on': [], 'road_wins': [], 'shootouts': []}
        scored = teams = 0
        for x in xs:
            r1 = x['res'].get('1p') or {}
            for v in r1.get('tt') or []:
                teams += 1
                scored += v == 'O'
            try:
                st = datetime.fromisoformat(str(x.get('start')).replace('Z', '+00:00')).astimezone(front.ET)
                if st.hour < MATINEE_ET and r1.get('sc'):
                    out['matinee'] = {'game': f"{x['an']} at {x['hn']}", 'start': st.strftime('%-I:%M %p ET'), 'first_period': r1['sc']}
            except (TypeError, ValueError):
                pass
            w = 'away' if x['as'] > x['hs'] else 'home'
            wn = x['an'] if w == 'away' else x['hn']
            if w == 'away':
                out['road_wins'].append({'team': wn, 'ot': any(gl['per'] >= 4 for gl in x.get('goals') or [])})
            deficit = 0
            for gl in x.get('goals') or []:
                a, h = gl['score']
                deficit = max(deficit, (h - a) if w == 'away' else (a - h))
            if deficit >= 2:
                out['comebacks'].append({'team': wn, 'was_down': deficit, 'final': f"{max(x['as'], x['hs'])}-{min(x['as'], x['hs'])}"})
            p1 = x.get('p1') or [None, None]
            if None not in p1 and p1[0] != p1[1] and ((p1[0] > p1[1]) == (w == 'away')):
                out['held_on'].append({'team': wn, 'first_period': f'{max(p1)}-{min(p1)}'})
            goals = x.get('goals') or []
            if goals and abs(x['as'] - x['hs']) == 1 and len(goals) < x['as'] + x['hs']:
                out['shootouts'].append({'team': wn, 'game': f"{x['an']} at {x['hn']}"})
        if teams:
            out['first_period_scorers'] = f'{scored} of {teams} teams scored in the 1st Period'
        return out

    def conferences(self, xs):
        """College: Power vs the rest, then any conference where one side went 75%+ over 3+ games; ranked teams."""
        try:
            import conferences
            power = set(conferences.POWER.get(self.key, []))
            groups = conferences.GROUPS.get(self.key, ('Power', 'Others'))
        except Exception:   # noqa: BLE001
            return {}
        short = lambda c: (c or '').replace(' Conference', '')

        def rec(games, f):
            w = sum(1 for x in games if f(x) is True)
            l = sum(1 for x in games if f(x) is False)
            return f'{w}-{l}' if w + l else None
        out = {'groups': {}, 'glaring': [], 'ranked': []}
        for name, test in ((groups[0], lambda x: bool(set(x['conf']) & power)), (groups[1], lambda x: not set(x['conf']) & power)):
            gs = [x for x in xs if test(x)]
            if gs:
                out['groups'][name] = dict(self.summary(gs), games=len(gs))
        confs = {}
        for x in xs:
            for c in set(filter(None, x['conf'])):
                confs.setdefault(c, []).append(x)
        for c, gs in confs.items():
            if len(gs) < GLARING_N:
                continue
            checks = {('Home teams', 'Road teams', 'straight up'): lambda x: x['hs'] > x['as'],
                      ('Favorites', 'Underdogs', 'ATS'): lambda x: None if not x.get('spread') or x['spread']['covered'] == 'push' else x['spread']['covered'] == x['spread']['fav'],
                      ('The Over', 'The Under', ''): lambda x: None if not x.get('total') or not x['total']['diff'] else x['total']['diff'] > 0}
            for (yes, no, mk), f in checks.items():
                r = rec(gs, f)
                if not r:
                    continue
                w, l = map(int, r.split('-'))
                if w + l >= GLARING_N and max(w, l) / (w + l) >= GLARING:
                    who, a, b = (yes, w, l) if w >= l else (no, l, w)
                    out['glaring'].append({'conference': short(c), 'line': f"{who} {a}-{b}{' ' + mk if mk else ''} ({round(100 * a / (a + b))}%)", 'games': len(gs)})
        for x in xs:
            for i, side in ((0, 'away'), (1, 'home')):
                rk = (x.get('ranks') or [None, None])[i]
                if not rk:
                    continue
                name = x['an'] if side == 'away' else x['hn']
                lost = not self.won([x['as'], x['hs']], side)
                sp = x.get('spread')
                no_cover = sp and sp['covered'] not in ('push', side)
                if lost or no_cover:
                    out['ranked'].append({'team': f'No. {rk} {name}', 'lost': lost, 'failed_to_cover': bool(no_cover),
                                          'final': f"{x['as']}-{x['hs']}", 'game': f"{x['an']} at {x['hn']}"})
        out['glaring'].sort(key=lambda g: (-g['games'], g['conference']))
        out['glaring'] = out['glaring'][:8]
        return out

    def day_of_week(self, xs):
        """Each team that played: its straight-up record on this weekday this season, when it says something
        ("improved to 6-0 on Mondays", "Monday is not their day: 1-5"), and its next game on that weekday."""
        day = Date.fromisoformat(self.night)
        wd = day.weekday()
        word = day.strftime('%A') + 's'
        rows = []
        for x in xs:
            for side in ('away', 'home'):
                slug = x[side]
                if slug not in (self.S.doc.get('teams') or {}):
                    continue
                w = l = 0
                nxt = None
                for d, g in self.S.all_games():
                    if slug not in (g.get('away'), g.get('home')):
                        continue
                    gd = Date.fromisoformat(d)
                    if gd.weekday() != wd:
                        continue
                    if gd <= day and g.get('state') == 'final' and g.get('as') is not None:
                        mine = g['as'] if g['away'] == slug else g['hs']
                        theirs = g['hs'] if g['away'] == slug else g['as']
                        w += mine > theirs
                        l += mine < theirs
                    elif gd > day and not nxt and (gd - day).days <= 14:
                        opp = g['home'] if g['away'] == slug else g['away']
                        nxt = f"{'at' if g['away'] == slug else 'vs'} {self.name(opp)} next {gd.strftime('%A')} ({gd.strftime('%b')} {gd.day})"
                n = w + l
                if n >= DOW_MIN and (w == n or l == n or w / n >= 0.8 or l / n >= 0.8):
                    rows.append({'team': self.name(slug), 'slug': slug, 'record_on': f'{w}-{l} on {word}', 'won_last_night': self.won([x['as'], x['hs']], side),
                                 'next_same_day': nxt})
        rows.sort(key=lambda r: -sum(map(int, r['record_on'].split()[0].split('-'))))
        return rows[:5]

    def streaks(self):
        """Streaks (Chris, Dec 28: "that Bruins Over streak continued again, it's something to note"): the night's longest
        runs still going, the ones that ended, and in football who improved to what. One row a team, longest first; a home
        or road run counts two shorter and a team total one, so a team's overall run leads. Counted through this night only."""
        import streaks as st
        after = (Date.fromisoformat(self.night) + timedelta(days=1)).isoformat()
        seqs = st.sequences(self.sp, st.before(self.S.doc, after))
        order = {m: i for i, m in enumerate(('ats', 'su', 'tot', 'rfi', 'btts', 'tt'))}   # a tie in length: the bigger bet first,
        big = lambda m, k: -1 if (m, k) == ('su', 'game') else order[m]                   # a win or losing streak before all
        segs = {x[0]: x[1] for x in st.segments(self.sp)}
        going, ended, better = [], [], []
        for (t, k, m, v), seq in seqs.items():
            if m not in order or seq[-1][1] != self.night:
                continue
            rank = lambda n: (-(n - (0 if v == 'all' else 2) - (m == 'tt')), big(m, k), k != 'game', t, k, v)
            now, was = st.runs(seq), st.runs(seq[:-1])
            if now and now[-1]['alive'] and now[-1]['n'] >= STREAK_MIN:
                going.append((rank(now[-1]['n']), t, k, m, v, now[-1]['kd'], now[-1]['n'], seq))
            if was and was[-1]['alive'] and was[-1]['n'] >= STREAK_MIN and seq[-1][0] != was[-1]['kd']:
                ended.append((rank(was[-1]['n']), t, k, m, v, was[-1]['kd'], was[-1]['n'], seq))
            if self.sp.get('schedule') == 'week' and v == 'all' and k != '2h' and m in ('su', 'ats') and seq[-1][0] == 'W':
                w, l = (sum(x[0] == c for x in seq) for c in 'WL')
                if w + l >= IMPROVED_MIN and w / (w + l) >= IMPROVED_PCT:
                    better.append(((k != 'game', -w / (w + l), order[m], t), t, k, m, v, 'W', None, seq))
        out, seen = [], set()
        for kind, found, most in (('going', going, STREAK_N), ('ended', ended, ENDED_N), ('improved', better, IMPROVED_N)):
            n = 0
            for _, t, k, m, v, kd, length, seq in sorted(found, key=lambda x: x[0]):
                if t in seen or n >= most:
                    continue
                seen.add(t)
                n += 1
                seg = '' if k == 'game' else segs[k]
                out.append({'kind': kind, 'team': self.name(t), 'slug': t, 'n': length, 'good': kd in ('W', 'O', 'Y'), 'market': m,
                            **streak_words(self.key, self.name(t), kind, seg, m, v, kd, length, [x[0] for x in seq])})
        return out

    def prior_day(self):
        """The sport's game day before this one, to compare ("the Over went 8-3 after 4-2 on Sunday")."""
        days = sorted(d for d in (self.S.doc.get('games') or {}) if d < self.night)
        for d in reversed(days[-7:]):
            prev = [g for g in self.S.games(d) if g.get('state') == 'final' and ((g.get('fo') or {}).get('game'))]
            if prev:
                n = Night.__new__(Night)
                n.key, n.night, n.sp, n.S, n.first, n.pbp, n.nhl = self.key, d, self.sp, self.S, self.first, {}, {}
                n.night_games, n.games = prev, prev
                xs = [n.game(g) for g in prev]
                return dict(n.summary(xs), day=Date.fromisoformat(d).strftime('%A'))
        return None

    def named_night(self):
        d = Date.fromisoformat(self.night)
        return NAMED_NIGHTS.get((self.key, d.weekday())) if d.month in NAMED_MONTHS else None

    # the code-written lines for the boxes (each row: text, the teams for logos, the result pill)
    def side_name(self, x, side):
        return x['an'] if side == 'away' else x['hn']

    def other(self, side):
        return 'home' if side == 'away' else 'away'

    def line_of(self, x, side):
        al = x['spread']['away_line']
        return signed(al if side == 'away' else -al)

    def rows(self, xs):
        k = self.key
        word = 'goals' if k == 'nhl' else 'runs' if k in ('mlb', 'ncaabase') else 'points'
        out = {'easy': [], 'beats': [], 'dogs': [], 'totals': [], 'swings': [], 'late': []}
        for x in sorted([x for x in xs if 'easy' in x['tags']], key=lambda x: -abs(x['spread']['cover']))[:BOX_N]:
            s = x['spread']['covered']
            won_by = (x['as'] - x['hs']) if s == 'away' else (x['hs'] - x['as'])
            res = f'won by {won_by}' if won_by > 0 else f'lost by {-won_by}' if won_by < 0 else 'tied'
            out['easy'].append(self.row(x, f"{self.side_name(x, s)} {self.line_of(x, s)} {res}", ('win', f"Covered by {fmt(abs(x['spread']['cover']))}"), s))
        out['beats'] = self.bad_beats(xs, word)[:4]
        for x in sorted([x for x in xs if 'dog' in x['tags']], key=lambda x: -x['ml'][x['ml']['dog']])[:BOX_N]:
            s = x['ml']['dog']
            sc = f"{max(x['as'], x['hs'])}-{min(x['as'], x['hs'])}"
            out['dogs'].append(self.row(x, f"{self.side_name(x, s)} {price(x['ml'][s])} won {sc}", ('win', 'Dog won'), s))
        for x in sorted([x for x in xs if 'total_big' in x['tags']], key=lambda x: -abs(x['total']['diff']))[:2]:
            d = x['total']['diff']
            out['totals'].append(self.row(x, f"{x['total']['pts']} {word} on a total of {fmt(x['total']['line'])}",
                                          ('over' if d > 0 else 'under', f"{'Over' if d > 0 else 'Under'} by {fmt(abs(d))}"), None))
        for x in xs:
            if 'half_flip' in x['tags']:
                (a1, h1), (a2, h2) = x['halves']
                out['swings'].append(self.row(x, f"{a1 + h1} {word} in the 1st half, {a2 + h2} in the 2nd", ('over' if a2 + h2 > a1 + h1 else 'under', '2nd half ' + ('up' if a2 + h2 > a1 + h1 else 'down')), None))
            if 'comeback' in x['tags']:
                (a1, h1) = x['halves'][0]
                w = 'away' if x['as'] > x['hs'] else 'home'
                down = abs(a1 - h1)
                out['swings'].append(self.row(x, f"{self.side_name(x, w)} were down {down} at the half and won", ('win', 'Comeback'), w))
            if 'period_flip' in x['tags']:
                g1 = sum(x['p1'])
                rest = x['as'] + x['hs'] - g1
                out['swings'].append(self.row(x, f"{g1} goals in the 1st period, {rest} the rest of the way", ('over' if g1 >= 4 else 'under', f'1st period {g1}'), None))
        out['swings'] = out['swings'][:4]
        used = {(r['away'], r['home']) for r in out['beats']}   # a game is told once (Chris, Jan 2: "no repeat stuff")
        for x in xs:
            hit = None if (x['away'], x['home']) in used else self.late_win(x, len(out['late']))
            if not hit:
                continue
            dog = next((r for r in out['dogs'] if (r['away'], r['home']) == (x['away'], x['home'])), None)
            if dog:   # the upset's own row says how it ended
                dog['text'] += f". {hit[0]}"
            else:
                out['late'].append(self.row(x, hit[0], ('win', hit[1]), hit[2]))
        out['late'] = out['late'][:4]
        return out

    def late_win(self, x, n=0):
        """(text, pill, side) for a game won at the end: an overtime winner, a tying or winning goal in the final 2:00, a
        team behind with 2:00 left that won. A goal or basket that changed nothing isn't drama."""
        if self.key == 'nhl':
            goals, tied, hit = x.get('goals') or [], None, None
            for gl in goals:
                a, h = gl['score']
                up = (a - h) if gl['side'] == 'away' else (h - a)
                who = gl['who'] or self.side_name(x, gl['side'])
                clock = f"{int(gl['left']) // 60}:{int(gl['left']) % 60:02d}"
                if gl['per'] == 3 and gl['left'] <= 120 and up == 0:
                    tied = f'{who} tied it with {clock} left'
                elif gl['per'] == 3 and gl['left'] <= 120 and up == 1:
                    hit = (f'{who} won it with {clock} left', 'Late winner', gl['side'])
                elif gl['per'] == 4:
                    hit = ((f'{tied}, then ' if tied else '') + f'{who} won it in overtime', 'OT winner', gl['side'])
            if not hit and tied:
                w = 'away' if x['as'] > x['hs'] else 'home'
                hit = (f'{tied}, and {self.side_name(x, w)} won the shootout', 'Shootout', w)
            return hit
        if 'late_winner_flip' not in x['tags']:
            return None
        a, h = x['pre2']
        w = x['ml']['winner']
        p = self.turn(x, lambda s, o: (s > o) if w == 'away' else (o > s))
        said = p and play_words(p[4])
        name, down, sc = self.side_name(x, w), abs(a - h), f"{max(x['as'], x['hs'])}-{min(x['as'], x['hs'])}"
        text = (f'{name} trailed by {down} with 2:00 left and won {sc}', f'Down {down} in the last two minutes, {name} came back to win {sc}',
                f'{name} won {sc} after trailing by {down} late', f'{name} erased a {down}-point deficit at the end to win {sc}')[n % 4]
        lead = ('{s} put them ahead', '{s} was the go-ahead score', '{s} gave them the lead for good', 'The winner: {s}')[n % 4]
        return text + (f'. {lead.format(s=said)}' if said else ''), 'Late comeback', w

    def lost_late(self, x, miss, n=0):
        """A cover lost in the final 2:00, with the math: where they stood, where it ended, and what did it."""
        i = 0 if miss == 'away' else 1
        then, now = x['pre2'][i] - x['pre2'][1 - i], [x['as'], x['hs']][i] - [x['as'], x['hs']][1 - i]
        stood = f'up {then}' if then > 0 else f'down {-then}' if then < 0 else 'tied'
        ended = f'won by {now}' if now > 0 else f'lost by {-now}' if now < 0 else 'tied'
        run = [x['as'], x['hs']][1 - i] - x['pre2'][1 - i]
        al = x['spread']['away_line']
        p = self.turn(x, lambda a, h: (a - h) + al > 0)
        said = p and play_words(p[4])
        why = ''
        if self.key not in ('nfl', 'ncaaf') and run >= 6 and [x['as'], x['hs']][i] == x['pre2'][i]:
            why = f". {'' if self.key in sports.COLLEGE else 'The '}{self.side_name(x, self.other(miss))} scored the last {run} points"
        elif said:
            clock = f'{int(secs(p[1])) // 60}:{int(secs(p[1])) % 60:02d}'
            why = '. ' + ('{s} did it', 'Gone on {s} with {c} left', 'The one that hurt: {s} with {c} left', '{s} with {c} left was the difference')[n % 4].format(s=said, c=clock)
        return f'{self.side_name(x, miss)} {self.line_of(x, miss)}: {stood} with 2:00 left, {ended}{why}'

    def bad_beats(self, xs, word):
        """Only the real ones (Chris, Dec 17): a lead blown late, a cover lost in the final 2:00, a total that
        exploded (or died) after a pace that said the other way. A half-point miss on its own is not a bad beat."""
        k, out = self.key, []
        say = {'ncaab': 1, 'nfl': 2, 'ncaaf': 3}.get(k, 0)
        for x in sorted(xs, key=lambda x: ('late_cover_flip' not in x['tags'], -x.get('late_need', 0))):
            sp, tot, hv = x.get('spread'), x.get('total'), x.get('halves')
            final = [x['as'], x['hs']]
            if k == 'nhl':
                goals = x.get('goals') or []
                w = 'away' if final[0] > final[1] else 'home'
                lead = 0
                for gl in goals:
                    a, h = gl['score']
                    lead = max(lead, (h - a) if w == 'away' else (a - h))
                if lead >= 2:   # the loser led by 2+ and lost
                    l = self.other(w)
                    out.append(self.row(x, f"{self.side_name(x, l)} led by {lead} and lost {min(final)}-{max(final)}", ('loss', 'Blew the lead'), l))
                if tot and goals:
                    after2 = sum(1 for gl in goals if gl['per'] <= 2)
                    third = x['as'] + x['hs'] - after2
                    if tot['diff'] > 0 and after2 + 2 <= tot['line']:
                        out.append(self.row(x, f"The Under {fmt(tot['line'])} was cashing with {after2} goal{'s' if after2 != 1 else ''} through two periods, then {third} in the 3rd sent it Over",
                                            ('over', 'Under busted'), None))
                for gl in goals:   # a goal in the final 2:00 that flipped the puck line or the total
                    if gl['per'] == 3 and gl['left'] <= 120:
                        d = self.decided(x, gl)
                        if d:
                            out.append(self.row(x, f"{self.side_name(x, gl['side'])} {'empty-net goal' if gl['en'] else 'goal'} with {int(gl['left']) // 60}:{int(gl['left']) % 60:02d} left{d}",
                                                ('loss', 'Late flip'), None))
                continue
            if sp and sp['covered'] != 'push':
                miss = self.other(sp['covered'])
                if 'late_cover_flip' in x['tags']:
                    out.append(self.row(x, self.lost_late(x, miss, len(out)), ('loss', f"Missed by {fmt(abs(sp['cover']))}"), miss))
                elif hv:
                    i = 0 if miss == 'away' else 1
                    half = hv[0][i] - hv[0][1 - i]
                    line = sp['away_line'] if miss == 'away' else -sp['away_line']
                    cushion = half + line   # how far past the number they were at the half
                    if half > 0 and cushion >= {'nba': 8, 'wnba': 7, 'ncaab': 8, 'nfl': 7, 'ncaaf': 10}.get(k, 99):
                        opp = self.side_name(x, self.other(miss))
                        out.append(self.row(x, f"{self.side_name(x, miss)} {self.line_of(x, miss)} led {opp} by {half} at the half and didn't cover",
                                            ('loss', f"Missed by {fmt(abs(sp['cover']))}"), miss))
            if tot and tot['diff']:
                t1 = sum(hv[0]) if hv else tot['line'] / 2
                if tot['diff'] > 0 and t1 <= 0.42 * tot['line']:
                    out.append(self.row(x, f"The Under {fmt(tot['line'])} looked safe at the half ({t1} {word}), then {tot['pts'] - t1} in the 2nd half sent it Over",
                                        ('over', 'Under busted'), None))
                elif tot['diff'] < 0 and t1 >= 0.58 * tot['line']:
                    out.append(self.row(x, f"{t1} {word} at the half, {tot['pts']} at the end: the Over {fmt(tot['line'])} stalled",
                                        ('under', 'Over stalled'), None))
                elif 'late_over' in x['tags']:
                    pts = sum(x['pre2'])
                    out.append(self.row(x, LATE_SAY[say % len(LATE_SAY)].format(line=fmt(tot['line']), room=fmt(tot['line'] - pts), need=x['late_need'], pts=pts,
                                                                                got=tot['pts'] - pts, end=tot['pts']), ('over', f"Over by {fmt(tot['diff'])}"), None))
                    say += 1
        one = {}   # a game with two bad beats is one row
        for r in out:
            k2 = (r['away'], r['home'])
            if k2 in one:
                one[k2]['text'] += '. ' + r['text']
            else:
                one[k2] = r
        return list(one.values())

    def decided(self, x, gl):
        """What a late NHL goal did to the puck line or the total."""
        sp, tot = x.get('spread'), x.get('total')
        a, h = gl['score']
        pa, ph = (a - 1, h) if gl['side'] == 'away' else (a, h - 1)
        bits = []
        if tot and (pa + ph) < tot['line'] < (a + h):
            bits.append(f"the Over {fmt(tot['line'])} cashed")
        if sp:
            before, after = (pa - ph) + sp['away_line'], (a - h) + sp['away_line']
            if (before > 0) != (after > 0) and before and after:
                bits.append('it flipped the puck line')
        return (': ' + ' and '.join(bits)) if bits else ''

    def row(self, x, text, pill, side):
        return {'away': x['away'], 'home': x['home'], 'matchup': f"{x['an']} {'vs' if x.get('neutral') else 'at'} {x['hn']}", 'text': text,
                'pill': list(pill), 'side': side, 'note': x.get('note')}

    def summary(self, xs):
        def rec(f):
            w = sum(1 for x in xs if f(x) is True)
            l = sum(1 for x in xs if f(x) is False)
            return f'{w}-{l}' if w + l else None
        return {'games': len(xs),
                'favorites_ats': rec(lambda x: None if not x.get('spread') or x['spread']['covered'] == 'push' else x['spread']['covered'] == x['spread']['fav']),
                'overs': rec(lambda x: None if not x.get('total') or not x['total']['diff'] else x['total']['diff'] > 0),
                'dogs_straight_up': rec(lambda x: None if not x.get('ml') or not x['ml']['winner'] else x['ml']['winner'] == x['ml']['dog']),
                'first_segment': self.first['label'],
                'say_it': [v for v in (framed('Favorites (' + {'nhl': 'Puck Line', 'mlb': 'Run Line', 'ncaabase': 'Run Line'}.get(self.key, 'ATS') + ')', rec(lambda x: None if not x.get('spread') or x['spread']['covered'] == 'push' else x['spread']['covered'] == x['spread']['fav']) or ''),
                                       framed('Over/Under', rec(lambda x: None if not x.get('total') or not x['total']['diff'] else x['total']['diff'] > 0) or ''),
                                       framed('Favorites (ML)', rec(lambda x: None if not x.get('ml') or not x['ml']['winner'] else x['ml']['winner'] != x['ml']['dog']) or '')) if v]}

    def leaders(self, xs):
        best = {}
        for x in xs:
            for l in x.get('leaders') or []:
                try:
                    v = float(str(l['value']).split()[0].replace(',', ''))
                except (ValueError, IndexError):
                    continue
                cur = best.get(l['stat'])
                if not cur or v > cur['v']:
                    best[l['stat']] = {'v': v, 'name': l['name'], 'team': self.side_name(x, l['side']), 'value': l['value'],
                                       'stat': l['stat'], 'matchup': f"{x['an']} at {x['hn']}"}
        return list(best.values())

    def board(self, results):
        """Every segment's results, told from the winning side with % (Chris, Dec 17), and the market that made
        the most units."""
        out, best = [], None
        for r in results:
            rows = [framed(x['label'], x['rec']) for x in r['rows'] if not x['label'].startswith('Home')]
            out.append({'segment': r['name'], 'records': [x for x in rows if x]})
            for x in r['rows']:
                if x['u'] > 0 and (best is None or x['u'] > best['u']):
                    best = {'segment': r['name'], 'market': x['label'], 'record': x['rec'], 'u': x['u']}
        if best:
            said = framed(best['market'], best['record']) or f"{best['market']} {best['record']}"
            best = {'what': f"{best['segment']}: {said}, +{best['u']:.2f} units, the most profitable market of the night"}
        return out, best

    def links(self, xs):
        """Each team (and college conference) named on the page -> its page, so the write-up links them (Chris, Dec 17)."""
        out = {}
        for x in xs:
            for side in ('away', 'home'):
                h = self.S.team_href(x[side], '/')
                if h:
                    out.setdefault(self.name(x[side]), h)
            if self.key in sports.COLLEGE:
                try:
                    import conferences
                    for c in filter(None, x.get('conf') or []):
                        slug = conferences.conf_slug(c)
                        if os.path.isdir(os.path.join(ROOT, self.sp['slug'], 'conferences', slug)):
                            out.setdefault(c.replace(' Conference', ''), f"/{self.sp['slug']}/conferences/{slug}/")
                except Exception:   # noqa: BLE001
                    pass
        return out

    def facts(self):
        xs = [self.game(g) for g in self.games]
        if not xs:
            return None
        res = self.results()
        board, best = self.board(res)
        extra = {'results': res, 'board': board, 'best_market': best, 'links': self.links(xs),
                 'pairings': self.pairings(xs), 'day_of_week': self.day_of_week(xs),
                 'streaks': self.streaks(), 'prior_day': self.prior_day(), 'named_night': self.named_night()}
        if self.key == 'nhl':
            extra['nhl'] = self.nhl_stories(xs)
        elif self.key not in ('mlb', 'ncaabase'):
            extra['segments'] = self.segment_stories(xs)
        if self.key in sports.COLLEGE:
            extra['conferences'] = self.conferences(xs)
        return {'sport': self.key, 'label': sports.seo_name(self.sp), 'summary': self.summary(xs), 'boxes': self.rows(xs),
                'leaders': self.leaders(xs), **extra,
                'games': [{k: v for k, v in x.items() if k in ('an', 'hn', 'as', 'hs', 'note', 'tags', 'spread', 'total', 'ml', 'first', 'halves', 'p1', 'neutral', 'finish')
                           and v not in (None, [])}
                          for x in sorted([x for x in xs if x['tags'] or x.get('note') or x.get('finish')],
                                          key=lambda x: -(2 * bool(x.get('note')) + bool(x.get('finish'))))][:14]}


def night_facts(night):
    out = {}
    for sp in sports.SPORTS:
        if not sp.get('launched'):
            continue
        try:
            f = Night(sp['key'], night).facts()
        except Exception as e:   # noqa: BLE001 - one sport never stops the rest
            print(f'run it back: {sp["key"]}: {e}', file=sys.stderr)
            f = None
        if f:
            out[sp['key']] = f
    return out


STALE_H = 6   # a game still "not started" this long after its start time is a dead feed, not a late game


def all_final(night, now_utc=None):
    """Every game of the night with a line is final (nothing still on or postponed-pending). A game the feed never
    started (Dec 30: Akron at UMass sat at 'pre' all night and held the whole report) stops counting after STALE_H hours."""
    import front
    now = now_utc or datetime.now(timezone.utc)

    def dead(g):
        try:
            start = datetime.fromisoformat(g['start'].replace('Z', '+00:00'))
        except (KeyError, AttributeError, ValueError):
            return False
        return g.get('state') == 'pre' and now - start > timedelta(hours=STALE_H)
    for sp in sports.SPORTS:
        if not sp.get('launched'):
            continue
        for g in front.Sport(sp).games(night):
            if ((g.get('fo') or {}).get('game') or g.get('odds')) and g.get('state') in ('pre', 'in') and not dead(g):
                return False
    return True


def hot(now_utc=None):
    """The top Hot right now card (scripts/hot_hand.py) for the closing block, from the sports you can bet today."""
    import hot_hand
    import picks_v2
    try:
        log = json.load(open(picks_v2.log_path(), encoding='utf-8'))
    except (OSError, ValueError):
        return None
    can = hot_hand.playable([s['key'] for s in sports.LAUNCHED], now_utc)
    hs = [h for h in (hot_hand.best(log, k, now_utc) for k in (s['key'] for s in sports.LAUNCHED) if k in can) if h]
    hs.sort(key=lambda h: (h['window'], -h['u']))
    if not hs:
        return None
    h = dict(hs[0])
    h['angle'] = list(h['angle'])
    return h


# ------------------------------------------------------------------ the writer
SYSTEM = """You are the Run To Your Bets Betting Staff writing "Run It Back": last night's games for sports bettors, in
Chris's voice. The page opens with "Missed yesterday's action? Let's run it back." and each sport opens with its
Results box (records by segment), which the page draws.

Write ONLY from the facts in <facts>. Never add a score, line, price, stat, player or event that isn't there.
Plain hyphens only, never en or em dashes. Never say "tonight". Never mention our picks' record. Team names as given.

How we write it:
{guide}

Answer with JSON only:
{{"headline": "the night in under 80 characters, the best story first",
  "card": "the headline's best story in 36 characters or fewer, a full thought, no score or price: Commanders Stun the Vikings",
  "dek": "one sentence, under 160 characters",
  "sports": {{"<sport key>": ["paragraph", "paragraph"], ...}}}}
One entry per sport in the facts, in their order: up to 4 short paragraphs each (2 to 4 sentences per paragraph), in
the guide's order: the overview, the conference (college only), the standout team, totals; a one-game or light night gets
one or two. Use **bold** for the key numbers and the teams the story is about (2 to 4 per paragraph). Every record from
the side that won it, with its % in parentheses, as the facts' say_it, board and line fields write it."""


def write(facts, night, fix=None):
    """fix: the checks a first try failed, so the second one can correct them."""
    import anthropic
    import hyphens
    guide = ''
    g = os.path.join(ROOT, 'content', 'run_it_back_writing_guide.md')
    if os.path.exists(g):
        guide = open(g, encoding='utf-8').read()
    packet = {'night': Date.fromisoformat(night).strftime('%A, %B %-d'),
              'sports': {k: {x: v[x] for x in v if x not in ('sport',)} for k, v in facts.items()}}
    client = anthropic.Anthropic()
    resp = client.beta.messages.create(
        model=MODEL, max_tokens=16000, betas=['server-side-fallback-2026-07-01'], fallbacks='default',
        output_config={'effort': 'medium'}, system=SYSTEM.format(guide=guide),
        messages=[{'role': 'user', 'content': 'Write Run It Back for this night.\n\n<facts>\n' + json.dumps(packet, indent=1, ensure_ascii=False) + '\n</facts>'
                   + (('\n\nA first try was held for: ' + '; '.join(fix) + '. Write it again without that. Use only numbers in the facts.') if fix else '')}])
    if resp.stop_reason == 'refusal':
        raise RuntimeError('the model declined')
    text = ''.join(b.text for b in resp.content if b.type == 'text').strip()
    m = re.search(r'\{.*\}', text, re.S)
    if not m:
        raise RuntimeError('no JSON in the answer')
    out = json.loads(m.group(0))
    clean = lambda x: hyphens.plain(str(x or '')).strip()
    lines = {k: [clean(s) for s in (out.get('sports') or {}).get(k) or []][:4] for k in facts}
    return clean(out.get('headline')), clean(out.get('dek')), lines, resp.model, clean(out.get('card'))


def draft(night=None, now_utc=None, force=False):
    """Make (or redo the words of) the night's draft. Returns the doc, or None when nothing was done."""
    now = et_now(now_utc)
    night = night or (now.date() - timedelta(days=1)).isoformat()
    cur = read(night)
    if cur and cur.get('status') == 'draft' and cur.get('held') and not force and not checks(cur):
        # held earlier, passes now (the text or the check was fixed): it goes live, no approval needed
        cur.pop('held')
        cur['status'] = 'live'
        cur['published'] = datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%MZ')
        save(cur)
        return cur
    if cur and cur.get('status') not in ('redraft',) and not force:
        return None
    if not force and ((now.hour, now.minute) < DRAFT_AT or not all_final(night, now_utc)):
        return None
    facts = cur['facts'] if cur and cur.get('facts') else night_facts(night)
    if not facts:
        return None
    if not os.environ.get('ANTHROPIC_API_KEY'):
        print('ANTHROPIC_API_KEY not set; no Run It Back draft')
        return None
    stamp = datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%MZ')

    def made(headline, dek, lines, model, card=''):
        return {'night': night, 'status': 'draft', 'headline': headline, 'dek': dek,
                **({'card': card} if 0 < len(card) <= 40 else {}),   # too long: the card cuts the headline to its first thought
                'sports': {k: {'on': ((cur or {}).get('sports') or {}).get(k, {}).get('on', True), 'lines': lines.get(k) or []} for k in facts},
                'facts': facts, 'hot': (cur or {}).get('hot') or hot(now_utc), 'made': (cur or {}).get('made') or stamp,
                'drafted': {'model': model, 'at': stamp}, 'published': None}

    doc = made(*write(facts, night))
    problems, nags = checks(doc), repeats(doc)
    if problems or nags:   # one more try, told what was wrong, before it waits on Chris
        print('Run It Back held on the first try:', '; '.join(problems + nags))
        try:
            again = made(*write(facts, night, problems + nags))
            left = checks(again)
            if len(left) < len(problems) or (not left and (problems or len(repeats(again)) < len(nags))):
                doc, problems = again, left
        except Exception as e:   # keep the first draft
            print('Run It Back second try failed:', e)
    if problems:   # stays a draft for Chris; he gets a Telegram ping
        doc['held'] = problems
        save(doc)
        try:
            import alert
            alert.send('Run It Back for ' + night_word(night) + ' is held as a draft (approve it in admin): ' + '; '.join(problems))
        except Exception as e:   # a failed ping never stops the refresh
            print('Run It Back ping failed:', e)
    else:   # Chris, Dec 16: goes live on its own once it passes the checks
        doc['status'] = 'live'
        doc['published'] = stamp
        save(doc)
    return doc


REPEATS = [(r'final (?:2:00|two minutes)|last (?:2:00|two minutes)|2:00 left', 2, 'the last two minutes'), (r'(?:bad|tough) beat', 1, '"bad beat" or "tough beat"'),
           (r'most profitable', 1, '"most profitable"'), (r'got there', 1, '"got there"'), (r'cashed', 2, '"cashed"')]


def repeats(doc):
    """Phrases the write-up leans on too often, all sports together (Chris, Jan 2). Asks for one more try; never holds the page."""
    body = ' '.join(x for s in (doc.get('sports') or {}).values() for x in s.get('lines') or [])
    out = []
    for rx, most, what in REPEATS:
        n = len(re.findall(rx, body, re.I))
        if n > most:
            out.append(f'{what} comes up {n} times: say it at most {most}, in different words')
    return out


def checks(doc):
    """The automatic checks before Run It Back goes live on its own. Returns the problems, or [] when it passes."""
    out = []
    h, k = doc.get('headline') or '', doc.get('dek') or ''
    if not 10 <= len(h) <= 90:
        out.append(f'headline length {len(h)}')
    if not 20 <= len(k) <= 180:
        out.append(f'dek length {len(k)}')
    facts = json.dumps(doc.get('facts') or {}, ensure_ascii=False)
    have = set(re.findall(r'\d+(?:\.\d+)?', facts))
    for f in (doc.get('facts') or {}).values():   # a half's points are both teams' scores added up (Dec 22: a right 129 was held)
        for g in f.get('games') or []:
            have |= {str(sum(h)) for h in g.get('halves') or [] if h and None not in h}
    text = [h, k]
    for key in (doc.get('facts') or {}):
        lines = ((doc.get('sports') or {}).get(key) or {}).get('lines') or []
        if not lines:
            out.append(f'{key}: no write-up')
        for x in lines:
            if len(x) > 900:
                out.append(f'{key}: a paragraph runs {len(x)} characters')
        text += lines
    body = ' '.join(text)
    if re.search('[\u2013\u2014]', body):
        out.append('a long dash in the text')
    nums = set(re.findall(r'\d+(?:\.\d+)?', body)) - have - {str(i) for i in range(0, 11)}
    if nums:
        out.append('numbers not in the facts: ' + ', '.join(sorted(nums)[:8]))
    return out


# ------------------------------------------------------------------ the pages
def live_nights():
    out = []
    for p in sorted(glob.glob(os.path.join(DIR, '*.json')), reverse=True):
        try:
            d = json.load(open(p, encoding='utf-8'))
        except (OSError, ValueError):
            continue
        if d.get('status') == 'live' and d.get('headline'):
            out.append(d)
    return out


def latest_live(night):
    d = read(night)
    return d if d and d.get('status') == 'live' and d.get('headline') else None


def night_word(night):
    return Date.fromisoformat(night).strftime('%A, %B %-d')


BOX_TITLES = [('beats', 'Bad beats'), ('dogs', 'Dogs that barked'), ('late', 'Late drama')]   # Chris, Dec 15: not everything is a card
STAT_WORD = {'points': 'points', 'passingYards': 'passing yards', 'rushingYards': 'rushing yards', 'receivingYards': 'receiving yards'}


def results_html(f, uid):
    """The Results box (Home's / Matchups'), one per segment behind pills, frozen with the draft."""
    import front
    segs = f.get('results') or []
    if not segs:
        return ''
    pills = ''.join(f'<button type="button" class="seg-btn" data-rbs="{uid}-{i}" aria-pressed="{"true" if i == 0 else "false"}" '
                    f'onclick="var b=this,p=b.parentNode,w=p.parentNode;p.querySelectorAll(\'[data-rbs]\').forEach(function(x){{x.setAttribute(\'aria-pressed\',x===b)}});'
                    f'w.querySelectorAll(\'[data-rbp]\').forEach(function(x){{x.hidden=x.getAttribute(\'data-rbp\')!==b.getAttribute(\'data-rbs\')}})">{esc(r["name"])}</button>'
                    for i, r in enumerate(segs))
    boxes = ''
    for i, r in enumerate(segs):
        rows = ''.join(
            f'<div class="ds-row"><span class="ds-label">{esc(x["label"])}</span><span class="ds-right">'
            f'<span class="ds-record ds-col-rec mono">{esc(x["rec"])}</span>'
            f'<span class="ds-col-pct mono">{"-" if x["pct"] is None else str(round(x["pct"] * 100)) + "%"}</span>'
            f'<span class="ds-col-units">{front.units_pill(x["u"], x["n"])}</span></span></div>' for x in r['rows'])
        boxes += (f'<div data-rbp="{uid}-{i}"{"" if i == 0 else " hidden"}><div class="daily-summary gm-results">'
                  '<div class="ds-row ds-head"><span></span><span class="ds-right"><span class="ds-col-rec">Record</span>'
                  f'<span class="ds-col-pct">Win %</span><span class="ds-col-units">Units</span></span></div>{rows}</div></div>')
    return f'<div class="rb-res"><div class="seg-toggle rb-segs" role="group" aria-label="Segment">{pills}</div>{boxes}</div>'


def link_names(lines, links):
    """The teams and conferences the story is about (bold in the write-up) link to their pages, the first bold mention
    only (Chris, Dec 17: fewer teams named, and those linked). Longest names first, never inside a link already there."""
    done, out = set(), []
    names = sorted(links, key=len, reverse=True)
    for x in lines:
        for n in names:
            if n in done:
                continue
            m = re.search(r'(?<=\*\*)' + re.escape(n) + r'(?=\*\*)', x)   # Chris, Dec 17: only the story's teams (bold) link
            if not m:
                continue
            pre = x[:m.start()]
            if pre.count('[') > pre.count(']'):
                continue
            x = x[:m.start()] + f'[{n}]({links[n]})' + x[m.end():]
            done.add(n)
        out.append(x)
    return out


def quick_hits(f, S, sp, root):
    """Quick hits (Chris, Dec 17, option C on the canvas): up to three linked one-liners in place of the old lists:
    the night's most common pairing, the most dominant team that won every segment, one Day of Week spot."""
    hits = []
    pairs = f.get('pairings') or {}
    n = sum(len(v) for v in pairs.values())
    ranked = sorted(pairs.items(), key=lambda kv: -len(kv[1]))
    lead_ok = ranked and (n < 3 or (len(ranked[0][1]) >= 2 and (len(ranked) == 1 or len(ranked[0][1]) > len(ranked[1][1]))))
    if pairs and n and lead_ok:   # a clear most common pairing only (no tie, 2+ games)
        k, names = ranked[0]
        tone = 'over' if k.endswith('Over') else 'under'
        txt = (f"<b>{esc(k)}</b> was the night's combo: {len(names)} of {n} games ({round(100 * len(names) / n)}%)" if n >= 3
               else f"<b>{esc(k)}</b>: {esc(', '.join(names))}")
        link = (f'{root}{sp["slug"]}/stats/combos/', 'Combos') if sp['key'] != 'mlb' else None
        hits.append((f'<span class="rb-dot rb-{tone}" aria-hidden="true"></span>', txt, link))
    seg = f.get('segments') or {}
    bb = seg.get('best_boat')
    if bb:
        more = len(seg.get('boat_races') or []) - 1
        # Chris, Dec 19: name the segments, not a margin ("by 27" read like a mystery)
        tags = [x['tag'] if x['key'] != 'game' else 'Game' for x in (S.segments or sp['segments']) if x['key'] != '2h']
        if 'Game' not in tags:
            tags.append('Game')
        hits.append((S.badge(bb['slug'], 22, root),
                     f"<b>{esc(bb['team'])}</b> won every segment ({esc(', '.join(tags))}) vs {esc(bb['opponent'])}",
                     (f'{root}{sp["slug"]}/stats/combos/', f'+{more} more') if more > 0 else None))
    # Day of Week (Chris, Dec 19): the best team that won last night, "Raptors improved to 5-1 on Fridays"
    def dow_rate(r):
        w, l = (int(v) for v in r['record_on'].split()[0].split('-'))
        return (w / (w + l), w + l)
    wins = [r for r in (f.get('day_of_week') or []) if r.get('won_last_night') and dow_rate(r)[0] >= 0.5]
    dow = max(wins, key=dow_rate) if wins else None
    if dow:
        nxt = re.sub(r'^(at|vs) (.+) next (\w+) \((\w+ \d+)\)$', r'next \3: \1 \2 (\4)', dow['next_same_day']) if dow.get('next_same_day') else ''
        hits.append((S.badge(dow['slug'], 22, root) if dow.get('slug') else '',
                     f"<b>{esc(dow['team'])}</b> improved to {esc(dow['record_on'])}" + (f", {esc(nxt)}" if nxt else ''),
                     (f'{root}{sp["slug"]}/stats/day-of-week/', 'Day of Week')))
    if not hits:
        return ''
    lis = ''.join(f'<li class="rb-hit">{ic}<span class="rb-hit-t">{t}</span>'
                  + (f'<a class="rb-hit-a" href="{h}">{esc(w)} &rarr;</a>' if link else '') + '</li>'
                  for ic, t, link in hits for h, w in [link or ('', '')])
    return f'<div class="rb-hits"><h3 class="rb-bh">Quick hits</h3><ul class="rb-hit-l">{lis}</ul></div>'


def streaks_box(f, S, root):
    """Streaks (Chris, Dec 28), the first box under the write-up: still going (green a run of wins, covers or Overs, red or
    blue the other way), ended, and football's season records."""
    lis = ''
    for r in f.get('streaks') or []:
        cls = ('gone' if r['kind'] == 'ended' else ('over' if r['good'] else 'under') if r['market'] in ('tot', 'tt', 'btts', 'rfi')
               else 'win' if r['good'] else 'loss')
        lis += (f'<li class="rb-row"><span class="rb-logos">{S.badge(r["slug"], 22, root)}</span><span class="rb-t"><b>{esc(r["text"])}</b>'
                f'<span class="rb-mu">{esc(r["sub"])}</span></span><span class="rb-pill rb-{cls}">{esc(r["pill"])}</span></li>')
    return f'<div class="rb-box"><h3 class="rb-bh">Streaks</h3><ul class="rb-rows">{lis}</ul></div>' if lis else ''


def chips_line(label, names):
    return f'<p class="rb-chips"><span class="rb-ck">{esc(label)}</span> {", ".join(esc(n) for n in names)}</p>' if names else ''


def sport_section(doc, key, root):
    import front
    import icons
    import daily
    f = doc['facts'].get(key)
    sec = (doc.get('sports') or {}).get(key) or {}
    if not f or not sec.get('on', True):
        return ''
    S = front.Sport(sports.BY_KEY[key])
    sp = sports.BY_KEY[key]
    paras = ''.join(f'<p>{daily.inline(x)}</p>' for x in link_names(sec.get('lines') or [], f.get('links') or {}))   # inline escapes
    quick = quick_hits(f, S, sp, root)
    boxes = streaks_box(f, S, root)
    for k, title in BOX_TITLES:
        rows = f['boxes'].get(k) or []
        if not rows:
            continue
        lis = ''
        for r in rows:
            who = [r['away'] if r['side'] == 'away' else r['home']] if r.get('side') else [r['away'], r['home']]
            logos = ''.join(S.badge(x, 22, root) for x in who)
            cls, txt = r['pill']
            lis += (f'<li class="rb-row"><span class="rb-logos">{logos}</span><span class="rb-t"><b>{esc(r["text"])}</b>'
                    f'<span class="rb-mu">{esc(r["matchup"])}{" &middot; " + esc(r["note"]) if r.get("note") else ""}</span></span>'
                    f'<span class="rb-pill rb-{cls}">{esc(txt)}</span></li>')
        boxes += f'<div class="rb-box"><h3 class="rb-bh">{esc(title)}</h3><ul class="rb-rows">{lis}</ul></div>'
    lead = ''
    if f.get('leaders'):
        lead = '<p class="rb-lead">' + ' &middot; '.join(
            f'<b>{esc(l["name"])}</b> ({esc(l["team"])}) {esc(l["value"])} {esc(STAT_WORD.get(l["stat"], l["stat"]))}' for l in f['leaders']) + '</p>'
    links = [(f'{root}{sp["slug"]}/matchups/', f'{f["label"]} results')]
    if key not in ('mlb',):
        links.append((f'{root}{sp["slug"]}/stats/combos/', 'Combos'))
    links += [(f'{root}{sp["slug"]}/streaks/', 'Streaks'), (f'{root}{sp["slug"]}/stats/day-of-week/', 'Day of Week'), (f'{root}{sp["slug"]}/due-factor/', 'Due Factor')]
    more = ' '.join(f'<a class="fr-more" href="{h}">{esc(t)} &rarr;</a>' for h, t in links)
    return (f'<section class="rb-sec" id="{esc(sp["slug"])}"><h2 class="rb-h">{icons.sport_icon(sp)}<span>{esc(f["label"])}</span></h2>'
            f'{results_html(f, key)}<div class="rb-body">{paras}</div>{lead}{quick}<div class="rb-boxes">{boxes}</div><p class="rb-links">{more}</p></section>')


_HOT = {}


def hot_now(now_utc=None):
    """hot(), worked out once a build and shared by every night's page."""
    if 'h' not in _HOT:
        _HOT['h'] = hot(now_utc)
    return _HOT['h']


def hot_block(doc, root):
    """The closing card follows the clock (Chris, Dec 27: "make sure the cards are actionable"): today's hottest sport with a
    game still to start, on every night's page, never the card saved with the draft."""
    import hot_hand
    h = hot_now()
    if not h:
        return ''
    return (f'<section class="rb-hot"><h2 class="rb-h2">Hot right now</h2>{hot_hand.card(h, root)}'
            f'<p class="rb-picks">Today&rsquo;s picks are up. <a href="{root}picks/">See all picks &rarr;</a></p></section>')


# the icon-logo (Chris, Dec 16): the logo's stopwatch running backwards, on a sky-blue tile (--rib)
ICON = ('<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" '
        'stroke-linejoin="round" aria-hidden="true"><path d="M5.2 8.8A8 8 0 1 1 4 13.5"/><path d="M4.6 4.8v4.4H9"/>'
        '<path d="M10 2.5h4"/><path d="M12 9v4.2l-2.8 2"/></svg>')


def icon(cls='rb-ico'):
    return f'<span class="{cls}">{ICON}</span>'


def short_day(night):
    """Tuesday, Dec. 15 (May stays May)."""
    n = Date.fromisoformat(night)
    m = n.strftime('%b') + ('' if n.month == 5 else '.')
    return f"{n.strftime('%A')}, {m} {n.day}"


def row2(root, night=None):
    """Row 2 of the nav (Chris, Dec 16: the normal nav, like the index pages): Run It Back, Latest, Past nights."""
    docs = live_nights()
    latest = docs[0]['night'] if docs else None
    cur = ' aria-current="page"'
    links = ''
    if latest:
        links += f'<a class="hr2-link" href="{root}{HUB}{latest}/"{cur if night == latest else ""}>Latest</a>'
    links += f'<a class="hr2-link" href="{root}{HUB}"{cur if night is None else ""}>Past nights</a>'
    return (f'<div class="hr2"><div class="hr2-inner"><a class="hr2-label rb-hr2" href="{root}{HUB}">{icon("rb-ico rb-ico-s")}Run It Back</a>'
            f'<nav class="hr2-links" aria-label="Run It Back">{links}</nav></div></div>')


_ET = __import__("zoneinfo").ZoneInfo("America/New_York")


def pub_line(doc):
    """The visible publish time beside the byline (Chris, Dec 21: Google News wants the date people see to match
    datePublished; the H1 keeps the night of the games): " · Published Mon, Dec. 21, 1:08 AM ET"."""
    p = doc.get('published')
    if not p:
        return ''
    try:
        t = datetime.fromisoformat(p.replace('Z', '+00:00')).astimezone(_ET)
    except ValueError:
        return ''
    mon = t.strftime('%b') + ('.' if t.month != 5 else '')
    hr = t.strftime('%I').lstrip('0')
    return (f' &middot; <time datetime="{esc(p)}">Published {t.strftime("%a")}, {mon} {t.day}, '
            f'{hr}:{t.strftime("%M")} {t.strftime("%p")} ET</time>')


def page_body(doc, root):
    keys = [s['key'] for s in sports.SPORTS if s['key'] in doc['facts']]
    # abbreviated so they never wrap or crowd on phones (Chris, Dec 16): NBA, NHL, NCAAB, NCAAF
    pills = ''.join(f'<a class="bb-pill" href="#{esc(sports.BY_KEY[k]["slug"])}">{sports.pill_name(k, sports.BY_KEY[k]["label"])}</a>'
                    for k in keys if ((doc.get('sports') or {}).get(k) or {}).get('on', True))
    secs = ''.join(sport_section(doc, k, root) for k in keys)
    # the header (Chris, Dec 16): icon-logo + "Run It Back · Tuesday, Dec. 15" in yellow, the lead, one headline,
    # the dek, the byline, then the sport pills
    return (f'<article class="bb-hub rb-page"><div class="rb-top">{icon()}'
            f'<h1 class="rb-title">Run It Back &middot; {esc(short_day(doc["night"]))}</h1></div>'
            f'<p class="rb-kick">{esc(LEAD)}</p>'
            f'<h2 class="rb-hl">{esc(doc["headline"])}</h2><p class="rb-dek">{esc(doc.get("dek") or "")}</p>'
            f'<p class="rb-by"><a href="{root}betting-staff/">{esc(BYLINE)}</a>{pub_line(doc)}</p><nav class="bb-pills rb-pills" aria-label="Sports">{pills}</nav>'
            f'{secs}{hot_block(doc, root)}<p class="tv-foot">21+ &middot; Bet responsibly.</p>{article_ld(doc)}</article>')


def article_ld(doc):
    """NewsArticle data (Chris, Dec 17: Google News basics), like a Best Bets article's."""
    try:
        import seo
        base = seo.site_url()
    except Exception:   # noqa: BLE001
        base = 'https://runtoyourbets.com/'
    when = (doc.get('published') or '').replace('Z', ':00Z') if len(doc.get('published') or '') == 17 else doc.get('published')
    data = {'@context': 'https://schema.org', '@type': 'NewsArticle',
            'headline': f"Run It Back: {doc.get('headline') or ''}"[:110], 'description': doc.get('dek') or LEAD,
            'datePublished': when, 'dateModified': when,
            'author': {'@type': 'Organization', 'name': 'Run To Your Bets Betting Staff', 'url': base + 'betting-staff/'},
            'publisher': {'@type': 'Organization', 'name': 'Run To Your Bets',
                          'logo': {'@type': 'ImageObject', 'url': base + 'assets/icons/icon-512.png'}},
            'image': [base + 'assets/icons/icon-512.png'],
            'mainEntityOfPage': f"{base}{HUB}{doc['night']}/"}
    return '<script type="application/ld+json">' + json.dumps(data, ensure_ascii=False).replace('</', '<\\/') + '</script>'


ARCH_SHOW = 10   # past nights shown, and how many each More adds


def night_sports(doc):
    """NBA, NHL, NCAAB...: the sports a night covers, abbreviated."""
    return [sports.pill_name(s['key'], s['label']) for s in sports.SPORTS if s['key'] in (doc.get('facts') or {})
            and ((doc.get('sports') or {}).get(s['key']) or {}).get('on', True)]


def archive_body(docs, root):
    """Past nights (Chris, Jan 1: "2 columns... put the H1 in there... show the last 10 and then more. Or search by a date...
    get some stuff on the bottom"): the latest night on top, the rest two a row with their headlines, 10 then More, a date
    box, then the newest weekly recaps and where to go next."""
    import recaps
    dot = ' &middot; '
    top, rest = docs[0], docs[1:]
    feat = (f'<a class="rb-feat st-card" href="{root}{HUB}{top["night"]}/"><span class="rb-fk">Latest{dot}{esc(night_word(top["night"]))}</span>'
            f'<span class="rb-fh">{esc(top["headline"])}</span><span class="rb-fd">{esc(top.get("dek") or "")}</span>'
            f'<span class="rb-ff"><span class="rb-ns">{dot.join(night_sports(top))}</span><span class="rb-go">View Recap &rarr;</span></span></a>')
    cards = ''.join(
        f'<li data-rb-night="{d["night"]}"{" hidden" if i >= ARCH_SHOW else ""}><a class="rb-night st-card" href="{root}{HUB}{d["night"]}/">'
        f'<span class="rb-nd">{esc(night_word(d["night"]))}</span><span class="rb-nh">{esc(d["headline"])}</span>'
        f'<span class="rb-ns">{dot.join(night_sports(d))}</span></a></li>' for i, d in enumerate(rest))
    past = ''
    if rest:
        more = f'<button type="button" class="lm-btn" id="rbMore"{" hidden" if len(rest) <= ARCH_SHOW else ""}>More nights</button>'
        past = (f'<div class="rb-ph"><h2 class="rb-h2">Past nights</h2><label class="rb-find"><span>Find a date</span>'
                f'<input type="date" id="rbDate" min="{docs[-1]["night"]}" max="{top["night"]}"></label></div>'
                f'<ul class="rb-nights" id="rbNights">{cards}</ul>'
                f'<p class="rb-none" id="rbNone" hidden>No recap for that date.</p>{more}{ARCH_JS}')
    wk = recaps._order(recaps.docs())[:4]
    weekly = (f'<div class="rb-ph"><h2 class="rb-h2">Weekly Betting Recaps</h2><a class="rcx-all" href="{root}recaps/">All Recaps &rarr;</a></div>'
              f'<div class="rcx-grid">{"".join(recaps._recap_card(d, root) for d in wk)}</div>') if wk else ''
    go = ''.join(f'<a class="gd-pill" href="{root}{h}"><span>{t}</span></a>' for t, h in
                 (("Today's Picks", 'picks/'), ('Best Bets', 'best-bets/'), ('Parlays', 'parlays/'), ('Streaks', 'streaks/'),
                  ('Trends', 'trends/'), ('Matchups', 'matchups/'), ('Line Moves', 'line-moves/')))
    return (f'<div class="bb-hub rb-page rb-archp"><div class="rb-top">{icon()}<h1 class="rb-title">Run It Back</h1></div>'
            f'<p class="rb-kick">{esc(LEAD)}</p>{feat}{past}{weekly}'
            f'<h2 class="rb-h2">Where to go next</h2><div class="gd-pills">{go}</div></div>')


# the date box shows that one night (the latest opens its own card's page); clearing it brings the list back
ARCH_JS = """<script>(function(){var b=document.getElementById('rbMore'),q=document.getElementById('rbDate'),none=document.getElementById('rbNone'),
L=[].slice.call(document.querySelectorAll('#rbNights li')),n=%d,top=document.querySelector('.rb-feat');
function draw(){var v=q.value,hit=0;L.forEach(function(x,i){var on=v?x.getAttribute('data-rb-night')===v:i<n;x.hidden=!on;if(v&&on)hit=1});
if(v&&top&&top.getAttribute('href').indexOf(v)>-1){hit=1;none.textContent='That is the latest recap, at the top of this page.';none.hidden=false}
else{none.textContent='No recap for that date.';none.hidden=!v||!!hit}b.hidden=!!v||n>=L.length}
b.addEventListener('click',function(){n+=%d;draw()});q.addEventListener('change',draw);q.addEventListener('input',draw)})()</script>""" % (ARCH_SHOW, ARCH_SHOW)


def pages():
    """[(folder, title, description, body(root))]: each live night, then the archive."""
    docs = live_nights()
    out = []
    for d in docs:
        n = Date.fromisoformat(d['night'])
        # "Betting Recap" in the title, where Google reads it (Chris, Dec 22); the address stays /run-it-back/{night}/
        title = f"Run It Back: {n.strftime('%b')}. {n.day} Betting Recap: {d['headline']} | Run To Your Bets"
        desc = (d.get('dek') or '') + ' Last night\'s covers, bad beats and swings.'
        out.append((f"{HUB}{d['night']}/", title, desc[:165], lambda root, d=d: page_body(d, root)))
    if docs:
        out.append((HUB, 'Run It Back: Last Night\'s Betting Results, Bad Beats & Covers | Run To Your Bets',
                    "Missed yesterday's action? Run It Back: every night's easy money, bad beats, dogs that won and late swings, from the Run To Your Bets Betting Staff.",
                    lambda root: archive_body(docs, root)))
    return out


def cta(night, root, sport_slug=''):
    """The Run It Back CTA (Chris, Dec 16): the sky-blue icon, RUN IT BACK, View Betting Recap, an arrow.
    Under Yesterday's Best's rows, and inside each sport's Yesterday's Results card (opens at that sport)."""
    d = latest_live(night)
    if not d:
        return ''
    if sport_slug and sport_slug not in {sports.BY_KEY[k]['slug'] for k in (d.get('facts') or {}) if k in sports.BY_KEY}:
        sport_slug = ''
    href = f'{root}{HUB}{night}/' + (f'#{sport_slug}' if sport_slug else '')
    return (f'<a class="rb-cta" href="{href}">{icon("rb-ico rb-ico-m")}<span class="rb-cta-t"><span class="rb-cta-k">Run It Back</span>'
            f'<span class="rb-cta-h">View Betting Recap</span></span><span class="rb-cta-a" aria-hidden="true">&rarr;</span></a>')


def home_pill(night, root):
    """Yesterday's Best (Home and the hubs): the CTA under its rows once the night is live."""
    return cta(night, root)


def fill_results(now_utc=None, tries=8):
    """The Results box is frozen with the draft, but a segment's lines (the 2nd Half most of all) can be saved after it:
    for the last two nights, add any segment front.result_segments has that the facts don't yet (Chris, Dec 19: "the
    2nd Half pill in each section when we have it"). A few tries per night, then it stops looking."""
    import front
    now = et_now(now_utc)
    for back in (1, 2):
        night = (now.date() - timedelta(days=back)).isoformat()
        doc = read(night)
        if not doc or not doc.get('facts'):
            continue
        changed = False
        for key, f in doc['facts'].items():
            have = [r['k'] for r in f.get('results') or []]
            if f.get('results_tries', 0) >= tries:
                continue
            try:
                n = Night(key, night)
                want = front.result_segments(n.S)
                if all(k in have for k in want):
                    continue
                fresh = {r['k']: r for r in n.results()}
            except Exception as e:   # noqa: BLE001  never stops the refresh
                print(f'Run It Back results ({key} {night}): {e!r}')
                continue
            add = [k for k in want if k in fresh and k not in have]
            f['results_tries'] = f.get('results_tries', 0) + 1
            changed = True
            if add:
                f['results'] = [r for k in want for r in ([fresh[k]] if k in add else [x for x in f.get('results') or [] if x['k'] == k])]
                print(f'Run It Back {night} {key}: added {", ".join(add)} to the Results box')
        if changed:
            save(doc)


if __name__ == '__main__':
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument('night', nargs='?')
    ap.add_argument('--force', action='store_true')
    a = ap.parse_args()
    try:
        d = draft(a.night, force=a.force)
    except Exception as e:   # Dec 20: a miss used to vanish in the refresh log; save it and ping Chris
        import traceback
        err = {'at': datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%MZ'), 'night': a.night or (et_now().date() - timedelta(days=1)).isoformat(),
               'error': f'{type(e).__name__}: {e}'[:500], 'trace': traceback.format_exc()[-3000:]}
        os.makedirs(os.path.join(ROOT, 'data_feed'), exist_ok=True)
        json.dump(err, open(os.path.join(ROOT, 'data_feed', 'run_it_back_error.json'), 'w', encoding='utf-8'), indent=1)
        print('Run It Back draft failed:', err['error'])
        try:
            import alert
            alert.send('Run It Back for ' + night_word(err['night']) + ' failed to draft: ' + err['error'][:200])
        except Exception as e2:   # noqa: BLE001
            print('Run It Back ping failed:', e2)
        raise
    try:
        fill_results()
    except Exception as e:   # noqa: BLE001
        print('Run It Back results fill failed:', e)
    print('Run It Back:', ('drafted ' + d['night']) if d else 'nothing to do')
