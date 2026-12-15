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

The draft is made once every game of the night is final, from 6:30 AM ET (DRAFT_AT); nothing goes live until
Chris approves it. "redraft" (admin) rewrites the words on the next refresh and keeps the facts.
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
DRAFT_AT = (6, 30)   # ET
MODEL = 'claude-opus-5-5'
LEAD = "Missed yesterday's action? Let's run it back."
BYLINE = 'By the Run To Your Bets Betting Staff'
# what counts as big, per sport (points; NHL goals)
BIG_COVER = {'nba': 15, 'wnba': 12, 'ncaab': 15, 'nfl': 14, 'ncaaf': 17, 'nhl': 3, 'mlb': 4, 'ncaabase': 5}
BIG_TOTAL = {'nba': 18, 'wnba': 14, 'ncaab': 18, 'nfl': 13, 'ncaaf': 17, 'nhl': 3, 'mlb': 4, 'ncaabase': 6}
COMEBACK = {'nba': 10, 'wnba': 8, 'ncaab': 8, 'nfl': 10, 'ncaaf': 10}
CLOSE = 1.0          # a bad beat: missed by this or less
BOX_N = 3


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


def price(p):
    return '-' if p is None else (f'+{int(p)}' if p > 0 else str(int(p)))


# ------------------------------------------------------------------ the facts
class Night:
    def __init__(self, key, night):
        import front
        self.key, self.night = key, night
        self.sp = sports.BY_KEY[key]
        self.S = front.Sport(self.sp)
        self.games = [g for g in self.S.games(night) if g.get('state') == 'final' and ((g.get('fo') or {}).get('game'))]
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
        return out

    # one game, everything a story needs
    def game(self, g):
        fo = (g.get('fo') or {}).get('game') or {}
        a, h, sa, sh = g['away'], g['home'], g.get('as'), g.get('hs')
        out = {'id': str(g.get('id')), 'away': a, 'home': h, 'an': self.name(a), 'hn': self.name(h), 'as': sa, 'hs': sh,
               'note': (g.get('note') or '').split(' - ')[0].strip() or None, 'tags': []}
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
                    x['tags'].append('late_cover_flip')
            if tot and tot['diff']:
                if (a2 + h2 - tot['line'] < 0) and tot['diff'] > 0:
                    x['tags'].append('late_over')
            if ml and ml.get('winner') and a2 != h2 and ((a2 > h2) != (ml['winner'] == 'away')):
                x['tags'].append('late_winner_flip')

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
        for x in [x for x in xs if 'beat_spread' in x['tags'] or 'late_cover_flip' in x['tags']][:4]:
            s = self.other(x['spread']['covered'])   # the side that just missed
            won_by = (x['as'] - x['hs']) if s == 'away' else (x['hs'] - x['as'])
            res = f'won by {won_by}' if won_by > 0 else f'lost by {-won_by}'
            late = ' (flipped in the final 2:00)' if 'late_cover_flip' in x['tags'] else ''
            out['beats'].append(self.row(x, f"{self.side_name(x, s)} {self.line_of(x, s)} {res}{late}", ('loss', f"Missed by {fmt(abs(x['spread']['cover']))}"), s))
        for x in [x for x in xs if 'beat_total' in x['tags']][:2]:
            d = x['total']['diff']
            side = 'Under' if d > 0 else 'Over'
            out['beats'].append(self.row(x, f"{side} {fmt(x['total']['line'])}: {x['total']['pts']} {word}", ('loss', f'{side} missed by {fmt(abs(d))}'), None))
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
        for x in xs:
            for gl in x.get('goals') or []:
                if gl['per'] == 4:
                    who = f" ({gl['who']})" if gl['who'] else ''
                    out['late'].append(self.row(x, f"{self.side_name(x, gl['side'])} won it in overtime{who}{self.decided(x, gl)}", ('win', 'OT winner'), gl['side']))
                elif gl['per'] == 3 and gl['left'] <= 120:
                    m, s = divmod(int(gl['left']), 60)
                    en = 'empty-net goal' if gl['en'] else 'goal'
                    who = f" ({gl['who']})" if gl['who'] else ''
                    extra = self.decided(x, gl)
                    out['late'].append(self.row(x, f"{self.side_name(x, gl['side'])} {en} with {m}:{s:02d} left{who}{extra}", ('win', 'Late goal'), gl['side']))
            if 'late_winner_flip' in x['tags'] or ('late_cover_flip' in x['tags'] and x.get('late')):
                last = (x.get('late') or [[None, '', 0, 0, '']])[-1]
                out['late'].append(self.row(x, f"Final 2:00: {last[4] or 'the last score'} ({last[2]}-{last[3]})", ('win', 'Late swing'), None))
            if 'late_over' in x['tags'] and x.get('pre2'):
                a2, h2 = x['pre2']
                out['late'].append(self.row(x, f"{a2 + h2} {word} with 2:00 left, {x['total']['pts']} at the end: the Over {fmt(x['total']['line'])} got there late", ('over', 'Late Over'), None))
        out['late'] = out['late'][:4]
        return out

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
        return {'away': x['away'], 'home': x['home'], 'matchup': f"{x['an']} at {x['hn']}", 'text': text,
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
                'first_segment': self.first['label']}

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

    def facts(self):
        xs = [self.game(g) for g in self.games]
        if not xs:
            return None
        return {'sport': self.key, 'label': sports.seo_name(self.sp), 'summary': self.summary(xs), 'boxes': self.rows(xs),
                'leaders': self.leaders(xs),
                'games': [{k: v for k, v in x.items() if k in ('an', 'hn', 'as', 'hs', 'note', 'tags', 'spread', 'total', 'ml', 'first', 'halves', 'p1')}
                          for x in xs if x['tags']][:12]}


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


def all_final(night):
    """Every game of the night with a line is final (nothing still on or postponed-pending)."""
    import front
    for sp in sports.SPORTS:
        if not sp.get('launched'):
            continue
        for g in front.Sport(sp).games(night):
            if ((g.get('fo') or {}).get('game') or g.get('odds')) and g.get('state') in ('pre', 'in'):
                return False
    return True


def hot(now_utc=None):
    """The top Hot right now card (scripts/hot_hand.py) for the closing block."""
    import hot_hand
    import picks_v2
    try:
        log = json.load(open(picks_v2.log_path(), encoding='utf-8'))
    except (OSError, ValueError):
        return None
    hs = [h for h in (hot_hand.best(log, s['key'], now_utc) for s in sports.LAUNCHED) if h]
    hs.sort(key=lambda h: (h['window'], -h['u']))
    if not hs:
        return None
    h = dict(hs[0])
    h['angle'] = list(h['angle'])
    return h


# ------------------------------------------------------------------ the writer
SYSTEM = """You are the Run To Your Bets Betting Staff writing "Run It Back": last night's games in one quick, lively read
for sports bettors. The page opens with "Missed yesterday's action? Let's run it back."

Write ONLY from the facts in <facts>. Never add a score, line, price, stat, player or event that isn't there.
Bettor's voice: who covered, who cashed early, bad beats, dogs that barked, totals that flew Over or crawled Under,
late swings. Short sentences, plain words, no hype words like "insane" or "mind-blowing". Plain hyphens only, never
en or em dashes. Never say "tonight". Don't mention our picks' record. Team names as given.

House style:
{guide}

Answer with JSON only:
{{"headline": "the night in under 80 characters, the best story first",
  "dek": "one sentence, under 160 characters",
  "sports": {{"<sport key>": ["2 or 3 sentences, each its own string"], ...}}}}
One entry per sport in the facts, in their order."""


def write(facts, night):
    import anthropic
    import hyphens
    guide = ''
    g = os.path.join(ROOT, 'content', 'best_bets_writing_guide.md')
    if os.path.exists(g):
        guide = open(g, encoding='utf-8').read()
    packet = {'night': Date.fromisoformat(night).strftime('%A, %B %-d'),
              'sports': {k: {x: v[x] for x in ('label', 'summary', 'boxes', 'leaders', 'games')} for k, v in facts.items()}}
    client = anthropic.Anthropic()
    resp = client.beta.messages.create(
        model=MODEL, max_tokens=6000, betas=['server-side-fallback-2026-07-01'], fallbacks='default',
        output_config={'effort': 'medium'}, system=SYSTEM.format(guide=guide),
        messages=[{'role': 'user', 'content': 'Write Run It Back for this night.\n\n<facts>\n' + json.dumps(packet, indent=1, ensure_ascii=False) + '\n</facts>'}])
    if resp.stop_reason == 'refusal':
        raise RuntimeError('the model declined')
    text = ''.join(b.text for b in resp.content if b.type == 'text').strip()
    m = re.search(r'\{.*\}', text, re.S)
    if not m:
        raise RuntimeError('no JSON in the answer')
    out = json.loads(m.group(0))
    clean = lambda x: hyphens.plain(str(x or '')).strip()
    lines = {k: [clean(s) for s in (out.get('sports') or {}).get(k) or []][:3] for k in facts}
    return clean(out.get('headline')), clean(out.get('dek')), lines, resp.model


def draft(night=None, now_utc=None, force=False):
    """Make (or redo the words of) the night's draft. Returns the doc, or None when nothing was done."""
    now = et_now(now_utc)
    night = night or (now.date() - timedelta(days=1)).isoformat()
    cur = read(night)
    if cur and cur.get('status') not in ('redraft',) and not force:
        return None
    if not force and ((now.hour, now.minute) < DRAFT_AT or not all_final(night)):
        return None
    facts = cur['facts'] if cur and cur.get('facts') else night_facts(night)
    if not facts:
        return None
    if not os.environ.get('ANTHROPIC_API_KEY'):
        print('ANTHROPIC_API_KEY not set; no Run It Back draft')
        return None
    headline, dek, lines, model = write(facts, night)
    stamp = datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%MZ')
    doc = {'night': night, 'status': 'draft', 'headline': headline, 'dek': dek,
           'sports': {k: {'on': ((cur or {}).get('sports') or {}).get(k, {}).get('on', True), 'lines': lines.get(k) or []} for k in facts},
           'facts': facts, 'hot': (cur or {}).get('hot') or hot(now_utc), 'made': (cur or {}).get('made') or stamp,
           'drafted': {'model': model, 'at': stamp}, 'published': None}
    save(doc)
    return doc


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


BOX_TITLES = [('easy', 'Easy money'), ('beats', 'Bad beats'), ('dogs', 'Dogs that barked'), ('totals', 'Totals'),
              ('swings', 'Wild swings'), ('late', 'Late drama')]
STAT_WORD = {'points': 'points', 'passingYards': 'passing yards', 'rushingYards': 'rushing yards', 'receivingYards': 'receiving yards'}


def sport_section(doc, key, root):
    import front
    import icons
    import daily
    f = doc['facts'].get(key)
    sec = (doc.get('sports') or {}).get(key) or {}
    if not f or not sec.get('on', True):
        return ''
    S = front.Sport(sports.BY_KEY[key])
    lines = ''.join(f'<p>{daily.inline(x)}</p>' for x in sec.get('lines') or [])   # inline escapes
    boxes = ''
    for k, title in BOX_TITLES:
        rows = f['boxes'].get(k) or []
        if not rows:
            continue
        lis = ''
        for r in rows:
            who = [r['away'] if r['side'] == 'away' else r['home']] if r.get('side') else [r['away'], r['home']]
            logos = ''.join(S.badge(s, 22, root) for s in who)
            cls, txt = r['pill']
            lis += (f'<li class="rb-row"><span class="rb-logos">{logos}</span><span class="rb-t"><b>{esc(r["text"])}</b>'
                    f'<span class="rb-mu">{esc(r["matchup"])}{" &middot; " + esc(r["note"]) if r.get("note") else ""}</span></span>'
                    f'<span class="rb-pill rb-{cls}">{esc(txt)}</span></li>')
        boxes += f'<div class="rb-box"><h3 class="rb-bh">{esc(title)}</h3><ul class="rb-rows">{lis}</ul></div>'
    lead = ''
    if f.get('leaders'):
        lead = '<p class="rb-lead">' + ' &middot; '.join(
            f'<b>{esc(l["name"])}</b> ({esc(l["team"])}) {esc(l["value"])} {esc(STAT_WORD.get(l["stat"], l["stat"]))}' for l in f['leaders']) + '</p>'
    sm = f.get('summary') or {}
    bits = [f'{sm["games"]} game' + ('' if sm['games'] == 1 else 's')]
    if sm.get('favorites_ats'):
        line = {'nhl': 'on the puck line', 'mlb': 'on the run line', 'ncaabase': 'on the run line'}.get(key, 'ATS')
        bits.append(f'Favorites {sm["favorites_ats"]} {line}')
    if sm.get('overs'):
        bits.append(f'Overs {sm["overs"]}')
    if sm.get('dogs_straight_up'):
        bits.append(f'Dogs {sm["dogs_straight_up"]} straight up')
    sp = sports.BY_KEY[key]
    return (f'<section class="rb-sec" id="{esc(sp["slug"])}"><h2 class="rb-h">{icons.sport_icon(sp)}<span>{esc(f["label"])}</span></h2>'
            f'<p class="rb-sum">{" &middot; ".join(esc(b) for b in bits)}</p>{lines}{lead}<div class="rb-boxes">{boxes}</div>'
            f'<a class="fr-more" href="{root}{sp["slug"]}/matchups/">{esc(f["label"])} results &rarr;</a></section>')


def hot_block(doc, root):
    import hot_hand
    h = doc.get('hot')
    if not h:
        return ''
    h = dict(h)
    if not sports.BY_KEY.get(h.get('sport')):
        return ''
    return (f'<section class="rb-hot"><h2 class="rb-h2">Hot right now</h2>{hot_hand.card(h, root)}'
            f'<p class="rb-picks">Today&rsquo;s picks are up. <a href="{root}picks/">See all picks &rarr;</a></p></section>')


def page_body(doc, root):
    keys = [s['key'] for s in sports.SPORTS if s['key'] in doc['facts']]
    pills = ''.join(f'<a class="bb-pill" href="#{esc(sports.BY_KEY[k]["slug"])}">{esc(doc["facts"][k]["label"])}</a>'
                    for k in keys if ((doc.get('sports') or {}).get(k) or {}).get('on', True))
    secs = ''.join(sport_section(doc, k, root) for k in keys)
    return (f'<article class="bb-hub rb-page"><p class="rb-kick">{esc(LEAD)}</p>'
            f'<span class="rb-label">Run It Back &middot; {esc(night_word(doc["night"]))}</span>'
            f'<h1 class="pv-h1 bb-hub-h1">{esc(doc["headline"])}</h1><p class="rb-dek">{esc(doc.get("dek") or "")}</p>'
            f'<p class="rb-by">{esc(BYLINE)}</p><nav class="bb-pills rb-pills" aria-label="Sports">{pills}</nav>'
            f'{secs}{hot_block(doc, root)}<p class="tv-foot">21+ &middot; Bet responsibly.</p></article>')


def archive_body(docs, root):
    lis = ''.join(f'<li><a href="{root}{HUB}{d["night"]}/"><span class="rb-ad">{esc(night_word(d["night"]))}</span>'
                  f'<b>{esc(d["headline"])}</b></a></li>' for d in docs)
    return (f'<div class="bb-hub rb-page"><h1 class="pv-h1 bb-hub-h1">Run It Back</h1>'
            f'<p class="ix-sub bb-hub-sub">{esc(LEAD)} Every night&rsquo;s easy money, bad beats, dogs that barked and late swings, '
            f'from the Run To Your Bets Betting Staff.</p><ul class="rb-arch">{lis}</ul></div>')


def pages():
    """[(folder, title, description, body(root))]: each live night, then the archive."""
    docs = live_nights()
    out = []
    for d in docs:
        n = Date.fromisoformat(d['night'])
        title = f"Run It Back: {d['headline']} ({n.strftime('%b')} {n.day}) | Run To Your Bets"
        desc = (d.get('dek') or '') + ' Last night\'s covers, bad beats and swings.'
        out.append((f"{HUB}{d['night']}/", title, desc[:165], lambda root, d=d: page_body(d, root)))
    if docs:
        out.append((HUB, 'Run It Back: Last Night\'s Betting Results, Bad Beats & Covers | Run To Your Bets',
                    "Missed yesterday's action? Run It Back: every night's easy money, bad beats, dogs that won and late swings, from the Run To Your Bets Betting Staff.",
                    lambda root: archive_body(docs, root)))
    return out


def home_pill(night, root):
    """The gold "Run It Back →" pill on Yesterday's Best (Home and the hubs) once the night is live."""
    d = latest_live(night)
    return f'<a class="rb-yb" href="{root}{HUB}{night}/">Run It Back &rarr;</a>' if d else ''


if __name__ == '__main__':
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument('night', nargs='?')
    ap.add_argument('--force', action='store_true')
    a = ap.parse_args()
    d = draft(a.night, force=a.force)
    print('Run It Back:', ('drafted ' + d['night']) if d else 'nothing to do')
