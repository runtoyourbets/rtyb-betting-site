"""
Line Moves (Chris, Dec 19): /line-moves/ and /{sport}/line-moves/, built every refresh from each sport's
{slug}/linecheck.json (scripts/linecheck.py: every game's open, the line now and the move).

A sport's page: segment and market pills, then
  - Biggest line moves: each game's biggest move still to come, biggest first (points x2 for spreads and
    totals, no-vig % / 2 for moneylines and price-only moves, as Top Line Moves ranks them)
  - Line moves on our picks: today's free picks whose market moved, Market Up (toward the pick) or Market
    Down (away); the Premium picks only as a count
  - Every game: open -> now for each segment's spread, total and moneyline (id g-{game id}: the badge's
    "See all line moves" lands here)
  - About (closed): how a move is counted, FAQ (FAQPage).
The index: each sport's 5 biggest, then a link to its page. Plain HTML (AI search and Google read it
without running scripts); a few lines of script only for the pills.
"""
import html
import json
import os
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

import sports

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ET = ZoneInfo('America/New_York')
SEG = {'1q': '1Q', '2q': '2Q', '1h': '1H', '2h': '2H', '1p': '1P', '1i': '1st Inn', 'f5': 'F5', 'f3': 'F3', 'game': 'Game'}
SEG_NAME = {'1q': '1st Quarter', '1h': '1st Half', '2h': '2nd Half', '1p': '1st Period', '1i': '1st Inning', 'f5': 'First 5',
            'f3': 'First 3', 'game': 'Game'}
SEG_ORDER = ['1p', '1i', 'f3', 'f5', '1q', '1h', '2q', '2h', 'game']
NEED_BOOKS = {'ncaab': 2, 'ncaaf': 2, 'ncaabase': 2}
MKS = ('ats', 'total', 'ml')
DIR = 'line-moves/'


def esc(s):
    return html.escape(str(s if s is not None else ''), quote=True)


def mk_word(key, m):
    if m == 'ats':
        return 'Puck Line' if key == 'nhl' else 'Run Line' if key in ('mlb', 'ncaabase') else 'Spread'
    return {'ml': 'Moneyline', 'total': 'Total'}.get(m, m)


def mk_short(key, m):
    if m == 'ats':
        return 'PL' if key == 'nhl' else 'RL' if key in ('mlb', 'ncaabase') else 'ATS'
    return {'ml': 'ML', 'total': 'O/U'}.get(m, m)


def num(x):
    r = round(x * 10) / 10
    if r == 0:
        return 'PK'
    s = f'{r:+g}'
    return s


def price(p):
    return (f'+{round(p)}' if p > 0 else str(round(p))) if isinstance(p, (int, float)) else ''


def load(sp):
    try:
        with open(os.path.join(ROOT, sp['slug'], 'linecheck.json'), encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def logo(L, slug, code, size, root):
    info = (L.get('logos') or {}).get(slug) or ['', '']
    kind, st = info[0], f' style="width:{size}px;height:{size}px"'
    if kind == 'svg':
        b = f'{root}assets/logos/{slug}_'
        return f'<span class="tlogo"{st}><img class="tl-light" src="{b}light.svg" alt="" loading="lazy"><img class="tl-dark" src="{b}dark.svg" alt="" loading="lazy"></span>'
    if kind in ('d', 'l'):
        p = f'{root}assets/logos/{L["sport"]}/{slug}'
        if kind == 'd':
            return f'<span class="tlogo"{st}><img class="tl-light" src="{p}.png" alt="" loading="lazy"><img class="tl-dark" src="{p}-dark.png" alt="" loading="lazy"></span>'
        return f'<span class="tlogo"{st}><img src="{p}.png" alt="" loading="lazy"></span>'
    hexc = (info[1] or '5B6674').replace('#', '')
    r, g, b = int(hexc[0:2], 16), int(hexc[2:4], 16), int(hexc[4:6], 16)
    fg = '#111' if 0.299 * r + 0.587 * g + 0.114 * b > 150 else '#FFF'
    return f'<span class="team-badge" style="width:{size}px;height:{size}px;background:#{hexc};color:{fg}">{esc(code)}</span>'


def nick(L, slug, code):
    return (L.get('names') or {}).get(slug) or code


def when(st, now):
    if not st:
        return ''
    try:
        d = datetime.fromisoformat(st.replace('Z', '+00:00')).astimezone(ET)
    except ValueError:
        return ''
    day = '' if d.date() == now.astimezone(ET).date() else d.strftime('%a ')
    return f"{day}{d.strftime('%-I:%M %p')} ET"


def started(g, now):
    try:
        return bool(g.get('st')) and datetime.fromisoformat(g['st'].replace('Z', '+00:00')) <= now
    except ValueError:
        return False


def size_of(x):
    return x['pts'] * 2 if x.get('kind') == 'line' else (x.get('pct') or 0) / 2


def games_of(L, sp, now):
    """[(id, g)]: the day's games (football: the week's), start order. Today while one is still to start, else the next
    day with games; college games need 2+ books."""
    today = now.astimezone(ET).date().isoformat()
    need = NEED_BOOKS.get(L.get('sport'))
    gs = [(i, g) for i, g in (L.get('games') or {}).items()
          if (g.get('day') or '') >= today and not (need and g.get('nb') is not None and g['nb'] < need)]
    if sp.get('schedule') != 'week' and gs:
        to_come = sorted({g.get('day') for _, g in gs if not started(g, now)})
        day = today if any(g.get('day') == today and not started(g, now) for _, g in gs) else (to_come[0] if to_come else today)
        gs = [(i, g) for i, g in gs if g.get('day') == day]
    return sorted(gs, key=lambda t: (t[1].get('st') or '', t[1].get('a') or ''))


def side_text(L, g, m, x, root):
    """(who html, from, to, say, tone) for one move, as Top Line Moves draws it."""
    up = x['d'] > 0
    if m == 'total':
        who = (f'<span class="tm-logos">{logo(L, g["as"], g["a"], 22, root)}{logo(L, g["hs"], g["h"], 22, root)}</span>'
               f'<span class="tm-who">{esc(g["a"])} / {esc(g["h"])}</span>')
        fr = str(x['o'][0]) if x.get('kind') == 'line' else f"{x['o'][0]} {price(x['o'][1 if up else 2])}"
        to = str(x['n'][0]) if x.get('kind') == 'line' else f"{x['n'][0]} {price(x['n'][1 if up else 2])}"
        return who, fr, to, 'Over' if up else 'Under', ' tm-over' if up else ' tm-under'
    home = up
    slug, code, opp = (g['hs'], g['h'], g['a']) if home else (g['as'], g['a'], g['h'])
    who = (f'<span class="tm-logos">{logo(L, slug, code, 24, root)}</span><span class="tm-who">{esc(code)}</span>'
           f'<span class="tm-opp">{"vs " if home else "@ "}{esc(opp)}</span>')
    if m == 'ml':
        i = 1 if home else 0
        fr, to = price(x['o'][i]), price(x['n'][i])
    else:
        s = 1 if home else -1
        fr, to = num(s * x['o'][0]), num(s * x['n'][0])
        if x.get('kind') != 'line':
            fr += ' ' + price(x['o'][1])
            to += ' ' + price(x['n'][1])
    return who, fr, to, nick(L, slug, code), ''


def arrow(up, tone):
    path = '<path d="M12 19V5M6 11l6-6 6 6"/>' if up else '<path d="M12 5v14M6 13l6 6 6-6"/>'
    return (f'<svg class="tm-ar{tone}" viewBox="0 0 24 24" width="14" height="14" aria-hidden="true" fill="none" stroke="currentColor" '
            f'stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round">{path}</svg>')


def card(L, key, gid, g, seg, m, x, now, root):
    who, fr, to, say, tone = side_text(L, g, m, x, root)
    tip = f'Moved to the {say} since the open' if m == 'total' else f'Moved toward the {say} since the open'
    return (f'<a class="st-card tm-card lm-it" data-seg="{seg}" data-mk="{m}" href="#g-{esc(gid)}" title="{esc(tip)}">'
            f'<span class="tm-top"><span class="bn-label">{SEG.get(seg, seg.upper())} {mk_short(key, m)}</span>'
            f'<span class="tm-when">{esc("Started" if started(g, now) else when(g.get("st"), now))}</span></span>'
            f'<span class="tm-team">{who}</span>'
            f'<span class="tm-mv"><span class="tm-from">{esc(fr)}</span><span class="tm-to">&rarr; {esc(to)}</span>'
            f'{arrow(x["d"] > 0, tone) if m == "total" else ""}<span class="tm-say{tone}">{esc(say)}</span></span></a>')


def biggest(L, key, gs, now):
    """Each game's biggest move per segment and market still to start, biggest first."""
    out = []
    for gid, g in gs:
        if started(g, now):
            continue
        for seg, ms in (g.get('m') or {}).items():
            for m in MKS:
                x = ms.get(m)
                if x and x.get('d'):
                    out.append((size_of(x), g.get('st') or '', gid, g, seg, m, x))
    out.sort(key=lambda t: (-t[0], t[1]))
    return out


def move_words(L, g, m, x):
    if not x.get('d'):
        return 'No move', ''
    up = x['d'] > 0
    if m == 'total':
        amt = f"{x['pts']:g} pt{'s' if x['pts'] != 1 else ''}" if x.get('kind') == 'line' else f"{x.get('pct')}% in price"
        return f"{'Up' if up else 'Down'} {amt}, to the {'Over' if up else 'Under'}", ' tm-over' if up else ' tm-under'
    team = nick(L, g['hs'], g['h']) if up else nick(L, g['as'], g['a'])
    amt = f"{x['pts']:g} pt{'s' if x['pts'] != 1 else ''}" if x.get('kind') == 'line' else f"{x.get('pct')}%"
    return f'{amt} toward the {team}', ''


def line_txt(g, m, r, d=1):
    """A market's line: the total ('232.5'), else the side it moved toward (d > 0 or no move: home), 'DEN -5.5' / 'DEN -200'."""
    if not r:
        return '-'
    if m == 'total':
        return f'{r[0]:g}'
    home = d >= 0
    if m == 'ml':
        return f"{g['h'] if home else g['a']} {price(r[1] if home else r[0])}"
    return f"{g['h'] if home else g['a']} {num(r[0] if home else -r[0])}"


def game_block(L, key, gid, g, now, root):
    rows = []
    for seg in sorted((g.get('m') or {}), key=lambda s: SEG_ORDER.index(s) if s in SEG_ORDER else 99):
        ms = g['m'][seg]
        for m in MKS:
            x = ms.get(m)
            if not x:
                continue
            say, tone = move_words(L, g, m, x)
            rows.append(f'<div class="lm-row lm-it{"" if x.get("d") else " lm-flat"}" data-seg="{seg}" data-mk="{m}">'
                        f'<span class="lm-k"><span class="bn-label">{SEG.get(seg, seg)} {mk_short(key, m)}</span></span>'
                        f'<span class="lm-o">{esc(line_txt(g, m, x.get("o"), x.get("d") or 0))}</span>'
                        f'<span class="lm-n">&rarr; {esc(line_txt(g, m, x.get("n"), x.get("d") or 0))}</span>'
                        f'<span class="lm-say{tone}">{esc(say)}</span></div>')
    if not rows:
        return ''
    moved = any(' lm-flat' not in r for r in rows)
    head = (f'<div class="lm-gh">{logo(L, g["as"], g["a"], 26, root)}<b>{esc(nick(L, g["as"], g["a"]))}</b>'
            f'<span class="lm-at">at</span>{logo(L, g["hs"], g["h"], 26, root)}<b>{esc(nick(L, g["hs"], g["h"]))}</b>'
            f'<span class="lm-when">{esc("Started" if started(g, now) else when(g.get("st"), now))}</span></div>')
    note = '' if moved else '<p class="tm-note lm-nomv">No line moves yet.</p>'
    return f'<div class="st-card lm-game" id="g-{esc(gid)}">{head}<div class="lm-rows">{"".join(rows)}</div>{note}</div>'


def pick_moves(L, key, picks, free):
    """[(pick, x, verdict, free)] for today's picks whose market moved."""
    out = []
    for p in picks or []:
        m, sel = p.get('mkt'), p.get('sel')
        if m not in MKS:
            continue
        g = (L.get('games') or {}).get(str(p.get('game')))
        x = ((g or {}).get('m') or {}).get(p.get('seg'), {}).get(m)
        if not g or not x or not x.get('d'):
            continue
        want = (1 if sel == 'home' else -1) if m in ('ats', 'ml') else (1 if sel == 'hi' else -1)
        out.append((p, g, x, 'agree' if x['d'] == want else 'disagree', p.get('id') in free))
    return out


IC = {'agree': '<svg class="lc-ic lc-mark" viewBox="0 0 16 16" aria-hidden="true"><path d="M1.5 12l4-4 3 3 6-6.5M10.5 4.5h4v4" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg>',
      'disagree': '<svg class="lc-ic lc-mark" viewBox="0 0 16 16" aria-hidden="true"><path d="M1.5 4l4 4 3-3 6 6.5M10.5 11.5h4v-4" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg>'}
WORD = {'agree': 'Market Up', 'disagree': 'Market Down'}


def pick_card(L, key, p, g, x, v, now, root):
    say, tone = move_words(L, g, p['mkt'], x)
    o, n = line_txt(g, p['mkt'], x.get('o'), x['d']), line_txt(g, p['mkt'], x.get('n'), x['d'])
    return (f'<a class="st-card lm-pick lm-it" data-seg="{esc(p["seg"])}" data-mk="{esc(p["mkt"])}" href="#g-{esc(p["game"])}">'
            f'<span class="tm-top"><span class="bn-label">{SEG.get(p["seg"], p["seg"])} {mk_short(key, p["mkt"])}</span>'
            f'<span class="tm-when">{esc("Started" if started(g, now) else when(g.get("st"), now))}</span></span>'
            f'<span class="lm-pk">{esc(p.get("pick") or "")}</span>'
            f'<span class="lc-chip lc-{v} lc-static">{IC[v]}<span class="lc-v">{WORD[v]}</span></span>'
            f'<span class="lm-pmv">{esc(o)} &rarr; {esc(n)} &middot; {esc(say)}</span></a>')


def pills(key, segs):
    seg_p = ''.join(f'<button type="button" class="seg-btn" data-lm-seg="{s}" aria-pressed="false">{esc(SEG_NAME.get(s, s))}</button>' for s in segs)
    mk_p = ''.join(f'<button type="button" class="seg-btn" data-lm-mk="{m}" aria-pressed="false">{esc(mk_word(key, m))}</button>' for m in MKS)
    return (f'<div class="lm-bar"><div class="fr-pills" role="group" aria-label="Segment"><button type="button" class="seg-btn" data-lm-seg="all" aria-pressed="true">All</button>{seg_p}</div>'
            f'<div class="fr-pills" role="group" aria-label="Market"><button type="button" class="seg-btn" data-lm-mk="all" aria-pressed="true">All markets</button>{mk_p}</div></div>')


PILLS_JS = '''<script>(function(){var r=document.getElementById('lm');if(!r)return;var s='all',m='all',ph=window.matchMedia('(max-width: 899px)').matches;r.querySelectorAll('[data-lm-cap]').forEach(function(l){if(ph)l.setAttribute('data-lm-cap','5');});
function draw(){r.querySelectorAll('.lm-it').forEach(function(e){e.hidden=!((s==='all'||e.getAttribute('data-seg')===s)&&(m==='all'||e.getAttribute('data-mk')===m));});
r.querySelectorAll('[data-lm-list]').forEach(function(l){var n=0;l.querySelectorAll('.lm-it').forEach(function(e){if(!e.hidden){n++;if(l.hasAttribute('data-lm-cap')&&n>+l.getAttribute('data-lm-cap')&&!l.classList.contains('lm-open'))e.hidden=true;}});var x=l.querySelector('.lm-none');if(x)x.hidden=n>0;var b=l.querySelector('.lm-more');if(b)b.hidden=l.classList.contains('lm-open')||n<=+l.getAttribute('data-lm-cap');});
r.querySelectorAll('.lm-game').forEach(function(gm){gm.hidden=(s!=='all'||m!=='all')&&!gm.querySelector('.lm-it:not([hidden]):not(.lm-flat)')&&!r.classList.contains('lm-every');});
r.querySelectorAll('[data-lm-seg]').forEach(function(b){b.setAttribute('aria-pressed',String(b.getAttribute('data-lm-seg')===s));});
r.querySelectorAll('[data-lm-mk]').forEach(function(b){b.setAttribute('aria-pressed',String(b.getAttribute('data-lm-mk')===m));});}
r.addEventListener('click',function(e){var b=e.target.closest('[data-lm-seg],[data-lm-mk],.lm-more,[data-lm-all]');if(!b)return;if(b.hasAttribute('data-lm-all')){var on=r.classList.toggle('lm-every');b.setAttribute('aria-pressed',String(on));b.textContent=on?'Show moves only':'Show every line';draw();return;}
if(b.classList.contains('lm-more')){b.closest('[data-lm-list]').classList.add('lm-open');}else if(b.hasAttribute('data-lm-seg'))s=b.getAttribute('data-lm-seg');else m=b.getAttribute('data-lm-mk');draw();});draw();})();</script>'''


def faq_block(items):
    body = ''.join(f'<h3>{esc(q)}</h3><p>{esc(a)}</p>' for q, a in items)
    ld = {'@context': 'https://schema.org', '@type': 'FAQPage', 'mainEntity': [
        {'@type': 'Question', 'name': q, 'acceptedAnswer': {'@type': 'Answer', 'text': a}} for q, a in items]}
    return body + '<script type="application/ld+json">' + json.dumps(ld, ensure_ascii=False).replace('</', '<\\/') + '</script>'


def about(name, segs_txt):
    faq = [('What is line movement?', f'A line moves when sportsbooks change a spread, total or price after it opens. This page shows every {name} move since the open, {segs_txt} and the full game.'),
           ('Why do betting lines move?', 'Books move a line when money comes in on one side, when news breaks (injuries, starters, weather) or when other books move. A move shows where the market is going, not who will win.'),
           ('What counts as a line move here?', 'Half a point or more on a spread or total, or 2% or more in the no-vig price on the same number. A moneyline counts when the no-vig win chance moves 2% or more. Smaller changes show as No move.'),
           ('What do Market Up and Market Down mean?', 'On a trend, streak or pick, Market Up means the line moved toward that bet since the open; Market Down means it moved away. It is not a guarantee: a record for moves like it shows once that kind of move has 30 or more bets.')]
    return (f'<details class="how-to-read lm-about"><summary><h2>About {esc(name) + " " if name != "sports" else ""}line moves</h2><i class="htr-caret" aria-hidden="true">&#9662;</i></summary>'
            f'<p>Open is the first line we saved for the game; Now is the best line across the books right now. The board updates about every 10 minutes.</p>'
            f'{faq_block(faq)}</details>')


def sport_page(sp, now, picks, free, root='__ROOT__/'):
    """(title, desc, body) for /{slug}/line-moves/."""
    key, name = sp['key'], sports.seo_name(sp)
    weekly = sp.get('schedule') == 'week'
    segs_all = [x['key'] for x in sp.get('segments') or [] if x.get('key') != 'game']
    segs_txt = ', '.join(SEG_NAME.get(s, s).lower() for s in segs_all) or 'the full game'
    when_w = 'This Week' if weekly else 'Today'
    segs_t = ', '.join(SEG_NAME.get(s, s) for s in segs_all[:2]) + ' & Game' if segs_all else 'Game'
    title = f'{name} Line Moves {when_w}: {segs_t} Line Movement | Run To Your Bets'
    desc = (f'Every {name} line move since the open {when_w.lower()}: {segs_txt} and full game spreads, totals and moneylines, '
            f'the biggest first, plus the moves on our picks.')
    if len(desc) > 165:
        desc = f'Every {name} line move since the open {when_w.lower()}: spreads, totals and moneylines by segment, the biggest first, plus the moves on our picks.'
    if len(desc) < 110:
        desc += ' Free on Run To Your Bets.'
    L = load(sp)
    day = now.astimezone(ET)
    head = (f'<div class="ix-head"><h1>{esc(name)} Line Moves</h1><span class="sl-date">{esc(("Week of " if weekly else "") + day.strftime("%a, %b %-d"))}</span>'
            f'<p class="ix-sub">How every {esc(name)} line has moved since it opened. Tap a move to see the whole game.</p></div>')
    if not sports.in_season(sp):
        body = head + f'<div class="st-card off-msg"><p>{esc(sports.offseason_line(sp, "Line Moves"))}</p></div>'
        return title, desc, f'<div class="ix lm-page" id="lm">{body}{about(name, segs_txt)}</div>'
    gs = games_of(L, sp, now) if L else []
    big = biggest(L, key, gs, now) if L else []
    segs_here = [s for s in SEG_ORDER if any(s in (g.get('m') or {}) for _, g in gs)]
    cards = ''.join(card(L, key, gid, g, seg, m, x, now, root) for _, _, gid, g, seg, m, x in big)
    pm = pick_moves(L, key, picks, free) if L else []
    pm.sort(key=lambda t: (not t[4], t[1].get('st') or ''))
    free_cards = ''.join(pick_card(L, key, p, g, x, v, now, root) for p, g, x, v, f in pm if f)
    n_prem = sum(1 for t in pm if not t[4])
    prem = (f'<p class="lm-prem">{n_prem} more of today&rsquo;s picks {"have" if n_prem != 1 else "has"} a line move. '
            f'<a href="{root}{esc(sp["slug"])}/picks/">See them with Premium &rarr;</a></p>') if n_prem else ''
    games = ''.join(game_block(L, key, gid, g, now, root) for gid, g in gs) if L else ''
    none = '<p class="tm-note lm-none" hidden>No line moves for this pick.</p>'
    sec_big = (f'<section class="fr-sec" id="biggest"><div class="fr-head"><h2>Biggest {esc(name)} line moves</h2></div>'
               + (f'<div class="tm-cards lm-cards" data-lm-list data-lm-cap="10">{cards}{none}<button type="button" class="fr-more lm-more">Show all moves</button></div>'
                  if cards else '<p class="tm-note">No line moves available at this time.</p>') + '</section>')
    sec_pk = (f'<section class="fr-sec" id="picks"><div class="fr-head"><h2>Line moves on our picks</h2></div>'
              + (f'<div class="tm-cards lm-cards" data-lm-list>{free_cards}{none}</div>' if free_cards else '')
              + prem + ('' if free_cards or prem else '<p class="tm-note">None of today&rsquo;s picks has a line move yet.</p>')
              + f'<div class="fr-links"><a class="fr-more" href="{root}{esc(sp["slug"])}/picks/">{esc(name)} picks &rarr;</a></div></section>')
    sec_g = (f'<section class="fr-sec" id="games"><div class="fr-head"><h2>Every {esc(name)} game</h2>'
             f'<button type="button" class="fr-more lm-all" data-lm-all aria-pressed="false">Show every line</button></div>'
             + (f'<div class="lm-games">{games}</div>' if games else '<p class="tm-note">No games with lines at this time.</p>') + '</section>')
    body = head + (pills(key, segs_here) if gs else '') + sec_big + sec_pk + sec_g
    return title, desc, f'<div class="ix lm-page" id="lm">{body}{about(name, segs_txt)}</div>{PILLS_JS}'


def index_page(sps, now, root='../'):
    title = 'Line Moves Today: NBA, NHL, College & NFL Line Movement by Segment | Run To Your Bets'
    desc = ('Today\'s biggest line moves in every sport: 1st quarter, 1st half, 1st period and full game spreads, totals and '
            'moneylines since the open, updated every 10 minutes.')
    day = now.astimezone(ET)
    out = (f'<div class="ix-head"><h1>Line Moves</h1><span class="sl-date">{esc(day.strftime("%a, %b %-d"))}</span>'
           f'<p class="ix-sub">The biggest line moves since the open in every sport. Pick a sport for every game.</p></div>')
    secs = ''
    for sp in sps:
        if not sports.in_season(sp):
            continue
        L = load(sp)
        if not L:
            continue
        name = sports.seo_name(sp)
        gs = games_of(L, sp, now)
        top = biggest(L, sp['key'], gs, now)
        seen, rows = set(), []
        for t in top:
            if t[2] in seen:
                continue
            seen.add(t[2])
            rows.append(t)
            if len(rows) == 5:
                break
        cards = ''.join(card(L, sp['key'], gid, g, seg, m, x, now, root).replace('href="#g-', f'href="{root}{sp["slug"]}/line-moves/#g-')
                        for _, _, gid, g, seg, m, x in rows)
        secs += (f'<section class="fr-sec" id="{esc(sp["slug"])}"><div class="fr-head"><h2>{esc(name)} line moves</h2></div>'
                 + (f'<div class="tm-cards lm-cards">{cards}</div>' if cards else '<p class="tm-note">No line moves available at this time.</p>')
                 + f'<div class="fr-links"><a class="fr-more" href="{root}{esc(sp["slug"])}/line-moves/">All {esc(name)} line moves &rarr;</a></div></section>')
    return title, desc, f'<div class="ix lm-page lm-index">{out}{secs}{about("sports", "1st quarters, halves, periods and innings")}</div>'


def pages(now=None, picks_by_sport=None, free=None):
    """[(dir, title, desc, body builder(depth))]: the index and every launched sport's page."""
    now = now or datetime.now(timezone.utc)
    picks_by_sport, free = picks_by_sport or {}, free or set()
    sps = [sp for sp in sports.LAUNCHED]
    out = []
    t, d, b = index_page(sps, now)
    out.append((DIR, t, d, lambda depth, b=b: b.replace('href="../', f'href="{depth}').replace('src="../', f'src="{depth}')))
    for sp in sps:
        t, d, b = sport_page(sp, now, picks_by_sport.get(sp['key']), free)
        out.append((f'{sp["slug"]}/{DIR}', t, d, lambda depth, b=b: b.replace('__ROOT__/', depth)))
    return out
