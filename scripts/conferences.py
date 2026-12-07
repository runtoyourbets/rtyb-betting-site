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
MIN_CONF = 3          # conference games before a team is ranked
# per sport: (slug, short name, the teams file's conference name)
LAUNCH = {
    'ncaab': [('acc', 'ACC', 'Atlantic Coast Conference'), ('big-ten', 'Big Ten', 'Big Ten Conference'),
              ('big-12', 'Big 12', 'Big 12 Conference'), ('big-east', 'Big East', 'Big East Conference'),
              ('sec', 'SEC', 'Southeastern Conference')],
}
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
        return f'{self.pct}% <span class="cf-rec">({self.rec(push)})</span>'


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
        self.all = sorted(((d, g) for d, gs in games.items() for g in gs if g['away'] in mem and g['home'] in mem),
                          key=lambda x: (x[1].get('start') or '', x[0]))
        self.finals = [(d, g) for d, g in self.all if g.get('state') == 'final' and (g.get('res') or g.get('fr'))]
        self.k1 = sp['segments'][0]['key']
        self.games_all = games

    def seg(self, g, k):
        """A segment's result: the full game from the Full Run block (fr), else res."""
        return ((g.get('fr') or {}).get(k) if k == 'game' else None) or (g.get('res') or {}).get(k)

    def odds(self, g, k):
        return ((g.get('fo') if k == 'game' else g.get('odds')) or {}).get(k) or {}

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
# Non-conference, then the season pills), Matchups (2), Odds (3), Streaks
# (3), Trends (3), Picks (when the conference has any), Postseason (last
# season's conference tournament). Each "More" link opens that index page
# on the conference (?conf=slug, the dropdown's value).
MATCHUPS, ODDS_N, CARDS = 2, 3, 3


def conf_slug(name):
    """'Big Ten Conference' -> 'big-ten'; assets/sport.js confSlug, the same rule."""
    short = re.sub(r' Conference$', '', name)
    return {'Atlantic Coast': 'acc', 'Southeastern': 'sec'}.get(short) or re.sub(r'[^a-z0-9]+', '-', short.lower()).strip('-')


def block(sec_id, title, body, more_href=None, more_text=''):
    links = f'<div class="fr-links">{front.more_link(more_href, more_text)}</div>' if more_href else ''
    return f'<section class="fr-sec cf-sec" id="{sec_id}"><div class="fr-head"><h2>{esc(title)}</h2></div>{body}{links}</section>'


def empty(text):
    return f'<p class="fr-empty">{esc(text)}</p>'


def standings_block(sp, sport, conf, name, members, root):
    """The Teams index's table and Leaders for these teams (drawn by assets/sport.js);
    a plain list of the teams until it loads."""
    plain = ''.join(f'<li>{sport.link(t, sport.badge(t, 22, root) + " " + esc(sport.full_name(t)), root, "cf-team")}</li>' for t in members)
    pills = ('<div class="seg-toggle cf-scope" id="cfScope" role="group" aria-label="Games">'
             + ''.join(f'<button class="seg-btn" type="button" data-cf-scope="{v}" aria-pressed="false">{lbl}</button>'
                       for v, lbl in (('conf', 'Conference'), ('all', 'All'), ('non', 'Non-conference'))) + '</div>')
    return (f'<section class="fr-sec cf-sec" id="standings"><div class="fr-head"><h2>Standings</h2></div>{pills}'
            f'<div id="sportApp" data-section="teams" data-conf="{esc(conf)}" data-conf-name="{esc(name)}"><ul class="cf-plain">{plain}</ul></div></section>')


def future_games(sport, members, now):
    """[(date, game)] not started yet with one of the conference's teams, in start order."""
    out = [(d, g) for d, g in sport.all_games() if (g['away'] in members or g['home'] in members)
           and g.get('state') not in ('final', 'postponed', 'canceled') and not front.started(g, now)]
    return sorted(out, key=lambda x: (x[1].get('start') or x[0], x[1]['away']))


def matchups_block(sp, sport, members, name, slug, today, now, root):
    xs = future_games(sport, members, now)
    conf = [x for x in xs if x[1]['away'] in members and x[1]['home'] in members]
    pick = (conf or xs)[:MATCHUPS]
    body = (f'<div class="sl-cards cf-two-up">{"".join(front.slate_card(sport, d, g, today, now, root, show_sport=False) for d, g in pick)}</div>'
            if pick else empty(f'No {name} games on the schedule yet.'))
    return block('matchups', 'Next Conference Matchups' if conf else 'Next Matchups', body,
                 f'{root}{sport.matchups}?conf={slug}', f'More {name} Matchups')


def odds_block(sp, sport, members, name, slug, today, now, root):
    xs = [(d, g) for d, g in future_games(sport, members, now) if front.game_lined(sport, g)][:ODDS_N]
    body = (f'<div class="sl-cards">{"".join(front.slate_card(sport, d, g, today, now, root, odds=True, show_sport=False) for d, g in xs)}</div>'
            if xs else empty(f'No lines posted for {name} games yet.'))
    return block('odds', 'Odds', body, f'{root}{sport.odds_page}?conf={slug}', f'More {name} Odds')


def streaks_block(sp, sport, members, name, slug, now_utc, root):
    xs = [x for x in front.streaks({sport.key: sport}, now_utc, hub=True, need=front.IX_STREAK_MIN, skip_k=front.IX_STREAK_SKIP, lead=False)
          if x['game'][x['side']] in members][:CARDS]
    body = (f'<div class="sl-cards">{"".join(front.streak_ix_card(x, now_utc, root) for x in xs)}</div>' if xs
            else empty(f'No {name} streaks of {front.IX_STREAK_MIN} or more coming up.'))
    return block('streaks', 'Streaks', body, f'{root}{sports.section_path(sp, "streaks").lstrip("/")}?conf={slug}', f'More {name} Streaks')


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
    body = front.hot3_pane({sport.key: sport}, picks, now_utc, root, False, league=[]) or empty(f'No {name} trends on the coming slate yet.')
    return block('trends', 'Trends', body, f'{root}{sport.trends_page}?conf={slug}', f'More {name} Trends')


def picks_block(sp, sport, members, name, now_utc, root):
    """Today's Picks for the conference's games; no picks, no block."""
    if not sports.PICKS_LIVE:
        return ''
    import picks_pages
    import picks_v2
    log = read_json(picks_v2.LOG_PATH, {}) or {}
    leans = [p for p in picks_pages.todays(log, now_utc, {sport.key: sport}).get(sport.key) or []
             if p.get('away') in members or p.get('home') in members]
    xs = picks_pages.index_leans(leans, now_utc)[:CARDS]
    if not xs:
        return ''
    cards = ''.join(picks_pages.card(sport, p, root, lead=picks_pages.row_lead(t, p)) for t, p in xs)
    picks_pages.save_bodies(picks_pages.ROOT)
    return (f'<section class="fr-sec cf-sec" id="picks" data-pk-src="{root}picks/cards.json"><div class="fr-head"><h2>Picks</h2></div>'
            f'<div class="tr-cards pk-cards">{cards}</div><div class="fr-links">{front.more_link(root + sports.picks_path(sp).lstrip("/"), f"More {esc(sport.label)} Picks")}</div></section>')


def tourney_games(games, name):
    """Last season's conference tournament: the games whose note names it ("Big Ten Tournament - Final")."""
    tag = f'{name} Tournament'
    return sorted(((d, g) for d, gs in games.items() for g in gs if tag in (g.get('note') or '')),
                  key=lambda x: (x[1].get('start') or x[0]))


def result_cell(S, g, k, m):
    """'IU -2.5 covered' / 'Over 140.5', colored by the shared result classes."""
    r = S.seg(g, k) or {}
    o = S.odds(g, k)
    if m == 'ats':
        a = (o.get('ats') or {}).get('away') or {}
        if not isinstance(a.get('line'), (int, float)) or r.get('ats') not in ('W', 'L', 'P'):
            return '<td data-label="Spread">-</td>'
        fav = 'away' if a['line'] <= 0 else 'home'
        line = a['line'] if fav == 'away' else -a['line']
        res = side_res(r, 'ats', fav)
        cls = {'W': 'res-win', 'L': 'res-loss', 'P': 'res-push'}[res]
        return f'<td data-label="Spread" class="cf-res {cls}">{esc(S.sport.code(g[fav]))} {line:+g}</td>'
    t = o.get('total') or {}
    if not isinstance(t.get('line'), (int, float)) or r.get('tot') not in ('O', 'U', 'P'):
        return '<td data-label="Total">-</td>'
    cls = {'O': 'res-over', 'U': 'res-under', 'P': 'res-push'}[r['tot']]
    word = {'O': 'Over', 'U': 'Under', 'P': 'Push'}[r['tot']]
    return f'<td data-label="Total" class="cf-res {cls}">{word} {t["line"]:g}</td>'


def postseason_block(sp, sport, doc, seasons, name, conf, root):
    """Last season's conference tournament: the champion, then every game with its 1H and game spread and total."""
    if len(seasons) < 2:
        return ''
    label, games, _ = seasons[1]
    xs = [(d, g) for d, g in tourney_games(games, name) if g.get('state') == 'final' and g.get('as') is not None]
    if not xs:
        return ''
    S = Season(sp, doc.get('teams') or {}, games, conf)
    S.sport = sport
    final = next(((d, g) for d, g in reversed(xs) if re.search(r'(Final|Championship)$', g.get('note') or '')), None)
    champ = ''
    if final:
        g = final[1]
        win = 'away' if g['as'] > g['hs'] else 'home'
        lose = 'home' if win == 'away' else 'away'
        champ = (f'<div class="st-card cf-champ">{sport.link(g[win], sport.badge(g[win], 56, root), root, "cf-champ-logo")}'
                 f'<div><p class="cf-champ-l">{esc(label)} {esc(name)} Tournament champion</p>'
                 f'<p class="cf-champ-n">{sport.link(g[win], esc(sport.full_name(g[win])), root, "cf-team")}</p>'
                 f'<p class="cf-champ-s">Beat {esc(sport.full_name(g[lose]))} {max(g["as"], g["hs"])}-{min(g["as"], g["hs"])} in the final</p></div></div>')
    k1, tag = S.k1, sp['segments'][0]['tag']
    rows = ''
    for d, g in reversed(xs):
        rnd = re.sub(r'^.*Tournament - ', '', g.get('note') or '')
        when = datetime.fromisoformat(d).strftime('%b %-d')
        score = (f'{sport.badge(g["away"], 18, root)} {esc(sport.code(g["away"]))} {g["as"]} '
                 f'<span class="cf-at">{"vs" if g.get("neutral") else "@"}</span> {sport.badge(g["home"], 18, root)} {esc(sport.code(g["home"]))} {g["hs"]}')
        rows += (f'<tr><th scope="row"><span class="cf-gl-d">{esc(when)}</span> <span class="cf-gl-r">{esc(rnd)}</span></th>'
                 f'<td data-label="Final" class="cf-gl-g">{score}</td>{result_cell(S, g, k1, "ats")}{result_cell(S, g, k1, "tot")}'
                 f'{result_cell(S, g, "game", "ats")}{result_cell(S, g, "game", "tot")}</tr>')
    head = (f'<tr><th scope="col">Round</th><th scope="col">Final</th><th scope="col">{esc(tag)} spread</th><th scope="col">{esc(tag)} total</th>'
            '<th scope="col">Game spread</th><th scope="col">Game total</th></tr>')
    log = (f'<div class="st-card cf-card"><div class="st-head"><h4>{esc(label)} {esc(name)} Tournament</h4></div>'
           f'<table class="cf-tbl cf-gl"><thead>{head}</thead><tbody>{rows.replace("<tr><th", "<tr><th", 1)}</tbody></table>'
           '<p class="cf-note">Spread: the favorite and its line, green when it covered. Lines at the close.</p></div>')
    return block('postseason', 'Postseason', champ + log)


def conf_logo(slug, name, size, root):
    """The conference's logo (assets/logos/conf/, scripts/fetch_sport_logos.py), else
    its short name on a title-bar chip. A logo with no dark version sits on a light
    plate in dark mode, so the navy ones (ACC, SEC) still read."""
    img = icons.team_logo('conf', slug, size, root=root, alt=f'{name} logo')
    if not img:
        return f'<span class="cf-logo cf-logo-txt" style="width:{size}px;height:{size}px" aria-hidden="true">{esc(name)}</span>'
    plate = '' if icons.logo_index('conf').get(slug, {}).get('dark') else ' cf-plate'
    return f'<span class="cf-logo{plate}">{img}</span>'


def conf_nav(sp, cur, root):
    def mini(s, name):
        return conf_logo(s, name, 18, root) if icons.team_logo('conf', s, 18, root=root) else ''
    items = ''.join(f'<a class="seg-btn" href="{root}{sp["slug"]}/conferences/{s}/"' + (' aria-current="page" aria-pressed="true"' if s == cur else ' aria-pressed="false"')
                    + f'>{mini(s, name)}{esc(name)}</a>' for s, name, _ in LAUNCH[sp['key']])
    return (f'<nav class="cf-nav seg-toggle" aria-label="Conferences"><a class="seg-btn" href="{root}{sp["slug"]}/conferences/"'
            + (' aria-current="page" aria-pressed="true"' if cur is None else ' aria-pressed="false"') + f'>All</a>{items}</nav>')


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


def conf_page(sp, sport, doc, seasons, slug, name, conf, today, root):
    now = datetime.now(timezone.utc)
    members = {s for s, t in (doc.get('teams') or {}).items() if t.get('conference') == conf}
    return (conf_nav(sp, slug, root)
            + standings_block(sp, sport, conf, name, sorted(members, key=sport.full_name), root)
            + matchups_block(sp, sport, members, name, slug, today, now, root)
            + odds_block(sp, sport, members, name, slug, today, now, root)
            + streaks_block(sp, sport, members, name, slug, now, root)
            + trends_block(sp, sport, members, name, slug, now, root)
            + picks_block(sp, sport, members, name, now, root)
            + postseason_block(sp, sport, doc, seasons, name, conf, root)
            + front.FRONT_JS)


def index_page(sp, sport, doc, seasons, today, root):
    label, games, _ = seasons[0]
    cards = ''
    for slug, name, conf in LAUNCH[sp['key']]:
        S = Season(sp, doc.get('teams') or {}, games, conf)
        S.sport = sport
        lg = dict(S.league(S.finals))
        tag = sp['segments'][0]['tag']
        home, over = lg[f'Home teams, {tag} spread'], lg[f'{tag} Over']
        last = ''
        if len(seasons) > 1:   # last season's conference play, while this season's is young
            L = Season(sp, doc.get('teams') or {}, seasons[1][1], conf)
            ll = dict(L.league(L.finals))
            lh, lo = ll[f'Home teams, {tag} spread'], ll[f'{tag} Over']
            if lh.n or lo.n:
                last = (f'<div><dt>{esc(seasons[1][0])}: home {esc(tag)} spread</dt><dd>{lh.html()}</dd></div>'
                        f'<div><dt>{esc(seasons[1][0])}: {esc(tag)} Over</dt><dd>{lo.html()}</dd></div>')
        nxt = S.upcoming(today)
        best = [(r['ats'].pct, r['ats'].u, t) for t, r in S.team_rows().items() if r['gp'] >= MIN_CONF and r['ats'].n]
        top = max(best) if best else None
        members = ''.join(f'<span class="cf-ix-m" title="{esc(sport.code(t))}">{sport.badge(t, 20, root)}</span>' for t in S.members)
        cards += (f'<a class="st-card cf-ix" href="{root}{sp["slug"]}/conferences/{slug}/"><div class="st-head"><h4>{esc(name)}</h4></div>'
                  f'<div class="cf-ix-top">{conf_logo(slug, name, 56, root)}<div><p class="cf-ix-name">{esc(conf)}</p>'
                  f'<p class="cf-ix-n">{len(S.members)} teams · {len(S.finals)} conference games played</p></div></div>'
                  f'<dl class="cf-ix-dl"><div><dt>Home {esc(tag)} spread</dt><dd>{home.html()}</dd></div>'
                  f'<div><dt>{esc(tag)} Over</dt><dd>{over.html()}</dd></div>'
                  + (f'<div><dt>Best {esc(tag)} cover</dt><dd>{esc(sport.code(top[2]))} {top[0]}%</dd></div>' if top else '')
                  + (f'<div><dt>Next game</dt><dd>{esc(front.day_label(nxt[0][0]))}</dd></div>' if nxt else '')
                  + last + '</dl>'
                  + (f'<div class="cf-ix-mems" aria-hidden="true">{members}</div>' if members else '') + '</a>')
    return conf_nav(sp, None, root) + f'<div class="cf-ixs">{cards}</div>'


def with_desc(page, desc):
    """The page's own meta description (render_page keeps the sport's for most sections)."""
    return re.sub(r'(<meta name="description" content=")[^"]*(")', lambda m: m.group(1) + esc(desc) + m.group(2), page, count=1)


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
    names = ', '.join(x[1] for x in LAUNCH[sp['key']])
    meta = {'title': f'{word} Conference Betting Trends & Records | Run To Your Bets', 'h1': f'{word} Conferences', 'section': 'teams',
            'desc': (f'{word} betting by conference: {names}. Conference-only records, {tag.lower()} and game spreads, Overs, streaks and rematches.')}
    html = with_desc(render_page(template, 'sport', '', meta=meta, sport=sp, sport_body=index_page(sp, sport, doc, seasons, today, root)), meta['desc'])
    write_light(html, f"{sp['slug']}/conferences")
    n += 1
    sw = SPORT_WORD.get(sp['key'], sp['label'])
    for slug, name, conf in LAUNCH[sp['key']]:
        meta = {'title': f'{name} {sw} Betting Trends & Records | Run To Your Bets', 'h1': f'{name} {sw} Betting',
                'section': 'teams', 'icon': conf_logo(slug, name, 44, root),
                'desc': (f'{name} {sw.lower()} betting: every team\'s {tag.lower()} and game records in conference play, '
                         f'the next matchups and odds, streaks, trends and the {name} Tournament.')}
        body = conf_page(sp, sport, doc, seasons, slug, name, conf, today, root)
        write_light(with_desc(render_page(template, 'sport', '', meta=meta, sport=sp, sport_body=body), meta['desc']), f"{sp['slug']}/conferences/{slug}")
        n += 1
    return n
