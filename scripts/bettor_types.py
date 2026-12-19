"""
What Kind of Bettor Are You? (Chris, Dec 15; canvas "What Kind of Bettor Are You?").

Seven personas at the bottom of every Picks page (the index and each sport). Every graded pick
falls into the personas its evidence and badges point to (a pick can sit in more than one, so the
records overlap and never add up):

  Momentum     Rider or Hot
  Contrarian   Due
  Situational  Spot, Home Cooking, Road Weary, Tired, Fresh
  Matchup      the matchup badges (E2: Fireworks, Lockdown, Mismatch, Stalemate)
  Analytical   Projection or Starter (E8, E9)
  Market       Line Check Agree: the market's line moved the pick's way from the open to the
               last line before the game (linecheck.line_move on the odds file's open / best)
  Season       the Season badge (a "season badge" evidence line, not the lean)

Windows: the latest game day with graded picks (football: the latest 7 days, "of the Week"), the
last 7 days (football: 28), the season. The top persona by units is the Top Bettor of the Day
(Week / Season), the rest underneath, smaller, by units. Units are .tm-u (hidden for guests).
"How this works" (closed, teal: the learning color) holds Chris's story and every persona's intro.
"""
import json
import os
from datetime import date, timedelta
from html import escape as esc

import sports

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MIN_TOP = 3   # a persona needs 3+ decided picks in the window to lead it (Chris, Dec 15: never a 1-0)
SITUATIONAL = ('Spot', 'Home Cooking', 'Road Weary', 'Tired', 'Fresh')

ICON = {   # 24x24 stroke paths
    'momentum': 'M3 17l6-6 4 4 8-8M15 7h6v6',
    'contrarian': 'M4 12a8 8 0 1 1 3 6.2M4 19v-5h5',
    'situational': 'M12 21s-7-6-7-11a7 7 0 0 1 14 0c0 5-7 11-7 11zM12 12.5a2.5 2.5 0 1 0 0-5 2.5 2.5 0 0 0 0 5',
    'matchup': 'M4 4l7 7M20 4l-7 7M4 20l6-6M20 20l-6-6',
    'analytical': 'M4 20V10M10 20V4M16 20v-7M22 20H2',
    'market': 'M3 12h4l3-7 4 14 3-7h4',
    'season': 'M4 5h16v15H4zM4 9h16M8 3v4M16 3v4',
}
STACK = 'M4 7l8-4 8 4-8 4zM4 12l8 4 8-4M4 17l8 4 8-4'
TROPHY = 'M8 21h8M12 17v4M7 4h10v5a5 5 0 0 1-10 0zM7 6H4a3 3 0 0 0 3 4M17 6h3a3 3 0 0 1-3 4'

PERSONAS = [
    ('momentum', 'Momentum', "Rides what's working.", 'Rider · Hot',
     "The Momentum Bettor rides what's working. A team that's covered four straight 1st quarters? Hot over its last 10? "
     "You're on it until it stops. Streaks end, sure, but so do slumps, and catching a run early is where the money is. "
     "Picks with the Rider and Hot badges land here."),
    ('contrarian', 'Contrarian', 'Bets the bounce-back.', 'Due',
     "The Contrarian Bettor goes the other way. When a market runs cold against its season rate, you figure it's due to "
     "snap back. Overs dead all week? Favorites can't cover? That's your window. You'd rather buy low than chase what "
     "everyone already sees. Picks with the Due badge land here."),
    ('situational', 'Situational', 'Bets the spot, not the name.', 'Spot · Home Cooking · Road Weary · Tired · Fresh',
     "The Situational Bettor bets the spot, not the name. Home teams that eat at home, road teams at the end of a long "
     "trip, a tired team against a rested one, a league trend that fits tonight's slate. The schedule tells a story most "
     "bettors skip. Spot, Home Cooking, Road Weary, Tired and Fresh land here."),
    ('matchup', 'Matchup', 'Reads how the teams fit.', 'Fireworks · Lockdown · Mismatch · Stalemate',
     "The Matchup Bettor reads how two teams fit together. Two offenses that light it up? Fireworks. Two defenses that "
     "grind? Lockdown. One team that clearly outclasses the other? Mismatch. Two even teams that cancel out? Stalemate. "
     "It's not who's better, it's how they play each other."),
    ('analytical', 'Analytical', 'Trusts the math.', 'Projection · Starter',
     "The Analytical Bettor trusts the math. What do these teams actually score, and how does that stack up against "
     "tonight's total? Who's in goal, who's on the mound, and how has his team done in his starts? Numbers first, "
     "feelings later. Projection and Starter picks land here."),
    ('market', 'Market', 'Follows the move.', 'Market Up',
     "The Market Bettor follows the move. When the line moves the same way as the pick, the market "
     "agrees with you, and you like that company. You don't fight the move, you ride it. Picks with a "
     "Market Up badge land here."),
    ('season', 'Season', 'Trusts the track record.', 'Season badge',
     "The Season Bettor trusts the track record. Hot streaks come and go, but a team that's covered 65% of its 1st halves "
     "since opening night is telling you who it is. You bet the body of work, not last night. Picks with the Season badge "
     "land here."),
]
BY = {k: (k, n, s, b, t) for k, n, s, b, t in PERSONAS}
STORY = ("Every bettor has a persona. Most of us have a few. Some nights you ride the hot team, some nights you fade it, "
         "and plenty of nights you just like the spot. Nobody bets one way forever, and you don't have to. Whatever works "
         "for you, works for you.")
STACKED = ("A Stacked play fits three or more personas, and the line is moving its way (Market Up). "
           "The heaviest plays on the board, and the first ones on the Picks page.")
CLOSE = ("You'll probably see yourself in two or three of these. That's the point. Check who's cashing lately, see which "
         "persona fits the night, and play it your way. A pick can fit more than one persona, so the records overlap.")


# ---- Market: Line Check at the close -------------------------------------------------------
_ODDS = {}


def _odds(slug, day):
    k = (slug, day)
    if k not in _ODDS:
        try:
            with open(os.path.join(ROOT, slug, 'odds', f'{day}.json'), encoding='utf-8') as f:
                d = json.load(f)
            _ODDS[k] = {(g.get('away'), g.get('home')): g for g in d.get('games') or []}
        except (OSError, ValueError):
            _ODDS[k] = {}
    return _ODDS[k]


def market_agrees(p):
    """True when the pick's market moved its way from the open to the latest line (Line Check Agree)."""
    m, sel = p.get('mkt'), p.get('sel')
    if m not in ('ats', 'ml', 'total') or sel not in ('home', 'away', 'hi', 'lo'):
        return False
    if 'lc' in p:
        return bool(p['lc'])
    sp = sports.BY_KEY.get(p.get('sport'))
    if not sp or not p.get('date'):
        return False
    import linecheck
    d0 = date.fromisoformat(p['date'])
    og = None
    for dd in (d0, d0 + timedelta(days=1), d0 - timedelta(days=1)):
        og = _odds(sp['slug'], dd.isoformat()).get((p.get('away'), p.get('home')))
        if og:
            break
    if not og:
        return False
    seg = p.get('seg')
    o, n = linecheck._merge(og, 'open', seg).get(m), linecheck._merge(og, 'best', seg).get(m)
    if not isinstance(o, dict) or not isinstance(n, dict):
        return False
    x = linecheck.line_move(m, o, n, fixed=sports.FAMILY.get(sp['key']) == 'period')
    d = (x or {}).get('d') or 0
    if d and not linecheck.qualifies(sp['key'], seg, m, x):
        d = 0   # the same bar as the badge (Chris, Dec 19)
    return (d == 1 and sel in ('home', 'hi')) or (d == -1 and sel in ('away', 'lo'))


def personas_of(p):
    tags, ev, lines = p.get('tags') or [], p.get('evidence') or [], p.get('lines') or []
    out = []
    if 'Rider' in tags or 'Hot' in tags:
        out.append('momentum')
    if 'Due' in tags:
        out.append('contrarian')
    if any(t in tags for t in SITUATIONAL):
        out.append('situational')
    if 'E2' in ev:
        out.append('matchup')
    if 'E8' in ev or 'E9' in ev:
        out.append('analytical')
    if market_agrees(p):
        out.append('market')
    if any('season badge' in (l or '') for l in lines):
        out.append('season')
    return out


# ---- records -----------------------------------------------------------------------------
def graded(log, keys=None):
    ps = (log or {}).get('picks') or {}
    ps = ps.values() if isinstance(ps, dict) else ps
    return [p for p in ps if p.get('status') in ('W', 'L', 'P') and p.get('date')
            and (keys is None or p.get('sport') in keys)]


def tally(xs):
    w = sum(p['status'] == 'W' for p in xs)
    l = sum(p['status'] == 'L' for p in xs)
    t = sum(p['status'] == 'P' for p in xs)
    return {'w': w, 'l': l, 'p': t, 'u': round(sum(float(p.get('units') or 0) for p in xs), 2), 'n': len(xs)}


def windows(picks, weekly, today=None):
    """[(key, pill, title word, label, picks)] for the latest run, the recent stretch and the season."""
    if not picks:
        return []
    last = max(p['date'] for p in picks)
    d = date.fromisoformat(last)
    if weekly:
        lo = (d - timedelta(days=6)).isoformat()
        latest = ('day', 'Latest Week', 'Week', f"Week of {(d - timedelta(days=6)).strftime('%b %-d')}", [p for p in picks if p['date'] >= lo])
        lo2 = (d - timedelta(days=27)).isoformat()
        recent = ('recent', 'Last 4 Weeks', 'Month', 'Last 4 weeks', [p for p in picks if p['date'] >= lo2])
    else:
        latest = ('day', 'Yesterday' if today and d == today - timedelta(days=1) else d.strftime('%b %-d'), 'Day', d.strftime('%a, %b %-d'), [p for p in picks if p['date'] == last])
        lo2 = (d - timedelta(days=6)).isoformat()
        recent = ('recent', 'Last 7 Days', 'Week', 'Last 7 days', [p for p in picks if p['date'] >= lo2])
    return [latest, recent, ('season', 'Season', 'Season', 'This season', list(picks))]


def board(picks):
    """[(persona key, tally, its picks)] ranked by win rate (3+ decided picks first), then sample; empty ones last.
    Chris, Dec 15: the section shows percentages only (no records, no units, no red); 60%+ is green."""
    groups = {k: [] for k, *_ in PERSONAS}
    for p in picks:
        for k in p['_bt']:
            groups[k].append(p)
    rows = [(k, tally(xs), xs) for k, xs in groups.items()]

    def key(r):
        t = r[1]
        n = t['w'] + t['l']
        return (n == 0, n < MIN_TOP, -(t['w'] / n if n else 0), -n, -t['u'], r[0])
    return sorted(rows, key=key)


def units_html(u, cls=''):
    tone = 'pos' if u > 0.5 else 'neg' if u < -0.5 else 'mid'
    return f'<span class="tm-u {tone}{(" " + cls) if cls else ""}">{u:+.1f}u</span>'


def rec_txt(t):
    return f"{t['w']}-{t['l']}" + (f"-{t['p']}" if t['p'] else '')


def pct(t):
    n = t['w'] + t['l']
    return f"{round(100 * t['w'] / n)}%" if n else '-'




def tone(v):
    """The % colors (Chris, Dec 15): 58%+ green, 50-57% yellow, 40-49% plain, under 40% red."""
    return 'bt-t-good' if v >= 58 else 'bt-t-mid' if v >= 50 else 'bt-t-low' if v < 40 else ''


def pct_html(t, cls='bt-pct'):
    n = t['w'] + t['l']
    if not n:
        return f'<span class="{cls}">-</span>'
    v = round(100 * t['w'] / n)
    return f'<span class="{cls} {tone(v)}">{v}%</span>'


def stack_icon(cls='pk-pic pk-sic'):
    return (f'<span class="{cls}" aria-hidden="true"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" '
            f'stroke-linecap="round" stroke-linejoin="round"><path d="{STACK}"/></svg></span>')


def icon(k, cls='bt-ic'):
    return (f'<span class="{cls}" aria-hidden="true"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" '
            f'stroke-linecap="round" stroke-linejoin="round"><path d="{ICON[k]}"/></svg></span>')


def carried(xs, mixed):
    """The winning plays that carried the record: the biggest wins first, up to 3."""
    import picks_v2
    wins = sorted([p for p in xs if p['status'] == 'W'], key=lambda p: (-float(p.get('units') or 0), p.get('id', '')))[:3]
    out = []
    for p in wins:
        sp = sports.BY_KEY.get(p['sport'])
        txt = picks_v2.line_words(p.get('pick') or '', p['sport'])
        if mixed and sp:
            txt = f"{sp['label']} · {txt}"
        out.append(f'<span class="bt-chip">{esc(txt)}</span>')
    return ''.join(out)


def today_count(k, leans):
    return sum(1 for p in leans if k in p['_bt'])


def _prep(log, keys, now_utc, weekly):
    picks = graded(log, set(keys))
    for p in picks:
        p['_bt'] = personas_of(p)
    import hot_hand
    return picks, windows(picks, weekly, hot_hand.today_et(now_utc))


def _done(picks):
    for p in picks:
        p.pop('_bt', None)


def is_stacked(bt):
    return len(bt) >= 3 and 'market' in bt


def section(log, keys, leans, root, picks_href, weekly=False, now_utc=None):
    """The bottom of every Picks page (Chris, Dec 15, evening): the definitions with their percentages.
    Stacked first, then the seven personas, each a tile (icon, name, %, short line, Today's plays: filters the
    picks up top), the window pills, the color scale; the story and the full intros in Read more (closed)."""
    picks, wins = _prep(log, keys, now_utc, weekly)
    if not picks:
        return ''
    pills = ''.join(f'<button type="button" class="seg-btn" data-v="{w[0]}" aria-pressed="{"true" if i == 1 else "false"}">{esc(w[1])}</button>'
                    for i, w in enumerate(wins))

    def go(k, txt):
        return (f'<a class="bt-slink" href="{picks_href}" onclick="if(window.rtybPersona){{rtybPersona(\'{k}\');return false}}">{txt}</a>')
    panels = ''
    for i, (wk, _pill, word, label, xs) in enumerate(wins):
        rb = {k: t for k, t, _ in board(xs)}
        stk = tally([p for p in xs if is_stacked(p['_bt'])])
        tiles = (f'<div class="bt-card bt-card-stk"><span class="bt-ic">{stack_icon("")}</span><div class="bt-sbody">'
                 f'<span class="bt-sname">Stacked</span>{pct_html(stk, "bt-sp")}'
                 f'<span class="bt-sshort">Three or more personas, and the move.</span>{go("stacked", "Today\'s Stacked plays →")}</div></div>')
        for k, n, short, badges, _ in PERSONAS:
            tiles += (f'<div class="bt-card">{icon(k)}<div class="bt-sbody"><span class="bt-sname">{esc(n)}</span>{pct_html(rb[k], "bt-sp")}'
                      f'<span class="bt-sshort">{esc(short)}</span>{go(k, "Today\'s plays →")}</div></div>')
        panels += f'<div class="bt-panel" data-bt-w="{wk}"{"" if i == 1 else " hidden"}><div class="bt-rest">{tiles}</div></div>'
    scale = (f'<p class="bt-scale"><span class="bt-lab">How to read the Win Rate %</span><span class="bt-t-good">58%+</span>'
             f'<span class="bt-t-mid">50-57%</span><span>40-49%</span><span class="bt-t-low">under 40%</span>'
             '</p>')   # Chris, Dec 17: just the colors
    intros = (f'<div class="bt-intro bt-intro-stk"><span class="bt-ic">{stack_icon("")}</span><div><h4>Stacked</h4><p>{esc(STACKED)}</p></div></div>'
              + ''.join(f'<div class="bt-intro">{icon(k)}<div><h4>{esc(n)}</h4><p>{esc(t)}</p></div></div>' for k, n, s, b, t in PERSONAS))
    how = (f'<details class="bt-how"><summary><span class="bt-101">RTYB 101</span>Read more</summary>'
           f'<p class="bt-story">{esc(STORY)}</p><div class="bt-intros">{intros}</div><p class="bt-story">{esc(CLOSE)}</p>'
           f'<p class="bt-story"><a class="bt-guide" href="{root}betting-guides/bet-by-persona/">Read the full Bet by Persona guide &rarr;</a></p></details>')
    _done(picks)
    return (f'<section class="bt" id="bettor-types"><h2 class="bt-h">What Kind of Bettor Are You?</h2>'
            f'<p class="bt-sub">Every RTYB Pick comes from data, trends and streaks. Here\'s how each persona has done.</p>'
            f'<div class="seg-toggle bt-pills" role="group" aria-label="Window">{pills}</div>{scale}{panels}{how}</section>{JS}')


def top_card(log, keys, weekly=False, now_utc=None):
    """Top Bettor of the Day (week, football), a Picks Card beside Hot right now (Chris, Dec 15): the persona with
    the best win rate on the latest game day (3+ decided picks, 50%+), the %, its short line, and a button that
    filters today's picks to it. '' when none qualifies."""
    picks, wins = _prep(log, keys, now_utc, weekly)
    if not wins:
        _done(picks)
        return ''
    wk, _pill, word, label, xs = wins[0]
    k, t, _ = board(xs)[0]
    _done(picks)
    n = t['w'] + t['l']
    if n < MIN_TOP or 100 * t['w'] / n < 50:
        return ''
    _, name, short, _b, _ = BY[k]
    return (f'<section class="hh hh-tb"><div class="hh-top"><span class="hh-chip hh-chip-tb"><svg viewBox="0 0 24 24" fill="none" '
            f'stroke="currentColor" stroke-width="2.2" aria-hidden="true"><path d="{TROPHY}"/></svg>Top Bettor of the {esc(word)}</span>'
            f'<span class="hh-when">{esc(label)}</span></div>'
            f'<div class="hh-title">{icon(k, "bt-ic")}<span>The {esc(name)} Bettor</span></div>'
            f'<div class="hh-nums">{pct_html(t, "bt-big")}<span class="hh-pct">{esc(short)}</span></div>'
            f'<a class="hh-go" href="#pk" onclick="if(window.rtybPersona){{rtybPersona(\'{k}\');return false}}">Today\'s {esc(name)} plays</a></section>')


def with_hot(hot_row, tb):
    """Put the Top Bettor card in Hot right now's row (or a row of its own)."""
    if not tb:
        return hot_row
    if hot_row.endswith('</div>'):
        return hot_row[:-6] + tb + '</div>'
    return f'<div class="hh-row">{tb}</div>'


JS = ('<script>(function(){document.querySelectorAll(".bt").forEach(function(s){if(s.dataset.on)return;s.dataset.on=1;'
      'var g=s.querySelector(".bt-pills");if(!g)return;g.addEventListener("click",function(e){var b=e.target.closest("button");if(!b)return;'
      'g.querySelectorAll("button").forEach(function(x){x.setAttribute("aria-pressed",x===b?"true":"false")});'
      's.querySelectorAll(".bt-panel").forEach(function(p){p.hidden=p.dataset.btW!==b.dataset.v})})})})();</script>')


# the info circle next to each persona's heading on the Picks pages (Chris, Dec 15, evening: his words, plain hyphens)
TIPS = {
    'stacked': 'Fits three or more personas with the line moving in your favor. The strongest plays on the board.',
    'momentum': "Ride what's working. Catch hot streaks and recent runs before they cool off. Includes Rider and Hot badges.",
    'contrarian': 'Fade the crowd and buy low. Target cold markets due to snap back to their season averages. Includes Due picks.',
    'situational': 'Bet the spot, not the logo. Targets rest edges, travel fatigue, and schedule trends. Includes Spot, Home Cooking, Road Weary, Tired, and Fresh.',
    'matchup': 'Focuses on styles colliding: explosive offenses, defensive grinds, or clear talent gaps. Includes Fireworks, Lockdown, Mismatch, and Stalemate.',
    'analytical': 'Numbers first, feelings later. Relies on scoring projections, efficiency, and pitching or goalie splits. Includes Projection and Starter picks.',
    'market': 'Follow the move. Rides picks where the line is moving in your favor (Market Up).',
    'season': 'Trust the full body of work over short-term noise. Backs teams with proven, season-long cover rates.',
}


def guide_html():
    """'How to read the Picks' in each Picks page's About block (Chris, Dec 17): every persona with its icon and
    the info circle's text (TIPS), Stacked first. seo_text swaps the PERSONAS_GUIDE line for it."""
    rows = [('stacked', 'Stacked', stack_icon('bt-ic'))] + [(k, n, icon(k)) for k, n, *_ in PERSONAS]
    return ('<div class="bt-howto">' + ''.join(
        f'<div class="bt-h-row">{ic}<div class="bt-h-txt"><b>{esc(n)}</b><p>{esc(TIPS[k])}</p></div></div>' for k, n, ic in rows)
        + '</div>')
