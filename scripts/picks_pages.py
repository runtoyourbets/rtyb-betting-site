"""
The Picks pages (Chris, Dec 1): leans told as a story, not a record. Each
lean is a side the site's own data backs today (scripts/picks_v2.py): the
reasons in plain English, the best case for the other side, and its themes.

  /{sport}/picks/   the themes (Over, Under, Chalk, Plus, Rider, Hot, Due),
                    each with its leans: 3, then More
  /picks/           a few leans per sport, then "More {Sport} Picks"

Leans come from picks_log_v2.json (the picks posted today, for games still
to start); a lean with no narrative (logged before Dec 1's themes) is left out.
"""
import os
import re
from datetime import datetime, timezone

import front
import h2h
import sports
from front import esc

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIRST, STEP = 3, 3     # cards per theme, then More
INDEX_LEANS = 3        # per sport on /picks/
REASONS = 4            # reasons on a card
THEMES = [
    ('Over', '\U0001F4C8', 'Leans to the Over, BTTS Yes or a 1st-inning run.'),
    ('Under', '\U0001F4C9', 'Leans to the Under, BTTS No or a scoreless 1st inning.'),
    ('Chalk', '\U0001F3DB️', 'Leans to the favorite: a minus price, or laying the points.'),
    ('Plus', '\U0001F4B8', 'Leans to the underdog: a plus price, or getting the points.'),
    ('Rider', '\U0001F3C7', 'A streak that is still running backs the lean.'),
    ('Hot', '\U0001F525', 'A team’s last 10 games back the lean.'),
    ('Due', '⏳', 'The league’s market has run cold lately; the lean expects it to bounce back.'),
]
THEME_ICON = {t: i for t, i, _ in THEMES}
NOTE = 'Leans built from past results: streaks, recent form and league trends that back a side today. Past results don’t predict future ones.'


def slug(t):
    return t.lower()


def todays(log, now_utc):
    """{sport: [lean]} posted for games still to start, strongest first."""
    out = {}
    stamp = now_utc.strftime('%Y-%m-%dT%H:%M')
    for p in (log or {}).get('picks', {}).values():
        if not p.get('says') or (p.get('start') or '')[:16] <= stamp or p.get('status') not in ('pending', None):
            continue
        out.setdefault(p['sport'], []).append(p)
    for xs in out.values():
        xs.sort(key=lambda p: (-p['net'], -p['agree'], p.get('start') or '', p['id']))
    return out


def when(p, weekly):
    """'7:00 PM ET', football 'Sun 1:00 PM ET'."""
    t = front.time_et(p['start']) if p.get('start') else 'TBD'
    if weekly and p.get('start'):
        d = datetime.fromisoformat(p['start'].replace('Z', '+00:00')).astimezone(front.ET)
        return f"{d.strftime('%a')} {t}"
    return t


def price_txt(x):
    return f'+{x}' if x > 0 else f'{x}'


def card(sport, p, root, hidden=False):
    g = {'away': p['away'], 'home': p['home']}
    pair = h2h.path(sport.sp, sport.doc, p['away'], p['home'])
    href = f'{root}{pair.lstrip("/")}' if pair else f'{root}{sport.matchups}'
    team = lambda s: f'{sport.badge(g[s], 18, root)}<span>{esc(sport.code(g[s]))}</span>'
    reasons = ''.join(f'<li>{esc(x)}</li>' for x in p['says'][:REASONS])
    other = (f'<p class="pk-other"><span class="pk-ol">The other side</span>{esc(p["other"])}</p>' if p.get('other') else '')
    tags = ''.join(f'<span class="pk-tag" data-tag="{slug(t)}">{THEME_ICON.get(t, "")} {esc(t)}</span>' for t in p['tags'])
    n = p['agree']
    return (f'<div class="st-card pk-card"{" hidden" if hidden else ""} data-tags="{" ".join(slug(t) for t in p["tags"])}">'
            f'<div class="pk-top"><span class="pk-game">{team("away")}<span class="pk-at">@</span>{team("home")}</span>'
            f'<span class="pk-time">{esc(when(p, sport.weekly))}</span></div>'
            f'<p class="pk-pick"><span class="pk-lean">Lean</span>{esc(p["pick"])} <span class="pk-price">{esc(price_txt(p["price"]))}</span></p>'
            f'<ul class="pk-why">{reasons}</ul>{other}'
            f'<div class="pk-foot"><span class="pk-tags">{tags}</span><span class="pk-agree">{n} {"angle agrees" if n == 1 else "angles agree"}</span></div>'
            f'<a class="pk-link" href="{esc(href)}">Matchup &rarr;</a></div>')


def sport_body(sport, leans, root='../../'):
    """/{sport}/picks/: the theme pills, then each theme's leans (3, then More)."""
    if not leans:
        return f'<div class="pk"><p class="tp-sub pk-note">{esc(NOTE)}</p><p class="fr-empty">No {esc(sport.label)} leans for {"this week" if sport.weekly else "today"} yet.</p></div>'
    themes = [(t, i, d, [p for p in leans if t in p['tags']]) for t, i, d in THEMES]
    themes = [x for x in themes if x[3]]
    pills = ('<div class="seg-toggle pk-pills" role="group" aria-label="Theme">'
             '<button type="button" class="seg-btn" data-pk="all" aria-pressed="true">All</button>'
             + ''.join(f'<button type="button" class="seg-btn" data-pk="{slug(t)}" aria-pressed="false">{i} {esc(t)} <span class="mt-n">{len(xs)}</span></button>'
                       for t, i, d, xs in themes) + '</div>')
    secs = ''
    for t, i, d, xs in themes:
        cards = ''.join(card(sport, p, root, hidden=j >= FIRST) for j, p in enumerate(xs))
        more = '<button type="button" class="tr-more" data-pk-more>More</button>' if len(xs) > FIRST else ''
        secs += (f'<section class="pk-theme" data-theme="{slug(t)}"><h2 class="pk-th">{i} {esc(t)}</h2>'
                 f'<p class="tp-sub pk-def">{esc(d)}</p><div class="tr-cards pk-cards">{cards}</div>{more}</section>')
    return f'<div class="pk" data-pk-step="{STEP}"><p class="tp-sub pk-note">{esc(NOTE)}</p>{pills}{secs}</div>{PICKS_JS}'


def index_body(S, leans, now_utc, root='../'):
    """/picks/: per sport, its strongest leans (one per game), then More {Sport} Picks."""
    out = ''
    for sport in S.values():
        xs, seen = [], set()
        for p in leans.get(sport.key) or []:
            if p['game'] not in seen:
                seen.add(p['game'])
                xs.append(p)
        xs = xs[:INDEX_LEANS]
        inner = (f'<div class="tr-cards pk-cards">{"".join(card(sport, p, root) for p in xs)}</div>' if xs
                 else f'<p class="fr-empty">No {esc(sport.label)} leans for {"this week" if sport.weekly else "today"} yet.</p>')
        out += front.index_section(sport, inner, f'{root}{sports.picks_path(sport.sp).lstrip("/")}', f'More {esc(sport.label)} Picks')
    day = front.index_day(now_utc)
    return (f'<div class="ix" id="ix-top"><div class="ix-head"><h1>{esc(sports.CROSS_WORDS)} Picks</h1><span class="sl-date">{esc(front.day_label(day))}</span></div>'
            f'<p class="tp-sub pk-note">{esc(NOTE)}</p>{out}</div>')


# the theme pills show one theme (All: every theme); More shows 3 more cards
PICKS_JS = """<script>(function(){
var box=document.querySelector('.pk[data-pk-step]');if(!box)return;var step=+box.getAttribute('data-pk-step')||3;
box.querySelectorAll('[data-pk]').forEach(function(b){b.addEventListener('click',function(){var v=b.getAttribute('data-pk');
box.querySelectorAll('[data-pk]').forEach(function(x){x.setAttribute('aria-pressed',x===b?'true':'false');});
box.querySelectorAll('.pk-theme').forEach(function(s){s.hidden=v!=='all'&&s.getAttribute('data-theme')!==v;});});});
box.querySelectorAll('[data-pk-more]').forEach(function(m){m.addEventListener('click',function(){var s=m.closest('.pk-theme'),n=0;
s.querySelectorAll('.pk-card[hidden]').forEach(function(c){if(n<step){c.hidden=false;n++;}});
if(!s.querySelector('.pk-card[hidden]'))m.hidden=true;});});
})();</script>"""
