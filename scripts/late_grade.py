"""Was it the right side? (Chris, Jan 2: "start grading the bets afterwards... I also lost on that Under in Radford where they just
started fouling"; admin only.) Every live basketball and football play, looked at with 2:00 left in regulation: what the bet still
needed against what teams normally do in the last 2:00 of a game that close (our own saved endings, data_feed/pbp).

  right - 60%+ to win from there     toss - 40% to 60%     wrong - under 40%
So a loss on the right side is a bad beat, and a win on the wrong side was lucky. Needs the night's play-by-play
(fetch_espn_pbp.py); notes say what happened after halftime (second_half_facts.py) and never change the grade; hockey isn't graded. Overtime counts as the finish, like the bet does."""
import json
import math
import os
from collections import defaultdict

import second_half_facts

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REG = {'ncaab': 2}
# before there are MIN endings like it saved: points in the last 2:00 (average, spread) and how far a margin moves
START = {'nba': (9.5, 4.3, 4.0), 'wnba': (8.5, 4.2, 4.0), 'ncaab': (10.6, 4.3, 4.0), 'nfl': (3.0, 4.0, 3.5), 'ncaaf': (3.0, 4.2, 3.5)}
MIN = 15
BANDS = ((3, 'a 3-point game or closer'), (8, 'a 4 to 8 point game'), (14, 'a 9 to 14 point game'), (999, 'a blowout'))


def band(margin):
    return next(i for i, (hi, _) in enumerate(BANDS) if margin <= hi)


def endings(key):
    """{espn id: (away and home at 2:00, final away and home)}"""
    out, d = {}, os.path.join(ROOT, 'data_feed', 'pbp', key)
    for f in sorted(os.listdir(d)) if os.path.isdir(d) else []:
        try:
            games = json.load(open(os.path.join(d, f), encoding='utf-8')).get('games') or {}
        except (OSError, ValueError):
            continue
        for gid, v in games.items():
            if v.get('pre2') and v['pre2'] != [0, 0]:
                last = v['late'][-1][2:4] if v.get('late') else v['pre2']
                ot = any(x[0] > REG.get(key, 4) for x in v.get('late') or [])
                out[gid] = (tuple(v['pre2']), tuple(last), ot)
    return out


def halves(key):
    """{espn id: what happened after halftime} (second_half_facts)"""
    out, d = {}, os.path.join(ROOT, 'data_feed', 'pbp', key)
    for f in sorted(os.listdir(d)) if os.path.isdir(d) else []:
        try:
            out.update({k: v.get('h2') for k, v in (json.load(open(os.path.join(d, f), encoding='utf-8')).get('games') or {}).items() if v.get('h2')})
        except (OSError, ValueError):
            pass
    return out


def norms(key, ends):
    """[(average, spread of the points, spread of the margin)] per band; overtime games left out of what's normal."""
    by = defaultdict(list)
    for (a, h), (fa, fh), ot in ends.values():
        if not ot:
            by[band(abs(a - h))].append((fa + fh - a - h, (fa - fh) - (a - h)))
    out = []
    for i in range(len(BANDS)):
        x = by[i]
        if len(x) < MIN:
            out.append(START[key])
            continue
        mu = sum(p for p, _ in x) / len(x)
        out.append((mu, max(2.5, math.sqrt(sum((p - mu) ** 2 for p, _ in x) / len(x))), max(2.5, math.sqrt(sum(m * m for _, m in x) / len(x)))))
    return out


def above(x, mu, sd):
    return 0.5 * math.erfc((x - mu) / sd / math.sqrt(2))


def grade(pl, r, pre2, nm):
    """{'g', 'p', 't'}: the grade, the chance with 2:00 left, and the words. r: the game's home row (second_half.rows)."""
    a, h = pre2
    i = band(abs(a - h))
    mu, sd, msd = nm[i]
    line = float(pl['line'])
    if pl['market'] == 'side':
        half = r['hm'] - r['m2']                       # the home team's lead at the half
        m = (h - a) - half
        m = m if pl['side'] == 'home' else -m
        ahead = m + line
        p = above(-ahead, 0, msd)
        t = f"With 2:00 left it was {'covering' if ahead > 0 else 'missing'} by {abs(ahead):g}." if ahead else 'With 2:00 left it was right on the number.'
    else:
        pts = a + h - (r['tt'] - r['t2'])              # 2nd-half points so far
        need = line - pts
        over = 1.0 if need <= 0 else above(need, mu, sd)
        p = over if pl['market'] == 'over' else 1 - over
        t = (f'With 2:00 left: {pts} points, already past the number.' if need <= 0 else
             f'With 2:00 left: {pts} points. ' + (f'It needed {math.floor(need) + 1}+ more' if pl['market'] == 'over' else f'It could take {math.ceil(need) - 1} more') +
             f', and about {mu:.0f} is normal in {BANDS[i][1]}. They scored {r["tt"] - a - h}.')
    return {'g': 'right' if p >= 0.6 else 'wrong' if p < 0.4 else 'toss', 'p': round(p, 2), 't': t}


def apply(plays, byk, slugs):
    """Put `late` on every graded play whose ending is saved. byk: {(sport, id): home row}."""
    for key in {p.get('sport') for p in plays} & set(START):
        ends = endings(key)
        if not ends:
            continue
        nm, ids, h2 = norms(key, ends), {}, halves(key)
        try:
            days = json.load(open(os.path.join(ROOT, slugs[key], 'data.json'), encoding='utf-8')).get('games') or {}
        except (OSError, ValueError):
            continue
        for day, gs in days.items():
            for g in gs or []:
                if g.get('state') == 'final' and str(g.get('id')) in ends and g.get('as') is not None:
                    ids[f"{day}|{g['away']}|{g['home']}"] = (str(g['id']), g['as'], g['hs'])
        for p in plays:
            r, g = byk.get((key, p['id'])), ids.get(p['id'])
            if p.get('sport') != key or not p.get('res') or not r or not g or p.get('line') is None:
                continue
            p['late'] = grade(p, dict(r, tt=g[1] + g[2], hm=g[2] - g[1]), ends[g[0]][0], nm)
            two = str(p.get('game') or '').split(' @ ')
            p['late']['n'] = second_half_facts.notes(h2.get(g[0]), p, {'away': two[0], 'home': two[-1]})
