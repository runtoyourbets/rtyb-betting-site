"""
Head to head pages: /{sport}/matchups/{a}-vs-{b}/, one per pair of teams,
the two names in alphabetical order (sports.matchup_slug); the other order
is a redirect stub with a canonical to the real page.

Which pairs: every pair in a pro league; college pairs (both Division I /
FBS) that played this season or last, or are scheduled.

The page is static HTML, written once per sport from a shell rendered once.
Its body comes from ONE renderer for every sport (Chris's matchup rebuild,
Nov 28): scripts/matchup_render.js, run in Node by scripts/render_matchups.js
for every pair at once. Pairs with a game near today get every section;
the rest the parts that rarely change. assets/matchup.js only drives the
pills: nothing is fetched and nothing shows "Loading…". A page in the
window is rewritten at most once an hour unless its game's state changes
or the renderer does (RENDER_LOG), so the 10-minute refresh doesn't rewrite hundreds of pages
for every line move.

{slug}/h2h.json, written here by build_data:

  {angle: {game id: [{bet, n, trends: [{t, r}]}]},   the game's trends by bet,
                                                     the most agreeing first
   previewDays: [date, ...]}                         days with a Preview
"""
import html as html_lib
import json
import os
import re
import shutil
import subprocess
import tempfile
import time
from datetime import date, datetime, timedelta, timezone
from itertools import combinations

import premium
import sports
from sport_build import ET, read_json, write_json

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
COLLEGE = ('ncaab', 'ncaaf', 'ncaabase')
ANGLE_DAYS = 4     # the angle: games in the next 4 days
ANGLE_BETS = 4     # bets per game
ANGLE_ROWS = 4     # trends per bet
GOOGLE_AHEAD, GOOGLE_AFTER = 10, 2   # days a matchup page is in Google around its game (google_window)
RENDER_LOG = os.path.join(ROOT, 'data_feed', 'matchup_render.json')   # {page path: [unix time, state]}
FULL_EVERY = 3600  # a window page's sections are redrawn at most this often (seconds)


def esc(s):
    return html_lib.escape(str(s or ''), quote=True)


# ------------------------------------------------------------ the data
def load_doc(sp):
    return read_json(os.path.join(ROOT, sp['slug'], 'sport.json' if sp['key'] == 'nhl' else 'data.json'), {}) or {}


def prev_season(sp):
    """(label, {date: [game]}) of last season, in the shared shape (NHL's
    history.json is its own shape: converted here)."""
    h = read_json(os.path.join(ROOT, sp['slug'], 'history.json'), {}) or {}
    games = h.get('games') or {}
    if isinstance(games, list):
        import nhl_sport
        out = {}
        for g in games:
            if g.get('awayFinal') is None or not g.get('date'):
                continue
            out.setdefault(g['date'], []).append(nhl_sport.game(dict(g, state='FINAL'), g['date']))
        games = out
    # the older kept seasons (Dec 6: three seasons, the archives after the
    # first, in the shared shape): every meeting counts in Head to Head
    doc = load_doc(sp)
    label = h.get('seasonLabel') or ''
    for a in (doc.get('archives') or [])[1:]:
        older = (read_json(os.path.join(ROOT, sp['slug'], a['file']), {}) or {}).get('games') or {}
        for d, day in older.items():
            if d not in games:
                games[d] = day
        if older:
            label = a.get('label') or label   # "since 2024-25": the oldest season counted
    return label, games


def all_games(games):
    for d in sorted(games or {}):
        for g in games[d]:
            yield d, g


def name(doc, key):
    """Pro: the nickname (Celtics); college: the school (North Carolina)."""
    t = (doc.get('teams') or {}).get(key) or {}
    return t.get('short') or t.get('name') or key


def team_part(doc, key):
    t = (doc.get('teams') or {}).get(key) or {}
    return t.get('mu') or sports.team_slug(name(doc, key))


def pair_slug(doc, a, b):
    return sports.matchup_slug(name(doc, a), name(doc, b))


def path(sp, doc, a, b):
    """'/nba/matchups/celtics-vs-kings/', or None when there's no page."""
    teams = doc.get('teams') or {}
    if a not in teams or b not in teams or a == b:
        return None
    return f"{sports.section_path(sp, 'games')}{pair_slug(doc, a, b)}/"


def pairs(sp, doc, prev):
    """[(a, b)] with a page, a first by its URL name."""
    teams = doc.get('teams') or {}
    if sp['key'] in COLLEGE:
        seen = set()
        for games in (doc.get('games') or {}, prev):
            for _, g in all_games(games):
                if g.get('away') in teams and g.get('home') in teams and g['away'] != g['home']:
                    seen.add(frozenset((g['away'], g['home'])))
        out = [tuple(p) for p in seen]
    else:
        out = list(combinations(teams, 2))
    return sorted(tuple(sorted(p, key=lambda k: team_part(doc, k))) for p in out)


def meetings(games, a, b):
    """[(date, game)] between the two teams, oldest first."""
    return [(d, g) for d, g in all_games(games) if {g.get('away'), g.get('home')} == {a, b}]


def header_game(cur, prev):
    """(date, game, 'next' | 'last'): the next meeting this season, else the
    last one (this season or last); None when they never met."""
    nxt = next(((d, g) for d, g in cur if g.get('state') in ('pre', 'in')), None)
    if nxt:
        return nxt + ('next',)
    done = [(d, g) for d, g in prev + cur if g.get('state') == 'final']
    return done[-1] + ('last',) if done else None


# ------------------------------------------------------------ the words
def seg_h1(sp):
    """'1st Quarter & 1st Half', '1st Inning & First Five'."""
    return ' & '.join(s['label'].replace(' Innings', '') for s in sp['segments'])


def when_et(g, d):
    t = g.get('start')
    try:
        dt = datetime.fromisoformat(t.replace('Z', '+00:00')).astimezone(ET)
    except (AttributeError, ValueError):
        return date.fromisoformat(d).strftime('%a, %b %-d, %Y')
    return dt.strftime('%a, %b %-d, %Y · %-I:%M %p ET')


def short_day(d):
    return date.fromisoformat(d).strftime('%b %-d, %Y')


def seg_won(sp, g):
    """The first segment's winner ('away' / 'home' / 'tie'), or None."""
    k = sp['segments'][-1]['key'] if sp['sport_type'] == 'baseball' else sp['segments'][0]['key']
    r = (g.get('res') or {}).get(k) or {}
    sc = r.get('sc')
    if not sc or r.get('na'):
        return None
    return 'away' if sc[0] > sc[1] else 'home' if sc[1] > sc[0] else 'tie'


def mdy(d):
    """11/29/26: the matchup pages' dates."""
    x = date.fromisoformat(d)
    return f'{x.month}/{x.day}/{x.strftime("%y")}'


def meta(sp, doc, a, b, cur, prev, prev_label, head, r=None):
    """{title, h1, desc} by the page's state (scripts/matchup_render.js:
    upcoming / live / final / series_done / never_met) and its segments.
    The title names the shown game's away team first."""
    r = r or {}
    state = r.get('state') or ('upcoming' if head and head[2] == 'next' else 'series_done' if head else 'never_met')
    if state == 'live' and not sports.SHOW_LIVE:
        state = 'upcoming'   # live games hidden (Chris, Nov 29): the pre-game words until it's final
    gm = r.get('game') or ({'d': head[0], 'away': head[1]['away'], 'home': head[1]['home'], 'as': head[1].get('as'), 'hs': head[1].get('hs')} if head else None)
    away, home = (gm['away'], gm['home']) if gm else (a, b)
    seg = sports.seg_words(sp)
    A, H = name(doc, away), name(doc, home)
    title = {'upcoming': f'{A} vs {H} {seg} Odds, Trends & Head to Head',
             'live': f'{A} vs {H} Live: {seg} Odds, Score & Trends',
             'final': f'{A} vs {H} Result: {seg} Closing Lines & Trends',
             'series_done': f'{A} vs {H} Head to Head: {seg} Results & Trends',
             'never_met': f'{A} vs {H} {seg} Matchup: Odds, Trends & Head to Head'}[state] + ' | Run To Your Bets'
    word = {'upcoming': 'Matchup', 'live': 'Live Matchup', 'final': 'Result', 'series_done': 'Head to Head', 'never_met': 'Matchup'}[state]
    h1 = f'{name(doc, a)} vs {name(doc, b)}: {seg_h1(sp)} {word}'
    done = [g for _, g in prev + cur if g.get('state') == 'final']
    since = f' since {prev_label}' if prev_label else ''
    n = len(done)
    hist = f"{n} meeting{'s' if n != 1 else ''}{since}." if n else 'First meeting in our tracked history.'
    segs = sports.segment_summary(sp).lower()
    if state in ('upcoming', 'never_met') and gm:
        desc = f"{sp['label']} {A} vs {H} on {mdy(gm['d'])}: {segs} odds from every book, streaks, trends, situational spots and head to head. {hist}"
    elif state == 'live':
        desc = f"{sp['label']} {A} vs {H} live: the {segs} score, closing lines, streaks, trends and head to head. {hist}"
    elif state in ('final', 'series_done') and gm and gm.get('as') is not None and gm.get('hs') is not None:
        w = away if gm['as'] > gm['hs'] else home if gm['hs'] > gm['as'] else None
        score = f"{max(gm['as'], gm['hs'])}-{min(gm['as'], gm['hs'])}"
        res = f'{name(doc, w)} won {score}' if w else f'tied {score}'
        desc = f"{sp['label']} {A} vs {H} on {mdy(gm['d'])}: {res}. {segs.capitalize()} closing lines and results, trends and head to head. {hist}"
    else:
        desc = f"{sp['label']} {A} vs {H}: {segs} odds, trends, streaks and head to head. {hist}"
    return {'title': title, 'h1': h1, 'desc': desc}


# ------------------------------------------------------------ the page
def game_line(doc, g):
    if g.get('state') == 'final' and g.get('as') is not None and g.get('hs') is not None:
        ot = f" {g['ot']}" if g.get('ot') else ''
        return f"{esc(name(doc, g['away']))} {g['as']} @ {esc(name(doc, g['home']))} {g['hs']}{esc(ot)}"
    return f"{esc(name(doc, g['away']))} @ {esc(name(doc, g['home']))}"


def crumb(sp, pair_name, root):
    m = sports.section_path(sp, 'games')
    return (f'<nav class="gd-crumb" aria-label="Breadcrumb"><a href="{root}{sp["slug"]}/">{esc(sports.seo_name(sp))}</a>'
            f'<span aria-hidden="true">›</span><a href="{root}{m.lstrip("/")}">Matchups</a>'
            f'<span aria-hidden="true">›</span><span aria-current="page">{esc(pair_name)}</span></nav>')


# the shell's title, H1 and body (the body has #sportApp, so lighten() adds the page code)
TOKENS = ('@@H2H_TITLE@@', '@@H2H_H1@@', '<div id="mxBody" data-h2h-body></div>')


def script_version():
    """A short hash of assets/matchup.js and assets/team_trends.js for their script tags (changes only with the code)."""
    import hashlib
    h = hashlib.sha1()
    for name in ('matchup.js', 'team_trends.js'):
        with open(os.path.join(ROOT, 'assets', name), 'rb') as f:
            h.update(f.read())
    return h.hexdigest()[:10]


def renderer_version():
    """A short hash of the renderer and the page script (in the RENDER_LOG state key)."""
    import hashlib
    h = hashlib.sha1()
    for f in ('scripts/matchup_render.js', 'assets/matchup.js', 'assets/team_trends.js', 'template.html'):
        with open(os.path.join(ROOT, f), 'rb') as fh:
            h.update(fh.read())
    return h.hexdigest()[:8]


def render(sp, doc, prev_label, prev, pairs_list, root, now_utc=None):
    """{page slug: {html, state, full, game}} from scripts/render_matchups.js."""
    now_utc = now_utc or datetime.now(timezone.utc)
    data = 'sport.json' if sp['key'] == 'nhl' else 'data.json'
    inp = {'sport': sp['key'], 'slug': sp['slug'], 'label': sp['label'], 'root': root,
           'today': now_utc.astimezone(ET).date().isoformat(), 'now': int(now_utc.timestamp() * 1000),
           'dataFile': os.path.join(ROOT, sp['slug'], data), 'prevLabel': prev_label, 'prevGames': prev,
           'pairs': [[a, b, pair_slug(doc, a, b)] for a, b in pairs_list]}
    with tempfile.TemporaryDirectory() as tmp:
        src, dst = os.path.join(tmp, 'in.json'), os.path.join(tmp, 'out.json')
        with open(src, 'w', encoding='utf-8') as f:
            json.dump(inp, f)
        run = subprocess.run(['node', os.path.join(ROOT, 'scripts', 'render_matchups.js'), src, dst], capture_output=True, text=True)
        if run.returncode != 0:
            raise RuntimeError(f"render_matchups ({sp['key']}): {run.stderr[-2000:]}")
        with open(dst, encoding='utf-8') as f:
            return json.load(f)


def write_pages(sp, shell, now_utc=None):
    """Every pair's page and its stub; folders of pairs no longer shown are
    removed. shell: the sport's page, rendered once with TOKENS (and the
    __META_DESC__ meta tag), already lightened. Returns the page count."""
    doc = load_doc(sp)
    if not doc.get('teams'):
        return 0
    from build_site import redirect_page_html
    prev_label, prev = prev_season(sp)
    folder = sports.section_path(sp, 'games').strip('/')
    base = os.path.join(ROOT, folder)
    root = '../' * 3
    plist = pairs(sp, doc, prev)
    bodies = render(sp, doc, prev_label, prev, plist, root, now_utc)
    log = read_json(RENDER_LOG, {}) or {}
    now = time.time()
    script = (f'<script src="{root}assets/team_trends.js?v={script_version()}" defer></script>'
              f'<script src="{root}assets/matchup.js?v={script_version()}" defer></script>')
    ver = renderer_version()   # a change to the renderer or the page script redraws every page
    want = set()
    for a, b in plist:
        slug = pair_slug(doc, a, b)
        cur, old = meetings(doc.get('games'), a, b), meetings(prev, a, b)
        head = header_game(cur, old)
        r = bodies.get(slug) or {}
        m = meta(sp, doc, a, b, cur, old, prev_label, head, r)
        key = f'{folder}/{slug}'
        dest = os.path.join(base, slug, 'index.html')
        last = log.get(key)
        # a window page: redrawn at most once an hour unless its game's state changed
        idx = indexed(sp, cur)
        goog = idx and google_window(cur, (now_utc or datetime.now(timezone.utc)).astimezone(ET).date())
        hg = head[1] if head and head[2] == 'next' else {}
        goalies = '-'.join(str((hg.get(k) or {}).get('id') or '') + (hg.get(k) or {}).get('status', '')[:1] for k in ('ag', 'hg'))   # a newly confirmed starter redraws the page (Dec 11)
        state = f"{ver}|p{premium.VERSION}|{r.get('state')}|{(r.get('game') or {}).get('state')}|{int(idx) + int(goog)}|{goalies}"
        if r.get('full') and last and last[1] == state and now - last[0] < FULL_EVERY and os.path.exists(dest) \
                and premium_kept(folder, slug, dest):
            want.update((slug, f'{team_part(doc, b)}-vs-{team_part(doc, a)}'))
            continue
        # Premium lockdown (Dec 11): the Premium cards leave the page for the private bundle
        body, items = premium.split_h2h(r.get('html') or '')
        premium.write_bundle(folder, slug, items)
        page = shell.replace(TOKENS[0], esc(m['title'])).replace(TOKENS[1], esc(m['h1']))
        page = re.sub(r'<meta name="description" content="[^"]*">', lambda x: f'<meta name="description" content="{esc(m["desc"])}">', page, count=1)
        if idx and not goog:   # out of Google only (seo.finish leaves any noindex page out of the sitemap)
            page = page.replace('<meta name="description"', '<meta name="googlebot" content="noindex"><meta name="description"', 1)
        if not idx:   # on the site, out of Google's index and the sitemap (seo.finish skips noindex pages)
            page = page.replace('<meta name="description"', '<meta name="robots" content="noindex"><meta name="description"', 1)
        page = page.replace('<div class="page-head">', crumb(sp, f'{name(doc, a)} vs {name(doc, b)}', root) + '<div class="page-head">', 1)
        page = page.replace(TOKENS[2], f'<div id="mxBody">{body}</div>{script}')
        if write(dest, page) or not last or last[1] != state:
            log[key] = [int(now), state]
        other = f'{team_part(doc, b)}-vs-{team_part(doc, a)}'
        write(os.path.join(base, other, 'index.html'), redirect_page_html(f'../{slug}/', keep_query=True, canonical=f'../{slug}/'))
        want.update((slug, other))
    for d in os.listdir(base) if os.path.isdir(base) else []:
        if '-vs-' in d and d not in want and os.path.isdir(os.path.join(base, d)):
            shutil.rmtree(os.path.join(base, d))
    log = {k: v for k, v in log.items() if not k.startswith(folder + '/') or k.split('/')[-1] in want}
    write_json(RENDER_LOG, log)
    return len(want) // 2


def premium_kept(folder, slug, dest):
    """A page kept as it is needs its Premium bundle to match it (a missing or older bundle:
    the page and its bundle are written again)."""
    with open(dest, encoding='utf-8') as f:
        text = f.read()
    a = text.find('<div id="mxBody">')
    b = text.find('</div><script src=', a)
    if a < 0 or b < 0:
        return False
    body = text[a + len('<div id="mxBody">'):b]
    return premium.bundle_ok(folder, slug, body)


def lined(g):
    """A game with a line: 2+ books where the count is saved (sports.MIN_BOOKS), else any saved odds."""
    if g.get('nb') is not None:
        return g['nb'] >= 2
    return bool(g.get('odds')) or bool((g.get('fo') or {}).get('game'))


def indexed(sp, cur):
    """Search (Chris, Dec 10): a college matchup page stays in Google's index and the sitemap only
    when the pair meets this season (the data's season; off-season: the one just played), a game
    with a line or one still to play. The rest stay on the site, noindex, out of the sitemap;
    a rematch on the schedule brings the page back. Pro pages are always indexed."""
    if sp['key'] not in COLLEGE:
        return True
    return any(lined(g) or g.get('state') == 'pre' for _, g in cur)


def google_window(cur, today):
    """Google only (Chris, Dec 30: Google showed the site 2,511 times on Dec 23 and 15 on Dec 28; 8,169 of the
    9,501 pages we asked it to read were matchups, with 2 clicks between them): every sport's matchup page is
    in Google from GOOGLE_AHEAD days before a game until GOOGLE_AFTER days after a lined one. The rest stay on
    the site and in Bing (ChatGPT reads it), out of the sitemap. today: a date."""
    lo, hi = (today - timedelta(days=GOOGLE_AFTER)).isoformat(), (today + timedelta(days=GOOGLE_AHEAD)).isoformat()
    return any(lo <= d <= hi and (lined(g) or g.get('state') == 'pre') for d, g in cur)


def write(p, text):
    """Writes only when the text changed (the refresh rebuilds every page);
    True when it wrote."""
    try:
        with open(p, encoding='utf-8') as f:
            if f.read() == text:
                return False
    except OSError:
        os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'w', encoding='utf-8') as f:
        f.write(text)
    return True


# ------------------------------------------------------------ h2h.json
def build_data(sp, doc, trends_doc, slug_dir, now_utc=None):
    """{slug}/h2h.json: the angle (the game's trends, by bet) for the games
    in the next ANGLE_DAYS days, and the days with a Preview."""
    import hub
    now_utc = now_utc or datetime.now(timezone.utc)
    today = now_utc.astimezone(ET).date().isoformat()
    end = (date.fromisoformat(today) + timedelta(days=ANGLE_DAYS)).isoformat()
    key, slate_games, before = hub.slate(doc, today) if doc.get('games') else (None, [], today)
    slate_ids = {str(g['id']) for g in slate_games}
    cards = [c for c in (((trends_doc.get('slates') or {}).get(key) or {}).get('cards') or [] if key else []) if c.get('mk') != 'tt' and c.get('scope') != 'conf']   # team totals: the Trends page only for now (Dec 6); conference cards too (Dec 17)
    angle = {}
    seqs = {k: hub.team_seqs(doc, before, k) for k in {x[0] for x in hub.market_keys(doc)}}
    for d, g in all_games(doc.get('games')):
        if g.get('state') != 'pre' or d < today or (d > end and str(g['id']) not in slate_ids):
            continue
        groups = hub.game_trends(doc, g, cards if str(g['id']) in slate_ids else [], seqs)
        bets = []
        for (k, m, pick), ts in groups.items():
            rates = [t['rate'] for t in ts if t.get('rate')]
            bets.append((len(ts), sum(rates) / len(rates) if rates else 0, {
                'bet': hub.bet_words(doc, g, k, m, pick), 'n': len(ts),
                'trends': [{'t': t.get('short') or t['text'], 'r': t['rec']} for t in ts[:ANGLE_ROWS]]}))
        bets.sort(key=lambda x: (-x[0], -x[1]))
        if bets:
            angle[str(g['id'])] = [x[2] for x in bets[:ANGLE_BETS]]
    pv = os.path.join(slug_dir, 'preview')
    days = sorted(x for x in os.listdir(pv) if re.fullmatch(r'\d{4}-\d{2}-\d{2}', x)) if os.path.isdir(pv) else []
    write_json(os.path.join(slug_dir, 'h2h.json'), {'angle': angle, 'previewDays': days})
