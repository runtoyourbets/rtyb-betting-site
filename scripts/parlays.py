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
SPORTS = ('nba',)                 # one sport first (Chris, Dec 17)
STORE = os.path.join(ROOT, 'premium', 'parlays')   # private repo: every card, for grading
MAX_MINUS = -250
MAX_USES = 2
SEG_RANK = {'1q': 0, '1h': 0, '1p': 0, '1i': 0, 'f5': 0, 'game': 2, '2h': 3}
TYPES = [
    ('solid', 'Solid 2', 'The two strongest plays on the board.'),
    ('chalk', 'Chalk', 'Favorites only: laying points or a minus moneyline.'),
    ('sgp', 'Same-game', 'A side and the total from one game.'),
    ('lotto', 'Smart Lotto', 'Four strong plays (plus-money ones first). A long shot.'),
    ('rr', 'Round Robin', 'Five plays, every 2, 3, 4 and 5-team parlay: 26 bets.'),
]
FREE = ('solid',)
esc = html.escape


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
            'per': len(picks_pages.personas(p)), 'net': p.get('net') or 0, 'agree': p.get('agree') or 0}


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


def build(legs):
    """{type: card} from the ranked legs."""
    uses, cards = {}, {}

    def take(t, ls, **extra):
        if not ls:
            return
        for l in ls:
            uses[l['id']] = uses.get(l['id'], 0) + 1
        cards[t] = dict({'type': t, 'legs': ls, 'price': price_of(ls), 'hit': round(hit_of(ls), 4)}, **extra)

    take('solid', distinct(legs, 2, uses) if len({l['game'] for l in legs}) >= 2 else [])
    favs = [l for l in legs if l.get('fav')]
    c = distinct(favs, 2, uses)
    if len(c) == 2 and price_of(c) < 100:   # two short favorites: a third so it pays plus money
        c = distinct(favs, 3, uses)
    take('chalk', c if len(c) >= 2 else [])
    # Same-game: one game's side and total in the same segment (favorite + Over or dog + Under first)
    pairs = []
    for a, b in itertools.combinations(legs, 2):
        if a['game'] != b['game'] or a['seg'] != b['seg']:
            continue
        side, tot = (a, b) if a['mkt'] in ('ats', 'ml') and b['mkt'] == 'total' else (b, a) if b['mkt'] in ('ats', 'ml') and a['mkt'] == 'total' else (None, None)
        if not side or uses.get(side['id'], 0) >= MAX_USES or uses.get(tot['id'], 0) >= MAX_USES:
            continue
        fav = side['price'] < 0 or (side['mkt'] == 'ats' and '-' in side['label'].split()[-1])
        script = (fav and tot['sel'] == 'hi') or (not fav and tot['sel'] == 'lo')
        pairs.append((not script, rank(side), side, tot))
    if pairs:
        pairs.sort(key=lambda x: (x[0], x[1]))
        take('sgp', [pairs[0][2], pairs[0][3]], tested=False)
    # plus-money legs first, then the strongest of the rest: 4 legs, about +600 to +1200 at -110 a leg
    pool = sorted([l for l in legs if uses.get(l['id'], 0) < MAX_USES], key=lambda l: (l['price'] < 0, uses.get(l['id'], 0)))   # fresh legs before ones already used
    c = distinct(pool, 4, uses)
    take('lotto', c if len(c) == 4 else [])
    five = distinct(legs, 5, uses)
    if len(five) == 5:
        take('rr', five, rr=round_robin(five))
    return cards


def round_robin(legs):
    """26 bets at 1 unit: what comes back if every leg hits, and if 3 of 5 hit (the 3 strongest)."""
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
    return {'bets': 26, 'all': won(set(ids)), 'three': won(set(ids[:3])), 'counts': [10, 10, 5, 1]}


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
def leg_html(sport, l, root):
    seg = {'1q': '1Q', '1h': '1H', 'game': 'Game', '2h': '2H'}.get(l['seg'], (l['seg'] or '').upper())
    star = ' <span class="pl-bb">Best Bet</span>' if l['bb'] else ''
    return (f'<div class="pl-leg"><span class="pl-seg">{esc(seg)}</span><div><div class="pl-lp">{esc(l["label"])}{star}</div>'
            f'<div class="pl-lr">{esc(l["why"])}</div></div><span class="pl-pr">{esc(fmt_price(l["price"]))}</span></div>')


def card_html(sport, c, root):
    name, blurb = next((n, b) for t, n, b in TYPES if t == c['type'])
    tag = 'Free' if c['type'] in FREE else 'Premium'
    head = (f'<div class="pl-h"><div><p class="pl-n">{esc(name)}</p><span class="pl-s">{esc(blurb)}</span></div>'
            f'<span class="pl-tag pl-tag-{tag.lower()}">{tag}</span></div>')
    if c['type'] == 'rr':
        rr = c['rr']
        pay = (f'<div class="pl-pay"><b>26 bets</b><span>1 unit each: 10 two-team, 10 three-team, 5 four-team, 1 five-team</span></div>'
               f'<p class="pl-rr">All 5 hit: <b class="u-pos2">+{rr["all"]:g}u</b> &middot; The top 3 hit: '
               f'<b class="{"u-pos2" if rr["three"] > 0 else "u-neg2"}">{"+" if rr["three"] > 0 else ""}{rr["three"]:g}u</b></p>')
    else:
        pay = (f'<div class="pl-pay"><b>{esc(fmt_price(c["price"]))}</b><span>Bet $100 to win ${max(c["price"], 0) if c["price"] > 0 else round(10000 / -c["price"])}</span></div>'
               f'<p class="pl-hit">Hits about {max(1, round(c["hit"] * 100))}% of the time</p>')
    note = '<p class="pl-note">A same-game pairing isn&rsquo;t a proven edge in the NBA: the two legs move on their own.</p>' if c.get('tested') is False else ''
    legs = ''.join(leg_html(sport, l, root) for l in c['legs'])
    return f'<div class="pl-card st-card" data-pl="{esc(c["type"])}">{head}{pay}<div class="pl-legs">{legs}</div>{note}</div>'


def stub(c):
    name, blurb = next((n, b) for t, n, b in TYPES if t == c['type'])
    return (f'<div class="pl-card st-card pl-locked"><div class="pl-h"><div><p class="pl-n">{esc(name)}</p><span class="pl-s">{esc(blurb)}</span></div>'
            f'<span class="pl-tag pl-tag-premium">Premium</span></div><p class="pl-s">{len(c["legs"])} legs. Premium members see every leg.</p>'
            f'<a class="btn-primary pl-go" href="__ROOT__/pricing/">Go Premium</a></div>')


def day_word(now_utc):
    d = now_utc.astimezone(front.ET)
    return d.strftime('%A, %b ') + str(d.day)


def body(sport, cards, root, now_utc):
    """(public html, {pv: Premium card html})."""
    items, out = {}, []
    for t, _, _ in TYPES:
        c = cards.get(t)
        if not c:
            continue
        real = card_html(sport, c, root)
        if t in FREE:
            out.append(real)
        else:
            pv = hashlib.sha1(real.encode('utf-8')).hexdigest()[:12]
            items[pv] = real
            out.append(stub(c).replace('class="pl-card st-card pl-locked"', f'class="pl-card st-card pl-locked" data-pv="{pv}"', 1))
    lab = sports.seo_name(sport.sp)
    grid = (f'<div class="pl-grid">{"".join(out)}</div>' if out else
            f'<div class="st-card pl-none"><p>No {esc(lab)} parlays yet today. They&rsquo;re built from our picks once the day&rsquo;s lines are posted.</p></div>')
    about = (f'<section class="bb-sec pv-body pl-about"><h2>How our {esc(lab)} parlays are built</h2>'
             '<p>Every leg is one of our own picks: the reasons on the Picks page are the reasons here. A Best Bet goes first, then '
             '1st Quarter and 1st Half plays, then team totals, then the full game. One leg per game (Same-game is the one exception), '
             'no leg priced worse than -250, and no pick in more than two parlays.</p>'
             '<p>The hit chance comes from the books&rsquo; own prices with their margin taken out. A parlay pays more because it hits '
             'less: the books&rsquo; edge grows with every leg you add.</p>'
             '<h2>FAQ</h2><h3>Can I play these as a combo on a prediction market?</h3>'
             '<p>A combo is the prediction-market name for a parlay: several outcomes in one ticket. Whether a leg is available '
             'depends on the market: many list full-game sides and totals before 1st Quarter or 1st Half lines.</p>'
             '<h3>What is a round robin?</h3><p>Every smaller parlay inside a bigger one. Five plays make 26 bets: ten 2-team, ten '
             '3-team, five 4-team and one 5-team. You can miss a leg and still cash some of them.</p></section>')
    return (f'<div class="bb-hub pl-page"><p class="pl-by">By RTYB Betting Staff &middot; {esc(day_word(now_utc))}</p>{grid}{about}'
            f'<p class="dp-21">21+ only. Gambling problem? Call 1-800-GAMBLER.</p></div>'), items


def title(sport, now_utc):
    lab = sports.seo_name(sport.sp)
    return f"{lab} Parlay Picks Today: 1st Quarter & 1st Half Parlays and Combos ({day_word(now_utc)}) | Run To Your Bets"


def desc(sport):
    lab = sports.seo_name(sport.sp)
    return (f"Today's {lab} parlay picks from Run To Your Bets: a free Solid 2, chalk, same-game, a smart lotto and a round "
            f"robin, built from our 1st Quarter and 1st Half picks.")


def store_path(key, day):
    return os.path.join(STORE, key, f'{day}.json')


def today(sport, picks, bb_arts, now_utc):
    """The day's cards: a parlay whose first leg has started keeps its legs (premium/parlays/{sport}/{day}.json)."""
    day = front.index_day(now_utc)
    path = store_path(sport.key, day)
    old = {}
    try:
        with open(path, encoding='utf-8') as f:
            old = json.load(f).get('cards') or {}
    except (OSError, ValueError):
        pass
    stamp = now_utc.strftime('%Y-%m-%dT%H:%M')
    fresh = build(legs_today(sport, picks, bb_arts, now_utc))
    cards = {}
    for t, _, _ in TYPES:
        o = old.get(t)
        if o and any((l.get('start') or '')[:16] <= stamp for l in o.get('legs') or []):
            cards[t] = o   # under way: the parlay stays as posted
        elif fresh.get(t):
            cards[t] = fresh[t]
    if os.path.isdir(os.path.dirname(STORE)):   # the refresh's checkout of the private repo
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, 'w', encoding='utf-8') as f:
            json.dump({'sport': sport.key, 'day': day, 'built': now_utc.strftime('%Y-%m-%dT%H:%MZ'), 'cards': cards}, f, separators=(',', ':'))
    return cards
