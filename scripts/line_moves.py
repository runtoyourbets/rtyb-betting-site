"""
Line Moves (Chris, Dec 19): /line-moves/ and /{sport}/line-moves/.

A move clears the bar for its sport and segment (linecheck.qualifies: full game 1.5+, halves 1+, quarters 0.5+,
football across 3 or 7, hockey and baseball totals 0.5+, prices 4%+ (hockey's 1st period 2%)).

Every day with odds gets {slug}/line-moves/days/{day}.json ({day, label, html}), rendered here once: the day's
Top 10 Line Moves (biggest first, 2 a game at most; Cards | List), then every game as one fixed grid (segments x
Spread · Total · Moneyline; NHL adds the 1st period team totals), games with a move first (10, then More), the rest
folded. A past day grades each move: did the side the market moved toward win at the closing line (Won / Lost /
Push), and the day's tally. College: a conference picker over the games. {slug}/line-moves/days.json lists the days
for the date bar. Today's page is plain HTML (Google and AI search read it); the date bar swaps in another day's html.
Last season's days come from the saved odds files (each has the open, the close and the scores).
"""
import html
import json
import os
import re
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import linecheck
import sports

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ET = ZoneInfo('America/New_York')
SEG = {'1q': '1Q', '2q': '2Q', '1h': '1H', '2h': '2H', '1p': '1P', '1i': '1st Inn', 'f5': 'F5', 'f3': 'F3', 'game': 'Game'}
SEG_NAME = {'1q': '1st Quarter', '1h': '1st Half', '2h': '2nd Half', '1p': '1st Period', '1i': '1st Inning', 'f5': 'First 5',
            'f3': 'First 3', 'game': 'Game'}
SEG_ORDER = ['1p', '1i', 'f3', 'f5', '1q', '1h', '2q', '2h', 'game']
MKS = ('ats', 'total', 'ml')
NO_ML = {'ncaab'}   # Chris, Dec 19: college basketball's moneyline just follows the spread; no ML moves anywhere on its page
MK_NAME = {'ats': 'Spread', 'total': 'Total', 'ml': 'Moneyline', 'tt': 'Team Total'}
ATS_NAME = {'nhl': 'Puck Line', 'mlb': 'Run Line', 'ncaabase': 'Run Line'}
NEED_BOOKS = {'ncaab': 2, 'ncaaf': 2, 'ncaabase': 2}
DIR = 'line-moves/'
TOP = 10
PER_GAME = 2
RECENT = 3   # days before today rewritten every run (late finals, regrades)
AHEAD = 8
LM_V = 7   # the day files' look; a new number rewrites every past day once


def esc(s):
    return html.escape(str(s if s is not None else ''), quote=True)


def mk_short(key, m):
    if m == 'ats':
        return 'PL' if key == 'nhl' else 'RL' if key in ('mlb', 'ncaabase') else 'ATS'
    return {'ml': 'ML', 'total': 'O/U', 'tt': 'TT'}.get(m, m)


def num(x):
    r = round(x * 10) / 10
    return 'PK' if r == 0 else f'{r:+g}'


def price(p):
    return (f'+{round(p)}' if p > 0 else str(round(p))) if isinstance(p, (int, float)) else ''


def _read(path):
    try:
        with open(path, encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def started(st, now):
    try:
        return bool(st) and datetime.fromisoformat(st.replace('Z', '+00:00')) <= now
    except ValueError:
        return False


def when(st, wk=False):
    """The start in ET; football weeks put the weekday first ("Sun 1:00 PM ET")."""
    if not st:
        return ''
    try:
        return datetime.fromisoformat(st.replace('Z', '+00:00')).astimezone(ET).strftime(('%a ' if wk else '') + '%-I:%M %p ET')
    except ValueError:
        return ''


def size_of(x):
    return x['pts'] * 2 if x.get('kind') == 'line' else (x.get('pct') or 0) / 2


# ---------------------------------------------------------------- the data

def grade(m, x, sc, side=None):
    """'W' / 'L' / 'P' for the side the market moved toward, at the closing line; None without a score."""
    if not sc or not x or not x.get('d') or len(sc) < 2 or sc[0] is None or sc[1] is None:
        return None
    a, h = sc
    up = 1 if x['d'] > 0 else -1
    try:
        if m == 'ats':
            v = (h - a + x['n'][0]) * up
        elif m == 'ml':
            v = (h - a) * up
        elif m == 'total':
            v = ((a + h) - x['n'][0]) * up
        elif m == 'tt':
            v = ((h if side == 'home' else a) - x['n'][0]) * up
        else:
            return None
    except (TypeError, IndexError):
        return None
    return 'W' if v > 0 else 'L' if v < 0 else 'P'


def conf_short(full):
    if not full:
        return ''
    import conferences
    return (conferences.CONF_INFO.get(full) or (re.sub(r' Conference$', '', full),))[0]


def _logo_info(doc, slug):
    t = (doc.get('teams') or {}).get(slug) or {}
    kind = 'svg' if t.get('svg') else (t.get('logo') or (doc.get('otherLogos') or {}).get(slug) or '')
    return [kind, t.get('color') or '']


def _books(og):
    """How many sportsbooks posted any line for an odds-file game (college needs 2+)."""
    ids = set()
    for blk in (og.get('books') or {}, ((og.get('full') or {}).get('books') or {})):
        for seg in blk.values():
            for mk in (seg or {}).values():
                if isinstance(mk, dict):
                    ids.update(mk.keys())
    return len(ids) or None


def day_games(sp, doc, d, recs):
    """[game dict] for one day: the moves of every market on the page, graded once final."""
    key = sp['key']
    odds = _read(os.path.join(ROOT, sp['slug'], 'odds', f'{d}.json')) or {}
    by_pair = {(x.get('away'), x.get('home')): x for x in odds.get('games') or []}
    teams = doc.get('teams') or {}
    codes = dict(doc.get('otherCodes') or {})
    for slug, t in teams.items():
        if isinstance(t, dict) and t.get('code'):
            codes[slug] = t['code']
    need = NEED_BOOKS.get(key)
    out = []
    sched = (doc.get('games') or {}).get(d)
    if not sched:   # last season: the data file holds this season only, so the odds file stands in for the schedule
        sched = [{'id': f"{x.get('away')}-{x.get('home')}-{d}", 'away': x.get('away'), 'home': x.get('home'), 'start': x.get('start'),
                  'state': x.get('state'), 'nb': _books(x)} for x in odds.get('games') or [] if x.get('away') and x.get('home')]
    for g in sched:
        if g.get('state') in ('postponed', 'canceled'):
            continue
        if need and g.get('nb') is not None and g['nb'] < need:
            continue
        og = by_pair.get((g.get('away'), g.get('home')))
        if not og:
            continue
        mv = linecheck.game_moves(og, key, recs)
        if not mv:
            continue
        score = og.get('score') or {}
        final = og.get('state') == 'final' or g.get('state') == 'final'
        keep = {}
        for seg, ms in mv.items():
            row = {}
            for m in MKS:
                if m == 'ml' and key in NO_ML:
                    continue
                x = ms.get(m)
                if x:
                    x = dict(x)
                    x['res'] = grade(m, x, score.get(seg)) if final else None
                    row[m] = x
            if key == 'nhl' and seg == '1p' and isinstance(ms.get('tt'), dict):
                for side in ('away', 'home'):
                    y = ms['tt'].get(side)
                    if y:
                        y = dict(y)
                        y['res'] = grade('tt', y, score.get(seg), side) if final else None
                        row[f'tt-{side}'] = y
            if row:
                keep[seg] = row
        if not keep:
            continue
        ta, th = teams.get(g['away']) or {}, teams.get(g['home']) or {}
        a = codes.get(g['away']) or g['away'].upper()[:4]
        h = codes.get(g['home']) or g['home'].upper()[:4]
        try:
            import h2h
            mu = h2h.path(sp, doc, g['away'], g['home'])
        except Exception:   # noqa: BLE001  no page, no link
            mu = None
        out.append({'mu': mu, 'id': str(g['id']), 'a': a, 'h': h, 'as': g['away'], 'hs': g['home'], 'st': g.get('start'), 'final': final,
                    'sc': score.get('game'), 'na': linecheck.nickname(ta) or a, 'nh': linecheck.nickname(th) or h,
                    'ca': ta.get('conference') or '', 'ch': th.get('conference') or '', 'm': keep,
                    'fa': ta.get('name') or ta.get('school') or '', 'fh': th.get('name') or th.get('school') or '',
                    'la': _logo_info(doc, g['away']), 'lh': _logo_info(doc, g['home'])})
    out.sort(key=lambda x: (x['st'] or '', x['a']))
    return out


# ---------------------------------------------------------------- the markup

def logo(key, slug, code, info, size, root):
    kind, st = (info or ['', ''])[0], f' style="width:{size}px;height:{size}px"'
    if kind == 'svg':
        b = f'{root}assets/logos/{slug}_'
        return f'<span class="tlogo"{st}><img class="tl-light" src="{b}light.svg" alt="" loading="lazy"><img class="tl-dark" src="{b}dark.svg" alt="" loading="lazy"></span>'
    if kind in ('d', 'l'):
        p = f'{root}assets/logos/{key}/{slug}'
        if kind == 'd':
            return f'<span class="tlogo"{st}><img class="tl-light" src="{p}.png" alt="" loading="lazy"><img class="tl-dark" src="{p}-dark.png" alt="" loading="lazy"></span>'
        return f'<span class="tlogo"{st}><img src="{p}.png" alt="" loading="lazy"></span>'
    hexc = ((info or ['', ''])[1] or '5B6674').replace('#', '')
    try:
        r, g, b = int(hexc[0:2], 16), int(hexc[2:4], 16), int(hexc[4:6], 16)
    except ValueError:
        r = g = b = 90
        hexc = '5B6674'
    fg = '#111' if 0.299 * r + 0.587 * g + 0.114 * b > 150 else '#FFF'
    return f'<span class="team-badge" style="width:{size}px;height:{size}px;background:#{hexc};color:{fg}">{esc(code)}</span>'


RES = {'W': ('lm-hit', 'Won'), 'L': ('lm-miss', 'Lost'), 'P': ('lm-push', 'Push')}
# the Picks pages' Cards | List icons (listview_client.js IC_CARDS / IC_LIST)
IC_CARDS = ('<svg viewBox="0 0 14 14" aria-hidden="true"><rect x="1" y="1" width="5" height="5" rx="1" fill="currentColor"/><rect x="8" y="1" width="5" height="5" rx="1" fill="currentColor"/>'
            '<rect x="1" y="8" width="5" height="5" rx="1" fill="currentColor"/><rect x="8" y="8" width="5" height="5" rx="1" fill="currentColor"/></svg>')
IC_LIST = ('<svg viewBox="0 0 14 14" aria-hidden="true"><rect x="1" y="2" width="12" height="2" rx="1" fill="currentColor"/><rect x="1" y="6" width="12" height="2" rx="1" fill="currentColor"/>'
           '<rect x="1" y="10" width="12" height="2" rx="1" fill="currentColor"/></svg>')
# the Market persona's squiggle (bettor_types.ICON['market']): a graded move, Chris Dec 19
SQUIG = ('<svg class="lm-sq" width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" '
         'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M3 12h4l3-7 4 14 3-7h4"/></svg>')


def toward(g, m, x):
    """(now, open, open short): a market read from the side it moved toward (no move: home / the total).
    Open is '' with no move; open short drops the team code (the grid cell under the line, Chris Dec 19)."""
    d = x.get('d') or 0
    o, n = x.get('o'), x.get('n')
    if m in ('total', 'tt-away', 'tt-home'):
        pre = (g['a'] + ' ') if m == 'tt-away' else (g['h'] + ' ') if m == 'tt-home' else ''
        if x.get('kind') == 'price' and d:
            i, ou = (1, 'o') if d > 0 else (2, 'u')
            return f"{pre}{ou}{n[0]:g} {price(n[i])}", f"{pre}{ou}{o[0]:g} {price(o[i])}", price(o[i])
        return f'{pre}{n[0]:g}', (f'{pre}{o[0]:g}' if d else ''), (f'{o[0]:g}' if d else '')
    up = d >= 0
    code = g['h'] if up else g['a']
    if m == 'ml':
        i = 1 if up else 0
        return f'{code} {price(n[i])}', (f'{code} {price(o[i])}' if d else ''), (price(o[i]) if d else '')
    s = 1 if up else -1
    now = f'{code} {num(s * n[0])}'
    if x.get('kind') == 'price' and d:
        return f'{now} {price(n[1])}', f'{code} {num(s * o[0])} {price(o[1])}', price(o[1])
    return now, (f'{code} {num(s * o[0])}' if d else ''), (num(s * o[0]) if d else '')


def res_chip(x):
    res = RES.get(x.get('res')) if x.get('d') else None
    return f'<span class="lm-res {res[0]}">{SQUIG}{res[1]}</span>' if res else ''


def cell(g, m, x):
    if not x:
        return '<div class="lm-c lm-none">-</div>'
    now, _, short = toward(g, m, x)
    if not x.get('d'):
        return f'<div class="lm-c"><span class="lm-now">{esc(now)}</span></div>'
    return f'<div class="lm-c lm-mv"><span class="lm-now">{esc(now)}</span><span class="lm-fr">{esc(short)}</span></div>'


def moved_game(g):
    return any(x.get('d') for ms in g['m'].values() for x in ms.values())


def game_grid(key, g, now, root):
    segs = sorted(g['m'], key=lambda s: SEG_ORDER.index(s) if s in SEG_ORDER else 99)
    cs = [m for m in MKS if not (m == 'ml' and key in NO_ML)]
    if key == 'nhl' and any(('tt-away' in g['m'][s]) or ('tt-home' in g['m'][s]) for s in segs):
        cs += ['tt-away', 'tt-home']
    def head_of(m):
        if m == 'tt-away':
            return f"{g['a']} TT"
        if m == 'tt-home':
            return f"{g['h']} TT"
        return mk_short(key, m)
    head = ''.join(f'<div class="lm-h">{esc(head_of(m))}</div>' for m in cs)
    rows = ''.join(f'<div class="lm-sl">{esc(SEG.get(s, s))}</div>' + ''.join(cell(g, m, g['m'][s].get(m)) for m in cs) for s in segs)
    sc = g.get('sc') if g.get('final') and g.get('sc') and None not in g['sc'] else None
    if sc:
        st = 'Final'
    else:
        st = 'Started' if started(g['st'], now) else esc(when(g['st'], g.get('wk')))
    cf = f'|{conf_short(g["ca"])}|{conf_short(g["ch"])}|'
    if key in sports.COLLEGE:
        cf += ''.join(sorted({'g:p|' if is_power(key, c) else 'g:m|' for c in (g['ca'], g['ch']) if c}))
    tm = ' '.join(str(v) for v in (g['a'], g['h'], g['na'], g['nh'], g.get('fa', ''), g.get('fh', ''))).lower()
    note = '' if moved_game(g) else '<p class="lm-qnote">No line moves.</p>'
    def nm(name):   # the matchup page behind each name (Chris, Dec 19)
        return (f'<a class="lm-tn" href="{root}{g["mu"].lstrip("/")}">{esc(name)}</a>' if g.get('mu') else f'<b>{esc(name)}</b>')
    def score(i):
        if not sc:
            return ''
        win = sc[i] > sc[1 - i]
        return f'<span class="lm-sc{"" if win else " lm-sc-lo"}">{sc[i]}</span>'
    return (f'<div class="st-card lm-game" id="g-{esc(g["id"])}" data-cf="{esc(cf)}" data-tm="{esc(tm)}" data-st="{esc(g["st"] or "")}"'
            f' data-nm="{esc(g["na"] + " at " + g["nh"])}">'
            f'<div class="lm-gh">{logo(key, g["as"], g["a"], g["la"], 24, root)}{nm(g["na"])}{score(0)}<span class="lm-at">at</span>'
            f'{logo(key, g["hs"], g["h"], g["lh"], 24, root)}{nm(g["nh"])}{score(1)}<span class="lm-when">{st}</span></div>'
            f'<div class="lm-grid" style="--lm-n:{len(cs)}"><div class="lm-h lm-hs"></div>{head}{rows}</div>{note}</div>')


def top_moves(key, games):
    out = []
    for g in games:
        for seg, ms in g['m'].items():
            for m, x in ms.items():
                if x and x.get('d'):
                    out.append((size_of(x), g['st'] or '', g, seg, m, x))
    out.sort(key=lambda t: (-t[0], t[1]))
    per, keep = {}, []
    for t in out:
        if per.get(t[2]['id'], 0) >= PER_GAME:
            continue
        per[t[2]['id']] = per.get(t[2]['id'], 0) + 1
        keep.append(t)
        if len(keep) == TOP:
            break
    return keep


def mk_of(m):
    return 'tt' if m.startswith('tt') else m


def candidates(key, games):
    """Every move that can make a Top 10 under some segment / market filter: each (segment, market)'s 10 biggest,
    biggest first (the page's script picks the filter's 10, 2 a game)."""
    by = {}
    for g in games:
        for seg, ms in g['m'].items():
            for m, x in ms.items():
                if x and x.get('d'):
                    by.setdefault((seg, mk_of(m)), []).append((size_of(x), g['st'] or '', g, seg, m, x))
    out = []
    for v in by.values():
        v.sort(key=lambda t: (-t[0], t[1]))
        out += v[:TOP]
    out.sort(key=lambda t: (-t[0], t[1]))
    return out


def tallies(games):
    """{'seg|mk': [w, l, p]} for every filter (all|all, seg|all, all|mk, seg|mk): the record line follows the pills."""
    out = {}
    for g in games:
        for seg, ms in g['m'].items():
            for m, x in ms.items():
                r = x.get('res') if x and x.get('d') else None
                if r not in ('W', 'L', 'P'):
                    continue
                for k in ('all|all', f'{seg}|all', f'all|{mk_of(m)}', f'{seg}|{mk_of(m)}'):
                    t = out.setdefault(k, [0, 0, 0])
                    t['WLP'.index(r)] += 1
    return out


def top_card(key, t, now, root, rank, graded=False):
    _, _, g, seg, m, x = t
    nowt, fr, _ = toward(g, m, x)
    up = x['d'] > 0
    if m in ('total', 'tt-away', 'tt-home'):
        who = (f'<span class="tm-logos">{logo(key, g["as"], g["a"], g["la"], 22, root)}{logo(key, g["hs"], g["h"], g["lh"], 22, root)}</span>'
               f'<span class="tm-who">{esc(g["a"])} / {esc(g["h"])}</span>')
    else:
        slug, code, info, opp = (g['hs'], g['h'], g['lh'], g['a']) if up else (g['as'], g['a'], g['la'], g['h'])
        who = (f'<span class="tm-logos">{logo(key, slug, code, info, 24, root)}</span><span class="tm-who">{esc(code)}</span>'
               f'<span class="tm-opp">{"vs " if up else "@ "}{esc(opp)}</span>')
    lab = f'{SEG.get(seg, seg)} {mk_short(key, "tt" if m.startswith("tt") else m)}'
    sc = g.get('sc') if g.get('final') and g.get('sc') and None not in g['sc'] else None
    whn = (f'Final · {sc[0]}-{sc[1]}' if sc else 'Final') if g.get('final') else ('Started' if started(g['st'], now) else when(g['st'], g.get('wk')))
    return (f'<a class="st-card tm-card lm-top" href="#g-{esc(g["id"])}" data-seg="{esc(seg)}" data-mk="{esc(mk_of(m))}" data-g="{esc(g["id"])}">'
            f'<span class="tm-top"><span class="lm-rank">{rank}</span><span class="bn-label">{esc(lab)}</span><span class="tm-when">{esc(whn)}</span></span>'
            f'<span class="tm-team">{who}</span>'
            f'<span class="tm-mv"><span class="tm-from">{esc(fr)}</span><span class="lm-ar" aria-label="to">&rarr;</span><span class="tm-to">{esc(nowt)}</span></span>'
            + (f'<span class="lm-foot">{res_chip(x)}</span>' if res_chip(x) else '') + '</a>')   # Won / Lost as soon as the game is final (Chris, Dec 19 night)


def tally(games):
    w = l = p = 0
    for g in games:
        for ms in g['m'].values():
            for x in ms.values():
                r = x.get('res') if x.get('d') else None
                w, l, p = w + (r == 'W'), l + (r == 'L'), p + (r == 'P')
    return w, l, p


def is_power(key, conf):
    import conferences
    return conf_short(conf) in {conf_short(c) for c in conferences.POWER.get(key, [])}


def conf_picker(key, games):
    """College: the conference picker (All, the power group, the rest, then each conference) and a team search."""
    if key not in sports.COLLEGE:
        return ''
    import conferences
    cs = {conf_short(c) for g in games for c in (g['ca'], g['ch']) if c} - {''}
    power = [conf_short(c) for c in conferences.POWER.get(key, [])]
    pw, mid = conferences.GROUPS.get(key, ('Power', 'Mid-Majors'))
    p_opts = [c for c in power if c in cs]
    m_opts = sorted(c for c in cs if c not in power)
    og = lambda lab, xs: (f'<optgroup label="{esc(lab)}">' + ''.join(f'<option value="{esc(c)}">{esc(c)}</option>' for c in xs) + '</optgroup>') if xs else ''
    return ('<div class="lm-filt"><select class="conf-select" data-lm-conf aria-label="Conference">'
            f'<option value="">All conferences</option><option value="g:p">{esc(pw)}</option><option value="g:m">{esc(mid)}</option>'
            + og(pw, p_opts) + og(mid, m_opts) + '</select>'
            '<input type="search" class="lm-q" data-lm-q placeholder="Search a team" aria-label="Search a team" autocomplete="off"></div>')


def day_html(sp, games, now, root='__ROOT__/', graded=False):
    """graded: the day (football: the week) is over; only then the results and the record show (Chris, Dec 19)."""
    key, name = sp['key'], sports.seo_name(sp)
    wk = weekly(sp)
    unit = 'week' if wk else 'day'
    on = 'this week' if wk else 'on this day'
    for g in games:
        g['wk'] = wk
    if not games:
        return f'<p class="tm-note">No {esc(name)} games with lines this {unit}.</p>'
    top = top_moves(key, games)
    cand = candidates(key, games)
    first = {id(t[5]) for t in top}
    w, l, p = tally(games)
    done = graded
    rec = ''
    if False and w + l + p:   # Chris, Dec 21: no record line (graded at the close it sits near 50%); tallies stay in the data
        pct = f' ({round(100 * w / (w + l))}%)' if w + l else ''
        on_rec = on if graded else ('so far this week' if wk else 'so far today')
        rec = (f'<p class="lm-tally" data-on="{esc(on_rec)}" data-recs="{esc(json.dumps(tallies(games), separators=(",", ":")))}">'
               f'Line moves {on_rec}: <b class="nw">{w}-{l}{"-" + str(p) if p else ""}</b>{pct}, graded at the closing line.</p>')
    games_word = 'games begin' if not wk else 'each game begins'
    if done:
        lead_top = ('The biggest line moves since the open, every quarter, half and full game, biggest first. '
                    'Won means the side the line moved toward won at the closing line; Lost means it lost.')
        lead_g = 'Every game with its closing line. A gold cell moved enough to count; the number under it is where it opened.'
        upd = ''
    else:
        lead_top = (f'The biggest line moves since the open, every quarter, half and full game, biggest first. '
                    f'Lines keep moving until {games_word}, so games can move in and out of the Top 10. Won or Lost shows as soon as a game is final.')
        lead_g = ('Every game with its line now. A gold cell moved enough to count; the number under it is where it opened. '
                  'Games with a move come first.')
        upd = f'<p class="lm-upd">Updated {now.astimezone(ET).strftime("%-I:%M %p ET")}</p>'
    lead_top = f'<p class="lm-lead">{lead_top}</p>'
    lead_g = f'<p class="lm-lead">{lead_g}</p>'
    order = {id(t[5]): i + 1 for i, t in enumerate(top)}
    cards = ''.join(top_card(key, t, now, root, order.get(id(t[5]), ''), graded).replace('<a class="st-card tm-card lm-top"',
                    '<a class="st-card tm-card lm-top"' + ('' if id(t[5]) in first else ' hidden'), 1) for t in cand)
    segs = [x for x in SEG_ORDER if any(t[3] == x for t in cand)]
    mks = [x for x in ('ats', 'total', 'ml', 'tt') if any(mk_of(t[4]) == x for t in cand)]
    def pill(attr, v, label, on):
        return f'<button type="button" class="seg-btn" data-{attr}="{v}" aria-pressed="{"true" if on else "false"}">{esc(label)}</button>'
    pills = ''
    if len(segs) > 1 or len(mks) > 1:   # B (Chris, Dec 19): segment on top, market under it, every sport
        pills = ('<div class="lm-filt-pills"><div class="fr-pills" role="group" aria-label="Segment">' + pill('lm-seg', 'all', 'All', True)
                 + ''.join(pill('lm-seg', x, SEG_NAME.get(x, x), False) for x in segs) + '</div>'
                 '<div class="fr-pills lm-mkrow" role="group" aria-label="Market">' + pill('lm-mk', 'all', 'All', True)
                 + ''.join(pill('lm-mk', x, ATS_NAME.get(key, 'Spread') if x == 'ats' else MK_NAME[x], False) for x in mks) + '</div></div>')
    view = ('<div class="lv-sw lm-view" role="group" aria-label="View"><button type="button" class="seg-btn" data-lm-view="cards" aria-pressed="true">'
            f'{IC_CARDS}<span>Cards</span></button><button type="button" class="seg-btn" data-lm-view="list" aria-pressed="false">{IC_LIST}<span>List</span></button></div>') if cards else ''
    sec_top = (f'<section class="fr-sec lm-topsec" id="top-10"><div class="fr-head"><h2>Top 10 {esc(name)} Line Moves</h2>{view}</div>{lead_top}{pills}'
               + (f'<div class="tm-cards lm-cards">{cards}</div><p class="tm-note lm-nomv" hidden>No line moves in this market {on}.</p>' + '<button type="button" class="lm-btn lm-all10" data-lm-all10 hidden>Show all 10</button>'
                  if cards else f'<p class="tm-note">No line moves {on}.</p>') + rec + upd + '</section>')
    moved = [g for g in games if moved_game(g)]
    quiet = [g for g in games if not moved_game(g)]
    grids = ''.join(game_grid(key, g, now, root) for g in moved)
    qs = ''.join(game_grid(key, g, now, root) for g in quiet)
    fold = (f'<details class="lm-quietbox"><summary>{len(quiet)} game{"s" if len(quiet) != 1 else ""} with no line moves</summary>'
            f'<div class="lm-games">{qs}</div></details>') if quiet else ''
    sec_g = (f'<section class="fr-sec" id="games"><div class="fr-head"><h2>Every {esc(name)} Game</h2>{conf_picker(key, games)}</div>{lead_g}{"" if graded else '<button type="button" class="lm-btn lm-upnext" data-lm-up hidden></button>'}'
             + (f'<div class="lm-games" data-lm-cap="6">{grids}</div><button type="button" class="lm-btn lm-more" data-lm-more hidden>More games</button>'
                if grids else f'<p class="tm-note">No games with line moves {on}.</p>')
             + fold + '</section>')
    return sec_top + sec_g


# ---------------------------------------------------------------- the days

def weekly(sp):
    return sp.get('schedule') == 'week'


def week_key(dd):
    """Football weeks run Tuesday to Monday: the key is the Tuesday."""
    return dd - timedelta(days=(dd.weekday() - 1) % 7)


def span(a, b):
    if a == b:
        return a.strftime('%b %-d')
    return a.strftime('%b %-d') + '-' + (b.strftime('%-d') if a.month == b.month else b.strftime('%b %-d'))


def week_label(doc, first, last):
    """'Week 16 · Dec 17-21', 'Bowls · Dec 16-22', else the dates alone (last season)."""
    name = ''
    for w in doc.get('weeks') or []:
        try:
            ws, we = date.fromisoformat(w['start']), date.fromisoformat(w['end'])
        except (KeyError, ValueError):
            continue
        if ws <= last and we >= first:
            name = w.get('label') or ''
            break
    return (name + ' \u00b7 ' if name else '') + span(first, last)


def write_days(sp, now, recs=None, root=ROOT):
    """Writes {slug}/line-moves/days/{day}.json (past days once, the last RECENT days and the week ahead every run)
    and days.json. Football: one file a week (Tuesday to Monday, keyed by the Tuesday). Returns [keys]."""
    key, base = sp['key'], os.path.join(root, sp['slug'])
    doc = _read(os.path.join(base, 'sport.json' if key == 'nhl' else 'data.json'))
    if not doc:
        return []
    recs = recs if recs is not None else linecheck.records()
    today = now.astimezone(ET).date()
    odir, ddir = os.path.join(base, 'odds'), os.path.join(base, DIR, 'days')
    os.makedirs(ddir, exist_ok=True)
    wk = weekly(sp)
    units = {}
    for f in sorted(os.listdir(odir)) if os.path.isdir(odir) else []:
        if not re.fullmatch(r'\d{4}-\d{2}-\d{2}\.json', f):
            continue
        dd = date.fromisoformat(f[:-5])
        if dd > today + timedelta(days=AHEAD):
            continue
        units.setdefault(week_key(dd) if wk else dd, []).append(dd)
    have, labels = [], {}
    for u, dds in sorted(units.items()):
        k = u.isoformat()
        out = os.path.join(ddir, k + '.json')
        fresh = max(dds) >= today - timedelta(days=RECENT)
        old = _read(out) if os.path.exists(out) and not fresh else None
        if old and old.get('v') == LM_V:
            have.append(k)
            labels[k] = old.get('label') or ''
            continue
        games, used = [], []
        for dd in sorted(dds):
            gs = day_games(sp, doc, dd.isoformat(), recs)
            if gs:
                games += gs
                used.append(dd)
        if not games:
            if os.path.exists(out):
                os.remove(out)
            continue
        label = week_label(doc, used[0], used[-1]) if wk else u.strftime('%a, %b %-d')
        over = (u + timedelta(days=6) if wk else u) < today
        body = {'day': k, 'label': label, 'v': LM_V, 'html': day_html(sp, games, now, graded=over)}
        with open(out, 'w', encoding='utf-8') as fh:
            json.dump(body, fh, ensure_ascii=False, separators=(',', ':'))
        have.append(k)
        labels[k] = label
    if wk:   # the day files from before football went by weeks
        for f in os.listdir(ddir):
            if f.endswith('.json') and f[:-5] not in have:
                os.remove(os.path.join(ddir, f))
    today_k = (week_key(today) if wk else today).isoformat()
    out = {'days': have, 'today': today_k}
    if wk:
        out['weekly'] = True
        out['labels'] = labels
    with open(os.path.join(base, DIR, 'days.json'), 'w', encoding='utf-8') as fh:
        json.dump(out, fh, ensure_ascii=False, separators=(',', ':'))
    return have


def unit_games(sp, doc, k, recs):
    """The games of a day, or of a football week (Tuesday k to Monday)."""
    if not weekly(sp):
        return day_games(sp, doc, k, recs)
    d0, out = date.fromisoformat(k), []
    for i in range(7):
        out += day_games(sp, doc, (d0 + timedelta(days=i)).isoformat(), recs)
    for g in out:
        g['wk'] = True
    return out


def open_day(days, now, wk=False):
    """The day (football: the week) the page opens on: today's if it has games, else the next, else the last."""
    td = now.astimezone(ET).date()
    today = (week_key(td) if wk else td).isoformat()
    later = [d for d in days if d >= today]
    return later[0] if later else (days[-1] if days else today)


# ---------------------------------------------------------------- the pages

JS = '''<script>(function(){var r=document.getElementById('lm');if(!r||!r.getAttribute('data-slug'))return;var box=r.querySelector('#lmDay'),root=r.getAttribute('data-root')||'/',slug=r.getAttribute('data-slug');
var days=[],labels={},wk=r.hasAttribute('data-wk'),cur=r.getAttribute('data-day'),KEY='rtyb-view',fSeg='all',fMk='all';
function lab(a,v){var b=r.querySelector('[data-'+a+'="'+v+'"]');return b?b.textContent:'';}
function top(){var k=r.querySelector('.lm-topsec .lm-cards');if(!k)return;var per={},n=0;
k.querySelectorAll('.lm-top').forEach(function(c){var ok=(fSeg==='all'||c.getAttribute('data-seg')===fSeg)&&(fMk==='all'||c.getAttribute('data-mk')===fMk),g=c.getAttribute('data-g');
if(ok&&n<10&&(per[g]||0)<2){per[g]=(per[g]||0)+1;n++;c.hidden=false;c.classList.toggle('lm-x',n>5);var rk=c.querySelector('.lm-rank');if(rk)rk.textContent=n;}else{c.hidden=true;c.classList.remove('lm-x');}});
var b=r.querySelector('[data-lm-all10]');if(b)b.hidden=n<=5||k.classList.contains('lm-open');var no=r.querySelector('.lm-nomv');if(no)no.hidden=n>0;
r.querySelectorAll('[data-lm-seg]').forEach(function(x){x.setAttribute('aria-pressed',String(x.getAttribute('data-lm-seg')===fSeg));});
r.querySelectorAll('[data-lm-mk]').forEach(function(x){x.setAttribute('aria-pressed',String(x.getAttribute('data-lm-mk')===fMk));});
var t=r.querySelector('.lm-tally');if(t){var rc={};try{rc=JSON.parse(t.getAttribute('data-recs')||'{}');}catch(e){}var x=rc[fSeg+'|'+fMk];t.hidden=!x;
if(x){var nm=(fSeg==='all'&&fMk==='all')?'Line moves':((fSeg==='all'?'':lab('lm-seg',fSeg)+' ')+(fMk==='all'?'':lab('lm-mk',fMk)+' ')+'moves').replace(/^./,function(c){return c.toUpperCase();});
var d=x[0]+x[1];t.innerHTML=nm+' '+t.getAttribute('data-on')+': <b class="nw">'+x[0]+'-'+x[1]+(x[2]?'-'+x[2]:'')+'</b>'+(d?' ('+Math.round(100*x[0]/d)+'%)':'')+', graded at the closing line.';}}}
function upnext(){var b=r.querySelector('[data-lm-up]');if(!b)return;var now=Date.now(),best=null;r.querySelectorAll('.lm-game[data-st]').forEach(function(g){var t=Date.parse(g.getAttribute('data-st'));if(t>now&&(!best||t<best.t))best={g:g,t:t};});
b.hidden=!best;if(!best)return;b.textContent='\u25B6 Up next: '+best.g.getAttribute('data-nm')+' \u00B7 '+new Date(best.t).toLocaleTimeString('en-US',{hour:'numeric',minute:'2-digit',timeZone:'America/New_York'})+' ET';b._g=best.g;}
function view(){var v='cards';try{v=localStorage.getItem(KEY)==='list'?'list':'cards';}catch(e){}r.classList.toggle('lm-list',v==='list');r.querySelectorAll('[data-lm-view]').forEach(function(b){b.setAttribute('aria-pressed',String(b.getAttribute('data-lm-view')===v));});}
function cap(){var c=r.querySelector('.lm-games[data-lm-cap]'),sel=r.querySelector('[data-lm-conf]'),cf=sel?sel.value:'',qi=r.querySelector('[data-lm-q]'),q=qi?qi.value.trim().toLowerCase():'';
function okg(g){return (!cf||(g.getAttribute('data-cf')||'').indexOf('|'+cf+'|')>-1)&&(!q||(g.getAttribute('data-tm')||'').indexOf(q)>-1);}
if(c){var open=c.classList.contains('lm-open'),n=0;c.querySelectorAll('.lm-game').forEach(function(g){var ok=okg(g);if(ok)n++;g.hidden=!ok||(!open&&!q&&n>6);});
var b=r.querySelector('[data-lm-more]');if(b)b.hidden=open||!!q||n<=6;}
r.querySelectorAll('.lm-quietbox .lm-game').forEach(function(g){g.hidden=!okg(g);});
var qb=r.querySelector('.lm-quietbox');if(qb&&q)qb.open=true;}
function bar(){var i=days.indexOf(cur),p=r.querySelector('#lmPrev'),x=r.querySelector('#lmNext'),l=r.querySelector('#lmLabel');
if(p)p.disabled=i<=0;if(x)x.disabled=i<0||i>=days.length-1;if(l&&cur){if(labels[cur])l.textContent=labels[cur];else if(!wk){var d=new Date(cur+'T12:00:00');l.textContent=d.toLocaleDateString('en-US',{weekday:'short',month:'short',day:'numeric'});}}
var inp=r.querySelector('#lmPick');if(inp&&days.length){inp.min=days[0];inp.max=wk?new Date(new Date(days[days.length-1]+'T12:00:00Z').getTime()+6*864e5).toISOString().slice(0,10):days[days.length-1];inp.value=cur;}}
function go(d,push){if(!d)return;if(days.length&&days.indexOf(d)<0){if(wk){var bef=days.filter(function(x){return x<=d;});d=bef[bef.length-1]||days[0];}else{var after=days.filter(function(x){return x>=d;});d=after[0]||days[days.length-1];}}
fetch(root+slug+'/line-moves/days/'+d+'.json',{cache:'no-cache'}).then(function(x){return x.ok?x.json():null;}).then(function(j){if(!j)return;cur=d;box.innerHTML=j.html.split('__RO'+'OT__/').join(root);
if(push)history.replaceState(null,'',location.pathname+(d===r.getAttribute('data-day')?'':'?d='+d));bar();view();cap();top();upnext();});}
r.addEventListener('click',function(e){var t=e.target.closest('[data-lm-view],#lmPrev,#lmNext,#lmToday,#lmCal,[data-lm-more],[data-lm-all10],[data-lm-seg],[data-lm-mk],[data-lm-up]');if(!t)return;
if(t.hasAttribute('data-lm-seg')){fSeg=t.getAttribute('data-lm-seg');top();return;}if(t.hasAttribute('data-lm-mk')){fMk=t.getAttribute('data-lm-mk');top();return;}
if(t.hasAttribute('data-lm-up')){var g=t._g;if(!g)return;var sel=r.querySelector('[data-lm-conf]'),qi=r.querySelector('[data-lm-q]');if(sel)sel.value='';if(qi)qi.value='';
var c=r.querySelector('.lm-games[data-lm-cap]');if(c)c.classList.add('lm-open');var qb=g.closest('details');if(qb)qb.open=true;cap();g.scrollIntoView({behavior:'smooth',block:'start'});g.classList.add('lm-flash');setTimeout(function(){g.classList.remove('lm-flash');},1600);return;}if(t.hasAttribute('data-lm-all10')){var k=r.querySelector('.lm-topsec .lm-cards');if(k)k.classList.add('lm-open');t.hidden=true;return;}
if(t.hasAttribute('data-lm-view')){try{localStorage.setItem(KEY,t.getAttribute('data-lm-view'));}catch(e2){}view();return;}
if(t.hasAttribute('data-lm-more')){var c=r.querySelector('.lm-games[data-lm-cap]');if(c)c.classList.add('lm-open');cap();return;}
var i=days.indexOf(cur);if(t.id==='lmPrev')go(days[i-1],1);else if(t.id==='lmNext')go(days[i+1],1);else if(t.id==='lmToday')go(r.getAttribute('data-day'),1);
else if(t.id==='lmCal'){var inp=r.querySelector('#lmPick');try{inp.showPicker();}catch(e3){inp.focus();}}});
r.addEventListener('input',function(e){if(e.target.matches('[data-lm-q]'))cap();});
r.addEventListener('change',function(e){if(e.target.matches('[data-lm-conf]'))cap();if(e.target.id==='lmPick'&&e.target.value)go(e.target.value,1);});
view();cap();top();upnext();setInterval(upnext,60000);bar();fetch(root+slug+'/line-moves/days.json',{cache:'no-cache'}).then(function(x){return x.ok?x.json():null;}).then(function(j){if(!j)return;days=j.days||[];labels=j.labels||{};
var q=(location.search.match(/[?&]d=(\\d{4}-\\d{2}-\\d{2})/)||[])[1];if(q&&q!==cur)go(q,0);else bar();});})();</script>'''


def faq_block(items):
    body = ''.join(f'<h3>{esc(q)}</h3><p>{esc(a)}</p>' for q, a in items)
    ld = {'@context': 'https://schema.org', '@type': 'FAQPage', 'mainEntity': [
        {'@type': 'Question', 'name': q, 'acceptedAnswer': {'@type': 'Answer', 'text': a}} for q, a in items]}
    return body + '<script type="application/ld+json">' + json.dumps(ld, ensure_ascii=False).replace('</', '<\\/') + '</script>'


def about(name):
    nm = '' if name == 'sports' else name + ' '
    faq = [('What is line movement?', f'A line moves when sportsbooks change a spread, total or price after it opens. This page shows every {nm}line that moved since the open, by segment.'),
           ('What counts as a line move here?', "A full-game spread or total moving 1.5 points or more, a half 1 point, a quarter half a point; in football any move across 3 or 7; hockey and baseball totals half a goal or run. A price counts at 4% or more in win chance with the book's cut taken out (2% on hockey's 1st period totals)."),
           ('What do Won and Lost mean?', "Once a day is over (football: the week), Won means the side the line moved toward won at the closing line; Lost means it lost. The day's record adds them up. It describes the market, not a guarantee."),
           ('Why do betting lines move?', 'Books move a line when money comes in on one side, when news breaks (injuries, starters, weather) or when other books move. A move shows where the market is going, not who will win.')]
    return (f'<details class="how-to-read lm-about"><summary><h2>About {esc(nm)}line moves</h2><i class="htr-caret" aria-hidden="true">&#9662;</i></summary>'
            f'<p>Open is the first line we saved for the game; Now is the best line across the books. Lines update until each game begins.</p>'
            f'{faq_block(faq)}</details>')


def date_bar(wk=False, label=''):
    u = 'week' if wk else 'day'
    cal = ('<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
           '<rect x="3" y="4" width="18" height="18" rx="2"></rect><line x1="16" y1="2" x2="16" y2="6"></line><line x1="8" y1="2" x2="8" y2="6"></line><line x1="3" y1="10" x2="21" y2="10"></line></svg>')
    return ('<div class="date-bar lm-dbar"><button class="date-nav" id="lmPrev" type="button" aria-label="Previous {u}">&lsaquo;</button>'
            f'<div class="date-label-wrap"><span class="date-label" id="lmLabel">{esc(label)}</span><button class="date-cal-btn" id="lmCal" type="button" aria-label="Pick a date">{cal}</button>'
            '<input type="date" id="lmPick" class="lm-pick-in" aria-label="Pick a date" tabindex="-1">'
            f'<button class="date-today-btn" id="lmToday" type="button">{"This Week" if wk else "Today"}</button></div>'
            f'<button class="date-nav" id="lmNext" type="button" aria-label="Next {u}">&rsaquo;</button></div>')


def sport_page(sp, now, root='__ROOT__/'):
    """(title, desc, body) for /{slug}/line-moves/ (the day files are written first)."""
    name = sports.seo_name(sp)
    is_wk = weekly(sp)
    segs_all = [x['key'] for x in sp.get('segments') or [] if x.get('key') != 'game']
    when_w = 'This Week' if is_wk else 'Today'
    segs_t = ', '.join(SEG_NAME.get(s, s) for s in segs_all[:2]) + ' & Game' if segs_all else 'Game'
    title = f'{name} Line Moves {when_w}: {segs_t} Line Movement | Run To Your Bets'
    segs_txt = ', '.join(SEG_NAME.get(s, s).lower() for s in segs_all) or 'the full game'
    desc = (f'Every {name} line move since the open {when_w.lower()}: {segs_txt} and full game spreads, totals and moneylines, '
            f'the top 10 first, past days graded.')
    if len(desc) > 165:
        desc = f'Every {name} line move since the open {when_w.lower()}: spreads, totals and moneylines by segment, the top 10 first, past days graded.'
    if len(desc) < 110:
        desc += ' Free on Run To Your Bets.'
    head = (f'<div class="ix-head"><h1>{esc(name)} Line Moves</h1>'
            f'<p class="ix-sub">Every {esc(name)} line that moved since it opened, the biggest first. Go back a {"week" if is_wk else "day"} to see if the market was right.</p></div>')
    if not sports.in_season(sp):
        return title, desc, f'<div class="ix lm-page" id="lm">{head}<div class="st-card off-msg"><p>{esc(sports.offseason_line(sp, "Line Moves"))}</p></div>{about(name)}</div>'
    dj = _read(os.path.join(ROOT, sp['slug'], DIR, 'days.json')) or {}
    d = open_day(dj.get('days') or [], now, is_wk)
    label = (dj.get('labels') or {}).get(d, '')
    body = (_read(os.path.join(ROOT, sp['slug'], DIR, 'days', f'{d}.json')) or {}).get('html') or '<p class="tm-note">No line moves available at this time.</p>'
    return title, desc, (f'<div class="ix lm-page" id="lm" data-slug="{esc(sp["slug"])}" data-day="{esc(d)}" data-root="{root}"{' data-wk' if is_wk else ''}>{head}{date_bar(is_wk, label)}'
                         f'<div id="lmDay">{body}</div>{about(name)}</div>{JS}')


def index_page(sps, now, root='../'):
    title = 'Line Moves Today: NBA, NHL, College & NFL Line Movement by Segment | Run To Your Bets'
    desc = ("Today's biggest line moves in every sport: 1st quarter, 1st half, 1st period and full game spreads, totals and "
            "moneylines since the open, updated until games begin.")
    out = ('<div class="ix-head"><h1>Line Moves</h1>'
           '<p class="ix-sub">The biggest line moves since the open in every sport. Pick a sport for every game and past days.</p></div>')
    secs = ''
    recs = linecheck.records()
    for sp in sps:
        if not sports.in_season(sp):
            continue
        dj = _read(os.path.join(ROOT, sp['slug'], DIR, 'days.json')) or {}
        d = open_day(dj.get('days') or [], now, weekly(sp))
        doc = _read(os.path.join(ROOT, sp['slug'], 'sport.json' if sp['key'] == 'nhl' else 'data.json'))
        if not doc:
            continue
        top = top_moves(sp['key'], unit_games(sp, doc, d, recs))[:5]
        name = sports.seo_name(sp)
        cards = ''.join(top_card(sp['key'], t, now, root, i + 1).replace('href="#g-', f'href="{root}{sp["slug"]}/line-moves/#g-')
                        for i, t in enumerate(top))
        secs += (f'<section class="fr-sec" id="{esc(sp["slug"])}"><div class="fr-head"><h2>{esc(name)} Line Moves</h2></div>'
                 + (f'<div class="tm-cards lm-cards">{cards}</div>' if cards else '<p class="tm-note">No line moves available at this time.</p>')
                 + f'<div class="fr-links"><a class="fr-more" href="{root}{esc(sp["slug"])}/line-moves/">All {esc(name)} line moves &rarr;</a></div></section>')
    return title, desc, f'<div class="ix lm-page lm-index">{out}{secs}{about("sports")}</div>'


def pages(now=None, *_):
    """[(dir, title, desc, body builder(depth))]: writes every sport's day files, then the pages."""
    now = now or datetime.now(timezone.utc)
    sps = list(sports.LAUNCHED)
    recs = linecheck.records()
    for sp in sps:
        if sports.in_season(sp):
            try:
                write_days(sp, now, recs)
            except Exception as e:   # noqa: BLE001  one sport's days never stop the rest
                print(f'Line Moves days ({sp["key"]}): {e!r}')
    out = []
    t, d, b = index_page(sps, now)
    out.append((DIR, t, d, lambda depth, b=b: b))
    for sp in sps:
        t, d, b = sport_page(sp, now)
        out.append((f'{sp["slug"]}/{DIR}', t, d, lambda depth, b=b: b.replace('__ROOT__/', depth)))
    return out
