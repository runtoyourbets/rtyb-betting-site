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
ORDER = ['nfl', 'nba', 'nhl', 'mlb', 'ncaab', 'ncaaf']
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
    'ncaaf': ('National Championship', 'College Football Playoff Odds {Y}: Odds to Win the National Title', 'College Football National Championship Odds {Y}', 'win the College Football Playoff'),
}


def implied(p):
    return 100 / (p + 100) if p > 0 else -p / (-p + 100)


def price_txt(p):
    return f'+{p}' if p > 0 else str(p)


def pct(x):
    v = x * 100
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


def match(sp, idx, name):
    import fetch_odds_unabated as U
    import oddsapi as A
    n = U.norm(A.api_name(sp.key, name) if sp.key in A.COLLEGE else name)
    return idx.get(n) or idx.get(U.norm(name))


def rows_of(key):
    """[(name, slug or None, best price, book key, open price)] by the shortest price first, or []."""
    doc = F.load(key) or {}
    prices = doc.get('prices') or {}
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


def updated_txt(doc):
    try:
        t = datetime.fromisoformat(doc['updated'].replace('Z', '+00:00')).astimezone(front.ET)
        return t.strftime('%a, %b %-d, %-I:%M ') + ('a.m.' if t.hour < 12 else 'p.m.') + ' ET'
    except Exception:
        return ''


def table(key, rows, doc, root, limit=None):
    sp = sport(key)
    books = doc.get('books') or {}
    lis = []
    for i, (name, slug, p, bk, was) in enumerate(rows[:limit] if limit else rows):
        hide = ' hidden' if not limit and i >= SHOW else ''
        lis.append(f'<li class="fu-row"{hide}><span class="fu-n">{i + 1}</span>{team_cell(sp, name, slug, root)}'
                   f'<span class="fu-p"><b>{price_txt(p)}</b><i>{esc(books.get(bk, bk))}</i></span>'
                   f'<span class="fu-i">{pct(implied(p))}</span>{move_txt(p, was)}</li>')
    more = ''
    if not limit and len(rows) > SHOW:
        more = (f'<button type="button" class="seg-btn bb-past-more" onclick="this.previousElementSibling.querySelectorAll(\'.fu-row[hidden]\')'
                f'.forEach(function(r){{r.hidden=false}});this.remove()">Show all {len(rows)} teams</button>')
    head = ('<div class="fu-head"><span>#</span><span>Team</span><span>Best odds</span><span>Chance</span><span>Move</span></div>')
    return f'<div class="fu-card">{head}<ol class="fu-list">{"".join(lis)}</ol></div>{more}'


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
        desc = f"{h1.format(Y=Y)} for every team, updated daily: {fav} {lead} at {fav_p}{second}. The best price across {nb} sportsbooks and how it moved."
        if len(desc) > 165:
            desc = f"{h1.format(Y=Y)}, updated daily: {fav} {lead} at {fav_p}. The best price for every team across {nb} sportsbooks and how it moved."
        if len(desc) < 110:
            desc += ' Free on Run To Your Bets.'
        longest = rows[-1]
        faq = [(f'Who is the favorite to {verb} in {Y}?', f'{fav}, at {fav_p} ({pct(implied(f1[2]))} implied) at the best price we found, as of {md}.'),
               (f'How are these {prize} odds set?', f'Each team\'s price is the best one across {nb} sportsbooks, updated every 6 hours. The chance is what the price implies, before the book\'s margin comes out, so they add up to more than 100%.'),
               (f'Who has the longest odds to {verb}?', f'{short(sp, longest[0], longest[1])}, at {price_txt(longest[2])}.')]
        slug = sports.BY_KEY[k]['slug']
        body = (lambda root, k=k, rows=rows, doc=doc, h1=h1, Y=Y, faq=faq, slug=slug:
                f'<div class="bb-hub tv-page fu-page"><h1 class="pv-h1 bb-hub-h1">{esc(h1.format(Y=Y))}</h1>'
                f'<p class="ix-sub bb-hub-sub">Every team&rsquo;s odds to {esc(WORDS[k][3].replace("win ", "win ", 1))}, the best price across the books. Updated {esc(updated_txt(doc))}.</p>'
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
