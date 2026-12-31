"""Futures odds pages (Chris, Dec 14: "easy SEO wins"): /futures/ and /{sport}/futures/ for every sport The Odds API
prices a champion for (scripts/fetch_futures.py: NFL Super Bowl, NBA, NHL Stanley Cup, MLB World Series when it's
offered, March Madness, the College Football Playoff). Each team: the best price across the books (and the book),
the implied chance, and how the price has moved since we first saved it; the team links to its page. Titles carry
the year and the date; FAQPage from the data ("Who is the favorite to win the Super Bowl?"). Chris's own intro per
page: content/futures/{slug}.md. A sport with no saved prices gets no page.
"""
import json
import os
import sys
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fetch_futures as F  # noqa: E402
import front  # noqa: E402
import sports  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONTENT = os.path.join(ROOT, 'content', 'futures')
HUB = 'futures/'
ORDER = ['nfl', 'nba', 'nhl', 'mlb', 'ncaab', 'ncaaf', 'wnba', 'ncaabase']
MANUAL = os.path.join(CONTENT, 'manual')   # Chris's own prices (content/futures/manual/{key}.json) where the feed has none
STALE_DAYS = 21
SHOW = 30   # rows before "Show all" (March Madness prices 360+ teams)


def esc(s):
    return str(s).replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;').replace('"', '&quot;')


def year(key, today):
    if key == 'mlb':
        return today.year if today.month < 11 else today.year + 1
    return today.year + 1 if today.month >= 7 else today.year


# sport -> (the prize, page title (Y = year), H1, the question's words)
WORDS = {
    'nfl': ('Super Bowl', "Super Bowl {Y} Odds: Every NFL Team's Odds to Win", 'Super Bowl Odds {Y}', 'win the Super Bowl'),
    'nba': ('NBA Championship', "NBA Championship Odds {Y}: Every Team's Odds to Win the Finals", 'NBA Championship Odds {Y}', 'win the NBA Finals'),
    'nhl': ('Stanley Cup', "Stanley Cup Odds {Y}: Every NHL Team's Odds to Win the Cup", 'Stanley Cup Odds {Y}', 'win the Stanley Cup'),
    'mlb': ('World Series', "World Series Odds {Y}: Every MLB Team's Odds to Win", 'World Series Odds {Y}', 'win the World Series'),
    'ncaab': ('National Championship', 'March Madness Odds {Y}: Odds to Win the National Championship', 'March Madness Odds {Y}', 'win March Madness'),
    'wnba': ('WNBA Championship', "WNBA Championship Odds {Y}: Every Team's Odds to Win the Finals", 'WNBA Championship Odds {Y}', 'win the WNBA Finals'),
    'ncaabase': ('College World Series', 'College World Series Odds {Y}: Odds to Win the CWS', 'College World Series Odds {Y}', 'win the College World Series'),
    'ncaaf': ('National Championship', 'College Football Playoff Odds {Y}: Odds to Win the National Title', 'College Football National Championship Odds {Y}', 'win the College Football Playoff'),
}


def implied(p):
    return 100 / (p + 100) if p > 0 else -p / (-p + 100)


def price_txt(p):
    return f'+{p}' if p > 0 else str(p)


def pct(x):
    v = x * 100
    if v < 0.1:
        return '<0.1%'
    return f'{v:.1f}%' if v < 1 else f'{round(v)}%'


_SP = {}


def sport(key):
    if key not in _SP:
        _SP[key] = front.Sport(sports.BY_KEY[key])
    return _SP[key]


def team_index(sp):
    """{normalized full name: our team slug} to match The Odds API's names."""
    import fetch_odds_unabated as U
    import oddsapi as A
    out = {}
    for slug, t in (sp.doc.get('teams') or {}).items():
        names = {t.get('name') or ''}
        try:
            names.add(sp.full_name(slug))
        except Exception:
            pass
        for full in filter(None, names):
            out.setdefault(U.norm(full), slug)
            if sp.key in A.COLLEGE:
                out.setdefault(U.norm(A.api_name(sp.key, full)), slug)
    return out


ALIAS = {'Los Angeles Clippers': 'LA Clippers'}   # the books' names where ours differ


def moved(sp, name):
    """A relocated franchise not in the season's teams yet (sports.MOVES: the Houston Comets from 2027): its slug, for the logo."""
    for m in sports.MOVES.get(sp.key, []):
        if (m.get('team') or {}).get('name') == name:
            return m['team']['slug']
    return None


def match(sp, idx, name):
    name = ALIAS.get(name, name)
    import fetch_odds_unabated as U
    import oddsapi as A
    n = U.norm(A.api_name(sp.key, name) if sp.key in A.COLLEGE else name)
    return idx.get(n) or idx.get(U.norm(name))


def rows_of(key):
    """[(name, slug or None, best price, book key, open price)] by the shortest price first, or []."""
    doc = F.load(key) or {}
    prices = doc.get('prices') or {}
    mp = os.path.join(MANUAL, key + '.json')
    man = None
    if os.path.exists(mp):
        with open(mp, encoding='utf-8') as f:
            man = json.load(f)
    if not prices and man:   # the feed has none: the prices Chris typed in (the feed takes over once it has some)
        doc = dict(man, manual=True)
        prices = doc.get('prices') or {}
    elif prices and man and doc.get('source') == 'espn' and manual_age(man, datetime.now(front.ET).date()) <= STALE_DAYS:
        # ESPN has one book (DraftKings): add Chris's other books while they're fresh (Chris, Dec 14: "only 1 book?")
        sp0 = sport(key)
        idx0 = team_index(sp0)
        by_slug = {match(sp0, idx0, n): n for n in prices}
        prices = {n: dict(v) for n, v in prices.items()}
        books = dict(doc.get('books') or {})
        extra = {}
        for n, v in (man.get('prices') or {}).items():
            tgt = by_slug.get(match(sp0, idx0, n)) or n
            for bk, pr in v.items():
                if bk in books:
                    continue   # the feed's own price for that book is newer
                prices.setdefault(tgt, {})[bk] = pr
                extra[bk] = (man.get('books') or {}).get(bk, bk)
        books.update(extra)
        doc = dict(doc, prices=prices, books=books, also=extra and {'books': extra, 'as_of': man.get('as_of')})
    if not prices:
        return [], doc
    sp = sport(key)
    idx = team_index(sp)
    out = []
    for name, by in prices.items():
        if not by:
            continue
        bk = max(by, key=lambda b: by[b])
        out.append((name, match(sp, idx, name), by[bk], bk, (doc.get('open') or {}).get(name), by))
    out.sort(key=lambda r: -implied(r[2]))
    return out, doc


# The books' column order (Chris, Dec 15: "show the books, as many as fit on desktop, 2-3 on phones"): the majors
# first, as on the Odds page, then the rest by name
BOOK_ORDER = ['draftkings', 'fanduel', 'betmgm', 'williamhill_us', 'espnbet', 'fanatics', 'betrivers', 'hardrockbet']
BOOK_SHORT = {'betonlineag': 'BetOnline', 'circasports': 'Circa', 'lowvig': 'LowVig', 'espnbet': 'theScore',
              'williamhill_us': 'Caesars', 'hardrockbet': 'Hard Rock'}


def book_cols(doc):
    books = doc.get('books') or {}
    return sorted(books, key=lambda b: (BOOK_ORDER.index(b) if b in BOOK_ORDER else 99, (books.get(b) or b).lower()))


def bid(b):
    """The Odds API book key -> the site's source id (the ids members pick their books by: prefs, rtyb-mybooks)."""
    import sport_build
    return sport_build.ODDSAPI_BOOKS.get(b, b)


def book_name(doc, b):
    return (doc.get('books') or {}).get(b) or b


def book_logo(doc, b, root, cls='fu-logo'):
    """The book's logo (assets/books/, the Odds page's), else its short name."""
    import sport_build
    src = sport_build.book_logo(sport_build.ODDSAPI_BOOKS.get(b, b))
    name = book_name(doc, b)
    if src:
        return f'<img class="{cls}" src="{root}{src}" alt="{esc(name)}" title="{esc(name)}" loading="lazy">'
    return f'<span class="{cls} fu-logo-txt" title="{esc(name)}">{esc(BOOK_SHORT.get(b, name))}</span>'


def team_cell(sp, name, slug, root, chance=''):
    """Logo + the name (pro: nickname; college: school) on a computer, the code on phones; the chance under the code on phones."""
    ch = f'<em class="fu-ch-m">{chance}</em>' if chance else ''
    if slug:
        nick = sp.full_name(slug) if sp.key not in sports.COLLEGE else (sp.team(slug).get('short') or name)   # Chris, Dec 15: pro teams spelled out
        code = sp.code(slug)
        href = sp.team_href(slug, root) if hasattr(sp, 'team_href') else ''
        t = sp.team(slug) or {}
        few = esc(t.get('nickname') or t.get('short') or code) if sp.key not in sports.COLLEGE else esc(t.get('short') or name)
        label = (f'{sp.badge(slug, 24, root)}<span class="fu-nm"><span class="fu-nm-d">{esc(nick)}</span>'
                 f'<span class="fu-nm-m">{esc(code)}</span><span class="fu-nm-f">{few}</span>{ch}</span>')
        return f'<a class="fu-team gm-team" href="{href}" title="{esc(name)}">{label}</a>' if href else f'<span class="fu-team">{label}</span>'
    mv = moved(sp, name)   # the Comets' logo before they're in the season's teams (Chris, Dec 15)
    logo = icons_logo(sp.key, mv, 24, root) if mv else ''
    code = next((m['team']['code'] for m in sports.MOVES.get(sp.key, []) if m['team']['slug'] == mv), None) if mv else None
    nick = next((m['team']['nickname'] for m in sports.MOVES.get(sp.key, []) if m['team']['slug'] == mv), None) if mv else None
    return (f'<span class="fu-team">{logo}<span class="fu-nm"><span class="fu-nm-d">{esc(name)}</span><span class="fu-nm-m">{esc(code or sports.other_code(sp.key, name))}</span>'
            f'<span class="fu-nm-f">{esc(nick or name)}</span>{ch}</span></span>')


def icons_logo(key, slug, size=24, root='__ROOT__/'):
    import icons
    return icons.team_logo(key, slug, size, root=root) or ''


def intro(slug):
    p = os.path.join(CONTENT, slug + '.md')
    if not os.path.exists(p):
        return ''
    import daily
    with open(p, encoding='utf-8') as f:
        return f'<div class="tv-intro pv-body">{daily.to_html(f.read())}</div>'


def manual_age(doc, today):
    try:
        return (today - datetime.strptime(doc['as_of'], '%Y-%m-%d').date()).days
    except Exception:
        return 0


def words_and(xs):
    xs = list(xs)
    return ', '.join(xs[:-1]) + ' and ' + xs[-1] if len(xs) > 1 else ''.join(xs)


def updated_txt(doc):
    if doc.get('manual'):
        try:
            d = datetime.strptime(doc['as_of'], '%Y-%m-%d')
            when = d.strftime('%a, %b ') + str(d.day)
        except Exception:
            when = ''
        by = doc.get('as_of_by') or {}   # each book's own date, newest first
        if len(set(by.values())) > 1:
            out = []
            for b in sorted(by, key=lambda b: by[b], reverse=True):
                d = datetime.strptime(by[b], '%Y-%m-%d')
                late = (datetime.now(front.ET).date() - d.date()).days > STALE_DAYS
                out.append(f'{book_name(doc, b)} as of {d.strftime("%b ")}{d.day}' + (' (may be out of date)' if late else ''))
            return 'Odds: ' + ', '.join(out)
        books = words_and((doc.get('books') or {}).values())
        old = manual_age(doc, datetime.now(front.ET).date()) > STALE_DAYS
        return f'{books} odds as of {when}' + (' (may be out of date)' if old else '')
    try:
        t = datetime.fromisoformat(doc['updated'].replace('Z', '+00:00')).astimezone(front.ET)
        txt = t.strftime('%a, %b %-d, %-I:%M ') + ('a.m.' if t.hour < 12 else 'p.m.') + ' ET'
    except Exception:
        return ''
    if doc.get('also'):   # ESPN's DraftKings plus Chris's books
        try:
            d = datetime.strptime(doc['also']['as_of'], '%Y-%m-%d')
            txt += '; ' + ' and '.join(doc['also']['books'].values()) + ' as of ' + d.strftime('%b ') + str(d.day)
        except Exception:
            pass
    return txt


SHOW_COLLEGE = 50   # college sports: 50 rows, then Show all (Chris, Dec 15); pro sports show every team
TROPHY = ('<svg class="sport-icon fu-trophy" viewBox="0 0 24 24" aria-hidden="true" focusable="false"><path fill="currentColor" '
          'd="M7 3h10v2h3v3a4 4 0 0 1-4 4h-.3A5 5 0 0 1 13 14.9V18h3v3H8v-3h3v-3.1A5 5 0 0 1 8.3 12H8a4 4 0 0 1-4-4V5h3zm0 4H6v1a2 2 0 0 0 1 1.7zm10 0v2.7A2 2 0 0 0 18 8V7z"/></svg>')
PILL = {'nfl': 'Super Bowl', 'nba': 'NBA Finals', 'nhl': 'Stanley Cup', 'mlb': 'World Series', 'ncaab': 'March Madness',
        'ncaaf': 'College Football Playoff', 'wnba': 'WNBA Finals', 'ncaabase': 'College World Series'}


def table(key, rows, doc, root, limit=None, search=False):
    sp = sport(key)
    cols = book_cols(doc)
    cap = None if limit else (SHOW_COLLEGE if key in sports.COLLEGE else None)
    lis = []
    for i, (name, slug, p, bk, _was, by) in enumerate(rows[:limit] if limit else rows):
        hide = ' hidden' if cap and i >= cap else ''
        ch = pct(implied(p))
        cells = ''.join(f'<span class="fu-bk{" fu-best" if by.get(b) == p else ""}" data-k="{n + 1}" data-bid="{esc(bid(b))}">{price_txt(by[b]) if b in by else "-"}</span>'
                        for n, b in enumerate(cols))
        q = f'{name} {sp.code(slug) if slug else ""}'.lower()
        lis.append(f'<li class="fu-row" data-q="{esc(q)}"{hide}>{team_cell(sp, name, slug, root, ch)}'
                   f'<span class="fu-i">{esc(ch)}</span>{cells}</li>')
    more = ''
    if cap and len(rows) > cap:
        more = ('<button type="button" class="seg-btn bb-past-more fu-more" onclick="var l=this.parentNode.querySelector(\'.fu-list\');'
                'l.querySelectorAll(\'.fu-row[hidden]\').forEach(function(r){r.hidden=false});l.dataset.all=1;this.remove()">Show all teams</button>')
    head = ('<div class="fu-head"><span class="fu-th-t">Team<span class="fu-th-m">Chance %</span></span><span class="fu-i">Chance</span>'
            + ''.join(f'<span class="fu-bk" data-k="{n + 1}" data-bid="{esc(bid(b))}">{book_logo(doc, b, root)}</span>' for n, b in enumerate(cols)) + '</div>')
    find = ''
    if search:
        find = ('<label class="fu-find"><span class="fu-find-ico" aria-hidden="true"><svg viewBox="0 0 24 24"><path fill="currentColor" '
                'd="M10 4a6 6 0 1 0 3.7 10.7l4.8 4.8 1.4-1.4-4.8-4.8A6 6 0 0 0 10 4m0 2a4 4 0 1 1 0 8 4 4 0 0 1 0-8"/></svg></span>'
                '<input type="search" class="fu-q" placeholder="Search teams" aria-label="Search teams" autocomplete="off" oninput="'
                'var c=this.closest(\'.fu-wrap\'),q=this.value.trim().toLowerCase(),l=c.querySelector(\'.fu-list\'),cap=+l.dataset.cap||0,n=0,b=c.querySelector(\'.fu-more\');'
                'l.querySelectorAll(\'.fu-row\').forEach(function(r,i){var ok=q?r.dataset.q.indexOf(q)>-1:(!cap||l.dataset.all||i<cap);r.hidden=!ok;if(ok)n++});'
                'if(b)b.hidden=!!q;c.querySelector(\'.fu-none\').hidden=n>0"></label>')
        # your books (Chris, Dec 18): a gear by the search, the setup's books step (members) or Join free (guests)
        find = (f'<div class="fu-tools">{find}<button type="button" class="fu-gear" data-fu-books data-join="{root}register/" '
                'aria-label="Your sportsbooks" title="Your sportsbooks"><svg viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" '
                'd="M19.4 13a7.5 7.5 0 0 0 0-2l2.1-1.6-2-3.5-2.5 1a7.6 7.6 0 0 0-1.7-1L15 3.3h-4l-.4 2.6a7.6 7.6 0 0 0-1.7 1l-2.5-1-2 3.5L6.5 11a7.5 7.5 0 0 0 0 2l-2.1 1.6 2 3.5 2.5-1a7.6 7.6 0 0 0 1.7 1l.4 2.6h4l.4-2.6a7.6 7.6 0 0 0 1.7-1l2.5 1 2-3.5zM13 15.5a3.5 3.5 0 1 1 0-7 3.5 3.5 0 0 1 0 7z" transform="translate(-1 0)"/></svg>'
                '<span>Your books</span></button></div>')
    capattr = f' data-cap="{cap}"' if cap else ''
    none = '<p class="fu-none tv-foot" hidden>No team matches that search.</p>' if search else ''
    few = ' fu-few' if len(cols) <= 2 else ''   # 1 or 2 books: room for the nickname on phones (Chris, Dec 15)
    return (f'<div class="fu-wrap">{find}<div class="fu-card{few}">{head}<ol class="fu-list"{capattr}>{"".join(lis)}</ol>{none}</div>{more}</div>')


def pills(root, cur, keys):
    out = [f'<a class="bb-pill fu-pill{" on" if cur is None else ""}" href="{root}{HUB}">{TROPHY}<span><span class="nm-full">All futures</span><span class="nm-abbr">All</span></span></a>']
    import icons
    for k in keys:
        out.append(f'<a class="bb-pill fu-pill{" on" if cur == k else ""}" href="{root}{sports.BY_KEY[k]["slug"]}/futures/">'
                   f'{icons.sport_icon(k)}<span>{sports.pill_name(k, PILL.get(k, WORDS[k][0]))}</span></a>')
    return f'<nav class="bb-pills fu-pills" aria-label="Futures">{"".join(out)}{sd_pill(cur, root)}{series_pill(cur, root)}</nav>'


def tools(root, key):
    """The betting tools at the bottom of every futures page (Chris, Dec 28)."""
    try:
        import ride_tools as T
        keys = [T.LIR, T.PLC, T.BSS] if key and key not in ('nfl', 'ncaaf', 'ncaab') else [T.SDC, T.LIR, T.PLC]
        return T.strip(root, keys, 'Betting tools', 'See what a run pays before you bet on one.')
    except Exception:   # noqa: BLE001
        return ''


def series_pill(key, root):
    """The Series Price tool, on the futures pages of the leagues that play series (Chris, Dec 31)."""
    import ride_tools as T
    import series_price
    if key not in series_price.LENGTHS or not os.path.exists(os.path.join(ROOT, sports.BY_KEY[key]['slug'], 'power-ratings')):
        return ''
    return (f'<a class="bb-pill fu-pill fu-sd" href="{root}{T.SER}#{key}"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" '
            f'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{T.CARDS[T.SER][2]}</svg><span>Series Price</span></a>')


def sd_pill(key, root):
    """A gold Sudden Death pill at the end of the sport pills, its Betting Tools icon and color, no sentence (Chris, Dec 29):
    its page, opened on this sport's tournament (key None, the index: every tournament)."""
    try:
        import ride_tools as T
        import sudden_death
        built = sudden_death.all_built()
        if not (built.get(sudden_death.KINDS.get(key)) if key else built):
            return ''
        at = f'#{sudden_death.KINDS[key]}' if key else ''
        return (f'<a class="bb-pill fu-pill fu-sd" href="{root}{T.SDC}{at}"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" '
                f'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{T.CARDS[T.SDC][2]}</svg><span>Sudden Death</span></a>')
    except Exception:   # noqa: BLE001
        return ''


def has_page(key):
    """Whether the sport has a futures page (saved prices or Chris's typed-in ones), for the Odds pages' Futures pill."""
    try:
        live = {x['key'] for x in sports.SPORTS if x.get('launched')}
        return key in live and bool(rows_of(key)[0])
    except Exception:
        return False


def odds_pill(href):
    """The Futures pill on the Odds pages (Chris, Dec 15): under RTYB 101 on a sport's Odds page, above the books box
    on the Odds index; purple, a gold trophy, just "Futures"."""
    return (f'<a class="fu-ft" href="{href}"><svg class="fu-ft-ico" viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" '
            'd="M7 3h10v2h3v3a4 4 0 0 1-4 4h-.3A5 5 0 0 1 13 14.9V18h3v3H8v-3h3v-3.1A5 5 0 0 1 8.3 12H8a4 4 0 0 1-4-4V5h3zm0 4H6v1a2 2 0 0 0 1 1.7zm10 0v2.7A2 2 0 0 0 18 8V7z"/></svg>'
            '<span>Futures</span><span aria-hidden="true">&rarr;</span></a>')


def books_box(root):
    """'Want to see your books?' (Chris, Dec 15: the Odds index's books box on futures too; prefs_client hints / futures)."""
    import prefs
    return prefs.hint_html('futures', root)


def rail(root, cur, data, today):
    """Desktop right rail (Chris, Dec 15): every other sport's top 3."""
    import icons
    secs = ''
    for k, (rows, doc) in data.items():
        if k == cur:
            continue
        sp = sport(k)
        href = f'{root}{sports.BY_KEY[k]["slug"]}/futures/'
        lis = ''
        for name, slug, p, bk, _w, _by in rows[:3]:
            t = sp.team(slug) if slug else {}
            nm = t.get('short') or name
            logo = sp.badge(slug, 20, root) if slug else ''
            lis += (f'<li><a class="fu-r-team gm-team" href="{href}">{logo}<span>{esc(nm)}</span></a>'
                    f'<span class="fu-r-p">{price_txt(p)}</span></li>')
        secs += (f'<section class="fu-r-sec"><h2 class="fu-r-h"><a href="{href}">{icons.sport_icon(k)}<span>{esc(PILL.get(k, WORDS[k][0]))} odds</span></a></h2>'
                 f'<ol class="fu-r-list">{lis}</ol><a class="fr-more" href="{href}">All {esc(PILL.get(k, WORDS[k][0]))} odds &rarr;</a></section>')
    return f'<aside class="fu-rail" aria-label="Other futures">{secs}</aside>' if secs else ''


def hub_box(key, root):
    """The futures box at the bottom of each sport's arena (Chris, Dec 15): "{prize} Odds" as the section heading,
    then Team | Odds for the top 5 at the best price (the full name, college school + nickname, on a computer; the
    code on phones), each team linked, then All {prize} odds. No prices saved: "No {prize} futures odds are listed
    at this time. Check back soon."."""
    if key not in ORDER or key not in PILL:
        return ''
    try:
        rows, doc = rows_of(key)
    except Exception:
        rows, doc = [], {}
    sp = sport(key)
    prize = PILL[key]
    head = f'<div class="fr-head"><h2>{esc(prize)} Odds</h2></div>'
    if not rows:
        return (f'<section class="fr-sec fu-hubbox" id="futures">{head}<div class="fu-r-sec">'
                f'<p class="fu-hb-none">No {esc(prize)} futures odds are listed at this time. Check back soon.</p></div></section>')
    href = f'{root}{sports.BY_KEY[key]["slug"]}/futures/'
    lis = ''
    for name, slug, p, bk, _w, _by in rows[:5]:
        t = sp.team(slug) if slug else {}
        full = (t.get('name') or name) if slug else name
        code = sp.code(slug) if slug else sports.other_code(key, name)
        logo = sp.badge(slug, 20, root) if slug else ''
        nm = f'<span class="fu-hb-d">{esc(full)}</span><span class="fu-hb-m">{esc(code)}</span>'
        th = sp.team_href(slug, root) if slug and hasattr(sp, 'team_href') else ''
        team = (f'<a class="fu-r-team gm-team" href="{th}" title="{esc(full)}">{logo}{nm}</a>' if th
                else f'<span class="fu-r-team" title="{esc(full)}">{logo}{nm}</span>')
        lis += f'<li>{team}<span class="fu-r-p">{price_txt(p)}</span></li>'
    return (f'<section class="fr-sec fu-hubbox" id="futures">{head}<div class="fu-r-sec">'
            f'<div class="fu-hb-th"><span>Team</span><span>Odds</span></div><ol class="fu-r-list">{lis}</ol>'
            f'<a class="fr-more" href="{href}">All {esc(prize)} odds &rarr;</a></div></section>')


# A line about each sport's prize for the page's About (Chris, Dec 15: "better SEO at the bottom")
ABOUT = {
    'ncaaf': ('The 2026 College Football Playoff is 12 teams: the Big Ten, SEC, ACC and Big 12 champions, the top Group of Six '
              'team and seven at-large teams, with the four highest-ranked teams getting a bye. The first round is played on campus, '
              'the quarterfinals and semifinals are New Year\'s Six bowls, and the national championship is Monday, Jan. 25, '
              '2027, at Allegiant Stadium in Las Vegas. Once the bracket is set, a futures price is the odds of winning three '
              'or four straight games, not just the next one.'),
    'nfl': ('Super Bowl LXI is Sunday, Feb. 14, 2027, at SoFi Stadium in Inglewood, California. Fourteen teams make the NFL '
            'playoff, and only the top seed in each conference gets a bye, so most teams need four straight wins to lift the Lombardi Trophy.'),
    'nba': 'The NBA Finals end four best-of-seven rounds, 16 wins in all, with the play-in tournament setting the last seeds in each conference.',
    'nhl': 'The Stanley Cup goes to the team that wins four best-of-seven rounds, 16 wins in all, from a 16-team playoff.',
    'mlb': 'The World Series ends a 12-team MLB playoff; the top two seeds in each league skip the Wild Card round.',
    'ncaab': ('March Madness is single elimination: one loss and you are out. The 2027 tournament is the first with 76 teams, '
              'and the Final Four is Saturday, April 3 and Monday, April 5, 2027, at Ford Field in Detroit.'),
    'wnba': 'The WNBA Finals end the league\'s playoff, a run of best-of series between its top teams.',
    'ncaabase': ('The road to Omaha runs through 16 regionals and 8 super regionals before the eight-team Men\'s College World '
                 'Series at Charles Schwab Field, starting Friday, June 18, 2027.'),
}


# This season's story (Chris, Dec 29: College Baseball first); every fact checked on that date. Update or drop it each season
STORY = {
    'ncaabase': ('What to know for the 2027 season',
                 'The season opens Friday, Feb. 19, 2027. Two of the favorites start at the Shriners Children\'s College Showdown at Globe '
                 'Life Field in Arlington, Texas: Oklahoma gets Arizona, Clemson and TCU, and Texas gets Clemson, TCU and Virginia.',
                 'An SEC team has won the last seven titles, and the books expect more of the same. North Carolina is the one team from '
                 'outside the SEC near the top of the board, after losing to Oklahoma in last year\'s final.',
                 'Oklahoma is also the case for a long shot. The Sooners were +15000 when the 2026 regionals started, so $10 would have '
                 'paid $1,500 on the eventual champion. Most +15000 teams go home in the first weekend, so bet those small.'),
}


# How each market's prices move through the year (Chris, Dec 15: VegasInsider's sections, in our voice)
SEASON = {
    'ncaaf': ('Books open next season\'s prices right after the title game. They move with the transfer portal and spring '
              'practice, again with the preseason polls, and most of all from early November, when the committee\'s weekly rankings '
              'start. Once the 12-team field is set in December, every price is a bracket price.'),
    'nfl': ('Super Bowl prices open the night the last one ends. Free agency in March and the draft in April move them first, then '
            'quarterback injuries and the trade deadline during the season. Seeding and byes in the last weeks decide who has the '
            'easiest road.'),
    'nba': ('Prices open after the Finals and move most in free agency and trades over the summer. In season, the trade deadline '
            'and injuries to stars matter more than the standings, since 16 of 30 teams make the playoff.'),
    'nhl': ('Prices open after the Cup is handed out and move with free agency on July 1, goaltending news and the trade deadline '
            'in March.'),
    'mlb': ('Books post World Series prices once free agency is underway in the winter. They move with signings and trades, '
            'spring training injuries and the July trade deadline, then reset in October, when the short series make favorites shakier.'),
    'ncaab': ('Prices open after the national title game and move with the transfer portal and the preseason polls, then with '
              'conference play. Selection Sunday sets the bracket, and the draw can move a team\'s price more than a big win.'),
    'wnba': ('Prices open in the winter and move most with free agency, the draft in April and injuries during the season.'),
    'ncaabase': ('Prices move with the preseason polls, conference play and, most of all, the 16 regional hosts and the 8 national '
                 'seeds announced at selection time.'),
}
# Fast facts: how the league is built
FACTS = {
    'ncaaf': 'FBS teams play in 10 conferences plus a few independents, Notre Dame the best known. The playoff field is 12 teams.',
    'nfl': '32 teams in two conferences, the AFC and NFC, each with four divisions. A 17-game regular season; 14 teams make the playoff.',
    'nba': '30 teams in the East and West. An 82-game season; the top six in each conference are in, and seeds 7 to 10 play in for the last two spots.',
    'nhl': '32 teams in the East and West. An 84-game season, up from 82 starting in 2026-27; 16 teams make the playoff, eight from each conference.',
    'mlb': '30 teams in the American and National Leagues. A 162-game season; 12 teams make the playoff, six from each league.',
    'ncaab': 'More than 360 Division I teams. The 2027 tournament is the first with 76 teams, up from 68.',
    'wnba': ('A 50-game season in 2027, up from 44. The top eight teams make the playoff regardless of conference: a best-of-three '
             'first round, best-of-five semifinals and a best-of-seven Finals.'),
    'ncaabase': '64 teams in 16 regionals, then 8 super regionals, then eight teams in Omaha: double elimination, then a best-of-three final.',
}
_HIST = None


def history(key):
    global _HIST
    if _HIST is None:
        p = os.path.join(CONTENT, 'history.json')
        _HIST = json.load(open(p, encoding='utf-8')) if os.path.exists(p) else {}
    return _HIST.get(key) or {}


def team_link(sp, idx, name, root, label=None):
    """A team's name linked to its page (Chris, Dec 15: "interlink teams")."""
    slug = match(sp, idx, name)
    href = sp.team_href(slug, root) if slug else None
    return f'<a href="{href}">{esc(label or name)}</a>' if href else esc(label or name)


def history_block(key, root):
    h = history(key)
    rows = h.get('rows') or []
    if not rows:
        return ''
    sp = sport(key)
    idx = team_index(sp)
    champ = next((r for r in rows if not str(r[1]).startswith('Canceled')), None)
    lead = (f'<p>The {team_link(sp, idx, champ[1], root)} are the defending {esc(h.get("label") or WORDS[key][0])} champions. '
            f'Here are the last {len(rows)} champions.</p>') if champ else ''
    trs = ''
    for y, t in rows:
        if str(t).startswith('Canceled'):
            trs += f'<tr><td>{y}</td><td class="fu-h-none">{esc(t)}</td></tr>'
            continue
        slug = match(sp, idx, t)
        logo = sp.badge(slug, 22, root) if slug else ''
        trs += f'<tr><td>{y}</td><td><span class="fu-h-team">{logo}{team_link(sp, idx, t, root)}</span></td></tr>'
    return (f'<h2>{esc(h.get("label") or WORDS[key][0])} champions</h2>{lead}'
            f'<table class="fu-hist"><thead><tr><th>Year</th><th>Champion</th></tr></thead><tbody>{trs}</tbody></table>')


def seo_block(key, rows, doc, root, Y, md):
    """Written from the day's prices: the favorites, what the price means, why shopping books matters (the widest gap
    between books on one team), which book had the best price most often, and the book's margin."""
    sp = sport(key)
    prize, _t, h1, verb = WORDS[key]
    nm = lambda r: short(sp, r[0], r[1])
    top = rows[:3]
    lk = lambda r: (f'<a href="{sp.team_href(r[1], root)}">{esc(nm(r))}</a>' if r[1] and sp.team_href(r[1], root) else esc(nm(r)))
    favs = ', '.join(f'{lk(r)} ({price_txt(r[2])}, {pct(implied(r[2]))})' for r in top)
    paras = [f'<h2>{esc(h1.format(Y=Y))}: who&rsquo;s favored</h2>',
             f'<p>As of {esc(md)}, the favorites to {esc(verb)} are {favs}. Each price is the best one we found across the books, and the chance next to it is what that price implies.</p>']
    if ABOUT.get(key):
        paras += [f'<h2>How the {esc(PILL.get(key, prize))} works</h2>', f'<p>{esc(ABOUT[key])}</p>']
    if STORY.get(key):
        paras += [f'<h2>{esc(STORY[key][0])}</h2>'] + [f'<p>{esc(x)}</p>' for x in STORY[key][1:]]
    paras.append(history_block(key, root))
    f = rows[0]
    if f[2] > 0:
        ex = f'{nm(f)} at {price_txt(f[2])} pays ${f[2]} profit on a $100 bet if they {verb.replace("win ", "win ", 1)}.'
    else:
        ex = f'{nm(f)} at {price_txt(f[2])} means you bet ${-f[2]} to win $100.'
    paras += ['<h2>How to read futures odds</h2>',
              f'<p>A plus price is what a $100 bet wins: {esc(ex)} A futures bet stays open until the season is decided, and your price is '
              'locked when you bet, no matter how the line moves after. The implied chance is 100 divided by (the price + 100) for a plus price.</p>']
    # the widest gap between books on one of the top 10
    gap = None
    for r in rows[:10]:
        by = r[5]
        if len(by) < 2:
            continue
        lo = min(by, key=lambda b: by[b])
        d = by[r[3]] - by[lo]
        if r[2] > 0 and by[lo] > 0 and (not gap or d > gap[0]):
            gap = (d, r, lo)
    ds = sorted((doc.get('as_of_by') or {}).values())   # typed-in books read more than a week apart: no fair comparison
    if ds and (datetime.strptime(ds[-1], '%Y-%m-%d') - datetime.strptime(ds[0], '%Y-%m-%d')).days > 7:
        gap = None
    if gap and gap[0] > 0:
        d, r, lo = gap
        paras += ['<h2>Why the best price matters</h2>',
                  f'<p>The books don&rsquo;t agree. {esc(nm(r))} is {price_txt(r[2])} at {esc(book_name(doc, r[3]))} but {price_txt(r[5][lo])} at '
                  f'{esc(book_name(doc, lo))}: ${d:,} more on the same $100 bet, for the same team. The best price for each team is outlined in green.</p>']
    cnt = {}
    for r in rows:
        for b, v in (r[5].items() if len(r[5]) > 1 else ()):   # only teams priced by 2+ books
            if v == r[2]:
                cnt[b] = cnt.get(b, 0) + 1
    if cnt and len(doc.get('books') or {}) > 1:
        b = max(cnt, key=cnt.get)
        tot = sum(implied(r[2]) for r in rows) * 100
        paras.append(f'<p>{"As of " + esc(md) + "," if doc.get("manual") else "Today"} {esc(book_name(doc, b))} has the best price on more teams than any other book. '
                     + (f'Added up, the best prices imply a {round(tot)}% chance for the field. Anything over 100% is the books&rsquo; margin, '
                        'so the true chances are a little lower than the ones shown.</p>' if tot > 100 else '</p>'))
    # movers since we started saving prices (once there's a week of them)
    try:
        since = datetime.strptime(doc.get('opened') or '', '%Y-%m-%d').date()
    except Exception:
        since = None
    if since and (datetime.now(front.ET).date() - since).days >= 7:
        mv = [(implied(r[2]) - implied(r[4]), r) for r in rows[:25] if r[4] is not None and r[4] != r[2]]
        mv.sort(key=lambda x: -abs(x[0]))
        if mv:
            when = since.strftime('%b ') + str(since.day)
            bits = [f'{nm(r)} {"shortened" if d > 0 else "drifted"} from {price_txt(r[4])} to {price_txt(r[2])}' for d, r in mv[:3]]
            paras += ['<h2>Movers</h2>', f'<p>Since we started tracking on {esc(when)}: {esc("; ".join(bits))}. A shorter price means the books think the team&rsquo;s chances went up.</p>']
    paras += ['<h2>How futures odds move during the year</h2>', f'<p>{esc(SEASON.get(key, ""))}</p>',
              '<h2>When to bet futures</h2>',
              '<p>A long shot that keeps winning gets shorter every week, so the value is usually early; a favorite rarely gets '
              'cheaper. Your price is locked the day you bet, so shop every book first. Some books only list the contenders: a dash '
              'means that book has no price on the team.</p>']
    if FACTS.get(key):
        paras += ['<h2>Fast facts</h2>', f'<p>{esc(FACTS[key])}</p>']
    slug = sports.BY_KEY[key]['slug']
    nm_s = sports.BY_KEY[key].get('menu_label') or sports.BY_KEY[key]['label']
    links = [(f'{root}{slug}/odds/', f'{nm_s} odds'), (f'{root}{slug}/teams/', f'{nm_s} teams'),
             (f'{root}{slug}/betting-guide/', f'{nm_s} betting guide'),
             (f'{root}betting-guides/moneyline/', 'Moneyline guide'), (f'{root}tv/{slug}/', 'Games on TV')]
    if key == 'ncaaf':
        links.append((f'{root}tv/bowl-games/', 'Bowl games on TV'))
    links = [(h, t) for h, t in links if os.path.isdir(os.path.join(ROOT, h[len(root):]))]
    pl = ''.join(f'<a class="gd-pill" href="{h}">{esc(t)}</a>' for h, t in links)
    return f'<section class="fu-about">{"".join(paras)}{"<h2>Keep going</h2><div class=\"gd-pills\">" + pl + "</div>" if pl else ""}</section>'


def faq_block(items):
    html = '<section class="tv-faq"><h2>FAQ</h2>' + ''.join(f'<h3>{esc(q)}</h3><p>{esc(a)}</p>' for q, a in items) + '</section>'
    ld = {'@context': 'https://schema.org', '@type': 'FAQPage', 'mainEntity': [
        {'@type': 'Question', 'name': q, 'acceptedAnswer': {'@type': 'Answer', 'text': a}} for q, a in items]}
    return html + '<script type="application/ld+json">' + json.dumps(ld, ensure_ascii=False).replace('</', '<\\/') + '</script>'


def short(sp, name, slug):
    if slug:
        t = sp.team(slug)
        return t.get('short') or name
    return name


def pages(now_utc=None):
    now_utc = now_utc or datetime.now(timezone.utc)
    today = now_utc.astimezone(front.ET).date()
    md = f"{today.strftime('%b')} {today.day}"
    live = {s['key'] for s in sports.SPORTS if s.get('launched')}
    data = {}
    for k in ORDER:
        if k not in live:
            continue
        rows, doc = rows_of(k)
        if rows:
            data[k] = (rows, doc)
    keys = list(data)
    out = []
    for k in keys:
        rows, doc = data[k]
        sp = sport(k)
        Y = year(k, today)
        dk = md   # typed-in prices carry their own newest date, never today's
        if doc.get('manual') and doc.get('as_of'):
            _d = datetime.strptime(doc['as_of'], '%Y-%m-%d')
            dk = f"{_d.strftime('%b')} {_d.day}"
        prize, title, h1, verb = WORDS[k]
        f1 = rows[0][:5]
        fav, fav_p = short(sp, f1[0], f1[1]), price_txt(f1[2])
        second = f' and {short(sp, rows[1][0], rows[1][1])} at {price_txt(rows[1][2])}' if len(rows) > 1 else ''
        nb = len(doc.get('books') or {})
        lead = 'leads' if k in sports.COLLEGE else 'lead'
        how = 'updated daily' if not doc.get('manual') else 'from ' + words_and((doc.get('books') or {}).values())
        desc = f"{h1.format(Y=Y)} for every team, {how}: {fav} {lead} at {fav_p}{second}. The best price across {nb} sportsbook{"s" if nb != 1 else ""}{"" if doc.get("manual") else " and how it moved"}."
        if len(desc) > 165:
            desc = f"{h1.format(Y=Y)}, {how}: {fav} {lead} at {fav_p}. The best price for every team across {nb} sportsbook{"s" if nb != 1 else ""}{"" if doc.get("manual") else " and how it moved"}."
        if len(desc) > 165:   # five book names run long: the count alone
            desc = f"{h1.format(Y=Y)} for every team: {fav} {lead} at {fav_p}{second}. The best price for every team across {nb} sportsbooks."
        if len(desc) < 110:
            desc += ' Free on Run To Your Bets.'
        longest = rows[-1]
        faq = [(f'Who is the favorite to {verb} in {Y}?', f'{fav}, at {fav_p} ({pct(implied(f1[2]))} implied) at the best price we found, as of {dk}.'),
               (f'How are these {prize} odds set?', f'Each team\'s price is the best one across {nb} sportsbook{"s" if nb != 1 else ""}, ' + ('updated every 6 hours.' if not doc.get('manual') else ('with each book\'s date listed under the table.' if doc.get('as_of_by') else 'as of ' + updated_txt(doc).split(' as of ')[-1] + '.')) + f' The chance is what the price implies, before the book\'s margin comes out, so they add up to more than 100%.'),
               (f'Who has the longest odds to {verb}?', f'{short(sp, longest[0], longest[1])}, at {price_txt(longest[2])}.')]
        slug = sports.BY_KEY[k]['slug']
        bestb = {}
        for r in [x for x in rows if len(x[5]) > 1] or rows:   # teams more than one book prices
            bestb[r[3]] = bestb.get(r[3], 0) + 1
        bb = max(bestb, key=bestb.get)
        faq += [(f'Which sportsbook has the best {prize} odds?', f'It changes team by team. As of {dk}, {book_name(doc, bb)} had the best price on the most teams; the table shows every book side by side, with the best price for each team outlined in green.'),
                ('What is a futures bet?', f'A bet on something decided later in the season, here who will {verb}. It stays open until the champion is crowned, and it pays at the price you took.'),
                ('Do futures odds change after I bet?', 'The odds keep moving all season, but your bet is locked at the price you took. That is why getting the best price on the day you bet matters.')]
        hh = (history(k).get('rows') or [])
        last = next((r for r in hh if not str(r[1]).startswith('Canceled')), None)
        if last:
            faq.append((f'Who won the {history(k).get("label") or prize} last year?', f'The {last[1]}, in {last[0]}.'))
        body = (lambda root, k=k, rows=rows, doc=doc, h1=h1, Y=Y, faq=faq, slug=slug, dk=dk:
                f'<div class="bb-hub tv-page fu-page"><header class="fu-top"><h1 class="pv-h1 bb-hub-h1">{esc(h1.format(Y=Y))}</h1>'
                + (intro(slug) or f'<p class="ix-sub bb-hub-sub">Every team&rsquo;s odds to {esc(WORDS[k][3])}, every book side by side.</p>')
                + f'{pills(root, k, keys)}</header>'
                f'<div class="fu-grid"><div class="fu-main">{table(k, rows, doc, root, search=True)}'
                f'<div class="tv-foot fu-foot"><p class="fu-upd">{"" if doc.get("manual") else "Updated "}{esc(updated_txt(doc))}.</p>'
                f'<p>{"Odds and team availability are subject to change." if k in ("ncaab", "ncaabase") else "Odds are subject to change."}</p>'
                f'<p>Chance is the implied probability of the best price.</p></div>'
                f'{seo_block(k, rows, doc, root, Y, dk)}{faq_block(faq)}{tools(root, k)}</div>{rail(root, k, data, today)}</div></div>')
        out.append((f'{slug}/futures/', f'{title.format(Y=Y)} ({dk}) | Run To Your Bets', desc, body))
    if keys:
        def hub(root):
            cards = ''
            for k in keys:
                rows, doc = data[k]
                Y = year(k, today)
                cards += (f'<section class="fu-sec"><div class="bb-h-row"><h2 class="bb-h2">{esc(WORDS[k][2].format(Y=Y))}</h2></div>'
                          f'{table(k, rows, doc, root, limit=5)}'
                          f'<a class="fr-more fu-sec-more" href="{root}{sports.BY_KEY[k]["slug"]}/futures/">All {esc(PILL.get(k, WORDS[k][0]))} odds &rarr;</a></section>')
            return (f'<div class="bb-hub tv-page fu-page" data-fu-hub><header class="fu-top"><h1 class="pv-h1 bb-hub-h1">Futures Odds</h1>'
                    f'<p class="ix-sub bb-hub-sub">Odds to win it all in every sport we cover: the Super Bowl, the NBA title, the Stanley Cup, March Madness and the College Football Playoff. Every book side by side, updated every 6 hours.</p>'
                    f'{intro("futures")}{pills(root, None, keys)}</header>{books_box(root)}{cards}<div class="tv-foot fu-foot"><p>Odds are subject to change.</p><p>Chance is the implied probability of the best price.</p></div>{tools(root, None)}</div>')
        out.append((HUB, f'Futures Odds {today.year}-{str(today.year + 1)[2:]}: Super Bowl, NBA, Stanley Cup & March Madness ({md}) | Run To Your Bets',
                    'Futures odds for every sport we cover, updated daily: the Super Bowl, NBA title, Stanley Cup, March Madness and College Football Playoff. Best price per team.', hub))
    return out
