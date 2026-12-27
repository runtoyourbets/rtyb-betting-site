"""
Best Bets (Chris, Dec 13): one article per game, the Run To Your Bets Betting
Staff's best bets with the story and the numbers behind them; CD is the
author (Chris, Dec 13 evening: content first, less CD). Replaces Preview.

Storage: content/best-bets/{id}.json, one file per article, written by the
admin's Best Bets tab (Worker /bestbets/save) or the drafter
(scripts/best_bets_draft.py). id = {sport}-{date}-{away mu}-vs-{home mu}.
  {id, sport, game, date, away, home, start, status: draft | live | down,
   headline, dek, summary [quick-summary lines], take (Beyond the Numbers: the
   story, Markdown), angle (The Numbers Behind Our Lean, Markdown), bets: [{seg, mk, side, line, price, u}],
   bf_off: [item ids left out of Bet it or fade it], image: {v, focus, alt} | null,
   go_live: ISO | null, show: kickoff | none | ISO (on Home until), pin, team_pages,
   published, updated, drafted: {model, at}}
Images: assets/best-bets/{id}/400.webp, 800.webp, 1200.webp and 1200.jpg (the
share image), made in the admin from CD's upload (Worker /bestbets/image).

Pages:
  /{sport}/best-bets/{away}-vs-{home}-{date}/   the article (indexed)
  /{sport}/best-bets/                          the sport's hub (today, then past)
  /best-bets/                                  every sport's hub
  /best-bets/cd/                               CD's author page (no record shown: SHOW_RECORD)
A live article shows on Home and its sport's page from go_live until kickoff
(show: kickoff), pinned first, then soonest start, 3 at a time; after kickoff
it stays on the hubs and its own page, graded after the final at the posted
price. status down: the page forwards to the sport's hub.

Bet it or fade it was taken down (Chris, Dec 13 evening); bf_items only feeds
the drafter's packet: each team's strong and weak rates and the Line Check moves.
"""
import html
import json
import math
import os
import re
import zlib
from datetime import date, datetime, timedelta, timezone

import daily
import front
import icons
import sports

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ET = front.ET
CONTENT = os.path.join(ROOT, 'content', 'best-bets')
SETTINGS = os.path.join(ROOT, 'content', 'best_bets_settings.json')
IMG_DIR = 'assets/best-bets'
HUB = 'best-bets/'
AUTHOR_DIR = 'best-bets/cd/'
AUTHOR = 'CD from RTYB'
STAFF = 'Run To Your Bets Betting Staff'
STAFF_DIR = 'betting-staff/'   # the Betting Staff's page: Run It Back and other staff articles (Chris, Dec 17)
# Bylines (Chris, Dec 17; Tom Andersen and the rotation Dec 27: "randomize it all"). All three are pen names, so the bios
# describe the coverage only, never an invented career. An article's own 'author' wins; with none, a game from ROTATE_FROM on
# takes one of its sport's writers (ROTATE), always the same one for the same article; older ones keep their sport's writer.
AUTHORS = {
    'cd': {'dir': AUTHOR_DIR, 'name': 'CD', 'by': 'CD', 'sub': 'Pro Sports', 'sports': ('nba', 'nfl', 'nhl', 'mlb', 'wnba'),
           'title': f'{AUTHOR}: Best Bets Record and Picks | Run To Your Bets',
           'desc': 'CD, founder of Run To Your Bets, covers the pros: every NBA, NFL, NHL and MLB Best Bet he has written, graded at the posted price.'},
    'dj': {'dir': 'best-bets/dj/', 'name': 'Donovan James', 'by': 'Donovan James', 'sub': 'College & Pro Sports', 'sports': ('ncaab', 'ncaaf', 'ncaabase'),
           'title': 'Donovan James (DJ): College & Pro Best Bets | Run To Your Bets',
           'desc': 'Donovan James (DJ) covers college sports and the pros for Run To Your Bets: every Best Bet he has written, graded at the posted price.'},
    'tom': {'dir': 'best-bets/tom/', 'name': 'Tom Andersen', 'by': 'Tom Andersen', 'sub': 'Betting Recaps, Basketball & Hockey', 'sports': (),
            'title': 'Tom Andersen: Betting Recaps, Basketball & Hockey Best Bets | Run To Your Bets',
            'desc': 'Tom Andersen writes the weekly betting recaps and report cards for every sport at Run To Your Bets, plus basketball and hockey Best Bets.'},
    # an article set to author "staff" (any sport): its page is staff_page.py's /betting-staff/, not an author page here
    'staff': {'dir': STAFF_DIR, 'name': STAFF, 'by': 'RTYB Betting Staff', 'sub': 'Run To Your Bets', 'sports': ()},
}


ROTATE_FROM = '2026-12-28'
ROTATE = {'nba': ('cd', 'dj', 'tom'), 'nhl': ('cd', 'dj', 'tom'), 'wnba': ('cd', 'dj', 'tom'), 'nfl': ('cd', 'dj'), 'mlb': ('cd', 'dj'),
          'ncaab': ('dj', 'tom'), 'ncaaf': ('dj',), 'ncaabase': ('dj',)}


def author_of(a):
    k = (a.get('author') or '').lower()
    if k in AUTHORS:
        return k
    who = ROTATE.get(a.get('sport'))
    if who and (a.get('date') or '') >= ROTATE_FROM:
        return who[zlib.crc32((a.get('id') or '').encode()) % len(who)]
    return next((k for k, v in AUTHORS.items() if a.get('sport') in v['sports']), 'cd')
BOX_MAX = 5              # lines per box in all
RATE_MIN = 10            # a rate counts with 10+ games
LEAN = 0.58              # 58%+ (or 42% and under) is worth a line
ROW = 3                  # cards on Home and a sport's page
HUB_PAST = 12            # past articles on a hub
DEFAULTS = {'auto_draft': False, 'cap': 6, 'take_required': True, 'draft_days': 2, 'draft_time': '08:00'}
ID_RE = re.compile(r'^[a-z0-9][a-z0-9-]{4,140}$')
MK_WORD = {'ats': 'Spread', 'ml': 'Moneyline', 'total': 'Total', 'tt': 'Team Total', 'btts': 'Both Teams to Score', 'ml3': '3-Way Moneyline'}
MARKETS = ('ats', 'ml', 'total', 'tt', 'btts', 'ml3')   # Chris, Dec 14: every market the books post, every sport


def esc(s):
    return html.escape(str(s if s is not None else ''), quote=True)


def read_json(path, default=None):
    try:
        with open(path, encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def write_json(path, data, pretty=False):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=1 if pretty else None, separators=None if pretty else (',', ':'))


def settings():
    return {**DEFAULTS, **(read_json(SETTINGS, {}) or {})}


def parse(iso):
    if not iso:
        return None
    try:
        t = datetime.fromisoformat(str(iso).replace('Z', '+00:00'))
    except ValueError:
        return None
    return t if t.tzinfo else t.replace(tzinfo=timezone.utc)


def when_txt(iso, weekday=True):
    t = parse(iso)
    if not t:
        return ''
    t = t.astimezone(ET)
    return t.strftime(('%a, %b %-d · ' if weekday else '') + '%-I:%M %p ET')


def num(x):
    if x is None:
        return ''
    x = float(x)
    return str(int(x)) if x == int(x) else f'{x:g}'


def signed(x):
    if x is None:
        return ''
    s = num(x)
    return s if s.startswith('-') else ('+' + s if float(x) > 0 else s)


def price_txt(p):
    return signed(p) if p is not None else ''


# ------------------------------------------------------------------ sports
_SPORT = {}


def sport_of(key):
    if key not in _SPORT:
        _SPORT[key] = front.Sport(sports.BY_KEY[key])
    return _SPORT[key]


def nick(sp, slug):
    """Pro: the nickname (Rams); college: the school (Kentucky)."""
    t = sp.team(slug)
    return t.get('short') or t.get('name') or (sp.doc.get('otherTeams') or {}).get(slug) or sp.code(slug)


def mu_name(sp, slug):
    t = sp.team(slug)
    return t.get('mu') or sports.team_slug(nick(sp, slug))


def seg_info(sp, k):
    if k == 'game':
        return {'key': 'game', 'tag': 'Game', 'label': 'Full Game'}
    if k == '2h':
        return {'key': '2h', 'tag': '2H', 'label': '2nd Half'}
    for s in sp.segments:
        if s['key'] == k:
            return s
    return {'key': k, 'tag': k.upper(), 'label': k.upper()}


def spread_word(sp):
    return {'nhl': 'Puck Line', 'mlb': 'Run Line', 'ncaabase': 'Run Line'}.get(sp.key, 'Spread')


def find_game(sp, gid):
    """(date, game) for a game id this season or last."""
    gid = str(gid)
    for d, g in sp.all_games():
        if str(g.get('id')) == gid:
            return d, g
    hist = read_json(os.path.join(sp.dir, 'history.json'), {}) or {}
    for d, games in (hist.get('games') or {}).items() if isinstance(hist.get('games'), dict) else []:
        for g in games:
            if str(g.get('id')) == gid:
                return d, g
    return None, None


def article_id(sp, day, away, home):
    return f"{sp.key}-{day}-{mu_name(sp, away)}-vs-{mu_name(sp, home)}"


def page_dir(a):
    sp = sports.BY_KEY[a['sport']]
    m = re.match(r'^[a-z0-9]+-(\d{4}-\d{2}-\d{2})-(.+)$', a['id'])
    tail = f"{m.group(2)}-{m.group(1)}" if m else a['id']
    return f"{sp['slug']}/best-bets/{tail}/"


def hub_dir(key=None):
    return f"{sports.BY_KEY[key]['slug']}/best-bets/" if key else HUB


# ------------------------------------------------------------------ articles
def load():
    """[article] every file in content/best-bets/, newest game first."""
    out = []
    if not os.path.isdir(CONTENT):
        return out
    for name in sorted(os.listdir(CONTENT)):
        if not name.endswith('.json'):
            continue
        a = read_json(os.path.join(CONTENT, name))
        if not isinstance(a, dict) or not ID_RE.match(str(a.get('id') or '')) or a.get('sport') not in sports.BY_KEY:
            continue
        out.append(a)
    out.sort(key=lambda a: (a.get('start') or a.get('date') or ''), reverse=True)
    return out


def is_live(a, now_utc):
    if a.get('status') != 'live':
        return False
    t = parse(a.get('go_live'))
    return not t or t <= now_utc


LOCK_MAX = 2.0   # points: a scheduled article whose line moved more than this since it was written is held


def _bet_now(b, mk_rows):
    """[line, price] for the bet's market and side right now, or None."""
    row = ((mk_rows.get(b.get('seg')) or {}).get(b.get('mk')) or {})
    key = f"{b.get('side')}_{b.get('ou') or 'over'}" if b.get('mk') == 'tt' else b.get('side')
    return row.get(key)


def lock_lines(now_utc, save=True):
    """Chris, Dec 23 (a reader caught Mavericks +3.5 posted after the line flipped): a Best Bet goes up at the
    line and price at the moment it goes live, never the draft's. A scheduled article (go_live set) gets each
    bet's best line and price now at the first build after go_live, before kickoff, then `lines_at` is set and
    nothing moves it again (the admin's Publish now does the same and sets lines_at). A spread or total that
    moved more than LOCK_MAX points (or across zero) is held: back to draft with `held`, and Chris gets a
    Telegram alert, since the story was written for the old number. Returns [(id, note)]."""
    out = []
    for a in load():
        if a.get('status') != 'live' or not a.get('go_live') or a.get('lines_at') or not is_live(a, now_utc) or started(a, now_utc):
            continue
        if now_utc - parse(a['go_live']) > timedelta(hours=6):   # long up already: never change what readers saw
            continue
        sp = sport_of(a['sport'])
        d, g = find_game(sp, a.get('game'))
        if not g:
            continue
        rows = market_rows(sp, sp.odds_game(d, g))
        changes, big = [], []
        for b in a.get('bets') or []:
            now = _bet_now(b, rows)
            if not now or now[1] is None:
                continue
            line, price = (None if b.get('mk') in ('ml', 'btts', 'ml3') else now[0]), now[1]
            if line == b.get('line') and price == b.get('price'):
                continue
            was = bet_label(sp, with_team(a, b), short=True) + ' ' + price_txt(b.get('price'))
            if line is not None and b.get('line') is not None:
                moved = abs(float(line) - float(b['line']))
                if moved > LOCK_MAX or (b.get('mk') == 'ats' and float(line) * float(b['line']) < 0):
                    big.append(f"{was} is now {signed(line) if b.get('mk') == 'ats' else line}")
                    continue
            b['line'], b['price'] = line, price
            changes.append(f"{was} -> {bet_label(sp, with_team(a, b), short=True)} {price_txt(price)}")
        if big:
            a['status'], a['held'] = 'draft', 'Line moved since it was written: ' + '; '.join(big)
            out.append((a['id'], a['held']))
            try:
                import alert
                alert.send(f"Best Bet held (not posted): {a.get('headline') or a['id']}. {a['held']}. Update the bet and Beyond the Numbers in admin, then Publish.")
            except Exception:
                pass
        else:
            a['lines_at'] = now_utc.strftime('%Y-%m-%dT%H:%M:%SZ')
            if changes:
                out.append((a['id'], '; '.join(changes)))
        if save:
            write_json(os.path.join(CONTENT, a['id'] + '.json'), a, pretty=True)
    return out


def started(a, now_utc):
    t = parse(a.get('start'))
    return bool(t and t <= now_utc)


def on_front(a, now_utc):
    """On Home and the sport's page: live, before kickoff (or the time set)."""
    if not is_live(a, now_utc) or a.get('show') == 'none':
        return False
    until = parse(a.get('show')) if a.get('show') not in (None, '', 'kickoff') else parse(a.get('start'))
    return not until or now_utc < until


def front_order(arts):
    return sorted(arts, key=lambda a: (not a.get('pin'), a.get('start') or ''))


# ------------------------------------------------------------------ grading
def seg_score(g, seg):
    """(away, home) points in a segment, or None."""
    if not g or g.get('state') not in ('final', 'post') and seg == 'game':
        return None
    if seg == 'game':
        a, h = g.get('as'), g.get('hs')
        return (a, h) if isinstance(a, (int, float)) and isinstance(h, (int, float)) else None
    sc = ((g.get('res') or {}).get(seg) or {}).get('sc')
    if isinstance(sc, list) and len(sc) == 2 and all(isinstance(x, (int, float)) for x in sc):
        return tuple(sc)
    if seg == '2h' and g.get('state') in ('final', 'post'):
        al, hl = g.get('als') or [], g.get('hls') or []
        if len(al) >= 4 and len(hl) >= 4:
            return sum(al[2:]), sum(hl[2:])
    return None


def grade_bet(b, g):
    """'W' / 'L' / 'P' / None (not over yet)."""
    sc = seg_score(g, b.get('seg'))
    if not sc:
        return None
    a, h = sc
    side, mk, line = b.get('side'), b.get('mk'), b.get('line')
    if mk == 'tt':   # a team's own points (side away / home, ou over / under)
        if line is None:
            return None
        pts = a if side == 'away' else h
        if pts == line:
            return 'P'
        return ('W' if pts > line else 'L') if b.get('ou') == 'over' else ('W' if pts < line else 'L')
    if mk == 'btts':
        both = a > 0 and h > 0
        return 'W' if both == (side == 'yes') else 'L'
    if mk == 'ml3':   # a tie is its own bet: the draw wins it, a team loses it
        if side == 'draw':
            return 'W' if a == h else 'L'
        mine, theirs = (a, h) if side == 'away' else (h, a)
        return 'W' if mine > theirs else 'L'
    if mk == 'total':
        if line is None:
            return None
        t = a + h
        if t == line:
            return 'P'
        return ('W' if t > line else 'L') if side == 'over' else ('W' if t < line else 'L')
    mine, theirs = (a, h) if side == 'away' else (h, a)
    if mk == 'ml':
        return 'P' if mine == theirs else ('W' if mine > theirs else 'L')
    if line is None:
        return None
    m = mine + line - theirs
    return 'P' if m == 0 else ('W' if m > 0 else 'L')


def units(result, price, u):
    u = float(u or 1)
    if result == 'W':
        p = float(price) if price is not None else -110.0
        return round(u * (p / 100 if p > 0 else 100 / -p), 2)
    if result == 'L':
        return -u
    return 0.0


def graded(a):
    """[(bet, result, units)] for an article's bets."""
    sp = sport_of(a['sport'])
    _, g = find_game(sp, a.get('game'))
    out = []
    for b in a.get('bets') or []:
        r = grade_bet(b, g) if g else None
        out.append((b, r, units(r, b.get('price'), b.get('u')) if r else None))
    return out


def record(arts, now_utc, sport=None):
    """{w, l, p, u, by: {label: [w, l, u]}} over live articles' graded bets."""
    rec = {'w': 0, 'l': 0, 'p': 0, 'u': 0.0, 'by': {}}
    for a in arts:
        if not is_live(a, now_utc) or (sport and a['sport'] != sport):
            continue
        sp = sport_of(a['sport'])
        for b, r, u in graded(a):
            if not r:
                continue
            rec[{'W': 'w', 'L': 'l', 'P': 'p'}[r]] += 1
            rec['u'] += u
            lab = seg_info(sp, b.get('seg'))['label'] if b.get('seg') != 'game' else 'Full Game'
            x = rec['by'].setdefault(lab, [0, 0, 0.0])
            x[0 if r == 'W' else 1 if r == 'L' else 2] += 0 if r == 'P' else 1
            x[2] += u
    rec['u'] = round(rec['u'], 2)
    return rec


def rec_txt(rec):
    return f"{rec['w']}-{rec['l']}" + (f"-{rec['p']}" if rec['p'] else '')


def units_html(u):
    cls = 'u-good' if u > 0.5 else 'u-bad' if u < -0.5 else 'u-even'
    return f'<span class="bb-u {cls}" data-units>{"+" if u > 0 else ""}{u:.1f}u</span>'


# ------------------------------------------------------------------ bet words
def bet_label(sp, b, short=False, full=False):
    """'Rams 1H +3.5', 'Rams ML', '1H Over 20.5' (game segment: no tag)."""
    seg = b.get('seg')
    tag = '' if seg == 'game' else seg_info(sp, seg)['tag'] + ' '
    side, mk = b.get('side'), b.get('mk')
    if mk == 'total':
        return f"{tag}{'Over' if side == 'over' else 'Under'} {num(b.get('line'))}".strip()
    if mk == 'btts':
        return f"{tag}BTTS {'Yes' if side == 'yes' else 'No'}".strip()
    if mk == 'ml3' and side == 'draw':
        return f"{tag}Tie (3-Way)".strip()
    g_side = b.get('team') or ''
    who = sp.code(g_side) if short else (sp.full_name(g_side) if full else nick(sp, g_side))
    if mk == 'tt':
        return f"{who} {tag}Team Total {'Over' if b.get('ou') == 'over' else 'Under'} {num(b.get('line'))}".replace('  ', ' ')
    if mk == 'ml3':
        return f"{who} {tag}ML (3-Way)".replace('  ', ' ')
    if mk == 'ml':
        return f"{who} {tag}ML".replace('  ', ' ')
    return f"{who} {tag}{signed(b.get('line'))}".replace('  ', ' ')


def with_team(a, b):
    """The bet with its team slug (side away / home)."""
    if b.get('side') in ('away', 'home'):
        return dict(b, team=a.get(b['side']))
    return b


# ------------------------------------------------------------------ strong / weak rates (the drafter's packet)
SPLIT_WORDS = {'season': 'this season', 'home': 'at home', 'road': 'on the road', 'favorite': 'as favorites', 'underdog': 'as underdogs'}


def bf_items(sp, g, rates, moves, root):
    """{box: [item]} for one game: bet_a, fade_a, bet_h, fade_h, over, under.
    An item: {id, k: up | down | over | under, t: text, href, link}."""
    import trends as tr
    boxes = {b: [] for b in ('bet_a', 'fade_a', 'bet_h', 'fade_h', 'over', 'under')}
    odds = g.get('odds') or {}
    mu = None
    try:
        import h2h
        mu = h2h.path(sp.sp, sp.doc, g['away'], g['home'])
    except Exception:
        mu = None
    for side, bet_box, fade_box in (('away', 'bet_a', 'fade_a'), ('home', 'bet_h', 'fade_h')):
        slug = g[side]
        code = sp.code(slug)
        href = sp.team_href(slug, root)
        where = 'road' if side == 'away' else 'home'
        for row in rates.get(slug) or []:
            k, m = row['seg'], row['mk']
            fav = tr.favorite(odds.get(k))
            role = ('favorite' if fav == side else 'underdog') if fav else None
            for split in ('season', where, role):
                v = (row['splits'] or {}).get(split) if split else None
                if not v or v['games'] < RATE_MIN:
                    continue
                w, l = v['_w'], v['_l']
                p = w / (w + l)
                strength = abs(p - 0.5) * math.sqrt(w + l)
                tail = SPLIT_WORDS[split]
                iid = f"{slug}:{k}:{m}:{split}"
                if m in ('ats', 'ml'):
                    if p >= LEAN:
                        boxes[bet_box].append({'id': iid, 'k': 'up', 's': strength, 'href': href, 'link': f'{nick(sp, slug)} team page',
                                               't': f"{code} {row['yes']} {round(100 * p)}% ({w}-{l}) {tail}"})
                    elif p <= 1 - LEAN:
                        boxes[fade_box].append({'id': iid, 'k': 'down', 's': strength, 'href': href, 'link': f'{nick(sp, slug)} team page',
                                                't': f"{code} {row['no']} {round(100 * (1 - p))}% ({l}-{w}) {tail}"})
                elif m == 'total':
                    if p >= LEAN:
                        boxes['over'].append({'id': iid, 'k': 'over', 's': strength, 'href': href, 'link': f'{nick(sp, slug)} team page',
                                              't': f"{code} {row['yes']} {round(100 * p)}% ({w}-{l}) {tail}"})
                    elif p <= 1 - LEAN:
                        boxes['under'].append({'id': iid, 'k': 'under', 's': strength, 'href': href, 'link': f'{nick(sp, slug)} team page',
                                               't': f"{code} {row['no']} {round(100 * (1 - p))}% ({l}-{w}) {tail}"})
    # Line Check: where the line moved since the open
    odds_href = f"{root}{sp.odds_page}"
    for k, row in (moves or {}).items():
        tag = seg_info(sp, k)['tag']
        tag = '' if k == 'game' else tag + ' '
        for m in ('ats', 'ml', 'total'):
            x = row.get(m)
            if not isinstance(x, dict) or not x.get('d') or not x.get('kind'):
                continue
            size = (x.get('pts') or 0) * 2 if x['kind'] == 'line' else (x.get('pct') or 0) / 2
            s = 0.8 + size / 2
            iid = f"lc:{k}:{m}"
            if m == 'total':
                o, n = x['o'][0], x['n'][0]
                box, kind = ('over', 'over') if x['d'] > 0 else ('under', 'under')
                what = f"Line move: the {tag}total moved {num(o)} to {num(n)}" if x['kind'] == 'line' else f"Line move: the {tag}total's price moved to the {'Over' if x['d'] > 0 else 'Under'}"
                boxes[box].append({'id': iid, 'k': kind, 's': s, 'href': odds_href, 'link': 'Odds', 't': what})
                continue
            toward = 'home' if x['d'] > 0 else 'away'
            slug = g[toward]
            box = 'bet_h' if toward == 'home' else 'bet_a'
            if m == 'ats' and x['kind'] == 'line':
                o, n = x['o'][0], x['n'][0]
                if toward == 'away':
                    o, n = -o, -n
                what = f"Line move: the {tag}{spread_word(sp).lower()} moved {signed(o)} to {signed(n)} toward the {nick(sp, slug)}"
            else:
                what = f"Line move: the {tag}{'moneyline' if m == 'ml' else spread_word(sp).lower()} price moved toward the {nick(sp, slug)}"
            boxes[box].append({'id': iid, 'k': 'up', 's': s, 'href': odds_href, 'link': 'Odds', 't': what})
    for b in boxes:
        seen, keep = set(), []
        for it in sorted(boxes[b], key=lambda x: -x['s']):
            key = it['t'].split(' (')[0]
            if key in seen:
                continue
            seen.add(key)
            keep.append({x: it[x] for x in ('id', 'k', 't', 'href', 'link')})
        boxes[b] = keep[:BOX_MAX]
    return boxes, mu


def bf_titles(sp, g):
    a, h = nick(sp, g['away']), nick(sp, g['home'])
    return {'bet_a': f'Why bet the {a}?', 'fade_a': f'Why fade the {a}?', 'bet_h': f'Why bet the {h}?',
            'fade_h': f'Why fade the {h}?', 'over': 'Why bet the Over?', 'under': 'Why bet the Under?'}


# ------------------------------------------------------------------ HTML
def img_html(a, root, cls='bb-img', sizes='(max-width: 760px) 100vw, 720px', eager=False):
    sp = sport_of(a['sport'])
    im = a.get('image') or {}
    alt = im.get('alt') or f"{nick(sp, a['away'])} vs {nick(sp, a['home'])} Best Bets"
    if im.get('v'):
        base = f"{root}{IMG_DIR}/{a['id']}/"
        v = f"?v={esc(im['v'])}"
        fx, fy = (im.get('focus') or [0.5, 0.5])[:2]
        return (f'<picture class="{cls}"><source type="image/webp" srcset="{base}400.webp{v} 400w, {base}800.webp{v} 800w, {base}1200.webp{v} 1200w" sizes="{sizes}">'
                f'<img src="{base}1200.jpg{v}" width="1200" height="630" alt="{esc(alt)}" loading="{"eager" if eager else "lazy"}" decoding="async" '
                f'data-focus="{float(fx):.2f} {float(fy):.2f}"></picture>')
    # no image: both logos on the purple band
    return (f'<div class="{cls} bb-auto" role="img" aria-label="{esc(alt)}"><span class="bb-auto-logo">{sp.badge(a["away"], 72, root)}</span>'
            f'<span class="bb-auto-vs">vs</span><span class="bb-auto-logo">{sp.badge(a["home"], 72, root)}</span></div>')


def lead_bet(a):
    return (a.get('bets') or [None])[0]


def card_html(a, root, now_utc, result=False, compact=False):
    sp = sport_of(a['sport'])
    title = f"{nick(sp, a['away'])} vs {nick(sp, a['home'])} Best Bets"
    lb = lead_bet(a)
    lead = ''   # no "Our lean" on cards (Chris, Dec 14)
    res = ''
    if result:
        g = graded(a)
        done = [x for x in g if x[1]]
        if done and len(done) == len(g):
            tot = round(sum(x[2] for x in done), 2)
            w = sum(1 for x in done if x[1] == 'W')
            l = sum(1 for x in done if x[1] == 'L')
            cls = 'res-win' if tot > 0 else 'res-loss' if tot < 0 else 'res-push'
            res = f'<span class="bb-c-res {cls}">{"Won" if tot > 0 else "Lost" if tot < 0 else "Even"} {w}-{l} <span data-units>&middot; {"+" if tot > 0 else ""}{tot:.1f}u</span></span>'
    pic = '' if compact else img_html(a, root, cls='bb-c-img', sizes='(max-width: 760px) 100vw, 400px')
    return (f'<a class="bb-card st-card{" bb-compact" if compact else ""}" href="{root}{page_dir(a)}" data-sp="{esc(a["sport"])}">{pic}'
            f'<span class="bb-c-body"><span class="bb-c-meta">{esc(sports.BY_KEY[a["sport"]]["label"])} &middot; {esc(when_txt(a.get("start")))}</span>'
            f'<span class="bb-c-teams">{sp.badge(a["away"], 26, root)}<span>{esc(sp.code(a["away"]))}</span><span class="bb-c-at">@</span>'
            f'{sp.badge(a["home"], 26, root)}<span>{esc(sp.code(a["home"]))}</span></span>'
            f'<span class="bb-c-title">{esc(title)}</span>{lead}{res}</span></a>')   # logos, no staff line (Chris, Dec 14)


def pills(keys, root, current=None, hub=True):
    """Sport pills: All + each sport with an article (links)."""
    out = [f'<a class="bb-pill{" on" if current is None else ""}" href="{root}{HUB}">All</a>']
    for k in keys:
        out.append(f'<a class="bb-pill{" on" if current == k else ""}" href="{root}{hub_dir(k)}">{sports.pill_name(k, sports.BY_KEY[k]["label"])}</a>')
    return f'<nav class="bb-pills" aria-label="Sports">{"".join(out)}</nav>'


def picks_tabs(root, key=None, on='bestbets'):
    """Picks | Best Bets as two pills with icons (Chris, Dec 13: option C4, a ticket and a star; the page you're on gold-outlined)."""
    picks = f"{root}{sports.picks_path(key).lstrip('/')}" if key else f"{root}picks/"
    bb = f"{root}{hub_dir(key)}"
    import nav
    cur = ' aria-current="page"'
    star = ('<svg class="bbs-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 3.5l2.6 5.3 5.9.9-4.3 4.1 1 5.8L12 16.8'
            'l-5.2 2.8 1-5.8-4.3-4.1 5.9-.9z"/></svg>')
    import parlays
    link = ('<svg class="bbs-ico" viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round">'
            '<path d="M10 13a5 5 0 0 0 7.5.5l3-3a5 5 0 0 0-7-7l-1.7 1.7"/><path d="M14 11a5 5 0 0 0-7.5-.5l-3 3a5 5 0 0 0 7 7l1.7-1.7"/></svg>')
    ptarget = f'{root}{sports.BY_KEY[key]["slug"]}/parlays/' if key else f'{root}{parlays.HUB}'   # the index pages: /parlays/ (Chris, Dec 18)
    par = (f'<a class="bbs-pill{" on" if on == "parlays" else ""}" href="{ptarget}"{cur if on == "parlays" else ""}>{link}Parlays</a>'
           if key in parlays.SPORTS or not key else '')   # Picks | Parlays | Best Bets (Chris, Dec 17)
    return (f'<div class="bbs-bar" data-pk-on="{on}"><nav class="bbs-pills" aria-label="Picks, Parlays and Best Bets"><a class="bbs-pill{" on" if on == "picks" else ""}" href="{picks}"{cur if on == "picks" else ""}>'
            f'{nav._tab_svg("picks", "bbs-ico")}Picks</a>{par}'
            f'<a class="bbs-pill{" on" if on == "bestbets" else ""}" href="{bb}"{cur if on == "bestbets" else ""}>{star}Best Bets</a></nav>'
            f'{sport_switch(root, key, on)}</div>')


def sport_switch(root, key, on):
    """The other sports' same page (Chris, Dec 18: from NBA Picks, one tap to NHL Picks; Parlays to Parlays, Best Bets
    to Best Bets): sport icons on a computer, a "NBA" chip that opens the list on phones. Sport pages only."""
    if not key or key not in sports.BY_KEY:
        return ''
    import icons
    import parlays

    def href(sp):
        if on == 'parlays':
            return f"{root}{sp['slug']}/parlays/"
        if on == 'picks':
            return f"{root}{sports.picks_path(sp).lstrip('/')}"
        return f"{root}{hub_dir(sp['key'])}"
    sps = [sp for sp in sports.LAUNCHED if on != 'parlays' or sp['key'] in parlays.SPORTS]
    if key not in [sp['key'] for sp in sps]:
        sps = sps + [sports.BY_KEY[key]]
    if len(sps) < 2:
        return ''
    cur = ' aria-current="page"'
    links = ''.join(f'<a class="bbs-sp{" on" if sp["key"] == key else ""}" href="{href(sp)}"{cur if sp["key"] == key else ""}>'
                    f'{icons.sport_icon(sp)}<span>{esc(sp["label"])}</span></a>' for sp in sps)
    me = sports.BY_KEY[key]
    return (f'<nav class="bbs-sw" aria-label="Other sports">{links}</nav>'
            f'<details class="bbs-swm"><summary>{icons.sport_icon(me)}<span>{esc(me["label"])}</span>'
            f'<svg class="bbs-car" viewBox="0 0 24 24" aria-hidden="true"><path d="M6 9l6 6 6-6"/></svg></summary>'
            f'<nav class="bbs-swl" aria-label="Other sports">{links}</nav></details>')


def odds_snapshot(a, root):
    """Odds right now (Chris, Dec 14): the Matchups card's cells, one grid per segment: each team's row with its
    spread, moneyline and the total (Over on the away row, Under on the home row), the best line and price."""
    sp = sport_of(a['sport'])
    og = sp.odds_game(a['date'], {'away': a['away'], 'home': a['home']})
    rows = market_rows(sp, og) or {}
    keys = [s['key'] for s in sp.segments if s['key'] in rows] + (['game'] if 'game' in rows else [])
    spread = spread_word(sp)
    cols = [('ats', spread), ('ml', 'ML'), ('total', 'O/U')]

    def cell(v, line_txt=None):
        if not v or (v[0] is None and v[1] is None):
            return '<td class="mc-cell"><span class="cell"><span class="mc-dash">-</span></span></td>'
        ln = line_txt if line_txt is not None else (signed(v[0]) if v[0] is not None else '')
        pr = price_txt(v[1]) if v[1] is not None else ''
        if not ln:
            return f'<td class="mc-cell"><span class="cell"><span class="ob-ln">{esc(pr)}</span></span></td>'
        return f'<td class="mc-cell"><span class="cell"><span class="ob-ln">{esc(ln)}</span>' + (f'<span class="ob-pr">{esc(pr)}</span>' if pr else '') + '</span></td>'
    grids = []
    for k in keys:
        m = rows[k]
        ms = [(c, lab) for c, lab in cols if m.get(c)]
        if not ms:
            continue
        label = 'Full Game' if k == 'game' else seg_info(sp, k)['label']
        head = (f'<thead><tr><th scope="col" class="mc-st">{esc(label)}</th>'
                + ''.join(f'<th scope="col"><span class="mk-h">{esc(lab)}</span></th>' for _, lab in ms) + '</tr></thead>')
        body = ''
        for side in ('away', 'home'):
            tds = ''
            for c, _ in ms:
                if c == 'total':
                    ou = 'over' if side == 'away' else 'under'
                    v = (m['total'] or {}).get(ou)
                    tds += cell(v, (('O ' if ou == 'over' else 'U ') + num(v[0])) if v and v[0] is not None else None)
                else:
                    tds += cell((m[c] or {}).get(side))
            body += (f'<tr><th scope="row" class="mc-team"><span class="mx-tc"><span class="mx-tm">{sp.badge(a[side], 22, root)}'
                     f'<span class="mx-tcode">{esc(sp.code(a[side]))}</span></span></span></th>{tds}</tr>')
        grids.append(f'<div class="bb-og"><table class="mc-grid mx-ogrid" style="--mc-n:{len(ms)}">{head}<tbody>{body}</tbody></table></div>')
    if not grids:
        return ''
    return (f'<section class="bb-sec"><h2>Odds right now</h2><div class="bb-odds">{"".join(grids)}</div>'
            f'<p class="bb-note">The best line and price across the books. <a href="{root}{sp.odds_page}">All {esc(sports.seo_name(sp.sp))} odds &rarr;</a></p></section>')


TS_ROWS = 6   # Trends & Streaks rows on an article: 1 open to guests, 2 with a free account, the rest Premium


def ts_items(a):
    """The game's streaks (each team's longest run, 3+) then its trends (strongest first): [{chip, team, text, rec}]."""
    import preview
    import front
    sp = sport_of(a['sport'])
    day, g = find_game(sp, a.get('game'))
    out = []
    if g:
        try:
            for x in front.streaks({sp.key: sp}, datetime.now(timezone.utc), hub=True, need=3, lead=False, games_of={sp.key: [(day, g)]}):
                st = x['st']
                line = front.streak_line(sp, x['m'], st, x['k'])
                out.append({'chip': 'Streak', 'team': g[x['side']], 'text': line.replace(' · ', ' &middot; '), 'rec': '', 'heat': st['n']})
        except Exception:
            pass
    try:
        items = preview.trends_on(sp, a['date']).get(str(a.get('game'))) or []
    except Exception:
        items = []
    items = sorted([t for t in items if t.get('text')], key=lambda t: (-(t.get('pct') or 0), -(t.get('n') or 0)))
    tr = []
    for t in items:
        team = a[t['pick']] if t.get('pick') in ('away', 'home') else None
        tr.append({'chip': 'Trend', 'team': team, 'text': esc(t['text']),
                   'rec': t.get('rec') or (f"{round(t['pct'] * 100)}% ({t['w']}-{t['l']})" if t.get('pct') is not None else '')})
    mixed = []   # the best trend, then the best streak, then the rest in turn
    while out or tr:
        if tr:
            mixed.append(tr.pop(0))
        if out:
            mixed.append(out.pop(0))
    return mixed


def ts_chip(kind):
    """The row's kind with the site's own Trends / Streaks icon (nav.TAB_ICON; Chris, Dec 14)."""
    import nav
    return f'<span class="mk-h bb-ts-k">{nav._tab_svg("trends" if kind == "Trend" else "streaks", "bb-ts-ic")}{kind}</span>'


def trends_block(a, root):
    """Trends & Streaks (Chris, Dec 14): rows like the List view; the first open to guests, the second with a free
    account, the rest Premium (config/access.json bb.trends). Only the first two ship; the rest are stand-ins."""
    sp = sport_of(a['sport'])
    items = ts_items(a)
    if not items:
        return ''
    mu = None
    try:
        import h2h
        mu = h2h.path(sp.sp, sp.doc, a['away'], a['home'])
    except Exception:
        mu = None
    href = f"{root}{(mu or sp.matchups).lstrip('/')}"
    rows = []
    for i, x in enumerate(items[:TS_ROWS]):
        if i < 2:
            who = (f'<span class="bb-ts-tm">{sp.badge(x["team"], 20, root)}<span>{esc(sp.code(x["team"]))}</span></span>' if x.get('team') else '<span class="bb-ts-tm"></span>')
            rec = f'<span class="bb-ts-rec">{esc(x["rec"])}</span>' if x.get('rec') else ''
            rows.append(f'<li class="bb-ts">{ts_chip(x["chip"])}{who}<span class="bb-ts-t">{x["text"]}</span>{rec}</li>')
        else:   # a stand-in: no team, no record, no bet (Premium lockdown)
            rows.append(f'<li class="bb-ts" data-pv="1">{ts_chip(x["chip"])}<span class="bb-ts-tm"></span>'
                        f'<span class="bb-ts-t"><a href="{href}">On the matchup page &rarr;</a></span></li>')
    n = len(items)
    more = f'<a class="bb-go" href="{href}">All {n} trends &amp; streaks on the matchup page &rarr;</a>' if n > 2 else ''
    return (f'<section class="bb-sec bb-ts-sec"><h2>Trends &amp; Streaks</h2><ul class="bb-tsl">{"".join(rows)}</ul>{more}</section>')


AP_MONTHS = ['Jan.', 'Feb.', 'March', 'April', 'May', 'June', 'July', 'Aug.', 'Sept.', 'Oct.', 'Nov.', 'Dec.']


def game_day(a):
    """The article's game day in ET (its start), else its date."""
    try:
        return datetime.fromisoformat(a['start'].replace('Z', '+00:00')).astimezone(ET).date()
    except (KeyError, TypeError, ValueError):
        return date.fromisoformat(a['date'])


def ap_date(d):
    """Dec. 21, March 5 (AP style)."""
    return f'{AP_MONTHS[d.month - 1]} {d.day}'


def bets_block(a, root, now_utc):
    """The Best Bet(s) (Chris, Dec 14): the team's logo and full name, the price right after the bet, no Free pill or odds note."""
    sp = sport_of(a['sport'])
    rows = []
    for b, r, u in graded(a):
        bt = with_team(a, b)
        res = ''
        if r:
            cls = {'W': 'res-win', 'L': 'res-loss', 'P': 'res-push'}[r]
            res = f'<span class="bb-b-res {cls}">{ {"W": "Won", "L": "Lost", "P": "Push"}[r]} <span data-units>{"+" if u > 0 else ""}{u:.1f}u</span></span>'
        seg = 'Full game' if b.get('seg') == 'game' else seg_info(sp, b.get('seg'))['label']
        # a bet on a team: its logo; a game bet (total, BTTS, NRFI, a draw): both teams' (Chris, Dec 21)
        logo = (sp.badge(bt['team'], 44, root) if bt.get('team') else
                f'<span class="bb-b-pair">{sp.badge(a["away"], 34, root)}{sp.badge(a["home"], 34, root)}</span>')
        pr = price_txt(b.get('price')) if b.get('price') is not None else ''
        rows.append(f'<li class="bb-b">{logo}<span class="bb-b-main"><span class="bb-b-top"><span class="bb-b-name">{esc(bet_label(sp, bt, full=True))}</span>'
                    + (f'<span class="bb-b-price">{esc(pr)}</span>' if pr else '')
                    + f'</span><span class="bb-b-what">{esc(seg)} &middot; {esc(MK_WORD.get(b.get("mk"), "") if b.get("mk") != "ats" else spread_word(sp))} &middot; <span data-units>{num(b.get("u") or 1)}u</span></span>{res}</span>'
                    + f'<a class="bb-b-go" href="{root}{sp.odds_page}">Best odds &rarr;</a></li>')   # Chris, Dec 14: the space on the right
    if not rows:
        return ''
    return (f'<section class="bb-sec bb-bets"><h2>The Best Bet{"s" if len(rows) > 1 else ""}</h2>'
            f'<ol class="bb-bl">{"".join(rows)}</ol></section>')


def summary_block(a):
    """Quick Summary: the staff's lines on the matchup, exactly as written in admin. Never an "Our lean" line
    (Chris, Dec 23: with 3 bets it named only the first one); the bets have their own section."""
    lines = [x.strip() for x in (a.get('summary') or []) if str(x).strip()]
    if not lines:
        return ''
    return ('<section class="bb-take bb-sum"><div class="bb-take-h"><span class="bb-take-name">Quick Summary</span></div>'
            '<ul class="bb-sum-ul">' + ''.join(f'<li>{daily.inline(x)}</li>' for x in lines) + '</ul></section>')   # bold / italic / underline / highlight


def take_block(a):
    """Beyond the Numbers: the script, the story, our own read (was CD's Take)."""
    if not (a.get('take') or '').strip():
        return ''
    return (f'<section class="bb-sec pv-body bb-beyond"><h2>Beyond the Numbers</h2>{daily.to_html(a["take"])}</section>')


# ------------------------------------------------------------------ Tale of the Tape (Chris, Dec 14)
# Both teams side by side between Beyond the Numbers and The Numbers Behind Our Lean: straight up, against the
# spread (the game and the first segments), the Over, and in college each team's conference with a link to its
# page (conference and non-conference records). Every number from saved lines and final scores this season.
def _tape_rows(sp, slug, before):
    """{key: [w, l]} for one team this season, games that finished before the article's game."""
    import conferences
    T = sp.doc.get('teams') or {}
    conf = (T.get(slug) or {}).get('conference')
    keys = [s['key'] for s in sp.segments if s['key'] != 'game'][:2]
    out = {}

    def add(k, v):
        if v is None or v == 0:
            return
        r = out.setdefault(k, [0, 0])
        r[0 if v > 0 else 1] += 1
    for d, g in sp.all_games():
        if g.get('state') not in ('final', 'post') or slug not in (g.get('away'), g.get('home')):
            continue
        if before and (g.get('start') or '') >= before:
            continue
        a, h = g.get('as'), g.get('hs')
        if not isinstance(a, (int, float)) or not isinstance(h, (int, float)):
            continue
        side = 'home' if g['home'] == slug else 'away'
        opp = g['away'] if side == 'home' else g['home']
        mine, theirs = (h, a) if side == 'home' else (a, h)
        nc = conf and (T.get(opp) or {}).get('conference') != conf
        add('su', mine - theirs)
        add('nc_su' if nc else 'cf_su', mine - theirs)
        fo = (g.get('fo') or {}).get('game') or {}
        ln = ((fo.get('ats') or {}).get(side) or {}).get('line')
        if ln is not None:
            add('ats', mine + ln - theirs)
            if nc:
                add('nc_ats', mine + ln - theirs)
        tl = (fo.get('total') or {}).get('line')
        if tl is not None:
            add('over', a + h - tl)
        for k in keys:
            od = (g.get('odds') or {}).get(k) or {}
            sc = ((g.get('res') or {}).get(k) or {}).get('sc')
            if not sc:
                continue
            sa, sh = sc
            m1, t1 = (sh, sa) if side == 'home' else (sa, sh)
            l1 = ((od.get('ats') or {}).get(side) or {}).get('line')
            if l1 is not None:
                add(k + '_ats', m1 + l1 - t1)
            elif isinstance((od.get('ml') or {}).get(side), (int, float)):
                add(k + '_su', m1 - t1)
            t1l = (od.get('total') or {}).get('line')
            if t1l is not None:
                add(k + '_over', sa + sh - t1l)
    return out, conf, keys


def _rec(r):
    if not r or not sum(r):
        return '-'
    return f'{r[0]}-{r[1]} <span class="bb-tape-p">{round(100 * r[0] / sum(r))}%</span>'


def tape_block(a, root):
    sp = sport_of(a['sport'])
    try:
        import conferences
        ra, ca, keys = _tape_rows(sp, a['away'], a.get('start'))
        rh, ch, _ = _tape_rows(sp, a['home'], a.get('start'))
    except Exception:
        return ''
    if not ra.get('su') and not rh.get('su'):
        return ''
    sw = spread_word(sp)
    rows = [('Record', 'su'), (f'Against the {sw.lower()}', 'ats'), ('Game Over', 'over')]
    for k in keys:
        lab = seg_info(sp, k)['label']
        rows.append((f'{lab} {sw.lower() if (ra.get(k + "_ats") or rh.get(k + "_ats")) else "moneyline"}', k + ('_ats' if (ra.get(k + '_ats') or rh.get(k + '_ats')) else '_su')))
        rows.append((f'{lab} Over', k + '_over'))
    college = sp.key in ('ncaab', 'ncaaf', 'ncaabase') and (ca or ch)
    if college:
        rows += [('Conference games', 'cf_su'), ('Non-conference', 'nc_su'), (f'Non-conference {sw.lower()}', 'nc_ats')]
    rows = [(lab, k) for lab, k in rows if ra.get(k) or rh.get(k)]
    head = (f'<div class="bb-tape-h"><span></span>'
            f'<span class="bb-tape-team">{sp.badge(a["away"], 28, root)}<b>{esc(sp.code(a["away"]))}</b></span>'
            f'<span class="bb-tape-team">{sp.badge(a["home"], 28, root)}<b>{esc(sp.code(a["home"]))}</b></span></div>')
    body = ''.join(f'<div class="bb-tape-r"><span class="bb-tape-k">{esc(lab)}</span><span>{_rec(ra.get(k))}</span><span>{_rec(rh.get(k))}</span></div>'
                   for lab, k in rows)
    snap = ''
    if college:
        cards = []
        for slug, conf, r in ((a['away'], ca, ra), (a['home'], ch, rh)):
            if not conf:
                continue
            pg = conferences.launched(sp.sp, conf)
            short = pg[1] if pg else conf.replace(' Conference', '')
            logo = conferences.conf_logo(pg[0], short, 32, root) if pg else ''
            name = (f'<a class="bb-conf-a" href="{root}{sp.sp["slug"]}/conferences/{pg[0]}/">{esc(short)}</a>' if pg else esc(short))
            more = (f'<a class="bb-go" href="{root}{sp.sp["slug"]}/conferences/{pg[0]}/">{esc(short)} odds, trends &amp; standings &rarr;</a>' if pg else '')
            cards.append(f'<div class="bb-conf">{logo}<div><span class="bb-k">{esc(nick(sp, slug))}</span><b>{name}</b>'
                         f'<span class="bb-conf-l">In conference {_rec(r.get("cf_su"))} &middot; Non-conference {_rec(r.get("nc_su"))}</span>{more}</div></div>')
        if ca and ch and ca == ch and len(cards) == 2:
            cards = cards[:1]
        snap = f'<div class="bb-confs">{"".join(cards)}</div>' if cards else ''
    return (f'<section class="bb-sec bb-tape"><h2>Tale of the Tape</h2><p class="bb-note">This season, before this game.</p>'
            f'<div class="bb-tape-t">{head}{body}</div>{snap}</section>')


def byline(a, root):
    pub = parse(a.get('published'))
    upd = parse(a.get('updated'))
    stamp = f'Published {when_txt(a.get("published"))}' if pub else ''
    if upd and pub and (upd - pub).total_seconds() > 600:
        stamp += f' &middot; Updated {upd.astimezone(ET).strftime("%-I:%M %p ET")}'
    who = author_of(a)
    au = AUTHORS[who]
    # no circle for anyone (Chris, Dec 14 for CD, Dec 17 for DJ) and no beat line under the name; 'av' would bring one back
    av = f'<span class="bb-av" aria-hidden="true">{esc(au["av"])}</span>' if au.get('av') else ''
    return (f'<div class="bb-by"><a class="bb-by-cd" href="{root}{au["dir"]}">{av}'
            f'<span><span class="bb-by-name">by {esc(au["by"])}</span></span></a>'
            f'<span class="bb-by-when">{stamp}</span></div>')


def links_block(a, root):
    sp = sport_of(a['sport'])
    out = []
    try:
        import h2h
        mu = h2h.path(sp.sp, sp.doc, a['away'], a['home'])
    except Exception:
        mu = None
    if mu:
        out.append((f"{nick(sp, a['away'])} vs {nick(sp, a['home'])} matchup", mu))
    for s in ('away', 'home'):
        h = sp.team_href(a[s], '/')
        if h:
            out.append((f"{nick(sp, a[s])} team page", h))
    lab = sports.seo_name(sp.sp)
    out += [(f'{lab} Odds', '/' + sp.odds_page), (f'{lab} Trends', '/' + sp.trends_page), (f'All {lab} Best Bets', '/' + hub_dir(a['sport']))]
    return '<section class="bb-sec"><h2>Keep going</h2><div class="gd-pills">' + ''.join(
        f'<a class="gd-pill" href="{root}{h.lstrip("/")}">{esc(t)}</a>' for t, h in out) + '</div></section>'


def article_html(a, root, now_utc, arts):
    sp = sport_of(a['sport'])
    lab = sports.BY_KEY[a['sport']]['label']
    wk = ''
    _, g = find_game(sp, a.get('game'))
    note = (g or {}).get('note') or ''
    if sp.key == 'ncaaf' and re.search(r'bowl|classic|playoff|championship', note, re.I):
        wk = f" &middot; {esc(note.split(' - ')[0])}"   # a bowl: its name, never ESPN's postseason Week 1
    elif sp.weekly and g and g.get('wk'):
        wk = f" &middot; Week {esc(str(g['wk']).split('-')[-1])}" if str(g['wk']).split('-')[-1].isdigit() else ''
    # a game that has started (Chris, Dec 20: ChatGPT sends people to yesterday's articles and they leave in seconds): a line on
    # top points to today's Best Bets; shown at the build once the game started, else by the page's clock at the start
    st = a.get('start') or ''
    try:
        begun = bool(st) and datetime.fromisoformat(st.replace('Z', '+00:00')) <= now_utc
    except ValueError:
        begun = False
    over = (f'<div class="bb-over" data-bb-st="{esc(st)}"{"" if begun else " hidden"}><span>This game is underway or over.</span>'
            f'<a href="{root}{hub_dir(a["sport"])}">Today&rsquo;s {esc(lab)} Best Bets &rarr;</a></div>'
            + ('' if begun or not st else '<script>(function(){var b=document.querySelector(".bb-over[hidden]");if(!b)return;var t=Date.parse(b.getAttribute("data-bb-st"));'
               'function c(){if(Date.now()>=t){b.hidden=false;return true;}}if(!c())setInterval(c,60000);})();</script>'))
    body = (over + f'<p class="pv-label">{esc(lab)} &middot; Best Bets{wk}</p><h1 class="pv-h1">{esc(a.get("headline") or "")}</h1>'
            + (f'<p class="pv-dek">{esc(a["dek"])}</p>' if a.get('dek') else '') + byline(a, root)
            + img_html(a, root, eager=True)
            + summary_block(a) + bets_block(a, root, now_utc) + take_block(a) + tape_block(a, root)
            + (f'<section class="bb-sec pv-body bb-angle"><h2>The Numbers Behind Our Lean</h2>{daily.to_html(a["angle"])}</section>' if (a.get('angle') or '').strip() else '')
            + odds_snapshot(a, root) + trends_block(a, root)
            # no "How we build Best Bets" line (Chris, Dec 14)
            + links_block(a, root) + daily.FOOT)
    rec = record(arts, now_utc)
    more = sorted([x for x in arts if x['id'] != a['id'] and is_live(x, now_utc)], key=lambda x: x.get('published') or '', reverse=True)[:3]
    tv = (g or {}).get('tv')
    tv = ', '.join(tv) if isinstance(tv, list) else tv
    when = f'{esc(when_txt(a.get("start")))}' + (f' &middot; <span class="bb-tv">{esc(tv)}</span>' if tv else '')   # the channel as plain text (Chris, Dec 18: no link)
    try:
        import h2h
        mu = h2h.path(sp.sp, sp.doc, a['away'], a['home'])
    except Exception:
        mu = None
    side = (f'<section class="pv-side-card bb-game"><p class="bb-k">{when}</p><div class="bb-game-teams">'
            f'{sp.badge(a["away"], 30, root)}<span>{esc(sp.code(a["away"]))}</span><span class="bb-at">@</span><span>{esc(sp.code(a["home"]))}</span>{sp.badge(a["home"], 30, root)}</div>'
            + (f'<a class="bb-go" href="{root}{mu.lstrip("/")}">Full matchup page &rarr;</a>' if mu else '') + '</section>'
            # no record card here (Chris, Dec 14: it's on the Best Bets pages); the 3 latest stories instead
            + ((f'<section class="pv-side-card"><h2 class="pv-side-h">Latest Best Bets</h2>' + ''.join(
                f'<a class="bb-side-link bb-side-art" href="{root}{page_dir(x)}"><span class="bb-c-meta">{esc(sports.BY_KEY[x["sport"]]["label"])} &middot; {esc(when_txt(x.get("start")))}</span>'
                f'<span class="bb-side-vs">{sport_of(x["sport"]).badge(x["away"], 22, root)}<span>{esc(nick(sport_of(x["sport"]), x["away"]))}</span><span class="bb-c-at">vs</span>'
                f'{sport_of(x["sport"]).badge(x["home"], 22, root)}<span>{esc(nick(sport_of(x["sport"]), x["home"]))}</span></span></a>' for x in more) + f'<a class="bb-go" href="{root}{HUB}">All Best Bets &rarr;</a></section>') if more else '')
            + ('<section class="pv-side-card pv-tab"><h2 class="pv-side-h">The Running Tab</h2><p>Free picks and the day&rsquo;s best numbers in your inbox.</p><!--signup:tab--></section>' if __import__('signup').ON else ''))
    ld = json.dumps({'@context': 'https://schema.org', '@type': 'NewsArticle', 'headline': (a.get('headline') or '')[:110],
                     'datePublished': a.get('published'), 'dateModified': a.get('updated') or a.get('published'),
                     'author': ([{'@type': 'Person', 'name': AUTHORS[author_of(a)]['name'], 'url': seo_url() + AUTHORS[author_of(a)]['dir']}] if author_of(a) != 'staff' else [])
                               + [{'@type': 'Organization', 'name': STAFF, 'url': seo_url() + STAFF_DIR}],
                     'publisher': {'@type': 'Organization', 'name': 'Run To Your Bets'},
                     'image': [seo_url() + f"{IMG_DIR}/{a['id']}/1200.jpg"] if (a.get('image') or {}).get('v') else [],
                     'mainEntityOfPage': seo_url() + page_dir(a), 'about': sports_event(sp, a, g)}, ensure_ascii=False).replace('</', '<\\/')
    return (f'<div class="pv bb-art" data-bb="{esc(a["id"])}"><article class="pv-main">{body}</article><aside class="pv-side">{side}</aside></div>'
            f'<script type="application/ld+json">{ld}</script>')


def sports_event(sp, a, g):
    """The game as schema.org SportsEvent (AI search and Google: who, when, where)."""
    team = lambda s: {'@type': 'SportsTeam', 'name': (sp.team(s).get('name') or nick(sp, s))}
    ev = {'@type': 'SportsEvent', 'name': f'{nick(sp, a["away"])} vs {nick(sp, a["home"])}',
          'sport': {'NCAAB': 'College Basketball', 'NCAAF': 'College Football'}.get(sports.BY_KEY[a['sport']]['label'], sports.BY_KEY[a['sport']]['label']), 'startDate': a.get('start'),
          'awayTeam': team(a['away']), 'homeTeam': team(a['home'])}
    venue = (g or {}).get('ven') or (g or {}).get('venue')
    if isinstance(venue, dict):
        venue = venue.get('name') or venue.get('n')
    if isinstance(venue, list):
        venue = ', '.join(str(v) for v in venue if v)
    if venue:
        ev['location'] = {'@type': 'Place', 'name': str(venue)}
    if (g or {}).get('note'):
        ev['description'] = str(g['note'])
    return ev


def seo_url():
    try:
        import seo
        return seo.site_url()
    except Exception:
        return 'https://runtoyourbets.com/'


PAST_PHONE = 3   # phones open with 3 past Best Bets, then More by 3 (Chris, Dec 15)
PAST_FIRST = 6   # past articles shown on a Best Bets page before More (all of them stay on the page)


def record_block(arts, now_utc, key=None):
    """The Best Bets record (Chris, Dec 23): a small card in the Results box's look (Yesterday's Results): All Best Bets,
    then each sport (a sport's page: each segment), Record | Win % | Units; units hidden for guests. It sits at the
    bottom of the page, above the Updated line and the About, with a short line under it."""
    rec = record(arts, now_utc, key)
    def row(label, w, l, p, u):
        n = w + l
        r = f"{w}-{l}" + (f"-{p}" if p else '')
        pct = f"{round(100 * w / n)}%" if n else '-'
        return (f'<div class="ds-row"><span class="ds-label">{esc(label)}</span><span class="ds-right">'
                f'<span class="ds-record ds-col-rec mono">{r}</span><span class="ds-col-pct mono">{pct}</span>'
                f'<span class="ds-col-units">{units_html(round(u, 2))}</span></span></div>')
    if not (rec['w'] + rec['l'] + rec.get('p', 0)):
        return ''
    rows = row(('All ' + sports.BY_KEY[key]['label'] + ' Best Bets') if key else 'All Best Bets', rec['w'], rec['l'], rec.get('p', 0), rec['u'])
    if key:
        rows += ''.join(row(k, v[0], v[1], 0, v[2]) for k, v in rec['by'].items())
    else:
        for sp in sports.SPORTS:
            r = record(arts, now_utc, sp['key'])
            if r['w'] + r['l'] + r.get('p', 0):
                rows += row(sp['label'], r['w'], r['l'], r.get('p', 0), r['u'])
    head = ('<div class="ds-row ds-head"><span></span><span class="ds-right"><span class="ds-col-rec">Record</span>'
            '<span class="ds-col-pct">Win %</span><span class="ds-col-units">Units</span></span></div>')
    return (f'<section class="bb-sec bb-rec"><h2 class="bb-h2">Best Bets Record</h2>'
            f'<div class="daily-summary gm-results"><h3>Every Best Bet, graded at the posted line and price</h3>{head}{rows}</div>'
            '<p class="bb-rec-note">Our staff&rsquo;s picks on the night&rsquo;s biggest games, with our own analysis behind each one. '
            'Not every bet wins, but we track all of them, wins and losses.</p></section>')


SHOW_RECORD_HUB = True   # Chris, Dec 23: the record card on the Best Bets pages (cards and CD's page still follow SHOW_RECORD)
SHOW_RECORD = False   # Chris, Dec 16: Best Bets are editorial (the story, the images, his thoughts): no record or results anywhere


def hub_html(arts, root, now_utc, key=None):
    """A Best Bets page: the title and a short line, Picks | Best Bets under them, sport pills, today's cards,
    every past article (6, then More), then the record."""
    lab = sports.BY_KEY[key]['label'] if key else ''
    mine = [a for a in arts if is_live(a, now_utc) and (not key or a['sport'] == key)]
    upcoming = front_order([a for a in mine if not started(a, now_utc)])
    past = [a for a in mine if started(a, now_utc)]
    keys = []
    for a in [x for x in arts if is_live(x, now_utc)]:
        if a['sport'] not in keys:
            keys.append(a['sport'])
    keys = [sp['key'] for sp in sports.SPORTS if sp['key'] in keys]
    head = (f'<h1 class="pv-h1 bb-hub-h1">{esc(lab + " " if lab else "")}Best Bets &amp; Predictions Today</h1>'
            f'<p class="ix-sub bb-hub-sub">Daily Best Bets, brought to you by the Run To Your Bets Betting Staff. All the top games, plus more.</p>'   # Chris, Dec 16: option 3 (was "Want a human take?"), the index pages' size
            + picks_tabs(root, key)   # under the title and its line, like the Picks pages (Chris, Dec 14)
            + ('' if key else pills(keys, root)))
    if upcoming:   # the same card grid as Home (Chris, Dec 14: no big feature on top)
        # one heading a game day, no count (Chris, Dec 21: "Best Bets for Dec. 21", not "Today · 7 Best Bets")
        days = {}
        for a in upcoming:
            days.setdefault(game_day(a), []).append(a)
        today = ''.join(f'<h2 class="bb-h2">Best Bets for {ap_date(d)}</h2>'
                        f'<div class="bb-grid bb-grid-3">{"".join(card_html(a, root, now_utc) for a in arts_d)}</div>'
                        for d, arts_d in sorted(days.items()))
    else:
        what = f'{lab} ' if lab else ''
        # no card, no Picks / Trends pills (Chris, Dec 15): one plain line
        line = (sports.offseason_line(sports.BY_KEY[key], 'Best Bets') if key and not sports.in_season(sports.BY_KEY[key])
                else f'No {what}Best Bets available at this time. Check back on game day.')   # off-season line (Chris, Dec 18)
        if key and not sports.in_season(sports.BY_KEY[key]):   # the Picks / Parlays off-season box, no pill (Chris, Dec 21)
            today = f'<div class="st-card off-msg"><p>{esc(line)}</p></div>'
        else:
            today = (f'<p class="bb-empty-line">{esc(line)}</p>'
                     + (f'<div class="gd-pills"><a class="gd-pill" href="{root}{HUB}">All Best Bets</a></div>' if key else ''))
    pastb = ''
    if past:   # every Best Bet ever published stays (Chris, Dec 14): 6, then More
        cards = ''.join(card_html(a, root, now_utc, result=SHOW_RECORD).replace('<a class="bb-card', '<a hidden class="bb-card', 1) if i >= PAST_FIRST
                        else card_html(a, root, now_utc, result=SHOW_RECORD).replace('<a class="bb-card', '<a class="bb-card bb-ph', 1) if i >= PAST_PHONE
                        else card_html(a, root, now_utc, result=SHOW_RECORD) for i, a in enumerate(past))
        # More shows the next batch: 6 on a computer, 3 on phones (Chris, Dec 15: phones open with 3)
        js = ('var ph=matchMedia(\'(max-width: 640px)\').matches,g=this.previousElementSibling,n=ph?%d:%d;'
              'if(!ph)g.querySelectorAll(\'.bb-ph\').forEach(function(c){c.classList.remove(\'bb-ph\');});'
              'var h=g.querySelectorAll(\'.bb-card[hidden],.bb-card.bb-ph\');'
              'for(var i=0;i<h.length&&i<n;i++){h[i].hidden=false;h[i].classList.remove(\'bb-ph\');}'
              'if(h.length<=n)this.remove()' % (PAST_PHONE, PAST_FIRST))
        cls = ' bb-more-ph' if len(past) <= PAST_FIRST else ''   # 4-6 past: only phones need More
        btn = f'<button type="button" class="seg-btn bb-past-more{cls}" onclick="{js}">More</button>' if len(past) > PAST_PHONE else ''
        pastb = (f'<h2 class="bb-h2">{"Last " + esc(lab) + " Best Bets" if not upcoming and key else "Past Best Bets"}</h2>'
                 f'<div class="bb-grid">{cards}</div>{btn}')
    return f'<div class="bb-hub">{head}{today}{pastb}{record_block(arts, now_utc, key) if SHOW_RECORD_HUB else ""}</div>'


ABOUT = {
    'cd': ('About CD', '<p>CD built Run To Your Bets around one idea: the first segment of a game is its own bet, with its own numbers. '
           'He covers the pros: the NBA, the NFL, the NHL and, when the season starts, MLB. Every one of his Best Bets is the story, '
           'the spot and the numbers we trust, posted before the game.</p>'),
    'dj': ('About Donovan James', '<p>Donovan James, DJ to our readers, covers college sports for Run To Your Bets: college football, '
           'college basketball and, when its season starts, college baseball. He writes about the pros too. College slates are huge, so DJ goes where the numbers point: '
           'conference splits, travel spots and the first-half lines, the segment this site was built on. Every DJ Best Bet is the story, '
           'the spot and the numbers behind our lean, posted before the game.</p>'),
    'tom': ('About Tom Andersen', '<p>Tom Andersen writes the weekly betting recaps and season report cards for every sport at Run To Your Bets, and covers the NBA, '
            'the NHL and college hoops. '
            'He starts where the games do, with the 1st quarter, the 1st half and the 1st period, and with the spots that shape them: '
            'back-to-backs, travel, rest and who is in goal. Every one of his Best Bets is the story, the spot and the numbers behind '
            'our lean, posted before the game.</p>'),
}


def author_recaps(who, root):
    """The weekly recaps and report cards a writer has up (Tom Andersen's, Chris Dec 27), the newest first."""
    try:
        import recaps
        ds = recaps._order(d for d in recaps.docs() if d.get('author') == who)
        if not ds:
            return ''
        return f'<h2 class="bb-h2">Betting Recaps</h2><div class="rcx-grid">{"".join(recaps._recap_card(d, root) for d in ds[:8])}</div>'
    except Exception as e:   # never stops the page
        print(f'Author recaps skipped: {e!r}')
        return ''


def author_html(arts, root, now_utc, who='cd'):
    """An author's page (Chris, Dec 14; DJ added Dec 17): "Name | Beat", sport pills, the stories 3 a row (6, then More),
    then the record, then About. No circle, no line under the name, no right rail."""
    au = AUTHORS[who]
    live = [a for a in arts if is_live(a, now_utc) and author_of(a) == who]
    keys = [sp['key'] for sp in sports.SPORTS if any(a['sport'] == sp['key'] for a in live)]
    pills = ('<nav class="bb-pills bb-au-pills" aria-label="Sports"><button type="button" class="bb-pill on" data-sp="">All</button>'
             + ''.join(f'<button type="button" class="bb-pill" data-sp="{k}">{sports.pill_name(k, sports.BY_KEY[k]["label"])}</button>' for k in keys)
             + '</nav>') if len(keys) > 1 else ''
    cards = ''.join(card_html(a, root, now_utc, result=SHOW_RECORD) for a in live)
    more = (f'<button type="button" class="seg-btn bb-past-more" id="bbAuMore">More</button>'
            '<script>(function(){var g=document.getElementById("bbAuGrid"),m=document.getElementById("bbAuMore"),sp="",n=6;'
            'function draw(){var k=0,left=0;g.querySelectorAll(".bb-card").forEach(function(c){var ok=!sp||c.getAttribute("data-sp")===sp;'
            'if(ok)k++;c.hidden=!ok||k>n;if(ok&&k>n)left++;});if(m)m.hidden=!left;}'
            'document.querySelectorAll(".bb-au-pills [data-sp]").forEach(function(b){b.addEventListener("click",function(){sp=b.getAttribute("data-sp");n=6;'
            'document.querySelectorAll(".bb-au-pills [data-sp]").forEach(function(x){x.classList.toggle("on",x===b);});draw();});});'
            'if(m)m.addEventListener("click",function(){n+=6;draw();});draw();})();</script>')
    av = f'<span class="bb-av bb-au-av" aria-hidden="true">{esc(au["av"])}</span>' if au.get('av') else ''
    h, about = ABOUT[who]
    ld = json.dumps({'@context': 'https://schema.org', '@type': 'ProfilePage', 'url': seo_url() + au['dir'],
                     'mainEntity': {'@type': 'Person', 'name': au['name'], 'alternateName': 'DJ' if who == 'dj' else None,
                                    'url': seo_url() + au['dir'], 'description': au['desc'],
                                    'worksFor': {'@type': 'Organization', 'name': 'Run To Your Bets', 'url': seo_url()}}},
                    ensure_ascii=False).replace(', "alternateName": null', '').replace('</', '<\\/')
    return (f'<div class="bb-hub bb-author"><div class="bb-au-head">{av}<h1 class="pv-h1 bb-hub-h1">{esc(au.get("h1") or au["name"])}</h1></div>'
            + pills
            + (f'<div class="bb-grid bb-grid-3" id="bbAuGrid">{cards}</div>{more}' if live else '<p class="bb-note">His first Best Bets are on the way.</p>')
            + author_recaps(who, root)
            + (record_block(live, now_utc).replace('{root}', root).replace(f'<a href="{root}{AUTHOR_DIR}">CD&rsquo;s page &rarr;</a>', '') if SHOW_RECORD else '')
            + f'<section class="bb-sec pv-body bb-au-about"><h2>{h}</h2>{about}'
            f'<p>The numbers under each pick come from the same database as the rest of the site, and every Best Bet goes through the '
            f'<a href="{root}{STAFF_DIR}">Run To Your Bets Betting Staff</a> before it posts. <a href="{root}about/">Read the story behind Run To Your Bets</a>.</p></section>'
            + f'{daily.FOOT}<script type="application/ld+json">{ld}</script></div>')


def row_html(S, now_utc, root, hub=False):
    """Today's Best Bets on Home and a sport's page: pinned, then soonest, 3."""
    keys = list(S) if S else []
    arts = [a for a in load() if a['sport'] in keys and on_front(a, now_utc)]
    if not arts:
        return ''
    arts = front_order(arts)
    key = keys[0] if hub and keys else None
    # the link under the cards, like every other block's (Chris, Dec 19)
    more = f'<a class="fr-more" href="{root}{hub_dir(key)}">All Best Bets &rarr;</a>'   # no count (Chris, Dec 19)
    return (f'<section class="fr-sec bb-row" id="best-bets"><div class="fr-head bb-h-row"><h2>Today&rsquo;s Best Bets</h2></div>'
            f'<div class="bb-grid bb-grid-3">{"".join(card_html(a, root, now_utc) for a in arts[:ROW])}</div><div class="fr-links">{more}</div></section>')


# ------------------------------------------------------------------ pages
def pages(now_utc):
    """[(sport key or None, page dir, title, desc, body(root), share image, noindex, kind)]."""
    arts = load()
    live = [a for a in arts if is_live(a, now_utc)]
    out = []
    for a in arts:
        if a.get('status') == 'down' or (a.get('status') == 'live' and not is_live(a, now_utc)):
            continue
        if a.get('status') != 'live':
            continue
        sp = sport_of(a['sport'])
        t = f"{(a.get('headline') or '').strip()} | Run To Your Bets"
        d = (a.get('dek') or a.get('headline') or '')[:300]
        img = f"{IMG_DIR}/{a['id']}/1200.jpg" if (a.get('image') or {}).get('v') else None
        out.append((a['sport'], page_dir(a), t, d, (lambda root, a=a: article_html(a, root, now_utc, live)), img, False, 'article'))
    out.append((None, HUB, 'Best Bets Today: Expert Picks & Predictions | Run To Your Bets', '', (lambda root: hub_html(live, root, now_utc)), None, False, 'hub'))
    for spd in sports.SPORTS:
        k = spd['key']
        out.append((k, hub_dir(k), f"{spd['label']} Best Bets Today: Picks & Predictions | Run To Your Bets", '', (lambda root, k=k: hub_html(live, root, now_utc, k)), None, False, 'hub'))
    for who, au in AUTHORS.items():
        if who == 'staff':
            continue
        out.append((None, au['dir'], au['title'], au['desc'], (lambda root, who=who: author_html(live, root, now_utc, who)), None, False, 'author'))
    return out


def taken_down(now_utc):
    """[(page dir, hub dir)] for articles taken down (their pages forward)."""
    return [(page_dir(a), hub_dir(a['sport'])) for a in load() if a.get('status') == 'down']


def sitemap_dirs(now_utc):
    return [page_dir(a) for a in load() if is_live(a, now_utc)]


# ------------------------------------------------------------------ the admin's data
def market_rows(sp, og):
    """{seg: {mk: {...}}}: the best line and price now for the bet builder."""
    out = {}
    for k, b in (og.get('best') or {}).items():
        row = {}
        for side in ('away', 'home'):
            at = (b.get('ats') or {}).get(side) or {}
            if at.get('line') is not None:
                row.setdefault('ats', {})[side] = [at['line'], at.get('price')]
            ml = (b.get('ml') or {}).get(side)
            if isinstance(ml, (int, float)):
                row.setdefault('ml', {})[side] = [None, ml]
        t = b.get('total') or {}
        if t.get('line') is not None:
            row['total'] = {'over': [t['line'], t.get('over')], 'under': [t['line'], t.get('under')]}
        for side in ('away', 'home'):   # team totals: away_over, away_under, home_over, home_under
            x = (b.get('tt') or {}).get(side) or {}
            if x.get('line') is not None:
                for ou in ('over', 'under'):
                    if isinstance(x.get(ou), (int, float)):
                        row.setdefault('tt', {})[f'{side}_{ou}'] = [x['line'], x[ou]]
        bt = b.get('btts') or {}
        for side in ('yes', 'no'):
            if isinstance(bt.get(side), (int, float)):
                row.setdefault('btts', {})[side] = [None, bt[side]]
        m3 = b.get('ml3') or {}
        for side in ('away', 'draw', 'home'):
            if isinstance(m3.get(side), (int, float)):
                row.setdefault('ml3', {})[side] = [None, m3[side]]
        if row:
            out[k] = row
    full = full_game_row(og)
    for mk, v in full.items():   # the full game: from every book (its best only carries team totals)
        if mk not in (out.get('game') or {}):
            out.setdefault('game', {})[mk] = v
    return out


def full_game_row(og):
    """The full game's bet builder row from every book (Chris, Dec 14: the Game market was missing for bowls):
    the line most books post, then the best price at that line."""
    from collections import Counter
    bk = ((og.get('full') or {}).get('books') or {}).get('game') or {}
    row = {}

    def pick(cands):   # [(line, price)] -> the common line's best price
        cands = [(l, p) for l, p in cands if isinstance(p, (int, float))]
        if not cands:
            return None
        common = Counter(l for l, _ in cands).most_common(1)[0][0]
        return [common, max(p for l, p in cands if l == common)]
    for side in ('away', 'home'):
        x = pick([((b.get(side) or {}).get('line'), (b.get(side) or {}).get('price')) for b in (bk.get('ats') or {}).values()])
        if x and x[0] is not None:
            row.setdefault('ats', {})[side] = x
        prices = [(b.get(side) or {}).get('price') for b in (bk.get('ml') or {}).values()]
        prices = [p for p in prices if isinstance(p, (int, float))]
        if prices:
            row.setdefault('ml', {})[side] = [None, max(prices)]
    for side in ('over', 'under'):
        x = pick([(b.get('line'), (b.get(side) or {}).get('price')) for b in (bk.get('total') or {}).values()])
        if x and x[0] is not None:
            row.setdefault('total', {})[side] = x
    for team in ('away', 'home'):
        for ou in ('over', 'under'):
            x = pick([((b.get(team) or {}).get('line'), ((b.get(team) or {}).get(ou) or {}).get('price')) for b in (bk.get('tt') or {}).values()])
            if x and x[0] is not None:
                row.setdefault('tt', {})[f'{team}_{ou}'] = x
    return row


def candidates(now_utc, days=None):
    """[game] for the admin's queue and the drafter: the next days' games with
    lines, each with a score and the reasons it's suggested, best first."""
    import preview
    st = settings()
    days = st['draft_days'] if days is None else days
    today = now_utc.astimezone(ET).date()
    out = []
    for spd in sports.LAUNCHED:
        sp = sport_of(spd['key'])
        lc = (read_json(os.path.join(sp.dir, 'linecheck.json'), {}) or {}).get('games') or {}
        for d, g in sp.all_games():
            span = 7 if sp.weekly else days
            if not (today.isoformat() <= d <= (today + timedelta(days=span)).isoformat()):
                continue
            if g.get('state') not in (None, 'pre') or not preview.in_league(sp, g):
                continue
            t = parse(g.get('start'))
            if t and t <= now_utc:
                continue
            og = sp.odds_game(d, g)
            mk = market_rows(sp, og)
            if not mk:
                continue
            if sports.MIN_BOOKS.get(sp.key) and (g.get('nb') or 0) < sports.MIN_BOOKS[sp.key]:
                pass
            try:
                tr_items = preview.trends_on(sp, d).get(str(g['id'])) or []
            except Exception:
                tr_items = []
            moves = (lc.get(str(g['id'])) or {}).get('m') or {}
            big = 0.0
            for row in moves.values():
                for m in ('ats', 'ml', 'total'):
                    x = row.get(m)
                    if isinstance(x, dict) and x.get('d') and x.get('kind'):
                        big = max(big, (x.get('pts') or 0) * 2 if x['kind'] == 'line' else (x.get('pct') or 0) / 2)
            note = g.get('note') or ''
            bowl = sp.key == 'ncaaf' and bool(re.search(r'bowl|playoff|championship|classic', note, re.I))
            why = []
            if tr_items:
                why.append(f"{len(tr_items)} trend{'s' if len(tr_items) != 1 else ''}")
            if big:
                why.append('Line move')
            if bowl:
                why.append(note.split(' - ')[0][:40] or 'Bowl')
            score = len(tr_items) + big + (3 if bowl else 0) + (1 if sp.weekly else 0)
            out.append({'sport': sp.key, 'label': spd['label'], 'id': str(g['id']), 'date': d, 'start': g.get('start'),
                        'away': {'slug': g['away'], 'name': nick(sp, g['away']), 'code': sp.code(g['away'])},
                        'home': {'slug': g['home'], 'name': nick(sp, g['home']), 'code': sp.code(g['home'])},
                        'aid': article_id(sp, d, g['away'], g['home']), 'note': note, 'bowl': bowl,
                        'score': round(score, 2), 'why': why, 'markets': mk})
    out.sort(key=lambda c: -c['score'])
    return out


def admin_data(now_utc):
    """ops-n2viaz/bestbets.json: the Best Bets tab's queue, markets and settings."""
    sps = {}
    for spd in sports.SPORTS:
        sp = sport_of(spd['key'])
        segs = [{'key': s['key'], 'tag': s['tag'], 'label': s['label']} for s in sp.segments] + [{'key': 'game', 'tag': 'Game', 'label': 'Full Game'}]
        sps[spd['key']] = {'label': spd['label'], 'slug': spd['slug'], 'segs': segs, 'spread': spread_word(sp)}
    arts = load()
    return {'generated': now_utc.strftime('%Y-%m-%dT%H:%MZ'), 'settings': settings(), 'sports': sps,
            'games': candidates(now_utc, days=3), 'articles': [{k: a.get(k) for k in a} for a in arts[:200]],
            'urls': {a['id']: page_dir(a) for a in arts}}


def write_admin(now_utc):
    write_json(os.path.join(ROOT, 'ops-n2viaz', 'bestbets.json'), admin_data(now_utc))
