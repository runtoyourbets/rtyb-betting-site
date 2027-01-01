"""Segment Odds pages (Chris, Dec 14): /{sport}/odds/first-quarter/, /first-half/, /second-half/...

One page per segment people search for ("nba first half lines"), each the same odds board opened on that
segment (the app's data-seg-page) plus content of its own, built from our saved lines and scores:

  - How the line is set: the segment's total and spread as a share of the game's, a table of game totals
    and the segment total the books post, and what really happens (the segment's share of the points,
    how often the Over hits). The 2nd Half page: the halftime rules of thumb (the 2nd Half total starts
    at about half the game total, the halftime score barely moves it; the 2nd Half spread is about 60%
    of the game spread plus a part of the halftime margin), fit on this season's halftime lines.
  - History: this season and the 2 before (Over, favorites, home teams).
  - Tonight: the best free trend in the segment, the best team (cover % and Over %), the longest active
    streak, the biggest line move today, each linked to its page opened on the segment (?seg=).
Title, description, intro and the FAQ come from content/seo/{slug}__odds__{page}.md (scripts/seo_text.py).

Every spread sport's segments go through the same code; LAUNCH says which pages are live (NBA first, Chris
Dec 14: "NBA first, then we'll review and attack the other 9"). Education only: no model edges (the
halftime model is its own project, the wkd list)."""
import json
import os
import re
from datetime import datetime, timedelta, timezone
from html import escape as esc


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

SLUG = {'1q': 'first-quarter', '1h': 'first-half', '2h': 'second-half', '1p': 'first-period', '1i': 'first-inning', 'f5': 'first-five'}
NAME = {'1q': '1st Quarter', '1h': '1st Half', '2h': '2nd Half', '1p': '1st Period', '1i': '1st Inning', 'f5': 'First 5'}
LAUNCH = {'nba': ['1q', '1h', '2h'], 'nfl': ['1q', '1h', '2h'], 'ncaaf': ['1q', '1h', '2h'], 'ncaab': ['1h', '2h'],
          'nhl': ['1p']}   # Chris, Dec 14: NBA first, then the other 9 the same day; MLB and WNBA when their seasons start


ABBR = {'1q': '1Q', '1h': '1H', '2h': '2H', '1p': '1P', '1i': '1st Inn', 'f5': 'F5'}


LONG = {'NCAAB': 'College Basketball', 'NCAAF': 'College Football'}


def lab(sp):
    return LONG.get(sp['label'], sp['label'])


def pages(sp):
    return [k for k in LAUNCH.get(sp['key'], [])]


def rel(sp, k):
    return f"{sp['slug']}/{sp['sections']['odds']}/{SLUG[k]}"


def page_map(sp):
    """{segment: path from the site root} for the app (data-seg-pages); _base = the main Odds page."""
    m = {k: rel(sp, k) + '/' for k in pages(sp)}
    if m:
        m['_base'] = f"{sp['slug']}/{sp['sections']['odds']}/"
    return m


# ------------------------------------------------------------------ the data
def _nhl_old(x):
    """An NHL history game (nhl/history*.json: awayP1, odds.totals by line) in the shared shape."""
    tot = ((x.get('odds') or {}).get('totals') or {}).get('1.5') or {}
    return {'state': 'final', 'start': x.get('startTimeUTC'), 'away': x.get('away'), 'home': x.get('home'),
            'as': x.get('awayFinal'), 'hs': x.get('homeFinal'),
            'res': {'1p': {'sc': [x.get('awayP1'), x.get('homeP1')]}} if x.get('awayP1') is not None else {},
            'odds': {'1p': {'total': {'line': 1.5, 'over': tot.get('over'), 'under': tot.get('under')}}} if tot else {}, 'fo': {}}


def _games(path):
    try:
        with open(path, encoding='utf-8') as f:
            g = json.load(f).get('games') or {}
    except (OSError, ValueError):
        return []
    if isinstance(g, list):   # NHL's history files
        return [_nhl_old(x) for x in g]
    return [x for d in sorted(g) for x in g[d]]


def seasons(sp):
    """[(label, games)], this season first, then the 2 before (history.json, history-2025.json)."""
    out = []
    for name in ('sport.json' if sp['key'] == 'nhl' else 'data.json', 'history.json', 'history-2025.json'):
        p = os.path.join(ROOT, sp['slug'], name)
        try:
            with open(p, encoding='utf-8') as f:
                lab = json.load(f).get('seasonLabel')
        except (OSError, ValueError):
            continue
        gs = _games(p)
        if gs:
            out.append((lab or '', gs))
    return out


def _line(d, *path):
    for k in path:
        d = (d or {}).get(k)
    return d


def rows(games, k):
    """One row per final game with the segment's lines: the segment's total / home spread, the game's,
    the segment's points and home margin (2nd Half: the final minus the 1st Half, overtime included)."""
    out = []
    for x in games:
        if x.get('state') != 'final' or x.get('as') is None:
            continue
        fo = x.get('fo') or {}
        gt, gs = _line(fo, 'game', 'total', 'line'), _line(fo, 'game', 'ats', 'home', 'line')
        res = x.get('res') or {}
        if k == '2h':
            src = fo.get('2h') or {}
            sc1 = _line(res, '1h', 'sc')
            if not sc1:
                continue
            a, h = x['as'] - sc1[0], x['hs'] - sc1[1]
            half = sc1
        else:
            src = (x.get('odds') or {}).get(k) or {}
            sc = _line(res, k, 'sc')
            if not sc:
                continue
            a, h = sc
            half = _line(res, '1h', 'sc')
        t, s = _line(src, 'total', 'line'), _line(src, 'ats', 'home', 'line')
        if t is None and s is None:
            continue
        out.append({'t': t, 's': s, 'op': _line(src, 'total', 'over'), 'up': _line(src, 'total', 'under'), 'sc': (a, h), 'gt': gt, 'gs': gs, 'pts': a + h, 'm': h - a, 'gpts': x['as'] + x['hs'],
                    'h1': (half[0] + half[1]) if half else None, 'm1': (half[1] - half[0]) if half else None,
                    'start': x.get('start'), 'away': x.get('away'), 'home': x.get('home')})
    return out


def wl(xs):
    w = sum(1 for v in xs if v > 0)
    l = sum(1 for v in xs if v < 0)
    return w, l


def rate(w, l):
    return f'{round(100 * w / (w + l))}% ({w}-{l})' if w + l else '-'


def season_line(R):
    """Over, favorite cover and home cover for one season's rows (NHL: the 1.5, ties, the home team 2-way)."""
    ov = wl([r['pts'] - r['t'] for r in R if r['t'] is not None])
    fav = wl([(r['m'] + r['s']) * (1 if r['s'] < 0 else -1) for r in R if r['s'] not in (None, 0)])
    home = wl([r['m'] + r['s'] for r in R if r['s'] is not None])
    avg = mean([r['t'] for r in R if r['t'] is not None]) if any(r['t'] is not None for r in R) else None
    return {'n': len(R), 'over': ov, 'fav': fav, 'home': home, 'avg': avg}


def mean(xs):
    xs = list(xs)
    return sum(xs) / len(xs) if xs else 0.0


def fit(xs, ys):
    """Least squares y = a + b x (+ c z...): xs is a list of columns. Plain Python (the refresh's test step
    has no numpy): the normal equations, solved by Gaussian elimination."""
    rows_ = [[1.0] + [float(c[i]) for c in xs] for i in range(len(ys))]
    k = len(rows_[0])
    A = [[sum(r[i] * r[j] for r in rows_) for j in range(k)] + [sum(r[i] * y for r, y in zip(rows_, ys))] for i in range(k)]
    for c in range(k):
        p = max(range(c, k), key=lambda r: abs(A[r][c]))
        A[c], A[p] = A[p], A[c]
        for r in range(k):
            if r != c and A[c][c]:
                f = A[r][c] / A[c][c]
                A[r] = [a - f * b for a, b in zip(A[r], A[c])]
    return [A[i][k] / A[i][i] if A[i][i] else 0.0 for i in range(k)]


def half5(v):
    return f'{round(v * 2) / 2:g}'



def novig(o, u):
    """The no-vig chance of the Over from its two prices."""
    if o is None or u is None:
        return None
    p = lambda x: 100 / (x + 100) if x > 0 else -x / (-x + 100)
    a, b = p(o), p(u)
    return a / (a + b)


def american(pr):
    """A chance as an American price (no vig)."""
    if pr <= 0 or pr >= 1:
        return '-'
    return f'{-round(100 * pr / (1 - pr))}' if pr >= 0.5 else f'+{round(100 * (1 - pr) / pr)}'


# ------------------------------------------------------------------ the blocks
# Chris, Dec 14 (afternoon; design canvas "NBA 1st Quarter page"): one flow under The Big Numbers and Top Moves.
#   1. {Sport} {seg} right now: a tile each (logo, one big number, a color per kind: green cover, warm Over,
#      purple Under / trends, gold line move), then Tonight's read (2-4 sentences written from the same data).
#   2. One teal RTYB 101 card, "How {sport} {seg} lines work", numbered steps: how the line is set, the spread,
#      reading the odds (what the page's How to read said, so that block hides on these pages), what really
#      happens, three seasons. Then How I bet it (Chris's answers, content/seg_tips.json) and Keep learning
#      (the guides, the glossary, the RTYB 101 page). The FAQ stays in the page's About (content/seo/).
TIPS = os.path.join(ROOT, 'content', 'seg_tips.json')
BB = '__ROOT__/'


def go(href, txt):
    return f'<a class="sg-go" href="{href}">{txt} &rarr;</a>'


def teams_of(sp):
    """{team id: team} as the rows name them (NHL: sport.json by code; the rest data.json by slug)."""
    try:
        with open(os.path.join(ROOT, sp['slug'], 'sport.json' if sp['key'] == 'nhl' else 'data.json'), encoding='utf-8') as f:
            return json.load(f).get('teams') or {}
    except (OSError, ValueError):
        return {}


def logo(sp, tid, team, size):
    """The team's logo (the site's own files), else nothing: the code next to it says who it is."""
    import icons
    if sp['key'] == 'nhl':
        code = (team or {}).get('code') or str(tid)
        if not (team or {}).get('svg', 1):
            return ''
        return icons.logo_html(f'{BB}assets/logos/{code}_light.svg', f'{BB}assets/logos/{code}_dark.svg', size)
    return icons.team_logo(sp['key'], tid, size)


def names(sp, tid, T):
    """(desktop name, phone code): the nickname for pro teams, the school for college (CLAUDE.md naming rule)."""
    t = T.get(tid) or {}
    code = t.get('code') or str(tid).upper()
    return (t.get('short') or t.get('name') or code), code


def team_html(sp, tid, T, size=40):
    d, m = names(sp, tid, T)
    return (f'<span class="sg-team">{logo(sp, tid, T.get(tid), size)}<span class="sg-nm-d">{esc(d)}</span>'
            f'<span class="sg-nm-m">{esc(m)}</span></span>')


def tone(w, l):
    """Over rate's side: warm 52%+, purple 48% and under, else none."""
    if not w + l:
        return ''
    p = w / (w + l)
    return ' sg-over' if p >= 0.52 else ' sg-under' if p <= 0.48 else ''


def tonight(sp, k, R, now):
    """[tile]: tonight's trends, the best cover and Over teams, the longest active streak, the biggest move today."""
    seg, slug = NAME[k], sp['slug']
    T = teams_of(sp)
    college = sp['label'] in LONG
    sec = lambda s: f'{BB}{slug}/{sp["sections"][s]}/?seg={k}'
    items = []
    # tonight's trends in the segment (trends.json: the free cards whole, the rest stand-ins)
    try:
        with open(os.path.join(ROOT, slug, 'trends.json'), encoding='utf-8') as f:
            tj = json.load(f)
        day = (now - timedelta(hours=5)).strftime('%Y-%m-%d')
        mine = [c for c in (((tj.get('slates') or {}).get(day) or {}).get('cards') or []) if c.get('seg') == k and c.get('scope') != 'conf']   # conference cards: the Trends page only (Dec 17)
        free = [c for c in mine if not c.get('pv') and c.get('w') is not None]
        if mine:
            best = max(free, key=lambda c: c.get('rate') or 0) if free else None
            items.append({'kind': 'trend', 'label': f'{seg} trends tonight', 'big': str(len(mine)),
                          'sub': (f'Best free one: {esc(best.get("title") or "")}, {rate(best["w"], best["l"])}' if best
                                  else f'{seg} trend{"s" if len(mine) != 1 else ""} on tonight&rsquo;s games'),
                          'link': go(sec('trends'), 'See them'), 'n': len(mine)})
    except (OSError, ValueError):
        pass
    by = {}
    for r in R:
        for side, sign in ((r['home'], 1), (r['away'], -1)):
            b = by.setdefault(side, {'c': [], 'o': []})
            if r['s'] is not None:
                b['c'].append(sign * (r['m'] + r['s']))
            if r['t'] is not None:
                b['o'].append(r['pts'] - r['t'])

    def best(key):
        rs = [(s, wl(v[key])) for s, v in by.items() if s in T and sum(wl(v[key])) >= (10 if college else 8)]
        return max(rs, key=lambda x: (x[1][0] / sum(x[1]), x[1][0])) if rs else None
    for key, kind, what, unit in (('c', 'cover', f'Best {seg} cover team', 'ATS'), ('o', 'over', f'Best {seg} Over team', 'Over')):
        b = best(key)
        if b:
            w, l = b[1]
            items.append({'kind': kind, 'label': what, 'team': b[0], 'big': f'{round(100 * w / (w + l))}%',
                          'sub': f'{w}-{l} {unit}', 'pct': round(100 * w / (w + l)), 'link': go(f'{BB}{slug}/{sp["sections"]["teams"]}/?seg={k}', 'Every team')})
    # the longest active streak: covers or Overs in a row, to the latest game
    seq = {}
    for r in sorted(R, key=lambda r: r['start'] or ''):
        for side, sign in ((r['home'], 1), (r['away'], -1)):
            if side not in T:
                continue
            s = seq.setdefault(side, {})
            if r['s'] is not None and r['m'] + r['s'] != 0:
                s['c'] = s.get('c', []) + [sign * (r['m'] + r['s']) > 0]
            if r['t'] is not None and r['pts'] != r['t']:
                s['o'] = s.get('o', []) + [r['pts'] > r['t']]

    def run(xs):
        n = 0
        for v in reversed(xs):
            if v != xs[-1]:
                break
            n += 1
        return n, (xs[-1] if xs else None)
    cand = []
    for side, s in seq.items():
        n, v = run(s.get('c', []))
        cand.append((n, side, 'covers' if v else 'non-covers', 'cover' if v else 'loss'))
        n, v = run(s.get('o', []))
        cand.append((n, side, 'Overs' if v else 'Unders', 'over' if v else 'under'))
    if cand:
        n, side, what, kind = max(cand)
        if n >= 4:
            items.append({'kind': 'streak', 'tone': kind, 'label': f'Longest {seg} streak', 'team': side, 'big': str(n),
                          'sub': f'straight {seg} {what}', 'what': what, 'n': n, 'link': go(sec('streaks'), 'All streaks')})
    # the biggest line move today (Line Check), games still to start
    try:
        with open(os.path.join(ROOT, slug, 'linecheck.json'), encoding='utf-8') as f:
            lc = json.load(f).get('games') or {}
        best_mv = None
        for g in lc.values():
            if not g.get('st') or g['st'] < now.strftime('%Y-%m-%dT%H:%MZ'):
                continue
            for mk, v in ((g.get('m') or {}).get(k) or {}).items():
                if mk not in ('ats', 'total', 'ml') or not isinstance(v, dict) or not v.get('d'):
                    continue
                size = (v.get('pts') or 0) * 2 if v.get('kind') == 'line' else (v.get('pct') or 0) / 2
                if not best_mv or size > best_mv[0]:
                    best_mv = (size, g, mk, v)
        if best_mv:
            _, g, mk, v = best_mv
            o, n_ = v.get('o') or [], v.get('n') or []
            d = v['d']
            P = lambda x: f'{int(round(x)):+d}'
            if mk == 'total':
                side = 'Over' if d > 0 else 'Under'
                big = f'{o[0]:g} &rarr; {n_[0]:g}' if v.get('kind') == 'line' else f'O {o[0]:g} {P(o[1])} &rarr; {P(n_[1])}'
                word, toward = f'{seg} O/U', f'Moved toward the {side}'
            elif mk == 'ats':
                fav = g.get('h') if d > 0 else g.get('a')
                hl = lambda x: x if d > 0 else -x
                big = (f'{hl(o[0]):+g} &rarr; {hl(n_[0]):+g}' if v.get('kind') == 'line' else f'{P(o[1])} &rarr; {P(n_[1])}')
                word, toward, side = f'{seg} spread, {esc(fav or "")}', f'Moved toward {esc(fav or "")}', None
            else:
                i = 1 if d > 0 else 0
                fav = g.get('h') if d > 0 else g.get('a')
                big = f'{P(o[i])} &rarr; {P(n_[i])}'
                word, toward, side = f'{seg} moneyline, {esc(fav or "")}', f'Moved toward {esc(fav or "")}', None
            items.append({'kind': 'move', 'label': f'Biggest {seg} line move', 'game': (g.get('as') or g.get('a'), g.get('hs') or g.get('h')),
                          'codes': (g.get('a'), g.get('h')), 'big': big, 'sub': word, 'mk': mk, 'fav': None if mk == 'total' else fav, 'toward': toward, 'side': side,
                          'link': '<a class="sg-go" href="#top-moves">Top Moves &uarr;</a>'})
    except (OSError, ValueError, TypeError, IndexError):
        pass
    return items, T


def tile(sp, it, T):
    kind = it['kind']
    tcls = {'trend': 'sg-t-purple', 'cover': 'sg-t-win', 'over': 'sg-t-warm', 'move': 'sg-t-gold'}.get(kind, '')
    if kind == 'streak':
        tcls = {'cover': 'sg-t-win', 'over': 'sg-t-warm', 'under': 'sg-t-purple', 'loss': 'sg-t-loss'}[it['tone']]
    head = ''
    if it.get('team'):
        head = team_html(sp, it['team'], T)
    elif kind == 'move':
        a, h = it['game']
        ca, ch = it['codes']
        nhl = sp['key'] == 'nhl'
        la = logo(sp, ca if nhl else a, T.get(ca if nhl else a), 32)
        lh = logo(sp, ch if nhl else h, T.get(ch if nhl else h), 32)
        head = f'<span class="sg-team">{la}<span class="sg-at">@</span>{lh}<span class="sg-mvt">{esc(ca or "")} @ {esc(ch or "")}</span></span>'
    if kind == 'streak':
        heat = 4 if it['n'] >= 9 else 3 if it['n'] >= 7 else 2 if it['n'] >= 5 else 1
        num = (f'<div class="sg-streak"><span class="sg-heat heat-{heat}">{it["big"]}</span>'
               f'<span>{esc(it["sub"])}</span></div>')
    elif kind == 'move':
        num = f'<div class="sg-mv"><span class="sg-k2">{it["sub"]}</span><span class="sg-big sg-big-s">{it["big"]}</span></div><span class="sg-sub">{it["toward"]}</span>'
    else:
        num = f'<div class="sg-num"><span class="sg-big">{it["big"]}</span><span class="sg-sub">{it["sub"]}</span></div>'
    bar = f'<div class="sg-bar"><i style="width:{it["pct"]}%"></i></div>' if it.get('pct') else ''
    return f'<div class="sg-tile {tcls}"><span class="sg-k">{esc(it["label"])}</span>{head}{num}{bar}{it["link"]}</div>'


def read_text(sp, k, R, items, T):
    """Tonight's read: 2-4 sentences from the same numbers, so the page says something new every day."""
    seg = NAME[k]
    out = []
    line = 1.5 if k == '1p' else None
    ow, ol = wl([r['pts'] - (line if line else r['t']) for r in R if (r['t'] == 1.5 if line else r['t'] is not None)])
    if ow + ol >= 30:
        p = ow / (ow + ol)
        what = 'Over 1.5' if line else 'Over'
        lean = (', so the Under has been the better side' if p <= 0.48 else ', so the Over has been the better side' if p >= 0.52
                else ', about a coin flip')
        out.append(f'This season the {seg} {what} is {rate(ow, ol)}{lean}.')
    by = {it['kind']: it for it in items}
    if 'streak' in by:
        s = by['streak']
        out.append(f'The {esc(names(sp, s["team"], T)[0])} have the longest active run: {s["n"]} straight {seg} {s["what"]}.' if sp['label'] not in LONG
                   else f'{esc(names(sp, s["team"], T)[0])} has the longest active run: {s["n"]} straight {seg} {s["what"]}.')
    if 'move' in by:
        m = by['move']
        a, h = m['codes']
        what = {'total': 'total', 'ats': 'spread', 'ml': 'moneyline'}[m['mk']]
        who = f'{esc(m["fav"] or "")}&rsquo;s ' if m.get('fav') else 'the '
        mv = m['big'].replace(' &rarr; ', ' to ')
        if mv.startswith('O '):   # a price-only total move: the Over's price
            ln, rest = mv[2:].split(' ', 1)
            what, mv = f'Over {ln} price', rest
        out.append(f'The biggest move today is {esc(a or "")} @ {esc(h or "")}: {who}{seg} {what} went from {mv}'
                   + (f', toward the {m["side"]}.' if m.get('side') else '.'))
    if 'trend' in by:
        n = by['trend']['n']
        out.append(f'Tonight&rsquo;s games have {n} {seg} trend{"s" if n != 1 else ""}.')
    return (f'<div class="sg-read"><span class="sg-k">Tonight&rsquo;s read</span><p>{" ".join(out)}</p></div>') if out else ''


def right_now(sp, k, R, now):
    items, T = tonight(sp, k, R, now)
    if not items:
        return ''
    day = (now - timedelta(hours=5)).strftime('%a, %b %-d')
    return (f'<section class="sg-now"><div class="sg-h"><h2>{esc(lab(sp))} {NAME[k]} right now</h2><span class="sg-date">{day}</span></div>'
            f'<div class="sg-tiles">{"".join(tile(sp, it, T) for it in items)}</div>{read_text(sp, k, R, items, T)}</section>')


# ---- the RTYB 101 card's steps
def step(n, title, body):
    return f'<div class="sg-step"><span class="sg-sn">{n} &middot; {title}</span>{body}</div>'


def bar(w, l, over='Over', under='Under'):
    if not w + l:
        return ''
    p = round(100 * w / (w + l))
    return (f'<div class="sg-ou"><div class="sg-ou-l"><span class="sg-o">{over} {p}% &middot; {w}</span>'
            f'<span class="sg-u">{l} &middot; {under} {100 - p}%</span></div>'
            f'<div class="sg-ou-bar"><i class="sg-ou-o" style="width:{p}%"></i><i class="sg-ou-u" style="width:{100 - p}%"></i></div></div>')


def odds_step(n, sp, k):
    g = f'{BB}betting-guides/glossary/'
    tie = ('A tied period is a push on the 2-way moneyline. ' if k == '1p' else
           'A tied segment is a push: Run To Your Bets measures the 2-way moneyline. ')
    return step(n, 'Read the odds',
                '<div class="sg-cells">'
                '<div class="sg-cell"><b>-130</b> favorite: risk $130 to win $100</div>'
                '<div class="sg-cell"><b>+113</b> underdog: risk $100 to win $113</div>'
                '<div class="sg-cell sg-best">Green outline: the <b>best price</b> right now</div></div>'
                f'<p>Open is the first price we saved. {tie}Terms: <a href="{g}#spread">spread</a>, <a href="{g}#total">total</a>, '
                f'<a href="{g}#moneyline">moneyline</a>, <a href="{g}#push">push</a>, <a href="{g}#line-move">line move</a>.</p>')


def seg_steps(sp, k, R):
    """The 1st Quarter / 1st Half: the share of the game total and spread, then what really happens."""
    seg = NAME[k]
    T = [r for r in R if r['t'] and r['gt']]
    if len(T) < 30:
        return [], None
    tr = mean([r['t'] / r['gt'] for r in T])
    a, b = fit([[r['gt'] for r in T]], [r['t'] for r in T])
    avg_gt = mean([r['gt'] for r in T])
    base = int(round(avg_gt / 10.0) * 10)
    ex = half5(a + b * base)
    tiles = ''.join(f'<div class="sg-mini{" sg-on" if g == base else ""}"><span>Game {g}</span><b>{half5(a + b * g)}</b></div>'
                    for g in (base - 20, base - 10, base, base + 10))
    s1 = step(1, 'Start from the game total',
              f'<div class="sg-eq"><div class="sg-eqt"><span><span class="sg-nm-d">Game total</span><span class="sg-nm-m">Game</span></span><b>{base}</b></div><i>&times;</i>'
              f'<div class="sg-eqt sg-eq-learn"><span><span class="sg-nm-d">{seg} share</span><span class="sg-nm-m">Share</span></span><b>{round(100 * tr)}%</b></div><i>&asymp;</i>'
              f'<div class="sg-eqt sg-eq-gold"><span><span class="sg-nm-d">{seg} total</span><span class="sg-nm-m">{ABBR[k]} total</span></span><b>{ex}</b></div></div>'
              f'<p>That&rsquo;s the starting number. Then the books move it for pace, rest and the matchup. '
              f'The {seg} total they post for each game total this season:</p><div class="sg-minis">{tiles}</div>')
    S = [r for r in R if r['s'] is not None and r['gs'] is not None and abs(r['gs']) >= 3]
    sr = mean([r['s'] / r['gs'] for r in S]) if len(S) >= 30 else None
    s2 = step(2, f'The spread runs {"a little bigger" if sr and sr > tr + 0.01 else "about the same"}' if sr else 'The spread',
              f'<p>The {seg} spread is about <b>{round(100 * sr)}% of the game spread</b>. A 10-point favorite is about '
              f'<b class="sg-hi">-{half5(10 * sr)}</b> in the {seg}.</p>') if sr else ''
    share = sum(r['pts'] for r in T) / sum(r['gpts'] for r in T)
    ow, ol = wl([r['pts'] - r['t'] for r in T])
    p = ow / (ow + ol) if ow + ol else 0.5
    side = 'Under' if p < 0.5 else 'Over'
    s4 = step(4, 'What really happens',
              f'<div class="sg-pair"><div class="sg-eqt"><span>Books price the {seg} at</span><b>{round(100 * tr, 1):g}%</b><span>of the game total</span></div>'
              f'<div class="sg-eqt"><span>The {seg} actually scores</span><b>{round(100 * share, 1):g}%</b><span>of the points</span></div></div>'
              + bar(ow, ol) +
              f'<p>{"The books set it a little high, so the Under" if share < tr - 0.002 and side == "Under" else "The books set it a little low, so the Over" if share > tr + 0.002 and side == "Over" else f"The {side}"} '
              f'has had the edge this season ({len(T)} games).</p>')
    return [s1, s2, s4], (ow, ol)


def halftime_steps(sp, R):
    """The 2nd Half: the halftime rules of thumb from this season's halftime lines."""
    T = [r for r in R if r['t'] and r['gt'] and r['h1'] is not None]
    S = [r for r in R if r['s'] is not None and r['gs'] is not None and r['m1'] is not None]
    if len(T) < 30:
        return [], None
    c = fit([[r['gt'] / 2 for r in T], [r['h1'] - r['gt'] / 2 for r in T]], [r['t'] for r in T])
    avg_gt = mean([r['gt'] for r in T])
    G = int(round(avg_gt / (10.0 if avg_gt > 100 else 1.0)) * (10 if avg_gt > 100 else 1))
    d1 = max(3, int(round(G * 0.1)))
    ex = [(G, G // 2 + d1, 'fast 1st Half'), (G, G // 2, 'on pace'), (G, G // 2 - d1, 'slow 1st Half')]
    minis = ''.join(f'<div class="sg-mini"><span>{w}: {p} at the half</span><b>{half5(c[0] + c[1] * g / 2 + c[2] * (p - g / 2))}</b>'
                    f'<span>{g - p} left on the game total</span></div>' for g, p, w in ex)
    s1 = step(1, 'The total starts at half the game total',
              f'<div class="sg-eq"><div class="sg-eqt"><span><span class="sg-nm-d">Game total</span><span class="sg-nm-m">Game</span></span><b>{G}</b></div><i>&divide;</i>'
              f'<div class="sg-eqt sg-eq-learn"><span>Halves</span><b>2</b></div><i>&asymp;</i>'
              f'<div class="sg-eqt sg-eq-gold"><span><span class="sg-nm-d">2nd Half total</span><span class="sg-nm-m">2H total</span></span><b>{half5(c[0] + c[1] * G / 2)}</b></div></div>'
              f'<p>It&rsquo;s <b>not</b> the game total minus the 1st Half. The halftime score barely moves it. '
              f'With a {G} game total, the 2nd Half total the books post:</p><div class="sg-minis sg-minis-3">{minis}</div>')
    s2 = ''
    if len(S) >= 30:
        d = fit([[r['gs'] for r in S], [r['m1'] for r in S]], [r['s'] for r in S])
        share, part = d[1], d[2]
        frac = {2: 'half', 3: 'a third', 4: 'a quarter', 5: 'a fifth', 6: 'a sixth', 7: 'a seventh', 8: 'an eighth'}.get(int(round(1 / part)) if part > 0.05 else 0, f'{round(100 * part)}%')
        cases = [(10, 'Up 10 at the half'), (0, 'Tied at the half'), (-10, 'Down 10 at the half')]
        minis = ''.join(f'<div class="sg-mini"><span>{w}</span><b>{half5(d[0] + share * -10 + part * mm)}</b><span>2nd Half line</span></div>' for mm, w in cases)
        tr = [r for r in S if r['gs'] <= -6 and r['m1'] < 0]
        cw, cl = wl([r['m'] + r['s'] for r in tr])
        rule = (f'about <b>{round(100 * share)}% of the game spread</b>, plus about {frac} of the halftime margin to the team that&rsquo;s behind'
                if part >= 0.08 else f'about <b>{round(100 * share)}% of the game spread</b>, and the halftime score barely moves it')
        s2 = step(2, 'The spread', f'<p>The 2nd Half spread is {rule}. A home team that was -10 before the game:</p><div class="sg-minis sg-minis-3">{minis}</div>'
                  + (f'<p>Home favorites of 6+ trailing at the half: {rate(cw, cl)} 2nd Half covers this season.</p>' if cw + cl >= 10 else ''))
    ow, ol = wl([r['pts'] - r['t'] for r in T])
    s4 = step(4, 'What really happens', bar(ow, ol) + f'<p>The 2nd Half total this season, {len(T)} games. Rules of thumb, not picks.</p>')
    return [s1, s2, s4], (ow, ol)


def period_steps(sp, R):
    """NHL's 1st Period: the total is almost always 1.5 goals, so the lesson is its price and the game total."""
    T = [r for r in R if r['t'] == 1.5 and r['gt'] and novig(r['op'], r['up']) is not None]
    if len(T) < 30:
        return [], None
    by = {}
    for r in T:
        by.setdefault(r['gt'], []).append(r)
    minis = ''
    for gt in sorted(by):
        xs = by[gt]
        if len(xs) < 15:
            continue
        pr = mean(novig(r['op'], r['up']) for r in xs)
        w, l = wl([r['pts'] - 1.5 for r in xs])
        minis += (f'<div class="sg-mini"><span>Game {gt:g}</span><b>{american(pr)}</b><span>Over 1.5 hit {round(100 * w / (w + l)) if w + l else 0}%</span></div>')
    ow, ol = wl([r['pts'] - 1.5 for r in T])
    ties = sum(1 for r in T if r['sc'][0] == r['sc'][1])
    pr_all = mean(novig(r['op'], r['up']) for r in T)
    s1 = step(1, 'The 1.5 stays, the price moves',
              f'<p>The 1st Period total is <b>1.5 goals almost every night</b>. What moves is the price: the higher the game total, '
              f'the more the Over 1.5 costs. The no-vig Over 1.5 price by game total this season:</p><div class="sg-minis">{minis}</div>')
    s2 = step(2, 'Ties are common', f'<p><b>{round(100 * ties / len(T))}%</b> of 1st Periods end tied. That&rsquo;s a push on the 2-way moneyline '
              f'and a loss on the 3-way, unless you bet the tie.</p>')
    s4 = step(4, 'What really happens',
              f'<div class="sg-pair"><div class="sg-eqt"><span>Books price the Over 1.5 at</span><b>{round(100 * pr_all)}%</b><span>on average</span></div>'
              f'<div class="sg-eqt"><span>It has hit</span><b>{round(100 * ow / (ow + ol)) if ow + ol else 0}%</b><span>{len(T)} games</span></div></div>'
              + bar(ow, ol, 'Over 1.5', 'Under 1.5'))
    return [s1, s2, s4], (ow, ol)


NUM = {2: 'two', 3: 'three'}


def seasons_step(n, sp, k, S):
    seg, slug = NAME[k], sp['slug']
    if k == '1p':
        out, overs = '', []
        for lb, gs in S:
            R = [r for r in rows(gs, '1p') if r['t'] == 1.5]
            if len(R) < 20:
                continue
            ow, ol = wl([r['pts'] - 1.5 for r in R])
            overs.append((lb, ow / (ow + ol) if ow + ol else 0))
            ties = sum(1 for r in R if r['sc'][0] == r['sc'][1])
            hw, hl = wl([r['sc'][1] - r['sc'][0] for r in R])
            both = sum(1 for r in R if r['sc'][0] and r['sc'][1])
            out += (f'<tr><th scope="row">{esc(lb)}</th><td data-l="Over 1.5"><span class="sg-chip{tone(ow, ol)}">{rate(ow, ol)}</span></td>'
                    f'<td data-l="Tied">{round(100 * ties / len(R))}%</td><td data-l="Home wins">{rate(hw, hl)}</td>'
                    f'<td data-l="Both score">{round(100 * both / len(R))}%</td></tr>')
        head = '<th scope="col">Season</th><th scope="col">Over 1.5</th><th scope="col">Tied</th><th scope="col">Home wins (2-way)</th><th scope="col">Both score</th>'
    else:
        out, overs = '', []
        for lb, gs in S:
            x = season_line(rows(gs, k))
            if x['n'] < 20:
                continue
            w, l = x['over']
            overs.append((lb, w / (w + l) if w + l else 0))
            out += (f'<tr><th scope="row">{esc(lb)}</th><td data-l="Games">{x["n"]}</td><td data-l="Avg total">{half5(x["avg"]) if x["avg"] else "-"}</td>'
                    f'<td data-l="Over"><span class="sg-chip{tone(w, l)}">{rate(w, l)}</span></td><td data-l="Favorites">{rate(*x["fav"])}</td>'
                    f'<td data-l="Home">{rate(*x["home"])}</td></tr>')
        head = ('<th scope="col">Season</th><th scope="col">Games</th><th scope="col">Avg total</th><th scope="col">Over</th>'
                '<th scope="col">Favorites cover</th><th scope="col">Home cover</th>')
    if not out:
        return ''
    note = ''
    if len(overs) >= 2:
        now_p = overs[0][1]
        if now_p == min(p for _, p in overs):
            note = f'This season&rsquo;s {round(100 * now_p)}% Over is the lowest of the {NUM.get(len(overs), len(overs))}.'
            href = f'{BB}{slug}/{sp["sections"]["trends"]}/?seg={k}'
            note = f'<p class="sg-call">{note} <a href="{href}">See the {seg} trends &rarr;</a></p>'
        elif now_p == max(p for _, p in overs):
            note = f'This season&rsquo;s {round(100 * now_p)}% Over is the highest of the {NUM.get(len(overs), len(overs))}.'
            href = f'{BB}{slug}/{sp["sections"]["trends"]}/?seg={k}'
            note = f'<p class="sg-call">{note} <a href="{href}">See the {seg} trends &rarr;</a></p>'
    return step(n, {1: 'This season', 2: 'Two seasons', 3: 'Three seasons'}.get(len(overs), f'{len(overs)} seasons'),
                f'<table class="sg-tbl sg-hist"><thead><tr>{head}</tr></thead><tbody>{out}</tbody></table>{note}')


def how_i_bet(sp, k):
    try:
        with open(TIPS, encoding='utf-8') as f:
            tips = json.load(f).get(k) or []
    except (OSError, ValueError):
        return ''
    tips = [t for t in tips if not t.get('sports') or sp['key'] in t['sports']]
    if not tips:
        return ''
    li = ''
    for t in tips:
        lk = t.get('link')
        more = f' <a class="sg-go" href="{BB}{lk[1].replace("{slug}", sp["slug"])}">{esc(lk[0])} &rarr;</a>' if lk else ''
        li += f'<li><b>{esc(t["title"])}</b><p>{esc(t["text"])}{more}</p></li>'
    return (f'<div class="sg-bet"><span class="sg-sn">How I bet the {esc(lab(sp))} {NAME[k]}</span>'
            f'<p class="sg-by">From the founder of Run To Your Bets. <a href="{BB}about/">Why I built it &rarr;</a></p><ol class="sg-tips">{li}</ol></div>')


def keep_learning(sp, k):
    g = f'{BB}betting-guides/'
    seg = NAME[k]
    anchor = {'1q': '1st-quarter', '1h': '1st-half', '2h': '1st-half', '1p': '1st-period'}[k]
    pills = []
    if k != '1p':
        pills.append((f'{g}quarters-halves/', 'What 1Q, 1H and 2H mean'))
    pills.append((f'{g}first-segment-betting/', 'How quarter and half bets work' if k != '1p' else 'How 1st Period bets work'))
    if k == '1p':
        pills.append((f'{g}3-way-moneyline/', '3-way moneyline'))
    stats_seg = {'1q': '1st Quarter', '1h': '1st Half', '2h': '1st Half', '1p': '1st Period'}[k]   # Chris, Dec 21: link the Stats page in search words
    pills.append((f'{BB}{sp["slug"]}/stats/', f'{lab(sp)} {stats_seg} stats'))
    pills += [(f'{BB}{sp["slug"]}/betting-guide/', f'{lab(sp)} betting guide'), (f'{g}units/', 'Units'),
              (f'{g}glossary/#{anchor}', f'Glossary: {seg}'), (f'{BB}how-to-use/', 'How to use Run To Your Bets')]
    return ('<div class="sg-more"><span class="sg-sn">Keep learning</span><div class="sg-pills">'
            + ''.join(f'<a class="gd-pill" href="{h}">{t}</a>' for h, t in pills) + '</div></div>')


def learn(sp, k, R, S):
    seg = NAME[k]
    steps, ou = (halftime_steps(sp, R) if k == '2h' else period_steps(sp, R) if k == '1p' else seg_steps(sp, k, R))
    if not steps:
        return ''
    s1, s2, s4 = steps
    parts = [s1, s2, odds_step(3, sp, k), s4, seasons_step(5, sp, k, S)]
    left = ''.join(p for p in parts[:3] if p)
    right = ''.join(p for p in parts[3:] if p)
    return (f'<section class="st-card sg-learn"><div class="sg-lh"><span class="sg-101">RTYB 101</span>'
            f'<h2>How {esc(lab(sp))} {seg} lines work</h2></div>'
            f'<div class="sg-cols"><div class="sg-col">{left}</div><div class="sg-col">{right}</div></div>'
            f'{how_i_bet(sp, k)}{keep_learning(sp, k)}</section>')


def page_ids(sp):
    """{team id as the data names it: team page path} (NHL: the code; the rest: the slug in data_seed/teams)."""
    if sp['key'] == 'nhl':
        return {c: f"{BB}nhl/{sp['sections']['teams']}/{c.lower()}/" for c in teams_of(sp)}
    try:
        with open(os.path.join(ROOT, 'data_seed', 'teams', f"{sp['key']}.json"), encoding='utf-8') as f:
            ts = json.load(f).get('teams') or []
    except (OSError, ValueError):
        return {}
    return {t['slug']: f"{BB}{sp['slug']}/{sp['sections']['teams']}/{t['slug']}/" for t in ts if t.get('slug')}


def records(sp, k):
    """The segment's team records in the built page (Chris, Jan 1, SEO plan: "nba first quarter ats",
    "nba first half ats records"; crawlers and AI tools read the page, not the odds board's script).
    The sport's free view (free_records.FREE: 1H ATS, NHL 1P Over 1.5) shows every team (college: the top 25);
    any other segment shows the top 5 and links the Teams index, as the Teams index does for guests.
    No 2nd Half: its lines aren't in the team records."""
    import free_records
    import seo_text
    m = 'total' if sp['key'] == 'nhl' else 'ats'
    if k == '2h':
        return ''
    try:
        with open(os.path.join(ROOT, sp['slug'], 'sport.json' if sp['key'] == 'nhl' else 'data.json'), encoding='utf-8') as f:
            doc = json.load(f)
    except (OSError, ValueError):
        return ''
    T = doc.get('teams') or {}
    urls = page_ids(sp)
    by = {t: [] for t in T if t in urls}
    for _, day in sorted((doc.get('games') or {}).items()):
        for g in day:
            if g.get('state') != 'final' or not g.get('res'):
                continue
            for t in (g.get('away'), g.get('home')):
                if t in by:
                    by[t].append(g)
    rs = [(t, seo_text.Agg(gs, k, m, t)) for t, gs in by.items()]
    rs = [(t, a) for t, a in rs if a.pct is not None and a.gp >= free_records.MIN_GAMES]
    if len(rs) < 5:
        return ''
    rs.sort(key=lambda x: (-x[1].w / (x[1].w + x[1].l), -x[1].gp, (T[x[0]].get('short') or T[x[0]].get('name') or '').lower()))
    college = sp['label'] in LONG
    free = free_records.spec(sp['key']) == (k, m)
    n = (25 if college else len(rs)) if free else 5
    seg, L = NAME[k], lab(sp)
    what, col, letters = (f'{seg} Over 1.5', 'Over %', 'O-U') if m == 'total' else (f'{seg} ATS', 'Cover %', 'W-L-P')
    rows_html = ''
    for i, (t, a) in enumerate(rs[:n], 1):
        rows_html += (f'<tr><td class="num">{i}</td><td class="team-cell"><a class="sg-rl" href="{urls[t]}">{team_html(sp, t, T, 24)}</a></td>'
                      f'<td class="num">{a.rec()}</td><td class="num">{a.pct}%</td></tr>')
    top = rs[0]
    head = f'{L} {seg} Over 1.5 Records' if m == 'total' else f'{L} {seg} ATS Records'
    lead = (f'Every team&rsquo;s {esc(what)} record this season, best first (finals only, {free_records.MIN_GAMES}+ games).' if free and not college
            else f'The top {n} {esc(what)} records this season ({free_records.MIN_GAMES}+ games).')
    more = go(f"{BB}{sp['slug']}/{sp['sections']['teams']}/?seg={k}", f'Every team&rsquo;s {esc(seg)} record')
    return (f'<section class="sg-recs" id="seg-records"><div class="sg-h"><h2>{esc(head)}</h2></div>'
            f'<div class="sg-rgrid"><div class="sg-rtext"><p>{lead} {"" if college else "The "}{esc(names(sp, top[0], T)[0])} lead{"s" if college else ""} at {top[1].pct}% ({top[1].rec()}).</p>{more}</div>'
            f'<div class="st-card sg-rcard"><table class="sg-rt"><thead><tr><th class="num sg-rk">#</th><th>Team</th>'
            f'<th class="num">{esc(what)} <span class="sg-th2">({letters})</span></th><th class="num">{col}</th></tr></thead>'
            f'<tbody>{rows_html}</tbody></table></div></div></section>')


def blocks(sp, k, now=None):
    """The segment page's content under the odds board."""
    now = now or datetime.now(timezone.utc)
    S = seasons(sp)
    if not S:
        return ''
    R = rows(S[0][1], k)
    inner = right_now(sp, k, R, now) + records(sp, k) + learn(sp, k, R, S)
    return f'<div class="sg-blocks" id="segBlocks" data-seg="{k}">{inner}</div>' if inner else ''


SEG_JS_NOTE = 'assets/sport.js segPage: the pills move between these pages without a reload'


def body(sp, k, base_body):
    """The Odds page's body (build_site.sport_app_body, the blocks already under Top Moves) opened on segment k."""
    m = json.dumps(page_map(sp), separators=(',', ':'))
    return base_body.replace('<div id="sportApp" data-section="odds">',
                             f'<div id="sportApp" data-section="odds" data-seg-page="{k}" data-seg-pages=\'{m}\'>', 1)


def base_body(sp, base):
    """The main Odds page: the same page map (its empty #segBlocks comes from sport_app_body)."""
    if not pages(sp):
        return base
    m = json.dumps(page_map(sp), separators=(',', ':'))
    return base.replace('<div id="sportApp" data-section="odds">', f'<div id="sportApp" data-section="odds" data-seg-pages=\'{m}\'>', 1)


def meta(sp, k):
    seg = NAME[k]
    return {'title': f'{lab(sp)} {seg} Lines & Odds Today | Run To Your Bets', 'h1': f'{lab(sp)} {seg} Lines & Odds',
            'desc': f'{lab(sp)} {seg} lines and odds at every sportsbook today, how the {seg} line is set, and our {seg} trends and history.',
            'section': 'odds'}
