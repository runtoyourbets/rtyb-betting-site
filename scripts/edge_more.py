"""
RTYB Edge beyond the NHL (Chris, Dec 12): system spots from the Dec 12 stats research, for the admin's Edge tab only.

College Basketball 1H spread (ncaab1h):
  our luck-adjusted efficiency model (points per 100 possessions and pace, opponent-adjusted, each game's 3P% and
  FT% set to the league's: basketball's xG) is 3+ points off the 1st-half spread, in November or December, and the
  line has not moved against it (Line Check not Disagree).
  Backtest at our saved prices: 2024-25 152-118 +8.5%, 2025-26 86-54 +17.5%, this season 61-47 +7.4%.
  From January on the same rule is flat (the market catches up), so it only fires in Nov-Dec.

Ratings: data_feed/edge/ncaab_prior.json holds every team's rating at the end of last season (built once from the
ESPN team box scores, python3 scripts/edge_more.py --prior <dir with mbb_box_2025.csv, mbb_box_2026.csv>); each run
replays this season's box scores (SportsDataverse's ESPN release, updated nightly) on top of it. Games against
non-Division I teams (few box scores that season) never move a rating.

The spots are appended to premium/edge/nhl.json (the file the Worker's /edge/get already serves, so no Worker
deploy is needed); each spot carries sport, and the admin shows the goalie line for NHL spots only.
"""
import csv
import io
import json
import os
import sys
import urllib.request
from collections import defaultdict
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ET = ZoneInfo('America/New_York')
PRIOR = os.path.join(ROOT, 'data_feed', 'edge', 'ncaab_prior.json')
OUT = os.path.join(ROOT, 'premium', 'edge', 'nhl.json')
BOX_URL = ('https://github.com/sportsdataverse/sportsdataverse-data/releases/download/'
           'espn_mens_college_basketball_team_boxscores/team_box_{season}.csv')
K_MIN, PRIOR_GAMES, HCA = 0.08, 6, 3.0
MIN_N = 6
CAL_A, CAL_B = -0.12, 0.699          # 1H margin = a + b * full-game model margin (fit on 2024-25)
GAP = 3.0
MONTHS = (11, 12)
SYSTEMS = {
    'ncaab1h': {'name': 'College Basketball 1H: luck-adjusted efficiency', 'sport': 'ncaab',
                'rule': 'Model 3+ pts off the 1H spread, Nov-Dec, line not moving against it',
                'record': '2024-25 152-118 +8.5% · 2025-26 86-54 +17.5% · this season 61-47 +7.4%'},
}


def fl(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return 0.0


def team_line(r):
    fga, oreb = fl(r['field_goals_attempted']), fl(r['offensive_rebounds'])
    tov = fl(r.get('total_turnovers') or r.get('turnovers'))
    fta = fl(r['free_throws_attempted'])
    return {'pts': fl(r['team_score']), 'poss': fga - oreb + tov + 0.44 * fta,
            '3pa': fl(r['three_point_field_goals_attempted']), '3pm': fl(r['three_point_field_goals_made']),
            'fta': fta, 'ftm': fl(r['free_throws_made'])}


class Rater:
    def __init__(self, state=None):
        state = state or {}
        self.r = state.get('r') or {}
        self.lg = state.get('lg') or {'o': 100.0, 'p': 68.0, '3': 0.34, 'ft': 0.72}

    def get(self, t):
        return self.r.get(t) or {'o': self.lg['o'], 'd': self.lg['o'], 'p': self.lg['p'], 'n': 0}

    def new_season(self):
        L = self.lg
        for x in self.r.values():
            x['o'] = L['o'] + (x['o'] - L['o']) * 0.67
            x['d'] = L['o'] + (x['d'] - L['o']) * 0.67
            x['p'] = L['p'] + (x['p'] - L['p']) * 0.67
            x['n'] = 0

    def margin(self, h, a, hca):
        H, A, L = self.get(h), self.get(a), self.lg
        pace = H['p'] + A['p'] - L['p']
        return ((H['o'] + A['d'] - L['o']) - (A['o'] + H['d'] - L['o'])) * pace / 100 + hca

    def update(self, h, a, H, A, hca):
        """One game: luck-adjusted points (3P% / FT% at the league's), then the opponent-adjusted EW step."""
        L = self.lg
        poss = (H['poss'] + A['poss']) / 2
        if poss <= 0:
            return
        hp = H['pts'] - ((H['3pm'] - H['3pa'] * L['3']) * 3 + (H['ftm'] - H['fta'] * L['ft']))
        ap = A['pts'] - ((A['3pm'] - A['3pa'] * L['3']) * 3 + (A['ftm'] - A['fta'] * L['ft']))
        he, ae = 100 * (hp - hca / 2) / poss, 100 * (ap + hca / 2) / poss
        Hr, Ar = self.get(h), self.get(a)
        for t, me, op, off, de in ((h, Hr, Ar, he, ae), (a, Ar, Hr, ae, he)):
            k = max(1 / (me['n'] + PRIOR_GAMES), K_MIN)
            me = dict(me)
            me['o'] += k * ((off - (op['d'] - L['o'])) - me['o'])
            me['d'] += k * ((de - (op['o'] - L['o'])) - me['d'])
            me['p'] += k * ((poss - (op['p'] - L['p'])) - me['p'])
            me['n'] += 1
            self.r[t] = me
        L['o'] += 0.01 * ((he + ae) / 2 - L['o'])
        L['p'] += 0.01 * (poss - L['p'])
        t3 = H['3pa'] + A['3pa']
        if t3:
            L['3'] += 0.002 * ((H['3pm'] + A['3pm']) / t3 - L['3'])
        tf = H['fta'] + A['fta']
        if tf:
            L['ft'] += 0.002 * ((H['ftm'] + A['ftm']) / tf - L['ft'])


def box_games(rows):
    """{game_id: {'date', 'h': row, 'a': row}} with both teams, oldest first."""
    out = {}
    for r in rows:
        g = out.setdefault(r['game_id'], {'date': r['game_date']})
        g['h' if r['team_home_away'] == 'home' else 'a'] = r
    games = [dict(v, id=k) for k, v in out.items() if 'h' in v and 'a' in v]
    return sorted(games, key=lambda g: (g['date'], g['id']))


def minor_teams(games):
    """Teams with few box scores this season (non-Division I visitors): under 40% of the median count."""
    cnt = defaultdict(int)
    for g in games:
        cnt[g['h']['team_id']] += 1
        cnt[g['a']['team_id']] += 1
    ns = sorted(cnt.values())
    med = ns[len(ns) // 2] if ns else 0
    return {t for t, n in cnt.items() if n < 0.4 * med}


def replay(R, games, neutral=None):
    neutral = neutral or {}
    minor = minor_teams(games)
    for g in games:
        h, a = g['h']['team_id'], g['a']['team_id']
        if h in minor or a in minor:
            continue
        hca = 0 if neutral.get(g['id']) else HCA
        R.update(h, a, team_line(g['h']), team_line(g['a']), hca)


def build_prior(src):
    R = Rater()
    for i, y in enumerate(('2025', '2026')):
        if i:
            R.new_season()
        with open(os.path.join(src, f'mbb_box_{y}.csv'), newline='') as f:
            replay(R, box_games(list(csv.DictReader(f))))
    os.makedirs(os.path.dirname(PRIOR), exist_ok=True)
    with open(PRIOR, 'w') as f:
        json.dump({'season_end': '2025-26', 'r': {t: {k: round(v, 3) for k, v in x.items()} for t, x in R.r.items()},
                   'lg': R.lg}, f, separators=(',', ':'))
    print('prior:', len(R.r), 'teams')


def season_of(now):
    d = now.astimezone(ET).date()
    return d.year + 1 if d.month >= 8 else d.year


def fetch_box(season):
    with urllib.request.urlopen(BOX_URL.format(season=season), timeout=60) as resp:
        return list(csv.DictReader(io.StringIO(resp.read().decode('utf-8'))))


def ncaab_spots(now):
    import picks_v2 as P
    import sports
    et = now.astimezone(ET)
    if et.month not in MONTHS:
        return [], 'outside Nov-Dec'
    if not os.path.exists(PRIOR):
        return [], 'no prior ratings file'
    with open(PRIOR) as f:
        R = Rater(json.load(f))
    R.new_season()
    rows = fetch_box(season_of(now))
    games = box_games(rows)
    sp = sports.BY_KEY['ncaab']
    doc = P.load_doc(sp)
    S = P.Season(sp, doc)
    ours = {str(g['id']): g for g in S.games}
    neutral = {gid: bool(g.get('neutral')) for gid, g in ours.items()}
    replay(R, games, neutral)
    # ESPN team id -> our slug and a display name, from this season's games in both files
    slug_of, name_of = {}, {}
    for g in games:
        o = ours.get(g['id'])
        if not o:
            continue
        for side, key in (('h', 'home'), ('a', 'away')):
            slug_of[g[side]['team_id']] = o[key]
            name_of[o[key]] = g[side].get('team_location') or g[side].get('team_short_display_name') or o[key]
    rid = {v: k for k, v in slug_of.items()}
    try:
        with open(os.path.join(ROOT, sp['slug'], 'linecheck.json')) as f:
            lc = (json.load(f) or {}).get('games') or {}
    except (OSError, ValueError):
        lc = {}
    today = et.date().isoformat()
    tomorrow = (et.date().toordinal() + 1)
    days = {today, datetime.fromordinal(tomorrow).date().isoformat()}
    out = []
    for g in S.games:
        if g['_d'] not in days or P.started(g, now):
            continue
        hi, ai = rid.get(g['home']), rid.get(g['away'])
        if not hi or not ai:
            continue
        H, A = R.get(hi), R.get(ai)
        if H['n'] < MIN_N or A['n'] < MIN_N:
            continue
        o = (P.seg_odds(g, '1h') or {}).get('ats') or {}
        hl, al = o.get('home') or {}, o.get('away') or {}
        if not (P.num(hl.get('line')) and P.num(hl.get('price')) and P.num(al.get('price'))):
            continue
        L = hl['line']
        m1h = CAL_A + CAL_B * R.margin(hi, ai, 0 if g.get('neutral') else HCA)
        gap = m1h + L
        if abs(gap) < GAP:
            continue
        home_side = gap > 0
        mv = ((((lc.get(str(g['id'])) or {}).get('m') or {}).get('1h') or {}).get('ats') or {})
        d = mv.get('d')
        want = 1 if home_side else -1
        lcw = 'no move' if not d else ('Agree' if d == want else 'Disagree')
        if lcw == 'Disagree':
            continue
        team = g['home'] if home_side else g['away']
        line = L if home_side else -L
        price = hl['price'] if home_side else al['price']
        hn, an = name_of.get(g['home'], g['home']), name_of.get(g['away'], g['away'])
        fav = hn if m1h > 0 else an
        story = (f"Model 1H: {fav} by {abs(m1h):.1f}. Line: {hn} {L:+g}. Gap {abs(gap):.1f} pts toward "
                 f"{name_of.get(team, team)}. Line Check: {lcw}"
                 + (f" ({mv['o'][0]:+g} to {mv['n'][0]:+g})." if d and mv.get('o') and mv.get('n') else '.'))
        out.append(dict(SYSTEMS['ncaab1h'], system='ncaab1h', date=g['_d'], start=g.get('start'), game=str(g['id']),
                        away=an, home=hn, team=team, bet=f"{name_of.get(team, team)} 1H {line:+g}", line=line,
                        price=price, story=story, gap=round(abs(gap), 1), lc=lcw))
    out.sort(key=lambda x: (x['date'], -x['gap']))
    return out, f'{len(out)} spots'


def build(now=None):
    now = now or datetime.now(timezone.utc)
    if not os.path.exists(OUT):
        return 'no NHL Edge file to add to'
    with open(OUT) as f:
        doc = json.load(f)
    notes = {}
    try:
        spots, notes['ncaab'] = ncaab_spots(now)
    except Exception as e:   # never stops the build
        spots, notes['ncaab'] = [], f'skipped ({e})'
    for x in doc.get('spots') or []:
        x.setdefault('sport', 'nhl')
    doc['spots'] = [x for x in doc.get('spots') or [] if x.get('sport') == 'nhl'] + spots
    doc.setdefault('systems', {}).update(SYSTEMS)
    for k in doc['systems']:
        doc['systems'][k].setdefault('sport', 'nhl')
    doc['more'] = notes
    with open(OUT, 'w') as f:
        json.dump(doc, f, indent=1)
    return notes


if __name__ == '__main__':
    if len(sys.argv) > 2 and sys.argv[1] == '--prior':
        build_prior(sys.argv[2])
    else:
        r = build()
        print(r)
        if os.path.exists(OUT):
            for x in json.load(open(OUT))['spots']:
                if x.get('sport') != 'nhl':
                    print(x['date'], x['away'], '@', x['home'], '|', x['bet'], x['price'], '|', x['story'])
