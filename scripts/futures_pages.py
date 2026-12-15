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
        out.append((name, match(sp, idx, name), by[bk], bk, (doc.get('open') or {}).get(name)))
    out.sort(key=lambda r: -implied(r[2]))
    return out, doc


def team_cell(sp, name, slug, root):
    if slug:
        nick = sp.team(slug).get('short') or name   # pro: the nickname; college: the school (the naming rule)
        href = sp.team_href(slug, root) if hasattr(sp, 'team_href') else ''
        label = f'{sp.badge(slug, 24, root)}<span>{esc(nick)}</span>'
        return f'<a class="fu-team gm-team" href="{href}">{label}</a>' if href else f'<span class="fu-team">{label}</span>'
    return f'<span class="fu-team"><span>{esc(name)}</span></span>'


def move_txt(now, was):
    if was is None or was == now:
        return '<span class="fu-mv">-</span>'
    d = implied(now) - implied(was)
    arrow = '&#9650;' if d > 0 else '&#9660;'
    return f'<span class="fu-mv {"fu-up" if d > 0 else "fu-dn"}">{arrow} from {price_txt(was)}</span>'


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


def updated_txt(doc):
    if doc.get('manual'):
        try:
            d = datetime.strptime(doc['as_of'], '%Y-%m-%d')
            when = d.strftime('%a, %b ') + str(d.day)
        except Exception:
            when = ''
        books = ' and '.join((doc.get('books') or {}).values())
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


def table(key, rows, doc, root, limit=None):
    sp = sport(key)
    books = doc.get('books') or {}
    man = doc.get('manual') and not doc.get('open')   # typed-in prices with nothing earlier to compare: no Move column
    lis = []
    for i, (name, slug, p, bk, was) in enumerate(rows[:limit] if limit else rows):
        hide = ' hidden' if not limit and i >= SHOW else ''
        lis.append(f'<li class="fu-row"{hide}><span class="fu-n">{i + 1}</span>{team_cell(sp, name, slug, root)}'
                   f'<span class="fu-p"><b>{price_txt(p)}</b><i>{esc(books.get(bk, bk))}</i></span>'
                   f'<span class="fu-i">{esc(pct(implied(p)))}</span>{"" if man else move_txt(p, was)}</li>')
    more = ''
    if not limit and len(rows) > SHOW:
        more = (f'<button type="button" class="seg-btn bb-past-more" onclick="this.previousElementSibling.querySelectorAll(\'.fu-row[hidden]\')'
                f'.forEach(function(r){{r.hidden=false}});this.remove()">Show all {len(rows)} teams</button>')
    head = ('<div class="fu-head"><span>#</span><span>Team</span><span>Best odds</span><span>Chance</span>' + ('' if man else '<span>Move</span>') + '</div>')
    return f'<div class="fu-card{" fu-nomv" if man else ""}">{head}<ol class="fu-list">{"".join(lis)}</ol></div>{more}'


def pills(root, cur, keys):
    out = [f'<a class="bb-pill{" on" if cur is None else ""}" href="{root}{HUB}">All futures</a>']
    for k in keys:
        out.append(f'<a class="bb-pill{" on" if cur == k else ""}" href="{root}{sports.BY_KEY[k]["slug"]}/futures/">{esc({"ncaab": "March Madness", "ncaaf": "College Football Playoff"}.get(k, WORDS[k][0]))}</a>')
    return f'<nav class="bb-pills tv-pills" aria-label="Futures">{"".join(out)}</nav>'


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
        prize, title, h1, verb = WORDS[k]
        f1 = rows[0]
        fav, fav_p = short(sp, f1[0], f1[1]), price_txt(f1[2])
        second = f' and {short(sp, rows[1][0], rows[1][1])} at {price_txt(rows[1][2])}' if len(rows) > 1 else ''
        nb = len(doc.get('books') or {})
        lead = 'leads' if k in sports.COLLEGE else 'lead'
        how = 'updated daily' if not doc.get('manual') else 'from ' + ' and '.join((doc.get('books') or {}).values())
        desc = f"{h1.format(Y=Y)} for every team, {how}: {fav} {lead} at {fav_p}{second}. The best price across {nb} sportsbooks and how it moved."
        if len(desc) > 165:
            desc = f"{h1.format(Y=Y)}, {how}: {fav} {lead} at {fav_p}. The best price for every team across {nb} sportsbook{"s" if nb != 1 else ""}{"" if doc.get("manual") else " and how it moved"}."
        if len(desc) < 110:
            desc += ' Free on Run To Your Bets.'
        longest = rows[-1]
        faq = [(f'Who is the favorite to {verb} in {Y}?', f'{fav}, at {fav_p} ({pct(implied(f1[2]))} implied) at the best price we found, as of {md}.'),
               (f'How are these {prize} odds set?', f'Each team\'s price is the best one across {nb} sportsbook{"s" if nb != 1 else ""}, ' + ('updated every 6 hours.' if not doc.get('manual') else 'as of ' + updated_txt(doc).split(' as of ')[-1] + '.') + f' The chance is what the price implies, before the book\'s margin comes out, so they add up to more than 100%.'),
               (f'Who has the longest odds to {verb}?', f'{short(sp, longest[0], longest[1])}, at {price_txt(longest[2])}.')]
        slug = sports.BY_KEY[k]['slug']
        body = (lambda root, k=k, rows=rows, doc=doc, h1=h1, Y=Y, faq=faq, slug=slug:
                f'<div class="bb-hub tv-page fu-page"><h1 class="pv-h1 bb-hub-h1">{esc(h1.format(Y=Y))}</h1>'
                f'<p class="ix-sub bb-hub-sub">Every team&rsquo;s odds to {esc(WORDS[k][3].replace("win ", "win ", 1))}, the best price across the books. {"" if doc.get("manual") else "Updated "}{esc(updated_txt(doc))}.</p>'
                f'{intro(slug)}{pills(root, k, keys)}{table(k, rows, doc, root)}'
                f'<p class="tv-foot">Odds change all season; the price is the best we found when we last checked. Chance is the implied probability of that price. Move is since we first saved the team&rsquo;s price.</p>'
                f'{faq_block(faq)}</div>')
        out.append((f'{slug}/futures/', f'{title.format(Y=Y)} ({md}) | Run To Your Bets', desc, body))
    if keys:
        def hub(root):
            cards = ''
            for k in keys:
                rows, doc = data[k]
                Y = year(k, today)
                cards += (f'<section class="fu-sec"><div class="bb-h-row"><h2 class="bb-h2">{esc(WORDS[k][2].format(Y=Y))}</h2>'
                          f'<a class="fr-more" href="{root}{sports.BY_KEY[k]["slug"]}/futures/">All {len(rows)} teams &rarr;</a></div>'
                          f'{table(k, rows, doc, root, limit=5)}</section>')
            return (f'<div class="bb-hub tv-page fu-page"><h1 class="pv-h1 bb-hub-h1">Futures Odds</h1>'
                    f'<p class="ix-sub bb-hub-sub">Odds to win it all in every sport we cover: the Super Bowl, the NBA title, the Stanley Cup, March Madness and the College Football Playoff. The best price across the books, updated every 6 hours.</p>'
                    f'{intro("futures")}{pills(root, None, keys)}{cards}</div>')
        out.append((HUB, f'Futures Odds {today.year}-{str(today.year + 1)[2:]}: Super Bowl, NBA, Stanley Cup & March Madness ({md}) | Run To Your Bets',
                    'Futures odds for every sport we cover, updated daily: the Super Bowl, NBA title, Stanley Cup, March Madness and College Football Playoff. Best price per team.', hub))
    return out
