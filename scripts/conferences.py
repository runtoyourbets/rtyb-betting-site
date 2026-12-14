"""
Conference pages (Chris, Dec 7): /{sport}/conferences/ and one page per
conference, /{sport}/conferences/{slug}/. College Basketball first, the
Power 5 (LAUNCH); College Football and College Baseball reuse it later.

A conference game is one between two teams of the same conference (the
teams file's `conference`; last season's games use today's membership).
Every record counts conference games only, graded at the closing line like
the rest of the site, and every team row shows its conference-game count:
a team needs MIN_CONF (3) to be ranked (Dec 2 spec: 3-4 conference games is
about 20% of an 18-20 game slate).

One page per conference (Chris, Dec 7 pm): Standings first (the Teams
index for its teams: Conference · All · Non-conference, then the season
pills), then a few of each index page's cards for its teams: Matchups,
Odds, Streaks, Trends, Picks (when there are any), and last season's
conference tournament (Postseason). Every "More" link opens that index page
on the conference (?conf=slug, the pages' conference dropdown).
"""
import html as html_lib
import json
import os
import re
from datetime import datetime, timezone

import front
import icons
import sports

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOURNEY_RE = re.compile(r'(Tournament|Championship) - ')   # a conference tournament game's note ("Big 12 Championship - Final", 2024-25)
MIN_CONF = 3          # conference games before a team is ranked
# per sport: (slug, short name, the teams file's conference name)
# Every conference gets a page (Chris, Dec 8): College Basketball's 31, College Football's 10
# FBS, College Baseball's (from the teams file, the conference each school plays baseball in).
# The power group first in its fixed order, then the rest by name. Groups on the index page
# and in the picker: Power 5 / Mid-Majors (basketball), Power 4 / Group of 6 (football),
# Power 4 / Mid-Majors (baseball).
# conference -> (short name, the names ESPN's notes give its tournament: "T. Rowe Price ACC
# Tournament", "Barbasol Horizon League Tournament", "Missouri Valley Tournament"...)
CONF_INFO = {
    'Atlantic Coast Conference': ('ACC', ('ACC',)), 'Big Ten Conference': ('Big Ten', ('Big Ten',)),
    'Big 12 Conference': ('Big 12', ('Big 12',)), 'Big East Conference': ('Big East', ('Big East',)),
    'Southeastern Conference': ('SEC', ('SEC',)), 'American Conference': ('American', ('American Conference', 'American')),
    'Conference USA': ('C-USA', ('CUSA', 'Conference USA')), 'Mid-American Conference': ('MAC', ('MAC',)),
    'Mountain West Conference': ('Mountain West', ('Mountain West',)), 'Pac-12 Conference': ('Pac-12', ('Pac-12',)),
    'Sun Belt Conference': ('Sun Belt', ('Sun Belt',)), 'Atlantic 10 Conference': ('Atlantic 10', ('Atlantic 10',)),
    'Coastal Athletic Association': ('CAA', ('CAA',)), 'Metro Conference': ('MAAC', ('MAAC',)),
    'Metro Atlantic Athletic Conference': ('MAAC', ('MAAC',)), 'Southwestern Athletic Conference': ('SWAC', ('SWAC',)),
    'Atlantic Sun Conference': ('ASUN', ('ASUN',)), 'Southland Conference': ('Southland', ('Southland',)),
    'West Coast Conference': ('WCC', ('West Coast Conference', 'WCC')),
    'Missouri Valley Conference': ('MVC', ('MVC', 'Missouri Valley')), 'Big West Conference': ('Big West', ('Big West',)),
    'Horizon League': ('Horizon', ('Horizon League',)), 'Ohio Valley Conference': ('OVC', ('OVC', 'Ohio Valley')),
    'Patriot League': ('Patriot', ('Patriot League',)), 'Northeast Conference': ('NEC', ('Northeast Conference', 'NEC')),
    'Southern Conference': ('SoCon', ('SoCon',)), 'Big Sky Conference': ('Big Sky', ('Big Sky',)),
    'America East Conference': ('America East', ('America East',)), 'Big South Conference': ('Big South', ('Big South',)),
    'Summit League': ('Summit', ('Summit League',)), 'Ivy League': ('Ivy League', ('Ivy League',)),
    'Mid-Eastern Athletic Conference': ('MEAC', ('MEAC',)), 'United Athletic Conference': ('UAC', ('UAC', 'WAC')),
    'Western Athletic Conference': ('WAC', ('WAC',)),
}
POWER = {'ncaab': ['Atlantic Coast Conference', 'Big Ten Conference', 'Big 12 Conference', 'Big East Conference', 'Southeastern Conference'],
         'ncaaf': ['Atlantic Coast Conference', 'Big Ten Conference', 'Big 12 Conference', 'Southeastern Conference'],
         'ncaabase': ['Atlantic Coast Conference', 'Big Ten Conference', 'Big 12 Conference', 'Southeastern Conference']}
GROUPS = {'ncaab': ('Power 5', 'Mid-Majors'), 'ncaaf': ('Power 4', 'Group of 6'), 'ncaabase': ('Power 4', 'Mid-Majors')}


MIN_TEAMS = 5


def _launch(key):
    teams = (read_json(os.path.join(ROOT, 'data_seed', 'teams', f'{key}.json'), {}) or {}).get('teams') or []
    n = {}
    for t in teams:
        if t.get('conference'):
            n[t['conference']] = n.get(t['conference'], 0) + 1
    have = {c for c, k in n.items() if k >= MIN_TEAMS or c in POWER[key]}   # baseball's stray labels (1-4 schools) get no page
    rest = sorted((c for c in have if c not in POWER[key] and 'Independent' not in c),
                  key=lambda c: CONF_INFO.get(c, (re.sub(r' Conference$', '', c),))[0].lower())
    return [(conf_slug(c), CONF_INFO.get(c, (re.sub(r' Conference$', '', c),))[0], c) for c in POWER[key] + rest if c in have]


def group_of(sp, conf):
    """'power' or 'mid'."""
    return 'power' if conf in POWER.get(sp['key'], ()) else 'mid'


def tourney_names(name, conf=None):
    """The names a conference's tournament goes by in ESPN's notes."""
    if conf and conf in CONF_INFO:
        return CONF_INFO[conf][1]
    return next((v[1] for v in CONF_INFO.values() if v[0] == name), (name,))


NO_TOURNEY = ('ncaaf',)   # conference championship games, not tournaments: no champion, no Postseason
SPORT_WORD = {'ncaab': 'Basketball', 'ncaaf': 'Football', 'ncaabase': 'Baseball'}
FLIP = {'W': 'L', 'L': 'W'}


def esc(s):
    return html_lib.escape(str(s if s is not None else ''), quote=True)


def read_json(path, default=None):
    try:
        with open(path, encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


# ------------------------------------------------------------ the numbers
class Rec:
    """W-L-P (O-U-P) with units over the games with a price."""

    def __init__(self):
        self.w = self.l = self.p = 0
        self.u = 0.0
        self.priced = 0

    def add(self, r, u=None):
        if r in ('W', 'O'):
            self.w += 1
        elif r in ('L', 'U'):
            self.l += 1
        elif r in ('P', 'T'):
            self.p += 1
        else:
            return
        if isinstance(u, (int, float)):
            self.u += u
            self.priced += 1

    @property
    def n(self):
        return self.w + self.l

    @property
    def pct(self):
        return round(100 * self.w / self.n) if self.n else None

    def rec(self, push=True):
        return f'{self.w}-{self.l}' + (f'-{self.p}' if push else '')

    def html(self, push=True):
        """'60% (6-4-0)'; no games, '-'."""
        if not self.n:
            return '-'
        return f'<span class="cf-pct {pct_tone(self.pct)}">{self.pct}%</span> <span class="cf-rec">({self.rec(push)})</span>'


def pct_tone(pct):
    """Rates colored like units (Chris, Dec 7): green above 52%, red below 48%, gold from 48 to 52 (near the 50% line)."""
    return 'pos' if pct > 52 else 'neg' if pct < 48 else 'mid'


def side_res(res, m, side):
    """A team's result in a market: the away side as saved, the home side flipped (totals: as saved)."""
    x = (res or {}).get(m)
    if x in (None, 'NA'):
        return None
    if m == 'tot':
        return x
    return FLIP.get(x, x) if side == 'home' else x


def side_u(res, m, side):
    u = ((res or {}).get('u') or {}).get(m)
    if not u:
        return None
    i = 0 if (m == 'tot' or side == 'away') else 1
    return u[i] if len(u) > i else None


class Season:
    """One season's games for one conference: [(date, game)] finals and the rest."""

    def __init__(self, sp, teams, games, conf):
        self.sp, self.teams, self.conf = sp, teams, conf
        self.members = sorted(s for s, t in teams.items() if t.get('conference') == conf)
        mem = set(self.members)
        # conference games: two of its teams in the regular season (the conference
        # tournament is the Postseason block's; sport.js cfConfGame, the same rule)
        self.all = sorted(((d, g) for d, gs in games.items() for g in gs if g['away'] in mem and g['home'] in mem
                           and not g.get('post') and not TOURNEY_RE.search(g.get('note') or '')),
                          key=lambda x: (x[1].get('start') or '', x[0]))
        self.finals = [(d, g) for d, g in self.all if g.get('state') == 'final' and (g.get('res') or g.get('fr'))]
        self.k1 = sp['segments'][0]['key']
        self.games_all = games

    def seg(self, g, k):
        """A segment's result: the game and 2nd half from the Full Run block (fr), else res."""
        return ((g.get('fr') or {}).get(k) if k in ('game', '2h') else None) or (g.get('res') or {}).get(k)

    def odds(self, g, k):
        # the game and 2nd half from the Full Run block (fo); a game-only sport's (College Baseball) game line is in odds
        return ((g.get('fo') if k in ('game', '2h') else g.get('odds')) or {}).get(k) or (g.get('odds') or {}).get(k) or {}

    def team_rows(self):
        """{team: {gp, su, ats, tot, gats, gtot}} over conference finals."""
        out = {s: {'gp': 0, 'su': Rec(), 'ats': Rec(), 'tot': Rec(), 'gats': Rec(), 'gtot': Rec()} for s in self.members}
        for _, g in self.finals:
            r1, rg = self.seg(g, self.k1), self.seg(g, 'game')
            for side in ('away', 'home'):
                row = out[g[side]]
                row['gp'] += 1
                if rg and rg.get('su'):
                    row['su'].add(side_res(rg, 'su', side), side_u(rg, 'su', side))
                if r1:
                    row['ats'].add(side_res(r1, 'ats', side), side_u(r1, 'ats', side))
                    row['tot'].add(side_res(r1, 'tot', side), side_u(r1, 'tot', side))
                if rg:
                    row['gats'].add(side_res(rg, 'ats', side), side_u(rg, 'ats', side))
                    row['gtot'].add(side_res(rg, 'tot', side), side_u(rg, 'tot', side))
        return out

    def league(self, pool):
        """[(label, market word, Rec)] in these games: home / road / favorite / dog, Over."""
        k1, tag = self.k1, sports.BY_KEY[self.sp['key']]['segments'][0]['tag']
        rows = [(f'Home teams, {tag} spread', Rec()), (f'Road teams, {tag} spread', Rec()),
                (f'{tag} favorites, spread', Rec()), (f'{tag} underdogs, spread', Rec()),
                (f'{tag} Over', Rec()), ('Home teams, game spread', Rec()), ('Game favorites, spread', Rec()),
                ('Game Over', Rec()), ('Home teams, straight up', Rec())]
        R = dict(rows)
        for _, g in pool:
            if g.get('state') != 'final':
                continue
            r1, rg = self.seg(g, k1), self.seg(g, 'game')
            if r1:
                if not g.get('neutral'):
                    R[f'Home teams, {tag} spread'].add(side_res(r1, 'ats', 'home'), side_u(r1, 'ats', 'home'))
                    R[f'Road teams, {tag} spread'].add(side_res(r1, 'ats', 'away'), side_u(r1, 'ats', 'away'))
                line = ((self.odds(g, k1).get('ats') or {}).get('away') or {}).get('line')
                if isinstance(line, (int, float)) and line != 0:
                    fav = 'away' if line < 0 else 'home'
                    dog = 'home' if fav == 'away' else 'away'
                    R[f'{tag} favorites, spread'].add(side_res(r1, 'ats', fav), side_u(r1, 'ats', fav))
                    R[f'{tag} underdogs, spread'].add(side_res(r1, 'ats', dog), side_u(r1, 'ats', dog))
                R[f'{tag} Over'].add(r1.get('tot') if r1.get('tot') != 'NA' else None, side_u(r1, 'tot', 'away'))
            if rg:
                if not g.get('neutral'):
                    R['Home teams, game spread'].add(side_res(rg, 'ats', 'home'), side_u(rg, 'ats', 'home'))
                    R['Home teams, straight up'].add(side_res(rg, 'su', 'home'), side_u(rg, 'su', 'home'))
                line = ((self.odds(g, 'game').get('ats') or {}).get('away') or {}).get('line')
                if isinstance(line, (int, float)) and line != 0:
                    fav = 'away' if line < 0 else 'home'
                    R['Game favorites, spread'].add(side_res(rg, 'ats', fav), side_u(rg, 'ats', fav))
                R['Game Over'].add(rg.get('tot') if rg.get('tot') != 'NA' else None, side_u(rg, 'tot', 'away'))
        return rows

    def streaks(self):
        """[(n, team, label)]: current runs of 3+ in conference games, longest first."""
        k1, tag = self.k1, sports.BY_KEY[self.sp['key']]['segments'][0]['tag']
        seqs = {}
        for _, g in self.finals:
            r1, rg = self.seg(g, k1), self.seg(g, 'game')
            for side in ('away', 'home'):
                s = seqs.setdefault(g[side], {'ats': [], 'tot': [], 'gats': [], 'su': []})
                if r1:
                    s['ats'].append(side_res(r1, 'ats', side))
                    s['tot'].append(side_res(r1, 'tot', side))
                if rg:
                    s['gats'].append(side_res(rg, 'ats', side))
                    s['su'].append(side_res(rg, 'su', side))
        words = {('ats', 'W'): f'{tag} covers', ('ats', 'L'): f'{tag} non-covers', ('tot', 'O'): f'{tag} Overs',
                 ('tot', 'U'): f'{tag} Unders', ('gats', 'W'): 'game covers', ('gats', 'L'): 'game non-covers',
                 ('su', 'W'): 'wins', ('su', 'L'): 'losses'}
        out = []
        for team, s in seqs.items():
            for m, seq in s.items():
                seq = [x for x in seq if x is not None]
                if not seq or seq[-1] not in ('W', 'L', 'O', 'U'):
                    continue
                n = 0
                for x in reversed(seq):
                    if x != seq[-1]:
                        break
                    n += 1
                if n >= 3:
                    out.append((n, team, words[(m, seq[-1])]))
        return sorted(out, key=lambda x: (-x[0], x[1]))

    def upcoming(self, today):
        return [(d, g) for d, g in self.all if g.get('state') == 'pre' and d >= today]

    def rematches(self, today):
        """[(next (date, game), first (date, game))]: upcoming games between two teams that already met in conference play."""
        met = {}
        for d, g in self.finals:
            met.setdefault(frozenset((g['away'], g['home'])), (d, g))
        return [((d, g), met[frozenset((g['away'], g['home']))]) for d, g in self.upcoming(today)
                if frozenset((g['away'], g['home'])) in met]


# ------------------------------------------------------------ the HTML
# The page (Chris, Dec 7 pm), top to bottom: Standings (the Teams index for
# the conference's teams, assets/sport.js data-conf: Conference · All ·
# Non-conference, then the season pills), Matchups, Odds, Streaks, Trends,
# Picks (2 cards each, Chris Dec 9; Picks only when the conference has any; on
# desktop they sit under the Standings table beside Leaders, sport.js
# cfFeatPlace), Postseason (last season's conference tournament). Each "More"
# link opens that index page on the conference (?conf=slug, the dropdown's value).
MATCHUPS, ODDS_N, CARDS = 2, 2, 2


def conf_slug(name):
    """'Big Ten Conference' -> 'big-ten'; assets/sport.js confSlug, the same rule."""
    short = re.sub(r' Conference$', '', name)
    return {'Atlantic Coast': 'acc', 'Southeastern': 'sec', 'Mid-American': 'mac', 'Conference USA': 'cusa'}.get(short) or re.sub(r'[^a-z0-9]+', '-', short.lower()).strip('-')


LAUNCH = {k: _launch(k) for k in POWER}


def block(sec_id, title, body, more_href=None, more_text=''):
    """A section; its heading carries the conference's name ("Big 12 Odds", Chris, Dec 7)."""
    links = f'<div class="fr-links">{front.more_link(more_href, more_text)}</div>' if more_href else ''
    return f'<section class="fr-sec cf-sec" id="{sec_id}"><div class="fr-head"><h2>{esc(title)}</h2></div>{body}{links}</section>'


def empty(text):
    return f'<p class="fr-empty">{esc(text)}</p>'


def none_block(sec_id, title, name, what, href, label):
    """An empty block: 'No SEC streaks available at this time.' and More Streaks (the whole page)."""
    return block(sec_id, title, empty(f'No {name} {what} available at this time.'), href, f'More {label}')


def standings_block(sp, sport, conf, name, members, root):
    """The Teams index's table and Leaders for these teams (drawn by assets/sport.js);
    a plain list of the teams until it loads."""
    plain = ''.join(f'<li>{sport.link(t, sport.badge(t, 22, root) + " " + esc(sport.full_name(t)), root, "cf-team")}</li>' for t in members)
    pills = ('<div class="seg-toggle cf-scope" id="cfScope" role="group" aria-label="Games">'
             + ''.join(f'<button class="seg-btn" type="button" data-cf-scope="{v}" aria-pressed="false">{lbl}</button>'
                       for v, lbl in (('conf', 'Conference'), ('all', 'All'), ('non', 'Non-conference'))) + '</div>')
    return (f'<section class="fr-sec cf-sec" id="standings"><div class="fr-head"><h2>{esc(name)} Standings</h2></div>{pills}'
            f'<div id="sportApp" data-section="teams" data-conf="{esc(conf)}" data-conf-name="{esc(name)}"><ul class="cf-plain">{plain}</ul></div></section>')


def future_games(sport, members, now):
    """[(date, game)] not started yet with one of the conference's teams, in start order."""
    out = [(d, g) for d, g in sport.all_games() if (g['away'] in members or g['home'] in members)
           and g.get('state') not in ('final', 'postponed', 'canceled') and not front.started(g, now)]
    return sorted(out, key=lambda x: (x[1].get('start') or x[0], x[1]['away']))


def matchups_block(sp, sport, members, name, slug, today, now, root):
    need = sports.MIN_BOOKS.get(sport.key)
    xs = [x for x in future_games(sport, members, now) if not need or x[1].get('nb', need) >= need]   # 2+ books (Chris, Dec 9)
    conf = [x for x in xs if x[1]['away'] in members and x[1]['home'] in members]
    pick = (conf or xs)[:MATCHUPS]
    if not pick:
        return none_block('matchups', f'{name} Next Matchups', name, 'matchups', f'{root}{sport.matchups}', 'Matchups')
    body = f'<div class="sl-cards cf-two-up">{"".join(front.slate_card(sport, d, g, today, now, root, show_sport=False, dated=True) for d, g in pick)}</div>'
    return block('matchups', f'{name} Next Conference Matchups' if conf else f'{name} Next Matchups', body,
                 f'{root}{sport.matchups}?conf={slug}', f'More {name} Matchups')


def odds_block(sp, sport, members, name, slug, today, now, root):
    xs = [(d, g) for d, g in future_games(sport, members, now) if front.game_lined(sport, g)][:ODDS_N]
    if not xs:
        return none_block('odds', f'{name} Odds', name, 'odds', f'{root}{sport.odds_page}', 'Odds')
    body = f'<div class="sl-cards">{"".join(front.slate_card(sport, d, g, today, now, root, odds=True, show_sport=False, dated=True) for d, g in xs)}</div>'
    return block('odds', f'{name} Odds', body, f'{root}{sport.odds_page}?conf={slug}', f'More {name} Odds')


def streaks_block(sp, sport, members, name, slug, now_utc, root):
    # the Streaks index's rule (front.streaks_ahead): the coming slate, then every market, then the games after it
    xs = front.streaks_ahead(sport, now_utc, keep=lambda x: x['game'][x['side']] in members, n=CARDS)
    if not xs:
        return none_block('streaks', f'{name} Streaks', name, 'streaks', f'{root}{sports.section_path(sp, "streaks").lstrip("/")}', 'Streaks')
    body = f'<div class="sl-cards">{"".join(front.streak_ix_card(x, now_utc, root) for x in xs)}</div>'
    return block('streaks', f'{name} Streaks', body, f'{root}{sports.section_path(sp, "streaks").lstrip("/")}?conf={slug}', f'More {name} Streaks')


_HOT = {}


def conf_hot(sport, now_utc):
    """{conference slug: {matchup, team}}: scripts/hot_trends.js's Matchup and Team Trends
    for each LAUNCH conference's teams (one Node run a sport); {} if Node fails."""
    if sport.key in _HOT:
        return _HOT[sport.key]
    import subprocess
    import tempfile
    teams = sport.doc.get('teams') or {}
    groups = {slug: [t for t, x in teams.items() if x.get('conference') == conf] for slug, _, conf in LAUNCH.get(sport.key, [])}
    inp = {'sports': [{'sport': sport.key, 'slug': sport.sp['slug'], 'label': sport.label, 'weekly': sport.weekly,
                       'today': now_utc.astimezone(front.ET).date().isoformat(), 'now': int(now_utc.timestamp() * 1000),
                       'dataFile': os.path.join(ROOT, sport.sp['slug'], 'data.json'), 'groups': groups}]}
    got = {}
    try:
        with tempfile.TemporaryDirectory() as tmp:
            src, dst = os.path.join(tmp, 'in.json'), os.path.join(tmp, 'out.json')
            with open(src, 'w', encoding='utf-8') as f:
                json.dump(inp, f)
            run = subprocess.run(['node', os.path.join(ROOT, 'scripts', 'hot_trends.js'), src, dst], capture_output=True, text=True)
            if run.returncode:
                print(f'conference trends: {run.stderr[-500:]}')
            got = ((read_json(dst, {}) or {}).get(sport.key) or {}).get('groups') or {}
    except Exception as e:   # the block says there are none
        print(f'conference trends skipped: {e}')
    _HOT[sport.key] = got
    return got


def trends_block(sp, sport, members, name, slug, now_utc, root):
    """Matchup and Team Trends (the Trends page's cards) for the conference's games."""
    got = conf_hot(sport, now_utc).get(slug) or {}
    picks = {sport.key: {'matchup': got.get('matchup') or [], 'team': got.get('team') or []}}
    body = front.hot3_pane({sport.key: sport}, picks, now_utc, root, False, league=[], n=CARDS)
    if not body:
        return none_block('trends', f'{name} Trends', name, 'trends', f'{root}{sport.trends_page}', 'Trends')
    return block('trends', f'{name} Trends', body, f'{root}{sport.trends_page}?conf={slug}', f'More {name} Trends')


def picks_block(sp, sport, members, name, now_utc, root):
    """Today's Picks for the conference's games; no picks, no block."""
    if not sports.PICKS_LIVE:
        return ''
    import picks_pages
    import picks_v2
    log = read_json(picks_v2.log_path(), {}) or {}
    leans = [p for p in picks_pages.todays(log, now_utc, {sport.key: sport}).get(sport.key) or []
             if p.get('away') in members or p.get('home') in members]
    xs = picks_pages.index_leans(leans, now_utc)[:CARDS]
    if not xs:
        return ''
    cards = ''.join(picks_pages.card(sport, p, root, lead=picks_pages.row_lead(t, p)) for t, p in xs)
    picks_pages.save_bodies(picks_pages.ROOT)
    return (f'<section class="fr-sec cf-sec" id="picks" data-pk-src="{root}picks/cards.json"><div class="fr-head"><h2>{esc(name)} Picks</h2></div>'
            f'<div class="tr-cards pk-cards">{cards}</div><div class="fr-links">{front.more_link(root + sports.picks_path(sp).lstrip("/"), f"More {esc(sport.label)} Picks")}</div></section>')


def tourney_games(games, name):
    """Last season's conference tournament: the games whose note names it ("Big Ten Tournament - Final")."""
    tag = re.compile('(' + '|'.join(re.escape(n) for n in tourney_names(name)) + r') (Tournament|Championship)( - |$)')   # baseball's double elimination: often no round
    return sorted(((d, g) for d, gs in games.items() for g in gs if tag.search(g.get('note') or '')),
                  key=lambda x: (x[1].get('start') or x[0]))


def fav_side(o, m):
    """The favorite ('away' / 'home') in a segment's spread or moneyline, else None."""
    if m == 'ats':
        a = (o.get('ats') or {}).get('away') or {}
        return None if not isinstance(a.get('line'), (int, float)) else ('away' if a['line'] <= 0 else 'home')
    ml = o.get('ml') or {}
    a, h = ml.get('away'), ml.get('home')
    if not isinstance(a, (int, float)) or not isinstance(h, (int, float)) or a == h:
        return None
    return 'away' if a < h else 'home'


def result_cell(S, g, k, m, label):
    """The segment's winner, as the game log shows a result (Chris, Dec 7: no words):
    ML 'SJU -125' (a tied segment: 'Tie'), Spread 'SJU +2' (the team that covered, at
    its line; 'Push'), O/U 'O 64.5' / 'U 64.5' warm / purple."""
    r = S.seg(g, k) or {}
    o = S.odds(g, k)
    code = S.sport.code
    if m == 'tot':
        t = o.get('total') or {}
        if not isinstance(t.get('line'), (int, float)) or r.get('tot') not in ('O', 'U', 'P'):
            return f'<td data-label="{label}" class="cf-res-na">-</td>'
        cls = {'O': 'res-over', 'U': 'res-under', 'P': 'res-push'}[r['tot']]
        word = {'O': 'O', 'U': 'U', 'P': 'Push'}[r['tot']]
        return f'<td data-label="{label}" class="cf-res"><span class="cf-chip {cls}">{word} {t["line"]:g}</span></td>'
    if m == 'ats':
        a = (o.get('ats') or {}).get('away') or {}
        res = r.get('ats')
        if not isinstance(a.get('line'), (int, float)) or res not in ('W', 'L', 'P'):
            return f'<td data-label="{label}" class="cf-res-na">-</td>'
        if res == 'P':
            return f'<td data-label="{label}" class="cf-res"><span class="cf-chip res-push">Push</span></td>'
        side = 'away' if res == 'W' else 'home'
        line = a['line'] if side == 'away' else -a['line']
        return f'<td data-label="{label}" class="cf-res"><span class="cf-chip cf-chip-n">{esc(code(g[side]))} {line:+g}</span></td>'
    sc = r.get('sc') or ([g.get('as'), g.get('hs')] if k == 'game' else None)
    if not sc or None in sc[:2]:
        return f'<td data-label="{label}" class="cf-res-na">-</td>'
    if sc[0] == sc[1]:
        return f'<td data-label="{label}" class="cf-res"><span class="cf-chip res-push">Tie</span></td>'
    side = 'away' if sc[0] > sc[1] else 'home'
    price = (o.get('ml') or {}).get(side)
    p = f' {front.price_txt(price)}' if isinstance(price, (int, float)) else ''
    return f'<td data-label="{label}" class="cf-res"><span class="cf-chip cf-chip-n">{esc(code(g[side]))}{p}</span></td>'


def side_score(sport, slug, pts, won, root):
    cls = 'cf-gl-w' if won else 'cf-gl-l'
    return f'<span class="cf-gl-t {cls}">{sport.badge(slug, 18, root)}<span>{esc(sport.code(slug))}</span><span>{pts}</span></span>'


PS_SEGS = (('1h', '1st Half'), ('game', 'Game'), ('2h', '2nd Half'))
PS_JS = """<script>
(function() {
  var box = document.getElementById('postseason');
  if (!box) return;
  box.addEventListener('click', function(e) {
    var b = e.target.closest('[data-ps-seg], [data-ps-season]');
    if (!b) return;
    var kind = b.hasAttribute('data-ps-seg') ? 'seg' : 'season', v = b.getAttribute('data-ps-' + kind);
    box.querySelectorAll('[data-ps-' + kind + ']').forEach(function(x) { x.setAttribute('aria-pressed', String(x.getAttribute('data-ps-' + kind) === v)); });
    if (kind === 'season') box.querySelectorAll('[data-ps-in]').forEach(function(x) { x.hidden = x.getAttribute('data-ps-in') !== v; });
    else box.querySelectorAll('[data-ps-pane]').forEach(function(x) { x.hidden = x.getAttribute('data-ps-pane') !== v; });
  });
})();
</script>"""


def past_seasons(sp, doc, done=False):
    """[(label, games)]: every archived season (history files), newest first. done:
    the current season first when it's over (off-season; College Baseball, Chris Dec 8,
    shows 2026 only, so its conference tournaments come from this season's data)."""
    out = []
    if done and not sports.in_season(sp) and doc.get('games'):
        out.append((doc.get('seasonLabel') or str(doc.get('season')), doc['games']))
    for a in sorted(doc.get('archives') or [], key=lambda x: -(x.get('season') or 0)):
        if a.get('season') == doc.get('season'):
            continue
        h = read_json(os.path.join(ROOT, sp['slug'], a['file']), {}) or {}
        g = h.get('games') or {}
        if isinstance(g, dict) and g:
            out.append((a.get('label') or h.get('seasonLabel') or str(a.get('season')), g))
    return out


def tally(S, xs, k, champ, champ_name):
    """The tournament in a segment (Chris, Dec 7): Favorites-Underdogs ATS, Favorites-Underdogs
    ML, Over-Under, then the champion's record."""
    ats, ml, tot, c = Rec(), Rec(), Rec(), Rec()
    for _, g in xs:
        r, o = S.seg(g, k) or {}, S.odds(g, k)
        f = fav_side(o, 'ats')
        if f:
            ats.add(side_res(r, 'ats', f))
        f = fav_side(o, 'ml')
        if f:
            ml.add(side_res(r, 'su', f))
        if (o.get('total') or {}).get('line') is not None:
            tot.add(r.get('tot') if r.get('tot') != 'NA' else None)
        if champ in (g['away'], g['home']):
            side = 'away' if g['away'] == champ else 'home'
            c.add(side_res(r, 'su', side))

    def rec(x):
        return (f'{x.w}-{x.l}' + (f'-{x.p}' if x.p else '')) if x.n or x.p else '-'
    rows = [('Favorites-Underdogs ' + ('RL' if S.sp['key'] in sports.BASEBALL_WORDS else 'ATS'), rec(ats)), ('Favorites-Underdogs ML', rec(ml)), ('Over-Under', rec(tot))]
    if champ:
        rows.append((f'{champ_name} record', rec(c)))
    return ''.join(f'<div><dt>{esc(a)}</dt><dd>{esc(b)}</dd></div>' for a, b in rows)


def tourney_html(sp, sport, doc, label, games, name, conf, segs, first, root):
    """One season's tournament: the champion with its tallies, then the game log, a pane per segment."""
    xs = [(d, g) for d, g in tourney_games(games, name) if g.get('state') == 'final' and g.get('as') is not None]
    if not xs:
        return ''
    S = Season(sp, doc.get('teams') or {}, games, conf)
    S.sport = sport
    final = next(((d, g) for d, g in reversed(xs) if re.search(r'(Final|Championship)$', g.get('note') or '')), None)
    c = lose = None
    if final:
        g = final[1]
        win = 'away' if g['as'] > g['hs'] else 'home'
        c, lose = g[win], g['home' if win == 'away' else 'away']
    tallies = ''.join(f'<dl class="cf-champ-run" data-ps-pane="{k}"{"" if k == first else " hidden"} aria-label="{esc(lbl)} tally">{tally(S, xs, k, c, sport.full_name(c) if c else '')}</dl>'
                      for k, lbl in segs)
    champ = ''
    if c:
        g = final[1]
        champ = (f'<div class="st-card cf-champ"><div class="cf-champ-top">{sport.link(c, sport.badge(c, 64, root), root, "cf-champ-logo")}'
                 f'<div class="cf-champ-c"><p class="cf-champ-l">{esc(label)} {esc(name)} Tournament champion</p>'
                 f'<p class="cf-champ-n">{sport.link(c, esc(sport.full_name(c)), root, "cf-team")}</p>'
                 f'<p class="cf-champ-s">Beat {esc(sport.full_name(lose))} {max(g["as"], g["hs"])}-{min(g["as"], g["hs"])} in the final</p></div>'
                 f'<span class="cf-champ-cf">{conf_logo(conf_slug(conf), name, 48, root)}</span></div>{tallies}</div>')
    panes = ''
    for k, lbl in segs:
        rows = ''
        for d, g in reversed(xs):
            rnd = re.sub(r'^.*?(Tournament|Championship)( - |$)', '', g.get('note') or '') or 'Game'
            when = datetime.fromisoformat(d).strftime('%b %-d')
            # the Score column is the pane's own score (Chris, Dec 9): 1st Half the 1st-half score,
            # Game the final, 2nd Half the 2nd-half score; the segment's winner bright, a tie both bright
            r = S.seg(g, k) or {}
            sc = [g['as'], g['hs']] if k == 'game' else (r.get('sc') or [None, None])[:2]
            if None in sc:
                score = '<span class="cf-gl-sc cf-at">-</span>'
            else:
                aw, hw = sc[0] >= sc[1], sc[1] >= sc[0]
                score = (f'<span class="cf-gl-sc">{side_score(sport, g["away"], sc[0], aw, root)}<span class="cf-at">vs</span>'
                         f'{side_score(sport, g["home"], sc[1], hw, root)}</span>')
            fin = ' cf-gl-final' if re.search(r'(Final|Championship)$', g.get('note') or '') else ''
            rows += (f'<tr class="cf-gl-row{fin}"><th scope="row"><span class="cf-gl-d">{esc(when)}</span><span class="cf-gl-r">{esc(rnd)}</span></th>'
                     f'<td data-label="Score" class="cf-gl-g">{score}</td>{result_cell(S, g, k, "ml", "ML")}'
                     f'{result_cell(S, g, k, "ats", ("Run Line" if sp["key"] in sports.BASEBALL_WORDS else "Spread"))}{result_cell(S, g, k, "tot", "O/U")}</tr>')
        head = ('<tr><th scope="col">Round</th><th scope="col">Score</th><th scope="col">ML</th>'
                f'<th scope="col">{esc(("Run Line" if sp["key"] in sports.BASEBALL_WORDS else "Spread"))}</th><th scope="col">O/U</th></tr>')
        cols = '<colgroup><col class="cf-c-r"><col class="cf-c-g"><col><col><col></colgroup>'
        panes += (f'<div data-ps-pane="{k}"{"" if k == first else " hidden"}><table class="cf-tbl cf-gl">{cols}<thead>{head}</thead><tbody>{rows}</tbody></table></div>')
    return (champ + '<!--ps-segs-->' + f'<div class="st-card cf-card"><div class="st-head"><h4>{esc(label)} {esc(name)} Tournament</h4></div>{panes}'
            f'<p class="cf-note">Each cell: the team that won the segment (ML, at its price) and covered it ({"Run Line" if sp["key"] in sports.BASEBALL_WORDS else "Spread"}, at its line); '
            'O/U warm for Over, purple for Under. Closing lines; every game at a neutral site.</p></div>')


def postseason_block(sp, sport, doc, name, conf, root):
    """Every archived season's conference tournament (Chris, Dec 7): a season pill row and
    1st Half | Game | 2nd Half tabs; the champion with the tournament's tally in that
    segment (favorites ATS and ML, Overs, the champion's run), then every game: the final
    score (winner bright, loser muted), the segment's score, and its spread, total and
    moneyline colored by result. Every game is "vs": the Power 5 tournaments are at neutral
    sites, whatever the feed says."""
    if sp['key'] in NO_TOURNEY:
        return ''
    past = past_seasons(sp, doc, done=True)
    S0 = Season(sp, doc.get('teams') or {}, {}, conf)
    segs = [(k, lbl) for k, lbl in PS_SEGS if any(S0.odds(g, k) for _, games in past for _, g in tourney_games(games, name))]
    if not segs:
        return ''
    first = segs[0][0]
    blocks = [(lbl, tourney_html(sp, sport, doc, lbl, games, name, conf, segs, first, root)) for lbl, games in past]
    blocks = [(lbl, h) for lbl, h in blocks if h]
    if not blocks:
        return ''
    seasons_row = ('<div class="seg-toggle cf-ps-row" role="group" aria-label="Season">' + ''.join(
        f'<button class="seg-btn" type="button" data-ps-season="{esc(lbl)}" aria-pressed="{str(i == 0).lower()}">{esc(lbl)}</button>'
        for i, (lbl, _) in enumerate(blocks)) + '</div>') if len(blocks) > 1 else ''
    seg_row = ('<div class="seg-toggle cf-ps-row" role="group" aria-label="Segment">' + ''.join(
        f'<button class="seg-btn" type="button" data-ps-seg="{k}" aria-pressed="{str(k == first).lower()}">{esc(lbl)}</button>' for k, lbl in segs) + '</div>')
    # the season pills on top; the segment pills under the champion card, over the game log (Chris, Dec 7)
    body = ''.join(f'<div data-ps-in="{esc(lbl)}"{"" if i == 0 else " hidden"}>{h.replace("<!--ps-segs-->", f"<div class=\"cf-ps-ctrl\">{seg_row}</div>")}</div>'
                   for i, (lbl, h) in enumerate(blocks))
    top = f'<div class="cf-ps-ctrl">{seasons_row}</div>' if seasons_row else ''
    return block('postseason', f'{name} Postseason', top + body) + PS_JS


def conf_logo(slug, name, size, root):
    """The conference's logo (assets/logos/conf/, scripts/fetch_sport_logos.py), else
    its short name on a title-bar chip. A logo with no dark version sits on a light
    plate in dark mode, so the navy ones (ACC, SEC) still read."""
    img = icons.team_logo('conf', slug, size, root=root, alt=f'{name} logo')
    if not img:
        return f'<span class="cf-logo cf-logo-txt" style="width:{size}px;height:{size}px" aria-hidden="true">{esc(name)}</span>'
    plate = '' if icons.logo_index('conf').get(slug, {}).get('dark') else ' cf-plate'
    return f'<span class="cf-logo{plate}">{img}</span>'


GROUP_JS = """<script>
(function() {
  var sel = document.getElementById('cfGroup');
  if (!sel) return;
  var shown = 0;
  // The conferences cards (Chris, Dec 8): two rows, then More for two more; phones 10 at a time
  function page() {
    var grid = document.querySelector('.cf-ixs');
    if (!grid) return;
    var cards = [].slice.call(grid.querySelectorAll('.cf-ix')).filter(function(c) { return !c.hasAttribute('data-out'); });
    var cols = (getComputedStyle(grid).gridTemplateColumns || '').split(' ').filter(Boolean).length || 1;
    var step = window.matchMedia('(max-width: 640px)').matches ? 10 : cols * 2;
    if (!shown) shown = step;
    cards.forEach(function(c, i) { c.hidden = i >= shown; });
    var more = document.getElementById('cfIxMore');
    if (!more) {
      more = document.createElement('div'); more.className = 'fr-links'; more.id = 'cfIxMore';
      more.innerHTML = '<button type="button" class="seg-btn">More conferences</button>';
      grid.parentNode.insertBefore(more, grid.nextSibling);
      more.querySelector('button').onclick = function() { shown += step; page(); };
    }
    more.hidden = cards.length <= shown;
  }
  function apply() {
    var v = sel.value;
    document.querySelectorAll('[data-cfg]').forEach(function(x) {
      var out = !!v && x.getAttribute('data-cfg') !== v;
      if (x.classList.contains('cf-ix')) { if (out) x.setAttribute('data-out', ''); else x.removeAttribute('data-out'); }
      x.hidden = out;
    });
    shown = 0; page();
    document.querySelectorAll('.cf-lead tbody').forEach(function(tb) {   // the ranks count the rows shown
      var i = 0;
      tb.querySelectorAll('tr').forEach(function(tr) { if (!tr.hidden) { var rk = tr.querySelector('.cf-lead-rk'); if (rk) rk.textContent = ++i; } });
    });
  }
  sel.addEventListener('change', apply);
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', apply); else apply();   // the cards and Leaders come after this script
})();
</script>"""


def group_pick(sp):
    """The index page's group dropdown (Chris, Dec 8): All conferences (the power group's cards
    first, two rows then More) · Power 5 · Mid-Majors (football Power 4 · Group of 6, baseball
    Power 4 · Mid-Majors)."""
    a, b = GROUPS[sp['key']]
    return (f'<div class="cf-nav cf-grp"><select class="conf-select" id="cfGroup" aria-label="Conference group">'
            f'<option value="">All conferences</option><option value="power">{esc(a)}</option><option value="mid">{esc(b)}</option>'
            f'</select></div>' + GROUP_JS)


def conf_nav(sp, cur, root):
    """The conference picker at the top (Chris, Dec 7: a dropdown, not the logo pills): All
    conferences, then each conference page; picking one opens it."""
    opts = f'<option value="{root}{sp["slug"]}/conferences/"{" selected" if cur is None else ""}>All conferences</option>'
    for g, label in zip(('power', 'mid'), GROUPS[sp['key']]):   # Power 5 / Mid-Majors... (Chris, Dec 8)
        opts += f'<optgroup label="{esc(label)}">' + ''.join(
            f'<option value="{root}{sp["slug"]}/conferences/{s}/"{" selected" if s == cur else ""}>{esc(name)}</option>'
            for s, name, c in LAUNCH[sp['key']] if group_of(sp, c) == g) + '</optgroup>'
    return (f'<div class="cf-nav"><select class="conf-select cf-pick" aria-label="Conference" '
            f'onchange="if (this.value) location.href = this.value">{opts}</select></div>')


def seasons_of(sp):
    """[(label, games, this)]: this season (data.json) and last (the first history archive)."""
    doc = read_json(os.path.join(ROOT, sp['slug'], 'data.json'), {}) or {}
    out = [(doc.get('seasonLabel') or 'this season', doc.get('games') or {}, True)]
    for a in doc.get('archives') or []:
        if a.get('season') == doc.get('season'):
            continue
        h = read_json(os.path.join(ROOT, sp['slug'], a['file']), {}) or {}
        g = h.get('games') or {}
        if isinstance(g, dict) and g:
            out.append((a.get('label') or h.get('seasonLabel') or 'last season', g, False))
            break
    return doc, out


# --------------------------------------------------------------- About
# Chris, Dec 7: a breakdown of each conference (content/conferences/{sport}/{slug}.md,
# written once and checked: members, realignment, the last title game, playoff teams;
# {{count}} and {{states}} filled from the teams file), then the live numbers the build
# writes (the best teams in the first segment's markets, non-conference play, the last
# title game, the biggest win), then an FAQ from the same numbers (FAQPage data).
STATES = os.path.join(ROOT, 'content', 'conferences', 'states.json')
SEG_NAME = {'1q': '1st Quarter', '1h': '1st Half', '1p': '1st Period', 'game': 'game'}


def states_line(members):
    """'Texas (4), California (2), Utah' : each state with more than one school counted."""
    st = read_json(STATES, {}) or {}
    n = {}
    for t in members:
        if st.get(t):
            n[st[t]] = n.get(st[t], 0) + 1
    return ', '.join(f'{k} ({v})' if v > 1 else k for k, v in sorted(n.items(), key=lambda x: (-x[1], x[0])))


def breakdown(sp, slug, members):
    path = os.path.join(ROOT, 'content', 'conferences', sp['key'], f'{slug}.md')
    try:
        with open(path, encoding='utf-8') as f:
            md = f.read().strip()
    except OSError:
        return ''
    return md.replace('{{count}}', str(len(members))).replace('{{states}}', states_line(members))


FULL_CONF = {'Metro Conference': 'Metro Atlantic Athletic Conference'}   # display name for basketball's MAAC label


def ncaa_games(sp, games, members):
    """The NCAA tournament games its teams played that season: [(date, game)]."""
    tag = re.compile(r"NCAA|College World Series")
    return sorted(((d, g) for d, gs in games.items() for g in gs
                   if g.get('state') == 'final' and g.get('as') is not None and tag.search(g.get('note') or '')
                   and (g['away'] in members or g['home'] in members)), key=lambda x: x[0])


def auto_breakdown(sp, sport, doc, slug, name, conf, members, past, nr, rank):
    """A written breakdown for a conference with no content file (Chris, Dec 8: 200+ words on every
    College Basketball and College Baseball conference page), all from the data: the members,
    last season's conference play and tournament, the NCAA run, and how to bet the league."""
    word = SPORT_WORD.get(sp['key'], sp['label']).lower()
    full = FULL_CONF.get(conf, conf)
    short = lambda t: sport.full_name(t)
    mem = sorted(members, key=short)
    baseball = sp['key'] in sports.BASEBALL_WORDS
    k1 = sp['segments'][0]['key']
    seg = 'game' if k1 == 'game' else SEG_NAME.get(k1, sp['segments'][0]['label'])
    line_word = 'run line' if baseball else 'spread'
    out = []
    names = ', '.join(short(t) for t in mem[:-1]) + (f' and {short(mem[-1])}' if len(mem) > 1 else short(mem[0]) if mem else '')
    st = states_line(members)
    out.append(f'The {full}{"" if full.startswith("The ") else ""} ({name}) has {len(mem)} {word} programs on Run To Your Bets: {names}.'
               + (f' Its schools are in {st}.' if st else '')
               + f' Every {name} game is tracked with its closing line, so each team\'s record against the {line_word}, on the moneyline and on the total'
               + ('' if baseball else f' in the {seg} and the full game') + ' is graded the same way.')
    # last completed season: conference play
    if past:
        lbl, pg = past[0]
        teams = doc.get('teams') or {}
        cr = leader_rows(sp, teams, pg, k1, 'conf').get(slug) or {}
        bits = []
        if cr.get('hsu') and cr['hsu'].n:
            bits.append(f'home teams won {cr["hsu"].pct}% of {name} conference games ({cr["hsu"].rec(False)})')
        if cr.get('fav') and cr['fav'].n:
            bits.append(f'favorites covered the {seg + " " if not baseball else ""}{line_word} {cr["fav"].pct}% of the time ({cr["fav"].rec()})')
        if cr.get('over') and cr['over'].n:
            bits.append(f'the {seg + " " if not baseball else ""}total went Over {cr["over"].pct}% ({cr["over"].rec(False)})')
        if bits:
            out.append(f'In {lbl} conference play, ' + ', '.join(bits[:-1]) + (', and ' if len(bits) > 1 else '') + bits[-1] + '.')
        ch = champion(pg, name)
        xs = [(d, g) for d, g in tourney_games(pg, name) if g.get('state') == 'final']
        if ch:
            out.append(f'{short(ch[0])} won the {lbl} {name} Tournament, beating {short(ch[1])} {ch[2]} in the final'
                       + (f', in a {len(xs)}-game bracket' if len(xs) > 2 else '') + '.')
        nc = ncaa_games(sp, pg, members)
        if nc:
            rec = {}
            for _, g in nc:
                for side in ('away', 'home'):
                    t = g[side]
                    if t in members:
                        won = (g['as'] > g['hs']) == (side == 'away')
                        rec.setdefault(t, [0, 0])[0 if won else 1] += 1
            w, l = sum(v[0] for v in rec.values()), sum(v[1] for v in rec.values())
            best = max(rec.items(), key=lambda x: (x[1][0], -x[1][1]))
            tourney = 'NCAA Tournament' if not baseball else 'NCAA tournament (regionals, super regionals and the College World Series)'
            if len(rec) == 1:
                out.append(f'{short(best[0])} was the {name}\'s only team in the {lbl} {tourney} and went {best[1][0]}-{best[1][1]}.')
            else:
                out.append(f'{len(rec)} {name} teams played in the {lbl} {tourney}, going {w}-{l} together; '
                           f'{short(best[0])} went furthest at {best[1][0]}-{best[1][1]}.')
    # this season against other conferences
    if nr.get('ats') and nr['ats'].n:
        out.append(f'In {doc.get("seasonLabel") or "this season"}, {name} teams are {nr["su"].rec(False)} straight up and {nr["ats"].rec()} against the {seg + " " if not baseball else ""}{line_word} '
                   f'in non-conference games' + (f', No. {rank} of {len(LAUNCH[sp["key"]])} conferences on Run To Your Bets' if rank else '') + '.')
    # how to bet the league
    if baseball:
        lined = sum(1 for gs in (doc.get('games') or {}).values() for g in gs
                    if (g['away'] in members or g['home'] in members) and ((g.get('odds') or {}).get('game') or {}).get('ml'))
        alln = sum(1 for gs in (doc.get('games') or {}).values() for g in gs if g['away'] in members or g['home'] in members)
        out.append(f'{name} baseball runs on weekend series: three games against one opponent, usually Friday to Sunday, plus a midweek '
                   f'non-conference game. Sportsbooks post the moneyline, run line and total for most weekend conference games'
                   + (f'; {round(100 * lined / alln)}% of {name} games this season had a line' if alln else '')
                   + '. The run line is often -1.5, but it moves to -2.5 or more when the gap between the teams is big, so check the number before you compare records.')
    else:
        out.append(f'Conference play tightens {name} lines: teams know each other, and home court matters more than it does in November. '
                   f'Run To Your Bets tracks the {seg} spread, total and moneyline next to the full game for every {name} game, '
                   f'so you can see which teams start fast and which close, and whether the {seg} or the game is the better bet.')
    return '\n\n'.join(out)


def team_recs(sp, games, members, k):
    """{team: {'ats', 'over', 'ml'}: Rec} over every graded game this season, segment k."""
    S = Season(sp, {}, {}, None)
    out = {t: {'ats': Rec(), 'over': Rec(), 'ml': Rec()} for t in members}
    for gs in games.values():
        for g in gs:
            if g.get('state') != 'final':
                continue
            r, o = S.seg(g, k), S.odds(g, k)
            if not r:
                continue
            for side in ('away', 'home'):
                t = g[side]
                if t not in out:
                    continue
                out[t]['ats'].add(side_res(r, 'ats', side), side_u(r, 'ats', side))
                if (o.get('total') or {}).get('line') is not None:
                    out[t]['over'].add(r.get('tot') if r.get('tot') != 'NA' else None)
                out[t]['ml'].add(side_res(r, 'su', side), side_u(r, 'su', side))
    return out


def best_of(recs, m, minimum):
    xs = [(t, r[m]) for t, r in recs.items() if r[m].n >= minimum]
    return max(xs, key=lambda x: (x[1].w / x[1].n, x[1].n)) if xs else None


def title_game(games, members, name, conf):
    """Football's latest conference title game ("SEC Championship", "Conference USA Championship"): (date, game) or None."""
    names = {name, conf, re.sub(r' Conference$', '', conf)}
    xs = [(d, g) for d, gs in games.items() for g in gs
          if g.get('state') == 'final' and g.get('as') is not None and g['away'] in members and g['home'] in members
          and re.search(r'Championship$', g.get('note') or '') and any(n in (g.get('note') or '') for n in names)]
    return max(xs, key=lambda x: x[0]) if xs else None


def about_md(sp, sport, doc, slug, name, conf, members):
    """The About block's Markdown and its FAQ (the FAQ is part of the Markdown)."""
    word = SPORT_WORD.get(sp['key'], sp['label'])
    k1 = sp['segments'][0]['key']
    seg = SEG_NAME.get(k1, sp['segments'][0]['label'])
    games = doc.get('games') or {}
    code = sport.full_name
    # College Baseball (game markets only): "the run line", "Over", "wins most", never "the game spread"
    gm = sp['key'] in sports.GAME_ONLY
    sprd = 'run line' if sp['key'] in sports.BASEBALL_WORDS else f'{seg} spread'
    tot_w = 'Over' if gm else f'{seg} Over'
    win_w = 'Wins most' if gm else f'Wins the {seg} most'
    minimum = 5 if sp.get('schedule') == 'week' else 8
    recs = team_recs(sp, games, members, k1)
    ats, over, ml = best_of(recs, 'ats', minimum), best_of(recs, 'over', minimum), best_of(recs, 'ml', minimum)
    teams = doc.get('teams') or {}
    non = leader_rows(sp, teams, games, k1, 'non')
    conf_rows = leader_rows(sp, teams, games, k1, 'conf')
    order = sorted(LAUNCH[sp['key']], key=lambda x: -(non[x[0]]['ats'].pct if non[x[0]]['ats'].n else -1))
    rank = next((i + 1 for i, x in enumerate(order) if x[0] == slug), None)
    nr, cr = non[slug], conf_rows[slug]
    tg = title_game(games, members, name, conf) if sp['key'] in NO_TOURNEY else None
    past = past_seasons(sp, doc, done=True) if sp['key'] not in NO_TOURNEY else []
    ch = champion(past[0][1], name) if past else None   # basketball: last season's conference tournament
    big = None
    for d, gs in games.items():
        for g in gs:
            if g.get('state') != 'final' or g.get('as') is None:
                continue
            for side, opp in (('away', 'home'), ('home', 'away')):
                if g[side] in members and g[opp] in teams:   # a Division I opponent (not a 131-47 exhibition)
                    m = (g['as'] - g['hs']) * (1 if side == 'away' else -1)
                    if m > 0 and (big is None or m > big[0]):
                        big = (m, d, g, side, opp)

    def link(t):
        return f'[{code(t)}](/{sp["slug"]}/teams/{t}/)'
    lines = []
    if ats:
        lines.append(f'- **Best {sprd} team:** {link(ats[0])}, {ats[1].pct}% ({ats[1].rec()})')
    if over:
        lines.append(f'- **Best {tot_w} team:** {link(over[0])}, Overs {over[1].pct}% of the time ({over[1].rec(False)})')
    if ml:
        lines.append(f'- **{win_w}:** {link(ml[0])}, {ml[1].pct}% ({ml[1].rec(False)})')
    if nr['ats'].n:
        lines.append(f'- **Against other conferences:** {nr["ats"].pct}% against the {sprd} ({nr["ats"].rec()})'
                     + (f', No. {rank} of the {len(LAUNCH[sp["key"]])} conferences here' if rank else '')
                     + (f'; Overs {nr["over"].pct}% ({nr["over"].rec(False)})' if nr['over'].n else ''))
    if tg:
        d, g = tg
        w, l = ('away', 'home') if g['as'] > g['hs'] else ('home', 'away')
        lines.append(f'- **Last title game:** {link(g[w])} beat {link(g[l])} {max(g["as"], g["hs"])}-{min(g["as"], g["hs"])} '
                     f'({datetime.fromisoformat(d).strftime("%b %-d, %Y")})')
    if ch:
        lines.append(f'- **{past[0][0]} {name} Tournament champion:** {link(ch[0])}, {ch[2]} over {code(ch[1])} in the final')
    if big:
        m, d, g, side, opp = big
        lines.append(f'- **Biggest win:** {link(g[side])} {max(g["as"], g["hs"])}-{min(g["as"], g["hs"])} over {code(g[opp])} '
                     f'({datetime.fromisoformat(d).strftime("%b %-d")})')
    season = doc.get('seasonLabel') or 'this season'
    md = f'## About {name} {word} betting\n\n'
    bd = breakdown(sp, slug, members) or (auto_breakdown(sp, sport, doc, slug, name, conf, members, past_seasons(sp, doc, done=True), nr, rank)
                                           if sp['key'] not in NO_TOURNEY else '')
    if bd:
        md += bd + '\n\n'
    if lines:
        md += f'### {name} by the numbers, {season}\n\n' + '\n'.join(lines) + '\n\n'
    md += (f'### How to read this page\n\nStandings is the Teams index for all {len(members)} {name} teams: pick a segment, a market and '
           f'Home or Away, and switch between conference games, all games and non-conference games. Under it: the next {name} matchups, '
           f'the best prices, current streaks and trends, each with a link to the full page for {name} teams. Records are graded '
           'at the closing line; pushes count in the record, not the %.\n\n')
    md += f'## More {word} conferences\n\n' + ' · '.join(f'[{n}](/{sp["slug"]}/conferences/{s}/)' for s, n, _ in LAUNCH[sp['key']] if s != slug) + '\n\n'
    faq = []
    if ats:
        faq.append((f'Which {name} team covers the {sprd} most?',
                    f'{code(ats[0])}, at {ats[1].pct}% ({ats[1].rec()}) against the {sprd} in {season}.'))
    o = cr['over'] if cr['over'].n else nr['over']
    if o.n:
        faq.append((f'Do {name} games go Over the {"" if gm else seg + " "}total?',
                    f'{name} {"conference" if cr["over"].n else "non-conference"} games have gone Over the {"" if gm else seg + " "}total {o.pct}% of the time ({o.rec(False)}) in {season}.'))
    if nr['ats'].n:
        faq.append((f'How does the {name} do against other conferences?',
                    f'{name} teams are {nr["ats"].rec()} ({nr["ats"].pct}%) against the {sprd} in non-conference games in {season}'
                    + (f', No. {rank} of the {len(LAUNCH[sp["key"]])} conferences on Run To Your Bets.' if rank else '.')))
    if tg:
        d, g = tg
        w, l = ('away', 'home') if g['as'] > g['hs'] else ('home', 'away')
        faq.append((f'Who won the last {name} Championship Game?',
                    f'{code(g[w])} beat {code(g[l])} {max(g["as"], g["hs"])}-{min(g["as"], g["hs"])} on {datetime.fromisoformat(d).strftime("%B %-d, %Y")}.'))
    if ch:
        faq.append((f'Who won the last {name} Tournament?', f'{code(ch[0])} beat {code(ch[1])} {ch[2]} in the {past[0][0]} {name} Tournament final.'))
    if faq:
        md += '## FAQ\n\n' + '\n\n'.join(f'### {q}\n\n{a}' for q, a in faq) + '\n'
    return md


def about_block(sp, sport, doc, slug, name, conf, members):
    import seo_text
    md = about_md(sp, sport, doc, slug, name, conf, members)
    root = '../' * (len(sp['slug'].split('/')) + 2)
    return seo_text.about_html(md, root, {}) + seo_text.ld(seo_text.faq_graph(md))


def conf_page(sp, sport, doc, seasons, slug, name, conf, today, root):
    now = datetime.now(timezone.utc)
    members = {s for s, t in (doc.get('teams') or {}).items() if t.get('conference') == conf}
    live = [matchups_block(sp, sport, members, name, slug, today, now, root),
            odds_block(sp, sport, members, name, slug, today, now, root),
            streaks_block(sp, sport, members, name, slug, now, root),
            trends_block(sp, sport, members, name, slug, now, root),
            picks_block(sp, sport, members, name, now, root)]
    # an empty block ("No SEC odds available at this time.") goes under Postseason (Chris, Dec 8)
    full = [b for b in live if 'class="fr-empty"' not in b]
    none = [b for b in live if 'class="fr-empty"' in b]
    return (conf_nav(sp, slug, root)
            + leaders_here(sp, sport, doc, slug, root)   # Conference Leaders first, then the teams (Chris, Dec 13)
            + standings_block(sp, sport, conf, name, sorted(members, key=sport.full_name), root)
            + (f'<div id="cfFeatHome"><div class="cf-feat" id="cfFeat">{"".join(full)}</div></div>' if full else '')
            + postseason_block(sp, sport, doc, name, conf, root)
            + ''.join(none)
            + about_block(sp, sport, doc, slug, name, conf, members)
            + front.FRONT_JS)


def champion(games, name):
    """The conference tournament's winner that season: (team, opponent, 'W-L score') or None."""
    xs = [g for _, g in tourney_games(games, name) if g.get('state') == 'final' and g.get('as') is not None]
    fin = next((g for g in reversed(xs) if re.search(r'(Final|Championship)$', g.get('note') or '')), None)
    if not fin:
        return None
    win = 'away' if fin['as'] > fin['hs'] else 'home'
    return fin[win], fin['home' if win == 'away' else 'away'], f'{max(fin["as"], fin["hs"])}-{min(fin["as"], fin["hs"])}'


def segs_of(sp):
    """[(key, label)]: the sport's segments, then the game and (spread sports) the 2nd half."""
    out = [(s['key'], s['label']) for s in sp['segments']]
    for s in sp.get('full_run') or []:
        if s['key'] not in dict(out):
            out.append((s['key'], 'Game' if s['key'] == 'game' else s['label']))
    return out


def leader_rows(sp, teams, games, k, scope):
    """{conference slug: {metric: Rec}} for one segment. Non-conference: its teams' games against
    anyone outside it (spread, straight up, as favorites, as underdogs, Overs). Conference: games
    between two of its teams (favorites, home teams, Overs, home straight up)."""
    conf_of = {s: t.get('conference') for s, t in teams.items()}
    mine = {c: slug for slug, _, c in LAUNCH[sp['key']]}
    S = Season(sp, teams, {}, None)
    out = {slug: {m: Rec() for m in ('ats', 'su', 'fav', 'dog', 'home', 'hsu', 'over')} for slug, _, _ in LAUNCH[sp['key']]}
    for gs in games.values():
        for g in gs:
            if g.get('state') != 'final' or g.get('post') or TOURNEY_RE.search(g.get('note') or ''):
                continue
            r, o = S.seg(g, k), S.odds(g, k)
            if not r:
                continue
            ca, ch = conf_of.get(g['away']), conf_of.get(g['home'])
            line = ((o.get('ats') or {}).get('away') or {}).get('line')
            fav = None if not isinstance(line, (int, float)) or line == 0 else ('away' if line < 0 else 'home')
            tot = r.get('tot') if (o.get('total') or {}).get('line') is not None and r.get('tot') != 'NA' else None
            if scope == 'conf':
                if ca != ch or ca not in mine:
                    continue
                R = out[mine[ca]]
                if fav:
                    R['fav'].add(side_res(r, 'ats', fav), side_u(r, 'ats', fav))
                if not g.get('neutral'):
                    R['home'].add(side_res(r, 'ats', 'home'), side_u(r, 'ats', 'home'))
                    R['hsu'].add(side_res(r, 'su', 'home'), side_u(r, 'su', 'home'))
                R['over'].add(tot, side_u(r, 'tot', 'away'))
                continue
            for side, c, oc in (('away', ca, ch), ('home', ch, ca)):
                if c not in mine or oc == c:
                    continue
                R = out[mine[c]]
                R['ats'].add(side_res(r, 'ats', side), side_u(r, 'ats', side))
                R['su'].add(side_res(r, 'su', side), side_u(r, 'su', side))
                if fav:
                    R['fav' if fav == side else 'dog'].add(side_res(r, 'ats', side), side_u(r, 'ats', side))
                R['over'].add(tot, side_u(r, 'tot', 'away'))
    return out


# the site's column order (Chris, Dec 7): Spread · Over/Under · Moneyline, then the Favorites / Underdogs twist
# phones: shorter column labels so two never run together
LEAD_SHORT = {'Over/Under': 'O/U', 'Moneyline': 'ML', 'Favorites spread': 'Fav spread', 'Underdogs spread': 'Dog spread', 'Home moneyline': 'Home ML'}
LEAD_COLS = {'non': (('ats', 'Spread'), ('over', 'Over/Under'), ('su', 'Moneyline'), ('fav', 'Favorites spread'), ('dog', 'Underdogs spread')),
             'conf': (('home', 'Home spread'), ('over', 'Over/Under'), ('hsu', 'Home moneyline'), ('fav', 'Favorites spread'))}
LEAD_SHORT.update({'Run Line': 'RL', 'Favorites run line': 'Fav RL', 'Underdogs run line': 'Dog RL', 'Home run line': 'Home RL'})


def lead_cols(sp, scope):
    """The Leaders columns; baseball (College Baseball, Chris Dec 7): Moneyline · Over/Under · Run Line first."""
    cols = LEAD_COLS[scope]
    if sp['key'] not in sports.BASEBALL_WORDS:
        return cols
    cols = tuple((m, l.replace('Spread', 'Run Line').replace('spread', 'run line')) for m, l in cols)
    return (cols[2], cols[1], cols[0]) + cols[3:]


def u_txt(r):
    """Units as colored text (Chris, Dec 7: no fills): green above +0.5u, red below -0.5u, gold between."""
    if not r.priced:
        return '<span class="tm-u">-</span>'
    u = round(r.u, 2)
    return f'<span class="tm-u {"pos" if u > 0.5 else "neg" if u < -0.5 else "mid"}">{front.fmt_units(u)}</span>'


def leaders_table(sp, sport, rows, scope, root, view='pct'):
    """% view: the rate and record; Units view: the units, the record muted beside them; ranked by the first column."""
    cols = lead_cols(sp, scope)
    first = cols[0][0]
    if view == 'units':
        key = lambda x: (not rows[x[0]][first].priced, -rows[x[0]][first].u)
    else:
        key = lambda x: (-(rows[x[0]][first].pct if rows[x[0]][first].n else -1), -rows[x[0]][first].u)
    order = sorted(LAUNCH[sp['key']], key=key)
    body = ''
    for i, (slug, name, _) in enumerate(order):   # _ : the conference (its group on the row)
        R = rows[slug]

        def cell(m):
            r, push = R[m], m not in ('su', 'hsu', 'over')
            if not r.n:
                return '-'
            return r.html(push) if view == 'pct' else f'{u_txt(r)} <span class="cf-rec">({r.rec(push)})</span>'
        def sv(m):   # sort values (the sortable columns, Chris Dec 9): the rate and the units; no games, none
            r = R[m]
            return (f' data-v="{r.pct}" data-u="{round(r.u, 2) if r.priced else -999}"') if r.n else ''
        cells = ''.join(f'<td data-m="{m}"{sv(m)} data-label="{esc(lbl)}" data-short="{esc(LEAD_SHORT.get(lbl, lbl))}">{cell(m)}</td>' for m, lbl in cols)
        body += (f'<tr data-cfg="{group_of(sp, _)}"><th scope="row"><a class="cf-lead-n" href="{root}{sp["slug"]}/conferences/{slug}/">'
                 f'<span class="cf-lead-rk">{i + 1}</span>{conf_logo(slug, name, 24, root)}<span>{esc(name)}</span></a></th>{cells}</tr>')
    head = '<tr><th scope="col">Conference</th>' + ''.join(
        f'<th scope="col" class="cf-sort" data-m="{m}" aria-sort="{"descending" if m == first else "none"}" tabindex="0">{esc(lbl)}<span class="arrow">{"&#9660;" if m == first else ""}</span></th>'
        for m, lbl in cols) + '</tr>'
    return f'<table class="cf-tbl cf-lead"><thead>{head}</thead><tbody>{body}</tbody></table>'


LEAD_JS = """<script>
(function() {
  var box = document.getElementById('cf-leaders');
  if (!box) return;
  box.addEventListener('click', function(e) {
    var b = e.target.closest('[data-lk]');
    if (!b) return;
    var kind = b.getAttribute('data-lk');
    box.querySelectorAll('[data-lk="' + kind + '"]').forEach(function(x) { x.setAttribute('aria-pressed', String(x === b)); });
    var want = {};
    box.querySelectorAll('[data-lk][aria-pressed="true"]').forEach(function(x) { want[x.getAttribute('data-lk')] = x.getAttribute('data-lv'); });
    box.querySelectorAll('[data-lp]').forEach(function(x) { x.hidden = x.getAttribute('data-lp') !== want.season + '|' + want.scope + '|' + want.seg + '|' + want.view; });
    var n = box.querySelector('[data-ln="' + want.scope + '"]'), o = box.querySelector('[data-ln]:not([data-ln="' + want.scope + '"])');
    if (n) n.hidden = false;
    if (o) o.hidden = true;
  });
  // sorting (Chris, Dec 9): the market pills on top (Spread · Total · Moneyline; baseball Moneyline ·
  // Total · Run Line) or a column header; the same column in every season, segment and view
  var EQ = [['ats', 'home'], ['su', 'hsu'], ['over'], ['fav'], ['dog']];
  var first = box.querySelector('table.cf-lead th[data-m]');
  var S = { m: first ? first.getAttribute('data-m') : 'ats', dir: -1 };
  function same(m) { for (var i = 0; i < EQ.length; i++) if (EQ[i].indexOf(m) !== -1) return EQ[i]; return [m]; }
  function num(td, a) { var v = td && td.getAttribute(a); return v === null || v === '' ? null : +v; }
  function sortAll() {
    box.querySelectorAll('[data-lp]').forEach(function(pane) {
      var t = pane.querySelector('table.cf-lead'); if (!t) return;
      var units = pane.getAttribute('data-lp').slice(-6) === '|units';
      var ths = [].slice.call(t.querySelectorAll('thead th[data-m]')), ms = ths.map(function(x) { return x.getAttribute('data-m'); });
      var m = ms.indexOf(S.m) !== -1 ? S.m : (same(S.m).filter(function(x) { return ms.indexOf(x) !== -1; })[0] || ms[0]);
      var a = units ? 'data-u' : 'data-v', b = units ? 'data-v' : 'data-u';
      var tb = t.tBodies[0], rows = [].slice.call(tb.rows);
      rows.sort(function(x, y) {
        var cx = x.querySelector('td[data-m="' + m + '"]'), cy = y.querySelector('td[data-m="' + m + '"]');
        var vx = num(cx, a), vy = num(cy, a);
        if (vx === null || vx === -999) return (vy === null || vy === -999) ? 0 : 1;
        if (vy === null || vy === -999) return -1;
        return (vx - vy) * S.dir || ((num(cx, b) || 0) - (num(cy, b) || 0)) * S.dir;
      });
      rows.forEach(function(r, i) { tb.appendChild(r); var k = r.querySelector('.cf-lead-rk'); if (k) k.textContent = i + 1; });
      ths.forEach(function(th) {
        var on = th.getAttribute('data-m') === m;
        th.setAttribute('aria-sort', on ? (S.dir < 0 ? 'descending' : 'ascending') : 'none');
        th.querySelector('.arrow').textContent = on ? (S.dir < 0 ? '\u25BC' : '\u25B2') : '';
      });
    });
    box.querySelectorAll('[data-ls]').forEach(function(x) { x.setAttribute('aria-pressed', String(same(S.m).indexOf(x.getAttribute('data-ls')) !== -1)); });
  }
  function pick(m) { S.dir = S.m === m ? -S.dir : -1; S.m = m; sortAll(); }
  box.addEventListener('click', function(e) {
    var b = e.target.closest('[data-ls], th[data-m]');
    if (b) pick(b.getAttribute(b.hasAttribute('data-ls') ? 'data-ls' : 'data-m'));
  });
  box.addEventListener('keydown', function(e) {
    var th = e.target.closest && e.target.closest('th[data-m]');
    if (th && (e.key === 'Enter' || e.key === ' ')) { e.preventDefault(); pick(th.getAttribute('data-m')); }
  });
})();
</script>"""


_FULL = {}


def leaders_block(sp, sport, doc, root, first_only=False):
    if not first_only:   # built once per sport and root (the index and leaders.json)
        k = (sp['key'], root, id(doc))
        if k not in _FULL:
            _FULL[k] = _leaders_block(sp, sport, doc, root)
        return _FULL[k]
    return _leaders_block(sp, sport, doc, root, True)


def _leaders_block(sp, sport, doc, root, first_only=False):
    """Conference Leaders (Chris, Dec 7): the conferences ranked in one segment, in
    non-conference games (how its teams did against everyone else) or conference games
    (how its games went), this season or an archived one."""
    teams = doc.get('teams') or {}
    seasons = [(doc.get('seasonLabel') or 'This season', doc.get('games') or {})] + past_seasons(sp, doc)
    segs = segs_of(sp)
    pills = ''
    for kind, opts, cur in (('season', [(str(i), lbl) for i, (lbl, _) in enumerate(seasons)], '0'),
                            ('scope', [('non', 'Non-conference'), ('conf', 'Conference')], 'non'),
                            ('seg', segs, segs[0][0]), ('mkt', None, None), ('view', [('pct', '%'), ('units', 'Units')], 'pct')):
        if kind == 'mkt':   # the market pills sort the table (Chris, Dec 9): spread sports open on Spread, baseball on Moneyline
            mk = [('ats', 'Spread'), ('over', 'Total'), ('su', 'Moneyline')]
            if sp['key'] in sports.BASEBALL_WORDS:
                mk = [('su', 'Moneyline'), ('over', 'Total'), ('ats', 'Run Line')]
            pills += ('<div class="seg-toggle" role="group" aria-label="Sort by">' + ''.join(
                f'<button class="seg-btn" type="button" data-ls="{v}" aria-pressed="{str(i == 0).lower()}">{esc(lbl)}</button>'
                for i, (v, lbl) in enumerate(mk)) + '</div>')
            continue
        pills += ('<div class="seg-toggle" role="group">' + ''.join(
            f'<button class="seg-btn{" cf-units-pill" if v == "units" else ""}" type="button" data-lk="{kind}" data-lv="{v}" aria-pressed="{str(v == cur).lower()}">{esc(lbl)}</button>'
            for v, lbl in opts) + '</div>')
    panes = ''
    for i, (_, games) in enumerate(seasons):
        for scope in ('non', 'conf'):
            for k, _ in segs:
                if first_only and (i or scope != 'non' or k != segs[0][0]):
                    continue
                rows = leader_rows(sp, teams, games, k, scope)
                for view in ('pct', 'units'):
                    on = i == 0 and scope == 'non' and k == segs[0][0] and view == 'pct'
                    if first_only and not on:
                        continue
                    panes += f'<div data-lp="{i}|{scope}|{k}|{view}"{"" if on else " hidden"}>{leaders_table(sp, sport, rows, scope, root, view)}</div>'
    if sp['key'] in sports.BASEBALL_WORDS:   # baseball: ranked by the moneyline (its first column)
        notes = ('<p class="cf-note" data-ln="non">Non-conference: every game its teams played against a team from outside the conference, '
                 'graded at the closing line. Moneyline: W-L; Over/Under: O-U; Run Line: W-L-P. Ranked by moneyline win % (Units: by moneyline units; 1 unit a game at the closing price); tap a market or a column to re-rank.</p>'
                 '<p class="cf-note" data-ln="conf" hidden>Conference: regular-season games between two of its teams (the tournament left out). '
                 'Ranked by how often the home team won.</p>')
    else:
        notes = ('<p class="cf-note" data-ln="non">Non-conference: every game its teams played against a team from outside the conference, '
                 'graded at the closing line. Spread: W-L-P; Over/Under: O-U; Moneyline: W-L. Ranked by spread cover % (Units: by spread units; 1 unit a game at the closing price); tap a market or a column to re-rank.</p>'
                 '<p class="cf-note" data-ln="conf" hidden>Conference: regular-season games between two of its teams (the tournament left out). '
                 'Ranked by how often the home team covered.</p>')
    return (f'<section class="fr-sec cf-sec" id="cf-leaders"><div class="fr-head"><h2>Conference Leaders</h2></div>'
            f'<div class="cf-lead-ctrl">{pills}</div><div class="st-card cf-card">{panes}{notes}</div></section>{LEAD_JS}')


_LEADERS = {}


def leaders_here(sp, sport, doc, slug, root):
    """Conference Leaders on a conference page (Chris, Dec 13: on top, then the teams): the index's
    table, built once per sport, with this conference's row marked (.cf-lead-me)."""
    key = (sp['key'], root)
    if key not in _LEADERS:   # the opening view only; the rest loads on the first tap (leaders.json, LEAD_LAZY)
        _LEADERS[key] = leaders_block(sp, sport, doc, root, first_only=True).replace(
            '<section class="fr-sec cf-sec" id="cf-leaders">',
            f'<section class="fr-sec cf-sec" id="cf-leaders" data-lazy="{root}{sp["slug"]}/conferences/leaders.json">', 1)
    href = re.escape(f'href="{root}{sp["slug"]}/conferences/{slug}/"')
    html = re.sub(r'<tr (data-cfg="[^"]*")><th scope="row"><a class="cf-lead-n" ' + href,
                  lambda m: m.group(0).replace('<tr ', '<tr class="cf-lead-me" ', 1), _LEADERS[key])
    return html.replace(LEAD_JS, LEAD_LAZY + LEAD_JS)


# a conference page's Conference Leaders (Chris, Dec 13): the first tap on a pill or a column fetches
# every season, segment and view (leaders.json), marks this conference's rows, then replays the tap
LEAD_LAZY = """<script>
(function() {
  var box = document.getElementById('cf-leaders');
  if (!box || !box.getAttribute('data-lazy')) return;
  var me = box.querySelector('tr.cf-lead-me a.cf-lead-n'), meHref = me && me.getAttribute('href');
  var busy = false;
  box.addEventListener('click', function(e) {
    var b = e.target.closest('[data-lk], [data-ls], th[data-m]');
    if (!b || !box.getAttribute('data-lazy')) return;
    e.stopPropagation(); e.preventDefault();
    if (busy) return;
    busy = true;
    var sel = b.hasAttribute('data-lk') ? '[data-lk="' + b.getAttribute('data-lk') + '"][data-lv="' + b.getAttribute('data-lv') + '"]'
      : b.hasAttribute('data-ls') ? '[data-ls="' + b.getAttribute('data-ls') + '"]' : 'th[data-m="' + b.getAttribute('data-m') + '"]';
    var pressed = [].map.call(box.querySelectorAll('[data-lk][aria-pressed="true"]'), function(x) { return x.getAttribute('data-lk') + '=' + x.getAttribute('data-lv'); });
    fetch(box.getAttribute('data-lazy')).then(function(r) { return r.json(); }).then(function(d) {
      var root = meHref ? meHref.slice(0, meHref.indexOf(d.sport + '/conferences/')) : '/';
      var t = document.createElement('div');
      t.innerHTML = d.html.split('__ROOT__/').join(root);
      var sec = t.querySelector('#cf-leaders');
      if (!sec) throw 0;
      box.innerHTML = sec.innerHTML;
      box.removeAttribute('data-lazy');
      if (meHref) box.querySelectorAll('a.cf-lead-n[href="' + meHref + '"]').forEach(function(a) { a.closest('tr').classList.add('cf-lead-me'); });
      pressed.forEach(function(p) { var kv = p.split('='), x = box.querySelector('[data-lk="' + kv[0] + '"][data-lv="' + kv[1] + '"]'); if (x) x.click(); });
      var again = box.querySelector(sel);
      if (again) again.click();
    }).catch(function() {}).then(function() { busy = false; });
  }, true);
})();
</script>"""


def index_about(sp, sport, doc, root):
    """The conferences index's About (Chris, Dec 7): how the division is laid out, each
    conference with its teams and last champion, how Leaders ranks them, an FAQ."""
    import seo_text
    teams = doc.get('teams') or {}
    word = SPORT_WORD.get(sp['key'], sp['label'])
    k1 = sp['segments'][0]['key']
    seg = SEG_NAME.get(k1, sp['segments'][0]['label'])
    games = doc.get('games') or {}
    season = doc.get('seasonLabel') or 'this season'
    past = past_seasons(sp, doc, done=True)
    rows = []
    for slug, name, conf in LAUNCH[sp['key']]:
        mem = [t for t, x in teams.items() if x.get('conference') == conf]
        last = ''
        if sp['key'] in NO_TOURNEY:
            tg = title_game(games, set(mem), name, conf)
            if tg:
                g = tg[1]
                w, l = ('away', 'home') if g['as'] > g['hs'] else ('home', 'away')
                last = f'; {season} champion {sport.full_name(g[w])} ({max(g["as"], g["hs"])}-{min(g["as"], g["hs"])} over {sport.full_name(g[l])})'
        else:
            ch = champion(past[0][1], name) if past else None
            last = f'; {past[0][0]} tournament champion {sport.full_name(ch[0])}' if ch else ''
        rows.append(f'- [{conf}](/{sp["slug"]}/conferences/{slug}/): {len(mem)} teams{last}')
    if sp['key'] == 'ncaaf':
        conf_n = sum(1 for t in teams.values() if t.get('conference') and 'Independent' not in t['conference'])
        ind = sorted(sport.full_name(t) for t, x in teams.items() if 'Independent' in (x.get('conference') or ''))
        count = (f'Division I FBS football has {conf_n + len(ind)} teams: {conf_n} in {len(LAUNCH[sp["key"]])} conferences, plus '
                 f'{len(ind)} independent{"" if len(ind) == 1 else "s"} ({", ".join(ind)}).')
        intro = (count + ' The Power 4, the ACC, Big Ten, Big 12 and SEC, played their last conference title games in 2026: '
                 'the College Football Playoff grows to 24 teams in 2027. The Group of Six conferences keep theirs.')
    else:
        count = ''
        intro = (f'Run To Your Bets covers {len(LAUNCH[sp["key"]])} {word.lower()} conferences in depth: '
                 + ', '.join(n for _, n, _ in LAUNCH[sp['key']]) + '. Each has its own page with standings, the next games, odds, '
                 'streaks, trends and its conference tournament.')
    non = leader_rows(sp, teams, games, k1, 'non')
    ranked = sorted([(s, n) for s, n, _ in LAUNCH[sp['key']] if non[s]['ats'].n], key=lambda x: -non[x[0]]['ats'].pct)
    overs = sorted([(s, n) for s, n, _ in LAUNCH[sp['key']] if non[s]['over'].n], key=lambda x: -non[x[0]]['over'].pct)
    md = (f'## About {word} conferences on Run To Your Bets\n\n{intro}\n\n### The conferences\n\n' + '\n'.join(rows) + '\n\n'
          '### How to read Conference Leaders\n\nPick a season, Non-conference or Conference, and a segment. Non-conference ranks the '
          'conferences by how their teams did against everyone else: spread, Over/Under, moneyline, and the spread as favorites and as '
          'underdogs. Conference looks inside each league: how often the home team covered and won, the Over, and the favorite\'s spread. '
          'Every record is graded at the closing line; pushes count in the record, not the %.\n\n')
    faq = []
    if count:
        faq.append(('How many conferences are in FBS?', count))
    if ranked:
        s0, n0 = ranked[0]
        faq.append((f'Which conference covers the {seg} spread most against other conferences?',
                    f'The {n0}: its teams are {non[s0]["ats"].rec()} ({non[s0]["ats"].pct}%) against the {seg} spread in non-conference games in {season}.'))
    if overs:
        s0, n0 = overs[0]
        faq.append((f'Which conference goes Over the {seg} total most?',
                    f'The {n0}: its non-conference games have gone Over the {seg} total {non[s0]["over"].pct}% of the time ({non[s0]["over"].rec(False)}) in {season}.'))
    if faq:
        md += '## FAQ\n\n' + '\n\n'.join(f'### {q}\n\n{a}' for q, a in faq) + '\n'
    return seo_text.about_html(md, '../' * (len(sp['slug'].split('/')) + 1), {}) + seo_text.ld(seo_text.faq_graph(md))


def index_page(sp, sport, doc, seasons, today, root):
    """Conferences (Chris, Dec 7): a simple card per conference (logo, name, the defending
    tournament champion, its teams' logos), then Conference Leaders."""
    teams = doc.get('teams') or {}
    past = past_seasons(sp, doc, done=True)
    cards = ''
    for slug, name, conf in LAUNCH[sp['key']]:
        members = sorted((t for t, x in teams.items() if x.get('conference') == conf), key=sport.full_name)
        logos = ''.join(f'<span class="cf-ix-m" title="{esc(sport.full_name(t))}">{sport.badge(t, 20, root)}</span>' for t in members)
        ch = champion(past[0][1], name) if past and sp['key'] not in NO_TOURNEY else None
        champ = ''
        if ch:
            champ = (f'<div class="cf-ix-ch"><span class="cf-ix-chl">Defending champion</span>'
                     f'<span class="cf-ix-cht">{sport.badge(ch[0], 22, root)}<span>{esc(sport.full_name(ch[0]))}</span></span></div>')
        cards += (f'<a class="st-card cf-ix" data-cfg="{group_of(sp, conf)}" href="{root}{sp["slug"]}/conferences/{slug}/">'
                  f'<div class="cf-ix-top">{conf_logo(slug, name, 48, root)}<p class="cf-ix-name">{esc(conf)}</p></div>{champ}'
                  f'<div class="cf-ix-mems" aria-hidden="true">{logos}</div></a>')
    return (conf_nav(sp, None, root) + group_pick(sp) + leaders_block(sp, sport, doc, root)
            + f'<section class="fr-sec cf-sec" id="conferences"><div class="fr-head"><h2>The conferences</h2></div><div class="cf-ixs">{cards}</div></section>'
            + index_about(sp, sport, doc, root))


# ------------------------------------------------- links from other pages
# Chris, Dec 7: the sport's arena (a Conferences row after Leaders), the Teams
# index (the same tiles under Leaders) and every team page (a chip next to the
# team picker, above Last Game).
_DOCS = {}


def sport_doc(sp):
    if sp['key'] not in _DOCS:
        _DOCS[sp['key']] = read_json(os.path.join(ROOT, sp['slug'], 'data.json'), {}) or {}
    return _DOCS[sp['key']]


def launched(sp, conf):
    """(slug, short name) when the conference has a page, else None."""
    return next(((s, n) for s, n, c in LAUNCH.get(sp['key'], []) if c == conf), None)


def tiles_html(sp, root, compact=False):
    """A small tile per conference page: its logo and name."""
    if sp['key'] not in LAUNCH:
        return ''
    tiles = ''
    for slug, name, conf in [x for x in LAUNCH[sp['key']] if group_of(sp, x[2]) == 'power']:   # logo and name only (Chris, Dec 7: no game counts); the power group (Dec 8: every conference has a page, All conferences for the rest)
        tiles += (f'<a class="st-card cf-tile" href="{root}{sp["slug"]}/conferences/{slug}/">{conf_logo(slug, name, 28, root)}'
                  f'<span class="cf-tile-n">{esc(name)}</span></a>')
    more = front.more_link(f'{root}{sp["slug"]}/conferences/', 'All conferences')
    return f'<div class="cf-tiles{" cf-tiles-sm" if compact else ""}">{tiles}</div><div class="fr-links">{more}</div>'


def hub_section(sp, root):
    """The arena's Conferences row (after Leaders)."""
    t = tiles_html(sp, root)
    return f'<section class="fr-sec" id="conferences"><div class="fr-head"><h2>Conferences</h2></div>{t}</section>' if t else ''


def teams_index_extra(sp, root):
    """The Teams index: the tiles under Leaders on desktop (assets/sport.js tlLeaders takes
    them from the template), a Conferences section under the list on phones."""
    t, small = tiles_html(sp, root), tiles_html(sp, root, compact=True)
    if not t:
        return ''
    return (f'<section class="fr-sec cf-tl-mob" id="conferences"><div class="fr-head"><h2>Conferences</h2></div>{t}</section>'
            f'<template id="cfTilesSrc"><div class="cf-tl-side"><h2 class="tll-h">Conferences</h2>{small}</div></template>')


def team_chip(sp, team, root):
    """Next to a team page's picker: '[logo] Big 12 · 3-1 in conference', linked to the
    conference page; a conference without a page shows its name alone."""
    conf = team.get('conference')
    if sp['key'] not in ('ncaab', 'ncaaf', 'ncaabase') or not conf:
        return ''
    hit = launched(sp, conf)
    short = hit[1] if hit else re.sub(r' Conference$', '', conf)
    doc = sport_doc(sp)
    S = Season(sp, doc.get('teams') or {}, doc.get('games') or {}, conf)
    w = l = 0
    for _, g in S.finals:
        if team['slug'] not in (g['away'], g['home']) or g.get('as') is None:
            continue
        won = (g['as'] > g['hs']) == (g['away'] == team['slug'])
        w, l = w + won, l + (not won)
    rec = f'<span class="cf-chip-r">{w}-{l} in conference</span>' if w + l else ''
    if not hit:
        return f'<span class="cf-team-chip">{esc(short)}{rec}</span>'
    return (f'<a class="cf-team-chip" href="{root}{sp["slug"]}/conferences/{hit[0]}/">{conf_logo(hit[0], short, 20, root)}'
            f'<span>{esc(short)}</span>{rec}<span aria-hidden="true">&rarr;</span></a>')


def with_desc(page, desc):
    """The page's own meta description (render_page keeps the sport's for most sections)."""
    return re.sub(r'(<meta name="description" content=")[^"]*(")', lambda m: m.group(1) + esc(desc) + m.group(2), page, count=1)


def page_title(sp, name, conf, sw):
    """'Missouri Valley (MVC) Basketball Betting: Odds, Records & Trends | Run To Your Bets' (Chris, Dec 8: better SEO)."""
    full = re.sub(r' Conference$', '', FULL_CONF.get(conf, conf))
    head = name if full == name else f'{full} ({name})'
    t = f'{head} {sw} Betting: Odds, Records & Trends | Run To Your Bets'
    return t if len(t) <= 95 else f'{name} {sw} Betting: Odds, Records & Trends | Run To Your Bets'


def page_desc(sp, sport, name, sw, tag, season, past):
    """110-165 characters, from the conference's own numbers: last season's tournament champion."""
    mk = 'moneyline, run line and total' if sp['key'] in sports.GAME_ONLY else f'{tag.lower()} and full game betting'
    ch = champion(past[0][1], name) if past else None
    base = f'{name} {sw.lower()} betting{" " + season if season else ""}: every team\'s {mk} record, the next {name} odds, streaks and trends'
    if ch:
        d = base + f', and the {past[0][0]} {name} Tournament won by {sport.full_name(ch[0])}.'
        if len(d) <= 165:
            return d
        mk2 = 'moneyline, run line and total' if sp['key'] in sports.GAME_ONLY else f'{tag.lower()} and the full game'
        d = (f'{name} {sw.lower()} betting{" " + season if season else ""}: team records in the {mk2}, the next odds, streaks, '
             f'trends and the {past[0][0]} {name} champion, {sport.full_name(ch[0])}.')
        if len(d) <= 165:
            return d
    d = base + '.'
    if len(d) > 165:
        d = f'{name} {sw.lower()} betting: every team\'s {mk} record, the next {name} odds, streaks and trends.'
    return d if len(d) >= 110 else d[:-1] + f', graded at the closing line on Run To Your Bets.'


def write_pages(template, sp, render_page, write_light):
    """/{slug}/conferences/ and each LAUNCH conference's page. Returns the pages written."""
    if sp['key'] not in LAUNCH:
        return 0
    sport = front.Sport(sp)
    doc, seasons = seasons_of(sp)
    today = datetime.now(front.ET).date().isoformat()
    root = '__ROOT__/'
    word = sports.seo_name(sp)
    tag = sp['segments'][0]['label']
    n = 0
    pw, mid = GROUPS[sp['key']]
    names = f'all {len(LAUNCH[sp["key"]])} conferences, from the {pw} to the {mid}'   # Chris, Dec 8: every conference has a page
    meta = {'title': f'{word} Conference Betting Trends & Records | Run To Your Bets', 'h1': f'{word} Conferences', 'section': 'conferences',
            'desc': (f'{word} betting by conference, {names}. '
                     + ('' if sp['key'] in NO_TOURNEY else 'Defending champions and ')
                     + ('Which' if sp['key'] in NO_TOURNEY else 'which') + ' conference leads against the spread and on totals, in and out of conference.')}
    html = with_desc(render_page(template, 'sport', '', meta=meta, sport=sp, sport_body=index_page(sp, sport, doc, seasons, today, root)), meta['desc'])
    write_light(html, f"{sp['slug']}/conferences")
    # every season, segment and view of Conference Leaders, for the conference pages (Chris, Dec 13; LEAD_LAZY)
    os.makedirs(os.path.join(ROOT, sp['slug'], 'conferences'), exist_ok=True)
    with open(os.path.join(ROOT, sp['slug'], 'conferences', 'leaders.json'), 'w') as f:
        json.dump({'sport': sp['slug'], 'html': leaders_block(sp, sport, doc, root).replace(LEAD_JS, '')}, f, separators=(',', ':'))
    n += 1
    sw = SPORT_WORD.get(sp['key'], sp['label'])
    past = past_seasons(sp, doc, done=True) if sp['key'] not in NO_TOURNEY else []
    season = doc.get('seasonLabel') or ''
    for slug, name, conf in LAUNCH[sp['key']]:
        meta = {'title': page_title(sp, name, conf, sw), 'h1': f'{name} {sw} Betting',
                'section': 'conferences', 'icon': conf_logo(slug, name, 44, root),
                'desc': page_desc(sp, sport, name, sw, tag, season, past)}
        body = conf_page(sp, sport, doc, seasons, slug, name, conf, today, root)
        write_light(with_desc(render_page(template, 'sport', '', meta=meta, sport=sp, sport_body=body), meta['desc']), f"{sp['slug']}/conferences/{slug}")
        n += 1
    return n
