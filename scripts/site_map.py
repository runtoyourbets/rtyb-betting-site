"""
/site-map/ (Chris, Dec 18; canvas "Footer in two rows"): every page people can open, in one place, grouped like the
footer: each sport's pages under its name, then Picks & Parlays, Odds & TV, Learn, Resources and Run To Your Bets.
The XML sitemaps stay for Google; this is the page people (and AI search) read. Built from what's on disk every
build, so a page shows up the day it exists and a retired page (a forward) never does.
"""
import html
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sports  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SLUG = 'site-map'
TITLE = 'Site Map'
DESC = ('Every page on Run To Your Bets in one place: each sport\u2019s odds, matchups, trends, streaks, stats, teams, '
        'picks and parlays, plus the guides and tools.')

# a sport's pages, in the order bettors use them: (label, folder under the sport)
SPORT_PAGES = [('Home', ''), ('Odds', 'odds/'), ('1st Quarter Odds', 'odds/first-quarter/'),
               ('1st Half Odds', 'odds/first-half/'), ('2nd Half Odds', 'odds/second-half/'),
               ('1st Period Odds', 'odds/first-period/'), ('1st Inning Odds', 'odds/first-inning/'),
               ('First 5 Odds', 'odds/first-five/'), ('Matchups', 'matchups/'), ('Trends', 'trends/'),
               ('Streaks', 'streaks/'), ('Due Factor', 'due-factor/'), ('Stats', 'stats/'), ('Splits', 'stats/splits/'),
               ('Day of Week', 'stats/day-of-week/'), ('Combos', 'stats/combos/'), ('Edges', 'stats/edges/'),
               ('Teams', 'teams/'), ('Conferences', 'conferences/'), ('Picks', 'picks/'), ('Parlays', 'parlays/'),
               ('Best Bets', 'best-bets/'), ('Power Ratings', 'power-ratings/'), ('Line Moves', 'line-moves/'), ('Futures', 'futures/'), ('Betting Guide', 'betting-guide/')]

SITE = [
    ('Picks & Parlays', [('Picks', 'picks/'), ('Parlays', 'parlays/'), ('Multi-Sport Parlays', 'parlays/multi-sport/'),
                         ('Best Bets', 'best-bets/'), ('Run It Back', 'run-it-back/'), ('Betting Recaps', 'recaps/'), ('Matchups', 'matchups/')]),
    ('Odds & TV', [('Odds', 'odds/'), ('Line Moves', 'line-moves/'), ('Futures Odds', 'futures/'), ('Trends', 'trends/'), ('Streaks', 'streaks/'),
                   ('Stats', 'stats/'), ('Power Ratings', 'power-ratings/'), ('Games on TV', 'tv/'), ('Games on TV Tomorrow', 'tv/tomorrow/'),
                   ('Bowl Games on TV', 'tv/bowl-games/')]),
    ('Resources', [('RTYB 101: How to Use', 'how-to-use/'), ('Glossary', 'betting-guides/glossary/'),
                   ('Betting Tools', 'betting-tools/'), ('Make Your Own Line', 'betting-tools/make-your-own-line/'), ('Parlay Calculator', 'parlays/parlay-calculator/'),
                   ('Round Robin Calculator', 'parlays/round-robin-calculator/'), ('Parlay Payouts', 'parlays/payouts/'),
                   ('Let It Ride Calculator', 'betting-tools/let-it-ride/'), ('Sudden Death Calculator', 'futures/sudden-death/'), ('Series Price Calculator', 'betting-tools/series-price/'),
                   ('Bet Size Simulator', 'betting-tools/bet-size-simulator/'), ('Martingale Calculator', 'betting-tools/martingale-calculator/'),
                   ('Fibonacci Calculator', 'betting-tools/fibonacci-calculator/'), ('Paroli Calculator', 'betting-tools/paroli-calculator/')]),
    ('Run To Your Bets', [('About', 'about/'), ('Betting Staff', 'betting-staff/'), ('CD', 'best-bets/cd/'),
                          ('Donovan James', 'best-bets/dj/'), ('Tom Andersen', 'best-bets/tom/'), ('Pricing', 'pricing/'), ('Sign up free', 'register/'),
                          ('Contact', 'contact/'), ('Privacy', 'privacy/'), ('Terms', 'terms/')]),
]


def live(rel):
    """A page that's built and isn't a forward to somewhere else."""
    p = os.path.join(ROOT, rel, 'index.html')
    if not os.path.exists(p):
        return False
    with open(p, encoding='utf-8', errors='ignore') as f:
        head = f.read(4000)
    return 'http-equiv="refresh"' not in head and "http-equiv='refresh'" not in head


def guides():
    """Every Betting Guide, by its title: (title, folder)."""
    out = [('Betting Guides', 'betting-guides/')]
    d = os.path.join(ROOT, 'content', 'betting-guides')
    for name in sorted(os.listdir(d)) if os.path.isdir(d) else []:
        if not name.endswith('.md') or name == 'index.md':
            continue
        slug = name[:-3]
        with open(os.path.join(d, name), encoding='utf-8') as f:
            m = re.search(r'^title:\s*(.+)$', f.read(2000), re.M)
        title = (m.group(1).strip().strip('"\'') if m else slug.replace('-', ' ').title()).split(':')[0].strip()
        out.append((title, f'betting-guides/{slug}/'))
    return out


def groups():
    """[(heading, [(label, rel)])], only pages that are live."""
    out = []
    for sp in sports.LAUNCHED:
        links = [(lab, sp['slug'] + '/' + rel) for lab, rel in SPORT_PAGES if live(sp['slug'] + '/' + rel)]
        if links:
            out.append((sports.seo_name(sp), links))
    for head, links in SITE[:2]:
        out.append((head, [(t, r) for t, r in links if live(r)]))
    out.append(('Learn', [(t, r) for t, r in guides() if live(r)]))
    for head, links in SITE[2:]:
        out.append((head, [(t, r) for t, r in links if live(r)]))
    return [(h, l) for h, l in out if l]


def body(root):
    esc = html.escape
    secs = ''.join(
        f'<section class="smp-sec"><h2 class="smp-h">{esc(head)}</h2><ul class="smp-list">'
        + ''.join(f'<li><a href="{root}{rel}">{esc(t)}</a></li>' for t, rel in links) + '</ul></section>'
        for head, links in groups())
    ld = {'@context': 'https://schema.org', '@type': 'WebPage', 'name': TITLE, 'description': DESC}
    return (f'<div class="hp-sec smp"><h1 class="t-title">{TITLE}</h1>'
            f'<p class="smp-lead">Every page on Run To Your Bets, grouped by sport and by what you\u2019re looking for.</p>'
            f'<div class="smp-grid">{secs}</div>'
            f'<script type="application/ld+json">{json.dumps(ld)}</script></div>')


def write(page, status, logo_svg):
    root = '../'
    out = page(f'{TITLE} | Run To Your Bets', DESC, body(root), status, depth=root).replace('__LOGO_SVG__', logo_svg)
    os.makedirs(os.path.join(ROOT, SLUG), exist_ok=True)
    with open(os.path.join(ROOT, SLUG, 'index.html'), 'w', encoding='utf-8') as f:
        f.write(out)
