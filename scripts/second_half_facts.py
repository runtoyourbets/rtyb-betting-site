"""What happened after halftime, for the notes beside a live play's grade (Chris, Jan 2: "these teams just shot 65%... 2 turnovers in
the red zone, turnovers on downs, penalties, touchdown called back, big plays"). facts(sport, ESPN summary, side_of) -> saved as `h2` by
fetch_espn_pbp.py (overtime counts, like the bet does); notes(h2, play, names) -> [[how it cut for the bet, words]], 1 helped, -1 hurt."""
import re

HALF = {'ncaab': 1}   # the last period of the 1st half; quarters elsewhere
OFF = re.compile(r'timeout|warning|end of|end period|kickoff|review', re.I)
NO_TD = re.compile(r'revers|overturn|nullif|no play', re.I)


def _n(x, d=0):
    try:
        return int(float(x))
    except (TypeError, ValueError):
        return d


def _per(p):
    return _n((p.get('period') or {}).get('number'))


def _secs(p):
    m = re.match(r'(?:(\d+):)?(\d+(?:\.\d+)?)$', str((p.get('clock') or {}).get('displayValue') or ''))
    return 60 * int(m.group(1) or 0) + float(m.group(2)) if m else 9999


def facts(sport, data, side_of):
    half = HALF.get(sport, 2)
    if sport in ('nfl', 'ncaaf'):
        return _football(data, side_of, half)
    out = {s: {'fg': [0, 0], 'tp': [0, 0], 'ft': [0, 0], 'to': 0, 'lft': [0, 0]} for s in ('away', 'home')}
    seen = False
    for p in data.get('plays') or []:
        side = side_of.get(str((p.get('team') or {}).get('id') or ''))
        if _per(p) <= half or side not in out:
            continue
        kind, text, t = ((p.get('type') or {}).get('text') or '').lower(), (p.get('text') or '').lower(), out[side]
        made = 1 if p.get('scoringPlay') else 0
        if 'turnover' in kind:
            t['to'] += 1
        if not p.get('shootingPlay'):
            continue
        seen = True
        if 'free' in kind and 'throw' in kind:
            keys = ['ft'] + (['lft'] if _per(p) == 2 * half and _secs(p) <= 120 else [])
        else:
            keys = ['fg'] + (['tp'] if 'three point' in text or p.get('pointsAttempted') == 3 or p.get('scoreValue') == 3 else [])
        for k in keys:
            t[k][0] += made
            t[k][1] += 1
    return out if seen else {}


def _football(data, side_of, half):
    """{'ev': [[what, side, number]]}: give (turnover), empty (a trip inside the 20 with no points), downs, miss (field goal), off (touchdown
    called back), ret (a touchdown by the defense or on a return), big (a touchdown of 50+ yards)."""
    ev, last, seen = [], (0, 0), False
    for d in (data.get('drives') or {}).get('previous') or []:
        team = str((d.get('team') or {}).get('id') or '')
        side, plays = side_of.get(team), d.get('plays') or []
        res, late = str(d.get('result') or '').upper(), False
        for p in plays:
            score = (_n(p.get('awayScore'), last[0]), _n(p.get('homeScore'), last[1]))
            kind, text = ((p.get('type') or {}).get('text') or ''), p.get('text') or ''
            if _per(p) > half:
                late = seen = True
                if p.get('scoringPlay'):
                    who = 'away' if score[0] > last[0] else 'home' if score[1] > last[1] else None
                    if who and max(score[0] - last[0], score[1] - last[1]) >= 6:
                        if re.search(r'return|blocked|recovery', kind, re.I):
                            ev.append(['ret', who, 0])
                        elif _n(p.get('statYardage')) >= 50:
                            ev.append(['big', who, _n(p.get('statYardage'))])
                elif side and re.search('touchdown', text, re.I) and NO_TD.search(text):
                    ev.append(['off', side, 0])
            last = score
        if not late or not side:
            continue
        spots = [_n((p.get('start') or {}).get('yardsToEndzone'), 99) for p in plays if _per(p) > half and not OFF.search((p.get('type') or {}).get('text') or '')
                 and str(((p.get('start') or {}).get('team') or {}).get('id') or '') == team]
        near = min([y for y in spots if y > 0] or [99])
        what = 'give' if re.search('INT|FUMBLE', res) else 'downs' if 'DOWNS' in res else 'miss' if re.search('MISSED|BLOCKED FG', res) else None
        if what:
            ev.append([what, side, near if near <= 20 else 0])
    return {'ev': ev} if seen else {}


def _list(xs):
    return xs[0] if len(xs) < 2 else ' and '.join(xs)


def notes(h2, pl, names):
    """Each note says how it cut for this bet: points going up or down for a total, which team it helped for a side."""
    if not h2:
        return []
    mk, mine, out = pl.get('market'), pl.get('side'), []

    def add(text, pts=0, team=None):
        """pts: +1 more points than usual, -1 fewer; team: the side it helped."""
        z = (pts if mk == 'over' else -pts) if mk in ('over', 'under') else 0 if not team else 1 if team == mine else -1
        if z:
            out.append([z, text])
    other = {'away': 'home', 'home': 'away'}
    if 'ev' in h2:
        for s in ('away', 'home'):
            ev, nm, opp = [e for e in h2['ev'] if e[1] == s], names[s], other[s]
            by = lambda k: [e for e in ev if e[0] == k]   # noqa: E731
            red = [e for e in ev if e[0] in ('give', 'downs', 'miss') and e[2]]
            if red:
                how = {'give': 'a turnover', 'downs': 'a stop on downs', 'miss': 'a missed field goal'}
                add(f"{nm} got inside the 20 {'once' if len(red) == 1 else f'{len(red)} times'} and came away with nothing ({_list(list(dict.fromkeys(how[e[0]] for e in red)))})", -1, opp)
            if len(by('give')) >= 2 or (mk == 'side' and [e for e in by('give') if not e[2]]):
                n = len(by('give'))
                add(f"{nm} turned it over {'once' if n == 1 else f'{n} times'}", 0, opp)
            far = [e for e in by('downs') if not e[2]]
            if len(far) >= 2:
                add(f'{nm} got stopped on downs {len(far)} times', -1, opp)
            if by('off'):
                add(f"{nm} had {'a touchdown' if len(by('off')) == 1 else str(len(by('off'))) + ' touchdowns'} called back", -1, opp)
            if by('ret'):
                add(f'{nm} scored on a return or a turnover', 1, s)
            for e in by('big')[:2]:
                add(f'{nm} scored from {e[2]} yards out', 1, s)
        return out
    late = [h2[s]['lft'] for s in ('away', 'home')]
    tries = sum(x[1] for x in late)
    if tries >= 8:
        add(f'late fouling: {tries} free throws in the last 2:00, {sum(x[0] for x in late)} made', 1)
    a, h = h2['away'], h2['home']
    fm, fa = a['fg'][0] + h['fg'][0], a['fg'][1] + h['fg'][1]
    if fa >= 40 and mk != 'side':
        pc = round(100 * fm / fa)
        hi, lo = (53, 41) if pl.get('sport') in ('nba', 'wnba') else (51, 38)
        if pc >= hi or pc <= lo:
            add(f'the teams shot {pc}% ({fm} of {fa})', 1 if pc >= hi else -1)
    for s in ('away', 'home'):
        t, nm, opp = h2[s], names[s], other[s]
        (m, n), (tm, tn) = t['fg'], t['tp']
        if n >= 20 and (m / n >= 0.58 or m / n <= 0.33):
            hot = m / n >= 0.58
            add(f'{nm} shot {round(100 * m / n)}% ({m} of {n})', 1 if hot else -1, s if hot else opp)
        if tn >= 8 and (tm / tn >= 0.5 or tm / tn <= 0.17):
            hot = tm / tn >= 0.5
            add(f'{nm} made {tm} of {tn} threes', 1 if hot else -1, s if hot else opp)
        if t['to'] >= 10:
            add(f"{nm} had {t['to']} turnovers", 0, opp)
        if t['ft'][1] >= 10 and t['ft'][0] / t['ft'][1] <= 0.55:
            add(f"{nm} missed {t['ft'][1] - t['ft'][0]} of {t['ft'][1]} free throws", -1, opp)
    return out
