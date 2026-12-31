"""
/how-to-use/: "How to Use Run To Your Bets" (Chris, Dec 11; the RTYB 101 page). Every page's RTYB 101
walkthrough on one page, from the published copies in content/rtyb101.json (the same words as the
pills), grouped by how you bet (Chris, Dec 11): Start here, Before you bet, Find a play, Do your homework,
Teams and conferences. Sport pills on top
(All sports + every launched sport) fill {sport} / {seg} / {line}, point the Open links at that sport's
pages and filter the tips. A right rail on desktop: On this page, RTYB Tips (every page's tips; on
phones a swipe row under Start here), Learn the bets (Betting Guides), a free account and The Running Tab.

Advanced (Chris, Dec 11): each sport's deeper angles, content/rtyb101.json `advanced` {sport: [{title,
text, live}]}; free; a sport's Advanced shows only when it has a live angle (hidden until launched).

`howto_live` in content/rtyb101.json: false keeps the page noindexed and out of the sitemap while Chris
looks it over; true indexes it (the About page's rail and the home page intro link it once live).
"""
import html
import json
import prefs
import os

import rtyb101
import sports

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SLUG = 'how-to-use'
TITLE = 'How to Use Run To Your Bets'
DESC = ("How to use Run To Your Bets page by page: odds, matchups, picks, trends, streaks, Due Factor, stats "
        "and team pages in a few quick steps each, plus CD's tips.")

ICONS = {
    'hub': '<path d="M4 11l8-7 8 7v9H4z"/><path d="M10 20v-6h4v6"/>',
    'odds': '<path d="M4 20V10M10 20V4M16 20v-8M22 20H2"/>',
    'matchups': '<rect x="3" y="5" width="18" height="14" rx="2"/><path d="M12 5v14M3 12h18"/>',
    'picks': '<circle cx="12" cy="12" r="8"/><circle cx="12" cy="12" r="4"/><circle cx="12" cy="12" r="1"/>',
    'trends': '<path d="M3 17l6-6 4 4 8-8"/><path d="M15 7h6v6"/>',
    'streaks': '<path d="M12 3c1 4 5 5 5 10a5 5 0 0 1-10 0c0-3 2-4 2-7 2 1 3 2 3 4"/>',
    'due': '<path d="M12 3v18M5 8h14M5 8l-3 6h6zM19 8l-3 6h6z"/>',
    'stats': '<rect x="4" y="4" width="16" height="16" rx="2"/><path d="M8 16v-4M12 16V8M16 16v-6"/>',
    'splits': '<path d="M12 3v7M12 10l-6 6M12 10l6 6M6 16v4M18 16v4"/>',
    'days': '<rect x="3" y="5" width="18" height="16" rx="2"/><path d="M3 10h18M8 3v4M16 3v4"/>',
    'combos': '<circle cx="9" cy="12" r="5"/><circle cx="15" cy="12" r="5"/>',
    'teams': '<path d="M4 6h16M4 12h16M4 18h10"/>',
    'team': '<path d="M12 3l7 3v6c0 4-3 7-7 9-4-2-7-5-7-9V6z"/>',
    'matchup': '<circle cx="7" cy="12" r="4"/><circle cx="17" cy="12" r="4"/><path d="M11 12h2"/>',
    'conferences': '<path d="M3 21h18M5 21V10l7-5 7 5v11M9 21v-6h6v6"/>',
    'futures': '<path d="M7 4h10v4a5 5 0 0 1-10 0z"/><path d="M7 6H4a3 3 0 0 0 3 4M17 6h3a3 3 0 0 1-3 4M12 13v4M8 21h8M9 17h6"/>',
    'linemoves': '<path d="M3 17l5-5 4 4 9-9"/><path d="M16 7h5v5"/><path d="M3 21h18"/>',
    'parlays': '<path d="M10 13a5 5 0 0 0 7.5.5l3-3a5 5 0 0 0-7-7l-1.7 1.7"/><path d="M14 11a5 5 0 0 0-7.5-.5l-3 3a5 5 0 0 0 7 7l1.7-1.7"/>',
    'power': '<path d="M4 20V10"/><path d="M10 20V4"/><path d="M16 20v-7"/><path d="M3 20h18"/>',
    'letitride': '<path d="M4 17l5-5 4 4 7-8"/><path d="M15 8h5v5"/>',
    'suddendeath': '<path d="M7 4h10v4a5 5 0 0 1-10 0z"/><path d="M7 6H4a3 3 0 0 0 3 4M17 6h3a3 3 0 0 1-3 4M12 13v4M8 20h8"/>',
    'betsize': '<path d="M5 20V11M10 20V5M15 20v-8M20 20V8"/>',
    'parlaycalc': '<path d="M10 13a5 5 0 0 0 7.5.5l3-3a5 5 0 0 0-7-7l-1.7 1.7"/><path d="M14 11a5 5 0 0 0-7.5-.5l-3 3a5 5 0 0 0 7 7l1.7-1.7"/>',
    'roundrobin': '<circle cx="12" cy="12" r="8"/><path d="M12 4v16M4 12h16"/>',
    'tip': '<path d="M9 18h6M10 21h4M12 3a6 6 0 0 0-4 10.5c.7.7 1 1.5 1 2.5h6c0-1 .3-1.8 1-2.5A6 6 0 0 0 12 3z"/>',
    'book': '<path d="M4 5a2 2 0 0 1 2-2h14v16H6a2 2 0 0 0-2 2z"/><path d="M4 19V5"/>',
    'mail': '<rect x="3" y="5" width="18" height="14" rx="2"/><path d="M3 7l9 6 9-6"/>',
    'user': '<circle cx="12" cy="8" r="4"/><path d="M4 21c1-4 4-6 8-6s7 2 8 6"/>',
    'cap': '<circle cx="12" cy="15" r="6"/><path d="M12 15l2.5-2.5M5 6l7-3 7 3-7 3z"/>',
}
NAMES = {'hub': 'Sport home', 'odds': 'Odds', 'matchups': 'Matchups', 'picks': 'Picks', 'trends': 'Trends', 'streaks': 'Streaks',
         'due': 'Due Factor', 'stats': 'Stats', 'splits': 'Splits', 'days': 'Day of Week', 'combos': 'Combos',
         'teams': 'Team records', 'team': 'Team pages', 'matchup': 'Matchup pages', 'conferences': 'Conference pages',
         'futures': 'Futures', 'parlays': 'Parlays', 'linemoves': 'Line Moves', 'power': 'Power Ratings',
         'letitride': 'Let It Ride', 'suddendeath': 'Sudden Death', 'betsize': 'Bet Size Simulator', 'parlaycalc': 'Parlay Calculator', 'roundrobin': 'Round Robin Calculator'}
# the page under a sport's slug (team / matchup pages open from these lists)
PATHS = {'hub': '', 'odds': 'odds/', 'matchups': 'matchups/', 'picks': 'picks/', 'trends': 'trends/', 'streaks': 'streaks/',
         'due': 'due-factor/', 'stats': 'stats/', 'splits': 'stats/splits/', 'days': 'stats/day-of-week/', 'combos': 'stats/combos/',
         'teams': 'teams/', 'team': 'teams/', 'matchup': 'matchups/', 'conferences': 'conferences/', 'futures': 'futures/', 'parlays': 'parlays/', 'linemoves': 'line-moves/', 'power': 'power-ratings/',
         'letitride': 'betting-tools/let-it-ride/', 'suddendeath': 'futures/sudden-death/', 'betsize': 'betting-tools/bet-size-simulator/', 'parlaycalc': 'parlays/parlay-calculator/', 'roundrobin': 'parlays/round-robin-calculator/'}
TOOLS = ('letitride', 'suddendeath', 'betsize', 'parlaycalc', 'roundrobin')   # one page each, no sport (Chris, Dec 28)
INDEX = ('picks', 'trends', 'streaks', 'matchups', 'odds', 'stats', 'futures', 'parlays', 'linemoves', 'power') + TOOLS   # the all-sports pages
GROUPS = [('before-you-bet', 'Before you bet', 'The board, the games and the best number', ['hub', 'odds', 'matchups', 'linemoves', 'futures']),   # Chris, Dec 11: by how you bet
          ('find-a-play', 'Find a play', "What keeps hitting, and what's due", ['picks', 'parlays', 'trends', 'streaks', 'due']),
          ('do-your-homework', 'Do your homework', 'The numbers every other way', ['stats', 'power', 'splits', 'days', 'combos']),
          ('teams-and-conferences', 'Teams and conferences', 'One team, one game, one conference', ['teams', 'team', 'matchup', 'conferences']),
          ('betting-tools', 'Betting tools', 'Do the math before you bet', list(TOOLS))]
START = [('Pick your sport', "Open your sport. Today's games, The Big Numbers and the top cards are on one page.", 'hub'),
         ('Find a play', 'Picks, Trends and Streaks show what keeps hitting tonight.', 'picks'),
         ('Get the best price', 'Odds outlines the best price in green, and Line Moves shows which way the market is going.', 'odds')]
# what {sport} / {seg} / {line} read for All sports (the pill's client fills the rest)
ALL_FILL = {'sport': 'every sport', 'seg': 'first segment', 'line': 'spread'}
SEG = {'nba': '1st Quarter', 'wnba': '1st Quarter', 'nfl': '1st Quarter', 'ncaaf': '1st Quarter', 'ncaab': '1st Half',
       'nhl': '1st Period', 'mlb': 'First 5', 'ncaabase': 'full game'}
LINE = {'nhl': 'puck line', 'mlb': 'run line', 'ncaabase': 'run line'}


def esc(x):
    return html.escape(str(x or ''), quote=True)


def svg(key, size=24):
    return (f'<svg width="{size}" height="{size}" viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" '
            f'stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">{ICONS[key]}</svg>')


def fill(s):
    s = str(s or '')
    for k, v in ALL_FILL.items():
        s = s.replace('{' + k + '}', v)
    return s


def filled(s):
    """Text with {tokens}: the All sports wording, the raw text in data-raw for the sport pills."""
    s = str(s or '')
    if '{' in s:
        return f'<span data-raw="{esc(s)}">{esc(fill(s))}</span>'
    return esc(s)


def config():
    try:
        with open(rtyb101.CONTENT, encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def is_live(doc=None):
    return bool((doc if doc is not None else config()).get('howto_live'))


def seg_links(root):
    """The Odds card: each sport's quarter, half and period pages (scripts/seg_pages.py, Chris Dec 14)."""
    import seg_pages
    out = []
    for sp in sports.LAUNCHED:
        for k in seg_pages.pages(sp):
            out.append(f'<a href="{root}{seg_pages.rel(sp, k)}/">{esc(seg_pages.lab(sp))} {seg_pages.NAME[k]}</a>')
    return (f'<p class="ht-seg"><b>Every quarter, half and period has its own odds page:</b> ' + ' &middot; '.join(out) + '</p>') if out else ''


def card(key, live, root, sp0):
    steps = ''.join(f'<li class="ht-step" data-sports="{" ".join(s.get("sports") or [])}"><span class="ht-n" aria-hidden="true">{i + 1}</span><span><b>{filled(s["title"])}.</b> '
                    f'<span class="ht-sx">{filled(s["text"])}</span></span></li>' for i, s in enumerate(live['steps']))
    if key == 'conferences':   # college only: the first launched college sport (never a pro sport's missing page)
        sp0 = next((x['slug'] for x in sports.LAUNCHED if x['key'] in sports.CONF_SPORTS), None)
        if not sp0:
            return ''
    href = f'{root}{PATHS[key]}' if key in INDEX else f'{root}{sp0}/{PATHS[key]}'
    only = ' data-only="college"' if key == 'conferences' else ''
    return (f'<div class="ht-card" data-key="{key}"{only}><div class="ht-card-h"><span class="ht-ic">{svg(key, 24)}</span>'
            f'<h3>{esc(NAMES[key])}</h3></div><ol class="ht-steps">{steps}</ol>{seg_links(root) if key == "odds" else ""}'
            f'<a class="ht-open" data-path="{PATHS[key]}"{" data-ix" if key in INDEX else ""}{f' data-keep="{href}"' if key == 'conferences' or key in TOOLS else ""} href="{href}">Open {esc(NAMES[key])} &rarr;</a></div>')


def tips(pages):
    out = []
    for key, p in pages.items():
        for t in (p.get('tips') or []):
            out.append((key, t.get('text', ''), t.get('sports') or []))
    return out


def tip_html(key, text, sps):
    return (f'<div class="ht-tip" data-sports="{" ".join(sps)}"><div class="ht-tip-k"><span class="ht-tic">{svg("tip", 16)}</span>'
            f'{esc(NAMES.get(key, key))}</div><p>&ldquo;{filled(text)}&rdquo;</p></div>')


def body(doc, root='../'):
    pages = {}
    for key in rtyb101.PAGES:
        live = (rtyb101.asset(doc).get(key) or {}).get('live')
        if live and live.get('steps'):
            pages[key] = live
    launched = [s for s in sports.LAUNCHED]
    sp0 = launched[0]['slug'] if launched else 'nba'
    pills = ['<button type="button" class="ht-sp" data-sp="" aria-pressed="true">All sports</button>'] + [
        f'<button type="button" class="ht-sp" data-sp="{s["key"]}" data-slug="{s["slug"]}" aria-pressed="false">{esc(s.get("menu_label") or s["label"])}</button>'
        for s in launched]
    # the sport pills (Chris, Dec 11): hidden until needed; content/rtyb101.json howto_sport_pills: true shows them
    sps = f'<div class="ht-sps" role="group" aria-label="Sport">{"".join(pills)}</div>' if doc.get('howto_sport_pills') else ''
    start = ''.join(f'<div class="ht-start-t"><span class="ht-start-n" aria-hidden="true">{i + 1}</span><div><h3>{esc(a)}</h3>'
                    f'<p>{esc(b)}</p></div></div>' for i, (a, b, _) in enumerate(START))
    groups, jump = [], [('start-here', 'Start here', 'cap')]
    for gid, gname, gsub, keys in GROUPS:
        cards = ''.join(card(k, pages[k], root, sp0) for k in keys if k in pages)
        if not cards:
            continue
        jump.append((gid, gname, keys[0]))
        groups.append(f'<section class="ht-group" id="{gid}"><h2 class="ht-h"><span class="ht-hic">{svg(keys[0], 24)}</span>'
                      f'<span>{esc(gname)}</span></h2><p class="ht-sub">{esc(gsub)}</p><div class="ht-cards">{cards}</div></section>')
    adv = []
    for sk, items in (doc.get('advanced') or {}).items():
        items = [x for x in (items or []) if isinstance(x, dict) and x.get('live') and x.get('title')]
        if not items:
            continue
        lab = next((s.get('menu_label') or s['label'] for s in sports.SPORTS if s['key'] == sk), sk)
        cards = ''.join(f'<div class="ht-card ht-adv-card"><h3>{esc(x["title"])}</h3><p>{esc(x.get("text", ""))}</p></div>' for x in items)
        adv.append(f'<div class="ht-adv" data-adv="{esc(sk)}" hidden><h2 class="ht-h"><span class="ht-hic">{svg("trends", 24)}</span>'
                   f'<span>Advanced: {esc(lab)}</span></h2><p class="ht-sub">My deeper angles for {esc(lab)}.</p><div class="ht-cards">{cards}</div></div>')
    all_tips = tips(pages)
    tip_cards = ''.join(tip_html(*t) for t in all_tips)
    jl = ''.join(f'<li><a href="#{gid}"><span class="ht-ric">{svg(k, 18)}</span>{esc(n)}</a></li>' for gid, n, k in jump)
    rail = (f'<aside class="ht-rail" aria-label="On this page">'
            f'<div class="ht-box"><div class="ht-box-k">On this page</div><ul class="ht-jump">{jl}</ul></div>'
            f'<div class="ht-box ht-tips-box"><div class="ht-box-h"><span class="ht-bic gold">{svg("tip", 22)}</span>RTYB Tips</div>'
            f'<div class="ht-tips">{tip_cards}</div></div>'
            f'<div class="ht-box"><div class="ht-box-h"><span class="ht-bic">{svg("book", 22)}</span>Learn the bets</div>'
            f'<p>RTYB 101 is how to use the site. Betting Guides explain the bets.</p>'
            f'<a class="ht-link" href="{root}betting-guides/first-segment-betting/">First-segment betting &rarr;</a>'
            f'<a class="ht-link" href="{root}betting-guides/">All Betting Guides &rarr;</a>'
            f'<a class="ht-link" href="{root}betting-guides/glossary/">Glossary &rarr;</a></div>'
            f'<div class="ht-box"><div class="ht-box-h"><span class="ht-bic gold">{svg("user", 22)}</span>Free account</div>'
            f'<p>A free account opens more trends, streaks and picks every day.</p>'
            f'<a class="btn-gold" href="{root}login/">Join free</a></div>'
            + (f'<div class="ht-box"><div class="ht-box-h"><span class="ht-bic gold">{svg("mail", 22)}</span>The Running Tab</div>'
            f'<p>How I handicap the board each week. Free.</p><a class="btn-ghost" href="#running-tab">Subscribe free</a></div>' if __import__('signup').ON else '') +
            f'</aside>')
    pill = (f'<span class="ht-badge"><span class="ht-badge-ic">{svg("cap", 16)}</span>RTYB 101</span>')
    ld = json.dumps({'@context': 'https://schema.org', '@type': 'WebPage', 'name': TITLE, 'description': DESC,
                     'mainEntity': {'@type': 'ItemList', 'itemListElement': [
                         {'@type': 'ListItem', 'position': i + 1, 'item': {
                             '@type': 'HowTo', 'name': f'How to use {NAMES[k]} on Run To Your Bets',
                             'step': [{'@type': 'HowToStep', 'name': fill(s['title']), 'text': fill(s['text'])} for s in pages[k]['steps']]}}
                         for i, k in enumerate(k for _, _, _, ks in GROUPS for k in ks if k in pages)]},
                     'publisher': {'@type': 'Organization', 'name': 'Run To Your Bets'}})
    return (f'<article class="hp-sec ht-page" data-sp0="{sp0}">{pill}<h1>{TITLE}</h1>'
            f'<p class="lead">Every page in a few quick steps, plus my tips. '
            f'The teal RTYB 101 button next to a page title opens the same walkthrough.</p>'
            f'{sps}'
            f'<div class="ht-grid"><div class="ht-main">'
            f'<section class="ht-group" id="start-here"><h2 class="ht-h"><span class="ht-hic">{svg("cap", 24)}</span><span>Start here</span></h2>'
            f'<p class="ht-sub">Three steps, every night</p><div class="ht-start">{start}</div>{prefs.hint_html("howto", root)}</section>'
            f'<div class="ht-tips-row" aria-label="RTYB Tips"><div class="ht-box-h"><span class="ht-bic gold">{svg("tip", 20)}</span>RTYB Tips</div>'
            f'<div class="ht-tips">{tip_cards}</div></div>'
            f'{"".join(groups)}{"".join(adv)}</div>{rail}</div>'
            f'<script type="application/ld+json">{ld}</script>{JS}</article>')


JS = '''<script>
(function () {
  var SEG = %s, LINE = %s;
  var page = document.querySelector('.ht-page'); if (!page) return;
  var root = '../', sp0 = page.getAttribute('data-sp0');
  var COLLEGE = ['ncaab', 'ncaaf', 'ncaabase'];
  function apply(sp, label, slug) {
    page.querySelectorAll('[data-raw]').forEach(function (e) {
      e.textContent = e.getAttribute('data-raw').replace(/\\{sport\\}/g, sp ? label : 'every sport')
        .replace(/\\{seg\\}/g, sp ? (SEG[sp] || 'first segment') : 'first segment').replace(/\\{line\\}/g, sp ? (LINE[sp] || 'spread') : 'spread');
    });
    page.querySelectorAll('.ht-open').forEach(function (a) {
      var p = a.getAttribute('data-path');
      if (a.hasAttribute('data-keep') && !sp) { a.href = a.getAttribute('data-keep'); return; }
      a.href = sp ? root + slug + '/' + p : (a.hasAttribute('data-ix') ? root + p : root + sp0 + '/' + p);
    });
    page.querySelectorAll('[data-only="college"]').forEach(function (c) { c.hidden = !!sp && COLLEGE.indexOf(sp) === -1; });
    page.querySelectorAll('.ht-tip, .ht-step').forEach(function (t) {
      var s = (t.getAttribute('data-sports') || '').split(' ').filter(Boolean);
      t.hidden = !!sp && s.length > 0 && s.indexOf(sp) === -1;
    });
    page.querySelectorAll('[data-adv]').forEach(function (d) { d.hidden = d.getAttribute('data-adv') !== sp; });
    wide();
  }
  // an odd card out spans the row on two columns (Chris, Dec 11: no blank space on desktop)
  function wide() {
    page.querySelectorAll('.ht-cards').forEach(function (g) {
      var v = [].filter.call(g.children, function (c) { c.classList.remove('ht-wide'); return !c.hidden; });
      if (v.length %% 2) v[v.length - 1].classList.add('ht-wide');
    });
  }
  wide();
  page.querySelectorAll('.ht-sp').forEach(function (b) {
    b.addEventListener('click', function () {
      page.querySelectorAll('.ht-sp').forEach(function (x) { x.setAttribute('aria-pressed', String(x === b)); });
      apply(b.getAttribute('data-sp'), b.textContent, b.getAttribute('data-slug'));
      try { history.replaceState(null, '', b.getAttribute('data-sp') ? '#' + b.getAttribute('data-slug') : location.pathname); } catch (e) {}
    });
  });
  var h = location.hash.slice(1);
  if (h) { var b = page.querySelector('.ht-sp[data-slug="' + h + '"]'); if (b) b.click(); }
})();
</script>''' % (json.dumps(SEG), json.dumps(LINE))


def write(page, status, logo_svg):
    doc = config()
    out = page(f'{TITLE}: Odds, Trends, Streaks & Picks | Run To Your Bets', DESC, body(doc, '../'), status, depth='../',
               noindex=not is_live(doc)).replace('__LOGO_SVG__', logo_svg)
    os.makedirs(os.path.join(ROOT, SLUG), exist_ok=True)
    with open(os.path.join(ROOT, SLUG, 'index.html'), 'w', encoding='utf-8') as f:
        f.write(out)
