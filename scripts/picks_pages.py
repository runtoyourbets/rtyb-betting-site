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
import picks_v2
import sports
from front import esc

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIRST, STEP = 3, 3     # cards per theme, then More
INDEX_LEANS = 3        # per sport on /picks/: one from each of the first 3 themes
REASONS = 4            # reasons on a card
THEMES = [
    ('Over', '\U0001F4C8'), ('Under', '\U0001F4C9'), ('Chalk', '\U0001F3DB️'), ('Plus', '\U0001F4B8'),
    ('Rider', '\U0001F3C7'), ('Hot', '\U0001F525'), ('Due', '⏳'),
]


def theme_def(t, key):
    """A theme's line in the sport's own words (Chris, Dec 1): BTTS only in the NHL,
    NRFI / YRFI only in MLB, the Puck Line / Run Line by name."""
    line = picks_v2.LINE_WORD.get(key, 'spread').lower()
    return {
        'Over': {'nhl': 'Leans to the Over or BTTS Yes.', 'mlb': 'Leans to the Over or YRFI.'}.get(key, 'Leans to the Over.'),
        'Under': {'nhl': 'Leans to the Under or BTTS No.', 'mlb': 'Leans to the Under or NRFI.'}.get(key, 'Leans to the Under.'),
        'Chalk': f'Leans to the favorite: a minus price, or laying the {line}.',
        'Plus': f'Leans to the underdog: a plus price, or getting the {line}.',
        'Rider': 'A streak that is still running backs the lean.',
        'Hot': 'A team’s last 10 games back the lean.',
        'Due': 'The league’s market has run cold lately; the lean expects it to bounce back.',
    }[t]


SEG_NAME = {'game': 'Game', 'f5': 'First 5'}
MKT_ORDER = {'spread': ['ats', 'ml', 'total'], 'period': ['ml', 'ats', 'total', 'btts', 'ml3'],
             'baseball': ['rfi', 'ml', 'ats', 'total']}


def seg_name(sport, k):
    return SEG_NAME.get(k) or next((x['label'] for x in sport.sp['segments'] if x['key'] == k), k.upper())


def mkt_name(sport, m):
    return {'ml': 'Moneyline', 'ats': picks_v2.LINE_WORD.get(sport.key, 'Spread'), 'total': 'Total',
            'btts': 'BTTS', 'rfi': 'NRFI / YRFI', 'ml3': 'Tie (3-Way)'}.get(m, m)


THEME_ICON = dict(THEMES)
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


# "in 16 of 26 this season (62%)" -> "in 62% (16-10) of games this season"
OF_N = re.compile(r'in (just )?(\d+) of (its last )?(\d+)( this season)?(?: \(\d+%\))?')
REC = re.compile(r'(\d+)-(\d+) \((\d+)%\)')


def strong(t):
    return f'<strong class="pk-num">{t}</strong>'


def numbers(html):
    """A reason's numbers as the percent, then the record, in bold (Chris, Dec 1):
    "62% (16-10)", "81% (384-92)"."""
    def of_n(m):
        w, n = int(m.group(2)), int(m.group(4))
        pct = round(w * 100 / n) if n else 0
        rest = f'its last {n}' if m.group(3) else 'games'
        return f'in {m.group(1) or ""}{strong(f"{pct}% ({w}-{n - w})")} of {rest}{m.group(5) or ""}'
    html = OF_N.sub(of_n, html)
    return REC.sub(lambda m: strong(f'{m.group(3)}% ({m.group(1)}-{m.group(2)})'), html)


SAME = re.compile(r' in (just )?\d+ of .*$')


def reasons_of(p):
    """The reasons a card shows (Chris, Dec 1): no Matchup badges, which repeat the teams'
    own records; no sentence twice; one record per team per bet (its season or its last 10,
    whichever backs the lean more; the reasons come strongest first)."""
    out, seen = [], set()
    for x in p.get('says') or []:
        key = SAME.sub('', x)
        if x.startswith('Matchup:') or key in seen:
            continue
        seen.add(key)
        out.append(x)
    return out[:REASONS]


def by_time(xs):
    return sorted(xs, key=lambda p: (p.get('start') or '', -p['net'], p['id']))


def card(sport, p, root, hidden=False):
    g = {'away': p['away'], 'home': p['home']}
    team = lambda s: f'{sport.badge(g[s], 18, root)}<span>{esc(sport.code(g[s]))}</span>'
    say = lambda x: picks_v2.line_words(x, sport.key)
    reasons = ''.join(f'<li>{numbers(esc(say(x)))}</li>' for x in reasons_of(p))
    return (f'<div class="st-card pk-card"{" hidden" if hidden else ""} data-seg="{esc(p.get("seg") or "")}" data-mk="{esc(p.get("mkt") or "")}">'
            f'<div class="pk-top"><span class="pk-game">{team("away")}<span class="pk-at">@</span>{team("home")}</span>'
            f'<span class="pk-time">{esc(when(p, sport.weekly))}</span></div>'
            f'<p class="pk-pick">{esc(say(p["pick"]))} <span class="pk-price">{esc(price_txt(p["price"]))}</span></p>'
            f'<ul class="pk-why">{reasons}</ul>'
            '</div>')


def sport_body(sport, leans, root='../../'):
    """/{sport}/picks/: All | Segment, then the Segment and Market pills (Segment mode),
    the theme pills with their counts (one theme at a time), then its leans (3, then More).
    Like the Trends pills, without Sort or Home / Away (Chris, Dec 1)."""
    if not leans:
        return f'<div class="pk"><p class="tp-sub pk-note">{esc(NOTE)}</p><p class="fr-empty">No {esc(sport.label)} leans for {"this week" if sport.weekly else "today"} yet.</p></div>'
    themes = [(t, i, [p for p in leans if t in p['tags']]) for t, i in THEMES]
    themes = [x for x in themes if x[2]]
    order = [x['key'] for x in sport.sp['segments'] if x['key'] != 'game'] + ['game']
    segs = [k for k in order if any(p.get('seg') == k for p in leans)]
    segs += sorted({p.get('seg') for p in leans} - set(segs) - {None})
    morder = MKT_ORDER.get(sport.sp.get('sport_type'), MKT_ORDER['spread'])
    mks = [m for m in morder if any(p.get('mkt') == m for p in leans)]
    mks += sorted({p.get('mkt') for p in leans} - set(mks) - {None})

    def row(f, items, cur, label):
        return (f'<div class="seg-toggle tr-frow" role="group" aria-label="{label}" data-pkf="{f}">'
                + ''.join(f'<button type="button" class="seg-btn" data-v="{v}"{extra} aria-pressed="{"true" if v == cur else "false"}">{txt}</button>'
                          for v, txt, extra in items) + '</div>')

    def at(m):
        return ' '.join(k for k in segs if any(p.get('seg') == k and p.get('mkt') == m for p in leans))
    mode = row('mode', [('all', 'All', ''), ('seg', 'Segment', '')], 'all', 'Show')
    segrow = row('seg', [(k, esc(seg_name(sport, k)), '') for k in segs], segs[0], 'Segment') if len(segs) > 1 else ''
    mkrow = row('mkt', [(m, esc(mkt_name(sport, m)), f' data-segs="{at(m)}"') for m in mks], '', 'Market')
    pills = row('theme', [(slug(t), f'{i} {esc(t)} <span class="mt-n">{len(xs)}</span>', '') for t, i, xs in themes],
                slug(themes[0][0]), 'Theme')
    secs = ''
    for t, i, xs in themes:
        cards = ''.join(card(sport, p, root) for p in by_time(xs))   # in start order (Chris, Dec 1)
        secs += (f'<section class="pk-theme" data-theme="{slug(t)}"><h2 class="pk-th">{i} {esc(t)}</h2>'
                 f'<p class="tp-sub pk-def">{esc(theme_def(t, sport.key))}</p><div class="tr-cards pk-cards">{cards}</div>'
                 f'<button type="button" class="tr-more" data-pk-more hidden>More</button></section>')
    return (f'<div class="pk" data-pk-step="{STEP}" data-pk-mode="all" data-pk-seg="{esc(segs[0])}" data-pk-mkt="" data-pk-theme="{slug(themes[0][0])}">'
            f'<p class="tp-sub pk-note">{esc(NOTE)}</p>'
            f'<div class="tr-filters pk-filters">{mode}<div class="pk-segrows" hidden>{segrow}{mkrow}</div>{pills}</div>'
            f'{secs}<p class="fr-empty pk-none" hidden>No leans here.</p></div>{PICKS_JS}')


def index_leans(leans):
    """The index's leans for a sport (Chris, Dec 1): the strongest lean from each of the
    first 3 themes that have one, never two from the same game (so never the same team)."""
    out, teams = [], set()
    for t, _ in THEMES:
        p = next((p for p in leans if t in p['tags'] and p['away'] not in teams and p['home'] not in teams), None)
        if p:
            out.append(p)
            teams |= {p['away'], p['home']}
        if len(out) == INDEX_LEANS:
            break
    return out


def index_body(S, leans, now_utc, root='../'):
    """/picks/: per sport, one lean from each of its first 3 themes, then More {Sport} Picks."""
    out = ''
    for sport in S.values():
        xs = by_time(index_leans(leans.get(sport.key) or []))
        inner = (f'<div class="tr-cards pk-cards">{"".join(card(sport, p, root) for p in xs)}</div>' if xs
                 else f'<p class="fr-empty">No {esc(sport.label)} leans for {"this week" if sport.weekly else "today"} yet.</p>')
        out += front.index_section(sport, inner, f'{root}{sports.picks_path(sport.sp).lstrip("/")}', f'More {esc(sport.label)} Picks')
    day = front.index_day(now_utc)
    return (f'<div class="ix" id="ix-top"><div class="ix-head"><h1>{esc(sports.CROSS_WORDS)} Picks</h1><span class="sl-date">{esc(front.day_label(day))}</span></div>'
            f'<p class="tp-sub pk-note">{esc(NOTE)}</p>{out}</div>')


# All | Segment, then Segment and Market (Segment mode), then the theme pills (counts for
# the leans in view; one theme at a time); the theme shows 3 cards, More shows 3 more
PICKS_JS = """<script>(function(){
var box=document.querySelector('.pk[data-pk-step]');if(!box)return;var step=+box.getAttribute('data-pk-step')||3,shown={};
function at(f){return box.getAttribute('data-pk-'+f);}
function apply(){var mode=at('mode'),seg=at('seg');box.querySelector('.pk-segrows').hidden=mode!=='seg';
var first=null,keep=false;box.querySelectorAll('[data-pkf="mkt"] [data-v]').forEach(function(b){var on=(' '+b.getAttribute('data-segs')+' ').indexOf(' '+seg+' ')!==-1;b.hidden=!on;if(on&&!first)first=b.getAttribute('data-v');if(on&&b.getAttribute('data-v')===at('mkt'))keep=true;});
if(!keep)box.setAttribute('data-pk-mkt',first||'');var mkt=at('mkt');
function inView(c){return mode==='all'||(c.getAttribute('data-seg')===seg&&c.getAttribute('data-mk')===mkt);}
var counts={},any=0;box.querySelectorAll('.pk-theme').forEach(function(s){var n=0;s.querySelectorAll('.pk-card').forEach(function(c){if(inView(c))n++;});counts[s.getAttribute('data-theme')]=n;});
var th=at('theme');if(!counts[th]){th=Object.keys(counts).filter(function(k){return counts[k];})[0]||'';box.setAttribute('data-pk-theme',th);}
box.querySelectorAll('[data-pkf="theme"] [data-v]').forEach(function(b){var v=b.getAttribute('data-v');b.hidden=!counts[v];b.querySelector('.mt-n').textContent=counts[v]||'';});
box.querySelectorAll('[data-pkf]').forEach(function(r){var cur=at(r.getAttribute('data-pkf'));r.querySelectorAll('[data-v]').forEach(function(x){x.setAttribute('aria-pressed',String(x.getAttribute('data-v')===cur));});});
box.querySelectorAll('.pk-theme').forEach(function(s){var t=s.getAttribute('data-theme'),lim=shown[t]||step,n=0;
s.hidden=!counts[t]||th!==t;if(!s.hidden)any++;
s.querySelectorAll('.pk-card').forEach(function(c){var on=inView(c);if(on)n++;c.hidden=!on||n>lim;});
s.querySelector('[data-pk-more]').hidden=n<=lim;});
box.querySelector('.pk-none').hidden=any>0;}
box.addEventListener('click',function(e){var t=e.target.closest('[data-pkf] [data-v],[data-pk-more]');if(!t)return;
if(t.hasAttribute('data-pk-more')){var s=t.closest('.pk-theme').getAttribute('data-theme');shown[s]=(shown[s]||step)+step;}
else{box.setAttribute('data-pk-'+t.parentNode.getAttribute('data-pkf'),t.getAttribute('data-v'));shown={};}apply();});
apply();})();</script>"""
