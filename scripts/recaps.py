"""Betting Recaps (Chris, Dec 21): a weekly recap per sport, in the writer's own words, with blocks built from our data.

Pages: /recaps/ (the newest recap of every sport that has one), /{sport}/recaps/ (that sport's archive, by season) and
/{sport}/recaps/{season}/week-{n}/ (the article). Content: content/recaps/{sport slug}/{season}/week-{n}.json
{status draft | live, sport, season, week, headline, dek, author (cd | dj | staff), published, body}. The body is the
writer's Markdown (### subheads, - lists, **bold**, [links](/nfl/stats/)) with block lines that the build fills in:
  [[results]]  the week's Results box: 1st Quarter / 1st Half / 2nd Half / Game pills, Week and Season columns
               (straight up and ATS by favorite-underdog and home-away, Over-Under; Chris's old recap table)
  [[dogs]]     underdogs that won outright, with the moneyline
  [[links]]    Where to go next pills (Best Bets, Picks, Odds, Line Moves, Trends, Stats, Teams, Due Factor...)
A week runs Tuesday to Monday (football). Only live recaps are built; the season is the one the games start in.
"""
import glob
import json
import os
import re
from collections import Counter
from datetime import date as Date, datetime, timedelta
from zoneinfo import ZoneInfo

import sports

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONTENT = os.path.join(ROOT, 'content', 'recaps')
HUB = 'recaps/'
NAME = 'Betting Recaps'
_ET = ZoneInfo('America/New_York')
SEGS = [('1q', '1st Quarter'), ('1p', '1st Period'), ('1i', '1st Inning'), ('f5', 'First 5'), ('1h', '1st Half'), ('2h', '2nd Half'),
        ('game', 'Game')]
# season recaps (Chris, Dec 21): /{sport}/recaps/{season}/{kind}/ beside the weeks
KINDS = {'early-season': 'Early Season', 'midseason': 'Midseason', 'all-star-break': 'All-Star Break', 'stretch-run': 'Stretch Run',
         'playoffs': 'Playoffs', 'bowls': 'Bowl Season', 'march-madness': 'March Madness', 'season-review': 'Season in Review'}
BASEBALL = ('mlb', 'ncaabase')
AUTHORS = {'cd': ('CD', 'best-bets/cd/'), 'dj': ('Donovan James', 'best-bets/dj/'), 'tom': ('Tom Andersen', 'best-bets/tom/'),
           'staff': ('RTYB Betting Staff', 'betting-staff/')}


def esc(s):
    return (str(s if s is not None else '').replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
            .replace('"', '&quot;'))


def docs(live_only=True):
    out = []
    for f in sorted(glob.glob(os.path.join(CONTENT, '*', '*', '*.json'))):
        name = os.path.basename(f)[:-5]
        if not (re.match(r'^week-\d+$', name) or name in KINDS):
            continue
        try:
            d = json.load(open(f, encoding='utf-8'))
        except (OSError, ValueError):
            continue
        if live_only and d.get('status') != 'live':
            continue
        d['_slug'] = f.split(os.sep)[-3]
        if name in KINDS:
            d['kind'], d['week'] = name, None
        out.append(d)
    return sorted(out, key=lambda d: (str(d.get('season')), d.get('end') or '', int(d.get('week') or 0)), reverse=True)


def slot(d):
    """week-15 or the season recap's kind."""
    return d['kind'] if d.get('kind') else f"week-{d['week']}"


def tag(d):
    """Week 15 / Season in Review; a week's own name when it has one ("label": Bowl Week 2, Chris, Dec 27)."""
    return KINDS[d['kind']] if d.get('kind') else d.get('label') or f"Week {d['week']}"


def rel(d):
    return f"{d['_slug']}/recaps/{d['season']}/{slot(d)}/"


def _sp(d):
    return next((s for s in sports.SPORTS if s['slug'] == d['_slug']), None)


# ---- the numbers -------------------------------------------------------------------------------------------------

def _data(slug):
    """The sport's games file: hockey's is sport.json, the others' shape (Chris, Dec 27: the first NHL recap)."""
    return os.path.join(ROOT, slug, 'sport.json' if slug == 'nhl' else 'data.json')


def _games(slug):
    try:
        data = json.load(open(_data(slug), encoding='utf-8'))
    except (OSError, ValueError):
        return []
    return [x for v in data.get('games', {}).values() for x in v]


def _day(x):
    return datetime.fromisoformat(x['start'].replace('Z', '+00:00')).astimezone(_ET).date()


def week_bounds(d):
    """The Tuesday to Monday week holding the recap's 'end' date (the Monday)."""
    end = Date.fromisoformat(d['end'])
    return end - timedelta(days=6), end


def _seg(x, s):
    return (x.get('res') or {}).get(s) or (x.get('fr') or {}).get(s)


def _home_line(x, s, ml=False):
    """The home spread; ml=True (baseball): -1 / +1 from the moneyline, the favorite by price."""
    o = (x.get('odds') or {}).get(s) or (x.get('fo') or {}).get(s) or {}
    if ml or (s == '1p' and not o.get('ats')):   # the 1st period has no puck line: the favorite is the moneyline's
        m = o.get('ml') or {}
        if isinstance(m.get('home'), (int, float)) and isinstance(m.get('away'), (int, float)) and m['home'] != m['away']:
            return -1 if m['home'] < m['away'] else 1
    try:
        return o['ats']['home']['line']
    except (KeyError, TypeError):
        return None


FLIP = {'W': 'L', 'L': 'W'}


def tally(xs, s, ml=False):
    """{su_fav, su_home, ats_fav, ats_home, ou}: Counters of W / L / T (from the favorite's or home team's side)."""
    c = {k: Counter() for k in ('su_fav', 'su_home', 'ats_fav', 'ats_home', 'ou', 'rfav_ats', 'hdog_ats', 'hdog_su', 'hfav_ats', 'rfi')}
    c['u'] = Counter()   # each row's units from its first side (favorite, home, Over, YRFI) at the posted price
    for x in xs:
        r = _seg(x, s)
        if not r:
            continue
        hl = _home_line(x, s, ml)
        uu = r.get('u') or {}
        su_u, ats_u, tot_u, rfi_u = (uu.get('su') or [0, 0]), (uu.get('ats') or [0, 0]), (uu.get('tot') or [0, 0]), (uu.get('rfi') or [0, 0])
        if r.get('rfi') in ('Y', 'N'):
            c['u']['rfi'] += rfi_u[0]
        if r.get('su') in ('W', 'L', 'T'):
            c['u']['su_home'] += su_u[1]
        if r.get('ats') in ('W', 'L', 'P'):
            c['u']['ats_home'] += ats_u[1]
        if r.get('tot') in ('O', 'U', 'P'):
            c['u']['ou'] += tot_u[0]
        if hl:
            fh = hl < 0
            if r.get('su') in ('W', 'L', 'T'):
                c['u']['su_fav'] += su_u[1] if fh else su_u[0]
                if not fh:
                    c['u']['hdog_su'] += su_u[1]
            if r.get('ats') in ('W', 'L', 'P'):
                c['u']['ats_fav'] += ats_u[1] if fh else ats_u[0]
                if fh:
                    c['u']['hfav_ats'] += ats_u[1]
                else:
                    c['u']['rfav_ats'] += ats_u[0]
                    c['u']['hdog_ats'] += ats_u[1]
        if r.get('rfi') in ('Y', 'N'):
            c['rfi'][r['rfi']] += 1
        su_h, ats_h = FLIP.get(r.get('su'), r.get('su')), FLIP.get(r.get('ats'), r.get('ats'))
        if r.get('su') in ('W', 'L', 'T'):
            c['su_home'][su_h] += 1
        if r.get('ats') in ('W', 'L', 'P'):
            c['ats_home'][ats_h] += 1
        if r.get('tot') in ('O', 'U', 'P'):
            c['ou'][r['tot']] += 1
        if hl:
            fav_home = hl < 0
            if r.get('su') in ('W', 'L', 'T'):
                c['su_fav'][su_h if fav_home else r['su']] += 1
            if r.get('ats') in ('W', 'L', 'P'):
                c['ats_fav'][ats_h if fav_home else r['ats']] += 1
                if fav_home:
                    c['hfav_ats'][ats_h] += 1
                else:
                    c['rfav_ats'][r['ats']] += 1
                    c['hdog_ats'][ats_h] += 1
            if not fav_home and r.get('su') in ('W', 'L', 'T'):
                c['hdog_su'][su_h] += 1
    return c


def pct(cn, a='W', b='L'):
    n = cn.get(a, 0) + cn.get(b, 0)
    return f" ({round(100 * cn.get(a, 0) / n)}%)" if n else ''


def rec(cn, a='W', b='L'):
    t = cn.get('T', 0) + cn.get('P', 0)
    return f"{cn.get(a, 0):,}-{cn.get(b, 0):,}" + (f"-{t:,}" if t else '')


def pu_cell(cn, a, b, units):
    """A record cell (Chris, Dec 22): the record, then its % in parentheses (green 53%+, red 47% and under) or, under the
    Units pill, the units at the posted price."""
    if not sum(cn.values()):
        return '<td>-</td>'
    n = cn.get(a, 0) + cn.get(b, 0)
    p = round(100 * cn.get(a, 0) / n) if n else None
    tone = '' if p is None else ' rc-g' if p >= 53 else ' rc-r' if p <= 47 else ''
    pc = f' <span class="rc-pc{tone}">({p}%)</span>' if p is not None else ''
    return f'<td><span class="nw">{rec(cn, a, b)}</span>{pc} {_u(units)}</td>'


def pc_cell(cn, a, b, hi=55, lo=45):
    n = cn.get(a, 0) + cn.get(b, 0)
    if not n:
        return '<td>-</td>'
    p = round(100 * cn.get(a, 0) / n)
    tone = ' rc-g' if p >= hi else ' rc-r' if p <= lo else ''
    return f'<td><span class="nw">{rec(cn, a, b)}</span> <span class="rc-pc{tone}">({p}%)</span></td>'


def pu_toggle(uid):
    return (f'<div class="seg-toggle rc-vt" role="group" aria-label="Show"><button type="button" class="seg-btn" data-rcv="p" aria-pressed="true">%</button>'
            f'<button type="button" class="seg-btn rc-ubtn" data-rcv="u" aria-pressed="false">Units</button></div>')


ROWS = [('SU: Faves-Dogs', 'su_fav', 'W', 'L'), ('SU: Home-Away', 'su_home', 'W', 'L'),   # short words (Chris, Dec 27)
        ('ATS: Faves-Dogs', 'ats_fav', 'W', 'L'), ('ATS: Home-Away', 'ats_home', 'W', 'L'),
        ('Total: Over-Under', 'ou', 'O', 'U'), ('YRFI-NRFI', 'rfi', 'Y', 'N')]


def words(d, lab):
    """Each sport's own words: Run Line (baseball), Puck Line (NHL) for ATS."""
    k = (_sp(d) or {}).get('key')
    return lab.replace('ATS', 'Run Line' if k in BASEBALL else 'Puck Line' if k == 'nhl' else 'ATS')


def row_head(d, lab):
    """A Results row's name: Favorites-Underdogs spelled out where there's room, Favs-Dogs on phones (Chris, Jan 2)."""
    return esc(words(d, lab)).replace('Faves-Dogs', '<span class="rc-lg">Favorites-Underdogs</span><span class="rc-sm">Favs-Dogs</span>')


def is_ml(d):
    return (_sp(d) or {}).get('key') in BASEBALL


def numbers(d):
    """The week's and the season's games (lined, final, regular season and playoffs of this season)."""
    k = (_sp(d) or {}).get('key')
    year = int(d['season'])
    # the season the games start in: football Aug, basketball / hockey Sept on; baseball and the WNBA the calendar year
    start = Date(year, 1, 1) if k in ('mlb', 'ncaabase', 'wnba') else Date(year, 8, 1)
    stop = Date(year, 12, 31) if k in ('mlb', 'ncaabase', 'wnba') else Date(year + 1, 7, 31)
    hi = Date.fromisoformat(d['end']) if d.get('end') else stop
    xs = [x for x in _games(d['_slug']) if x.get('as') is not None and (x.get('res') or x.get('fr'))]
    season = [x for x in xs if start <= _day(x) <= min(hi, stop)]
    if d.get('kind'):
        return [x for x in season if not x.get('post')], season
    lo, hi = week_bounds(d)
    week = [x for x in xs if lo <= _day(x) <= hi]
    return week, season


def results_block(d):
    week, season = numbers(d)
    if not week:
        return ''
    ml = is_ml(d)
    kind = bool(d.get('kind'))
    post = [x for x in season if x.get('post')]
    uid = f"rc{slot(d)}"
    segs = [(k, n) for k, n in SEGS if any(_seg(x, k) for x in week)]
    on = segs[0][0] if segs else 'game'   # opens on the first segment (Chris, Dec 22)
    pills = ''.join(f'<button type="button" class="seg-btn" data-rcs="{uid}-{k}" aria-pressed="{"true" if k == on else "false"}">{esc(n)}</button>'
                    for k, n in segs)
    cols = ([('Regular Season', week)] + ([('Postseason', post)] if post else [])) if kind else [(tag(d), week), ('Season', season)]
    boxes = ''
    for k, n in segs:
        ts = [tally(g, k, ml) for _, g in cols]
        rows = ''.join(f'<tr><th scope="row">{row_head(d, lab)}</th>' + ''.join(pu_cell(t[key], a, b, t['u'][key]) for t in ts) + '</tr>'
                       for lab, key, a, b in ROWS if any(sum(t[key].values()) for t in ts))
        head = ''.join(f'<th scope="col">{esc(c)}</th>' for c, _ in cols)
        boxes += (f'<div data-rcp="{uid}-{k}"{"" if k == on else " hidden"}><table class="rc-tab"><thead><tr><th scope="col">{esc(n)}</th>'
                  f'{head}</tr></thead><tbody>{rows}</tbody></table></div>')
    e = Date.fromisoformat(d['end']) if d.get('end') and d.get('kind') in ('early-season', 'midseason') else None
    through = f' through {e.strftime("%b")}. {e.day}' if e else ''
    note = (f'The {esc(season_word(_sp(d), str(d["season"])))} season, every lined game{through}.' if kind
            else f'{esc(tag(d))} and the season through it.')
    title = 'The season by the numbers' if kind else f'{esc(tag(d))} by the numbers'   # a heading of its own (Chris, Dec 27)
    head = '' if re.search(r'^## .*by the numbers\s*$', d.get('body') or '', flags=re.M) else f'<h2>{title}</h2>'   # the writer's own, with an intro
    return (f'{head}<div class="rc-res rc-pu"><div class="rc-tg"><div class="seg-toggle" role="group" aria-label="Segment">{pills}</div>{pu_toggle(uid)}</div>{boxes}'
            f'<p class="rc-note">{note} Ties and pushes are the third number. Units: 1 unit a bet at the posted price, from the first side named.</p></div>')


def _sport_obj(d):
    import front
    sp = _sp(d)
    return front.Sport(sp) if sp else None


def _pills(uid, segs, on='game'):
    return ('<div class="seg-toggle" role="group" aria-label="Segment">' + ''.join(
        f'<button type="button" class="seg-btn" data-rcs="{uid}-{k}" aria-pressed="{"true" if k == on else "false"}">{esc(n)}</button>'
        for k, n in segs) + '</div>')


def _pane(uid, k, html, on='game'):
    return f'<div data-rcp="{uid}-{k}"{"" if k == on else " hidden"}>{html}</div>'


def dogs_block(d, root):
    """Underdogs that won outright (Chris, Dec 21: logos, cards across the row, no empty space)."""
    week, _ = numbers(d)
    S = _sport_obj(d)
    rows = []
    for x in week:
        ml = ((x.get('fo') or {}).get('game') or {}).get('ml') or x.get('fml') or {}
        for side, other in (('away', 'home'), ('home', 'away')):
            p = ml.get(side)
            me, op = (x['as'], x['hs']) if side == 'away' else (x['hs'], x['as'])
            if p is not None and p > 100 and me > op:
                nm = lambda t: esc((S.team(t).get('short') if S else '') or t.upper())
                logo = S.badge(x[side], 40, root) if S else ''
                ologo = S.badge(x[other], 20, root) if S else ''
                name = S.link(x[side], nm(x[side]), root, cls='') if S else nm(x[side])
                rows.append((p, f'<div class="rc-dog">{logo}<span class="rc-dt"><span class="rc-dn">{name} <span class="rc-dp">+{p}</span></span>'
                                f'<span class="rc-dr">beat {ologo} {nm(x[other])}, <span class="nw">{me}-{op}</span></span></span></div>'))
    if not rows:
        return ''
    rows.sort(key=lambda r: -r[0])
    n, top = len(rows), rows[:5]   # five, not every one (Chris, Dec 27: "you got 16 dogs here")
    note = f'<p class="rc-note">{n} underdogs won outright this week. These paid the most.</p>' if n > 5 else ''
    return (f'<div class="rc-box"><h3 class="rc-bh">{"Top 5 upsets" if n >= 5 else "Upsets of the week"}</h3>'
            f'<div class="rc-dogs rc-fill">{"".join(r for _, r in top)}</div>{note}</div>')


SEASON_ROWS = [('Favorites ATS', 'ats_fav', 'W', 'L'), ('Road favorites ATS', 'rfav_ats', 'W', 'L'),
               ('Home favorites ATS', 'hfav_ats', 'W', 'L'), ('Home underdogs ATS', 'hdog_ats', 'W', 'L'),
               ('Home underdogs straight up', 'hdog_su', 'W', 'L'), ('Home teams ATS', 'ats_home', 'W', 'L'),
               ('Over-Under', 'ou', 'O', 'U')]


def season_block(d, root):
    """Season to date (Chris, Dec 21: "a table... with a toggle from the stats page... View more stats")."""
    _, season = numbers(d)
    if not season:
        return ''
    uid = f"rcs{slot(d)}"
    segs = [(k, n) for k, n in SEGS if any(_seg(x, k) for x in season)]
    on = segs[0][0] if segs else 'game'
    panes = ''
    for k, n in segs:
        c = tally(season, k, is_ml(d))
        rows = ''.join(f'<tr><th scope="row">{esc(words(d, lab))}</th>{pu_cell(c[key], a, b, c["u"][key])}</tr>'
                       for lab, key, a, b in SEASON_ROWS + [('YRFI-NRFI', 'rfi', 'Y', 'N')] if sum(c[key].values()))
        panes += _pane(uid, k, f'<table class="rc-tab rc-pct"><thead><tr><th scope="col">{esc(n)}</th><th scope="col">Season</th>'
                               f'</tr></thead><tbody>{rows}</tbody></table>', on)
    sp = _sp(d)
    return (f'<div class="rc-res rc-pu"><div class="rc-tg">{_pills(uid, segs, on)}{pu_toggle(uid)}</div>{panes}<p class="rc-note">{len(season)} games this season. '
            f'<a href="{root}{d["_slug"]}/stats/">View more {esc(sports.seo_name(sp) if sp else "")} stats &rarr;</a></p></div>')


def weeks_of(d, xs):
    """Tuesday-to-Monday weeks back from the recap's week: [(label, games)], newest first."""
    lo, hi = week_bounds(d)
    out = []
    for i in range(5):
        a, b = lo - timedelta(days=7 * i), hi - timedelta(days=7 * i)
        g = [x for x in xs if a <= _day(x) <= b]
        if g:
            out.append((f"Week {int(d['week']) - i}", g))
    return out


def due_block(d, root):
    """Due Factor (Chris, Dec 22): the last 5 weeks by number, every market from its first side (Home, Favorites ML,
    Favorites ATS, Over); green when that side took the week, red when it lost it."""
    _, season = numbers(d)
    if d.get('kind'):
        return ''
    wk = weeks_of(d, season)
    if not wk:
        return ''
    uid = f"rcd{slot(d)}"
    segs = [(k, n) for k, n in SEGS if any(_seg(x, k) for x in season)]
    on = segs[0][0] if segs else 'game'
    ml = is_ml(d)
    cols = [('Home', 'su_home', 'W', 'L'), ('Favorites ML', 'su_fav', 'W', 'L')] + ([] if ml else [(words(d, 'Favorites ATS'), 'ats_fav', 'W', 'L')]) + [('Over', 'ou', 'O', 'U')]

    def cell(cn, a, b):
        if not sum(cn.values()):
            return '<td>-</td>'
        n = cn.get(a, 0) + cn.get(b, 0)
        p = f' <span class="rc-pc">({round(100 * cn.get(a, 0) / n)}%)</span>' if n else ''
        cls = ' class="res-push"' if cn.get(a, 0) == cn.get(b, 0) else ' class="res-win"' if cn.get(a, 0) > cn.get(b, 0) else ' class="res-loss"'
        return f'<td{cls}><span class="nw">{rec(cn, a, b)}</span>{p}</td>'
    panes = ''
    every = cols
    for k, n in segs:
        rows = ''
        done = [(lab, tally(g, k, ml)) for lab, g in wk]
        cols = [z for z in every if any(sum(c[z[1]].values()) for _, c in done)]   # no puck line in the 1st period: no empty column
        for lab, c in done:
            if not any(sum(c[key].values()) for _, key, _a, _b in cols):
                continue
            rows += f'<tr><th scope="row">{esc(lab.replace("Week ", ""))}</th>' + ''.join(cell(c[key], a, b) for _, key, a, b in cols) + '</tr>'
        if rows:
            head = ''.join(f'<th scope="col">{esc(t)}</th>' for t, *_ in cols)
            panes += _pane(uid, k, f'<table class="rc-tab rc-due"><thead><tr><th scope="col">Week</th>{head}</tr></thead><tbody>{rows}</tbody></table>', on)
    if not panes:
        return ''
    segs = [z for z in segs if f'data-rcp="{uid}-{z[0]}"' in panes]
    on = segs[0][0]
    return (f'<div class="rc-res">{_pills(uid, segs, on)}{panes}<p class="rc-note">Green: the home team, the favorite or the Over took the week. '
            f'Red: it lost the week. Gold: an even week. <a href="{root}{d["_slug"]}/due-factor/">View the Due Factor &rarr;</a></p></div>')


# ---- season recap blocks (Chris, Dec 21: "a leaderboard box... best and worst teams, similar to the awards... the
# longest streak, good and bad... pitchers... day of the week, combos... a fun fact... did the regular season translate")

def _teams(d):
    try:
        return json.load(open(_data(d['_slug']), encoding='utf-8')).get('teams', {})
    except (OSError, ValueError):
        return {}


def _u(v):
    v = 0.0 if abs(v) < 0.05 else v
    return f'<span class="tm-u {"pos" if v > 0.5 else "neg" if v < -0.5 else ""}">{"+" if v > 0 else ""}{v:.1f}u</span>'


def _team_rows(xs, k, T):
    """{team: {market: [w, l, units]}} from each team's side: ml (su), ats, over, under; 1st inning yrfi / nrfi."""
    out = {}
    for x in xs:
        r = _seg(x, k)
        if not r:
            continue
        u = r.get('u') or {}
        for i, side in enumerate(('away', 'home')):
            t = x.get(side)
            if t not in T:
                continue
            m = out.setdefault(t, {})
            res = lambda v, me: 'W' if v == me else 'L' if v in ('W', 'L') and v != me else None
            if r.get('su') in ('W', 'L') and u.get('su'):
                won = (r['su'] == 'W') == (side == 'away')
                a = m.setdefault('ml', [0, 0, 0.0]); a[0 if won else 1] += 1; a[2] += u['su'][i]
            if r.get('ats') in ('W', 'L') and u.get('ats'):
                won = (r['ats'] == 'W') == (side == 'away')
                a = m.setdefault('ats', [0, 0, 0.0]); a[0 if won else 1] += 1; a[2] += u['ats'][i]
            if r.get('tot') in ('O', 'U') and u.get('tot'):
                for key, j, hit in (('over', 0, 'O'), ('under', 1, 'U')):
                    a = m.setdefault(key, [0, 0, 0.0]); a[0 if r['tot'] == hit else 1] += 1; a[2] += u['tot'][j]
            if r.get('rfi') in ('Y', 'N') and u.get('rfi'):
                for key, j, hit in (('yrfi', 0, 'Y'), ('nrfi', 1, 'N')):
                    a = m.setdefault(key, [0, 0, 0.0]); a[0 if r['rfi'] == hit else 1] += 1; a[2] += u['rfi'][j]
    return out


def _mk_names(d):
    return {'ml': 'Moneyline', 'ats': words(d, 'ATS'), 'over': 'Over', 'under': 'Under', 'yrfi': 'YRFI', 'nrfi': 'NRFI'}


def _who(S, t, root, size=28):
    if not S:
        return esc(t)
    nm = esc((S.team(t).get('short')) or t.upper())
    return f'<span class="rc-who">{S.badge(t, size, root)}{S.link(t, nm, root, cls="")}</span>'


def leaders_block(d, root):
    """Best and worst team in each market by units, per segment (the Awards' way)."""
    _, season = numbers(d)
    reg = [x for x in season if not x.get('post')]
    if not reg:
        return ''
    S, T, names = _sport_obj(d), _teams(d), _mk_names(d)
    uid = f"rcl{slot(d)}"
    segs = [(k, n) for k, n in SEGS if any(_seg(x, k) for x in reg)]
    panes = ''
    inn = _team_rows(reg, '1i', T) if any(_seg(x, '1i') for x in reg) else {}
    for k, n in segs:
        rows = _team_rows(reg, k, T)
        if k == 'game' and inn:   # the 1st inning on the default pane too (Chris, Dec 22: "where's the no runs first inning?")
            for t, m in inn.items():
                for mk in ('nrfi', 'yrfi'):
                    if mk in m:
                        rows.setdefault(t, {})[mk] = m[mk]
        cards = ''
        for mk in ('ml', 'ats', 'over', 'under', 'nrfi', 'yrfi'):
            pool = [(t, m[mk]) for t, m in rows.items() if mk in m and m[mk][0] + m[mk][1] >= 10]
            if len(pool) < 4:
                continue
            best = max(pool, key=lambda z: z[1][2]); worst = min(pool, key=lambda z: z[1][2])
            # the chip and the team on one line, the record always on the line under it (Chris, Dec 22: no wrapping)
            line = lambda z, tg: (f'<div class="rc-lb">{tg}{_who(S, z[0], root)}</div><div class="rc-lr rc-lr2"><span class="nw">{z[1][0]}-{z[1][1]}</span> '
                                  f'({round(100 * z[1][0] / (z[1][0] + z[1][1]))}%) {_u(z[1][2])}</div>')
            cards += (f'<div class="rc-lc"><div class="rc-lh">{esc(names[mk])}</div>{line(best, "<span class=rc-tagb>Best</span>")}'
                      f'{line(worst, "<span class=rc-tagw>Worst</span>")}</div>')
        if cards:   # 4 cards: one row of 4; 6: two rows of 3 (Chris, Dec 22: no empty space)
            panes += _pane(uid, k, f'<div class="rc-lgrid rc-ln{cards.count(chr(60) + "div class=" + chr(34) + "rc-lc")}">{cards}</div>')
    if not panes:
        return ''
    return (f'<div class="rc-res rc-leaders">{_pills(uid, [z for z in segs if f"{uid}-{z[0]}" in panes])}{panes}'
            f'<p class="rc-note">Regular season, ranked by units at the posted price (1 unit a bet). 10+ games.</p></div>')


def streaks_block(d, root):
    """The season's longest runs, good and bad: wins, losses, covers, non-covers, Overs, Unders (the full game)."""
    _, season = numbers(d)
    S, T = _sport_obj(d), _teams(d)
    seq = {}
    for x in sorted(season, key=lambda x: x['start']):
        r = _seg(x, 'game')
        if not r:
            continue
        for side in ('away', 'home'):
            t = x.get(side)
            if t not in T:
                continue
            a = seq.setdefault(t, [])
            flip = side == 'home'
            su = FLIP.get(r.get('su'), r.get('su')) if flip else r.get('su')
            ats = FLIP.get(r.get('ats'), r.get('ats')) if flip else r.get('ats')
            r1 = _seg(x, '1i') or {}
            a.append((su, ats, r.get('tot'), _day(x), r1.get('rfi')))
    kinds = [('Longest winning streak', 0, 'W', True), ('Longest losing streak', 0, 'L', False),
             (f'Longest {words(d, "ATS")} cover streak'.replace('ATS cover', 'cover'), 1, 'W', True),
             (f'Longest {words(d, "ATS")} skid'.replace('ATS skid', 'non-cover streak'), 1, 'L', False),
             ('Longest Over streak', 2, 'O', True), ('Longest Under streak', 2, 'U', True)]
    if any(g[4] in ('Y', 'N') for a in seq.values() for g in a):   # baseball: the 1st inning too (Chris, Dec 22)
        kinds += [('Longest NRFI streak', 4, 'N', True), ('Longest YRFI streak', 4, 'Y', True)]
    cards = ''
    for lab, i, want, good in kinds:
        best = None
        for t, a in seq.items():
            run, start = 0, None
            for g in a:
                if g[i] == want:
                    run += 1; start = start or g[3]
                    if not best or run > best[1]:
                        best = (t, run, start, g[3])
                elif g[i] in ('W', 'L', 'O', 'U', 'Y', 'N'):
                    run, start = 0, None
        if best and best[1] >= 3:
            fmt = lambda x: x.strftime('%b') + ('.' if x.month != 5 else '') + f' {x.day}'
            tone = 'rc-good' if good else 'rc-bad'
            cards += (f'<div class="rc-lc"><div class="rc-lh">{esc(lab)}</div><div class="rc-sk"><span class="rc-big {tone}">{best[1]}</span>'
                      f'{_who(S, best[0], root)}</div><div class="rc-sd">{fmt(best[2])} - {fmt(best[3])}</div></div>')
    return f'<div class="rc-lgrid rc-streaks">{cards}</div>' if cards else ''


def pitchers_block(d, root):
    """MLB starters (15+ starts): their team's moneyline and the total in their starts, plus the NRFI."""
    if (_sp(d) or {}).get('key') != 'mlb':
        return ''
    _, season = numbers(d)
    reg = [x for x in season if not x.get('post')]
    S = _sport_obj(d)
    P = {}
    for x in reg:
        g, i1 = _seg(x, 'game'), _seg(x, '1i')
        if not g:
            continue
        u = g.get('u') or {}
        for i, side, key in ((0, 'away', 'asp'), (1, 'home', 'hsp')):
            sp = x.get(key) or {}
            if not sp.get('name'):
                continue
            p = P.setdefault(sp['name'], {'team': x[side], 'ml': [0, 0, 0.0], 'over': [0, 0, 0.0], 'under': [0, 0, 0.0], 'nrfi': [0, 0, 0.0],
                                          'yrfi': [0, 0, 0.0], 'f5': [0, 0, 0.0]})
            p['team'] = x[side]
            if g.get('su') in ('W', 'L') and u.get('su'):
                won = (g['su'] == 'W') == (side == 'away'); p['ml'][0 if won else 1] += 1; p['ml'][2] += u['su'][i]
            if g.get('tot') in ('O', 'U') and u.get('tot'):
                for k2, j, hit in (('over', 0, 'O'), ('under', 1, 'U')):
                    p[k2][0 if g['tot'] == hit else 1] += 1; p[k2][2] += u['tot'][j]
            if i1 and i1.get('rfi') in ('Y', 'N') and (i1.get('u') or {}).get('rfi'):
                p['nrfi'][0 if i1['rfi'] == 'N' else 1] += 1; p['nrfi'][2] += i1['u']['rfi'][1]
                p['yrfi'][0 if i1['rfi'] == 'Y' else 1] += 1; p['yrfi'][2] += i1['u']['rfi'][0]
            f5 = _seg(x, 'f5')
            if f5 and f5.get('su') in ('W', 'L') and (f5.get('u') or {}).get('su'):
                won = (f5['su'] == 'W') == (side == 'away'); p['f5'][0 if won else 1] += 1; p['f5'][2] += f5['u']['su'][i]
    pool = {n: p for n, p in P.items() if sum(p['ml'][:2]) >= 15}
    if len(pool) < 5:
        return ''
    picks = [('Best moneyline starter', 'ml', max, True), ('Worst moneyline starter', 'ml', min, False),
             ('Best First 5 starter', 'f5', max, True), ('Best Under starter', 'under', max, True), ('Best Over starter', 'over', max, True),
             ('Best NRFI starter', 'nrfi', max, True), ('Best YRFI starter', 'yrfi', max, True)]
    cards = ''
    for lab, mk, f, good in picks:
        n, p = f(pool.items(), key=lambda z: z[1][mk][2])
        w, l, uu = p[mk]
        cards += (f'<div class="rc-lc"><div class="rc-lh">{esc(lab)}</div><div class="rc-lb"><span class="rc-pn">{esc(n)}</span>'
                  f'{_who(S, p["team"], root, 22)}</div><div class="rc-lr">Team {"went" if mk == "ml" else ""} <span class="nw">{w}-{l}</span> '
                  f'{"in his starts" if mk == "ml" else ({"under": "Under", "over": "Over", "nrfi": "NRFI", "yrfi": "YRFI", "f5": "on the First 5 moneyline"}[mk] + " in his starts")} {_u(uu)}</div></div>')
    return (f'<div class="rc-lgrid">{cards}</div><p class="rc-note">Regular season, 15+ starts. The record is his team\'s in the games he '
            f'started, at the posted price.</p>')


DAYS = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']


def nrfi_block(d, root):
    """Baseball's 1st inning for the season (Chris, Dec 22): NRFI / YRFI league-wide at the posted price, the best NRFI and
    YRFI teams by units, and NRFI by month."""
    _, season = numbers(d)
    reg = [x for x in season if not x.get('post')]
    post = [x for x in season if x.get('post')]
    def tal(xs):
        c, u = Counter(), [0.0, 0.0]
        for x in xs:
            r = _seg(x, '1i') or {}
            if r.get('rfi') in ('Y', 'N'):
                c[r['rfi']] += 1
                uu = (r.get('u') or {}).get('rfi')
                if uu:
                    u[0] += uu[0]; u[1] += uu[1]
        return c, u
    c, u = tal(reg)
    n = c['N'] + c['Y']
    if n < 50:
        return ''
    S, T = _sport_obj(d), _teams(d)
    pc = lambda a, b: round(100 * a / (a + b)) if a + b else 0
    tiles = (f'<div class="rc-stat"><span class="rc-sv">{pc(c["N"], c["Y"])}%</span><span class="rc-sl">NRFI, regular season</span>'
             f'<span class="rc-sn"><span class="nw">{c["N"]:,}-{c["Y"]:,}</span> {_u(u[1])}</span></div>'
             f'<div class="rc-stat"><span class="rc-sv">{pc(c["Y"], c["N"])}%</span><span class="rc-sl">YRFI, regular season</span>'
             f'<span class="rc-sn"><span class="nw">{c["Y"]:,}-{c["N"]:,}</span> {_u(u[0])}</span></div>')
    pcn, pu = tal(post)
    if pcn['N'] + pcn['Y'] >= 5:
        tiles += (f'<div class="rc-stat"><span class="rc-sv">{pc(pcn["N"], pcn["Y"])}%</span><span class="rc-sl">NRFI, postseason</span>'
                  f'<span class="rc-sn"><span class="nw">{pcn["N"]}-{pcn["Y"]}</span> {_u(pu[1])}</span></div>')
    rows = _team_rows(reg, '1i', T)
    def top(mk):
        pool = sorted(((t, m[mk]) for t, m in rows.items() if mk in m and m[mk][0] + m[mk][1] >= 30), key=lambda z: -z[1][2])[:5]
        return ''.join(f'<div class="rc-lb"><span class="rc-rk">{i}</span>{_who(S, t, root)}<span class="rc-lr"><span class="nw">{a[0]}-{a[1]}</span> '
                       f'({pc(a[0], a[1])}%) {_u(a[2])}</span></div>' for i, (t, a) in enumerate(pool, 1))
    cards = (f'<div class="rc-lc"><div class="rc-lh">Best NRFI teams</div>{top("nrfi")}</div>'
             f'<div class="rc-lc"><div class="rc-lh">Best YRFI teams</div>{top("yrfi")}</div>')
    months = ''
    by = {}
    for x in reg:
        by.setdefault(_day(x).month, []).append(x)
    for mth in sorted(by):
        mc, mu = tal(by[mth])
        if mc['N'] + mc['Y'] < 20:
            continue
        hi = pc(mc['N'], mc['Y'])
        cls = ''
        months += (f'<tr><th scope="row">{Date(2000, mth, 1).strftime("%B")}</th><td>{mc["N"] + mc["Y"]}</td>'
                   f'<td><span class="nw">{mc["N"]}-{mc["Y"]}</span> <span class="rc-pc{" rc-g" if hi >= 55 else " rc-r" if hi <= 45 else ""}">({hi}%)</span></td><td>{_u(mu[1])}</td></tr>')
    table = (f'<table class="rc-tab"><thead><tr><th scope="col">NRFI by month</th><th scope="col">Games</th><th scope="col">NRFI-YRFI</th>'
             f'<th scope="col">NRFI units</th></tr></thead><tbody>{months}</tbody></table>') if months else ''
    return (f'<div class="rc-stats">{tiles}</div><div class="rc-lgrid">{cards}</div>{table}'
            f'<p class="rc-note">NRFI: no run in the 1st inning. YRFI: a run scores. Units at the posted price (1 unit a bet), each team\'s games, 30+. '
            f'<a href="{root}{d["_slug"]}/stats/">View more MLB stats &rarr;</a></p>')


def dow_block(d, root):
    """Day of the week: favorites straight up and against the spread, and the Over, each weekday (the full game)."""
    _, season = numbers(d)
    reg = [x for x in season if not x.get('post')]
    ml = is_ml(d)
    rows = ''
    for i, dn in enumerate(DAYS):
        g = [x for x in reg if _day(x).weekday() == i]
        if len(g) < 10:
            continue
        c = tally(g, 'game', ml)
        cell = pc_cell
        rows += f'<tr><th scope="row">{dn}</th><td>{len(g)}</td>{cell(c["su_fav"], "W", "L")}{cell(c["ats_fav"], "W", "L")}{cell(c["ou"], "O", "U")}</tr>'
    if not rows:
        return ''
    return (f'<table class="rc-tab rc-dow"><thead><tr><th scope="col">Game, by day</th><th scope="col">Games</th><th scope="col">Favorites SU</th>'
            f'<th scope="col">{esc(words(d, "Favorites ATS"))}</th><th scope="col">Over-Under</th></tr></thead><tbody>{rows}</tbody></table>'
            f'<p class="rc-note">Regular season. Green: 55% or more for the favorite or the Over; red: 45% or less. <a href="{root}{d["_slug"]}/stats/day-of-week/">View Day of Week &rarr;</a></p>')


def combos_block(d, root):
    """Pairings: how the side and the total landed together (the full game), favorite / underdog by the moneyline."""
    _, season = numbers(d)
    reg = [x for x in season if not x.get('post')]
    c = Counter()
    for x in reg:
        r = _seg(x, 'game')
        hl = _home_line(x, 'game', True)
        if not r or not hl or r.get('su') not in ('W', 'L') or r.get('tot') not in ('O', 'U'):
            continue
        fav_won = (r['su'] == 'W') == (hl > 0)   # hl > 0: the away team is the favorite
        c[('Favorite' if fav_won else 'Underdog') + ' won, ' + ('Over' if r['tot'] == 'O' else 'Under')] += 1
    n = sum(c.values())
    if n < 20:
        return ''
    tiles = ''.join(f'<div class="rc-stat"><span class="rc-sv">{round(100 * v / n)}%</span><span class="rc-sl">{esc(k)}</span><span class="rc-sn">{v:,} games</span></div>'
                    for k, v in c.most_common())
    return (f'<div class="rc-stats rc-combos">{tiles}</div><p class="rc-note">Regular season, the full game: who won straight up and where the '
            f'total landed. <a href="{root}{d["_slug"]}/stats/combos/">View Combos &rarr;</a></p>')


def facts_block(d, root):
    """Fun facts from the season: the biggest upset, the biggest cover, the total missed by the most each way."""
    _, season = numbers(d)
    S = _sport_obj(d)
    nm = lambda t: esc((S.team(t).get('short') if S else '') or t.upper())
    best = {}
    for x in season:
        fo = (x.get('fo') or {}).get('game') or {}
        ml = fo.get('ml') or {}
        a, h = x['as'], x['hs']
        for side, me, op in (('away', a, h), ('home', h, a)):
            p = ml.get(side)
            if isinstance(p, (int, float)) and p > 0 and me > op and (not best.get('upset') or p > best['upset'][0]):
                best['upset'] = (p, x, side)
        t = (fo.get('total') or {}).get('line')
        if isinstance(t, (int, float)):
            diff = a + h - t
            if not best.get('over') or diff > best['over'][0]:
                best['over'] = (diff, x, t)
            if not best.get('under') or diff < best['under'][0]:
                best['under'] = (diff, x, t)
        hl = ((fo.get('ats') or {}).get('home') or {}).get('line')
        if isinstance(hl, (int, float)):
            m = (h - a) + hl
            for side, mm in (('home', m), ('away', -m)):
                if not best.get('cover') or mm > best['cover'][0]:
                    best['cover'] = (mm, x, side, hl if side == 'home' else -hl)
    def when(x):
        extra = (x.get('detail') or '').partition('/')[2]
        extra = f' ({extra} innings)' if extra.isdigit() else f' ({extra.replace("OT", " overtimes") if extra[:-2].isdigit() else "overtime"})' if 'OT' in extra else ''
        return _day(x).strftime('%b') + ('.' if _day(x).month != 5 else '') + f' {_day(x).day}{extra}'
    out = []
    if best.get('upset'):
        p, x, side = best['upset']; other = 'home' if side == 'away' else 'away'
        sc = f"{max(x['as'], x['hs'])}-{min(x['as'], x['hs'])}"
        out.append(('Biggest upset', f'The {nm(x[side])} won at <b>+{p}</b>, beating the {nm(x[other])} <span class="nw">{sc}</span> on {when(x)}.'))
    if best.get('cover'):
        mm, x, side, line = best['cover']; other = 'home' if side == 'away' else 'away'
        out.append(('Biggest cover', f'The {nm(x[side])} covered {"+" if line > 0 else ""}{line:g} by <b>{mm:g}</b> against the {nm(x[other])} on {when(x)}.'))
    if best.get('over'):
        diff, x, t = best['over']
        out.append(('Biggest Over', f'{nm(x["away"])} at {nm(x["home"])} scored {x["as"] + x["hs"]} on a total of {t:g}: Over by <b>{diff:g}</b> on {when(x)}.'))
    if best.get('under'):
        diff, x, t = best['under']
        out.append(('Biggest Under', f'{nm(x["away"])} at {nm(x["home"])} scored {x["as"] + x["hs"]} on a total of {t:g}: Under by <b>{-diff:g}</b> on {when(x)}.'))
    if not out:
        return ''
    return '<div class="rc-facts">' + ''.join(f'<div class="rc-fact"><span class="rc-lh">{esc(k)}</span><span class="rc-ft2">{v}</span></div>' for k, v in out) + '</div>'


def playoffs_block(d, root):
    """Did the regular season carry into the postseason? Each playoff team: regular season vs postseason, SU and ATS."""
    _, season = numbers(d)
    post = [x for x in season if x.get('post')]
    if not post:
        return ''
    reg = [x for x in season if not x.get('post')]
    S, T = _sport_obj(d), _teams(d)
    teams = {x[s] for x in post for s in ('away', 'home') if x.get(s) in T}
    last = max(post, key=lambda x: x['start'])
    champ = last['away'] if last['as'] > last['hs'] else last['home']
    def cells(m, k):
        a = m.get(k) or [0, 0, 0]
        n = a[0] + a[1]
        if not n:
            return '<td>-</td>'
        return f'<td><span class="nw">{a[0]}-{a[1]}</span> <span class="rc-pc">({round(100 * a[0] / n)}%)</span></td>'
    uid = f"rcpo{slot(d)}"
    segs = [(k, nm) for k, nm in SEGS if any(_seg(x, k) for x in post)]
    segs = sorted(segs, key=lambda z: z[0] != 'game')   # the Game first (Chris, Dec 22)
    lab = words(d, 'ATS')
    panes = ''
    for k, nm in segs:
        R, P = _team_rows(reg, k, T), _team_rows(post, k, T)
        mks = [(m, t) for m, t in (('ml', 'SU'), ('ats', lab), ('over', 'Over'), ('nrfi', 'NRFI')) if any(m in v for v in P.values())]
        if not mks:
            continue
        order = sorted(teams, key=lambda t: (-(t == champ), -sum((P.get(t) or {}).get(mks[0][0], [0, 0])[:2]), -((P.get(t) or {}).get(mks[0][0], [0])[0])))
        rows = ''.join(f'<tr{" class=rc-champ" if t == champ else ""}><th scope="row">{_who(S, t, root, 22)}{" &#127942;" if t == champ else ""}</th>'
                       + ''.join(cells(R.get(t, {}), m) for m, _ in mks) + ''.join(cells(P.get(t, {}), m) for m, _ in mks) + '</tr>' for t in order)
        head = (f'<tr><th scope="col" rowspan="2">Playoff team</th><th scope="colgroup" colspan="{len(mks)}">Regular season</th>'
                f'<th scope="colgroup" colspan="{len(mks)}">Playoffs</th></tr><tr>' + ''.join(f'<th scope="col">{esc(t)}</th>' for _, t in mks) * 2 + '</tr>')
        panes += _pane(uid, k, f'<table class="rc-tab rc-po"><thead>{head}</thead><tbody>{rows}</tbody></table>', segs[0][0])
    if not panes:
        return ''
    segs = [z for z in segs if f'data-rcp="{uid}-{z[0]}"' in panes]
    return (f'<div class="rc-res">{_pills(uid, segs, segs[0][0])}{panes}'
            f'<p class="rc-note">Every lined game. The champion first, then by playoff games.</p></div>')


# ---- weekly blocks (Chris, Dec 22: "team of the week... back-to-backs... streaks going into this week... a top 25
# section... anytime one of my best bets wins")

def _week_all(d):
    """Every final game of the week, lined or not (back-to-backs count games without a line too)."""
    lo, hi = week_bounds(d)
    return [x for x in _games(d['_slug']) if x.get('as') is not None and lo - timedelta(days=1) <= _day(x) <= hi]


def bestbets_block(d, root):
    """Our Best Bets that won this week (Chris: "we had that win"); wins only, no record (best_bets.SHOW_RECORD)."""
    try:
        import best_bets
    except Exception:
        return ''
    k = (_sp(d) or {}).get('key')
    lo, hi = week_bounds(d)
    byid = {str(x.get('id')): x for x in _games(d['_slug'])}
    sp = best_bets.sport_of(k)
    cards = []
    for a in best_bets.load():
        if a.get('sport') != k or a.get('status') != 'live' or not (lo.isoformat() <= (a.get('date') or '') <= hi.isoformat()):
            continue
        g = byid.get(str(a.get('game')))
        if not g:
            continue
        for b in a.get('bets') or []:
            try:
                if best_bets.grade_bet(b, g) != 'W':
                    continue
                lab = best_bets.bet_label(sp, best_bets.with_team(a, b))
            except Exception:
                continue
            pr = b.get('price')
            prt = f' <span class="rc-dp">{"+" if pr and pr > 0 else ""}{pr}</span>' if pr else ''
            S = _sport_obj(d)
            logos = (S.badge(a['away'], 24, root) + S.badge(a['home'], 24, root)) if S else ''
            nm = lambda t: esc((S.team(t).get('short') if S else '') or t.upper())
            dt_ = Date.fromisoformat(a['date'])
            cards.append(f'<a class="rc-bbw" href="{root}{best_bets.page_dir(a)}"><span class="rc-bbl">{logos}</span><span class="rc-dt">'
                         f'<span class="rc-dn">{esc(lab)}{prt} <span class="rc-won">Won</span></span>'
                         f'<span class="rc-dr">{nm(a["away"])} at {nm(a["home"])}, <span class="nw">{DAYS[dt_.weekday()][:3]} {dt_.strftime("%b")} {dt_.day}</span></span></span></a>')
    if not cards:
        return ''
    return f'<div class="rc-box"><h3 class="rc-bh">Best Bets that cashed</h3><div class="rc-dogs{" rc-two" if len(cards) in (2, 4) else " rc-fill"}">{"".join(cards)}</div></div>'


B2B_SPORTS = ('nba', 'wnba', 'nhl', 'ncaab')


def b2b_block(d, root):
    """The second night of a back-to-back: straight up, against the spread, totals, and against a rested team."""
    k = (_sp(d) or {}).get('key')
    if k not in B2B_SPORTS or d.get('kind'):
        return ''
    lo, hi = week_bounds(d)
    allg = _games(d['_slug'])
    played = {}
    for x in allg:
        for side in ('away', 'home'):
            played.setdefault(x.get(side), set()).add(_day(x))
    tags = {'all': {}, 'rest': {}, 'both': {}}
    rows = []
    S = _sport_obj(d)
    for x in allg:
        if x.get('as') is None or not (lo <= _day(x) <= hi):
            continue
        r = _seg(x, 'game')
        if not r:
            continue
        prev = _day(x) - timedelta(days=1)
        tired = [side for side in ('away', 'home') if prev in played.get(x[side], ())]
        if not tired:
            continue
        for side in tired:
            other = 'home' if side == 'away' else 'away'
            su = r.get('su') if side == 'away' else FLIP.get(r.get('su'), r.get('su'))
            ats = r.get('ats') if side == 'away' else FLIP.get(r.get('ats'), r.get('ats'))
            grp = 'both' if len(tired) == 2 else 'rest'
            for g in ('all', grp):
                c = tags[g].setdefault('su', Counter()); c[su] += 1
                c = tags[g].setdefault('ats', Counter()); c[ats] += 1
            if len(tired) == 1:
                c = tags['rest'].setdefault('ou', Counter()); c[r.get('tot')] += 1
            me, op = (x['as'], x['hs']) if side == 'away' else (x['hs'], x['as'])
            if grp == 'rest':
                rows.append((_day(x), f'<tr><td>{_who(S, x[side], root, 22)}</td><td>{"at" if side == "away" else "vs"} {_who(S, x[other], root, 22)}</td>'
                                      f'<td class="{"res-win" if su == "W" else "res-loss" if su == "L" else ""}"><span class="nw">{me}-{op}</span></td><td aria-hidden="true"></td>'
                                      f'<td class="{"res-win" if ats == "W" else "res-loss" if ats == "L" else ""}">{esc(words(d, "ATS"))} {"W" if ats == "W" else "L" if ats == "L" else "P"}</td></tr>'))
        if len(tired) == 2:
            c = tags['both'].setdefault('ou', Counter()); c[r.get('tot')] += 1
        c = tags['all'].setdefault('ou', Counter()); c[r.get('tot')] += 1
    if not tags['all']:
        return ''
    def line(g, lab):
        t = tags[g]
        if not t:
            return ''
        ou = t.get('ou') or Counter()
        return (f'<tr><th scope="row">{esc(lab)}</th><td>{rec(t["su"])}</td><td>{rec(t["ats"])}</td>'
                f'<td>{rec(ou, "O", "U") if sum(ou.values()) else "-"}</td></tr>')
    table = (f'<table class="rc-tab"><thead><tr><th scope="col">2nd night of a back-to-back</th><th scope="col">Straight Up</th>'
             f'<th scope="col">{esc(words(d, "ATS"))}</th><th scope="col">Over-Under</th></tr></thead><tbody>'
             f'{line("all", "Every team")}{line("rest", "Against a rested team")}{line("both", "Both teams on a back-to-back")}</tbody></table>')
    rows.sort(key=lambda r: r[0])
    games = (f'<table class="rc-tab rc-b2b"><tbody>{"".join(r for _, r in rows)}</tbody></table>') if rows else ''
    return f'<div class="rc-res">{table}{games}<p class="rc-note">Team on the second night first. Over-Under counts each game once.</p></div>'


def hot_block(d, root):
    """Streaks going into the next week (Chris: "this streak continued"): every team's current run of 5+ through the
    recap's end, the game and the first segments, straight up, the spread and the total; the longest first, 8 cards."""
    if d.get('kind'):
        return ''
    _, season = numbers(d)
    S, T = _sport_obj(d), _teams(d)
    segs = [(k, n) for k, n in SEGS if k != '2h' and any(_seg(x, k) for x in season)]
    found = []
    for k, n in segs:
        seq = {}
        for x in sorted(season, key=lambda x: x['start']):
            r = _seg(x, k)
            if not r:
                continue
            for side in ('away', 'home'):
                t = x.get(side)
                if t not in T:
                    continue
                flip = side == 'home'
                su = FLIP.get(r.get('su'), r.get('su')) if flip else r.get('su')
                ats = FLIP.get(r.get('ats'), r.get('ats')) if flip else r.get('ats')
                seq.setdefault(t, []).append((su, ats, r.get('tot')))
        for t, a in seq.items():
            for i, names in ((0, {'W': 'wins', 'L': 'losses'}), (1, {'W': 'covers', 'L': 'non-covers'}), (2, {'O': 'Overs', 'U': 'Unders'})):
                vals = [g[i] for g in a if g[i] in names or g[i] in ('T', 'P')]   # a tie or push ends a run
                if not vals or vals[-1] not in names:
                    continue
                v, run = vals[-1], 0
                for z in reversed(vals):
                    if z != v:
                        break
                    run += 1
                if run >= 5:
                    seg = '' if k == 'game' else n + ' '
                    good = None if i == 2 else v == 'W'
                    found.append((run, t, f'straight {seg}{names[v]}', good, k))
    if not found:
        return ''
    found.sort(key=lambda f: (-f[0], f[4] != 'game'))
    seen, cards = set(), ''
    for run, t, what, good, k in found:
        if (t, k) in seen or len(seen) >= 8:
            continue
        seen.add((t, k))
        tone = 'rc-good' if good else 'rc-bad' if good is False else ''
        cards += (f'<div class="rc-lc"><div class="rc-sk"><span class="rc-big {tone}">{run}</span>{_who(S, t, root)}</div>'
                  f'<div class="rc-lh">{esc(what)}</div></div>')
    sp = _sp(d)
    return (f'<div class="rc-lgrid rc-streaks">{cards}</div><p class="rc-note">Active streaks of 5 or more going into this week. '
            f'<a href="{root}{d["_slug"]}/streaks/">See every {esc(sports.seo_name(sp) if sp else "")} streak in play &rarr;</a></p>')


def top25_block(d, root):
    """College: how the ranked teams did this week (AP rank as of the game), straight up and against the spread."""
    k = (_sp(d) or {}).get('key')
    if k not in ('ncaab', 'ncaaf'):
        return ''
    week, _ = numbers(d)
    S = _sport_obj(d)
    tot = {'su': Counter(), 'ats': Counter()}
    upsets = []
    for x in week:
        r = _seg(x, 'game')
        if not r:
            continue
        for side, rk in (('away', x.get('ar')), ('home', x.get('hr'))):
            if not rk or int(rk) > 25:
                continue
            other = 'home' if side == 'away' else 'away'
            su = r.get('su') if side == 'away' else FLIP.get(r.get('su'), r.get('su'))
            ats = r.get('ats') if side == 'away' else FLIP.get(r.get('ats'), r.get('ats'))
            tot['su'][su] += 1; tot['ats'][ats] += 1
            if su == 'L':
                me, op = (x['as'], x['hs']) if side == 'away' else (x['hs'], x['as'])
                ork = x.get('hr' if side == 'away' else 'ar')
                orank = f'No. {int(ork)} ' if ork and int(ork) <= 25 else ''
                upsets.append((int(rk), f'<div class="rc-dog"><span class="rc-rk">No. {int(rk)}</span>{_who(S, x[side], root, 28)}'
                                        f'<span class="rc-dr">lost to {orank}{_who(S, x[other], root, 20)} <span class="nw">{op}-{me}</span></span></div>'))
    if not sum(tot['su'].values()):
        return ''
    upsets.sort(key=lambda u: u[0])
    head = (f'<table class="rc-tab"><thead><tr><th scope="col">Top 25 teams this week</th><th scope="col">Straight Up</th>'
            f'<th scope="col">{esc(words(d, "ATS"))}</th></tr></thead><tbody><tr><th scope="row">Every ranked team</th>'
            f'<td>{rec(tot["su"])}</td><td>{rec(tot["ats"])}</td></tr></tbody></table>')
    lost = f'<h3 class="rc-bh">Ranked teams that lost</h3><div class="rc-dogs">{"".join(u for _, u in upsets)}</div>' if upsets else ''
    return f'<div class="rc-box">{head}{lost}</div>'


def awards_block(d, root):
    """The off-season arena's Awards (offseason.awards: every market's pill, best and worst team), inside a season recap."""
    try:
        import offseason
        doc = json.load(open(os.path.join(ROOT, d['_slug'], 'data.json'), encoding='utf-8'))
        S = _sport_obj(d)
        return offseason.awards(S, doc, root) if S else ''
    except Exception as e:   # never stops the page
        print(f'Recap awards skipped: {e!r}')
        return ''


def weekly_block(d, root):
    """The sport's newest live weekly recaps and its archive (Chris, Dec 29: "stay on top of the weekly recaps")."""
    sp = _sp(d)
    ws = sorted((x for x in docs() if x['_slug'] == d['_slug'] and x.get('week')), key=lambda x: x.get('end') or '', reverse=True)[:4]
    if not ws:
        return ''
    pill = lambda t, h: f'<a class="gd-pill" href="{root}{h}"><span>{esc(t)}</span></a>'
    return (f'<div class="gd-pills">{"".join(pill(f"{tag(x)}: {card_text(x)}", rel(x)) for x in ws)}'
            f'{pill(f"All {sports.seo_name(sp)} recaps", d["_slug"] + "/recaps/")}</div>')


def links_block(d, root):
    s = d['_slug']
    items = [('Best Bets', f'{s}/best-bets/'), ('Picks', f'{s}/picks/'), ('Parlays', f'{s}/parlays/'), ('Odds', f'{s}/odds/'),
             ('1st Quarter Odds', f'{s}/odds/first-quarter/'), ('1st Half Odds', f'{s}/odds/first-half/'),
             ('Line Moves', f'{s}/line-moves/'), ('Matchups', f'{s}/matchups/'), ('Trends', f'{s}/trends/'),
             ('Streaks', f'{s}/streaks/'), ('Stats', f'{s}/stats/'), ('Combos', f'{s}/stats/combos/'), ('Teams', f'{s}/teams/'),
             ('Due Factor', f'{s}/due-factor/'), (f'All {NAME}', HUB)]
    items = [(t, h) for t, h in items if os.path.exists(os.path.join(ROOT, h, 'index.html')) or h == HUB]
    pills = ''.join(f'<a class="gd-pill" href="{root}{h}"><span>{esc(t)}</span></a>' for t, h in items)
    return f'<h2 class="gd-sh">Where to go next</h2><div class="gd-pills">{pills}</div>'


# ---- pages ---------------------------------------------------------------------------------------------------------

def label(d):
    sp = _sp(d)
    return f"{sports.seo_name(sp) if sp else d['_slug'].upper()} {tag(d)}"


def when(d):
    p = d.get('published')
    if not p:
        return ''
    t = datetime.fromisoformat(p.replace('Z', '+00:00')).astimezone(_ET)
    mon = t.strftime('%b') + ('.' if t.month != 5 else '')
    return f'<time datetime="{esc(p)}">{t.strftime("%a")}, {mon} {t.day}, {t.year}</time>'


def img_dir(d):
    return f"assets/recaps/{d['_slug']}/{d['season']}/{slot(d)}/"


def image(d, root, cls):
    """The recap's photo (Chris, Dec 21): uploaded in admin's Recaps tab, cut to 1200x630 as WebP 400 / 800 / 1200 + a
    1200 JPEG in assets/recaps/{slug}/{season}/week-{n}/ (image {v, alt}); or a hand-placed file (image {file, alt}).
    None: no picture."""
    im = d.get('image') or {}
    alt = esc(im.get('alt') or d.get('headline') or '')
    if im.get('v') and os.path.exists(os.path.join(ROOT, img_dir(d), '1200.jpg')):
        b, v = root + img_dir(d), esc(im['v'])
        return (f'<picture><source type="image/webp" srcset="{b}400.webp?v={v} 400w, {b}800.webp?v={v} 800w, {b}1200.webp?v={v} 1200w" '
                f'sizes="(max-width: 760px) 100vw, 860px"><img class="{cls}" src="{b}1200.jpg?v={v}" alt="{alt}" width="1200" height="630" '
                f'loading="lazy"></picture>')
    f = im.get('file')
    if not f or not os.path.exists(os.path.join(ROOT, f)):
        return ''
    return f'<img class="{cls}" src="{root}{esc(f)}" alt="{alt}" loading="lazy">'


def share_image(d):
    im = d.get('image') or {}
    if im.get('v') and os.path.exists(os.path.join(ROOT, img_dir(d), '1200.jpg')):
        return img_dir(d) + '1200.jpg'
    return im.get('file') or 'assets/icons/icon-512.png'


def stale_dirs(live):
    """Built article folders whose recap is no longer live (taken down or back to draft): the build removes them."""
    keep = {rel(d) for d in live}
    out = []
    for f in glob.glob(os.path.join(ROOT, '*', 'recaps', '*', '*', 'index.html')):
        r = os.path.relpath(os.path.dirname(f), ROOT).replace(os.sep, '/') + '/'
        if r not in keep:
            out.append(os.path.dirname(f))
    return out


def _team_names(d):
    """{a name the writers use: team}, longest first: Boston Bruins, Bruins, Boston; a city two teams share is left out."""
    names, twice = {}, set()
    for t, v in _teams(d).items():
        full, short = v.get('name') or '', v.get('short') or ''
        city = full[:-len(short)].strip() if short and full.endswith(short) and full != short else ''
        for n in {full, short, city} - {''}:
            if n in names and names[n] != t:
                twice.add(n)
            names[n] = t
    return sorted(((n, t) for n, t in names.items() if n not in twice), key=lambda z: -len(z[0]))


def subheads(html, d, root):
    """"Team of the week: St. Louis" as the heading, then the team under it, smaller, with its logo (Chris, Dec 27);
    a game's line ("Kings 9, Wild 3") gets both logos, a line with no team no logo."""
    names = None
    S = _sport_obj(d)

    def one(m):
        nonlocal names
        lab, rest = m.group(1), m.group(2)
        if names is None:
            names = _team_names(d)
        found, left = [], rest
        for n, t in names:
            hit = re.search(r'(?<![\w-])' + re.escape(esc(n)) + r'(?![\w-])', left)
            if hit:
                found.append((hit.start(), t, esc(n)))
                left = left[:hit.start()] + '\0' * (hit.end() - hit.start()) + left[hit.end():]
        found.sort()
        found = found[:2]
        text = rest
        if S and len(found) == 1:
            _, t, n = found[0]
            v = S.team(t)
            college = S.key in sports.COLLEGE
            full = esc((v.get('short') if college else v.get('name')) or n)
            text = rest.replace(n, S.link(t, full, root, cls=''), 1)
        logos = ''.join(S.badge(t, 28, root) for _, t, _n in found) if S else ''
        return f'<h2 class="rc-hs">{lab}</h2><p class="rc-sub">{logos}<span>{text[:1].upper() + text[1:]}</span></p>'
    return re.sub(r'<h2>([^<:]+):\s+([^<]+)</h2>', one, html)


def body_html(d, root):
    import daily
    import guides
    out = []
    for part in re.split(r'^\[\[(\w+)\]\]\s*$', d.get('body') or '', flags=re.M):
        if part == 'results':
            out.append(results_block(d))
        elif part == 'dogs':
            out.append(dogs_block(d, root))
        elif part == 'season':
            out.append(season_block(d, root))
        elif part == 'due':
            out.append(due_block(d, root))
        elif part in ('leaders', 'streaks', 'pitchers', 'dow', 'combos', 'facts', 'playoffs', 'bestbets', 'b2b', 'hot', 'top25', 'nrfi'):
            out.append(globals()[part + '_block'](d, root))
        elif part == 'awards':   # The Run To Your Bets Awards, from the arena (Chris, Dec 22: "a perfect toggle")
            out.append(awards_block(d, root))
        elif part == 'futures':   # the sport's futures box, the arenas' top 5 (Chris, Dec 22: "put the futures under there")
            import futures_pages
            out.append(futures_pages.hub_box((_sp(d) or {}).get('key'), root))
        elif part in ('confgrades_power', 'confgrades_mid', 'topten_power', 'topten_mid', 'runshoot', 'superlatives', 'honorroll', 'detention'):
            import report_card   # College Basketball's report card (Chris, Dec 27)
            out.append(report_card.block(part, d, root))
        elif part in ('bounceup', 'bouncedown', 'teamgrades', 'movers', 'teamtotals', 'goalies', 'teamfacts', 'teamhonor', 'teamdetention'):
            import report_teams   # the midseason report cards by team (Chris, Dec 28): NHL first
            out.append(report_teams.block(part, d, root))
        elif part == 'weekly':
            out.append(weekly_block(d, root))
        elif part == 'links':
            out.append(links_block(d, root))
        elif part.strip():
            h = subheads(guides.rooted(daily.to_html(part.strip()), root), d, root)
            if '[[confgrades' in (d.get('body') or ''):
                import report_card
                h = report_card.dress(h, d, root)
            elif '[[teamgrades' in (d.get('body') or ''):
                import report_teams
                h = report_teams.dress(h, d, root)
            out.append(h)
    return ''.join(out)


def article_ld(d):
    try:
        import seo
        base = seo.site_url()
    except Exception:   # noqa: BLE001
        base = 'https://runtoyourbets.com/'
    who, path = AUTHORS.get(d.get('author') or 'staff', AUTHORS['staff'])
    author = ({'@type': 'Organization', 'name': 'Run To Your Bets Betting Staff', 'url': base + path} if d.get('author') in (None, 'staff')
              else {'@type': 'Person', 'name': who, 'url': base + path})
    data = {'@context': 'https://schema.org', '@type': 'NewsArticle', 'headline': d.get('headline', '')[:110],
            'description': d.get('dek') or '', 'datePublished': d.get('published'), 'dateModified': d.get('updated') or d.get('published'),
            'author': author, 'publisher': {'@type': 'Organization', 'name': 'Run To Your Bets',
                                            'logo': {'@type': 'ImageObject', 'url': base + 'assets/icons/icon-512.png'}},
            'image': [base + share_image(d)], 'mainEntityOfPage': base + rel(d)}
    return '<script type="application/ld+json">' + json.dumps(data, ensure_ascii=False).replace('</', '<\\/') + '</script>'


def crumbs(d, root):
    sp = _sp(d)
    return (f'<nav class="rc-crumb" aria-label="Breadcrumb"><a href="{root}{HUB}">{NAME}</a> &rsaquo; '
            f'<a href="{root}{d["_slug"]}/recaps/">{esc(sports.seo_name(sp) if sp else d["_slug"])}</a> &rsaquo; {esc(tag(d))}</nav>')


TOGGLE_JS = ('<script>document.querySelectorAll(".rc-body [data-tabs]").forEach(function(w){w.addEventListener("click",function(e){'
             'var b=e.target.closest("[data-pick]");if(!b)return;w.querySelectorAll("[data-pick]").forEach(function(x){x.setAttribute("aria-pressed",x===b)});'
             'w.querySelectorAll("[data-pane]").forEach(function(x){x.hidden=x.getAttribute("data-pane")!==b.getAttribute("data-pick")})})});'
             'document.querySelectorAll(".rc-res").forEach(function(w){w.addEventListener("click",function(e){'
             'var v=e.target.closest("[data-rcv]");if(v){w.setAttribute("data-v",v.getAttribute("data-rcv"));w.querySelectorAll("[data-rcv]").forEach(function(x){x.setAttribute("aria-pressed",x===v)});return}'
             'var b=e.target.closest("[data-rcs]");if(!b)return;w.querySelectorAll("[data-rcs]").forEach(function(x){x.setAttribute("aria-pressed",x===b)});'
             'w.querySelectorAll("[data-rcp]").forEach(function(x){x.hidden=x.getAttribute("data-rcp")!==b.getAttribute("data-rcs")})})})</script>')


def report_card_js(d):
    if not re.search(r'\[\[(conf|team)grades', d.get('body') or ''):
        return ''
    import report_card
    return report_card.CARD_JS


def article(d, root):
    who, path = AUTHORS.get(d.get('author') or 'staff', AUTHORS['staff'])
    return (f'<article class="bb-hub rc-page">{crumbs(d, root)}<h1 class="rc-h1">{esc(d.get("h1") or label(d) + " Betting Recap")}</h1>'   # H1 the recap, H2 the story (Chris, Dec 22)
            f'<h2 class="rc-h2t">{esc(d["headline"])}</h2><p class="rb-dek">{esc(d.get("dek") or "")}</p>'
            f'<p class="rb-by">By <a href="{root}{path}">{esc(who)}</a> &middot; {when(d)}</p>{image(d, root, "rc-img")}'   # the photo, smaller (Chris, Dec 21: "just put them in smaller")
            f'<div class="pv-body rc-body">{body_html(d, root)}</div>'
            f'<p class="tv-foot">21+ &middot; Bet responsibly.</p>{article_ld(d)}{TOGGLE_JS}{report_card_js(d)}</article>')


def card(d, root, show_sport=False):
    sp = _sp(d)
    kick = f"{sports.seo_name(sp) if sp else ''} &middot; " if show_sport else ''
    return (f'<a class="rc-card st-card" href="{root}{rel(d)}"><span class="rc-ck">{kick}{esc(tag(d))} &middot; {when(d)}</span>'
            f'<span class="rc-ct">{esc(d["headline"])}</span><span class="rc-cd">{esc(d.get("dek") or "")}</span><span class="rc-go">View Recap &rarr;</span></a>')


SCHEDULE = {'nfl': 'Tuesday mornings, after Monday night', 'ncaaf': 'Sundays, after Saturday', 'nba': 'Tuesdays',
            'nhl': 'Sundays', 'ncaab': 'Mondays', 'mlb': 'every week once the 2027 season starts',
            'wnba': 'every week once the 2027 season starts', 'ncaabase': 'every week once the 2027 season starts'}


def stat_chips(d):
    """The week's (a season recap: the regular season's) headline numbers for a featured card: favorites straight up and
    against the spread (baseball: by the moneyline, the Run Line), Over-Under, then the first segment's Over-Under
    (baseball: YRFI-NRFI)."""
    week, _ = numbers(d)
    if not week:
        return ''
    ml = is_ml(d)
    g = tally(week, 'game', ml)
    first = next((k for k, _ in SEGS if k != 'game' and any(_seg(x, k) for x in week)), None)
    items = [('Favorites SU', rec(g['su_fav'])), (words(d, 'Favorites ATS'), rec(g['ats_fav'])), ('Over-Under', rec(g['ou'], 'O', 'U'))]
    if first:
        f = tally(week, first, ml)
        short = dict(SEGS)[first].replace('1st Quarter', '1st Quarter').replace('1st Inning', '1st Inning')
        items.append(('YRFI-NRFI', rec(f['rfi'], 'Y', 'N')) if sum(f['rfi'].values()) else (f'{short} O-U', rec(f['ou'], 'O', 'U')))
    return '<span class="rc-stats">' + ''.join(f'<span class="rc-stat"><span class="rc-sv">{esc(v)}</span><span class="rc-sl">{esc(k)}</span></span>'
                                              for k, v in items) + '</span>'


def feature(d, root, show_sport=True):
    """The newest recap, full width: the words on the left, the week's numbers on the right."""
    sp = _sp(d)
    kick = f"{esc(sports.seo_name(sp))} &middot; " if (show_sport and sp) else ''
    pic = image(d, root, 'rc-fimg')
    return (f'<a class="rc-feat st-card{" rc-has-img" if pic else ""}" href="{root}{rel(d)}">{pic}<span class="rc-fl"><span class="rc-ck">{kick}{esc(tag(d))} &middot; {when(d)}</span>'
            f'<span class="rc-ft">{esc(d["headline"])}</span><span class="rc-cd">{esc(d.get("dek") or "")}</span>'
            f'<span class="rc-go">View Recap &rarr;</span></span>{stat_chips(d)}</a>')


def hub_body(all_docs, root):
    """/recaps/ (Chris, Dec 21: "a nice index section"): sport pills, then each sport's newest recap full width with the
    week's numbers, its earlier ones under it, and when the next one comes out."""
    by = {}
    for d in all_docs:
        by.setdefault(d['_slug'], []).append(d)
    have = list(sports.LAUNCHED)   # every sport (Chris, Dec 21: "show all sports"); one with no recap yet says when it starts
    have.sort(key=lambda sp: 0 if by.get(sp['slug']) else 1)
    import icons
    ic = lambda sp, n=18: f'<span class="rc-sic" aria-hidden="true">{icons.sport_icon(sp)}</span>'   # the sport's icon (Chris, Dec 22)
    # Chris, Dec 22: small cards like Home's, one grid; Dec 29: strictly by date, the newest published first
    order = sorted(all_docs, key=lambda d: str(d.get('published') or d.get('end') or ''), reverse=True)
    grid = f'<div class="rcx-grid">{"".join(_recap_card(d, root) for d in order)}</div>'
    links = ''.join(f'<a class="bb-pill rc-pill" href="{root}{sp["slug"]}/recaps/">{ic(sp)}{sports.pill_name(sp)}</a>' for sp in have if by.get(sp['slug']))
    soon = ''.join(f'<li><span class="rc-sic" aria-hidden="true">{icons.sport_icon(sp)}</span>{esc(sports.seo_name(sp))}: '
                   f'{esc(SCHEDULE.get(sp["key"]) or "coming soon")}</li>' for sp in have if not by.get(sp['slug']))
    secs = (grid + (f'<h2 class="bb-h2">Every recap by sport</h2><nav class="bb-pills" aria-label="Sports">{links}</nav>' if links else '')
            + (f'<h2 class="bb-h2">Coming next</h2><ul class="rc-soon">{soon}</ul>' if soon else ''))
    return (f'<div class="bb-hub rc-page rc-hub"><h1 class="pv-h1 bb-hub-h1">{NAME}</h1>'
            f'<p class="rc-lede">Every week, Tom Andersen and the Run To Your Bets Betting Staff break down every league we cover: who covered, which underdogs '
            f'barked, where the totals landed, which streaks are still active and what it all means for the next slate. Each recap carries '
            f'the week\'s numbers by segment, from the 1st Quarter, 1st Period and 1st Inning to the full game, so you can check every '
            f'story against the data. Start with last night\'s <a href="{root}run-it-back/">Run It Back</a>, then pick your sport below.</p>'
            + secs + '</div>')


def season_word(sp, s):
    """2026 for football and baseball; 2026-27 for a season across New Year (basketball, hockey)."""
    return s if sp['key'] in ('nfl', 'ncaaf', 'mlb', 'wnba', 'ncaabase') else f"{s}-{str(int(s) + 1)[2:]}"


def sport_body(sp, ds, root):
    by = {}
    for d in ds:
        by.setdefault(str(d['season']), []).append(d)
    secs, first = '', True
    for s, xs in by.items():
        xs = [d for d in xs if d.get('kind')] + [d for d in xs if not d.get('kind')]
        top = feature(xs[0], root, show_sport=False) if first else ''
        rest = xs[1:] if first else xs
        secs += (f'<section class="rc-sec"><h2 class="bb-h2">{esc(season_word(sp, s))} Season</h2>{top}'
                 + (f'<div class="rc-cards">{"".join(card(d, root) for d in rest)}</div>' if rest else '') + '</section>')
        first = False
    return (f'<div class="bb-hub rc-page"><nav class="rc-crumb" aria-label="Breadcrumb"><a href="{root}{HUB}">{NAME}</a> &rsaquo; '
            f'{esc(sports.seo_name(sp))}</nav><h1 class="pv-h1 bb-hub-h1">{esc(sports.seo_name(sp))} {NAME}</h1>'
            f'<p class="rc-lede">Each week of the {esc(sports.seo_name(sp))} season, recapped: the covers, the upsets, the totals and the '
            f'numbers to know for the week ahead.</p>{secs}</div>')


def pages():
    """[(folder, title, description, body(root))]"""
    ds = docs()
    out = []
    for d in ds:
        t = d.get('title') or f"{label(d)} Betting Recap: {d['headline']}"
        out.append((rel(d), t[:95] + ' | Run To Your Bets', (d.get('dek') or '')[:165], lambda root, d=d: article(d, root)))
    for sp in sports.SPORTS:
        mine = [d for d in ds if d['_slug'] == sp['slug']]
        if mine:
            n = sports.seo_name(sp)
            out.append((f"{sp['slug']}/recaps/", f'{n} Betting Recaps: Weekly Results, Covers & Totals | Run To Your Bets',
                        f'Every {n} week recapped: favorites and underdogs against the spread, home and away, Overs and Unders, '
                        f'the upsets and what to watch next week.'[:165], lambda root, sp=sp, mine=mine: sport_body(sp, mine, root)))
    if ds:
        out.append((HUB, 'Betting Recaps: Weekly Results, Covers & Totals by Sport | Run To Your Bets',
                    'Weekly betting recaps for every sport: favorites and underdogs against the spread, Overs and Unders, '
                    'the upsets and the numbers that matter for the next slate.', lambda root: hub_body(ds, root)))
    return out


# ---- Home and the arenas (Chris, Dec 21; canvas "Betting Recaps on Home and arenas", option A) ----------------------------
HOME_MAX = 4       # Run It Back + 3 sports (Chris, Dec 22: just 4, no More)
HOME_SHOW = 4      # then More
ARENA_MAX = 4      # Run It Back + the sport's 3 newest


def _newest_night(now_utc, days=7):
    """The newest live Run It Back night (always one card, Chris Dec 21: "only 1 Run It Back up there")."""
    import run_it_back
    from datetime import timedelta
    today = now_utc.astimezone(_ET).date()
    for back in range(1, days + 1):
        night = (today - timedelta(days=back)).isoformat()
        d = run_it_back.latest_live(night)
        if d:
            return night, d
    return None, None


CARD_MAX = 40   # two lines on a phone card, so nothing is ever cut off (Chris, Dec 27)


def card_text(d):
    """The short headline on a card (Chris, Dec 27: "I don't want to see things cut off"): the recap's own `card`, else its
    headline's first thought, without the score or the price."""
    own = str(d.get('card') or '').strip()
    if own:
        return own
    t = re.split(r'[,;:]\s', d.get('headline') or '', maxsplit=1)[0]
    t = re.sub(r'\s(?:at\s(?:nearly\s)?)?[+-]\d{3,}\b', '', t)
    t = re.sub(r'\s\d+-\d+\b(?!\s(?:ATS|on|in)\b)', '', t)
    if len(t) > CARD_MAX:
        t = re.split(r'\s(?:as|after|while|and|from|to)\s', t, maxsplit=1)[0]
    return t.strip()


def _rib_card(night, d, root, sp=None):
    import run_it_back
    keys = [s['key'] for s in sports.SPORTS if s['key'] in (d.get('facts') or {})
            and ((d.get('sports') or {}).get(s['key']) or {}).get('on', True)]
    if sp is not None and sp['key'] not in keys:
        return ''
    chips = ''.join(f'<span class="rcx-chip">{esc(sports.BY_KEY[k]["label"])}</span>' for k in keys)
    href = f'{root}{run_it_back.HUB}{night}/' + (f'#{sp["slug"]}' if sp else '')
    kick = f'{esc(sports.BY_KEY[sp["key"]]["label"])} &middot; ' if sp else ''
    return (f'<a class="rcx-card rcx-rib st-card" href="{href}"><span class="rcx-img rcx-ribimg">{run_it_back.icon()}'
            f'<span class="rcx-day">Run It Back</span><span class="rcx-chips">{chips}</span></span>'
            f'<span class="rcx-b"><span class="rcx-k rcx-kd">{esc(run_it_back.short_day(night))}{(" &middot; " + kick[:-10]) if kick else ""}</span>'
            f'<span class="rcx-t">{esc(card_text(d))}</span>'
            f'<span class="rcx-go rcx-go-rib">View Recap &rarr;</span></span></a>')


def _recap_card(d, root, hidden=False):
    import icons
    sp = _sp(d)
    pic = image(d, root, 'rcx-pic') or (f'<span class="rcx-noimg">{icons.sport_icon(sp)}</span>' if sp else '')
    name = esc(sports.seo_name(sp)) if sp else ''
    ic = f'<span class="rcx-si">{icons.sport_icon(sp)}</span>' if sp else ''
    return (f'<a class="rcx-card st-card" href="{root}{rel(d)}"{" hidden data-rcx-more" if hidden else ""}><span class="rcx-img">{pic}</span>'
            f'<span class="rcx-b"><span class="rcx-k">{ic}{name} &middot; {esc(tag(d))}</span><span class="rcx-t">{esc(card_text(d))}</span>'
            f'<span class="rcx-go">View Recap &rarr;</span></span></a>')


def _order(ds):
    return sorted(ds, key=lambda d: (d.get('end') or '', d.get('published') or ''), reverse=True)


def home_row(now_utc, root, sp=None):
    """Betting Recaps on Home (sp None) and an arena (sp the sport): one Run It Back card (the newest live night; an arena
    only when that night had the sport, opened at it), then the recaps. Home: each sport's newest, the latest first (Chris,
    Dec 27: last week's NFL sits behind the new ones), 4 shown then More (7 in all). An arena: the sport's 3 newest. Nothing at all: no section."""
    try:
        night, rib = _newest_night(now_utc)
        cards = [_rib_card(night, rib, root, sp)] if rib else []
        cards = [c for c in cards if c]
        all_live = _order(docs())
        if sp is None:
            newest = {}
            for d in all_live:
                newest.setdefault(d['_slug'], d)
            picks = _order(newest.values())
            room = HOME_MAX - len(cards)
            cards += [_recap_card(d, root) for d in picks[:room]]
            title, more_href, more_word = NAME, f'{root}recaps/', 'All Recaps'
        else:
            mine = [d for d in all_live if d['_slug'] == sp['slug']][:ARENA_MAX - len(cards)]
            if not mine and not cards:
                return ''
            cards += [_recap_card(d, root) for d in mine]
            n = esc(sports.seo_name(sp))
            title = f'{n} {NAME}'
            more_href, more_word = (f'{root}{sp["slug"]}/recaps/', f'All {n} Recaps') if mine else (f'{root}recaps/', 'All Recaps')
        if not cards:
            return ''
        n_cards = len(cards)
        shown = min(n_cards, HOME_SHOW)
        more = ''
        return (f'<section class="fr-sec rcx" id="recaps"><div class="fr-head rcx-hd"><h2>{esc(title)}</h2></div>'
                f'<div class="rcx-grid rcx-n{shown}">{"".join(cards)}</div>'
                f'<div class="rcx-foot"><a class="rcx-all" href="{more_href}">{more_word} &rarr;</a>{more}</div></section>')
    except Exception as e:   # never stops the page
        print(f'Recaps row skipped: {e!r}')
        return ''


ROW_JS = ('<script>document.addEventListener("click",function(e){var b=e.target.closest&&e.target.closest("[data-rcx-btn]");if(!b)return;'
          'var s=b.closest(".rcx");s.querySelectorAll("[data-rcx-more]").forEach(function(c){c.hidden=!c.hidden;});'
          'var open=!!s.querySelector("[data-rcx-more]:not([hidden])");b.textContent=open?"Less":"More recaps";});</script>')
