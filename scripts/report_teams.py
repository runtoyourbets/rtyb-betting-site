"""Midseason report cards by team (Chris, Dec 27-28: "comparing the first 21 games to the second 21 games... different scores for
each market, and then an overall grade... improved the most, fell the most"). NHL first; NBA next (CFG). The letters are
report_card's: profit per bet at the posted price. Totals never make a grade: they have their own section."""
import re
from collections import Counter, defaultdict

import report_card as RC

# per sport: how many games the first stretch is, where the card stops (half the season: Chris, Dec 29, "from game 22 to game..."), and the graded markets (segment, market, pill / column name)
CFG = {'nhl': {'first': 21, 'half': 42, 'm': [('1p', 'ml', '1st Period'), ('game', 'ml', 'Moneyline'), ('game', 'ats', 'Puck Line')],
               'tot': [('1p', '1st Period'), ('game', 'Game')]}}
STEP = 10
MIN_STARTS = 12


def _cfg(d):
    import recaps
    return CFG[(recaps._sp(d) or {}).get('key')]


def games(d):
    """{team: [(game, side)] in order} for the regular season through the card's end date."""
    import recaps
    T = recaps._teams(d)
    _, season = recaps.numbers(d)
    by = defaultdict(list)
    for x in sorted({x['id']: x for x in season if not x.get('post')}.values(), key=lambda x: x['start']):
        for s in ('away', 'home'):
            if x[s] in T:
                by[x[s]].append((x, s))
    half = _cfg(d)['half']
    return {t: g[:half] for t, g in by.items()}


def spans(d):
    """The two stretches' names, everywhere on the card (Chris, Jan 1: "first quarter... second quarter" reads better than
    "games 1-21"); span_note says which games they are."""
    return 'First quarter', 'Second quarter'


def span_note(d):
    c = _cfg(d)
    return f"First quarter of the season: games 1-{c['first']}. Second quarter: games {c['first'] + 1}-{c['half']}."


def short_note(d):
    """While some teams haven't reached the half: how many games they've played."""
    n = [len(g) for g in games(d).values()]
    half = _cfg(d)['half']
    if not n or min(n) >= half:
        return ''
    lo, hi = min(n), max(n)
    return f" Teams have played {lo if lo == hi else f'{lo} to {hi}'} games so far, so the second quarter isn't finished for everyone."


def wlo(g):
    """Won-Lost-OT, the standings' way."""
    c = Counter('W' if (x['as'] > x['hs']) == (s == 'away') else 'O' if x.get('ot') else 'L' for x, s in g)
    return f"{c['W']}-{c['L']}-{c['O']}"


def part(d, g):
    """One stretch: each market's result and letter, the overall letter, units and profit per bet."""
    m = {}
    for k, mk, _n in _cfg(d)['m']:
        z = m[k, mk] = RC.result(g, k, mk)
        z['g'], z['u'] = RC.letter(z['roi']), z['cu']
    n = sum(z['n'] for z in m.values())
    u = sum(z['u'] for z in m.values())
    return {'m': m, 'all': RC.average([z['g'] for z in m.values()]), 'u': u, 'roi': 100 * u / n if n else 0}


def rows(d):
    first = _cfg(d)['first']
    out = [{'t': t, 'wlo': wlo(g), 's': part(d, g), 'a': part(d, g[:first]), 'b': part(d, g[first:])} for t, g in games(d).items()]
    return sorted(out, key=lambda r: (-sum('FDCBA'.find(z['g']) for z in r['s']['m'].values()), -r['s']['u']))


def grades_block(d, root):
    """Overall | a pill per market. Overall: a letter per market, the first stretch, since and the season. A market: its record in
    the first stretch, since and the season, and the letter; a % | Units switch (Units re-ranks). 10 rows, then 10 more."""
    import recaps
    rs, c, S = rows(d), _cfg(d), recaps._sport_obj(d)
    if not rs:
        return ''
    uid, (f, f2) = f'rt{d.get("kind") or "x"}', spans(d)
    who = lambda t: f'<th scope="row">{recaps._who(S, t, root, 22)}</th>'

    def tab(head, body):
        h = ''.join(f'<th scope="col">{t}</th>' for t in head)
        b = ''.join(f'<tr data-i="{i}" data-u="{u:.2f}"{" hidden" if i >= STEP else ""}>{r}</tr>' for i, (u, r) in enumerate(body))
        return f'<table class="rc-tab rg-tab"><thead><tr>{h}</tr></thead><tbody>{b}</tbody></table>'
    ms = [((k, mk), n) for k, mk, n in c['m']]
    panes = recaps._pane(uid, 'all', tab(['Team'] + [n for _, n in ms] + [f, f2, 'Overall'], [
        (r['s']['u'], who(r['t']).replace('</th>', f' <span class="rg-s nw">{r["wlo"]}</span></th>') + ''.join(f'<td data-l="{n}">{RC.badge(r["s"]["m"][z]["g"])}</td>' for z, n in ms)
         + f'<td data-l="{f}">{RC.badge(r["a"]["all"])}</td><td data-l="{f2}">{RC.badge(r["b"]["all"])}</td>'
         + f'<td data-l="Overall">{RC.badge(r["s"]["all"])}</td>') for r in rs]), 'all')
    cell = lambda z, lab: f'<td data-l="{lab}">{RC.rec_pct(z, True)} {recaps._u(z["u"])}</td>'
    for z, n in ms:
        order = sorted(rs, key=lambda r: -(r['s']['m'][z]['roi'] or 0))
        panes += recaps._pane(uid, ''.join(z), tab(['Team', f, f2, 'Season', 'Grade'], [
            (r['s']['m'][z]['u'], who(r['t']) + cell(r['a']['m'][z], f) + cell(r['b']['m'][z], f2) + cell(r['s']['m'][z], 'Season')
             + f'<td data-l="Grade">{RC.badge(r["s"]["m"][z]["g"])}</td>') for r in order]), 'all')
    pills = recaps._pills(uid, [('all', 'Overall')] + [(''.join(z), n) for z, n in ms], 'all')
    return (f'<div class="rc-res rc-pu rg-conf" data-n="{STEP}"><div class="rc-tg">{pills}{recaps.pu_toggle(uid)}</div>{panes}'
            f'<div class="rg-btns"><button type="button" class="lm-btn" data-rgmore>{STEP} more</button>'
            f'<button type="button" class="lm-btn" data-rgless hidden>{STEP} less</button></div>'
            f'<p class="rc-note">{RC.SCALE} A tied 1st period is a push and gets your money back. Totals don\'t count toward a grade. {span_note(d)}{short_note(d)}</p></div>')


def movers(d):
    """(most improved, fell the most): the change in profit per bet since the first stretch, five each."""
    rs = sorted(rows(d), key=lambda r: r['a']['roi'] - r['b']['roi'])
    return rs[:5], rs[::-1][:5]


def movers_block(d, root):
    import recaps
    S, up_down = recaps._sport_obj(d), movers(d)

    def box(title, xs):
        li = ''.join(f'<li><span class="rg-n">{i}</span>{recaps._who(S, r["t"], root, 22)}<span class="rg-r">{RC.badge(r["a"]["all"])} {recaps._u(r["a"]["u"])} '
                     f'&rarr; {RC.badge(r["b"]["all"])} {recaps._u(r["b"]["u"])}</span></li>' for i, r in enumerate(xs, 1))
        return f'<div class="rc-box"><h3 class="rc-bh">{title}</h3><ol class="rg-top">{li}</ol></div>'
    return (f'<div class="rg-two rg-mv">{box("Most improved", up_down[0])}{box("Fell the most", up_down[1])}</div>'
            f'<p class="rc-note">First quarter of the season, then the second, ranked by the change in profit per bet.</p>')


def totals_block(d, root):
    """Four cards, all on the page (Chris, Dec 29: "break that into 4 cards"): the best Over and Under teams of each segment."""
    import recaps
    S, by = recaps._sport_obj(d), games(d)
    who = lambda t: recaps._who(S, t, root, 22)
    cards = ''
    for k, n in _cfg(d)['tot']:
        for mk in ('over', 'under'):
            q = sorted(((t, RC.result(g, k, mk)) for t, g in by.items()), key=lambda z: -z[1]['u'])[:5]
            cards += RC._list(f'{n} {mk.title()}', q, who)
    return f'<div class="rg-two">{cards}</div><p class="rc-note">Ranked by units: 1 unit a bet at the posted price.</p>'


def goalie_rows(d):
    """{goalie id: {name, team, ml, under, over1p: [w, l, units]}}, by who started."""
    import recaps
    _, season = recaps.numbers(d)
    P = {}
    for x in sorted({x['id']: x for x in season if not x.get('post')}.values(), key=lambda x: x['start']):
        g, p1 = recaps._seg(x, 'game') or {}, recaps._seg(x, '1p') or {}
        for i, (side, key) in enumerate((('away', 'ag'), ('home', 'hg'))):
            who = x.get(key) or {}
            if not who.get('name'):
                continue
            p = P.setdefault(who.get('id') or who['name'], {'ml': [0, 0, 0.0], 'under': [0, 0, 0.0], 'over1p': [0, 0, 0.0]})
            p['name'], p['team'] = who['name'], x[side]
            u, u1 = g.get('u') or {}, p1.get('u') or {}
            if g.get('su') in ('W', 'L') and u.get('su'):
                won = (g['su'] == 'W') == (side == 'away')
                p['ml'][0 if won else 1] += 1
                p['ml'][2] += u['su'][i]
            if g.get('tot') in ('O', 'U') and u.get('tot'):
                p['under'][0 if g['tot'] == 'U' else 1] += 1
                p['under'][2] += u['tot'][1]
            if p1.get('tot') in ('O', 'U') and u1.get('tot'):
                p['over1p'][0 if p1['tot'] == 'O' else 1] += 1
                p['over1p'][2] += u1['tot'][0]
    return {k: p for k, p in P.items() if sum(p['ml'][:2]) >= MIN_STARTS}


def goalies_block(d, root):
    import recaps
    P, S = goalie_rows(d), recaps._sport_obj(d)
    if len(P) < 8:
        return ''
    cards = ''
    for lab, mk, f in (('Best moneyline goalie', 'ml', max), ('Worst moneyline goalie', 'ml', min), ('Best Under goalie', 'under', max),
                       ('Best 1st Period Over goalie', 'over1p', max)):
        p = f(P.values(), key=lambda z: z[mk][2])
        w, l, u = p[mk]
        cards += (f'<div class="rc-lc"><div class="rc-lh">{lab}</div><div class="rc-lb"><span class="rc-pn">{recaps.esc(p["name"])}</span>'
                  f'{recaps._who(S, p["team"], root, 22)}</div><div class="rc-lr"><span class="nw">{w}-{l}</span> ({RC.pct(w, l)}) {recaps._u(u)}</div></div>')
    return f'<div class="rc-lgrid rc-ln4">{cards}</div><p class="rc-note">{MIN_STARTS} or more starts. The record is his team\'s in the games he started.</p>'


def roll_block(d, root, good):
    """Honor Roll / Detention: the graded markets added together, the most and the fewest units; a column per market (Chris, Dec 29)."""
    import recaps
    S, ms = recaps._sport_obj(d), _cfg(d)['m']
    rs = sorted(rows(d), key=lambda r: -r['s']['u'])
    head = ''.join(f'<th scope="col">{n}</th>' for n in ['Team'] + [n for _k, _mk, n in ms] + ['Grade'])
    tr = ''
    for r in (rs if good else rs[::-1])[:5]:
        tr += (f'<tr><th scope="row">{recaps._who(S, r["t"], root, 28)}</th>'
               + ''.join(f'<td data-l="{n}">{RC.rec_pct(r["s"]["m"][k, mk], True)}</td>' for k, mk, n in ms)
               + f'<td data-l="Grade">{RC.badge(r["s"]["all"])}</td><td class="cf-units-pill" data-l="Units">{recaps._u(r["s"]["u"])}</td></tr>')
    return (f'<table class="rc-tab rg-tab rg-rolls {"rg-good" if good else "rg-bad"}"><thead><tr>{head}<th scope="col" class="cf-units-pill">Units</th></tr></thead>'
            f'<tbody>{tr}</tbody></table><p class="rc-note">Units: the three bets added together. A tied 1st period stays in the record, not the percentage.</p>')


def superlatives(d):
    """[(label, game, the big line, team shown (None: no team in the big line), the small line)], hockey's. The number leads
    (Chris, Dec 29: "Canucks, +375"; "7 goals in 20 minutes, I would put that first")."""
    import recaps
    _, season = recaps.numbers(d)
    S = recaps._sport_obj(d)
    xs = list({x['id']: x for x in season if not x.get('post')}.values())
    won = lambda x: 'away' if x['as'] > x['hs'] else 'home'
    fo = lambda x: (x.get('fo') or {}).get('game') or {}
    p1 = lambda x: (x['als'][0], x['hls'][0]) if x.get('als') and x.get('hls') else None
    ml = lambda x: (fo(x).get('ml') or x.get('fml') or {}).get(won(x))
    sg = lambda v: '' if v is None else f'{v:+g}'
    short = lambda t: S.team(t).get('short') or t
    lose = lambda x: x['home' if won(x) == 'away' else 'away']

    def beat(x, full=False):
        a, b = max(x['as'], x['hs']), min(x['as'], x['hs'])
        return f"{short(x[won(x)]) + ' ' if full else ''}beat the {short(lose(x))} {a}-{b}"
    total = lambda x: (lambda t: f' (the total was {t:g})' if t else '')((fo(x).get('total') or {}).get('line'))
    out = []

    def best(label, f, big, team, small):
        z = [q for q in ((f(x), x) for x in xs) if q[0] is not None]
        if z:
            v, x = max(z, key=lambda q: q[0])
            out.append((label, x, big(v, x), x[won(x)] if team else None, small(v, x)))
    best('Biggest upset', ml, lambda v, x: sg(v), True, lambda v, x: beat(x))
    best('Biggest blowout', lambda x: abs(x['as'] - x['hs']) + (x['as'] + x['hs']) / 100, lambda v, x: sg(ml(x)), True,
         lambda v, x: beat(x))
    best('Biggest comeback', lambda x: abs(p1(x)[0] - p1(x)[1]) if p1(x) and (p1(x)[0] - p1(x)[1]) * (x['as'] - x['hs']) < 0 else None,
         lambda v, x: sg(ml(x)), True, lambda v, x: f'Down {v} after the 1st period, {beat(x)}')
    best('Most goals', lambda x: x['as'] + x['hs'], lambda v, x: f'{v} goals', False, lambda v, x: beat(x, True) + total(x))
    best('Wildest 1st period', lambda x: sum(p1(x)) if p1(x) else None, lambda v, x: f'{v} goals in 20 minutes', False,
         lambda v, x: f'{short(x[won(x)])} led {max(p1(x))}-{min(p1(x))}, {beat(x)}' if (p1(x)[0] > p1(x)[1]) == (x['as'] > x['hs']) else beat(x, True))
    line = lambda x: ((fo(x).get('ats') or {}).get(won(x)) or {}).get('line')
    best('Easiest puck line cover', lambda x: abs(x['as'] - x['hs']) + line(x) if line(x) else None, lambda v, x: sg(line(x)), True,
         lambda v, x: f'{beat(x)}, covered by {v:g}')
    return out


def facts_block(d, root):
    import recaps
    S, li = recaps._sport_obj(d), ''
    for label, x, big, team, small in superlatives(d):
        day = recaps._day(x)
        who = recaps._who(S, team, root, 28) if team else ''
        txt = re.sub(r'(?<!\d)(\d+-\d+)(?!\d)', r'<span class="nw">\1</span>', recaps.esc(small[0].upper() + small[1:]))
        li += (f'<div class="rc-fact"><span class="rc-lh">{label}</span><span class="rg-big">{who}<b>{recaps.esc(big)}</b></span>'
               f'<span class="rc-ft2">{txt}, <span class="nw">{day.strftime("%b")} {day.day}</span></span></div>')
    return f'<div class="rc-facts rg-facts">{li}</div>' if li else ''


# [[bounce]] (Chris, Dec 29: "this is who we expect to bounce back"): how much of a team's distance from the price carried over from games
# 1-42 to the rest of the season, 2024-25 and 2025-26 (63 team seasons; both to score: 32, 2025-26 only). 0 = all of it goes away.
CARRY = {('1p', 'ml'): 0.13, ('1p', 'over'): 0.12, ('1p', 'btts'): 0.14, ('game', 'ml'): 0.33, ('game', 'ats'): 0.18, ('game', 'over'): 0.02,
         ('game', 'tt'): 0.11}
BET = {('1p', 'ml'): '1st Period moneyline', ('1p', 'over'): '1st Period Over 1.5', ('1p', 'btts'): '1st Period both teams score',
       ('game', 'ml'): 'Moneyline', ('game', 'ats'): 'Puck line', ('game', 'over'): 'Game Over', ('game', 'tt'): 'Team total Over'}

# the teams on each card (sport, season): bad or great in one market through both of the first two quarters. Kept here, not in the
# recap's file: a save in admin keeps only the fields it knows.
BOUNCE = {('nhl', 2026): {
    'up': [('SJ', '1p', 'ml'), ('VAN', 'game', 'tt'), ('NSH', 'game', 'over'),
           ('PIT', 'game', 'tt'), ('NYR', '1p', 'btts'), ('EDM', '1p', 'btts'),
           ('DET', 'game', 'ml'), ('TOR', 'game', 'ml')],
    'down': [('SEA', '1p', 'over'), ('BOS', '1p', 'over'), ('ANH', '1p', 'over'),
           ('MTL', '1p', 'ml'), ('CAR', 'game', 'ml'), ('EDM', 'game', 'ml')]}}


def _chance(p):
    return 100 / (p + 100) if p > 0 else -p / (-p + 100)


def rate(g, k, mk):
    """{won, n, pct, exp (the no-vig chance), be (the win rate the average price needs)} for one team's bets in one market."""
    import recaps
    w = n = 0
    exp, need = [], []
    for x, side in g:
        i, opp = (0, 'home') if side == 'away' else (1, 'away')
        f, j, name = {'ml': ('su', i, 'ml'), 'ats': ('ats', i, 'ats'), 'over': ('tot', 0, 'total'), 'btts': ('btts', 0, 'btts'), 'tt': ('tt', 2 * i, 'tt')}[mk]
        q = ((recaps._seg(x, k) or {}).get('u') or {}).get(f)
        o = (((x.get('fo') if k == 'game' else x.get('odds')) or {}).get(k) or {}).get(name) or {}
        if mk == 'ml':
            a, b = o.get(side), o.get(opp)
        elif mk == 'ats':
            a, b = (o.get(side) or {}).get('price'), (o.get(opp) or {}).get('price')
        elif mk == 'tt':
            a, b = (o.get(side) or {}).get('over'), (o.get(side) or {}).get('under')
        else:
            a, b = (o.get('yes'), o.get('no')) if mk == 'btts' else (o.get('over'), o.get('under'))
        if not q or a is None or b is None:
            continue
        need.append(_chance(a))
        if q[j]:   # a push has no winner
            n, w = n + 1, w + (q[j] > 0)
            exp.append(_chance(a) / (_chance(a) + _chance(b)))
    return {'w': w, 'n': n, 'pct': 100 * w / n if n else None, 'exp': 100 * sum(exp) / n if n else None, 'be': 100 * sum(need) / len(need) if need else None}


def bounce_rows(d, way):
    """The card's BOUNCE list with each one's first stretch, since, expected and needed %."""
    import recaps
    by, first, out = games(d), _cfg(d)['first'], []
    for t, k, mk in BOUNCE.get(((recaps._sp(d) or {}).get('key'), d.get('season')), {}).get(way, []):
        a, b, z = rate(by[t][:first], k, mk), rate(by[t][first:], k, mk), rate(by[t], k, mk)
        out.append({'t': t, 'bet': BET[k, mk], 'a': a['pct'], 'b': b['pct'], 'ra': f"{a['w']}-{a['n'] - a['w']}", 'rb': f"{b['w']}-{b['n'] - b['w']}", 'exp': z['exp'] + CARRY[k, mk] * (z['pct'] - z['exp']), 'be': z['be']})
    return out


def bounce_block(d, root, way):
    import recaps
    S = recaps._sport_obj(d)
    s1, s2 = spans(d)
    p = lambda v: '-' if v is None else f'{v:.0f}%'
    tone = lambda r: ' rc-g' if round(r['exp']) > round(r['be']) else ' rc-r' if round(r['exp']) < round(r['be']) else ''
    rec = lambda v, w: f'{p(v)} <span class="rg-rec">({w})</span>'   # the record beside the % (Chris, Dec 29)
    tr = ''.join(f'<tr><th scope="row">{recaps._who(S, r["t"], root, 22)}<span class="rg-bet">{r["bet"]}</span></th><td>{rec(r["a"], r["ra"])}</td><td>{rec(r["b"], r["rb"])}</td>'
                 f'<td><span class="rc-pc{tone(r)}">{p(r["exp"])}</span></td><td>{p(r["be"])}</td></tr>' for r in bounce_rows(d, way))
    return (f'<table class="rc-tab rg-bn"><thead><tr><th scope="col">{"Due to bounce back" if way == "up" else "Due to cool off"}</th>'
            f'<th scope="col">{s1}</th><th scope="col">{s2}</th><th scope="col">Expect</th><th scope="col">Breaks even</th></tr></thead><tbody>{tr}</tbody></table>'
            '<p class="rc-note">Expect: our estimate for the rest of the season, green when it beats the break-even, red when it falls short. Breaks even: how often the bet has to win at its average price so far.</p>')


def dress(html, d, root):
    """"### Oilers" draws the team's logo, name and overall grade; the first mention of each team in a section links to its page."""
    import re
    import recaps
    S, T = recaps._sport_obj(d), recaps._teams(d)
    grade = {r['t']: r['s']['all'] for r in rows(d)}
    short = {recaps.esc(v['short']): t for t, v in T.items() if v.get('short')}

    def head(m):
        t = short.get(m.group(1))
        return (f'<h3 class="rg-h">{S.badge(t, 40, root)}<span>{S.link(t, m.group(1), root, cls="")}</span>{RC.badge(grade.get(t, "-"))}</h3>'
                if t else m.group(0))
    html = re.sub(r'<h3>([^<]+)</h3>', head, html)
    words = re.compile(r"(?<![\w&-])(" + '|'.join(re.escape(n) for n in sorted(short, key=len, reverse=True)) + r")(?![\w-])")
    out, seen, deep = [], set(), 0
    for tok in re.split(r'(<[^>]+>)', html):
        if tok.startswith('<'):
            if re.match(r'<h2', tok):
                seen = set()
            if re.match(r'<(a|h2|h3)\b', tok):
                deep += 1
            elif re.match(r'</(a|h2|h3)>', tok):
                deep -= 1
            out.append(tok)
            continue

        def link(m):
            n = m.group(1)
            if deep or n in seen:
                return n
            seen.add(n)
            return S.link(short[n], n, root, cls='rg-tl')
        out.append(words.sub(link, tok))
    return ''.join(out)


BLOCKS = {'bounceup': lambda d, r: bounce_block(d, r, 'up'), 'bouncedown': lambda d, r: bounce_block(d, r, 'down'),
          'teamgrades': grades_block, 'movers': movers_block, 'teamtotals': totals_block, 'goalies': goalies_block, 'teamfacts': facts_block,
          'teamhonor': lambda d, r: roll_block(d, r, True), 'teamdetention': lambda d, r: roll_block(d, r, False)}


def block(name, d, root):
    return BLOCKS[name](d, root)
