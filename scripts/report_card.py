"""Report cards (Chris, Dec 27): letter grades from profit per bet at the posted price, for the season recaps
(scripts/recaps.py). College Basketball Early Season first: every conference graded by segment and market in
non-conference games, then the teams that made and lost the most. Blocks: BLOCKS; the prose goes through dress(). Private numbers: none, all from data.json."""
import re
from collections import Counter, defaultdict

SCALE = 'A is a profit of 5% or more per bet, B is any other profit, C loses about what the book charges (up to 5%), D loses up to 12% and F loses more.'
MAX_WIN = 10   # one longshot never makes a grade: a win counts for 10 units at most
MARKETS = [('ats', 'ATS'), ('ml', 'Moneyline')]
SEGS = [('1h', '1st Half', '1H'), ('2h', '2nd Half', '2H'), ('game', 'Game', 'Game')]
TOPS = [('1h', 'ats', '1st Half Spread'), ('2h', 'ats', '2nd Half Spread'), ('game', 'ats', 'Game Spread'), ('game', 'ml', 'Moneyline')]
STEP = 5
MIN_BETS = 8
FLIP = {'W': 'L', 'L': 'W'}


def letter(roi):
    return '-' if roi is None else 'A' if roi >= 5 else 'B' if roi >= 0 else 'C' if roi >= -5 else 'D' if roi >= -12 else 'F'


def average(letters):
    pts = [dict(A=4, B=3, C=2, D=1, F=0)[x] for x in letters if x != '-']
    if not pts:
        return '-'
    p = sum(pts) / len(pts)
    return 'A' if p >= 3.5 else 'B' if p >= 2.5 else 'C' if p >= 1.5 else 'D' if p >= 0.75 else 'F'


def badge(l):
    return f'<span class="rg rg-{l if l != "-" else "n"}">{l}</span>'


def result(xs, seg, mk):
    """{rec, u, roi, n} for one side's bets in one segment and market: ats | ml from the team's side, over | under."""
    import recaps
    f = {'ats': 'ats', 'ml': 'su', 'over': 'tot', 'under': 'tot'}[mk]
    c, u, capped = Counter(), 0.0, 0.0
    for x, side in xs:
        r = recaps._seg(x, seg) or {}
        q = (r.get('u') or {}).get(f)
        if not q or r.get(f) is None:
            continue
        i = (0 if side == 'away' else 1) if mk in ('ats', 'ml') else (0 if mk == 'over' else 1)
        c[r[f] if f == 'tot' or side == 'away' else FLIP.get(r[f], r[f])] += 1
        u += q[i]
        capped += min(q[i], MAX_WIN)
    a, b = {'over': ('O', 'U'), 'under': ('U', 'O')}.get(mk, ('W', 'L'))
    n, t = sum(c.values()), c['P'] + c['T']
    return {'rec': f'{c[a]}-{c[b]}' + (f'-{t}' if t else ''), 'u': u, 'cu': capped, 'roi': 100 * capped / n if n else None, 'n': n}


def games(d):
    """(non-conference games, teams, power conferences, short name) through the card's end date."""
    import json
    import recaps
    import conferences
    doc = json.load(open(recaps._data(d['_slug']), encoding='utf-8'))
    T, P = doc.get('teams') or {}, set((doc.get('conf') or {}).get('power') or [])
    _, season = recaps.numbers(d)
    xs = list({x['id']: x for x in season if not x.get('post') and x['away'] in T and x['home'] in T
               and T[x['away']]['conference'] != T[x['home']]['conference']}.values())
    return xs, T, P, lambda c: conferences.CONF_INFO.get(c, (c.replace(' Conference', ''),))[0]


def conf_rows(d, power):
    """Every conference's letter grades, the spread and the moneyline in each segment (totals are their own section:
    Chris, Dec 27, "why are we giving A's to unders?")."""
    xs, T, P, sh = games(d)
    by = defaultdict(list)
    for x in xs:
        for s in ('away', 'home'):
            by[T[x[s]]['conference']].append((x, s))
    size = Counter(v['conference'] for v in T.values())
    out = []
    for c, g in by.items():
        if (c in P) != power:
            continue
        won = lambda z: Counter('W' if (x['as'] > x['hs']) == (s == 'away') else 'L' for x, s in z)
        vs = won([(x, s) for x, s in g if T[x['home' if s == 'away' else 'away']]['conference'] in P])
        su = won(g)
        r = {'conf': c, 'name': sh(c), 'teams': size[c], 'su': su, 'vs': vs, 'm': {}}
        for k, *_ in SEGS:
            for mk, _n in MARKETS:
                z = r['m'][k, mk] = result(g, k, mk)
                z['g'], z['u'] = letter(z['roi']), z['cu']   # the units shown are the ones graded: no D beside +25u
            r[k] = average([r['m'][k, mk]['g'] for mk, _n in MARKETS])
            r['u' + k] = sum(r['m'][k, mk]['u'] for mk, _n in MARKETS)
        r['all'] = average([r['m'][z]['g'] for z in r['m']])
        r['sort'] = sum('FDCBA'.find(r['m'][z]['g']) for z in r['m'])
        r['roi'] = sum(r['m'][z]['roi'] or 0 for z in r['m'])
        r['u'] = sum(z['u'] for z in r['m'].values())
        out.append(r)
    return sorted(out, key=lambda r: (-r['sort'], -r['roi']))


def _uid(d, k):
    return f'rg{d.get("kind") or "x"}{k}'.replace('-', '')


def pct(w, l):
    return f'{round(100 * w / (w + l))}%' if w + l else ''


def rec_pct(z, tone=False):
    """11-2 (85%); a push or tie stays in the record, not the %. tone: green 53%+, red 47% and under."""
    a, b = [int(v) for v in z['rec'].split('-')[:2]]
    p = 100 * a / (a + b) if a + b else 50
    c = ' rc-g' if tone and round(p) >= 53 else ' rc-r' if tone and round(p) <= 47 else ''
    return f'<span class="nw">{z["rec"]}</span> <span class="rc-pc{c}">({pct(a, b)})</span>'


def conf_mark(c, name, root, slug, size):
    """(logo, name linked to the conference's page)"""
    import os
    import conferences
    import recaps
    cs = conferences.conf_slug(c)
    href = f'{slug}/conferences/{cs}/'
    nm = recaps.esc(name)
    if os.path.isdir(os.path.join(recaps.ROOT, href)):
        nm = f'<a href="{root}{href}">{nm}</a>'
    return conferences.conf_logo(cs, name, size, root), nm


def conf_block(d, root, power):
    """Overall (grades only, no units: Chris, Dec 27, "too much color") | 1st Half | 2nd Half | Game with a % | Units switch
    (Units re-ranks); 5 rows, 5 more at a time."""
    import recaps
    rows = conf_rows(d, power)
    if not rows:
        return ''
    uid = _uid(d, 'p' if power else 'm')

    def who(r):
        logo, nm = conf_mark(r['conf'], r['name'], root, d['_slug'], 22)
        return f'<th scope="row"><span class="rc-who">{logo}{nm}</span></th>'

    def wl(c):
        return f'<span class="nw">{c["W"]}-{c["L"]}</span> <span class="rg-s">({pct(c["W"], c["L"])})</span>'

    def tab(head, body):   # body: [(units, cells)]
        h = ''.join(f'<th scope="col"{" class=rg-uc" if t == "Total units" else ""}>{t}</th>' for t in head)
        b = ''.join(f'<tr data-i="{i}" data-u="{u:.2f}"{" hidden" if i >= STEP else ""}>{r}</tr>' for i, (u, r) in enumerate(body))
        return f'<table class="rc-tab rg-tab"><thead><tr>{h}</tr></thead><tbody>{b}</tbody></table>'
    panes = recaps._pane(uid, 'all', tab(['Conference', 'Won-Lost', 'Vs power', '1st Half', '2nd Half', 'Game', 'Overall'], [
        (r['u'], who(r) + f'<td data-l="Won-Lost">{wl(r["su"])}</td><td data-l="Vs power">{wl(r["vs"])}</td>'
         + ''.join(f'<td data-l="{n}">{badge(r[k])}</td>' for k, n, _s in SEGS)
         + f'<td data-l="Overall">{badge(r["all"])}</td>') for r in rows]), 'all')
    for k, n, _s in SEGS:
        order = sorted(rows, key=lambda r: (-sum('FDCBA'.find(r['m'][k, mk]['g']) for mk, _n in MARKETS), -sum(r['m'][k, mk]['roi'] or 0 for mk, _n in MARKETS)))
        # one grade a segment; the Units view adds the total (Chris, Dec 27: "you only need one grade")
        panes += recaps._pane(uid, k, tab(['Conference'] + [t for _, t in MARKETS] + ['Total units', 'Grade'], [
            (r['u' + k], who(r) + ''.join(f'<td data-l="{t}">{rec_pct(r["m"][k, mk], True)} {recaps._u(r["m"][k, mk]["u"])}</td>' for mk, t in MARKETS)
             + f'<td class="rg-uc" data-l="Total units">{recaps._u(r["u" + k])}</td><td data-l="Grade">{badge(r[k])}</td>') for r in order]), 'all')
    more = ('<div class="rg-btns"><button type="button" class="lm-btn" data-rgmore>5 more</button>'
            '<button type="button" class="lm-btn" data-rgless hidden>5 less</button></div>') if len(rows) > STEP else ''
    pills = recaps._pills(uid, [('all', 'Overall')] + [(k, n) for k, n, _s in SEGS], 'all')
    return (f'<div class="rc-res rc-pu rg-conf" data-n="{STEP}"><div class="rc-tg">{pills}{recaps.pu_toggle(uid)}</div>{panes}{more}'
            f'<p class="rc-note">Non-conference games only. {SCALE} Units ranks them by money won. A win counts for {MAX_WIN} units at most, '
            f'so one longshot can\'t make a grade.</p></div>')


def _by_team(d, power=None):
    xs, T, P, _ = games(d)
    by = defaultdict(list)
    for x in xs:
        for s in ('away', 'home'):
            if power is None or (T[x[s]]['conference'] in P) == power:
                by[x[s]].append((x, s))
    return by


def team_rows(d, power, seg, mk, by=None):
    rs = [(t, result(g, seg, mk)) for t, g in (by or _by_team(d, power)).items()]
    return sorted([z for z in rs if z[1]['n'] >= MIN_BETS], key=lambda z: -z[1]['u'])


def _list(title, xs, mark):
    import recaps
    li = ''.join(f'<li><span class="rg-n">{i}</span>{mark(t)}<span class="rg-r">{rec_pct(z)} {recaps._u(z["u"])}</span></li>' for i, (t, z) in enumerate(xs, 1))
    return f'<div class="rc-box"><h3 class="rc-bh">{title}</h3><ol class="rg-top">{li}</ol></div>'


def top_block(d, root, power):
    """Made the most | Lost the most, 10 each, a pill per spread and the moneyline."""
    import recaps
    S = recaps._sport_obj(d)
    uid = _uid(d, 'tp' if power else 'tm')
    by = _by_team(d, power)
    who = lambda t: recaps._who(S, t, root, 22)
    panes, segs = '', []
    for seg, mk, n in TOPS:
        rs = team_rows(d, power, seg, mk, by)
        if len(rs) >= 10:
            segs.append((seg + mk, n))
            panes += recaps._pane(uid, seg + mk, f'<div class="rg-two">{_list("Made you the most", rs[:10], who)}{_list("Lost you the most", rs[::-1][:10], who)}</div>', '1hats')
    if not panes:
        return ''
    return (f'<div class="rc-res">{recaps._pills(uid, segs, "1hats")}{panes}<p class="rc-note">Non-conference games, {MIN_BETS} or more bets, '
            f'ranked by units: 1 unit a bet at the posted price.</p></div>')


def totals_block(d, root):
    """Run and Shoot (Chris, Dec 27): the best Over and Under teams, every conference, then the conferences."""
    import recaps
    S = recaps._sport_obj(d)
    uid = _uid(d, 'ou')
    xs, T, P, sh = games(d)
    by, cf = _by_team(d), defaultdict(list)
    for t, g in by.items():
        cf[T[t]['conference']] += g
    who = lambda t: recaps._who(S, t, root, 22)

    def cwho(c):
        logo, nm = conf_mark(c, sh(c), root, d['_slug'], 22)
        return f'<span class="rc-who">{logo}{nm}</span>'
    panes = ''
    for k, n, _s in SEGS:
        o, u = team_rows(d, None, k, 'over', by), team_rows(d, None, k, 'under', by)
        co, cu = team_rows(d, None, k, 'over', cf), team_rows(d, None, k, 'under', cf)
        panes += recaps._pane(uid, k, f'<div class="rg-two">{_list("Best Over teams", o[:10], who)}{_list("Best Under teams", u[:10], who)}</div>'
                              f'<div class="rg-two">{_list("Best Over conferences", co[:5], cwho)}{_list("Best Under conferences", cu[:5], cwho)}</div>', '1h')
    return (f'<div class="rc-res">{recaps._pills(uid, [(k, n) for k, n, _s in SEGS], "1h")}{panes}<p class="rc-note">Every Division I team, '
            f'non-conference games, ranked by units.</p></div>')


def roll_rows(d):
    """[(team, all three spreads together, {segment: result})], the most units first."""
    out = []
    for t, g in _by_team(d).items():
        z = {k: result(g, k, 'ats') for k, *_ in SEGS}
        if min(v['n'] for v in z.values()) < MIN_BETS:
            continue
        w = [sum(int(v['rec'].split('-')[i]) for v in z.values()) for i in (0, 1)]
        out.append((t, {'rec': f'{w[0]}-{w[1]}', 'u': sum(v['u'] for v in z.values())}, z))
    return sorted(out, key=lambda r: -r[1]['u'])


def roll_block(d, root, good):
    """Honor Roll / Detention: five teams by spreads only, 1st Half + 2nd Half + Game (no moneyline longshots)."""
    import recaps
    S = recaps._sport_obj(d)
    rs = roll_rows(d)
    rs = rs[:5] if good else rs[::-1][:5]
    li = ''
    for i, (t, a, z) in enumerate(rs, 1):
        segs = ''.join(f'<span><i>{n}</i> <span class="nw">{z[k]["rec"]}</span></span>' for k, n, _s in SEGS)
        li += (f'<li><span class="rg-n">{i}</span>{recaps._who(S, t, root, 32)}<span class="rg-sg">{segs}</span>'
               f'<span class="rg-r">{rec_pct(a)} {recaps._u(a["u"])}</span></li>')
    return (f'<div class="rc-box rg-roll {"rg-good" if good else "rg-bad"}"><ol class="rg-top">{li}</ol></div>'
            f'<p class="rc-note">Spreads only: the 1st Half, 2nd Half and Game added together, non-conference games.</p>') if li else ''


def superlatives(d):
    """[(label, game, the line under the teams, the number, both teams?)] from every Division I game through the end date."""
    import recaps
    _, season = recaps.numbers(d)
    T = recaps._teams(d)
    xs = [x for x in {x['id']: x for x in season}.values() if x['away'] in T and x['home'] in T and not x.get('post')]
    fo = lambda x: (x.get('fo') or {}).get('game') or {}
    out = []

    def best(label, f, text, both=False):
        z = [(f(x), x) for x in xs]
        z = [q for q in z if q[0] is not None]
        if z:
            v, x = max(z, key=lambda q: q[0])
            out.append((label, x, text(v, x), both))
    won = lambda x: 'away' if x['as'] > x['hs'] else 'home'
    best('Biggest upset', lambda x: (fo(x).get('ml') or x.get('fml') or {}).get(won(x)), lambda v, x: f'+{v} on the moneyline')
    best('Biggest blowout', lambda x: abs(x['as'] - x['hs']), lambda v, x: f'Won by {v}')

    def line(x, side):
        return ((fo(x).get('ats') or {}).get(side) or {}).get('line')

    def cov(x):   # the winner's own cover
        s = won(x)
        return None if line(x, s) is None else abs(x['as'] - x['hs']) + line(x, s)
    best('Easiest cover', cov, lambda v, x: f'{line(x, won(x)):+g}, won by {abs(x["as"] - x["hs"])}: beat the spread by {v:g}')
    tot = lambda x: (fo(x).get('total') or {}).get('line')
    best('Easiest Over', lambda x: x['as'] + x['hs'] - tot(x) if tot(x) else None, lambda v, x: f'Total {tot(x):g}, Over by {v:g}', True)
    best('Easiest Under', lambda x: tot(x) - x['as'] - x['hs'] if tot(x) else None, lambda v, x: f'Total {tot(x):g}, Under by {v:g}', True)

    def back(x):
        sc = (recaps._seg(x, '1h') or {}).get('sc')
        return abs(sc[0] - sc[1]) if sc and (sc[0] - sc[1]) * (x['as'] - x['hs']) < 0 else None
    best('Biggest halftime comeback', back, lambda v, x: f'Down {v} at the half')
    return out


def facts_block(d, root):
    import recaps
    esc = recaps.esc
    S = recaps._sport_obj(d)
    li = ''
    for label, x, text, both in superlatives(d):
        w, l = ('away', 'home') if x['as'] > x['hs'] else ('home', 'away')
        sc = {'away': x['as'], 'home': x['hs']}
        day = recaps._day(x)
        when = f'<span class="nw">{day.strftime("%b")} {day.day}</span>'
        if both:
            top = f'<span class="rg-vs">{recaps._who(S, x[w], root, 28)} <i>vs</i> {recaps._who(S, x[l], root, 28)}</span>'
            sub = f'{sc[w] + sc[l]} points (<span class="nw">{sc[w]}-{sc[l]}</span>), {when}'
        else:
            top = recaps._who(S, x[w], root, 28)
            sub = f'beat {esc(S.team(x[l]).get("short") or x[l])} <span class="nw">{sc[w]}-{sc[l]}</span>, {when}'
        li += f'<div class="rc-fact"><span class="rc-lh">{label}</span>{top}<span class="rc-ft2">{sub}</span><span class="rc-ft2"><b>{esc(text)}</b></span></div>'
    return f'<div class="rc-facts rg-facts">{li}</div>' if li else ''


def dress(html, d, root):
    """The card's prose: "### SEC" draws the conference's logo, name and Overall grade; "### Runners-up: TCU and Miami" the teams'
    logos; the first mention of each team in a section links to its page (bold)."""
    import recaps
    esc = recaps.esc
    S, T = recaps._sport_obj(d), recaps._teams(d)
    rows = {r['name']: r for p in (True, False) for r in conf_rows(d, p)}
    short = {esc(v.get('short') or ''): t for t, v in T.items() if v.get('short')}
    # a conference's own name is never a team: Ohio Valley, The American
    skip = {esc(n) for n in rows} | {esc(r['conf'].replace(' Conference', '')) for r in rows.values()} | {'American', 'Northeast', 'Summit League'}

    def head(m):
        t = m.group(1)
        r = rows.get(t.replace('&amp;', '&'))
        if r:
            logo, nm = conf_mark(r['conf'], r['name'], root, d['_slug'], 40)
            return f'<h3 class="rg-h">{logo}<span>{nm}</span>{badge(r["all"])}</h3>'
        if ':' in t:
            lab, rest = t.split(':', 1)
            names = [n for n in re.split(r',\s*|\s+and\s+', rest.strip()) if n]
            return f'<h3 class="rg-h rg-h2"><span>{lab}</span></h3><p class="rc-sub">' + '<span class="rg-pipe">|</span>'.join(
                f'<span class="rc-who">{S.badge(short[n], 28, root)}{S.link(short[n], n, root, cls="")}</span>' if n in short else f'<span>{n}</span>' for n in names) + '</p>'
        return m.group(0)
    html = re.sub(r'<h3>([^<]+)</h3>', head, html.replace('&#x27;', "'").replace('&#39;', "'"))
    words = re.compile(r"(?<![\w&-])(" + '|'.join(re.escape(n) for n in sorted(set(short) | skip, key=len, reverse=True)) + r")(?![\w-])")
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
            if deep or n in skip or n not in short or n in seen:
                return n
            seen.add(n)
            return S.link(short[n], n, root, cls='rg-tl')
        out.append(words.sub(link, tok))
    return ''.join(out)


CARD_JS = ('<script>document.querySelectorAll(".rg-conf").forEach(function(w){var n=+w.getAttribute("data-n"),S=n,m=w.querySelector("[data-rgmore]"),'
           'l=w.querySelector("[data-rgless]");function draw(){var v=w.getAttribute("data-v")==="u",c=0;w.querySelectorAll("tbody").forEach(function(b){'
           'var u=v&&!/-all$/.test(b.closest("[data-rcp]").getAttribute("data-rcp")),r=[].slice.call(b.rows);c=r.length;r.sort(function(x,y){return u?y.getAttribute("data-u")-x.getAttribute("data-u"):x.getAttribute("data-i")-y.getAttribute("data-i")});'
           'r.forEach(function(x,i){x.hidden=i>=n;b.appendChild(x)})});if(m)m.hidden=n>=c;if(l)l.hidden=n<=S}'
           'w.addEventListener("click",function(e){if(e.target.closest("[data-rgmore]"))n+=S;else if(e.target.closest("[data-rgless]"))n=Math.max(S,n-S);'
           'else if(!e.target.closest("[data-rcv]"))return;setTimeout(draw,0)})})</script>')


BLOCKS = {'confgrades_power': lambda d, r: conf_block(d, r, True), 'confgrades_mid': lambda d, r: conf_block(d, r, False),
          'topten_power': lambda d, r: top_block(d, r, True), 'topten_mid': lambda d, r: top_block(d, r, False), 'runshoot': totals_block,
          'superlatives': facts_block, 'honorroll': lambda d, r: roll_block(d, r, True), 'detention': lambda d, r: roll_block(d, r, False)}


def block(name, d, root):
    return BLOCKS[name](d, root)
