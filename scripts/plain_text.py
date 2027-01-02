"""What a sport's Odds, Matchups, Trends and Streaks pages show today, in plain words (Chris, Jan 1: "make all changes that
gets my site, if I type it in on any sport, any page... it should come up first").

assets/sport.js draws those pages, so Google's first read and the AI tools found "Loading..." (an AI Overview, Jan 1: "Run To
Your Bets does not have publicly indexed live 1st-period NHL odds"). Each page gets one closed box like How to read: today's
games (football: the week's), the page's own segment first, with the prices. Trends and Streaks give only the one card a guest
sees anyway (config/access.json), and say how many there are. Used by build_site (every sport); never takes a page down."""
import json
import os
from datetime import date, datetime, timedelta, timezone

import front
import sports
from front import ET, esc

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WEEK = ('nfl', 'ncaaf')
CAP = 16


def box(box_id, head, lead, rows):
    if not rows:
        return ''
    return (f'<details class="how-to-read odds-txt" id="{box_id}"><summary><h2>{esc(head)}</h2><i class="htr-caret" aria-hidden="true">&#9662;</i></summary>'
            f'<div class="htr-body"><p class="odds-txt-note">{esc(lead)}</p><ul class="odds-txt-l">{"".join(rows)}</ul></div></details>')


def days_of(S, now):
    """The days the page is on: today, else the next day with a line (daily sports); the rest of the Tuesday to Monday week (football)."""
    today = now.astimezone(ET).date()
    if S.key not in WEEK:
        d = front.slate_day({S.key: S}, now)
        return [d] if front.today_lined(S, d) else []
    for start in (today, today + timedelta(days=7 - (today.weekday() - 1) % 7)):   # nothing left this week: the next one
        end = start + timedelta(days=6 - (start.weekday() - 1) % 7)
        got = [d.isoformat() for d in (start + timedelta(days=i) for i in range((end - start).days + 1)) if front.today_lined(S, d.isoformat())]
        if got:
            return got
    return []


def slate(S, now, cap=CAP):
    """([(day, game)] in start order, how many there are): at most `cap`, the ones the most books post."""
    gs = [(d, g) for d in days_of(S, now) for g in front.today_lined(S, d)]

    def books(x):
        d, g = x
        return g.get('nb') or len((S.odds_game(d, g) or {}).get('books') or {})
    pick = sorted(gs, key=lambda x: (-books(x), x[1].get('start') or ''))[:cap]
    return sorted(pick, key=lambda x: (x[1].get('start') or '', x[1]['away'])), len(gs)


def name(S, slug):
    t = S.team(slug) or {}
    return t.get('short') or t.get('name') or (S.doc.get('otherTeams') or {}).get(slug) or S.code(slug)


def when(S, g, today):
    st = front.parse(g.get('start'))
    if not st:
        return ''
    t = st.astimezone(ET)
    return ', ' + (t.strftime('%A ') if t.date().isoformat() != today else '') + t.strftime('%-I:%M %p ET')


def num(p):
    return f'{int(p):+d}' if isinstance(p, (int, float)) else ''


def priced(line, p):
    return line + (f' ({num(p)})' if num(p) else '')


def words(S, g, mk, ml=True):
    """A segment's markets with their best prices: "moneyline FLA -135, NSH +115; total Over 1.5 (-140), Under 1.5 (+120)"."""
    a, h, out = S.code(g['away']), S.code(g['home']), []
    m = mk.get('ats') or {}
    if all((m.get(s) or {}).get('line') is not None for s in ('away', 'home')):
        label = {'nhl': 'puck line', 'mlb': 'run line', 'ncaabase': 'run line'}.get(S.key, 'spread')
        out.append(f"{label} " + ', '.join(priced(f"{c} {front.signed(m[s]['line'])}", m[s].get('price')) for s, c in (('away', a), ('home', h))))
    m = mk.get('ml') or {}
    if ml and num(m.get('away')) and num(m.get('home')):
        out.append(f"moneyline {a} {num(m['away'])}, {h} {num(m['home'])}")
    m = mk.get('total') or {}
    if m.get('line') is not None:
        n = front.line_txt(m['line'])
        out.append(f"total {priced('Over ' + n, m.get('over'))}, {priced('Under ' + n, m.get('under'))}")
    m = mk.get('btts') or {}
    if num(m.get('yes')) and num(m.get('no')):
        out.append(f"both teams to score Yes {num(m['yes'])}, No {num(m['no'])}")
    m = mk.get('rfi') or mk.get('nrfi_yrfi') or {}
    if num(m.get('nrfi')) and num(m.get('yrfi')):
        out.append(f"NRFI {num(m['nrfi'])}, YRFI {num(m['yrfi'])}")
    return '; '.join(out)


def span(S, now):
    """(" Today" | " This Week" | ": Saturday, January 2" once the slate is the next day's, "Friday, January 1" | "this week")."""
    if S.key in WEEK:
        return ' This Week', 'this week'
    ds, today = days_of(S, now), now.astimezone(ET).date()
    d = date.fromisoformat(ds[0]) if ds else today
    day = d.strftime('%A, %B ') + str(d.day)
    return ' Today' if d == today else f': {day}', day


def odds(sp, now=None, seg=None):
    """Every game's prices; seg: a segment Odds page (that segment first, then the game)."""
    now = now or datetime.now(timezone.utc)
    S = front.Sport(sp)
    gs, n = slate(S, now)
    today = now.astimezone(ET).date().isoformat()
    label = dict([('game', 'Full Game'), ('2h', '2nd Half')] + [(x['key'], x['label']) for x in S.segments])
    order = [seg, 'game'] if seg else (['game'] if sp['key'] in sports.GAME_ONLY else ['game'] + [x['key'] for x in S.segments])
    ml = sp['key'] not in sports.COLLEGE_NO_ML
    rows = []
    for d, g in gs:
        parts = [(label.get(k, k), words(S, g, S.market(d, g, k) or {}, ml)) for k in order]
        parts = [f'{a}: {b}.' for a, b in parts if b]
        if parts:
            rows.append(f"<li><b>{esc(name(S, g['away']))} at {esc(name(S, g['home']))}</b>{esc(when(S, g, today))}. {esc(' '.join(parts))}</li>")
    word, day = span(S, now)
    topic = f"{sports.seo_name(sp)} {label[seg] + ' ' if seg else ''}Odds"
    more = f' The {len(rows)} games the most books post; all {n} are on the board above.' if n > len(rows) else ''
    return box('odds-text', f'{topic}{word}', f'Run To Your Bets {topic} for {day}: the best price across the books for each game.{more} Odds are subject to change.', rows)


def matchups(sp, now=None):
    """The slate with each game's first segment line."""
    now = now or datetime.now(timezone.utc)
    S = front.Sport(sp)
    gs, n = slate(S, now)
    today = now.astimezone(ET).date().isoformat()
    first = [(x['key'], x['label']) for x in S.segments][:1]
    rows = []
    for d, g in gs:
        t = next((f'{b}: {w}.' for k, b in first + [('game', 'Full Game')] for w in [words(S, g, S.market(d, g, k) or {}, sp['key'] not in sports.COLLEGE_NO_ML)] if w), '')
        rows.append(f"<li><b>{esc(name(S, g['away']))} at {esc(name(S, g['home']))}</b>{esc(when(S, g, today))}. {esc(t)}</li>")
    word, day = span(S, now)
    nm = sports.seo_name(sp)
    more = f' {len(rows)} of the {n} games; all of them are above.' if n > len(rows) else ''
    return box('matchups-text', f'{nm} Matchups{word}', f'Run To Your Bets {nm} matchups for {day}: the games, start times and best {first[0][1] + " " if first else ""}price.{more}', rows)


def read(sp, f):
    try:
        with open(os.path.join(ROOT, sp['slug'], f), encoding='utf-8') as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return {}


def trends(sp, now=None):
    """Today's open League Trend (the one a guest sees) and how many the page has."""
    now = now or datetime.now(timezone.utc)
    S = front.Sport(sp)
    ids = {str(g['id']): g for d in days_of(S, now) for g in front.today_lined(S, d)}
    cards = next((s['cards'] for s in (read(sp, 'trends.json').get('slates') or {}).values()
                  if any(str(g['id']) in ids for c in s.get('cards') or [] for g in c.get('games') or [])), [])
    c = max((c for c in cards if c.get('title') and c['w'] + c['l'] and any(str(g['id']) in ids for g in c.get('games') or [])),
            key=lambda c: c['w'] / (c['w'] + c['l']), default=None)   # the page opens sorted by %: the first card is the open one
    if not c:
        return ''
    on = [ids[str(g['id'])] for g in c['games'] if str(g['id']) in ids][:6]
    row = (f"<li><b>{esc(c['title'])}</b> ({esc(c['tag'])}): {c['w']}-{c['l']} ({front_pct(c)}%) this season. {esc(c.get('meaning') or '')} "
           f"In this spot: {esc(', '.join(name(S, g['away']) + ' at ' + name(S, g['home']) for g in on))}.</li>")
    word, day = span(S, now)
    nm = sports.seo_name(sp)
    return box('trends-text', f'{nm} Betting Trends{word}', f'Run To Your Bets {nm} trends for {day}: {len(cards)} league trends match a game on the slate. One of them:', [row])


def front_pct(c):
    return int(100 * c['w'] / (c['w'] + c['l']) + 0.5)


STREAK = {('su', 'W'): 'wins', ('su', 'L'): 'losses', ('ats', 'W'): 'covers', ('ats', 'L'): 'games without a cover', ('tot', 'O'): 'Overs', ('tot', 'U'): 'Unders',
          ('tt', 'O'): 'team total Overs', ('tt', 'U'): 'team total Unders', ('btts', 'Y'): 'games with both teams scoring', ('btts', 'N'): 'games without both teams scoring',
          ('rfi', 'Y'): 'YRFI games', ('rfi', 'N'): 'NRFI games'}


def streaks(sp, now=None):
    """The longest open streak (the one a guest sees): on the slate still to start, else of every run whose team hasn't started
    its next game (a game under way may have ended it)."""
    now = now or datetime.now(timezone.utc)
    S, full = front.Sport(sp), read(sp, 'streaks.json')
    lab = dict([('game', 'full game'), ('2h', '2nd half')] + [(x['key'], x['label'].replace('Half', 'half').replace('Quarter', 'quarter').replace('Period', 'period')) for x in S.segments])
    ahead = lambda x: bool(x and front.parse(x.get('start')) and front.parse(x['start']) > now)
    gs = [g for g in (full.get('tonight') or {}).get('games') or [] if ahead(g)]
    nxt = full.get('next') or {}
    runs = [s for g in gs for s in g.get('s') or []] or [s for s in full.get('running') or [] if ahead(nxt.get(s.get('t')))]
    best = max((s for s in runs if (s.get('m'), s.get('kd')) in STREAK and s.get('v') == 'all' and s.get('k') in lab), key=lambda s: s['n'], default=None)
    if not best:
        return ''
    nm, today = sports.seo_name(sp), now.astimezone(ET).date().isoformat()
    g = next((g for g in gs if best['t'] in (g['away'], g['home'])), None) or nxt.get(best['t']) or {}
    foe = g.get('opp') or (g.get('home') if g.get('away') == best['t'] else g.get('away'))
    row = (f"<li><b>{esc(name(S, best['t']))}</b>: {best['n']} straight {esc(lab[best['k']])} {STREAK[(best['m'], best['kd'])]}."
           + (f" Next: {esc(name(S, foe))}{esc(when(S, g, today))}." if foe else '') + '</li>')
    lead = f'{len(runs)} are in play on the slate. One of them:' if gs else 'one of the longest still going:'
    return box('streaks-text', f'{nm} Betting Streaks' + (' This Week' if S.key in WEEK else ''), f'Run To Your Bets {nm} streaks: {lead}', [row])


PAGES = {'odds': odds, 'games': matchups, 'trends': trends, 'streaks': streaks}


def page(sp, section, **kw):
    """The section's box, '' where it has none or nothing is on."""
    if section not in PAGES:
        return ''
    try:
        return PAGES[section](sp, **kw)
    except Exception as e:   # noqa: BLE001  never takes the page down
        print(f'plain text ({sp["key"]} {section}): {e!r}')
        return ''
