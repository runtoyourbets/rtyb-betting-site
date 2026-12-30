"""Power Ratings (Chris, Dec 29): /power-ratings/, /{sport}/power-ratings/ (Power | Totals), Make Your Own Line
(/betting-tools/make-your-own-line/) and the season chart at the bottom of every team page.

100 is the baseline (the middle of the league); the gap between two teams is the point spread on a neutral court. A team's rating is half
"how good the books think they are" (its closing spreads, recent ones counting more) and half "how good they've really
been" (its final scores against who it played). Tested Dec 29 on three seasons: half and half missed the final margin by
less than either one alone (NBA 11.2 points, NFL 10.1; the closing line 10.8 and 9.6), so this is a tool, not a pick maker.
A total works the same way: an average game, plus the points each team adds or takes off. One home edge per league (a team's
own home edge made the lines no better). Plain Python: the refresh has no numpy.
"""
import hashlib
import html
import json
import os
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone

import front
import sports

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CLIENT = os.path.join(ROOT, 'scripts', 'power_client.js')
NOTES = os.path.join(ROOT, 'content', 'power-notes')   # {slug}.json: {team: [{date, label, text}]}, only what Chris has approved
HUB, MYL = 'power-ratings/', 'betting-tools/make-your-own-line/'
GUIDE = 'betting-guides/power-ratings/'
# books / scores: how fast an old game fades (days to count half); cap: a blowout counts as this many points; warm: days
# before the season chart starts; miss: how far off the final margin, on average (ours, the closing line), tested Dec 29
CFG = {'nba': {'books': 21, 'scores': 40, 'cap': 20, 'warm': 12, 'miss': ('11.2', '10.8'), 'court': 'court', 'n': 30},
       'nfl': {'books': 21, 'scores': 60, 'cap': 20, 'warm': 14, 'miss': ('10.1', '9.6'), 'court': 'field', 'n': 32}}
KEYS = tuple(CFG)
esc = lambda s: html.escape(str(s), quote=True)
_CACHE = {}


def slug(key):
    return sports.BY_KEY[key]['slug']


def has_page(key):
    return key in CFG and os.path.exists(os.path.join(ROOT, slug(key), 'data.json'))


def path(key):
    return f'{slug(key)}/power-ratings/'


# ------------------------------------------------------------------ the math
def day_of(g):
    """A game's day, Eastern."""
    return datetime.fromisoformat(g['start'].replace('Z', '+00:00')).astimezone(front.ET).date()


def row(g):
    """(home spread, total, (away, home) final) of the full game; None where it isn't posted or played."""
    o = (g.get('fo') or {}).get('game') or {}
    r = (g.get('fr') or {}).get('game') or {}
    line = ((o.get('ats') or {}).get('home') or {}).get('line')
    return line, (o.get('total') or {}).get('line'), r.get('sc') if g.get('state') == 'final' else None


def fit(obs, half, day):
    """({team: points better than average}, home edge) from [(away, home, home margin, day, neutral)]."""
    r, edge = defaultdict(float), 0.0
    W = [(a, h, m, 0.5 ** ((day - d).days / half), n) for a, h, m, d, n in obs]
    for _ in range(60):
        n, w, hs, hw = defaultdict(float), defaultdict(float), 0.0, 0.0
        for a, h, m, k, nt in W:
            e = 0.0 if nt else edge
            n[h] += k * (m - e + r[a])
            n[a] += k * (r[h] - m + e)
            w[h] += k
            w[a] += k
            if not nt:
                hs += k * (m - r[h] + r[a])
                hw += k
        for t in w:
            r[t] = 0.5 * r[t] + 0.5 * n[t] / (w[t] + 2)   # + 2: a team with few games stays near average
        edge = hs / hw if hw else 0.0
    mean = sum(r[t] for t in w) / len(w) if W else 0.0
    return {t: r[t] - mean for t in w} if W else {}, edge


def fit_total(obs, half, day):
    """({team: points added to a total}, the average game) from [(away, home, total, day)]."""
    W = [(a, h, t, 0.5 ** ((day - d).days / half)) for a, h, t, d in obs]
    if not W:
        return {}, 0.0
    ks = sum(k for *_, k in W)
    avg, T, w = sum(t * k for _, _, t, k in W) / ks, defaultdict(float), {}
    for _ in range(60):
        n, w = defaultdict(float), defaultdict(float)
        for a, h, t, k in W:
            n[a] += k * (t - avg - T[h])
            n[h] += k * (t - avg - T[a])
            w[a] += k
            w[h] += k
        for x in w:
            T[x] = 0.5 * T[x] + 0.5 * n[x] / (w[x] + 2)
        avg = sum(k * (t - T[a] - T[h]) for a, h, t, k in W) / ks
    mean = sum(T[t] for t in w) / len(w)
    return {t: T[t] - mean for t in w}, avg + 2 * mean


def rate(games, key, day):
    """Every team's ratings from the games before `day`."""
    c = CFG[key]
    lines, scores, lt, st = [], [], [], []
    for g, ln, tl, sc, d in games:
        if d >= day:
            break
        a, h, n = g['away'], g['home'], bool(g.get('neutral'))
        lines.append((a, h, -ln, d, n))
        scores.append((a, h, max(-c['cap'], min(c['cap'], sc[1] - sc[0])), d, n))
        if tl is not None:
            lt.append((a, h, tl, d))
            st.append((a, h, sum(sc), d))
    A, ha = fit(lines, c['books'], day)
    B, hb = fit(scores, c['scores'], day)
    TA, ta = fit_total(lt, c['books'], day)
    TB, tb = fit_total(st, c['scores'], day)
    out = {}
    for t in A:
        p = (A[t] + B.get(t, 0)) / 2
        x = (TA.get(t, 0) + TB.get(t, 0)) / 2
        out[t] = {'power': p, 'books': A[t], 'played': B.get(t, 0), 'total': x, 'tbooks': TA.get(t, 0), 'tplayed': TB.get(t, 0), 'off': (p + x) / 2, 'def': (p - x) / 2}
    return {'teams': out, 'home': (ha + hb) / 2, 'avg': (ta + tb) / 2, 'bavg': ta}


def load(key, now=None):
    """The sport's ratings now, a week ago and week by week. None before enough games."""
    now = now or datetime.now(timezone.utc)
    p = os.path.join(ROOT, slug(key), 'data.json')
    if not has_page(key):
        return None
    stamp = (os.path.getmtime(p), now.astimezone(front.ET).date())
    if _CACHE.get(key, (None,))[0] == stamp:
        return _CACHE[key][1]
    with open(p, encoding='utf-8') as f:
        doc = json.load(f)
    seen, games, ahead = set(), [], []
    for rows in doc['games'].values():
        for g in rows:
            if g['id'] in seen or g['home'] not in doc['teams'] or g['away'] not in doc['teams']:
                continue
            seen.add(g['id'])
            ln, tl, sc = row(g)
            if ln is None:
                continue
            d = day_of(g)
            if sc and d < stamp[1]:   # tonight's finals count tomorrow: the ratings hold still all day, so a game's number never moves under it
                games.append((g, ln, tl, sc, d))
            if d >= stamp[1] - timedelta(days=6):
                ahead.append((g, ln, tl, d))
    games.sort(key=lambda x: x[0]['start'])
    ahead.sort(key=lambda x: x[0]['start'])
    out = None
    if len(games) >= 1.5 * CFG[key]['n']:   # about 3 games a team
        last = games[-1][4]
        end = last + timedelta(days=1)
        now_r, week = rate(games, key, end), rate(games, key, end - timedelta(days=7))
        weeks, d = [], games[0][4] + timedelta(days=CFG[key]['warm'])
        early = rate(games, key, d)['bavg']
        while d < end:
            weeks.append((d, rate(games, key, d)['teams']))
            d += timedelta(days=7)
        if weeks and (end - weeks[-1][0]).days < 3:   # the last full week and today, not two points a day apart
            weeks.pop()
        weeks.append((last, now_r['teams']))
        out = {'now': now_r, 'week': week['teams'], 'weeks': weeks, 'early': early, 'games': games, 'ahead': ahead, 'season': doc.get('seasonLabel') or '',
               'today': stamp[1], 'last': last}
    _CACHE[key] = (stamp, out)
    return out


def pre(doc, key, day):
    """The ratings a game was played on: now's, or that morning's for an earlier day this week (football)."""
    return doc['now'] if day > doc['last'] else rate(doc['games'], key, day)


def parts(R, g):
    """One game by the ratings, in the numbers the pages show, so a page and Make Your Own Line always agree."""
    T, a, h = R['teams'], g['away'], g['home']
    p = {'ra': round(100 + T[a]['power'], 1), 'rh': round(100 + T[h]['power'], 1), 'e': 0.0 if g.get('neutral') else round(R['home'], 1),
         'ta': round(T[a]['total'], 1), 'th': round(T[h]['total'], 1), 'avg': round(R['avg'], 1)}
    m = round(p['rh'] - p['ra'] + p['e'], 1)
    return dict(p, spread=half(m), total=half(round(p['avg'] + p['ta'] + p['th'], 1)))


def half(v):
    """To the nearest half point, a quarter up, the way the tool's script rounds."""
    x = int(abs(v) * 2 + 0.5 + 1e-9) / 2
    return x if v >= 0 else -x


def num(v):
    return f'{v:g}'


def r100(v):
    return f'{100 + v:.1f}'


def sgn(v):
    v = round(v, 1) + 0.0
    return f'{v:+.1f}' if v else '0.0'


def ats(doc, team):
    """[wins, losses, pushes, the spread's average margin, the real one, games]."""
    w = l = p = 0
    exp, got = [], []
    for g, ln, _tl, sc, _d in doc['games']:
        if team not in (g['home'], g['away']):
            continue
        k = 1 if g['home'] == team else -1
        m = sc[1] - sc[0]
        exp.append(-ln * k)
        got.append(m * k)
        x = (m + ln) * k
        w, l, p = w + (x > 0), l + (x < 0), p + (x == 0)
    n = max(1, len(exp))
    return w, l, p, sum(exp) / n, sum(got) / n, len(exp)


def ou(doc, team):
    """[Overs, Unders, pushes, the posted total's average, the real one]."""
    o = u = p = n = 0
    ln = got = 0.0
    for g, _ln, tl, sc, _d in doc['games']:
        if tl is None or team not in (g['home'], g['away']):
            continue
        x = sum(sc)
        o, u, p, n, ln, got = o + (x > tl), u + (x < tl), p + (x == tl), n + 1, ln + tl, got + x
    return o, u, p, ln / max(1, n), got / max(1, n)


def rec(w, l, p=0):
    return f'{round(100 * w / (w + l)) if w + l else 0}% ({w}-{l}{f"-{p}" if p else ""})'


# ------------------------------------------------------------------ pieces
def sport(key):
    import futures_pages
    return futures_pages.sport(key)


def nick(sp, t):
    x = sp.team(t) or {}
    return x.get('nickname') or x.get('short') or sp.code(t)


def cell(sp, t, root):
    return (f'<a class="gm-team pwr-team" href="{sp.team_href(t, root)}" title="{esc(sp.full_name(t))}">{sp.badge(t, 24, root)}'
            f'<span>{esc(nick(sp, t))}</span></a>')


def updated(doc):
    d = doc['last']
    return f'Through games of {d.strftime("%A, %b")} {d.day}. Updated every day.'


def table(kind, heads, rows, n):
    th = ''.join(f'<th scope="col"{c}>{h}</th>' for h, c in heads)
    return (f'<div class="st-card pwr-card"><table class="pwr-tab pwr-{kind}"><thead><tr>{th}</tr></thead><tbody>{rows}</tbody></table></div>'
            f'<button type="button" class="seg-btn pwr-all" data-pwr-all>Show all {n} teams</button>')


def board(key, doc, sp, root):
    T, W = doc['now']['teams'], doc['week']
    rows = ''
    for i, t in enumerate(sorted(T, key=lambda t: -T[t]['power']), 1):
        x = T[t]
        ch = round(x['power'] - W[t]['power'], 1) + 0.0 if t in W else 0.0
        tone = ' pwr-up' if ch >= 0.5 else ' pwr-dn' if ch <= -0.5 else ''
        rows += (f'<tr{" hidden" if i > 15 else ""}><td class="pwr-n">{i}</td><th scope="row">{cell(sp, t, root)}</th><td class="pwr-p">{r100(x["power"])}</td>'
                 f'<td data-l="Offense">{r100(x["off"])}</td><td data-l="Defense">{r100(x["def"])}</td><td data-l="Total">{sgn(x["total"])}</td>'
                 f'<td data-l="This week" class="pwr-w{tone}">{sgn(ch)}</td></tr>')
    return table('sp', [(h, '') for h in ('#', 'Team', 'Power', 'Offense', 'Defense', 'Total', 'This week')], rows, len(T))


def totals_board(key, doc, sp, root):
    """Every team by the points it adds to a total (Chris, Dec 29: "a whole column of all the teams, like what we did with power")."""
    T, E = doc['now']['teams'], doc['weeks'][0][1]
    rows = ''
    for i, t in enumerate(sorted(T, key=lambda t: -T[t]['total']), 1):
        x = T[t]
        o, u, p, _l, _g = ou(doc, t)
        side, a, b = ('Even', o, u) if o == u else ('Over', o, u) if o > u else ('Under', u, o)
        rows += (f'<tr{" hidden" if i > 15 else ""}><td class="pwr-n">{i}</td><th scope="row">{cell(sp, t, root)}</th>'
                 f'<td class="pwr-p {"pwr-ov" if x["total"] > 0 else "pwr-un"}">{sgn(x["total"])}</td>'
                 f'<td class="pwr-x">{sgn(E[t]["tbooks"]) if t in E else "-"}</td><td data-l="Books now">{sgn(x["tbooks"])}</td><td class="pwr-x">{sgn(x["tplayed"])}</td>'
                 f'<td data-l="Over-Under" class="pwr-r"><span class="nw">{side} {rec(a, b, p)}</span></td></tr>')
    sw = ('<div class="seg-toggle pwr-flip" role="group" aria-label="Sort"><button type="button" class="seg-btn" data-pwr-f="add" aria-pressed="true">Most points added</button>'
          '<button type="button" class="seg-btn" data-pwr-f="off" aria-pressed="false">Most points taken off</button></div>')
    return sw + table('to', [('#', ''), ('Team', ''), ('Total', ''), ('Books early', ' class="pwr-x"'), ('Books now', ''), ('Really played', ' class="pwr-x"'), ('Over-Under', '')], rows, len(T))


def slate(key, doc):
    """(heading, today's games with a line, started and final ones too), football this week's; none: the next day with one."""
    G, d0 = doc['ahead'], doc['today']
    if key in ('nfl', 'ncaaf'):
        tue = d0 - timedelta(days=(d0.weekday() - 1) % 7)   # Tuesday to Monday
        wk = lambda s: [x for x in G if s <= x[3] < s + timedelta(days=7)]
        rows = wk(tue)
        if rows:
            return 'This week', rows
        nxt = next((x[3] for x in G if x[3] >= d0), None)
        return ('Next up', wk(nxt - timedelta(days=(nxt.weekday() - 1) % 7))) if nxt else ('', [])
    d1 = next((x[3] for x in G if x[3] >= d0), None)
    if not d1:
        return '', []
    head = 'Tonight' if d1 == d0 else 'Tomorrow' if (d1 - d0).days == 1 else f'{d1.strftime("%A, %b")} {d1.day}'
    return head, [x for x in G if x[3] == d1]


def final(sp, g):
    sc = row(g)[2]
    return f'<small>Final: <span class="nw">{esc(sp.code(g["away"]))} {sc[0]}</span>, <span class="nw">{esc(sp.code(g["home"]))} {sc[1]}</span></small>' if sc else ''


def tool(root, key, g):
    return f'{root}{MYL}#{key}:{g["away"]}:{g["home"]}'


def tonight(key, doc, sp, root, totals=False):
    """The day's games, our number next to the books'. A game stays up all night; a tap opens it in Make Your Own Line."""
    head, rows = slate(key, doc)
    out = ''
    for g, ln, tl, d in rows:
        a, h = g['away'], g['home']
        p = parts(pre(doc, key, d), g)
        if totals:
            if tl is None:
                continue
            name, ours, books = f'<b>{esc(nick(sp, a))} at {esc(nick(sp, h))}</b>', num(p['total']), num(tl)
        else:
            fav = h if ln < 0 or (ln == 0 and p['spread'] >= 0) else a   # the books' favorite, both numbers from its side
            k = -1 if fav == h else 1
            tx = lambda v: 'PK' if v == 0 else f'{v:+g}'
            name = f'<b>{esc(nick(sp, fav))}</b> <i>{"vs" if fav == h else "at"} {esc(nick(sp, a if fav == h else h))}</i>'
            ours, books = tx(p['spread'] * k), tx(ln * -k)
        out += f'<tr><th scope="row"><a href="{tool(root, key, g)}">{name}{final(sp, g)}</a></th><td>{ours}</td><td class="pwr-mut">{books}</td></tr>'
    if not out:
        return ''
    return (f'<section class="st-card pwr-box"><h2>{esc(head)}: {"totals" if totals else "spreads"} by the ratings</h2><table class="pwr-mini pwr-go"><thead><tr><th scope="col">{"Game" if totals else "Favorite"}</th>'
            f'<th scope="col">Ours</th><th scope="col">Books</th></tr></thead><tbody>{out}</tbody></table>'
            f'<p>Tap a game to open it in <a href="{root}{MYL}#{key}">Make Your Own Line</a>.</p></section>')


def read_box(key, doc, sp):
    cw = CFG[key]['court']
    return (f'<section class="st-card pwr-box"><h2>How to read it</h2><p><b>Power</b> is the whole team. Offense and defense are the two halves of it.</p>'
            f'<p><b>Total</b> is how many points a team adds to a game or takes off it. Right now, the average {sports.BY_KEY[key]["label"]} game is {doc["now"]["avg"]:.1f} points.</p>'
            f'<p><b>Home {cw} edge</b> is worth about {doc["now"]["home"]:.1f} points this season, the same for every team.</p></section>')


def totals_box(key, doc, sp):
    """How do totals work? With a real game from the day's list."""
    lab, avg = sports.BY_KEY[key]['label'], round(doc['now']['avg'], 1)
    _h, rows = slate(key, doc)
    ex = ''
    pick = max((x for x in rows if x[2] is not None), key=lambda x: abs(parts(pre(doc, key, x[3]), x[0])['ta']) + abs(parts(pre(doc, key, x[3]), x[0])['th']), default=None)
    if pick:
        g, _ln, tl, d = pick
        p = parts(pre(doc, key, d), g)
        say = lambda t, v, too: f'The {esc(nick(sp, t))} {"add" if v >= 0 else "take off"} {abs(v):.1f}{too}.'
        ex = (f'<p><b>{esc(nick(sp, g["away"]))} at {esc(nick(sp, g["home"]))}:</b> start with {p["avg"]:.1f}. {say(g["away"], p["ta"], "")} '
              f'{say(g["home"], p["th"], " more" if (p["ta"] >= 0) == (p["th"] >= 0) else "")} That makes it {num(p["total"])}. The books {"had" if row(g)[2] else "have"} {num(tl)}.</p>')
    early, nowb = doc['early'], doc['now']['bavg']
    drift = (f'<p>Early in the season, the books&rsquo; totals worked out to about {early:.0f} for an average game. Now it&rsquo;s {nowb:.0f}.</p>' if abs(early - nowb) >= 2 else '')
    return (f'<section class="st-card pwr-box"><h2>How do totals work?</h2><p>Right now, the average {lab} game is {avg:.1f} points. Every team adds points to that or takes them off.</p>{ex}{drift}</section>')


def movers(key, doc, sp, root, totals=False):
    """Where the books had each team early on against now, 5 up and 5 down, and the teams they keep missing on (Chris, Dec 29)."""
    a, b = doc['weeks'][0][1], doc['now']['teams']
    f, show = ('tbooks', sgn) if totals else ('books', r100)
    ch = sorted(((round(b[t][f], 1) - round(a[t][f], 1), t) for t in b if t in a), reverse=True)
    def side(h, xs, up):
        if not xs:
            return ''
        arrow = f'<i class="{"pwr-au" if up else "pwr-ad"}" aria-hidden="true">{"&uarr;" if up else "&darr;"}</i>'
        return (f'<div><h3>{h}</h3><ul class="pwr-mv">' + ''.join(f'<li>{cell(sp, t, root)}<span class="pwr-ft nw">{arrow}{show(a[t][f])} to {show(b[t][f])}</span></li>' for _c, t in xs) + '</ul></div>')
    up, dn = [x for x in ch[:5] if x[0] > 0], [x for x in ch[::-1][:5] if x[0] < 0]
    lists = side('Up', up, True) + side('Down', dn, False)
    R = {t: (ou if totals else ats)(doc, t) for t in b}
    share = lambda t: R[t][0] / max(1, R[t][0] + R[t][1])
    over = lambda t: R[t][4] - R[t][3]
    beat = ''
    for t, hi in ((max((t for t in R if share(t) >= 0.55), key=over, default=None), True), (min((t for t in R if share(t) <= 0.45), key=over, default=None), False)):
        if t is None:
            continue
        w, l, p, e, g = R[t][:5]
        if totals:
            h = f'keep going {"Over" if hi else "Under"}'
            x, y = ('The books&rsquo; totals averaged', f'{e:.1f} points'), ('Their games really averaged', f'{g:.1f} points')
            line = f'The {"Over" if hi else "Under"} is <b class="nw">{rec(w if hi else l, l if hi else w, p)}</b> in their games.'
        else:
            h = f'keep {"beating" if hi else "missing"} the spread'
            x = (f'The spread said they&rsquo;d {"win" if e >= 0 else "lose"} by', f'{abs(e):.1f} points a game')
            y = ('They&rsquo;ve really', 'broken even') if abs(g) < 0.05 else (f'They&rsquo;ve really {"won" if g > 0 else "lost"} by', f'{abs(g):.1f} points a game')
            line = f'They&rsquo;ve covered <b class="nw">{rec(w, l, p)}</b>.'
        beat += (f'<section class="st-card pwr-box"><h2>{esc(nick(sp, t))} {h}</h2><div class="pwr-two"><div><span>{x[0]}</span><b class="pwr-bk">{x[1]}</b></div>'
                 f'<div><span>{y[0]}</span><b class="pwr-pl">{y[1]}</b></div></div><p>{line} <a href="{sp.team_href(t, root)}#power-rating">See their season &rarr;</a></p></section>')
    if not lists and not beat:
        return ''
    title = 'Where the books missed on totals' if totals else 'The books don&rsquo;t always get it right'
    what = 'How many points the books thought each team added or took off, early in the season and now.' if totals else 'Where the books had them early in the season, and where they have them now.'
    return (f'<section class="pwr-sec"><h2 class="pwr-h">{title}</h2><div class="pwr-half"><section class="st-card pwr-box"><h2>Biggest movers</h2><p>{what}</p>'
            f'<div class="pwr-ud">{lists}</div></section>{f"<div class=pwr-beat>{beat}</div>" if beat else ""}</div></section>')


def best(key, doc, sp):
    T = doc['now']['teams']
    by = sorted(T, key=lambda t: -T[t]['power'])
    lab, cw = sports.BY_KEY[key]['label'], CFG[key]['court']
    n, v = (lambda t: esc(nick(sp, t))), (lambda t: r100(T[t]['power']))
    off, dfn = max(T, key=lambda t: T[t]['off']), max(T, key=lambda t: T[t]['def'])
    gap = T[by[0]]['power'] - T[by[-1]]['power']
    return (f'<section class="fu-about"><h2>Who has the best {lab} power rating?</h2>'
            f'<p>The {n(by[0])} are first at {v(by[0])}, then the {n(by[1])} at {v(by[1])} and the {n(by[2])} at {v(by[2])}. The {n(by[-1])} are last at {v(by[-1])}. '
            f'On a neutral {cw}, our ratings would make the {n(by[0])} a {num(half(gap))}-point favorite over the {n(by[-1])}.</p>'
            f'<p>The {n(off)} have the best offense at {r100(T[off]["off"])}. The {n(dfn)} have the best defense at {r100(T[dfn]["def"])}.</p></section>')


def words(key, doc, sp, root):
    lab = sports.BY_KEY[key]['label']
    ours, close = CFG[key]['miss']
    return (f'<section class="fu-about">'
            f'<h2>How we make these ratings</h2><p>Half of a team&rsquo;s rating is how good the books think they are, from the spreads they post. The other half is how good they&rsquo;ve really been, '
            f'from the final scores and who they played. Recent games count more, and a blowout only counts for so much.</p>'
            f'<p>We tested it on past seasons. Our number missed the final margin by {ours} points a game on average, and the closing line missed by {close}. The closing line is still the better number, '
            f'so use the ratings to understand a line and not as a pick by themselves.</p>'
            f'<h2>Power ratings or power rankings?</h2><p>Power rankings put teams in order. Power ratings put a number on every team, so you can take two of them and get a point spread.</p>'
            f'<h2>Keep going</h2><div class="gd-pills"><a class="gd-pill" href="{root}{MYL}">Make Your Own Line</a><a class="gd-pill" href="{root}{GUIDE}">How Power Ratings Work</a>'
            f'<a class="gd-pill" href="{root}{slug(key)}/odds/">{lab} Odds</a><a class="gd-pill" href="{root}{slug(key)}/line-moves/">{lab} Line Moves</a>'
            f'<a class="gd-pill" href="{root}{slug(key)}/teams/">{lab} Teams</a><a class="gd-pill" href="{root}{HUB}">All Power Ratings</a></div></section>')


def qa(key, doc, sp):
    T = doc['now']['teams']
    by = sorted(T, key=lambda t: -T[t]['power'])
    lab, cw = sports.BY_KEY[key]['label'], CFG[key]['court']
    a, b = by[0], by[9]
    d = T[a]['power'] - T[b]['power']
    return [(f'What does a 100 power rating mean?', '100 is the baseline, the middle of the league. A 105 is 5 points better than that, and a 95 is 5 points worse.'),
            ('How do I turn power ratings into a point spread?', f'Subtract one team from the other, then add the home {cw} edge. The {nick(sp, a)} ({r100(T[a]["power"])}) and the {nick(sp, b)} ({r100(T[b]["power"])}) are {d:.1f} points apart on a neutral {cw}. '
             f'The home team gets about {doc["now"]["home"]:.1f} more.'),
            (f'How often are the {lab} power ratings updated?', 'Every day. Last night&rsquo;s games are in by the morning, and the numbers hold still until the next day so you can compare them to the line.'.replace('&rsquo;', "'")),
            ('Should I bet every game where the rating and the line disagree?', 'No. In our tests the closing line was still closer than our number. A big gap is a reason to look closer: check injuries and who is playing first.')]


def sport_page(key, doc, root):
    sp = sport(key)
    lab, cw = sports.BY_KEY[key]['label'], CFG[key]['court']
    import futures_pages
    return (f'<div class="bb-hub tv-page fu-page pwr-page" data-pwr><header class="fu-top"><h1 class="pv-h1 bb-hub-h1">{lab} Power Ratings</h1>'
            f'<p class="ix-sub bb-hub-sub">100 is the baseline. The gap between two teams is the point spread on a neutral {cw}.</p></header>'
            f'<div class="seg-toggle pwr-tabs" role="group" aria-label="View"><button type="button" class="seg-btn" data-pwr-v="spread" aria-pressed="true">Spread</button>'
            f'<button type="button" class="seg-btn" data-pwr-v="totals" aria-pressed="false">Totals</button></div>'
            f'<div data-pwr-p="spread"><div class="pwr-grid"><div class="pwr-main">{board(key, doc, sp, root)}<p class="fu-upd pwr-upd">{esc(updated(doc))}</p></div>'
            f'<div class="pwr-rail">{read_box(key, doc, sp)}{tonight(key, doc, sp, root)}</div></div>{movers(key, doc, sp, root)}{best(key, doc, sp)}</div>'
            f'<div data-pwr-p="totals" hidden><div class="pwr-grid"><div class="pwr-main">{totals_board(key, doc, sp, root)}<p class="fu-upd pwr-upd">{esc(updated(doc))}</p></div>'
            f'<div class="pwr-rail">{totals_box(key, doc, sp)}{tonight(key, doc, sp, root, True)}</div></div>{movers(key, doc, sp, root, True)}</div>'
            f'{words(key, doc, sp, root)}{futures_pages.faq_block(qa(key, doc, sp))}</div>{script_tag(root)}')


def hub_page(docs, root):
    import futures_pages
    import icons
    cards = ''
    for k, doc in docs.items():
        sp, T = sport(k), doc['now']['teams']
        lab = sports.BY_KEY[k]['label']
        rows = ''.join(f'<tr><td class="pwr-n">{i}</td><th scope="row">{cell(sp, t, root)}</th><td class="pwr-p">{r100(T[t]["power"])}</td></tr>'
                       for i, t in enumerate(sorted(T, key=lambda t: -T[t]['power'])[:5], 1))
        cards += (f'<section class="st-card pwr-box"><h2>{icons.sport_icon(k)}<a href="{root}{path(k)}">{lab} Power Ratings</a></h2><table class="pwr-mini pwr-hubt"><tbody>{rows}</tbody></table>'
                  f'<p><a href="{root}{path(k)}">All {len(T)} {lab} teams &rarr;</a></p></section>')
    k0 = next(iter(docs))
    sp, T = sport(k0), docs[k0]['now']['teams']
    by = sorted(T, key=lambda t: -T[t]['power'])
    a, b = by[0], by[len(by) // 2]
    faq = [('What are power ratings in betting?', 'A number for every team that says how good it is right now, in points. Take two teams, subtract, add the home edge, and you have a point spread.'),
           ('Why is 100 the middle?', 'It keeps every number easy to read. Over 100 is better than the middle of the league, and under 100 is worse. It means the same thing in every sport.'),
           ('Are power ratings the same as power rankings?', 'No. Rankings only give you an order. Ratings tell you how far apart two teams are, and that is what a point spread is.'),
           ('Which sports have power ratings?', 'The NBA and NFL right now. College is next.')]
    return (f'<div class="bb-hub tv-page fu-page pwr-page"><header class="fu-top"><h1 class="pv-h1 bb-hub-h1">Power Ratings</h1>'
            f'<p class="ix-sub bb-hub-sub">Every team gets a number. 100 is the baseline, and the gap between two teams is the point spread on a neutral site.</p></header>'
            f'<div class="pwr-half">{cards}</div><section class="fu-about"><h2>How a rating turns into a spread</h2>'
            f'<p>The {esc(nick(sp, a))} are {r100(T[a]["power"])} and the {esc(nick(sp, b))} are {r100(T[b]["power"])}. That makes the {esc(nick(sp, a))} about {T[a]["power"] - T[b]["power"]:.1f} points better on a neutral {CFG[k0]["court"]}. '
            f'Give the home team its edge, and that&rsquo;s your line. Now check it against what the books posted.</p>'
            f'<div class="gd-pills"><a class="gd-pill" href="{root}{MYL}">Make Your Own Line</a><a class="gd-pill" href="{root}{GUIDE}">How Power Ratings Work</a><a class="gd-pill" href="{root}odds/">Odds</a>'
            f'<a class="gd-pill" href="{root}line-moves/">Line Moves</a></div></section>{futures_pages.faq_block(faq)}</div>')


def pages(now=None):
    """[(folder, title, description, build(root), sport key or None)]."""
    docs = {k: d for k in KEYS for d in [load(k, now)] if d}
    if not docs:
        return []
    out = [(HUB, 'Power Ratings Today: NBA & NFL Point Spread Ratings | Run To Your Bets',
            'Power ratings for every NBA and NFL team, updated every day. 100 is the baseline, and the gap between two teams is the point spread on a neutral site.',
            lambda root: hub_page(docs, root), None)]
    for k, doc in docs.items():
        sp, T = sport(k), doc['now']['teams']
        lab = sports.BY_KEY[k]['label']
        by = sorted(T, key=lambda t: -T[t]['power'])
        desc = (f'{lab} power ratings for all {len(T)} teams: the {nick(sp, by[0])} lead at {r100(T[by[0]]["power"])}. Offense, defense, totals and what each rating says about the point spread.')
        out.append((path(k), f'{lab} Power Ratings Today: Point Spread Ratings for All {len(T)} Teams | Run To Your Bets', desc, (lambda root, k=k, doc=doc: sport_page(k, doc, root)), k))
    return out


# ------------------------------------------------------------------ Make Your Own Line
def line_page(root):
    import ride_tools as R
    docs = {k: d for k in KEYS for d in [load(k)] if d}
    if not docs:
        return ''
    data = {}
    for k, doc in docs.items():
        sp, T = sport(k), doc['now']['teams']
        games = []
        for g, ln, tl, d in slate(k, doc)[1]:
            p = parts(pre(doc, k, d), g)
            games.append([g['away'], g['home'], ln, tl, p['ra'], p['rh'], p['e'], p['ta'], p['th'], p['avg']])
        data[k] = {'name': sports.BY_KEY[k]['label'], 'home': round(doc['now']['home'], 1), 'avg': round(doc['now']['avg'], 1), 'court': CFG[k]['court'],
                   'teams': {t: [nick(sp, t), round(100 + x['power'], 1), round(x['total'], 1), sp.badge(t, 40, root)] for t, x in T.items()}, 'games': games}
    faq = [('How do I make my own betting line?', 'Start with a power rating for each team. Subtract one from the other, then give the home team its edge. That is your spread. For the total, start with an average game and add what each team does to it.'),
           ('How much is an injury worth?', 'There is no set number. Move the rating by what you think the player is worth in points, and watch what it does to the line.'),
           ('What do I do when my line is different from the books?', 'Find out why. It could be an injury, a back-to-back or a team the books see differently. In our tests the closing line was still closer than our ratings, so treat a gap as a question.')]
    return (f'<div class="lr hp-sec" data-lr-root="{root}">{R.head("Make Your Own Line", "Pick two teams, move the ratings and see your spread and total next to the books.")}'
            f'<div data-pwr-line>{R.inline("pwr-data", data)}<noscript>This tool needs JavaScript.</noscript></div>'
            f'<section class="lr-sec lr-text"><h2>How it works</h2><p>Both teams start at our power rating, where 100 is the baseline. The gap between them is the spread on a neutral court or field.</p>'
            f'<p>Somebody hurt? Think a team is better than we do? Move the number and the line moves with it. Set the home edge to 0 for a neutral site.</p>'
            f'<div class="gd-pills">' + ''.join(f'<a class="gd-pill" href="{root}{path(k)}">{sports.BY_KEY[k]["label"]} Power Ratings</a>' for k in docs)
            + f'<a class="gd-pill" href="{root}{GUIDE}">How Power Ratings Work</a></div></section>{R.faq(faq)}{R.FOOT}</div>{script_tag(root)}')


def script_tag(root):
    with open(CLIENT, 'rb') as f:
        v = hashlib.sha1(f.read()).hexdigest()[:8]
    return f'<script src="{root}assets/power.js?v={v}" defer></script>'


def write_script():
    import ride_tools as R
    with open(CLIENT, encoding='utf-8') as f:
        R.save(os.path.join(ROOT, 'assets', 'power.js'), f.read())


# ------------------------------------------------------------------ team pages: the season chart
def notes(key, team):
    p = os.path.join(NOTES, slug(key) + '.json')
    if not os.path.exists(p):
        return []
    with open(p, encoding='utf-8') as f:
        return sorted(json.load(f).get(team) or [], key=lambda n: n['date'])


def chart(ds, bk, pl, marks, w, h, phone):
    vals = bk + pl + [100]
    step = 2 if max(vals) - min(vals) <= 9 else 4
    lo, hi = int(min(vals) // step * step), int(-(-max(vals) // step) * step)
    x0, x1, y0, y1 = 36, w - 48, 14, h - 30
    X = lambda d: x0 + (x1 - x0) * (d - ds[0]).days / max(1, (ds[-1] - ds[0]).days)
    Y = lambda v: y1 - (y1 - y0) * (v - lo) / (hi - lo)
    out = f'<svg class="pwr-svg {"pwr-ph" if phone else "pwr-dk"}" viewBox="0 0 {w} {h}" aria-hidden="true">'
    for v in range(lo, hi + 1, step):
        out += f'<line class="pwr-gl{" pwr-av" if v == 100 else ""}" x1="{x0}" x2="{x1}" y1="{Y(v):.1f}" y2="{Y(v):.1f}"></line><text class="pwr-ax" x="{x0 - 8}" y="{Y(v) + 4:.1f}" text-anchor="end">{v}</text>'
    k = max(1, round(len(ds) / (3 if phone else 7)))
    room = (ds[-1] - ds[0]).days * (0.2 if phone else 0.09)
    for i, d in enumerate(ds):
        if i == len(ds) - 1 or (i % k == 0 and (ds[-1] - d).days > room):
            out += f'<text class="pwr-ax" x="{X(d):.1f}" y="{h - 8}" text-anchor="middle">{d.strftime("%b")} {d.day}</text>'
    ends = [Y(bk[-1]), Y(pl[-1])]
    if abs(ends[0] - ends[1]) < 16:   # the two last numbers never sit on each other
        mid, up = sum(ends) / 2, ends[0] <= ends[1]
        ends = [mid - 8, mid + 8] if up else [mid + 8, mid - 8]
    for ys, c, e in ((bk, 'pwr-lb', ends[0]), (pl, 'pwr-lp', ends[1])):
        out += (f'<polyline class="{c}" points="{" ".join(f"{X(d):.1f},{Y(v):.1f}" for d, v in zip(ds, ys))}"></polyline>'
                f'<text class="pwr-end {c}t" x="{x1 + 8}" y="{e + 5:.1f}">{ys[-1]:.1f}</text>')
    for i, d in enumerate(marks, 1):
        near = min(range(len(ds)), key=lambda j: abs((ds[j] - d).days))
        at = max(ds[0], min(ds[-1], d))
        j = max(0, min(len(ds) - 2, sum(1 for z in ds if z <= at) - 1))
        f = (at - ds[j]).days / max(1, (ds[j + 1] - ds[j]).days) if len(ds) > 1 else 0
        v = bk[j] + (bk[j + 1] - bk[j]) * f if len(ds) > 1 else bk[near]
        out += f'<circle class="pwr-dot" cx="{X(at):.1f}" cy="{Y(v):.1f}" r="10"></circle><text class="pwr-dn" x="{X(at):.1f}" y="{Y(v) + 4:.1f}" text-anchor="middle">{i}</text>'
    return out + '</svg>'


def team_block(key, team, root):
    """The season chart, the last section of a team page ('' for a sport or a team without ratings)."""
    doc = load(key) if key in CFG else None
    if not doc or team not in doc['now']['teams'] or len(doc['weeks']) < 3:
        return ''
    wk = [(d, T[team]) for d, T in doc['weeks'] if team in T]
    if len(wk) < 3:
        return ''
    sp = sport(key)
    ds = [d for d, _ in wk]
    bk, pl = [round(100 + x['books'], 1) for _, x in wk], [round(100 + x['played'], 1) for _, x in wk]
    ns = notes(key, team)
    w, l, p, e, g, _n = ats(doc, team)
    x = doc['now']['teams'][team]
    rank = 1 + sum(1 for t in doc['now']['teams'].values() if t['power'] > x['power'])
    nm, lab = esc(nick(sp, team)), sports.BY_KEY[key]['label']
    say = lambda v, a, b: (a if v >= 0 else b) + f' by {abs(v):.1f} a game'
    marks = [date.fromisoformat(n['date']) for n in ns]
    side = ''
    if ns:
        side = ('<div class="pwr-notes"><h3>What happened</h3><ol>' + ''.join(f'<li><b>{esc(n["label"])}</b><span>{esc(n["text"])}</span></li>' for n in ns) + '</ol></div>')
    better = 'better' if pl[-1] > bk[-1] else 'worse'
    gap = abs(pl[-1] - bk[-1])
    read = (f'The {nm} have played about as well as the books think.' if gap < 1 else f'The {nm} have played {gap:.1f} points {better} than the books think.')
    return (f'<section class="mx-sec pwr-season" id="power-rating"><div class="mx-head"><h2>{nm} Power Rating, {esc(doc["season"])} Season</h2></div>'
            f'<p class="pwr-line">Our rating is <b>{r100(x["power"])}</b>, No. {rank} of {len(doc["now"]["teams"])} in the {lab}. That&rsquo;s {abs(x["power"]):.1f} points {"above" if x["power"] >= 0 else "below"} the 100 baseline. {read}</p>'
            f'<div class="pwr-tiles"><div><span>Books, start of season</span><b class="pwr-bk">{bk[0]:.1f}</b></div><div><span>Books, now</span><b class="pwr-bk">{bk[-1]:.1f}</b></div>'
            f'<div><span>How they&rsquo;ve played</span><b class="pwr-pl">{pl[-1]:.1f}</b></div><div><span>Against the spread</span><b class="nw">{rec(w, l, p)}</b></div></div>'
            f'<div class="pwr-seas{" pwr-has" if ns else ""}"><div class="st-card pwr-chart"><div class="pwr-key"><span class="pwr-kb">How good the books think they are</span><span class="pwr-kp">How good they&rsquo;ve really been</span></div>'
            f'<div role="img" aria-label="{nm} rating by week. The books went from {bk[0]:.1f} to {bk[-1]:.1f}. Their play went from {pl[0]:.1f} to {pl[-1]:.1f}.">'
            f'{chart(ds, bk, pl, marks, 760 if ns else 1100, 340, False)}{chart(ds, bk, pl, marks, 340, 260, True)}</div>'
            f'<p>The spread said they&rsquo;d <b class="pwr-bk">{say(e, "win", "lose")}</b>. They&rsquo;ve really <b class="pwr-pl">{say(g, "won", "lost")}</b>.</p></div>{side}</div>'
            f'<p class="pwr-more"><a href="{root}{path(key)}">All {lab} power ratings &rarr;</a></p></section>')
