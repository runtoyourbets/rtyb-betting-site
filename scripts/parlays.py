"""
Parlays (Chris, Dec 17; plan: the "Parlays plan" doc and the canvas boards ParlaysHub / ParlaysPlan): today's parlays built
from our own picks, inside the Picks family (Picks | Parlays | Best Bets), one sport first: the NBA.

  /{sport}/parlays/   today's parlays: Solid 2 (free), Chalk, Same-game, Smart Lotto, Round Robin (Premium stand-ins,
                      filled for Premium members from the private bundle, like matchup and team pages)

Legs: only today's picks (picks_pages.todays) and the day's live Best Bets, games not started, one leg per game (but
Same-game), no leg worse than -250, a pick in at most 2 parlays. Order (Chris, Dec 17: "push the best bets, but lead with
first segments, then team totals, then games"): a Best Bets bet first, then 1st segments, team totals, the full game;
inside each, Stacked, then the most personas, then the pick's net. Same-game runs in the NBA too (Chris: "some users
don't care about edges"), labeled as not a proven pairing there. No records on the site (Chris, Dec 17): the cards
are kept in premium/parlays/ for grading in the background. Titles carry "combo" as a second word (Chris, Dec 17:
prediction markets call parlays combos).
"""
import hashlib
import html
import itertools
import json
import os
from datetime import datetime, timezone

import front
import sports

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SPORTS = tuple(sp['key'] for sp in sports.SPORTS)   # every sport (Chris, Dec 17, night: "build this out for all sports")
STORE = os.path.join(ROOT, 'premium', 'parlays')   # private repo: every card, for grading
HUB = 'parlays/'
MAX_MINUS = -250
MAX_USES = 2
BIG_SLATE = 8          # 8+ games in a set: up to 3 Anchors and 2 Trifectas, no leg twice inside a type
TEN_X = 1000           # the 10xer pays at least +1000 (10 times the stake in profit)
SEG_RANK = {'1q': 0, '1h': 0, '1p': 0, '1i': 0, 'f5': 0, 'game': 2, '2h': 3}
SEG_CHIP = {'1q': '1Q', '1h': '1H', '2h': '2H', '1p': '1P', 'f5': 'F5', '1i': '1st Inn', 'game': 'Game'}
# The five parlay bettors (Chris, Dec 17, night: Anchor, Trifecta, 10xer, Wheel, Game Script)
# (key, name, legs, one line, the persona-style write-up, how we build it)
TYPES = [
    ('anchor', 'Anchor', 'Two-Team Parlay', 'Cash more than you swing.',
     "The Anchor Bettor wants to cash. Two of the strongest plays on the board, the ones with the best shot to win, and "
     "laying chalk doesn't bother you. The payout is the smallest of the five, and that's the trade: this is the ticket "
     "that holds the bankroll steady while the bigger ones swing.",
     'Our two highest-rated plays from two different games. Favorites are fine.'),
    ('trifecta', 'Trifecta', 'Three-Team Parlay', 'A little more payout, spread across the night.',
     "The Trifecta Bettor wants a little more on the ticket and something to sweat all night. Three plays from three "
     "different games, spread across the segments and the clock: an early 1st quarter, a 1st half, a late full game. "
     "One loss kills it, so every leg still has to be one you'd bet on its own.",
     'Three games, mixed segments and start times where the slate allows.'),
    ('10xer', '10xer', 'Four-Team Parlay', 'Four legs, built to pay 10 times the stake or more.',
     "The 10xer Bettor is swinging for the number. Four plays, priced so the ticket pays at least 10 times what you put "
     "in, leaning on the plus-money spots our trends still back. It hits less than the others, and you know that going "
     "in. Bet it small and let the price do the work.",
     'Four games, plus-money plays first, priced at +1000 or more.'),
    ('wheel', 'Wheel', 'Round Robin', 'Spread the buffet: every combo of five plays.',
     "The Wheel Bettor takes a little of everything. Five plays, and every 2, 3, 4 and 5-leg parlay inside them: 26 "
     "tickets. Miss a leg and the combos without it still cash. It costs 26 units at 1 unit a ticket, so it's a bigger "
     "outlay for a softer landing. Sportsbooks call it a round robin.",
     'Five games: ten 2-leg, ten 3-leg, five 4-leg and one 5-leg ticket.'),
    ('script', 'Game Script', 'Same-Game Parlay', 'Bet how one game plays out.',
     "The Game Script Bettor sees how one game goes before it starts. A fast start from the favorite and the Over, or a "
     "slog where the dog hangs around and it stays Under. A side and a total from the same game and segment that tell "
     "one story. Built on the story, not a tested edge, and books price same-game parlays lower because the legs move together.",
     'A side and a total from one game and segment that point the same way.'),
]
TYPE = {t[0]: t for t in TYPES}
# Each kind's icon (Chris, Dec 18: an anchor, a triangle, a rocket, a five-piece wheel, a film clapper), line icons like the
# personas'; colored by --pl-c (template.html .pl-ic: Anchor purple, Trifecta green, 10xer gold, Wheel --pl-wheel, Game Script orange)
ICON_PATHS = {
    'anchor': '<circle cx="12" cy="5" r="3"/><path d="M12 22V8M5 12H2a10 10 0 0 0 20 0h-3"/>',
    'trifecta': '<path d="M12 3.5 21 19.5H3z"/>',
    '10xer': ('<path d="M4.5 16.5c-1.5 1.26-2 5-2 5s3.74-.5 5-2c.71-.84.7-2.13-.09-2.91a2.18 2.18 0 0 0-2.91-.09z"/>'
              '<path d="m12 15-3-3a22 22 0 0 1 2-3.95A12.88 12.88 0 0 1 22 2c0 2.72-.78 7.5-6 11a22.35 22.35 0 0 1-4 2z"/>'
              '<path d="M9 12H4s.55-3.03 2-4c1.62-1.08 5 0 5 0M12 15v5s3.03-.55 4-2c1.08-1.62 0-5 0-5"/>'),
    'wheel': ('<path stroke-width="1.8" d="M12.76 10.95L13.06 2.35A8.6 8.6 0 0 1 20.85 8.01ZM13.24 12.40L21.50 10.03A8.6 8.6 0 0 1 18.53 19.18Z'
              'M12.00 13.30L16.81 20.43A8.6 8.6 0 0 1 7.19 20.43ZM10.76 12.40L5.47 19.18A8.6 8.6 0 0 1 2.50 10.03Z'
              'M11.24 10.95L3.15 8.01A8.6 8.6 0 0 1 10.94 2.35Z"/>'),
    'script': '<path d="M20.2 6 3 11l-.9-2.4c-.3-1.1.3-2.2 1.3-2.5l13.5-4c1.1-.3 2.2.3 2.5 1.3ZM6.2 5.3l3.1 3.9M12.4 3.4l3.1 4M3 11h18v8a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2Z"/>',
}


def icon(k, cls='pl-ic'):
    """The kind's icon in a span that carries its color (data-plk)."""
    return (f'<span class="{cls}" data-plk="{k}" aria-hidden="true"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" '
            f'stroke-width="2" stroke-linecap="round" stroke-linejoin="round">{ICON_PATHS[k]}</svg></span>')


def an(lab):
    """"an NBA", "an NHL", "a WNBA", "a College Basketball" (Chris, Dec 18)."""
    return 'an' if lab[:1] in 'AEFHILMNORSX' and lab.split()[0].isupper() else 'a'

REG = {}               # sport key -> sport object, for multi-sport legs read back from the store
esc = html.escape


class Empty:
    """A sport with no picks loaded (off-season): enough for the page's text."""
    def __init__(self, sp):
        self.sp, self.key = sp, sp['key']

    def code(self, slug):
        return str(slug).upper()[:4]

    def team(self, slug):
        return {}


def dec(p):
    return 1 + (p / 100 if p > 0 else 100 / -p)


def american(d):
    return round((d - 1) * 100) if d >= 2 else round(-100 / (d - 1))


def fmt_price(p):
    return f'+{p}' if p > 0 else str(p)


def chance(p):
    """The leg's win chance from its price, the books' margin taken out (about 4.5%)."""
    imp = 100 / (p + 100) if p > 0 else -p / (-p + 100)
    return imp / 1.045


def code(sport, slug):
    try:
        return sport.code(slug)
    except Exception:   # noqa: BLE001
        return str(slug).upper()[:4]


def leg_of_pick(sport, p, bb_keys):
    price = p.get('price')
    if not isinstance(price, (int, float)) or price < MAX_MINUS:
        return None
    if p.get('mkt') == 'ml3':   # no 3-way tie in a parlay (Chris, Dec 18: a long shot dressed as a pick)
        return None
    against = {(g, sg, mk) for g, sg, mk, _ in bb_keys}
    if (str(p['game']), p.get('seg'), p.get('mkt')) in against and (str(p['game']), p.get('seg'), p.get('mkt'), p.get('sel')) not in bb_keys:
        return None   # a live Best Bet's other side never rides in a parlay (Chris, Dec 18)
    import picks_pages
    side = p.get('sel') if p.get('sel') in ('away', 'home') else None
    who = code(sport, p[side]) if side else f"{code(sport, p['away'])} @ {code(sport, p['home'])}"
    mkt = p.get('mkt')
    # "TOR +0.5", "SAC @ OKC Over 109.5", "TOR ML", "BOS TT Over 58.5": the segment sits on its own chip
    words = [w for w in str(p.get('pick') or '').split() if w.upper() not in ('1Q', '1H', '1P', '2H', 'GAME', 'SPREAD', 'PUCK', 'RUN', 'LINE', who.upper())]
    if mkt == 'ml':
        words = ['ML']
    line = p.get('line')
    fav = (mkt == 'ml' and price < 0) or (mkt == 'ats' and isinstance(line, (int, float)) and line < 0)
    return {'id': p['id'], 'game': str(p['game']), 'seg': p.get('seg'), 'mkt': mkt, 'sel': p.get('sel'), 'side': side,
            'price': int(price), 'start': p.get('start') or '', 'away': p['away'], 'home': p['home'],
            'label': f"{who} {' '.join(words)}".strip(), 'fav': fav, 'why': (p.get('says') or [''])[0],
            'bb': (str(p['game']), p.get('seg'), mkt, p.get('sel')) in bb_keys, 'stacked': picks_pages.stacked(p),
            'per': len(picks_pages.personas(p)), 'pers': list(picks_pages.personas(p)), 'net': p.get('net') or 0, 'agree': p.get('agree') or 0,
            'says': [str(x) for x in (p.get('says') or [])][:4], 'sport': getattr(sport, 'key', None)}   # the data behind the leg (the Parlay Story editor)


def rank(l):
    seg = 1 if l['mkt'] == 'tt' else SEG_RANK.get(l['seg'], 2)
    return (not l['bb'], seg, not l['stacked'], -l['per'], -l['net'], -l['agree'], l['start'], l['id'])


def price_of(legs):
    d = 1.0
    for l in legs:
        d *= dec(l['price'])
    return american(d)


def hit_of(legs):
    x = 1.0
    for l in legs:
        x *= chance(l['price'])
    return x


def distinct(legs, n, uses, ok=lambda l: True):
    out, games = [], set()
    for l in legs:
        if l['game'] in games or uses.get(l['id'], 0) >= MAX_USES or not ok(l):
            continue
        out.append(l)
        games.add(l['game'])
        if len(out) == n:
            break
    return out


def best_combo(pool, sizes, lo, hi, target):
    """The strongest combo (pool order) whose price lands in [lo, hi]; else the one nearest the target."""
    best, near = None, None
    for n in sizes:
        for c in itertools.combinations(pool, n):
            if len({l['game'] for l in c}) < n:
                continue
            p = price_of(c)
            if lo <= p <= hi:
                return list(c)
            if near is None or abs(p - target) < abs(price_of(near) - target):
                near = c
    return list(near) if near else best


def spread_out(legs, n, uses, mine):
    """The Trifecta: n games, a new segment and a new start time with each leg where the slate has them."""
    out, games, segs, starts = [], set(), set(), set()
    for strict in (2, 1, 0):
        for l in legs:
            if len(out) == n:
                break
            if l in out or l['game'] in games or uses.get(l['id'], 0) >= MAX_USES or l['id'] in mine:
                continue
            if strict >= 1 and l['seg'] in segs:
                continue
            if strict == 2 and l['start'][:16] in starts:
                continue
            out.append(l)
            games.add(l['game']); segs.add(l['seg']); starts.add(l['start'][:16])
    return out if len(out) == n else []


def ten_x(legs, uses, mine):
    """The 10xer: the strongest 4 games (plus money first) that pay +1000 or more."""
    pool = [l for l in legs if uses.get(l['id'], 0) < MAX_USES and l['id'] not in mine]
    pool = sorted(pool, key=lambda l: (l['price'] < 0, uses.get(l['id'], 0)))[:12]
    for c in itertools.combinations(pool, 4):
        if len({l['game'] for l in c}) == 4 and price_of(c) >= TEN_X:
            return list(c)
    return []


def scripts_of(legs, uses):
    pairs = []
    for a, b in itertools.combinations(legs, 2):
        if a['game'] != b['game'] or a['seg'] != b['seg']:
            continue
        side, tot = (a, b) if a['mkt'] in ('ats', 'ml') and b['mkt'] == 'total' else (b, a) if b['mkt'] in ('ats', 'ml') and a['mkt'] == 'total' else (None, None)
        if not side or uses.get(side['id'], 0) >= MAX_USES or uses.get(tot['id'], 0) >= MAX_USES:
            continue
        fav = side.get('fav') or side['price'] < 0
        script = (fav and tot['sel'] == 'hi') or (not fav and tot['sel'] == 'lo')
        pairs.append((not script, rank(side), side, tot))
    pairs.sort(key=lambda x: (x[0], x[1]))
    return [[x[2], x[3]] for x in pairs]


def build(legs, per=None):
    """{type: [card, ...]} from the ranked legs. Default: one of each; on a big slate (8+ games) up to 3 Anchors and 2
    Trifectas. per {type: n}: up to n of each, round by round (the multi-sport parlays: 3 of each, Chris Dec 18)."""
    uses, cards = {}, {}
    big = len({l['game'] for l in legs}) >= BIG_SLATE

    def take(t, ls, **extra):
        if not ls:
            return False
        for l in ls:
            uses[l['id']] = uses.get(l['id'], 0) + 1
        cards.setdefault(t, []).append(dict({'type': t, 'legs': ls, 'price': price_of(ls), 'hit': round(hit_of(ls), 4)}, **extra))
        return True

    def mine(t):
        return {l['id'] for c in cards.get(t, []) for l in c['legs']}

    def anchor():
        ls = [l for l in legs if l['id'] not in mine('anchor')]
        return take('anchor', distinct(ls, 2, uses) if len({l['game'] for l in ls}) >= 2 else [])

    def script():
        used = mine('script')
        sc = [p for p in scripts_of(legs, uses) if not any(l['id'] in used for l in p)]
        return take('script', sc[0], tested=False) if sc else False

    def wheel():
        five = distinct([l for l in legs if l['id'] not in mine('wheel')], 5, uses)
        return take('wheel', five, rr=round_robin(five)) if len(five) == 5 else False

    if per:
        for r in range(max(per.values())):
            for t, go in (('script', script), ('anchor', anchor),
                          ('trifecta', lambda: take('trifecta', spread_out(legs, 3, uses, mine('trifecta')))),
                          ('10xer', lambda: take('10xer', ten_x(legs, uses, mine('10xer')))), ('wheel', wheel)):
                if r < per.get(t, 0) and len(cards.get(t, [])) == r:
                    go()
        return cards
    # one of each first (Game Script first: a same-game pair is rare), then a big slate's extra Anchors and Trifectas
    script()
    anchor()
    take('trifecta', spread_out(legs, 3, uses, mine('trifecta')))
    take('10xer', ten_x(legs, uses, mine('10xer')))
    wheel()
    if big:
        for _ in range(2):
            if not anchor():
                break
        take('trifecta', spread_out(legs, 3, uses, mine('trifecta')))
    return cards


MULTI_PER = {t: 3 for t in ('anchor', 'trifecta', '10xer', 'wheel', 'script')}   # 3 of each, side by side (Chris, Dec 18)
OPEN = {'sport': (1, 2), 'multi': (1, 2), 'hub': (1, 2)}   # multi: guests 1, free 2 (Chris, Dec 18 pm)   # hub: each sport's few on /parlays/ (Chris, Dec 18)   # (guest, free) cards open (Chris, Dec 18: guests 1, free 2; the hub 2 and 5)


def open_slots(cards, key, day, kind='sport'):
    """{(type, i): 'guest' | 'free'}: the day's random open cards (the same all day: seeded by the day and the page),
    the rest Premium."""
    import random
    slots = [(t, i) for t, *_ in TYPES for i in range(len(cards.get(t) or []))]
    g, f = OPEN[kind]
    pick = random.Random(f'{day}:{key}').sample(slots, min(f, len(slots)))
    return {s: ('guest' if n < g else 'free') for n, s in enumerate(pick)}


def round_robin(legs):
    """26 bets at 1 unit: what comes back if every leg hits, if 4 hit, and if 3 of 5 hit (the strongest)."""
    def won(hits):
        u = 0.0
        for n in (2, 3, 4, 5):
            for c in itertools.combinations(legs, n):
                if all(l['id'] in hits for l in c):
                    d = 1.0
                    for l in c:
                        d *= dec(l['price'])
                    u += d   # the stake back plus the win
        return round(u - 26, 2)
    ids = [l['id'] for l in legs]
    return {'bets': 26, 'all': won(set(ids)), 'four': won(set(ids[:4])), 'three': won(set(ids[:3])), 'counts': [10, 10, 5, 1]}


def sets_of(legs):
    """[(key, name, ranked legs)]: All, Stacked, then the seven personas (Chris, Dec 17: parlays run beside Picks)."""
    import bettor_types
    out = [('all', 'All', legs), ('stacked', 'Stacked', [l for l in legs if l.get('stacked')])]
    out += [(k, n, [l for l in legs if k in (l.get('pers') or [])]) for k, n, *_ in bettor_types.PERSONAS]
    return out


def legs_today(sport, picks, bb_arts, now_utc):
    stamp = now_utc.strftime('%Y-%m-%dT%H:%M')
    bb_keys = set()
    for a in bb_arts:
        for b in a.get('bets') or []:
            side = b.get('side')
            sel = {'over': 'hi', 'under': 'lo'}.get(side, side)
            bb_keys.add((str(a.get('game')), b.get('seg'), b.get('mk'), sel))
    out = []
    for p in picks:
        if (p.get('start') or '')[:16] <= stamp or p.get('status') not in ('pending', None):
            continue
        l = leg_of_pick(sport, p, bb_keys)
        if l:
            out.append(l)
    return sorted(out, key=rank)


# --------------------------------------------------------------- the page
def logo(sport, slug, root):
    """The team's logo (18px), as on the other cards (Chris, Dec 17: "make sure the cards show logos")."""
    import icons
    try:
        t = sport.team(slug) or {}
    except Exception:   # noqa: BLE001
        t = {}
    if sport.key == 'nhl':
        base = f"{root}assets/logos/{t.get('logo') or code(sport, slug)}_"
        return icons.logo_html(base + 'light.svg', base + 'dark.svg', 18)
    return icons.team_logo(sport.key, slug, 18, root=root) or ''   # t['logo'] is a flag there, not a file


def leg_html(sport, l, root):
    seg = SEG_CHIP.get(l['seg'], (l['seg'] or '').upper())
    star = ''   # no Best Bet tag on parlay legs (Chris, Dec 20); a Best Bets leg still leads the order
    sp = l.get('sport_obj') or REG.get(l.get('sport')) or sport
    lg = logo(sp, l[l['side']], root) if l.get('side') else logo(sp, l['away'], root) + logo(sp, l['home'], root)
    lab = f'<span class="pl-sp">{esc(l["sp_label"])}</span>' if l.get('sp_label') else ''
    return (f'<div class="pl-leg"><span class="pl-seg">{esc(seg)}</span><div class="pl-lp"><span class="pl-lg">{lg}</span>'
            f'{lab}{esc(l["label"])}{star}</div><span class="pl-pr">{esc(fmt_price(l["price"]))}</span></div>')


def win_txt(price):
    return f'Bet $100 to win ${price:,}' if price > 0 else f'Bet $100 to win ${round(10000 / -price):,}'


def head_html(c, tag=''):
    _, name, kind, *_ = TYPE[c['type']]
    t = f'<span class="pl-tag pl-tag-premium">{tag}</span>' if tag else ''   # no Free badge (Chris, Dec 17)
    return f'<div class="pl-h">{icon(c["type"])}<p class="pl-n">{esc(name)} <span class="pl-kind">| {esc(kind)}</span></p>{t}</div>'


def card_html(sport, c, root, free=False, tier=''):
    head = head_html(c)
    if c['type'] == 'wheel':
        rr = c['rr']
        sign = lambda v: ('+' if v > 0 else '') + f'{v:g}u'
        cls = lambda v: 'u-pos2' if v > 0 else 'u-neg2'
        pay = (f'<div class="pl-pay"><b>26 tickets</b><span>1 unit each: ten 2-team, ten 3-team, five 4-team, one 5-team</span></div>'
               f'<p class="pl-rr">All 5 win: <b class="{cls(rr["all"])}">{sign(rr["all"])}</b> &middot; 4 win: '
               f'<b class="{cls(rr.get("four", 0))}">{sign(rr.get("four", 0))}</b> &middot; 3 win: <b class="{cls(rr["three"])}">{sign(rr["three"])}</b></p>')
    else:
        pay = f'<div class="pl-pay"><b>{esc(fmt_price(c["price"]))}</b><span>{win_txt(c["price"])}</span></div>'
    legs = ''.join(leg_html(sport, l, root) for l in c['legs'])
    t = f' data-acc-tier="{tier}"' if tier else ''   # open to guests, or with a free account (access_client gateLists)
    return f'<div class="pl-card st-card" data-pl="{esc(c["type"])}"{t}>{head}{pay}<div class="pl-legs">{legs}</div></div>'


def stub(c):
    return (f'<div class="pl-card st-card pl-locked" data-pl="{esc(c["type"])}">{head_html(c, "Premium")}'
            f'<div class="pl-pay"><b>{esc(fmt_price(c["price"]) if c["type"] != "wheel" else "26 tickets")}</b><span>{len(c["legs"])} legs</span></div>'
            f'<p class="pl-s">Premium members see every leg.</p><a class="btn-primary pl-go" href="__ROOT__/pricing/">Go Premium</a></div>')


def day_word(now_utc):
    d = now_utc.astimezone(front.ET)
    return d.strftime('%A, %b ') + str(d.day)


def tip_span(label, body):
    """An info circle that can sit inside a clickable tile (no button inside a button)."""
    return (f'<span class="info-tip" role="button" tabindex="0" aria-label="About {esc(label)}">i'
            f'<span class="tip-bubble" role="tooltip">{body}</span></span>')


STORY = ('Every parlay bettor wants something different from a ticket. Some want to cash, some want the big number, some '
         'want to sweat one game all night. Nobody builds the same ticket every day, and you don&rsquo;t have to. Whatever '
         'works for you, works for you. Here&rsquo;s each one and how we build it.')


def how_section(root, hub=False):
    """"How Do You Parlay?" (Chris, Dec 18: under the cards, like the Picks page's "What Kind of Bettor Are You?"): a tile
    for each kind (its icon, the one line, Today's parlays: filters the cards up top), then RTYB 101 Read more with the
    five parlay bettors, their icons and how we build each."""
    tiles, intros = '', ''
    for k, name, n, line, long, built in TYPES:
        go = ('' if hub else f'<a class="bt-slink" href="#pl-by" onclick="if(window.rtybParlay){{rtybParlay(\'{k}\');return false}}">'
              f'Today&rsquo;s {esc(name)} parlays &rarr;</a>')
        tiles += (f'<div class="bt-card pl-tcard">{icon(k, "bt-ic pl-tic")}<div class="bt-sbody"><span class="bt-sname">{esc(name)}</span>'
                  f'<span class="bt-sshort">{esc(n)}. {esc(line)}</span>{go}</div></div>')
        intros += (f'<div class="bt-intro">{icon(k, "bt-ic")}<div><h4>{esc(name)} <span class="pl-kind">| {esc(n)}</span></h4>'
                   f'<p>{esc(long)} <b>How we build it:</b> {esc(built)}</p></div></div>')
    more = (f'<a class="bt-guide" href="{root}parlays/parlay-calculator/">Price your own ticket with the parlay calculator &rarr;</a>' if hub else
            f'<a class="bt-guide" href="{root}{HUB}">Today&rsquo;s best multi-sport parlays, the calculators and payout tables &rarr;</a>')
    return (f'<section class="bt pl-bt" id="how-to-parlay"><h2 class="bt-h">How Do You Parlay?</h2>'
            f'<p class="bt-sub">Five ways to build a ticket. Every leg is one of our picks.</p><div class="bt-rest pl-rest">{tiles}</div>'
            f'<details class="bt-how"><summary><span class="bt-101">RTYB 101</span>Read more</summary><p class="bt-story">{STORY}</p>'
            f'<div class="bt-intros">{intros}</div><p class="bt-story">{more}</p></details></section>')


def guide_rows():
    """The five kinds as icon rows (the SEO block's PARLAYS_GUIDE line; the Picks pages' persona rows, .bt-howto)."""
    rows = ''.join(f'<div class="bt-h-row">{icon(k, "bt-ic")}<div class="bt-h-txt"><b>{esc(name)} ({esc(n)})</b>'
                   f'<p>{esc(line)} {esc(built)}</p></div></div>' for k, name, n, line, long, built in TYPES)
    return f'<div class="bt-howto">{rows}</div>'


SOURCE = ('Every leg is one of our picks, and every pick comes from our trends, streaks and data. '
          'It&rsquo;s up to you to fade or follow.')


PL_JS = """<script>(function(){var r=document.getElementById('pl');if(!r)return;var set='all',type='',by='persona';
function show(){r.querySelectorAll('.pl-set').forEach(function(s){var on=s.getAttribute('data-plset')===set;s.hidden=!on;if(!on)return;var n=0;
s.querySelectorAll('.pl-card').forEach(function(c){var ok=!type||c.getAttribute('data-pl')===type;c.hidden=!ok;if(ok)n++;});
var e=s.querySelector('.pl-empty');if(e)e.hidden=n>0;var t=s.querySelector('.pl-tempty');if(t)t.hidden=n>0||!type;if(e&&type)e.hidden=true;});
r.querySelectorAll('[data-plp]').forEach(function(b){b.setAttribute('aria-pressed',b.getAttribute('data-plp')===set?'true':'false');});
r.querySelectorAll('[data-plt]').forEach(function(b){b.setAttribute('aria-pressed',b.getAttribute('data-plt')===type?'true':'false');});
r.querySelectorAll('[data-plby]').forEach(function(b){b.setAttribute('aria-pressed',b.getAttribute('data-plby')===by?'true':'false');});
r.querySelectorAll('[data-plrow]').forEach(function(x){x.hidden=x.getAttribute('data-plrow')!==by;});
r.querySelectorAll('[data-plth]').forEach(function(h){h.hidden=h.getAttribute('data-plth')!==type;});if(type)r.setAttribute('data-pltype',type);else r.removeAttribute('data-pltype');}
function tab(v){by=v;if(v==='persona')type='';else set='all';}
window.rtybParlay=function(k){tab('type');type=k;show();var f=document.getElementById('pl-by');if(f)f.scrollIntoView({behavior:'smooth',block:'start'});};
r.addEventListener('click',function(e){if(e.target.closest('.info-tip'))return;var b=e.target.closest('[data-plby]');if(b){tab(b.getAttribute('data-plby'));show();return;}
var p=e.target.closest('[data-plp]');if(p){if(p.getAttribute('aria-disabled')==='true')return;set=p.getAttribute('data-plp');show();return;}
var t=e.target.closest('[data-plt]');if(t){if(t.getAttribute('aria-disabled')==='true')return;type=t.getAttribute('data-plt');show();}});
show();})();</script>"""


def body(sport, sets, root, now_utc):
    """(public html, {pv: Premium card html}). sets: {set key: {type: [card]}}, All first.
    The page (Chris, Dec 18, like the Picks page): Bet by persona | Bet by parlay type, the cards, How Do You Parlay? with
    its RTYB 101 Read more; the H1's line and the About block (content/seo/{slug}__parlays.md) come from seo_text."""
    import bettor_types
    if 'season_start' in sport.sp and not sports.in_season(sport.sp):   # off-season (Chris, Dec 18): no pills, one line in a larger size
        return (f'<div class="bb-hub pl-page" id="pl"><div class="st-card off-msg"><p>{esc(sports.offseason_line(sport.sp, "Parlays"))}</p></div>'
                f'{how_section(root)}</div>'), {}
    items, secs, pills = {}, '', ''
    lab = sports.seo_name(sport.sp)
    names = [('stacked', 'Stacked', bettor_types.stack_icon()), ('all', 'All', '')] + [
        (k, n, bettor_types.icon(k, 'pk-pic')) for k, n, *_ in bettor_types.PERSONAS]
    import front
    opens = open_slots(sets.get('all') or {}, sport.key, front.index_day(now_utc))   # the day's random open cards (Chris, Dec 18)
    for k, n, ic in names:
        cards = sets.get(k) or {}
        out = []
        for t, *_ in TYPES:
            for i, c in enumerate(cards.get(t) or []):
                tier = opens.get((t, i)) if k == 'all' else None
                real = card_html(sport, c, root, tier=tier or '')
                if tier:
                    out.append(real)
                else:
                    pv = hashlib.sha1(real.encode('utf-8')).hexdigest()[:12]
                    items[pv] = real
                    out.append(stub(c).replace('class="pl-card st-card pl-locked"', f'class="pl-card st-card pl-locked" data-pv="{pv}"', 1))
        empty = not out
        off = ' aria-disabled="true"' if empty and k != 'all' else ''
        ttl = '' if k == 'all' else f' title="{esc(n)}"'
        pills += (f'<button type="button" class="seg-btn{" pl-off" if off else ""}" data-plp="{k}"{off} aria-pressed="{"true" if k == "all" else "false"}"'
                  f'{ttl}>{ic}<span class="pk-pn">{esc(n)}</span></button>')
        # the persona's own header and its definition, as on Picks (Chris, Dec 18)
        tipx = bettor_types.TIPS.get(k) or (bettor_types.BY[k][2] if k in bettor_types.BY else '')
        what = ('' if k == 'all' else f'<h2 class="pk-th pl-th">{ic}{esc(n)} parlays</h2><p class="pl-setd">'
                f'{esc(tipx)} Every leg in these parlays is a {esc(n)} pick, so the whole ticket is built the way a '
                f'{esc(n)} bettor bets.</p>')   # the persona explained (Chris, Dec 18: "explain that a little bit")
        if k == 'all':   # Parlay Type: the type's header and definition; the cards under it drop their own icon and name
            what = ''.join(f'<div class="pl-thead" data-plth="{t}" hidden><h2 class="pk-th pl-th">{icon(t)}{esc(tn)} <span class="pl-kind">| {esc(tk)}</span></h2>'
                           f'<p class="pl-setd">{esc(tl)} {esc(tw)}</p></div>' for t, tn, tk, tl, _st, tw in TYPES)
        msg = (f'No {esc(lab)} parlays yet. They&rsquo;re built from our picks once the lines are posted.' if k == 'all'
               else f'Not enough {esc(n)} plays today for this one. Try All or another persona.')
        secs += (f'<section class="pl-set" data-plset="{k}"{"" if k == "all" else " hidden"}>{what}<div class="pl-grid" data-acc-sport="{esc(lab)}">{"".join(out)}</div>'
                 f'<p class="fr-empty pl-empty"{"" if empty else " hidden"}>{msg}</p>'
                 f'<p class="fr-empty pl-tempty" hidden>None of this kind today. Our picks didn&rsquo;t line up for it.</p></section>')
    have = {t for t in TYPES_KEYS if (sets.get('all') or {}).get(t)}
    tpills = '<button type="button" class="seg-btn" data-plt="" aria-pressed="true"><span class="pk-pn pl-pn">All</span></button>'
    for t, name, *_ in TYPES:
        dis = '' if t in have else ' aria-disabled="true"'
        tpills += (f'<button type="button" class="seg-btn pl-tbtn{"" if t in have else " pl-off"}" data-plt="{t}"{dis} aria-pressed="false" '
                   f'title="{esc(name)}" aria-label="{esc(name)}">{icon(t)}<span class="pk-pn pl-pn">{esc(name)}</span></button>')
    filters = (f'<div class="tr-filters pk-filters pl-filters" id="pl-by"><div class="seg-toggle pl-by" role="group" aria-label="Bet by">'
               f'<button type="button" class="seg-btn" data-plby="persona" aria-pressed="true">Persona</button>'
               f'<button type="button" class="seg-btn" data-plby="type" aria-pressed="false">Parlay Type</button></div>'
               f'<div class="seg-toggle tr-frow" data-plrow="persona" role="group" aria-label="Bet by persona">{pills}</div>'
               f'<div class="seg-toggle tr-frow pl-trow" data-plrow="type" role="group" aria-label="Bet by parlay type" hidden>{tpills}</div></div>')
    return (f'<div class="bb-hub pl-page" id="pl">{free_words(sport, sets.get("all") or {}, opens, now_utc)}{filters}{secs}{how_section(root)}'
            f'</div>{PL_JS}'), items


def free_words(sport, cards, opens, now_utc):
    """Today's free parlay in plain words, in the built page (Chris, Jan 1, SEO plan: search engines and AI tools read
    the words, not the cards): the guest's open card (never the Wheel), its legs and prices and what $100 wins."""
    for (t, i), tier in sorted(opens.items(), key=lambda x: x[1] != 'guest'):
        c = ((cards.get(t) or [])[i:i + 1] or [None])[0]
        if tier != 'guest' or not c or c['type'] == 'wheel':
            continue
        lab = sports.seo_name(sport.sp)
        when = 'This Week' if sport.sp.get('schedule') == 'week' else 'Today'
        _, name, kind, *_ = TYPE[c['type']]
        legs = '; '.join(f'{SEG_CHIP.get(l["seg"], (l["seg"] or "").upper())} {l["label"]} ({fmt_price(l["price"])})' for l in c['legs'])
        return (f'<section class="pl-today"><h2 class="pk-th pl-th">{esc(when)}&rsquo;s Free {esc(lab)} Parlay</h2>'
                f'<p class="pl-setd">{esc(day_word(now_utc))}: the {esc(name)} ({esc(kind)}) at {esc(fmt_price(c["price"]))}. '
                f'{esc(win_txt(c["price"]))}. The legs: {esc(legs)}. Every leg is one of our {esc(lab)} picks; '
                f'it&rsquo;s up to you to fade or follow.</p></section>')
    return ''


TYPES_KEYS = tuple(t[0] for t in TYPES)


def seg_words(sp):
    segs = [x['label'] for x in sp['segments'] if x['key'] != 'game'][:2]
    return ' & '.join(segs) if segs else 'Full Game'


def title(sport, now_utc):
    lab = sports.seo_name(sport.sp)
    when = 'This Week' if sport.sp.get('schedule') == 'week' else f'Today ({day_word(now_utc)})'
    return f"{lab} Parlay Picks & Predictions {when}: {seg_words(sport.sp)} Parlays & Combos | Run To Your Bets"


def desc(sport):
    lab = sports.seo_name(sport.sp)
    return f"Today's {lab} parlay picks: {seg_words(sport.sp)} parlays, a round robin and same-game parlays, built from our {lab} picks. Filter by bettor type."[:165]


def store_path(key, day):
    return os.path.join(STORE, key, f'{day}.json')


def today(sport, picks, bb_arts, now_utc):
    """{set: {type: [card]}} for one sport (premium/parlays/{sport}/{day}.json)."""
    return keep(sport.key, legs_today(sport, picks, bb_arts, now_utc), now_utc)


def multi(per_sport, now_utc):
    """The best multi-sport parlays (the Parlays index): every sport's legs together, ranked the same way; All only."""
    legs = []
    for sport, ls in per_sport:
        REG[sport.key] = sport
        lab = sports.seo_name(sport.sp)
        for l in ls:
            legs.append(dict(l, game=f'{sport.key}:{l["game"]}', sport_obj=sport, sp_label=lab, sport=sport.key))
    legs.sort(key=rank)
    return keep('multi', legs, now_utc, only_all=True)


def keep(key, legs, now_utc, only_all=False):
    """A parlay whose first leg has started keeps its legs as posted; the rest are rebuilt each refresh."""
    day = front.index_day(now_utc)
    path = store_path(key, day)
    old = {}
    try:
        with open(path, encoding='utf-8') as f:
            old = json.load(f).get('sets') or {}
    except (OSError, ValueError):
        pass
    stamp = now_utc.strftime('%Y-%m-%dT%H:%M')
    out = {}
    for k, _, ls in (sets_of(legs)[:1] if only_all else sets_of(legs)):
        fresh = build(ls, MULTI_PER if only_all else None)
        cur = {}
        for t, *_ in TYPES:
            olds = (old.get(k) or {}).get(t) or []
            news = fresh.get(t) or []
            row = []
            for i in range(max(len(olds), len(news))):
                o = olds[i] if i < len(olds) else None
                if o and any((l.get('start') or '')[:16] <= stamp for l in o.get('legs') or []):
                    row.append(o)
                elif i < len(news):
                    row.append(news[i])
            if row:
                cur[t] = row
        if cur:
            out[k] = cur
    if os.path.isdir(os.path.dirname(STORE)):   # the refresh's checkout of the private repo
        os.makedirs(os.path.dirname(path), exist_ok=True)
        slim = json.loads(json.dumps(out, default=lambda o: None))   # sport objects aren't stored
        with open(path, 'w', encoding='utf-8') as f:
            json.dump({'sport': key, 'day': day, 'built': now_utc.strftime('%Y-%m-%dT%H:%MZ'), 'sets': slim}, f, separators=(',', ':'))
    return out
