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
LAUNCH = {'nba': ['1q', '1h', '2h']}   # the pages that are live; the rest of the spread sports after Chris's review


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
def _games(path):
    try:
        with open(path, encoding='utf-8') as f:
            g = json.load(f).get('games') or {}
    except (OSError, ValueError):
        return []
    return [x for d in sorted(g) for x in g[d]]


def seasons(sp):
    """[(label, games)], this season first, then the 2 before (history.json, history-2025.json)."""
    out = []
    for name in ('data.json', 'history.json', 'history-2025.json'):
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
        out.append({'t': t, 's': s, 'gt': gt, 'gs': gs, 'pts': a + h, 'm': h - a, 'gpts': x['as'] + x['hs'],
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
    """Over, favorite cover and home cover for one season's rows."""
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


# ------------------------------------------------------------------ the blocks
def card(title, body, cls=''):
    return (f'<section class="st-card sg-card{(" " + cls) if cls else ""}"><div class="st-head"><h4>{esc(title)}</h4></div>'
            f'{body}</section>')


def how_set(sp, k, R):
    """How the books set the segment's line from the game's, and what really happens."""
    seg = NAME[k]
    T = [r for r in R if r['t'] and r['gt']]
    if len(T) < 30:
        return ''
    if k == '2h':
        return halftime(sp, R)
    tr = mean([r['t'] / r['gt'] for r in T])
    a, b = fit([[r['gt'] for r in T]], [r['t'] for r in T])
    avg_gt = mean([r['gt'] for r in T])
    base = int(round(avg_gt / 10.0) * 10)
    tbl = ''.join(f'<tr><td>{g}</td><td>{half5(a + b * g)}</td></tr>' for g in (base - 20, base - 10, base, base + 10))
    S = [r for r in R if r['s'] is not None and r['gs'] is not None and abs(r['gs']) >= 3]
    sr = mean([r['s'] / r['gs'] for r in S]) if len(S) >= 30 else None
    share = sum(r['pts'] for r in T) / sum(r['gpts'] for r in T)
    ow, ol = wl([r['pts'] - r['t'] for r in T])
    body = (f'<p class="sg-lead">The {seg} total is about <b>{round(100 * tr)}% of the game total</b>. Take the game total, '
            f'work out that share, and that&rsquo;s your starting number. Then move up or down from there.</p>'
            f'<table class="sg-tbl"><thead><tr><th scope="col">Game total</th><th scope="col">{seg} total the books post</th></tr></thead>'
            f'<tbody>{tbl}</tbody></table>'
            + (f'<p>Spreads scale differently: the {seg} spread is about <b>{round(100 * sr)}% of the game spread</b>, so a '
               f'10-point favorite is about {half5(10 * sr)} in the {seg}.'
               + (' Favorites are priced a little stronger early than a straight share of the game.' if sr > tr + 0.01 else '')
               + '</p>' if sr else '')
            + f'<p><b>What really happens:</b> the {seg} has produced {round(100 * share, 1):g}% of the points this season, '
              f'and the {seg} Over has hit {rate(ow, ol)}.'
            + (' The books price it a little high, so the Under has the edge so far.' if ow < ol and share < tr else
               ' The Over has had the better of it so far.' if ow > ol else '') + '</p>'
            f'<p class="sg-note">From {len(T)} {sp["label"]} games this season with both lines saved. Updated every build.</p>')
    return card(f'How the {seg} line is set', body)


def halftime(sp, R):
    """The 2nd Half page: the halftime rules of thumb from this season's halftime lines."""
    T = [r for r in R if r['t'] and r['gt'] and r['h1'] is not None]
    S = [r for r in R if r['s'] is not None and r['gs'] is not None and r['m1'] is not None]
    if len(T) < 30:
        return ''
    c = fit([[r['gt'] / 2 for r in T], [r['h1'] - r['gt'] / 2 for r in T]], [r['t'] for r in T])
    avg_gt = mean([r['gt'] for r in T])
    G = int(round(avg_gt / 10.0) * 10)
    ex = [(G, G // 2 + 20), (G, G // 2 - 10), (G, G // 2)]
    ex_t = ''.join(f'<tr><td>{g}</td><td>{p}</td><td>{g - p}</td><td>{half5(c[0] + c[1] * g / 2 + c[2] * (p - g / 2))}</td></tr>' for g, p in ex)
    ow, ol = wl([r['pts'] - r['t'] for r in T])
    body = (f'<p class="sg-lead">Most people take the game total, subtract the 1st Half points and call that the 2nd Half '
            f'total. <b>The books don&rsquo;t.</b> They start the 2nd Half at about half the game total, and a hot or cold '
            f'1st Half barely moves it.</p>'
            f'<table class="sg-tbl"><thead><tr><th scope="col">Game total</th><th scope="col">1st Half points</th>'
            f'<th scope="col">What&rsquo;s left</th><th scope="col">2nd Half total the books post</th></tr></thead><tbody>{ex_t}</tbody></table>')
    if len(S) >= 30:
        d = fit([[r['gs'] for r in S], [r['m1'] for r in S]], [r['s'] for r in S])
        share, part = d[1], d[2]
        fav = -10
        cases = [(0, 'tied at the half'), (-10, 'down 10 at the half'), (10, 'up 10 at the half')]
        rows_ = ''.join(f'<tr><td>Home -10, {w}</td><td>Home {half5(d[0] + share * fav + part * mm)}</td></tr>' for mm, w in cases)
        frac = {2: 'half', 3: 'a third', 4: 'a quarter', 5: 'a fifth', 6: 'a sixth', 7: 'a seventh', 8: 'an eighth'}.get(int(round(1 / part)) if part > 0.05 else 0, f'{round(100 * part)}%')
        tr = [r for r in S if r['gs'] <= -6 and r['m1'] < 0]
        cw, cl = wl([r['m'] + r['s'] for r in tr])
        body += (f'<p><b>The spread:</b> the 2nd Half spread is about <b>{round(100 * share)}% of the game spread</b>, then '
                 f'about <b>{frac} of the halftime margin</b> goes to the team that&rsquo;s behind. The books expect the better '
                 f'team to bounce back, but only part of the way.</p>'
                 f'<table class="sg-tbl"><thead><tr><th scope="col">Pregame line and halftime score</th><th scope="col">2nd Half line</th></tr></thead>'
                 f'<tbody>{rows_}</tbody></table>'
                 + (f'<p>Home favorites of 6 or more who were behind at the half covered the 2nd Half {rate(cw, cl)} this season.</p>' if cw + cl >= 10 else ''))
    body += (f'<p><b>What really happens:</b> the 2nd Half Over has hit {rate(ow, ol)} this season.</p>'
             f'<p class="sg-note">From {len(T)} {sp["label"]} games this season with the halftime lines saved. Updated every build. '
             f'These are rules of thumb to read a halftime line, not picks.</p>')
    return card('How the 2nd Half line is set', body)


def history(sp, k, S):
    """This season and the 2 before: Over, favorites, home teams, the average line."""
    seg = NAME[k]
    lines = [(lab, season_line(rows(gs, k))) for lab, gs in S]
    lines = [(lab, x) for lab, x in lines if x['n'] >= 20]
    if not lines:
        return ''
    tr = ''.join(f'<tr><th scope="row">{esc(lab)}</th><td data-l="Games">{x["n"]}</td><td data-l="Avg total">{half5(x["avg"]) if x["avg"] else "-"}</td>'
                 f'<td data-l="Over">{rate(*x["over"])}</td><td data-l="Favorites">{rate(*x["fav"])}</td><td data-l="Home">{rate(*x["home"])}</td></tr>' for lab, x in lines)
    return card(f'{sp["label"]} {seg} history', f'<table class="sg-tbl sg-hist"><thead><tr><th scope="col">Season</th><th scope="col">Games</th>'
                f'<th scope="col">Avg total</th><th scope="col">Over</th><th scope="col">Favorites cover</th><th scope="col">Home cover</th></tr></thead>'
                f'<tbody>{tr}</tbody></table><p class="sg-note">Games with a saved {seg} line. Pushes left out.</p>')


def teams_of(sp):
    try:
        with open(os.path.join(ROOT, sp['slug'], 'data.json'), encoding='utf-8') as f:
            return json.load(f).get('teams') or {}
    except (OSError, ValueError):
        return {}


def tonight(sp, k, R, now):
    """The best free trend, the best teams, the longest active streak and the biggest line move today."""
    seg, slug, root = NAME[k], sp['slug'], '__ROOT__/'
    T = teams_of(sp)
    nm = lambda s: (T.get(s) or {}).get('name') or str(s).upper()
    link = lambda sec, txt: f'<a class="sg-go" href="{root}{slug}/{sp["sections"][sec]}/?seg={k}">{txt} &rarr;</a>'
    items = []
    # the best free trend on today's slate (trends.json keeps the free cards whole, the rest stand-ins)
    try:
        with open(os.path.join(ROOT, slug, 'trends.json'), encoding='utf-8') as f:
            tj = json.load(f)
        day = (now - timedelta(hours=5)).strftime('%Y-%m-%d')
        cards = ((tj.get('slates') or {}).get(day) or {}).get('cards') or []
        mine = [c for c in cards if c.get('seg') == k]
        free = [c for c in mine if not c.get('pv') and c.get('w') is not None]
        if free:
            c = max(free, key=lambda c: c.get('rate') or 0)
            items.append((f'Tonight&rsquo;s best {seg} trend', f'<b>{esc(c.get("title") or "")}</b>: {rate(c["w"], c["l"])}, '
                          f'{len(c.get("games") or [])} game{"s" if len(c.get("games") or []) != 1 else ""} tonight.', link('trends', f'All {seg} trends')))
        elif mine:
            items.append((f'{seg} trends tonight', f'{len(mine)} {seg} trend{"s" if len(mine) != 1 else ""} on tonight&rsquo;s games.', link('trends', f'See the {seg} trends')))
    except (OSError, ValueError):
        pass
    # the best teams this season: cover % and Over % in the segment (8+ games)
    by = {}
    for r in R:
        for side, sign in ((r['home'], 1), (r['away'], -1)):
            b = by.setdefault(side, {'c': [], 'o': []})
            if r['s'] is not None:
                b['c'].append(sign * (r['m'] + r['s']))
            if r['t'] is not None:
                b['o'].append(r['pts'] - r['t'])
    def best(key):
        rs = [(s, wl(v[key])) for s, v in by.items() if s in T and sum(wl(v[key])) >= 8]
        return max(rs, key=lambda x: (x[1][0] / sum(x[1]), x[1][0])) if rs else None
    b = best('c')
    if b:
        items.append((f'Best {seg} cover team', f'<b>{esc(nm(b[0]))}</b> cover the {seg} spread {rate(*b[1])} this season.', link('teams', f'Every team in the {seg}')))
    b = best('o')
    if b:
        items.append((f'Best {seg} Over team', f'<b>{esc(nm(b[0]))}</b> games go Over the {seg} total {rate(*b[1])} this season.', link('teams', f'Every team in the {seg}')))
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
        if not xs:
            return 0, None
        n = 0
        for v in reversed(xs):
            if v != xs[-1]:
                break
            n += 1
        return n, xs[-1]
    cand = []
    for side, s in seq.items():
        n, v = run(s.get('c', []))
        cand.append((n, side, f'{"covered" if v else "failed to cover"} the {seg} spread'))
        n, v = run(s.get('o', []))
        cand.append((n, side, f'gone {"Over" if v else "Under"} the {seg} total'))
    if cand:
        n, side, what = max(cand)
        if n >= 4:
            items.append((f'Longest active {seg} streak', f'<b>{esc(nm(side))}</b> have {what} {n} straight games.', link('streaks', f'All {seg} streaks')))
    # the biggest line move today (Line Check), games still to start
    try:
        with open(os.path.join(ROOT, slug, 'linecheck.json'), encoding='utf-8') as f:
            lc = json.load(f).get('games') or {}
        best_mv = None
        for g in lc.values():
            if not g.get('st') or g['st'] < now.strftime('%Y-%m-%dT%H:%MZ'):
                continue
            for mk, v in ((g.get('m') or {}).get(k) or {}).items():
                if mk == 'tt' or not isinstance(v, dict) or not v.get('d'):
                    continue
                size = (v.get('pts') or 0) * 2 if v.get('kind') == 'line' else (v.get('pct') or 0) / 2
                if not best_mv or size > best_mv[0]:
                    best_mv = (size, g, mk, v)
        if best_mv:
            _, g, mk, v = best_mv
            word = {'ats': 'spread', 'total': 'total', 'ml': 'moneyline'}.get(mk, mk)
            o, n_ = v.get('o') or [], v.get('n') or []
            moved = f'{o[0]:g} &rarr; {n_[0]:g}' if o and n_ and mk != 'ml' else 'the price moved'
            items.append((f'Biggest {seg} line move today', f'<b>{esc(g.get("a", ""))} @ {esc(g.get("h", ""))}</b> {seg} {word}: {moved}.',
                          f'<a class="sg-go" href="#top-moves">Line Check: Top Moves &rarr;</a>'))
    except (OSError, ValueError):
        pass
    if not items:
        return ''
    body = '<div class="sg-tonight">' + ''.join(f'<div class="sg-item"><span class="sg-k">{t}</span><p>{b}</p>{l}</div>' for t, b, l in items) + '</div>'
    return card(f'{sp["label"]} {seg} right now', body, 'sg-wide')


def blocks(sp, k, now=None):
    """The segment page's content under the odds board."""
    now = now or datetime.now(timezone.utc)
    S = seasons(sp)
    if not S:
        return ''
    R = rows(S[0][1], k)
    parts = [tonight(sp, k, R, now), how_set(sp, k, R), history(sp, k, S)]
    inner = ''.join(p for p in parts if p)
    return f'<div class="sg-blocks" id="segBlocks" data-seg="{k}">{inner}</div>' if inner else ''


SEG_JS_NOTE = 'assets/sport.js segPage: the pills move between these pages without a reload'


def body(sp, k, base_body):
    """The Odds page's body (build_site.sport_app_body) opened on segment k, with its blocks under the board."""
    m = json.dumps(page_map(sp), separators=(',', ':'))
    out = base_body.replace('<div id="sportApp" data-section="odds">',
                            f'<div id="sportApp" data-section="odds" data-seg-page="{k}" data-seg-pages=\'{m}\'>', 1)
    i = out.find('</noscript></div>')
    if i >= 0:
        i += len('</noscript></div>')
        out = out[:i] + blocks(sp, k) + out[i:]
    return out


def base_body(sp, base):
    """The main Odds page: the same page map, and an empty spot the segment pages' blocks swap into."""
    if not pages(sp):
        return base
    m = json.dumps(page_map(sp), separators=(',', ':'))
    out = base.replace('<div id="sportApp" data-section="odds">', f'<div id="sportApp" data-section="odds" data-seg-pages=\'{m}\'>', 1)
    i = out.find('</noscript></div>')
    if i >= 0:
        i += len('</noscript></div>')
        out = out[:i] + '<div class="sg-blocks" id="segBlocks"></div>' + out[i:]
    return out


def meta(sp, k):
    seg = NAME[k]
    return {'title': f'{sp["label"]} {seg} Lines & Odds Today | Run To Your Bets', 'h1': f'{sp["label"]} {seg} Odds',
            'desc': f'{sp["label"]} {seg} odds at every sportsbook today, how the {seg} line is set, and our {seg} trends and history.',
            'section': 'odds'}
