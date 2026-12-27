"""
Hot Right Now (Chris, Dec 15): the picks that have been hottest lately, never the season.

An angle is one sport, segment, market and side of our graded picks (NBA 1st Quarter Unders,
College Basketball Game Moneyline, NHL 1st Period Ties). The window starts at yesterday; an angle
qualifies with 5+ graded picks (wins + losses), more wins than losses and up in units. No angle
qualifies: the window widens to the last 3 days, then 5, 7, 14, 30. Ranked by units, then the
win rate, then the bigger sample. No season record, no "full record" link: the card names its
window and ends with "View Picks for Today".

One card a sport (its own Picks page); the Picks index shows up to 3, one per sport, the hottest first.
A card only promotes a sport you can bet today (Chris, Dec 27: "make sure the cards are actionable"): playable().
Units are .tm-u, hidden from guests (config/access.json hide_for_guests.units); guests see the record.
"""
from datetime import datetime, timedelta, timezone
from html import escape as esc

import sports

MIN_PICKS = 5
WINDOWS = [(1, 'Yesterday'), (3, 'Last 3 days'), (5, 'Last 5 days'), (7, 'Last 7 days'), (14, 'Last 14 days'), (30, 'Last 30 days')]
INDEX_CARDS = 3
LINE_WORD = {'nhl': 'Puck Line', 'mlb': 'Run Line', 'ncaabase': 'Run Line'}
FLAME = ('<svg class="hh-flame" viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2.2" '
         'stroke-linecap="round" stroke-linejoin="round"><path d="M12 3c1 4 5 5 5 10a5 5 0 0 1-10 0c0-3 2-4 2-7 2 1 3 2 3 4"/></svg>')


def today_et(now_utc=None):
    import front
    return (now_utc or datetime.now(timezone.utc)).astimezone(front.ET).date()


def playable(keys, now_utc=None, S=None):
    """The sports of `keys` with a game still to start today (ET) that has a line (Chris, Dec 27): no College Football
    card on a day without a bowl, no NFL on a Tuesday. S: {key: front.Sport} already loaded."""
    import front
    now = now_utc or datetime.now(timezone.utc)
    day, stamp = today_et(now).isoformat(), now.strftime('%Y-%m-%dT%H:%M')
    out = set()
    for k in keys:
        sp = sports.BY_KEY.get(k)
        if not sp:
            continue
        sport = (S or {}).get(k) or front.Sport(sp)
        if any((g.get('start') or '')[:16] > stamp and (g.get('odds') or (g.get('fo') or {}).get('game')) for g in sport.games(day)):
            out.add(k)
    return out


def angle(p):
    """(segment, market, side group): sides stay together, totals and BTTS split by side, the 3-way's tie on its own."""
    m, sel = p.get('mkt'), p.get('sel')
    if m in ('total', 'btts'):
        return (p.get('seg'), m, sel)
    if m == 'ml3':
        return (p.get('seg'), m, 'tie' if sel == 'tie' else 'side')
    return (p.get('seg'), m, '')


def seg_word(sp, k):
    if k == 'game':
        return 'Game'
    return next((x['label'] for x in sp['segments'] if x['key'] == k), (k or '').upper())


def angle_name(sp, a):
    seg, m, side = a
    word = {('total', 'hi'): 'Overs', ('total', 'lo'): 'Unders', ('btts', 'hi'): 'BTTS Yes', ('btts', 'lo'): 'BTTS No',
            ('ml3', 'tie'): 'Ties (3-Way)', ('ml3', 'side'): '3-Way Moneyline'}.get((m, side))
    if not word:
        word = {'ats': LINE_WORD.get(sp['key'], 'Spread'), 'ml': 'Moneyline', 'rfi': 'NRFI / YRFI'}.get(m, m)
    return f"{sports.seo_name(sp)} {seg_word(sp, seg)} {word}"


def graded(log):
    ps = (log or {}).get('picks') or {}
    ps = ps.values() if isinstance(ps, dict) else ps
    return [p for p in ps if p.get('status') in ('W', 'L', 'P') and p.get('date') and p.get('sport')]


def tally(picks):
    w = sum(p['status'] == 'W' for p in picks)
    l = sum(p['status'] == 'L' for p in picks)
    t = sum(p['status'] == 'P' for p in picks)
    return {'w': w, 'l': l, 'p': t, 'u': round(sum(float(p.get('units') or 0) for p in picks), 2)}


def ranked(picks, key, day, days):
    """The angles of one sport that qualify in the window, hottest first."""
    start = (day - timedelta(days=days)).isoformat()
    end = (day - timedelta(days=1)).isoformat()
    groups = {}
    for p in picks:
        if p['sport'] == key and start <= p['date'] <= end:
            groups.setdefault(angle(p), []).append(p)
    out = []
    for a, xs in groups.items():
        r = tally(xs)
        if r['w'] + r['l'] >= MIN_PICKS and r['w'] > r['l'] and r['u'] > 0:
            out.append((a, r))
    out.sort(key=lambda x: (-x[1]['u'], -x[1]['w'] / (x[1]['w'] + x[1]['l']), -(x[1]['w'] + x[1]['l']), str(x[0])))
    return out


def best(log, key, now_utc=None):
    """The sport's hottest angle: {angle, name, window, label, w, l, p, u}, or None. Callers check playable() first."""
    sp = sports.BY_KEY.get(key)
    if not sp:
        return None
    picks = graded(log)
    day = today_et(now_utc)
    for i, (days, label) in enumerate(WINDOWS):
        r = ranked(picks, key, day, days)
        if r:
            a, t = r[0]
            return dict(t, sport=key, angle=a, name=angle_name(sp, a), window=i, label=label)
    return None


def card(h, root):
    sp = sports.BY_KEY[h['sport']]
    import icons
    rec = f"{h['w']}-{h['l']}" + (f"-{h['p']}" if h['p'] else '')
    pct = round(100 * h['w'] / (h['w'] + h['l']))
    href = f"{root}{sports.picks_path(sp).lstrip('/')}"
    return (f'<section class="hh" data-hh="{esc(h["sport"])}"><div class="hh-top"><span class="hh-chip">{FLAME}Hot right now</span>'
            f'<span class="hh-when">{esc(h["label"])}</span></div>'
            f'<div class="hh-title">{icons.sport_icon(sp)}<span>{esc(h["name"])}</span></div>'
            f'<div class="hh-nums"><span class="hh-rec nw">{rec}</span><span class="tm-u pos hh-u">+{h["u"]:.1f}u</span>'
            f'<span class="hh-pct">{pct}%</span></div>'
            f'<a class="hh-go" href="{href}">View Picks for Today</a></section>')


def sport_block(log, key, root, now_utc=None):
    h = best(log, key, now_utc) if playable([key], now_utc) else None
    return f'<div class="hh-row">{card(h, root)}</div>' if h else ''


def index_block(log, keys, root, now_utc=None):
    can = playable(keys, now_utc)
    hs = [h for h in (best(log, k, now_utc) for k in keys if k in can) if h]
    hs.sort(key=lambda h: (h['window'], -h['u']))
    hs = hs[:INDEX_CARDS]
    return f'<div class="hh-row hh-row-ix">{"".join(card(h, root) for h in hs)}</div>' if hs else ''
