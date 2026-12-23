"""
The Picks pages (Chris, Dec 1): plays told as narratives. Each lean is a side
the site's own data backs today (scripts/picks_v2.py), told as a short story in
its narrative's voice, with every narrative it carries; one with 4+ is Stacked.

  /{sport}/picks/   the narratives (Over, Under, Chalk, Plus, Rider, Hot, Due,
                    Fresh, Tired, Home Cooking, Road Weary), each with its
                    leans (up to per_theme): 3, then More
  /picks/           a few leans per sport, then "More {Sport} Picks"

Leans come from picks_log_v2.json (the picks posted today, for games still
to start); a lean with no narrative (logged before Dec 1's themes) is left out.
"""
import hashlib
import json
import os
import re
from datetime import datetime, timezone

import front
import picks_v2
import sports
from front import esc

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIRST, STEP = 3, 1000  # all drawn: the shared pager (assets/access.js) shows 3, then More / Less (Chris, Dec 2)
INDEX_LEANS = 3        # per sport on /picks/: one from each of the first 3 themes
REASONS = 4            # sentences a story draws on
STACKED = 4            # (old rule, Dec 1: 4+ narratives)
STACK_PERSONAS = 3     # Stacked (Chris, Dec 15): 3+ personas and the move (Market Up)
PER_THEME = picks_v2.rules().get('per_theme', 6)   # leans per narrative per sport
THEMES = [
    ('Stacked', '\U0001F4DA'),   # not the brick: that's Brick Wall in Team Trends
    ('Over', '\U0001F4C8'), ('Under', '\U0001F4C9'), ('Chalk', '\U0001F3DB️'), ('Plus', '\U0001F4B8'),
    ('Rider', '\U0001F3C7'), ('Hot', '\U0001F525'), ('Due', '⏳'),
    ('Fresh', '\U0001F50B'), ('Tired', '\U0001F634'), ('Home Cooking', '\U0001F3E0'), ('Road Weary', '✈️'),
]
def theme_def(t, key):
    """A theme's line in the sport's own words (Chris, Dec 1): BTTS only in the NHL,
    NRFI / YRFI only in MLB, the Puck Line / Run Line by name."""
    line = picks_v2.LINE_WORD.get(key, 'spread').lower()
    return {
        'Stacked': 'Fits three or more personas, and the line is moving its way. The heaviest plays on the board.',
        'Over': {'nhl': 'Leans to the Over or BTTS Yes.', 'mlb': 'Leans to the Over or YRFI.'}.get(key, 'Leans to the Over.'),
        'Under': {'nhl': 'Leans to the Under or BTTS No.', 'mlb': 'Leans to the Under or NRFI.'}.get(key, 'Leans to the Under.'),
        'Chalk': f'Leans to the favorite: a minus price, or laying the {line}.',
        'Plus': f'Leans to the underdog: a plus price, or getting the {line}.',
        'Rider': 'A streak that is still running backs the lean.',
        'Hot': 'A team’s last 10 games back the lean.',
        'Due': 'The league’s market has run cold lately; the lean expects it to bounce back.',
        'Fresh': 'A team’s record with extra rest, or against a tired opponent, backs the lean.',
        'Tired': 'A team’s record when short on rest backs the lean.',
        'Home Cooking': 'A team’s record at home backs the lean.',
        'Road Weary': 'A team’s record on the road or after travel backs the lean.',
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


def slug(t):
    return t.lower().replace(' ', '-')


def todays(log, now_utc, S=None):
    """{sport: [lean]}: today's leans, strongest first, kept all day (Chris, Dec 1: a game
    that starts stays, at the bottom). Daily sports: the index day (6 AM to 6 AM ET);
    football: this week's games from today's game day on (S, front.load). Without S, only games still to start."""
    import hub
    out, day = {}, front.index_day(now_utc)
    stamp = now_utc.strftime('%Y-%m-%dT%H:%M')
    week = {}
    for sport in (S or {}).values():
        if sport.weekly:
            w = hub.current_week(sport.doc)
            # from today's game day on (Chris, Dec 7: Monday shows Monday night, not Sunday's games)
            week[sport.key] = {str(g['id']) for d, g in hub.all_games(sport.doc) if w and g.get('wk') == w['key'] and d >= day}
    for p in (log or {}).get('picks', {}).values():
        if not p.get('says') or p.get('status') == 'NA':
            continue
        if p['sport'] in week:
            keep = p['game'] in week[p['sport']]
        elif S is not None and p['sport'] in {s.key for s in S.values()}:
            keep = p.get('date') == day
        else:
            keep = (p.get('start') or '')[:16] > stamp and p.get('status') in ('pending', None)
        if keep:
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


# one record per team per bet: the season and the last 10 say the same thing; a spot doesn't
SAME = re.compile(r' in (just )?\d+ of (its last )?\d+( this season)?( \(\d+%\))?')


def reasons_of(p):
    """The reasons a card shows (Chris, Dec 1): no Matchup badges, which repeat the teams'
    own records; no sentence twice; one record per team per bet (its season or its last 10,
    whichever backs the lean more; the reasons come strongest first)."""
    out, seen = [], set()
    for x in p.get('says') or []:
        key = SAME.sub('', x).rstrip('.')
        if x.startswith('Matchup:') or key in seen:
            continue
        seen.add(key)
        out.append(x)
    return out[:REASONS]


def by_time(xs):
    return sorted(xs, key=lambda p: (p.get('start') or '', -p['net'], p['id']))


def started(p, now_utc):
    return bool(p.get('start')) and p['start'][:16] <= now_utc.strftime('%Y-%m-%dT%H:%M')


def tags_of(p):
    """The play's narratives that still exist (a pick posted earlier may carry Spot)."""
    return [t for t in p.get('tags') or [] if t in THEME_ICON and t != 'Stacked']


_PER = {}


def personas(p):
    """The play's personas (scripts/bettor_types.py), cached by id."""
    k = p.get('id')
    if k not in _PER:
        import bettor_types
        _PER[k] = bettor_types.personas_of(p)
    return _PER[k]


def stacked(p):
    """Stacked (Chris, Dec 15): the play fits 3+ personas and has the move (Market Up)."""
    ps = personas(p)
    return len(ps) >= STACK_PERSONAS and 'market' in ps


PERSONA_TAGS = {'momentum': ('Rider', 'Hot'), 'contrarian': ('Due',), 'situational': ('Spot', 'Home Cooking', 'Road Weary', 'Tired', 'Fresh')}


def persona_lead(k, p):
    """The badge a persona section's card leads with (its reasons first): the persona's own badge when it has one."""
    ts = tags_of(p)
    return next((t for t in PERSONA_TAGS.get(k, ()) if t in ts), ts[0] if ts else None)


def narratives(p):
    """The play's narratives: Stacked (4+) first, then its own (Chris, Dec 1)."""
    return (['Stacked'] if stacked(p) else []) + tags_of(p)


def by_stack(xs, now_utc):
    """Games still to start on top, started ones at the bottom (Chris, Dec 1); then Stacked
    plays first; each in start order."""
    return sorted(xs, key=lambda p: (started(p, now_utc), not stacked(p), p.get('start') or '', -p['net'], p['id']))


# a sentence of the lead narrative's own kind goes first
SPOT_WORDS = {t: [w for tag, w in picks_v2.SPOTS.values() if tag == t] for t in ('Fresh', 'Tired', 'Home Cooking', 'Road Weary')}


def of_kind(x, lead):
    if lead in SPOT_WORDS:
        return any(x.endswith(w + '.') for w in SPOT_WORDS[lead])
    return {'Hot': 'of its last' in x, 'Rider': ' straight' in x, 'Due': x.startswith('Due:')}.get(lead, False)


REC_SAY = re.compile(r'^(\S+) (has .+?) in (just )?(\d+) of (its last \d+|\d+)(.*)\.$')


def merge(xs):
    """Two teams, the same record: one sentence ("ANH has gone Over in ... 71% (20-8) of
    games this season, and MIN in 66% (19-10) of games")."""
    out, used = [], set()
    for i, x in enumerate(xs):
        if i in used:
            continue
        a = REC_SAY.match(x)
        for j in range(i + 1, len(xs)):
            b = REC_SAY.match(xs[j]) if j not in used else None
            if a and b and a.group(1) != b.group(1) and a.group(2) == b.group(2) and ('last' in a.group(5)) == ('last' in b.group(5)) \
                    and re.sub(r' \(\d+%\)', '', a.group(6)) == re.sub(r' \(\d+%\)', '', b.group(6)):
                n = b.group(5).replace('its last ', '')
                x = f"{x[:-1]}, and {b.group(1)} in {b.group(3) or ''}{b.group(4)} of {'its last ' if 'last' in b.group(5) else ''}{n}."
                used.add(j)
                break
        out.append(x)
    return out


LABEL = re.compile(r'^(League trend|Due): ')


def plain(x):
    """No "League trend:" or "Due:" label in front (Chris, Dec 1): "Divisional games have gone Under, ..."."""
    m = LABEL.match(x)
    if not m:
        return x
    x = x[m.end():]
    return x[:1].upper() + x[1:]


def story(sport, p, lead):
    """The card's story: up to 3 sentences, the lead narrative's kind first, the numbers in bold;
    no opener, no labels (Chris, Dec 1)."""
    xs = reasons_of(p)
    xs = [x for x in xs if of_kind(x, lead)] + [x for x in xs if not of_kind(x, lead)]
    xs = merge(xs)[:3]
    text = ' '.join(plain(picks_v2.line_words(x, sport.key)) for x in xs)
    return numbers(esc(text))


# ---- the stat block (Chris, Dec 1): each reason as one short row, who / what / where, then
# the number in bold; no sentences
SEG_TAG = [('1st quarter', '1Q'), ('1st half', '1H'), ('1st period', '1P'), ('1st inning', '1st inning'), ('first five', 'F5'),
           ('2nd half', '2H')]
SCOPE = re.compile(r' in (just )?(\d+) of (its last (\d+)|(\d+))( this season)?(?: \(\d+%\))?(.*)\.$')


def seg_of(x):
    low = x.lower().replace('-', ' ')
    return next((t for w, t in SEG_TAG if w in low or w + 's' in low), '')


def mkt_of(x, key):
    """The bet a sentence is about, in a few words: 'Over', 'Under', 'cover', 'win', 'BTTS', 'tie'."""
    if 'failed to cover' in x:
        return 'no cover'
    for word, out in (('Over', 'Over'), ('Under', 'Under'), ('covered', 'cover'), ('both teams score', 'BTTS'),
                      ('held scoreless', 'BTTS No'), ('tied', 'tie'), ('1st-inning run', 'YRFI'), ('run in the 1st inning', 'YRFI'),
                      ('1st inning scoreless', 'NRFI'), ('lost', 'loss'), ('won', 'win')):
        if word in x:
            return out
    return ''


def pct_rec(w, l):
    n = w + l
    return f'{round(w * 100 / n) if n else 0}% ({w}-{l})'


def stat_row(x, key):
    """(label, value) for one reason, or None to show it as written."""
    team = x.split(' ', 1)[0]
    what = ' '.join(t for t in (seg_of(x), mkt_of(x, key)) if t)
    m = SCOPE.search(x)
    if m and ' has ' in x:   # a team's record: season, last 10, or a spot
        w = int(m.group(2))
        n = int(m.group(4) or m.group(5))
        where = 'last 10' if m.group(3).startswith('its last') else ('season' if m.group(6) else m.group(7).strip())
        return f'{team} {what}, {where}', pct_rec(w, n - w)
    m = re.match(r'^(\S+) has .*? (\d+) straight', x)
    if m:   # a streak
        return f'{team} {what} streak', f'{m.group(2)} straight'
    m = re.match(r'^(.*?),? (?:is )?(\d+)-(\d+) \((\d+)%\) this season\.$', x)
    if m:   # a league trend
        what = re.sub(r' have (?:gone (Over|Under)|ended (tied))', lambda y: ', ' + (y.group(1) or y.group(2)), m.group(1))
        return f'League: {what[:1].lower() + what[1:]}', pct_rec(int(m.group(2)), int(m.group(3)))
    m = re.match(r'^League-wide, (.*?) have hit (\d+)% (?:over the last (\d+) days|last week), against (\d+)% on the season', x)
    if m:   # Due
        span = f'last {m.group(3)} days' if m.group(3) else 'last week'
        return f'League {m.group(1)}, {span}', f'{m.group(2)}% vs {m.group(4)}% season'
    # numbers only, never the sentence's last period ("58.5." showed "vs 58.5.", Chris Dec 9)
    m = re.match(r'^Season scoring averages project (\d+(?:\.\d+)?)(?: in the (.+?))?, against a total of (\d+(?:\.\d+)?)', x)
    if m:   # the projection
        return f'Projected {seg_of(x) + " " if seg_of(x) else ""}total', f'{m.group(1)} vs {m.group(3)}'
    m = re.match(r'^With (.+?) in goal, (\S+) is (\d+)-(\d+) in (.+)\.$', x)
    if m:   # the goalie
        return f'{m.group(2)} {seg_of(x)} with {m.group(1)}'.replace('  ', ' '), pct_rec(int(m.group(3)), int(m.group(4)))
    return None


def stat_block(sport, p, lead):
    xs = reasons_of(p)
    xs = [x for x in xs if of_kind(x, lead)] + [x for x in xs if not of_kind(x, lead)]
    rows = ''
    for x in xs:
        x = plain(picks_v2.line_words(x, sport.key))
        r = stat_row(x, sport.key)
        rows += (f'<div class="pk-row"><span class="pk-k">{esc(r[0])}</span><span class="pk-v">{esc(r[1])}</span></div>' if r
                 else f'<div class="pk-row pk-row-full">{numbers(esc(x))}</div>')
    return f'<div class="pk-stats">{rows}</div>'


def card(sport, p, root, lead=None, hidden=False, view='all'):
    g = {'away': p['away'], 'home': p['home']}
    team = lambda s: f'{sport.badge(g[s], 18, root)}<span>{esc(sport.code(g[s]))}</span>'
    tags = narratives(p)
    lead = lead if lead in tags else (tags[0] if tags else None)
    order = [lead] + [t for t in tags if t != lead] if lead else tags
    # the badges show in the Stacked section only: a play's 4+ narratives in an even grid; under
    # Over, Hot and the rest a card shows no badges (Chris, Dec 1)
    nar = ''.join(f'<span class="pk-n">{THEME_ICON.get(t, "")} {esc(t)}</span>' for t in order if t != 'Stacked')
    body_lead = next((t for t in order if t != 'Stacked'), lead)
    # Guest / Free / Premium (Chris, Dec 1): the pick, line, price and stats stay out of the
    # page; assets/access.js puts them in from picks/cards.json for the cards the visitor's
    # state unlocks. A locked card keeps its game, time and narrative badges.
    # the ids say nothing about the pick (a pick's own id names its side and market)
    pid = hashlib.sha1(p['id'].encode('utf-8')).hexdigest()[:12]
    key = hashlib.sha1(f"{p['id']}|{body_lead}".encode('utf-8')).hexdigest()[:12]
    # Line Check (Chris, Dec 9): in the unlocked body only, so a locked card never shows its side
    lc = front.lc_attr(sport, p.get('game'), p.get('seg'), p.get('mkt'), side=p.get('sel'),
                       bet={'hi': 'over', 'lo': 'under'}.get(p.get('sel')) if p.get('mkt') == 'total' else None)
    body = (f'<p class="pk-pick"{lc}>{esc(picks_v2.line_words(p["pick"], sport.key))} <span class="pk-price">{esc(price_txt(p["price"]))}</span></p>'
            f'{stat_block(sport, p, body_lead)}')
    PREMIUM_BODIES[key] = body
    prem = p['id'] not in free_ids()
    if not prem:
        BODIES[key] = body
    badges = (f'<div class="pk-nar" aria-label="Narratives">{nar}</div>' if lead == 'Stacked'
              else f'<div class="pk-nar pk-nar-lock" aria-label="Narratives">{nar}</div>')
    import bettor_types   # persona icons (Chris, Dec 15): All and Stacked only; inside a persona the card shows none
    pers = personas(p)
    if pers and view in ('all', 'stacked'):
        badges += ('<div class="pk-per" aria-label="Personas">' + ''.join(
            f'<span class="pk-pt" title="{esc(bettor_types.BY[k][1])}" aria-label="{esc(bettor_types.BY[k][1])}">{bettor_types.icon(k, "pk-pic")}</span>'
            for k in pers) + '</div>')
    stk = stacked(p) and view == 'stacked'   # the Stacked look only under the Stacked pill (Chris, Dec 15)
    stk_mark = (f'<span class="pk-sti" title="Stacked" aria-label="Stacked">{bettor_types.stack_icon("pk-pic")}</span>'
                if view in ('all', 'stacked') and stacked(p) else '')   # under All: the Stacked icon top left; under Stacked it shows in List (Dec 22)
    band = (f'<div class="pk-stk">{bettor_types.stack_icon()}<span class="pk-stk-t">Stacked</span>'
            f'<span class="pk-stk-s">{len(pers)} personas + the move</span></div>') if stk else ''
    return (f'<div class="st-card pk-card{" pk-stacked" if stk else ""}"{" hidden" if hidden else ""}{" data-pk-prem" if prem else ""} data-per="{" ".join(pers + (["stacked"] if stk else []))}" data-pk-id="{pid}" data-sp="{esc(getattr(sport, "label", "") or "")}" data-seg="{esc(p.get("seg") or "")}" data-mk="{esc(p.get("mkt") or "")}">'
            f'{band}<div class="pk-top"><span class="pk-game">{stk_mark}{team("away")}<span class="pk-at">@</span>{team("home")}</span>'
            f'<span class="pk-time">{esc(when(p, sport.weekly))}</span></div>'
            f'{badges}<div class="pk-slot" data-pk-slot data-pk-key="{esc(key)}"></div>'
            '</div>')


BODIES = {}   # card key -> the card's pick, price and stats (picks/cards.json)
PREMIUM_BODIES = {}   # every card's (the private repo's picks/cards.json: Premium lockdown, Dec 11)
FREE_PER_SPORT = 3    # config/access.json sport.picks Free count (Chris, Dec 15: 4 -> 3, the Trends rule): these picks' bodies stay public
_FREE = None


def free_ids():
    """The picks whose bodies stay public (Chris's Dec 4 "A": fixed free cards): each sport's first
    FREE_PER_SPORT of today's leans, strongest first (todays' order). Every other card is Premium:
    its body comes only from the Worker, for a Premium or Comp member."""
    global _FREE
    if _FREE is None:
        try:
            with open(picks_v2.log_path(), encoding='utf-8') as f:
                log = json.load(f)
        except (OSError, ValueError):
            log = {}
        _FREE = {p['id'] for xs in todays(log, datetime.now(timezone.utc)).values() for p in xs[:FREE_PER_SPORT]}
    return _FREE


def save_bodies(root):
    """picks/cards.json: today's cards' picks, prices and stats, for assets/access.js.
    Test mode: a public file; with real accounts this comes from an endpoint that checks
    the visitor's plan."""
    import json
    path = os.path.join(root, 'picks', 'cards.json')
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(BODIES, f, ensure_ascii=False, separators=(',', ':'), sort_keys=True)
    private = os.path.join(root, 'premium', 'picks', 'cards.json')   # every card's, for the Worker (Dec 11)
    if os.path.isdir(os.path.join(root, 'premium')):
        os.makedirs(os.path.dirname(private), exist_ok=True)
        with open(private, 'w', encoding='utf-8', newline='\n') as f:
            json.dump(PREMIUM_BODIES, f, ensure_ascii=False, separators=(',', ':'), sort_keys=True)


def sport_body(sport, leans, root='../../', now_utc=None):
    """/{sport}/picks/: All | Segment, then the Segment and Market pills (Segment mode),
    the theme pills with their counts (one theme at a time), then its leans (3, then More).
    Like the Trends pills, without Sort or Home / Away (Chris, Dec 1)."""
    if not leans:
        return f'<div class="pk"><p class="fr-empty">No {esc(sport.label)} leans for {"this week" if sport.weekly else "today"} yet.</p></div>'
    # each narrative: its strongest leans (Stacked first, then the most points), up to per_theme
    now_utc = now_utc or datetime.now(timezone.utc)
    # games still to start first, so the cap keeps them over ones already played
    import bettor_types   # Bet by persona (Chris, Dec 15): Stacked, All, then the seven personas
    rank = lambda p: (started(p, now_utc), not stacked(p), -p['net'], p['id'])
    groups = [('stacked', 'Stacked', bettor_types.stack_icon(), [p for p in leans if stacked(p)]),
              ('all', 'All', '', list(leans))]
    groups += [(k, n, bettor_types.icon(k, 'pk-pic'), [p for p in leans if k in personas(p)]) for k, n, *_ in bettor_types.PERSONAS]
    themes = [(k, n, ic, sorted(xs, key=rank)) for k, n, ic, xs in groups]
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
    pills = row('theme', [(k, f'{ic}<span class="pk-pn">{esc(n)}</span><span class="mt-n" hidden></span>',
                           (' data-stk' if k == 'stacked' else '') + ('' if k == 'all' else f' title="{esc(n)}" aria-label="{esc(n)}"')) for k, n, ic, xs in themes],
                'all', 'Bet by persona')
    secs = ''
    for k, n, ic, xs in themes:
        cards = ''.join(card(sport, p, root, lead=persona_lead(k, p), view=k if k in ('all', 'stacked') else 'persona') for p in xs)
        d = (theme_def('Stacked', sport.key) if k == 'stacked' else 'Every play today, Stacked first.' if k == 'all'
             else f"{bettor_types.BY[k][2]} {bettor_types.BY[k][3]}.")
        # an info circle beside the heading instead of a line under it, no Show all: All is up top (Chris, Dec 15, evening)
        tip = front.info_tip(n, esc(bettor_types.TIPS.get(k, d))) if k != 'all' else ''
        title = '' if k == 'all' else f'<h2 class="pk-th">{ic}{esc(n)}{"" if k == "stacked" else " plays"}{tip}</h2>'
        dline = ''
        secs += (f'<section class="pk-theme{" pk-theme-stk" if k == "stacked" else ""}" data-theme="{k}">{title}'
                 f'{dline}<div class="tr-cards pk-cards" data-acc-sport="{esc(sports.seo_name(sport.sp))}">{cards}</div>'
                 f'<button type="button" class="tr-more" data-pk-more hidden>More</button></section>')
    return (f'<div class="pk" id="pk" data-pk-src="{root}picks/cards.json" data-pk-step="{STEP}" data-pk-mode="all" data-pk-seg="{esc(segs[0])}" data-pk-mkt="" data-pk-theme="all">'
            f'<div class="tr-filters pk-filters">{mode}<div class="pk-segrows" hidden>{segrow}{mkrow}</div><p class="pk-plab">Bet by persona <a href="#bettor-types" class="pk-what">What\'s this?</a></p>{pills}</div>'
            f'{secs}<p class="fr-empty pk-none" hidden>No leans here.</p></div>{PICKS_JS}')


def row_lead(t, p):
    """A row's card (the index, home and the Arenas) shows no badges: Stacked leads with the
    pick's own first narrative (badges stay in a sport page's Stacked section; Chris, Dec 2)."""
    return t if t != 'Stacked' else (tags_of(p) or [t])[0]


def index_leans(leans, now_utc=None):
    """The index's leans for a sport (Chris, Dec 1): [(narrative, lean)], the strongest lean
    (Stacked first) from each of the first 3 narratives that have one, never two from the
    same game (so never the same team)."""
    now_utc = now_utc or datetime.now(timezone.utc)
    out, teams = [], set()
    ahead = sorted([p for p in leans if not started(p, now_utc)], key=lambda p: (not stacked(p), -p['net'], p['id']))
    for t, _ in THEMES:
        p = next((p for p in ahead if t in narratives(p) and p['away'] not in teams and p['home'] not in teams), None)
        if p:
            out.append((t, p))
            teams |= {p['away'], p['home']}
        if len(out) == INDEX_LEANS:
            return out
    # fewer than 3 still to start: the latest games already under way fill in, so the
    # index keeps 3 until the day flips (Chris, Dec 1: "10:00, 10:30, 11:00")
    for p in sorted([p for p in leans if started(p, now_utc)], key=lambda p: (p.get('start') or '', p['id']), reverse=True):
        if p['away'] not in teams and p['home'] not in teams and narratives(p):
            out.append((narratives(p)[0], p))
            teams |= {p['away'], p['home']}
            if len(out) == INDEX_LEANS:
                break
    return out


def index_body(S, leans, now_utc, root='../'):
    """/picks/: per sport, one lean from each of its first 3 themes, then More {Sport} Picks."""
    out = ''
    for sport in S.values():
        xs = sorted(index_leans(leans.get(sport.key) or [], now_utc), key=lambda x: (x[1].get('start') or '', x[1]['id']))
        inner = (f'<div class="tr-cards pk-cards" data-acc-sport="{esc(sports.seo_name(sport.sp))}">{"".join(card(sport, p, root, lead=row_lead(t, p)) for t, p in xs)}</div>' if xs
                 else f'<p class="fr-empty">No {esc(sport.label)} leans for {"this week" if sport.weekly else "today"} yet.</p>')
        out += front.index_section(sport, inner, f'{root}{sports.picks_path(sport.sp).lstrip("/")}', f'More {esc(sport.label)} Picks')
    day = front.index_day(now_utc)
    return (f'<div class="ix" id="ix-top" data-pk-src="{root}picks/cards.json">{IX_PER_BAR}<div class="ix-head"><h1>{esc(sports.CROSS_WORDS)} Picks &amp; Predictions</h1><span class="sl-date">{esc(front.day_label(day))}</span>{front.ix_sub("picks")}</div>'
            f'{out}</div>')


# All | Segment, then Segment and Market (Segment mode), then the theme pills (counts for
# the leans in view; one theme at a time); the theme shows 3 cards, More shows 3 more
IX_PER_BAR = '<div class="pk-perbar" id="pkPerBar" hidden><span class="pk-perbar-t"></span><a href="#" class="pk-showall" data-ix-all>Show all</a></div>'
IX_PER_JS = """<script>(function(){var ix=document.getElementById('ix-top');if(!ix||document.querySelector('.pk[data-pk-step]'))return;
var bar=document.getElementById('pkPerBar');function show(k,name){ix.querySelectorAll('.pk-card').forEach(function(c){c.classList.toggle('pk-hid',!!k&&(' '+(c.getAttribute('data-per')||'')+' ').indexOf(' '+k+' ')===-1);});
ix.querySelectorAll('.ix-sec,section').forEach(function(s){var cs=s.querySelectorAll('.pk-card');if(!cs.length)return;var any=false;cs.forEach(function(c){if(!c.classList.contains('pk-hid'))any=true;});s.classList.toggle('pk-hid',!!k&&!any);});
bar.hidden=!k;if(k){bar.querySelector('.pk-perbar-t').textContent='Showing '+name+' plays';bar.scrollIntoView({behavior:'smooth',block:'start'});}}
window.rtybPersona=function(k){var n={stacked:'Stacked'}[k]||k.charAt(0).toUpperCase()+k.slice(1);show(k,n);};
bar.querySelector('[data-ix-all]').addEventListener('click',function(e){e.preventDefault();show('');});})();</script>"""
PICKS_JS = """<script>(function(){
var box=document.querySelector('.pk[data-pk-step]');if(!box)return;var step=+box.getAttribute('data-pk-step')||3,shown={};
function at(f){return box.getAttribute('data-pk-'+f);}
function apply(){var mode=at('mode'),seg=at('seg');box.querySelector('.pk-segrows').hidden=mode!=='seg';
var first=null,keep=false;box.querySelectorAll('[data-pkf="mkt"] [data-v]').forEach(function(b){var on=(' '+b.getAttribute('data-segs')+' ').indexOf(' '+seg+' ')!==-1;b.hidden=!on;if(on&&!first)first=b.getAttribute('data-v');if(on&&b.getAttribute('data-v')===at('mkt'))keep=true;});
if(!keep)box.setAttribute('data-pk-mkt',first||'');var mkt=at('mkt');
function inView(c){return mode==='all'||(c.getAttribute('data-seg')===seg&&c.getAttribute('data-mk')===mkt);}
var counts={},any=0;box.querySelectorAll('.pk-theme').forEach(function(s){var n=0;s.querySelectorAll('.pk-card').forEach(function(c){if(inView(c))n++;});counts[s.getAttribute('data-theme')]=n;});
var th=at('theme');if(!counts[th]){th=Object.keys(counts).filter(function(k){return counts[k];})[0]||'';box.setAttribute('data-pk-theme',th);}
box.querySelectorAll('[data-pkf="theme"] [data-v]').forEach(function(b){var v=b.getAttribute('data-v');b.disabled=!counts[v];b.classList.toggle('pk-off',!counts[v]);});
box.querySelectorAll('[data-pkf]').forEach(function(r){var cur=at(r.getAttribute('data-pkf'));r.querySelectorAll('[data-v]').forEach(function(x){x.setAttribute('aria-pressed',String(x.getAttribute('data-v')===cur));});});
box.querySelectorAll('.pk-theme').forEach(function(s){var t=s.getAttribute('data-theme'),lim=shown[t]||step,n=0;
s.hidden=!counts[t]||th!==t;if(!s.hidden)any++;
s.querySelectorAll('.pk-card').forEach(function(c){var on=inView(c);if(on)n++;c.hidden=!on||n>lim;});
s.querySelector('[data-pk-more]').hidden=n<=lim;});
box.querySelector('.pk-none').hidden=any>0;}
box.addEventListener('click',function(e){if(e.target.closest('[data-pk-all]')){e.preventDefault();box.setAttribute('data-pk-theme','all');shown={};apply();return;}var t=e.target.closest('[data-pkf] [data-v],[data-pk-more]');if(!t)return;
if(t.hasAttribute('data-pk-more')){var s=t.closest('.pk-theme').getAttribute('data-theme');shown[s]=(shown[s]||step)+step;}
else{box.setAttribute('data-pk-'+t.parentNode.getAttribute('data-pkf'),t.getAttribute('data-v'));shown={};}apply();});
window.rtybPersona=function(k){box.setAttribute('data-pk-theme',k);shown={};apply();box.scrollIntoView({behavior:'smooth',block:'start'});};
apply();})();</script>"""
