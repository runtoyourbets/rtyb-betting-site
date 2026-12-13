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
  /best-bets/cd/                               CD's author page and record
A live article shows on Home and its sport's page from go_live until kickoff
(show: kickoff), pinned first, then soonest start, 3 at a time; after kickoff
it stays on the hubs and its own page, graded after the final at the posted
price. status down: the page forwards to the sport's hub.

Bet it or fade it: for every game in the next days, why bet / fade each team
and why the Over / Under, from the teams' own season rates (10+ games) and
Line Check. {slug}/betfade.json holds the first FREE lines of each box and
the count of the rest; premium/{slug}/betfade.json (private repo) all of them.
Team and matchup pages draw it in the browser (scripts/betfade_client.js); the
article writes it into the page.
"""
import html
import json
import math
import os
import re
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
FREE = 2                 # Bet it or fade it: lines per box everyone sees
BOX_MAX = 5              # lines per box in all
RATE_MIN = 10            # a rate counts with 10+ games
LEAN = 0.58              # 58%+ (or 42% and under) is worth a line
ROW = 3                  # cards on Home and a sport's page
HUB_PAST = 12            # past articles on a hub
DEFAULTS = {'cap': 6, 'take_required': True, 'draft_days': 2, 'draft_time': '08:00'}
ID_RE = re.compile(r'^[a-z0-9][a-z0-9-]{4,140}$')
MK_WORD = {'ats': 'Spread', 'ml': 'Moneyline', 'total': 'Total'}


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
def bet_label(sp, b, short=False):
    """'Rams 1H +3.5', 'Rams ML', '1H Over 20.5' (game segment: no tag)."""
    seg = b.get('seg')
    tag = '' if seg == 'game' else seg_info(sp, seg)['tag'] + ' '
    side, mk = b.get('side'), b.get('mk')
    if mk == 'total':
        return f"{tag}{'Over' if side == 'over' else 'Under'} {num(b.get('line'))}".strip()
    g_side = b.get('team') or ''
    who = sp.code(g_side) if short else nick(sp, g_side)
    if mk == 'ml':
        return f"{who} {tag}ML".replace('  ', ' ')
    return f"{who} {tag}{signed(b.get('line'))}".replace('  ', ' ')


def with_team(a, b):
    """The bet with its team slug (side away / home)."""
    if b.get('side') in ('away', 'home'):
        return dict(b, team=a.get(b['side']))
    return b


# ------------------------------------------------------------------ Bet it or fade it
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
                what = f"Line Check: the {tag}total moved {num(o)} to {num(n)}" if x['kind'] == 'line' else f"Line Check: the {tag}total's price moved to the {'Over' if x['d'] > 0 else 'Under'}"
                boxes[box].append({'id': iid, 'k': kind, 's': s, 'href': odds_href, 'link': 'Odds', 't': what})
                continue
            toward = 'home' if x['d'] > 0 else 'away'
            slug = g[toward]
            box = 'bet_h' if toward == 'home' else 'bet_a'
            if m == 'ats' and x['kind'] == 'line':
                o, n = x['o'][0], x['n'][0]
                if toward == 'away':
                    o, n = -o, -n
                what = f"Line Check: the {tag}{spread_word(sp).lower()} moved {signed(o)} to {signed(n)} toward the {nick(sp, slug)}"
            else:
                what = f"Line Check: the {tag}{'moneyline' if m == 'ml' else spread_word(sp).lower()} price moved toward the {nick(sp, slug)}"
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


def bf_window(sp, today):
    return 7 if sp.weekly else 2


def betfade_all(now_utc, root='/'):
    """Writes {slug}/betfade.json (free lines) and premium/{slug}/betfade.json
    (all) for every launched sport's games in the next days. {key: count}."""
    import preview
    today = now_utc.astimezone(ET).date()
    arts = {(a['sport'], str(a.get('game'))): page_dir(a) for a in load() if is_live(a, now_utc)}
    out = {}
    for spd in sports.LAUNCHED:
        sp = sport_of(spd['key'])
        days = bf_window(sp, today)
        games = []
        for d, g in sp.all_games():
            if not (today.isoformat() <= d <= (today + timedelta(days=days)).isoformat()):
                continue
            if g.get('state') not in (None, 'pre') or not preview.in_league(sp, g):
                continue
            games.append((d, g))
        if not games:
            write_json(os.path.join(ROOT, spd['slug'], 'betfade.json'), {'games': {}})
            out[spd['key']] = 0
            continue
        slugs = {g[s] for _, g in games for s in ('away', 'home')}
        rates = preview.team_rates(sp, today.isoformat(), slugs)
        lc = (read_json(os.path.join(sp.dir, 'linecheck.json'), {}) or {}).get('games') or {}
        pub, full = {}, {}
        for d, g in games:
            boxes, mu = bf_items(sp, g, rates, (lc.get(str(g['id'])) or {}).get('m'), '/')
            if not any(boxes.values()):
                continue
            head = {'date': d, 'start': g.get('start'), 'away': g['away'], 'home': g['home'],
                    'an': nick(sp, g['away']), 'hn': nick(sp, g['home']), 'ac': sp.code(g['away']), 'hc': sp.code(g['home']),
                    'at': (sp.team_href(g['away'], '/') or ''), 'ht': (sp.team_href(g['home'], '/') or ''), 'mu': mu or '',
                    'art': ('/' + arts[(sp.key, str(g['id']))]) if (sp.key, str(g['id'])) in arts else ''}
            full[str(g['id'])] = dict(head, boxes=boxes)
            pub[str(g['id'])] = dict(head, boxes={b: {'free': v[:FREE], 'more': max(0, len(v) - FREE)} for b, v in boxes.items()})
        write_json(os.path.join(ROOT, spd['slug'], 'betfade.json'), {'generated': now_utc.strftime('%Y-%m-%dT%H:%MZ'), 'games': pub})
        write_json(os.path.join(ROOT, 'premium', spd['slug'], 'betfade.json'), {'generated': now_utc.strftime('%Y-%m-%dT%H:%MZ'), 'games': full})
        out[spd['key']] = len(pub)
    return out


def bf_game(key, gid):
    """(public, full) Bet it or fade it for one game from the files just written."""
    sp = sports.BY_KEY[key]
    pub = ((read_json(os.path.join(ROOT, sp['slug'], 'betfade.json'), {}) or {}).get('games') or {}).get(str(gid))
    full = ((read_json(os.path.join(ROOT, 'premium', sp['slug'], 'betfade.json'), {}) or {}).get('games') or {}).get(str(gid))
    return pub, full


BF_ORDER = (('bet_a', 'fade_a'), ('bet_h', 'fade_h'), ('over', 'under'))
BF_MARK = {'up': '+', 'down': '-', 'over': 'O', 'under': 'U'}


def bf_box_html(title, items, more, root, off=()):
    rows = ''.join(f'<li class="bf-li"><span class="bf-mk bf-{esc(it["k"])}" aria-hidden="true">{BF_MARK.get(it["k"], "+")}</span>'
                   f'<span class="bf-t">{esc(it["t"])}' + (f' <a class="bf-go" href="{esc(root + it["href"].lstrip("/"))}">{esc(it["link"])} &rarr;</a>' if it.get('href') else '') +
                   '</span></li>' for it in items if it['id'] not in off)
    if not rows:
        rows = '<li class="bf-li bf-none">Nothing in the numbers for this one yet.</li>'
    lock = (f'<p class="bf-lock" data-bf-more><b>+{more} more</b> for Premium members</p>' if more else '')
    return f'<div class="bf-box"><h3 class="bf-h">{esc(title)}</h3><ul class="bf-ul">{rows}</ul>{lock}</div>'


def bf_html(key, gid, root, off=(), title='Bet it or fade it'):
    """The whole section (static, free lines) for an article."""
    sp = sport_of(key)
    pub, _ = bf_game(key, gid)
    if not pub:
        return ''
    titles = {'bet_a': f"Why bet the {pub['an']}?", 'fade_a': f"Why fade the {pub['an']}?", 'bet_h': f"Why bet the {pub['hn']}?",
              'fade_h': f"Why fade the {pub['hn']}?", 'over': 'Why bet the Over?', 'under': 'Why bet the Under?'}
    rows = ''.join('<div class="bf-row">' + ''.join(bf_box_html(titles[b], pub['boxes'][b]['free'], pub['boxes'][b]['more'], root, off) for b in pair) + '</div>'
                   for pair in BF_ORDER)
    return (f'<section class="bf" data-betfade="{esc(sp.sp["slug"])}|{esc(gid)}" data-bf-static><h2 class="bf-title">{esc(title)}</h2>'
            '<p class="bf-sub">The case for and against each side and the total, from our numbers. Every line links to where the number lives.</p>'
            f'{rows}</section>')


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
    lead = f'<span class="bb-c-lead">Our lean: <b>{esc(bet_label(sp, with_team(a, lb)))}</b>{(" " + esc(price_txt(lb.get("price")))) if lb.get("price") is not None else ""}</span>' if lb else ''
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
            f'<span class="bb-c-title">{esc(title)}</span>{lead}{res}<span class="bb-c-by">{STAFF}</span></span></a>')


def pills(keys, root, current=None, hub=True):
    """Sport pills: All + each sport with an article (links)."""
    out = [f'<a class="bb-pill{" on" if current is None else ""}" href="{root}{HUB}">All</a>']
    for k in keys:
        out.append(f'<a class="bb-pill{" on" if current == k else ""}" href="{root}{hub_dir(k)}">{esc(sports.BY_KEY[k]["label"])}</a>')
    return f'<nav class="bb-pills" aria-label="Sports">{"".join(out)}</nav>'


def picks_tabs(root, key=None, on='bestbets'):
    """Picks | Best Bets as two pills with icons (Chris, Dec 13: option C4, a ticket and a star; the page you're on gold-outlined)."""
    picks = f"{root}{sports.picks_path(key).lstrip('/')}" if key else f"{root}picks/"
    bb = f"{root}{hub_dir(key)}"
    import nav
    cur = ' aria-current="page"'
    star = ('<svg class="bbs-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 3.5l2.6 5.3 5.9.9-4.3 4.1 1 5.8L12 16.8'
            'l-5.2 2.8 1-5.8-4.3-4.1 5.9-.9z"/></svg>')
    return (f'<nav class="bbs-pills" aria-label="Picks and Best Bets"><a class="bbs-pill{" on" if on == "picks" else ""}" href="{picks}"{cur if on == "picks" else ""}>'
            f'{nav._tab_svg("picks", "bbs-ico")}Picks</a>'
            f'<a class="bbs-pill{" on" if on == "bestbets" else ""}" href="{bb}"{cur if on == "bestbets" else ""}>{star}Best Bets</a></nav>')


def odds_snapshot(a, root):
    sp = sport_of(a['sport'])
    og = sp.odds_game(a['date'], {'away': a['away'], 'home': a['home']})
    best = og.get('best') or {}
    cols = []
    keys = [s['key'] for s in sp.segments] + (['game'] if 'game' in best else [])
    for k in keys:
        b = best.get(k) or {}
        cells = []
        for side in ('away', 'home'):
            at = (b.get('ats') or {}).get(side) or {}
            if at.get('line') is not None:
                cells.append(f'<span class="bb-o-cell"><span class="bb-o-team">{esc(sp.code(a[side]))}</span><span class="bb-o-line">{esc(signed(at["line"]))}</span><span class="bb-o-price">{esc(price_txt(at.get("price")))}</span></span>')
        t = b.get('total') or {}
        if t.get('line') is not None:
            cells.append(f'<span class="bb-o-cell"><span class="bb-o-team">O/U</span><span class="bb-o-line">{esc(num(t["line"]))}</span><span class="bb-o-price">{esc(price_txt(t.get("over")))} / {esc(price_txt(t.get("under")))}</span></span>')
        if cells:
            cols.append(f'<div class="bb-o-seg"><span class="mk-h">{esc(seg_info(sp, k)["tag"] if k != "game" else "GAME")}</span><div class="bb-o-cells">{"".join(cells)}</div></div>')
    if not cols:
        return ''
    return (f'<section class="bb-sec"><h2>Odds right now</h2><div class="bb-odds">{"".join(cols)}</div>'
            f'<p class="bb-note">Odds are subject to change. <a href="{root}{sp.odds_page}">All {esc(sports.seo_name(sp.sp))} odds &rarr;</a></p></section>')


def trends_block(a, root):
    import preview
    sp = sport_of(a['sport'])
    try:
        items = preview.trends_on(sp, a['date']).get(str(a.get('game'))) or []
    except Exception:
        items = []
    items = [t for t in items if t.get('text')]
    if not items:
        return ''
    first = items[0]
    rate = f" {round(first['pct'] * 100)}% ({first['w']}-{first['l']})" if first.get('pct') is not None and first.get('n', 0) >= RATE_MIN else ''
    more = len(items) - 1
    mu = None
    try:
        import h2h
        mu = h2h.path(sp.sp, sp.doc, a['away'], a['home'])
    except Exception:
        mu = None
    lock = (f'<div class="bb-tr bb-tr-lock"><span class="bb-k">{more} more trend{"s" if more != 1 else ""} &middot; Premium</span>'
            f'<span class="bb-tr-t">Records and the bet behind each one, on the matchup page.</span>'
            f'<a class="btn-gold bb-btn" href="{root}{(mu or sp.matchups).lstrip("/")}">See them all</a></div>') if more else ''
    return (f'<section class="bb-sec"><h2>Trends &amp; Streaks</h2><div class="bb-trs"><div class="bb-tr"><span class="bb-k">Free</span>'
            f'<span class="bb-tr-t">{esc(first["text"])}{esc(rate)}</span></div>{lock}</div></section>')


def bets_block(a, root, now_utc):
    sp = sport_of(a['sport'])
    rows = []
    for b, r, u in graded(a):
        bt = with_team(a, b)
        res = ''
        if r:
            cls = {'W': 'res-win', 'L': 'res-loss', 'P': 'res-push'}[r]
            res = f'<span class="bb-b-res {cls}">{ {"W": "Won", "L": "Lost", "P": "Push"}[r]} <span data-units>{"+" if u > 0 else ""}{u:.1f}u</span></span>'
        seg = 'Full game' if b.get('seg') == 'game' else seg_info(sp, b.get('seg'))['label']
        rows.append(f'<li class="bb-b"><span class="bb-b-name">{esc(bet_label(sp, bt))}</span><span class="bb-b-price">{esc(price_txt(b.get("price")))}</span>'
                    f'<span class="bb-b-what">{esc(seg)} &middot; {esc(MK_WORD.get(b.get("mk"), "") if b.get("mk") != "ats" else spread_word(sp))} &middot; <span data-units>{num(b.get("u") or 1)}u</span></span>{res}</li>')
    if not rows:
        return ''
    return (f'<section class="bb-sec bb-bets"><div class="bb-h-row"><h2>Our Best Bets</h2><span class="bb-free">Free</span></div>'
            f'<ol class="bb-bl">{"".join(rows)}</ol><p class="bb-note">Odds are subject to change.</p></section>')


def summary_block(a):
    """Quick Summary: the staff's lines on the matchup, then our lean (from the first bet)."""
    sp = sport_of(a['sport'])
    lines = [x.strip() for x in (a.get('summary') or []) if str(x).strip()]
    lb = lead_bet(a)
    if lb:
        lines.append(f"Our lean: {bet_label(sp, with_team(a, lb))}" + (f" ({price_txt(lb.get('price'))})" if lb.get('price') is not None else ''))
    if not lines:
        return ''
    return ('<section class="bb-take bb-sum"><div class="bb-take-h"><span class="bb-take-name">Quick Summary</span></div>'
            '<ul class="bb-sum-ul">' + ''.join(f'<li>{esc(x)}</li>' for x in lines) + '</ul></section>')


def take_block(a):
    """Beyond the Numbers: the script, the story, our own read (was CD's Take)."""
    if not (a.get('take') or '').strip():
        return ''
    return (f'<section class="bb-sec pv-body bb-beyond"><h2>Beyond the Numbers</h2>{daily.to_html(a["take"])}</section>')


def byline(a, root):
    pub = parse(a.get('published'))
    upd = parse(a.get('updated'))
    stamp = f'Published {when_txt(a.get("published"))}' if pub else ''
    if upd and pub and (upd - pub).total_seconds() > 600:
        stamp += f' &middot; Updated {upd.astimezone(ET).strftime("%-I:%M %p ET")}'
    return (f'<div class="bb-by"><a class="bb-by-cd" href="{root}{AUTHOR_DIR}"><span class="bb-av" aria-hidden="true">CD</span>'
            f'<span><span class="bb-by-name">By CD</span><span class="bb-by-sub">With the {STAFF}</span></span></a>'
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
    if sp.weekly and g and g.get('wk'):
        wk = f" &middot; Week {esc(str(g['wk']).split('-')[-1])}" if str(g['wk']).split('-')[-1].isdigit() else ''
    body = (f'<p class="pv-label">{esc(lab)} &middot; Best Bets{wk}</p><h1 class="pv-h1">{esc(a.get("headline") or "")}</h1>'
            + (f'<p class="pv-dek">{esc(a["dek"])}</p>' if a.get('dek') else '') + byline(a, root)
            + img_html(a, root, eager=True)
            + summary_block(a) + bets_block(a, root, now_utc) + take_block(a)
            + (f'<section class="bb-sec pv-body bb-angle"><h2>The Numbers Behind Our Lean</h2>{daily.to_html(a["angle"])}</section>' if (a.get('angle') or '').strip() else '')
            + bf_html(a['sport'], a.get('game'), root, set(a.get('bf_off') or []))
            + odds_snapshot(a, root) + trends_block(a, root)
            + f'<p class="bb-how">How we build Best Bets: the {STAFF} runs every game through our database, our systems and the matchup&rsquo;s story, and CD signs off before it goes up. Some sections are drafted with AI from our numbers and edited by our staff.</p>'
            + links_block(a, root) + daily.FOOT)
    rec = record(arts, now_utc)
    more = [x for x in arts if x is not a and x['sport'] == a['sport'] and is_live(x, now_utc)][:3]
    tv = (g or {}).get('tv')
    tv = ', '.join(tv) if isinstance(tv, list) else tv
    when = f'{esc(when_txt(a.get("start")))}' + (f' &middot; {esc(tv)}' if tv else '')
    try:
        import h2h
        mu = h2h.path(sp.sp, sp.doc, a['away'], a['home'])
    except Exception:
        mu = None
    side = (f'<section class="pv-side-card bb-game"><p class="bb-k">{when}</p><div class="bb-game-teams">'
            f'{sp.badge(a["away"], 30, root)}<span>{esc(sp.code(a["away"]))}</span><span class="bb-at">@</span><span>{esc(sp.code(a["home"]))}</span>{sp.badge(a["home"], 30, root)}</div>'
            + (f'<a class="bb-go" href="{root}{mu.lstrip("/")}">Full matchup page &rarr;</a>' if mu else '') + '</section>'
            f'<section class="pv-side-card"><h2 class="pv-side-h">Best Bets record</h2><p class="bbs-rec">{rec_txt(rec)} {units_html(rec["u"])}</p>'
            f'<p class="bb-note">Every Best Bet graded at its posted price.</p><a class="bb-go" href="{root}{HUB}">All Best Bets &rarr;</a></section>'
            + ((f'<section class="pv-side-card"><h2 class="pv-side-h">More {esc(lab)} Best Bets</h2>' + ''.join(
                f'<a class="bb-side-link" href="{root}{page_dir(x)}">{esc(nick(sport_of(x["sport"]), x["away"]))} vs {esc(nick(sport_of(x["sport"]), x["home"]))}</a>' for x in more) + '</section>') if more else '')
            + '<section class="pv-side-card pv-tab"><h2 class="pv-side-h">The Running Tab</h2><p>Free picks and the day&rsquo;s best numbers in your inbox.</p><!--signup:tab--></section>')
    ld = json.dumps({'@context': 'https://schema.org', '@type': 'NewsArticle', 'headline': (a.get('headline') or '')[:110],
                     'datePublished': a.get('published'), 'dateModified': a.get('updated') or a.get('published'),
                     'author': [{'@type': 'Person', 'name': 'CD', 'url': seo_url() + AUTHOR_DIR}, {'@type': 'Organization', 'name': STAFF}],
                     'publisher': {'@type': 'Organization', 'name': 'Run To Your Bets'},
                     'image': [seo_url() + f"{IMG_DIR}/{a['id']}/1200.jpg"] if (a.get('image') or {}).get('v') else [],
                     'mainEntityOfPage': seo_url() + page_dir(a)}, ensure_ascii=False).replace('</', '<\\/')
    return (f'<div class="pv bb-art" data-bb="{esc(a["id"])}"><article class="pv-main">{body}</article><aside class="pv-side">{side}</aside></div>'
            f'<script type="application/ld+json">{ld}</script>')


def seo_url():
    try:
        import seo
        return seo.site_url()
    except Exception:
        return 'https://runtoyourbets.com/'


def hub_html(arts, root, now_utc, key=None):
    """The hub: Picks | Best Bets, pills, the newest article, today's, then past."""
    lab = sports.BY_KEY[key]['label'] if key else ''
    mine = [a for a in arts if is_live(a, now_utc) and (not key or a['sport'] == key)]
    upcoming = front_order([a for a in mine if not started(a, now_utc)])
    past = [a for a in mine if started(a, now_utc)][:HUB_PAST]
    keys = []
    for a in [x for x in arts if is_live(x, now_utc)]:
        if a['sport'] not in keys:
            keys.append(a['sport'])
    keys = [sp['key'] for sp in sports.SPORTS if sp['key'] in keys]
    head = (picks_tabs(root, key) + f'<h1 class="pv-h1 bb-hub-h1">{esc(lab + " " if lab else "")}Best Bets Today</h1>'
            f'<p class="pv-dek">The {STAFF} analyzed all the numbers and simplified {"today&rsquo;s " + esc(lab) + " slate" if lab else "today&rsquo;s slate"} into a quick summary: our best bets, the story behind each one and our lean. Free, and graded after every game.</p>'
            + ('' if key else pills(keys, root)))
    if upcoming:
        top = upcoming[0]
        feat = (f'<a class="bb-feat st-card" href="{root}{page_dir(top)}">{img_html(top, root, cls="bb-feat-img", eager=True)}'
                f'<span class="bb-feat-body"><span class="pv-label">Newest &middot; {esc(sports.BY_KEY[top["sport"]]["label"])} &middot; {esc(when_txt(top.get("start")))}</span>'
                f'<span class="bb-feat-title">{esc(top.get("headline") or "")}</span>'
                + (f'<span class="bb-c-lead">Our lean: <b>{esc(bet_label(sport_of(top["sport"]), with_team(top, lead_bet(top))))}</b></span>' if lead_bet(top) else '')
                + (f'<span class="bb-c-dek">{esc(top.get("dek"))}</span>' if top.get('dek') else '')
                + f'<span class="bb-c-by">By CD &middot; {STAFF}</span><span class="btn-gold bb-btn">Read the Best Bets</span></span></a>')
        rest = ''.join(card_html(a, root, now_utc) for a in upcoming[1:])
        today = feat + (f'<h2 class="bb-h2">Today &middot; {len(upcoming) - 1} more</h2><div class="bb-grid">{rest}</div>' if rest else '')
    else:
        what = f'{lab} ' if lab else ''
        today = (f'<section class="st-card bb-empty"><p class="bb-empty-h">No {esc(what)}Best Bets available at this time.</p>'
                 f'<p class="bb-note">Check back on game day, or see today&rsquo;s picks and trends.</p><div class="gd-pills">'
                 f'<a class="gd-pill" href="{root}{(sports.picks_path(key) if key else "/picks/").lstrip("/")}">{esc(what)}Picks</a>'
                 f'<a class="gd-pill" href="{root}{(sports.section_path(key, "trends") if key else "/trends/").lstrip("/")}">{esc(what)}Trends</a>'
                 + (f'<a class="gd-pill" href="{root}{HUB}">All Best Bets</a>' if key else '') + '</div></section>')
    rec = record(arts, now_utc, key)
    pastb = (f'<div class="bb-h-row"><h2 class="bb-h2">{"Last " + esc(lab) + " Best Bets" if not upcoming and key else "Past Best Bets"}</h2>'
             f'<span class="bb-rec-line">Best Bets record: {rec_txt(rec)} {units_html(rec["u"])}</span></div>'
             f'<div class="bb-grid">{"".join(card_html(a, root, now_utc, result=True) for a in past)}</div>') if past else ''
    return f'<div class="bb-hub">{head}{today}{pastb}</div>'


def author_html(arts, root, now_utc):
    rec = record(arts, now_utc)
    n = rec['w'] + rec['l']
    pct = f"{round(100 * rec['w'] / n)}%" if n else '-'
    by_sport = {}
    for a in arts:
        if is_live(a, now_utc):
            by_sport.setdefault(a['sport'], []).append(a)
    best = max(((k, record(arts, now_utc, k)['u']) for k in by_sport), key=lambda x: x[1], default=(None, 0))
    tiles = ''.join(f'<div class="bb-tile"><span class="bb-k">{k}</span><span class="bb-tile-v">{v}</span></div>' for k, v in (
        ('Record', rec_txt(rec)), ('Units', units_html(rec['u'])), ('Win rate', pct),
        ('Best sport', esc(sports.BY_KEY[best[0]]['label']) if best[0] else '-')))
    rows = ''.join(f'<li><span>{esc(k)}</span><span>{v[0]}-{v[1]} {units_html(round(v[2], 2))}</span></li>' for k, v in rec['by'].items())
    latest = [a for a in arts if is_live(a, now_utc)][:6]
    return (f'<div class="pv bb-author"><article class="pv-main"><div class="bb-au-head"><span class="bb-av bb-av-big" aria-hidden="true">CD</span>'
            f'<div><h1 class="pv-h1">{AUTHOR}</h1><p class="pv-dek">Founder of Run To Your Bets. First quarters, first halves, first periods.</p></div></div>'
            f'<div class="bb-tiles">{tiles}</div>'
            '<section class="bb-sec pv-body"><h2>About CD</h2><p>CD built Run To Your Bets around one idea: the first segment of a game is its own bet, '
            'with its own numbers. Every Best Bet is built by the Run To Your Bets Betting Staff and signed off by CD, posted before the game at the price we took and graded after the final, wins and losses alike.</p>'
            f'<p>The numbers under each pick come from the same database as the rest of the site. <a href="{root}about/">Read the story behind Run To Your Bets</a>.</p></section>'
            + (f'<h2 class="bb-h2">Latest Best Bets</h2><div class="bb-grid">{"".join(card_html(a, root, now_utc, result=True) for a in latest)}</div>' if latest else '')
            + f'{daily.FOOT}</article><aside class="pv-side">'
            + (f'<section class="pv-side-card"><h2 class="pv-side-h">Record by market</h2><ul class="bb-by-mk">{rows}</ul></section>' if rows else '')
            + f'<section class="pv-side-card"><h2 class="pv-side-h">Why Run To Your Bets</h2><p>The story behind the site.</p><a class="bb-go" href="{root}about/">About &rarr;</a></section>'
            '</aside></div>')


def row_html(S, now_utc, root, hub=False):
    """Today's Best Bets on Home and a sport's page: pinned, then soonest, 3."""
    keys = list(S) if S else []
    arts = [a for a in load() if a['sport'] in keys and on_front(a, now_utc)]
    if not arts:
        return ''
    arts = front_order(arts)
    key = keys[0] if hub and keys else None
    more = f'<a class="bb-more" href="{root}{hub_dir(key)}">All {len(arts)} Best Bets &rarr;</a>' if len(arts) > ROW else f'<a class="bb-more" href="{root}{hub_dir(key)}">All Best Bets &rarr;</a>'
    return (f'<section class="fr-sec bb-row" id="best-bets"><div class="fr-head bb-h-row"><h2>Today&rsquo;s Best Bets</h2>{more}</div>'
            f'<div class="bb-grid bb-grid-3">{"".join(card_html(a, root, now_utc) for a in arts[:ROW])}</div></section>')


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
    out.append((None, AUTHOR_DIR, f'{AUTHOR}: Best Bets Record and Picks | Run To Your Bets',
                'CD, founder of Run To Your Bets: every Best Bet he has signed off on, graded at the posted price, with the record by sport and market.',
                (lambda root: author_html(live, root, now_utc)), None, False, 'author'))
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
        if row:
            out[k] = row
    return out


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
            bowl = sp.key == 'ncaaf' and bool(re.search(r'bowl|playoff|championship', note, re.I))
            why = []
            if tr_items:
                why.append(f"{len(tr_items)} trend{'s' if len(tr_items) != 1 else ''}")
            if big:
                why.append('Line Check move')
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
