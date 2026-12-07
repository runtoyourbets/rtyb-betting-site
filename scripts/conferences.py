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

One static page per conference, built from {slug}/data.json (this season)
and the history file (last season), a season pill at the top:
  Up next      the next conference games (the Slate's cards)
  Rematches    upcoming games between two teams that already met in
               conference play this season, with the first meeting
  Standings    every team's conference record: SU, 1H spread and O/U,
               game spread and O/U
  League       the conference's home / road / favorite / dog / Over rates
               in conference play, next to all of Division I
  Streaks      current runs of 3+ in conference games
Pages only for now: the main Picks, Trends and Streaks pages don't filter
by conference yet.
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
UP_NEXT = 12          # cards in Up next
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
def team_cell(S, slug, root):
    href = f"{root}{S.sp['slug']}/teams/{slug}/"
    return (f'<a class="cf-team" href="{href}">{S.sport.badge(slug, 22, root)}'
            f'<span class="tn-full">{esc(S.sport.team(slug).get("short") or S.sport.full_name(slug))}</span>'
            f'<span class="tn-short">{esc(S.sport.code(slug))}</span></a>')


def standings_html(S, root):
    rows = S.team_rows()
    ranked = sorted(rows.items(), key=lambda x: (x[1]['gp'] < MIN_CONF, -(x[1]['ats'].pct or -1), -x[1]['ats'].u, -x[1]['gp'], x[0]))
    tag = S.sp['segments'][0]['tag']
    heads = [('gp', 'Conf games'), ('su', 'Straight up'), ('ats', f'{tag} spread'), ('tot', f'{tag} Over'), ('gats', 'Game spread'), ('gtot', 'Game Over')]
    body = ''
    for slug, r in ranked:
        few = r['gp'] < MIN_CONF
        cells = ''.join(
            f'<td data-label="{esc(lbl)}">' + (str(r['gp']) if key == 'gp' else r[key].html(push=key not in ('su',))) + '</td>'
            for key, lbl in heads)
        body += f'<tr{" class=\"cf-few\"" if few else ""}><th scope="row">{team_cell(S, slug, root)}</th>{cells}</tr>'
    head = '<tr><th scope="col">Team</th>' + ''.join(f'<th scope="col">{esc(lbl)}</th>' for _, lbl in heads) + '</tr>'
    note = (f'<p class="cf-note">Conference games only, graded at the closing line. Ranked by {esc(tag)} cover %, '
            f'teams with {MIN_CONF}+ conference games first; the rest are muted until they get there. '
            'Spreads and totals: W-L-P (O-U-P).</p>')
    return f'<div class="st-card cf-card"><div class="st-head"><h4>Conference standings, betting</h4></div><table class="cf-tbl"><thead>{head}</thead><tbody>{body}</tbody></table>{note}</div>'


def league_html(S, d1):
    mine, all_ = S.league(S.finals), S.league(d1)
    rows = ''
    for (label, r), (_, a) in zip(mine, all_):
        rows += (f'<tr><th scope="row">{esc(label)}</th><td data-label="Conference">{r.html()}</td>'
                 f'<td data-label="Units">{front.units_pill(r.u, r.priced) if r.n else "-"}</td>'
                 f'<td data-label="All D-I">{(str(a.pct) + "%") if a.n else "-"}</td></tr>')
    head = '<tr><th scope="col">In conference play</th><th scope="col">Conference</th><th scope="col">Units</th><th scope="col">All D-I</th></tr>'
    return (f'<div class="st-card cf-card"><div class="st-head"><h4>League trends, conference play</h4></div>'
            f'<table class="cf-tbl cf-lg"><thead>{head}</thead><tbody>{rows}</tbody></table>'
            '<p class="cf-note">All D-I: the same bet in every Division I game that season, for comparison.</p></div>')


def streaks_html(S, root):
    xs = S.streaks()
    if not xs:
        return '<div class="st-card cf-card"><div class="st-head"><h4>Streaks in conference play</h4></div><p class="cf-note">No current runs of 3 or more yet.</p></div>'
    items = ''.join(f'<li class="cf-stk"><span class="sk-len {front.heat_cls(n)}">{n}</span>{team_cell(S, t, root)}<span class="cf-stk-w">{esc(w)} in a row</span></li>'
                    for n, t, w in xs[:20])
    return f'<div class="st-card cf-card"><div class="st-head"><h4>Streaks in conference play</h4></div><ul class="cf-stks">{items}</ul></div>'


def first_meeting(S, d, g):
    """'Dec 3: PUR 78-70 @ IU · 1H PUR -2.5 covered, Over 68.5'."""
    sc = f"{S.sport.code(g['away'])} {g.get('as')} @ {S.sport.code(g['home'])} {g.get('hs')}" if g.get('as') is not None else ''
    bits = [datetime.fromisoformat(d).strftime('%b %-d'), sc]
    r1, o1, tag = (g.get('res') or {}).get(S.k1) or {}, (g.get('odds') or {}).get(S.k1) or {}, S.sp['segments'][0]['tag']
    a = (o1.get('ats') or {}).get('away') or {}
    if isinstance(a.get('line'), (int, float)) and r1.get('ats') in ('W', 'L', 'P'):
        fav = 'away' if a['line'] < 0 else 'home'
        line = a['line'] if fav == 'away' else -a['line']
        res = side_res(r1, 'ats', fav)
        bits.append(f"{tag} {S.sport.code(g[fav])} {line:+g} {'covered' if res == 'W' else 'push' if res == 'P' else 'did not cover'}")
    t = o1.get('total') or {}
    if isinstance(t.get('line'), (int, float)) and r1.get('tot') in ('O', 'U', 'P'):
        bits.append(f"{tag} {'Over' if r1['tot'] == 'O' else 'Under' if r1['tot'] == 'U' else 'push'} {t['line']:g}")
    return ' · '.join(esc(b) for b in bits if b)


def rematches_html(S, today, root):
    xs = S.rematches(today)
    if not xs:
        return ''
    items = ''.join(
        f'<li class="cf-rm"><span class="cf-rm-g">{team_cell(S, g["away"], root)}<span class="cf-at">@</span>{team_cell(S, g["home"], root)}'
        f'<span class="cf-rm-d">{esc(front.when_txt(S.sport, d, g, today, datetime.now(timezone.utc)))}</span></span>'
        f'<span class="cf-rm-1">First meeting: {first_meeting(S, d0, g0)}</span></li>'
        for (d, g), (d0, g0) in xs[:12])
    return (f'<div class="st-card cf-card"><div class="st-head"><h4>Rematches</h4></div><ul class="cf-rms">{items}</ul>'
            '<p class="cf-note">Upcoming games between two teams that already met in conference play this season.</p></div>')


def up_next_html(S, today, root):
    xs = S.upcoming(today)[:UP_NEXT]
    if not xs:
        return '<p class="cf-note">No conference games on the schedule yet.</p>'
    now = datetime.now(timezone.utc)
    return f'<div class="sl-cards">{"".join(front.slate_card(S.sport, d, g, today, now, root, show_sport=False) for d, g in xs)}</div>'


def season_block(S, d1, today, root, label, this):
    n = len(S.finals)
    parts = []
    if this:
        parts.append(f'<div class="fr-head"><h2>Up next</h2></div>{up_next_html(S, today, root)}')
        rm = rematches_html(S, today, root)
        if rm:
            parts.append(rm)
    parts.append(f'<p class="cf-count">{n} conference game{"" if n == 1 else "s"} played{" so far" if this else ""} in {esc(label)}.</p>')
    parts.append(standings_html(S, root))
    parts.append(f'<div class="cf-two">{league_html(S, d1)}{streaks_html(S, root)}</div>')
    return ''.join(parts)


CF_JS = """<script>
(function() {
  var bar = document.getElementById('cfSeason');
  if (!bar) return;
  bar.addEventListener('click', function(e) {
    var b = e.target.closest('[data-cfs]');
    if (!b) return;
    bar.querySelectorAll('[data-cfs]').forEach(function(x) { x.setAttribute('aria-pressed', String(x === b)); });
    document.querySelectorAll('[data-cf-season]').forEach(function(x) { x.hidden = x.getAttribute('data-cf-season') !== b.getAttribute('data-cfs'); });
  });
})();
</script>"""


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
    blocks, pills, default = [], [], None
    for i, (label, games, this) in enumerate(seasons):
        S = Season(sp, doc.get('teams') or {}, games, conf)
        S.sport = sport
        d1 = [(d, g) for d, gs in games.items() for g in gs]
        # this season until it has a few conference games, then it opens on it (Dec 7)
        if default is None and (not this or len(S.finals) >= MIN_CONF * 2 or len(seasons) == 1):
            default = i
        blocks.append((i, season_block(S, d1, today, root, label, this)))
        pills.append((i, label + (' (this season)' if this else '')))
    default = 0 if default is None else default
    bar = ('<div class="seg-toggle cf-seasons" id="cfSeason" role="group" aria-label="Season">' + ''.join(
        f'<button class="seg-btn" type="button" data-cfs="{i}" aria-pressed="{str(i == default).lower()}">{esc(lbl)}</button>' for i, lbl in pills) + '</div>')
    body = ''.join(f'<section class="cf-season" data-cf-season="{i}"{"" if i == default else " hidden"}>{b}</section>' for i, b in blocks)
    return conf_nav(sp, slug, root) + bar + body + CF_JS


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
                'desc': (f'{name} {sw.lower()} betting in conference play: every team\'s {tag.lower()} and game spread and Over records, '
                         f'league trends, streaks and rematches.')}
        body = conf_page(sp, sport, doc, seasons, slug, name, conf, today, root)
        write_light(with_desc(render_page(template, 'sport', '', meta=meta, sport=sp, sport_body=body), meta['desc']), f"{sp['slug']}/conferences/{slug}")
        n += 1
    return n
