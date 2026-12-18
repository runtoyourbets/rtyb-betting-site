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
REG = {}               # sport key -> sport object, for multi-sport legs read back from the store
FREE = ('anchor',)     # the first Anchor under All is free; the rest are Premium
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
            'per': len(picks_pages.personas(p)), 'pers': list(picks_pages.personas(p)), 'net': p.get('net') or 0, 'agree': p.get('agree') or 0}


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


def build(legs):
    """{type: [card, ...]} from the ranked legs: one of each; on a big slate (8+ games) up to 3 Anchors and 2 Trifectas."""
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

    # one of each first (Game Script first: a same-game pair is rare), then a big slate's extra Anchors and Trifectas
    sc = scripts_of(legs, uses)
    if sc:
        take('script', sc[0], tested=False)
    anchor()
    take('trifecta', spread_out(legs, 3, uses, mine('trifecta')))
    take('10xer', ten_x(legs, uses, mine('10xer')))
    five = distinct(legs, 5, uses)
    if len(five) == 5:
        take('wheel', five, rr=round_robin(five))
    if big:
        for _ in range(2):
            if not anchor():
                break
        take('trifecta', spread_out(legs, 3, uses, mine('trifecta')))
    return cards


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
    star = ' <span class="pl-bb">Best Bet</span>' if l['bb'] else ''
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
    return f'<div class="pl-h"><p class="pl-n">{esc(name)} <span class="pl-kind">| {esc(kind)}</span></p>{t}</div>'


def card_html(sport, c, root, free=False):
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
    return f'<div class="pl-card st-card" data-pl="{esc(c["type"])}">{head}{pay}<div class="pl-legs">{legs}</div></div>'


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


def how_row(attr='data-plt'):
    """"How do you parlay?": the five parlay bettors as tiles (on a sport page they filter the cards)."""
    tiles = ''
    for k, name, n, line, long, built in TYPES:
        tip = tip_span(name, f'{esc(long)}<br><br><b>How we build it:</b> {esc(built)}')
        a = f' {attr}="{k}" role="button" tabindex="0" aria-pressed="false"' if attr else ''
        tiles += (f'<div class="pl-type st-card"{a}><div class="pl-tt"><span class="pl-tn">{esc(name)}</span>{tip}</div>'
                  f'<span class="pl-cnt">{esc(n)}</span><span class="pl-s">{esc(line)}</span></div>')
    return f'<section class="pl-how"><h2 class="pl-h2">How do you parlay?</h2><div class="pl-types">{tiles}</div></section>'


def guide_html(lab):
    out = '<h2>The five parlay bettors</h2>'
    for k, name, n, line, long, built in TYPES:
        out += f'<h3>{esc(name)} ({esc(n)})</h3><p>{esc(long)}</p><p><b>How we build it:</b> {esc(built)}</p>'
    return out


SOURCE = ('Every leg is one of our picks, and every pick comes from our trends, streaks and data. '
          'It&rsquo;s up to you to fade or follow.')
CAVEAT = ('We know straight bets are the better long-run play: every leg you add gives the book more edge. Parlays are here '
          'because people bet them, so we do the work for you, putting the top plays from each sport together, '
          'plus the best multi-sport parlays on the <a href="__ROOT__/parlays/">Parlays page</a>.')


PL_JS = """<script>(function(){var r=document.getElementById('pl');if(!r)return;var set='all',type='';
function show(){r.querySelectorAll('.pl-set').forEach(function(s){var on=s.getAttribute('data-plset')===set;s.hidden=!on;if(!on)return;var n=0;
s.querySelectorAll('.pl-card').forEach(function(c){var ok=!type||c.getAttribute('data-pl')===type;c.hidden=!ok;if(ok)n++;});
var e=s.querySelector('.pl-empty');if(e)e.hidden=n>0;});
r.querySelectorAll('[data-plp]').forEach(function(b){b.setAttribute('aria-pressed',b.getAttribute('data-plp')===set?'true':'false');});
r.querySelectorAll('[data-plt]').forEach(function(b){b.setAttribute('aria-pressed',b.getAttribute('data-plt')===type?'true':'false');});}
r.addEventListener('click',function(e){if(e.target.closest('.info-tip'))return;var p=e.target.closest('[data-plp]');
if(p){if(p.getAttribute('aria-disabled')==='true')return;set=p.getAttribute('data-plp');show();return;}
var t=e.target.closest('[data-plt]');if(t){var v=t.getAttribute('data-plt');type=type===v?'':v;show();}});
r.addEventListener('keydown',function(e){if(e.key!=='Enter'&&e.key!==' ')return;var t=e.target.closest('[data-plt]');if(t&&!e.target.closest('.info-tip')){e.preventDefault();t.click();}});
show();})();</script>"""


def body(sport, sets, root, now_utc):
    """(public html, {pv: Premium card html}). sets: {set key: {type: [card]}}, All first."""
    import bettor_types
    items, secs, pills = {}, '', ''
    lab = sports.seo_name(sport.sp)
    names = [('stacked', 'Stacked', bettor_types.stack_icon()), ('all', 'All', '')] + [
        (k, n, bettor_types.icon(k, 'pk-pic')) for k, n, *_ in bettor_types.PERSONAS]
    free_done = False
    for k, n, ic in names:
        cards = sets.get(k) or {}
        out = []
        for t, *_ in TYPES:
            for c in cards.get(t) or []:
                free = k == 'all' and t in FREE and not free_done
                real = card_html(sport, c, root, free=free)
                if free:
                    free_done = True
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
        what = ('' if k == 'all' else f'<p class="pl-setd">{esc(bettor_types.BY[k][2]) if k in bettor_types.BY else "Plays that fit 3+ personas and have the move."} '
                f'Every leg below is a {esc(n)} play.</p>')
        msg = (f'No {esc(lab)} parlays yet. They&rsquo;re built from our picks once the lines are posted.' if k == 'all'
               else f'Not enough {esc(n)} plays tonight for this one. Try All or another persona.')
        secs += (f'<section class="pl-set" data-plset="{k}"{"" if k == "all" else " hidden"}>{what}<div class="pl-grid">{"".join(out)}</div>'
                 f'<p class="fr-empty pl-empty"{"" if empty else " hidden"}>{msg}</p></section>')
    filters = (f'<div class="tr-filters pk-filters pl-filters"><p class="pk-plab">Bet by persona</p>'
               f'<div class="seg-toggle tr-frow" role="group" aria-label="Bet by persona">{pills}</div></div>')
    about = (f'<section class="bb-sec pl-about">{guide_html(lab)}'
             f'<h2>How our {esc(lab)} parlays are built</h2>'
             '<p>Every leg is one of our own picks, so the reasons on the Picks page are the reasons here. A Best Bet goes first, '
             'then 1st segment plays, then team totals, then full games. One leg per game (Game Script is the exception), no leg '
             'priced worse than -250, and no pick in more than two parlays. On a big slate (8 or more games) you get up to three '
             'Anchors and two Trifectas, with no leg used twice in the same kind.</p>'
             '<p>Pick a persona and every parlay is rebuilt from that persona&rsquo;s plays only, the same personas as the Picks page. '
             'Tap a parlay type above to see only that kind.</p>'
             '<p>The win chance comes from the books&rsquo; own prices with their margin taken out. A parlay pays more because it wins '
             f'less, and the book&rsquo;s edge grows with every leg you add. The <a href="{root}{HUB}">parlay calculator and payout tables</a> '
             'show exactly how much.</p></section>')
    import futures_pages
    return (f'<div class="bb-hub pl-page" id="pl">{intro(sport)}<p class="pl-src">{SOURCE}</p>{how_row()}{filters}{secs}{about}{futures_pages.faq_block(faq(sport))}<p class="pl-cav">{CAVEAT}</p>'
            f'<p class="dp-21">21+ only. Gambling problem? Call 1-800-GAMBLER.</p></div>{PL_JS}'), items


def seg_words(sp):
    segs = [x['label'] for x in sp['segments'] if x['key'] != 'game'][:2]
    return ' & '.join(segs) if segs else 'Full Game'


def title(sport, now_utc):
    lab = sports.seo_name(sport.sp)
    when = 'This Week' if sport.sp.get('schedule') == 'week' else f'Today ({day_word(now_utc)})'
    return f"{lab} Parlay Picks {when}: {seg_words(sport.sp)} Parlays & Combos | Run To Your Bets"


def desc(sport):
    lab = sports.seo_name(sport.sp)
    return f"Today's {lab} parlay picks: {seg_words(sport.sp)} parlays, a round robin and same-game parlays, built from our {lab} picks. Filter by bettor type."[:165]


def intro(sport):
    lab = sports.seo_name(sport.sp)
    segs = seg_words(sport.sp)
    when = 'this week' if sport.sp.get('schedule') == 'week' else 'today'
    return (f'<p class="pl-intro">Our {esc(lab)} parlay picks for {when}: {esc(segs)} parlays, a three-team parlay spread across '
            f'the slate, a four-team long shot, a five-leg round robin and a same-game parlay, all built from our {esc(lab)} picks '
            f'and rebuilt every refresh until the games start.</p>')


def faq(sport):
    """Each sport's own questions (FAQPage data), in its segments' words."""
    lab = sports.seo_name(sport.sp)
    segs = seg_words(sport.sp)
    first = (sport.sp['segments'][0]['label'] if sport.sp.get('segments') else 'Full Game')
    when = 'this week' if sport.sp.get('schedule') == 'week' else 'today'
    return [
        (f'What are the best {lab} parlays {when}?',
         f'Our {lab} parlays are built from {when}\'s {lab} picks: the Anchor (two teams), the Trifecta (three), the 10xer '
         f'(four, priced at +1000 or more), the Wheel (a five-leg round robin) and Game Script (a same-game parlay). They '
         f'rebuild every refresh until the games start.'),
        (f'Can you parlay {first} bets?',
         f'Yes. Most sportsbooks let you parlay {first} spreads, totals and moneylines from different games with each other '
         f'and with full-game bets. Mixing a {first} bet and a full-game bet from the same game is a same-game parlay, and the '
         f'book prices it lower because the two move together.'),
        (f'How much does a 2-team {lab} parlay pay?',
         'At -110 on both legs a two-team parlay pays +264: a $100 bet wins $264. A common Vegas parlay card pays 13 to 5 '
         '($260). The true odds, with the book\'s margin taken out, are 3 to 1.'),
        (f'What is a {lab} round robin?',
         'Every smaller parlay inside a bigger one. Our Wheel takes five legs and bets every 2, 3, 4 and 5-team parlay: 26 '
         'tickets, so a missed leg still leaves winners.'),
        ('Is a parlay the same as a combo?',
         'Yes. Prediction markets call a parlay a combo: several outcomes on one ticket. Many list full-game sides and totals '
         f'before {segs} lines.'),
        (f'Where do these {lab} parlay picks come from?',
         f'Every leg is one of our {lab} picks, and every pick comes from our trends, streaks and data. It\'s up to you to '
         'fade or follow.'),
    ]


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
        fresh = build(ls)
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
