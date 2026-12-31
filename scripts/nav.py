"""
The site nav, defined once for every page (home, the index pages, Betting
Guides, every sport page; admin has its own). Every list in it comes from
content/site_settings.json through sports.py (MAIN_MENU, LAUNCHED,
page_links, BOTTOM_BAR).

Desktop, row 1 (every page):
  Logo · SPORTS · MATCHUPS · ODDS · TRENDS · STATS · PICKS (gold), then on
  the right: SIGN UP (guests; the register page has the Sign in link) or the
  avatar when signed in, whose menu has the light / dark switch. SPORTS opens one menu of the sports (league icon +
  name, each to its hub); the rest go to the index pages. The current one
  is purple with a purple bar under it (Chris, Dec 3).
Row 2:
  home            none
  index pages     a yellow label row with the section name, then All and
                  the sports, each to that sport's page for the section
  sport pages     a yellow row with the sport's icon and name (its hub),
                  then its pages: Picks · Matchups · Odds · Trends ·
                  Stats · Teams
Phones: ☰ · Logo, then the account controls (guest: FREE PICKS · Sign up;
free: gold FREE PICKS · purple avatar; Premium: purple ticket + PICKS · gold avatar; Chris, Dec 3), row 2 as
on desktop (the index sports row keeps only the sports in season), a fixed
bottom bar (sports.BOTTOM_BAR) and the ☰ menu: ALL SPORTS (the index pages
as one row of five buttons, Picks gold), SPORTS (icon + name; tapping a row
opens "[SPORT] Home →" and its pages as pills, two rows of three, all white, one sport
at a time) and MORE (Betting Guides, RTYB 101 once /how-to-use/ is live, The Running Tab). While sports.PICKS_LIVE is False every Picks link opens the
Preview pages (/preview/, /{sport}/preview/), which light up Picks.
The avatar menu is scripts/account.py.

Styles live with the rest of the site's in template.html's <style> (the .hn,
.hr2, .hm and .bb rules), which the build writes out as assets/site.css.

`base` prefixes every link: the relative depth on the home-style pages
('', '../'), '/' on sport pages (SITE_ROOT is added at load).
"""
import html
import os

import account
import icons
import sports

# a sport page's section -> the main-menu item it lights up
SECTION_TAB = {'futures': 'odds', 'line-moves': 'odds', 'parlays': 'picks', 'parlays-multi': 'picks', 'games': 'matchups', 'odds': 'odds', 'trends': 'trends', 'due': 'trends', 'streaks': 'streaks', 'stats': 'stats', 'picks': 'picks', 'preview': None, 'bestbets': 'picks',
               'hub': 'sports', 'teams': 'sports', 'conferences': 'sports', 'guide': 'sports', 'ratings': 'sports', 'power-ratings': 'sports'}
# the sport page each index page's sports row opens
INDEX_SECTION = {'matchups': 'games', 'odds': 'odds', 'trends': 'trends', 'streaks': 'streaks', 'stats': 'stats', 'picks': 'picks', 'preview': 'preview'}

# simple stroke icons for the bottom bar, all on a 24px grid
TAB_ICON = {
    # Chris, Dec 3: Matchups head-to-head arrows, Stats numbers, Picks a bet ticket
    'matchups': '<path d="M4 8h14l-3-3"/><path d="M20 16H6l3 3"/>',
    'odds': '<path d="M20.6 13.4l-7.2 7.2a2 2 0 0 1-2.8 0L3 13V3h10l7.6 7.6a2 2 0 0 1 0 2.8z"/><circle cx="7.5" cy="7.5" r="1.5"/>',
    'trends': '<polyline points="3 17 9 11 13 15 21 7"/><polyline points="15 7 21 7 21 13"/>',
    'stats': '<path d="M3.5 9.5L5.5 8v9"/><path d="M9 9.8a2 2 0 0 1 3.8.6c0 2-3.8 3.6-3.8 6.6h4"/><path d="M15.5 8h4l-2.3 3.2a2.9 2.9 0 1 1-1.9 5.2"/>',
    'picks': '<path d="M4 7h16v3a2 2 0 0 0 0 4v3H4v-3a2 2 0 0 0 0-4z"/><path d="M14 7v2M14 11v2M14 15v2"/>',
    'streaks': '<path d="M12 3c.5 3.5 4.5 5.5 4.5 10a4.5 4.5 0 0 1-9 0c0-2.2 1.1-3.6 2.2-4.6.2 1.6 1 2.6 2 2.9C11.2 9 11 6 12 3z"/>',
}
SUN = ('<svg class="ht-sun" viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="4"/>'
       '<path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/></svg>')
MOON = '<svg class="ht-moon" viewBox="0 0 24 24" aria-hidden="true"><path d="M21 12.8A9 9 0 1 1 11.2 3a7 7 0 0 0 9.8 9.8z"/></svg>'

CUR = ' aria-current="page"'


def esc(s):
    return html.escape('' if s is None else str(s), quote=True)


def index_href(base, key):
    return base + sports.INDEX_FOLDERS[key]


def sport_href(base, sp, sec):
    """The sport's page for a section ('hub' = /{slug}/)."""
    if sec == 'hub':
        return f"{base}{sp['slug']}/"
    if sec == 'preview':
        path = sports.preview_path(sp)
    else:
        path = sports.picks_path(sp) if sec == 'picks' else sports.section_path(sp, sec)
    return base + path.lstrip('/')


def _pages(base, sp):
    """The sport's pages in the settings' order (sports.page_links)."""
    return [(sec, label, base + path.lstrip('/')) for sec, label, path in sports.page_links(sp)]


def _names(sp):
    """'College Basketball' on desktop, 'NCAAB' on phones."""
    if sp['menu_label'] == sp['label']:
        return esc(sp['label'])
    return f'<span class="nm-full">{esc(sp["menu_label"])}</span><span class="nm-abbr">{esc(sp["label"])}</span>'


def _sports_menu(base, sps, cur):
    items = ''.join(f'<a class="hn-sp-item" href="{base}{sp["slug"]}/">{icons.sport_icon(sp)}{esc(sp["menu_label"])}</a>' for sp in sps)
    return (f'<div class="hn-sp"><button class="hn-link hn-sp-link" type="button" aria-haspopup="true" aria-expanded="false"'
            f'{CUR if cur else ""}>{esc(dict(sports.MAIN_MENU).get("sports", "Sports"))}</button>'
            f'<div class="hn-sp-menu">{items}</div></div>')


def _phone_sport(base, sp, i):
    """A ☰ sport row: icon + name; tapping it opens its Home button and its
    pages as pills (two rows of three) right under it."""
    pills = ''.join(f'<a class="hm-pill" href="{href}">{esc(label)}</a>' for sec, label, href in _pages(base, sp))
    return (f'<div class="hm-sport"><button class="hm-row" type="button" aria-expanded="false" aria-controls="hmP{i}">'
            f'<span class="hm-name">{icons.sport_icon(sp)}{esc(sp["menu_label"])}</span></button>'
            f'<div class="hm-open" id="hmP{i}" hidden><a class="hm-home" href="{base}{sp["slug"]}/">{esc(sp["label"])} Home &rarr;</a>'
            f'<div class="hm-pills">{pills}</div></div></div>')


def _phone_all(base):
    """ALL SPORTS: the index pages as equal buttons, three to a row (Picks gold)."""
    return '<div class="hm-all">' + ''.join(
        f'<a class="hm-all-btn{" gold" if key == "picks" else ""}" href="{index_href(base, key)}">{_tab_svg(key, "hm-ico")}<span>{esc(label)}</span></a>'
        for key, label in sports.MAIN_MENU if key != 'sports') + '</div>'


def _tab_svg(key, cls=''):
    """A section's tab bar icon (the ☰ menu shows it smaller, Chris Dec 3); '' if it has none."""
    ic = TAB_ICON.get(key)
    return f'<svg class="{cls}" viewBox="0 0 24 24" aria-hidden="true">{ic}</svg>' if ic else ''


def _tools_item(base):
    """Betting Tools under Betting Guides in the phone menu (Chris, Dec 28)."""
    return f'<a class="hm-item" href="{base}betting-tools/">Betting Tools</a>' if _built('betting-tools') else ''


def _howto_item(base):
    """RTYB 101 under Betting Guides in the phone menu (Chris, Dec 11), once /how-to-use/ is live."""
    import howto_page
    if not howto_page.is_live():
        return ''
    return (f'<a class="hm-item hm-learn" href="{base}how-to-use/"><span class="hm-learn-ic" aria-hidden="true">'
            f'{howto_page.svg("cap", 18)}</span>RTYB 101</a>')   # teal: the learning color (Chris, Dec 11)


def bottom_bar(base, current=None):
    tabs = ''.join(
        f'<a class="bb-tab" href="{index_href(base, key)}"{CUR if key == current else ""}>'
        f'<span class="bb-chip"><svg viewBox="0 0 24 24" aria-hidden="true">{TAB_ICON[key]}</svg><span>{esc(label)}</span></span></a>'
        for key, label in sports.BOTTOM_BAR)
    return f'<nav class="bb" aria-label="Sections" style="--bb-n:{len(sports.BOTTOM_BAR)}" data-n="{len(sports.BOTTOM_BAR)}">{tabs}</nav>'


PARLAY_ON = {'parlays': 'all', 'parlays-multi': 'multi'}
# Odds' own index pages (Chris, Dec 19: the Streaks-style row): All, then each sport's page of the same kind
ODDS_SUB = {'futures': ('Futures', 'futures/'), 'line-moves': ('Line Moves', 'line-moves/'),
            'power-ratings': ('Power Ratings', 'power-ratings/')}


def _sub_has(key, sp):
    if key == 'futures':
        import futures_pages
        return futures_pages.has_page(sp['key'])
    if key == 'power-ratings':
        return sp['key'] in sports.RATINGS_SPORTS
    return True   # the Parlays pages' row (Chris, Dec 18: the Picks row, sports to their parlays)


# Chris, Dec 30: six links, not eleven; a group's own tools are the pills under the row
TOOLS_ROW = (('betting-tools/', 'All'), ('betting-tools/let-it-ride/', 'Let It Ride'), ('futures/sudden-death/', 'Sudden Death'), ('betting-tools/series-price/', 'Series Price'), ('betting-tools/make-your-own-line/', 'Your Line'),
             ('betting-tools/bet-size-simulator/', 'Bet Size'), ('parlays/parlay-calculator/', 'Parlays'))
TOOL_GROUPS = ((('betting-tools/bet-size-simulator/', 'Simulator'), ('betting-tools/martingale-calculator/', 'Martingale'), ('betting-tools/fibonacci-calculator/', 'Fibonacci'),
                ('betting-tools/paroli-calculator/', 'Paroli')),
               (('parlays/parlay-calculator/', 'Parlay'), ('parlays/round-robin-calculator/', 'Round Robin'), ('parlays/payouts/', 'Payouts')))


def tools_row(base, on):
    """Row 2 on every Betting Tools page (Chris, Dec 29): the hub, then each tool, the current one gold, and the pills of the
    group it's in. on: the page's path. Phones: two lines, never a sideways scroll."""
    grp = next((g for g in TOOL_GROUPS if on in dict(g)), ())
    links = ''.join(f'<a class="hr2-link" href="{base}{p}"{CUR if p == on or (grp and p == grp[0][0]) else ""}>{name}</a>' for p, name in TOOLS_ROW)
    pills = ''.join(f'<a class="seg-btn" href="{base}{p}"{CUR if p == on else ""}>{name}</a>' for p, name in grp)
    return (f'<div class="hr2 hr2-tools"><div class="hr2-inner"><a class="hr2-label" href="{base}betting-tools/">Betting Tools</a>'
            f'<nav class="hr2-links" aria-label="Betting tools">{links}</nav></div></div>'
            + (f'<nav class="tool-pills" aria-label="{"Bet sizing" if grp[0][1] == "Simulator" else "Parlay"} tools">{pills}</nav>' if grp else ''))


def index_row(base, key, sps):
    """Row 2 on an index page: the section's name, then All and the sports.
    Phones keep only the sports in season (sports.IN_SEASON). Parlays (/parlays/, /parlays/multi-sport/) use the
    Picks row: All, each sport's parlay page, then Multi-Sport."""
    live = {s['key'] for s in sports.IN_SEASON}
    n = sum(1 for sp in sps if sp['key'] in live)
    if key in PARLAY_ON:
        import parlays
        on = PARLAY_ON[key]
        links = (f'<a class="hr2-link" href="{base}parlays/"{CUR if on == "all" else ""}>All</a>' + ''.join(
            f'<a class="hr2-link{"" if sp["key"] in live else " hr2-off"}" href="{base}{sp["slug"]}/parlays/">{icons.sport_icon(sp)}{_names(sp)}</a>'
            for sp in sps if sp['key'] in parlays.SPORTS and sp['key'] in live)   # in season only, so Multi-Sport fits (Chris, Dec 18)
            + f'<a class="hr2-link" href="{base}parlays/multi-sport/"{CUR if on == "multi" else ""}>Multi-Sport</a>')
        return (f'<div class="hr2"><div class="hr2-inner"><p class="hr2-label">Picks</p>'
                f'<nav class="hr2-links hr2-sports{" hr2-many" if n > 4 else ""}" aria-label="Parlays by sport">{links}</nav></div></div>')
    if key in ODDS_SUB:
        lab, path = ODDS_SUB[key]
        links = f'<a class="hr2-link" href="{base}{path}"{CUR}>All</a>' + ''.join(
            f'<a class="hr2-link{"" if sp["key"] in live else " hr2-off"}" href="{base}{sp["slug"]}/{path}">{icons.sport_icon(sp)}{_names(sp)}</a>'
            for sp in sps if _sub_has(key, sp))
        return (f'<div class="hr2"><div class="hr2-inner"><p class="hr2-label">{esc(lab)}</p>'
                f'<nav class="hr2-links hr2-sports{" hr2-many" if n > 5 else ""}" aria-label="Sports">{links}</nav></div></div>')
    label = dict(sports.MAIN_MENU).get(key, key.title())
    links = f'<a class="hr2-link" href="{index_href(base, key)}"{CUR}>All</a>' + ''.join(
        f'<a class="hr2-link{"" if sp["key"] in live else " hr2-off"}" href="{sport_href(base, sp, INDEX_SECTION[key])}">{icons.sport_icon(sp)}{_names(sp)}</a>'
        for sp in sps)
    return (f'<div class="hr2"><div class="hr2-inner"><p class="hr2-label">{esc(label)}</p>'
            f'<nav class="hr2-links hr2-sports{" hr2-many" if n > 5 else ""}" aria-label="Sports">{links}</nav></div></div>')


PHONE_PAGE_NAMES = {'conferences': 'Confs', 'ratings': 'Ratings'}   # the sport row on phones: a shorter name for a page, when one needs it


def _page_name(sec, label):
    if sec not in PHONE_PAGE_NAMES:
        return esc(label)
    return f'<span class="nm-full">{esc(label)}</span><span class="nm-abbr">{esc(PHONE_PAGE_NAMES[sec])}</span>'


# pages reached through another page's hub cards light up that page
ROW_PARENT = {'due': 'trends'}   # Streaks has its own place in the row (Chris, Nov 29)


def sport_row(base, sp, section):
    """Row 2 on a sport page: the sport (its hub), then its pages (Trends
    stays lit on Streaks and Due Factor)."""
    on = ROW_PARENT.get(section, section)
    # nine pages don't fit a phone: Confs steps out where a sport has Power Ratings (Chris, Dec 29); it's a pill on Teams
    off = lambda sec: ' hr2-nophone' if sec == 'conferences' and on != sec and sp['key'] in sports.RATINGS_SPORTS else ''
    links = ''.join(f'<a class="hr2-link{off(sec)}" href="{href}"{CUR if sec == on else ""}>{_page_name(sec, label)}</a>'
                    for sec, label, href in _pages(base, sp))
    return (f'<div class="hr2"><div class="hr2-inner"><a class="hr2-label hr2-sport" href="{base}{sp["slug"]}/">{icons.sport_icon(sp)}{_names(sp)}</a>'
            f'<nav class="hr2-links hr2-pages" aria-label="{esc(sp["menu_label"])} pages">{links}</nav></div></div>')


def header(base, status, sport=None, section=None, home_href=None, current=None):
    """The nav bar, row 2, phone menu and bottom bar. status: [(sport, ...)]
    for the sports shown; sport/section: the sport page being shown;
    current: the index page being shown ('matchups', 'odds', 'trends',
    'stats', 'picks')."""
    home_href = home_href or base or './'
    sps = [x[0] for x in status]
    tool = current[6:] if (current or '').startswith('tools:') else None   # a Betting Tools page: 'tools:' + its path
    if tool is not None:
        current = 'tools'
    tab = SECTION_TAB.get(current, current) if current else (SECTION_TAB.get(section) if sport else None)
    desk = ''
    for key, label in sports.MAIN_MENU:
        if key == 'sports':
            desk += _sports_menu(base, sps, tab == 'sports')
        else:
            desk += (f'<a class="hn-link{" hn-gold" if key == "picks" else ""}" href="{index_href(base, key)}"'
                     f'{CUR if key == tab else ""}>{esc(label)}</a>')
    if _built('betting-tools'):   # Chris, Dec 29: a way in from the top menu
        desk += f'<a class="hn-link" href="{base}betting-tools/"{CUR if tab == "tools" else ""}>Tools</a>'
    phone = ''.join(_phone_sport(base, sp, i) for i, sp in enumerate(sps))
    premium = f'{base}#premium'
    row2 = tools_row(base, tool) if tool is not None else sport_row(base, sport, section) if sport else index_row(base, current, sps) if current in INDEX_SECTION or current in PARLAY_ON or current in ODDS_SUB else ''
    return f'''
<header class="hn">
  <div class="hn-inner">
    <button class="hn-burger" id="hnBurger" type="button" aria-label="Open menu" aria-expanded="false" aria-controls="hnMenu">
      <span class="hb-lines" aria-hidden="true"><span></span><span></span><span></span></span><span class="hb-x" aria-hidden="true">&times;</span></button>
    <a class="brand" href="{home_href}" aria-label="RTYB home">__LOGO_SVG__</a>
    <nav class="hn-links" aria-label="Main">{desk}</nav>
    <a class="hn-picks-pill" href="{index_href(base, 'picks')}">{_tab_svg('picks', 'hpp-ico')}<span class="hpp-free">Free Picks</span><span class="hpp-prem">Picks</span></a>
    <div class="hn-right">
      <button class="hn-theme" type="button" aria-label="Switch to light mode">{SUN}{MOON}</button>
      <a class="hn-login" rel="nofollow" href="{base}login/">Log in</a>
      <a class="hn-signin" rel="nofollow" href="{premium}">Join free</a>
      {account.account_html(base)}
    </div>
  </div>
</header>{row2}
<div class="hm" id="hnMenu" hidden>
  <div class="hm-body">
    <p class="hm-label">All sports</p>
    {_phone_all(base)}
    <p class="hm-label">Sports</p>
    {phone}
    <p class="hm-label">More</p>
    <a class="hm-item hm-login" rel="nofollow" href="{base}login/">Log in</a>
    <a class="hm-item" href="{base}betting-guides/">Betting Guides</a>
    {_tools_item(base)}
    {_howto_item(base)}
    {_tab_item(premium)}
  </div>
</div>
{bottom_bar(base, tab)}{JS}'''


# The Sports menu, the phone sheet and the guests' sun/moon switch. Signed-in
# people switch the theme in the avatar menu (scripts/account.py); each
# page's own script wires that one.
JS = '''
<script>
(function() {
  'use strict';
  var sp = document.querySelector('.hn-sp');
  if (sp) {
    var b = sp.querySelector('.hn-sp-link');
    function setSp(open) { sp.classList.toggle('open', open); b.setAttribute('aria-expanded', String(open)); }
    b.addEventListener('click', function(e) { e.stopPropagation(); setSp(!sp.classList.contains('open')); });
    document.addEventListener('click', function(e) { if (!e.target.closest('.hn-sp')) setSp(false); });
    document.addEventListener('keydown', function(e) { if (e.key === 'Escape') setSp(false); });
  }
  var menu = document.getElementById('hnMenu'), burger = document.getElementById('hnBurger');
  function setMenu(open) {
    menu.hidden = !open;
    burger.setAttribute('aria-expanded', String(open));
    burger.setAttribute('aria-label', open ? 'Close menu' : 'Open menu');
    document.body.classList.toggle('hm-open', open);
  }
  burger.addEventListener('click', function() { setMenu(menu.hidden); });
  document.addEventListener('keydown', function(e) { if (e.key === 'Escape' && !menu.hidden) setMenu(false); });
  menu.querySelectorAll('a').forEach(function(a) { a.addEventListener('click', function() { setMenu(false); }); });
  // one sport open at a time; tapping the open row again closes it
  var rows = menu.querySelectorAll('.hm-row');
  rows.forEach(function(b) {
    b.addEventListener('click', function() {
      var open = b.getAttribute('aria-expanded') !== 'true';
      rows.forEach(function(x) {
        var on = x === b && open;
        x.setAttribute('aria-expanded', String(on));
        x.parentNode.classList.toggle('open', on);
        document.getElementById(x.getAttribute('aria-controls')).hidden = !on;
      });
    });
  });
  // the sport row on phones fades at the right edge until it's scrolled to the end
  document.querySelectorAll('.hr2-pages').forEach(function(r) {
    function edge() { r.classList.toggle('hr2-end', r.scrollLeft + r.clientWidth >= r.scrollWidth - 2); }
    r.addEventListener('scroll', edge, { passive: true });
    window.addEventListener('resize', edge);
    edge();
    if (document.fonts && document.fonts.ready) document.fonts.ready.then(edge);   // measured again in the real font (Dec 29: Ratings looked cut off)
  });
  // dark is the default; the choice is kept on the device
  var root = document.documentElement, tb = document.querySelector('.hn-theme');
  function label() { if (tb) tb.setAttribute('aria-label', root.getAttribute('data-theme') === 'light' ? 'Switch to dark mode' : 'Switch to light mode'); }
  label();
  // the page's own theme script (wired to the avatar menu's #themeToggle) flips and saves it
  if (tb) tb.addEventListener('click', function() { var t = document.getElementById('themeToggle'); if (t) t.click(); label(); });
})();
</script>'''

# First thing in every page's <head>: the saved theme, else dark, before
# anything paints. Guests always get dark (they have no switch; Chris, Dec 3).
THEME_HEAD = ("<script>(function(){var t='dark';try{if(localStorage.getItem('rtyb-theme')==='light'&&(localStorage.getItem('rtyb-user')||/[?&]user=/.test(location.search)))t='light';}catch(e){}"
              "document.documentElement.setAttribute('data-theme',t);})();</script>")


# ------------------------------------------------------------------ footer
# One footer on every page (sports.FOOTER). Desktop: the logo and its line
# with the Running Tab signup on the right; six link columns; the 21+ line,
# the small print, copyright and legal links. Phones: stacked, the columns
# as tap-to-open rows (closed; the links are in the HTML). Links are site
# paths made root-aware with __ROOT__ (seo.finish fills it in).

def seg_short(sp):
    """'1st Period', '1Q & 1H', 'NRFI & F5', '1H'."""
    if sp['key'] == 'nhl':
        return sp['segments'][0]['label']
    return ' & '.join(s['tag'] for s in sp['segments'])


LEARN = [('Betting Guides', ''), ('First-Segment Betting', 'first-segment-betting/'), ('What 1Q, 1H and 2H Mean', 'quarters-halves/'),
         ('Moneyline', 'moneyline/'), ('Spread', 'spread/'), ('Totals', 'totals/'), ('NRFI & YRFI', 'nrfi-yrfi/'),
         ('Both Teams to Score', 'btts/'), ('Bet by Persona', 'bet-by-persona/'), ('Units', 'units/')]
# the parlay guides join Learn the day their files exist (Chris, Dec 18: How to Bet Parlays, Round Robins)
LEARN_LATER = [('How Power Ratings Work', 'power-ratings/'), ('How to Bet Parlays', 'parlays/'), ('Round Robins', 'round-robins/')]

_SITE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _built(rel):
    return os.path.exists(os.path.join(_SITE, rel.strip('/'), 'index.html'))


def footer_rows():
    """The footer in two rows (Chris, Dec 18; canvas "Footer in two rows"): row 1 what bettors come for, row 2
    learning, tools and the company. [[(heading, [(text, href)])], [...]]"""
    live = sports.LAUNCHED
    odds = [(f"{sports.seo_name(sp)}{'' if sp['key'] in sports.COLLEGE else ' ' + seg_short(sp)} Odds", f"/{sp['slug']}/odds/") for sp in live]
    odds += [(t, h) for t, h in (('Line Moves', '/line-moves/'), ('Futures Odds', '/futures/'), ('Games on TV', '/tv/')) if _built(h)]
    trends = [(f"{sports.seo_name(sp)} Trends", f"/{sp['slug']}/trends/") for sp in live] + [('Streaks', '/streaks/'), ('Stats', '/stats/')]
    trends += [('Power Ratings', '/power-ratings/')] if _built('/power-ratings/') else []   # Chris, Dec 29
    picks = ([('Picks', '/picks/')] if sports.PICKS_LIVE else []) + [('Parlays', '/parlays/'), ('Best Bets', '/best-bets/')]
    picks += [(t, h) for t, h in (('Run It Back', '/run-it-back/'), ('Betting Recaps', '/recaps/'), ('Matchups', '/matchups/')) if _built(h)]
    row1 = [('Sports', [(sports.seo_name(sp), f"/{sp['slug']}/") for sp in live]), ('Lines & Odds', odds),   # "Lines" (Chris, Dec 19)
            ('Trends & Stats', trends), ('Picks & Parlays', picks)]
    learn = [(t, f'/betting-guides/{p}') for t, p in LEARN]
    learn[1:1] = [(t, f'/betting-guides/{p}') for t, p in LEARN_LATER if _built(f'betting-guides/{p}')]
    resources = [(t, h) for t, h in (('RTYB 101: How to Use', '/how-to-use/'), ('Glossary', '/betting-guides/glossary/'),
                                    ('Betting Tools', '/betting-tools/'), ('Site Map', '/site-map/'))   # each tool is on the hub (Chris, Dec 29)
                 if h == '/site-map/' or _built(h)]
    import about_page
    rtyb = ([('About', '/about/')] if about_page.live() else []) + [(t, h) for t, h in (('Betting Staff', '/betting-staff/'),) if _built(h)]
    import signup
    rtyb += ([('The Running Tab', '#running-tab')] if signup.ON else []) + [('Pricing', '/pricing/'), ('Contact', '/contact/')]
    return [row1, [('Learn', learn), ('Resources', resources), ('Run To Your Bets', rtyb)]]


def footer_columns():
    """Every column, both rows (llms.txt and the tests read the links from here)."""
    return [c for row in footer_rows() for c in row]


def rooted(href):
    return '__ROOT__' + href[1:] if href.startswith('/') else href


# the social accounts under the footer's logo (sports.SOCIALS; Chris, Dec 9): icon and name
SOCIAL_ICONS = {
    'Instagram': '<svg viewBox="0 0 24 24" width="16" height="16" aria-hidden="true"><path fill="currentColor" d="M12 2.2c3.2 0 3.6 0 4.8.1 3.3.1 4.8 1.7 4.9 4.9.1 1.3.1 1.6.1 4.8s0 3.6-.1 4.8c-.1 3.2-1.7 4.8-4.9 4.9-1.3.1-1.6.1-4.8.1s-3.6 0-4.8-.1c-3.3-.1-4.8-1.7-4.9-4.9C2.2 15.6 2.2 15.2 2.2 12s0-3.6.1-4.8C2.4 3.9 3.9 2.4 7.2 2.3 8.4 2.2 8.8 2.2 12 2.2ZM12 0C8.7 0 8.3 0 7.1.1 2.7.3.3 2.7.1 7.1 0 8.3 0 8.7 0 12s0 3.7.1 4.9c.2 4.4 2.6 6.8 7 7 1.2.1 1.6.1 4.9.1s3.7 0 4.9-.1c4.4-.2 6.8-2.6 7-7 .1-1.2.1-1.6.1-4.9s0-3.7-.1-4.9c-.2-4.4-2.6-6.8-7-7C15.7 0 15.3 0 12 0Zm0 5.8a6.2 6.2 0 1 0 0 12.4 6.2 6.2 0 0 0 0-12.4ZM12 16a4 4 0 1 1 0-8 4 4 0 0 1 0 8Zm6.4-11.8a1.4 1.4 0 1 0 0 2.9 1.4 1.4 0 0 0 0-2.9Z"/></svg>',
    'Reddit': '<svg viewBox="0 0 24 24" width="16" height="16" aria-hidden="true"><path fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round" d="M4 4h16a1 1 0 0 1 1 1v11a1 1 0 0 1-1 1h-8l-5 4v-4H4a1 1 0 0 1-1-1V5a1 1 0 0 1 1-1z"/><path fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" d="M8 13.5V8.5M8 10.5c.5-1.4 1.6-2 3-2M13 13.8l2.6-6"/></svg>',   # a plain r/ chat bubble
    'Threads': '<svg viewBox="0 0 24 24" width="16" height="16" aria-hidden="true"><path fill="currentColor" d="M17.7 11.1c-.1-.05-.2-.1-.3-.14-.18-3.3-1.98-5.2-5-5.22h-.04c-1.81 0-3.31.77-4.24 2.18l1.66 1.14c.69-1.05 1.78-1.27 2.58-1.27h.03c.99.01 1.74.3 2.23.86.35.41.59.98.71 1.69-.88-.15-1.83-.2-2.85-.14-2.86.16-4.7 1.83-4.58 4.16.06 1.18.65 2.2 1.66 2.86.85.56 1.95.84 3.09.78 1.51-.08 2.69-.66 3.51-1.71.62-.8 1.02-1.84 1.19-3.14.72.43 1.25 1 1.55 1.69.5 1.17.53 3.09-1.03 4.65-1.37 1.37-3.02 1.96-5.51 1.98-2.76-.02-4.85-.91-6.21-2.63C4.86 15.35 4.2 13 4.18 12c.02-1 .68-3.35 1.97-4.99C7.51 5.29 9.6 4.4 12.36 4.38c2.78.02 4.9.91 6.31 2.65.69.85 1.21 1.92 1.55 3.17l1.95-.52c-.41-1.53-1.07-2.85-1.97-3.95C18.38 3.5 15.77 2.42 12.37 2.4h-.01C8.97 2.42 6.4 3.51 4.68 5.65 3.15 7.56 2.36 10.21 2.33 11.99v.02c.03 1.78.82 4.43 2.35 6.34 1.72 2.14 4.29 3.23 7.68 3.25h.01c3.01-.02 5.13-.81 6.88-2.56 2.29-2.29 2.22-5.15 1.47-6.91-.54-1.26-1.57-2.28-2.98-2.96Zm-5.2 4.88c-1.26.07-2.57-.5-2.63-1.72-.05-.9.64-1.91 2.72-2.03.24-.01.47-.02.7-.02.76 0 1.46.07 2.1.21-.24 2.99-1.65 3.49-2.89 3.56Z"/></svg>',
    'X': '<svg viewBox="0 0 24 24" width="16" height="16" aria-hidden="true"><path fill="currentColor" d="M17.75 3h3.07l-6.71 7.67L22 21h-6.18l-4.84-6.33L5.44 21H2.37l7.18-8.2L2 3h6.34l4.37 5.78L17.75 3Zm-1.08 16.18h1.7L7.4 4.73H5.58l11.09 14.45Z"/></svg>',
    'Telegram': '<svg viewBox="0 0 24 24" width="16" height="16" aria-hidden="true"><path fill="currentColor" d="M21.4 4.3 2.9 11.4c-1 .4-1 1.6 0 1.9l4.7 1.5 1.8 5.6c.2.7 1.1.9 1.6.4l2.6-2.5 4.9 3.6c.6.4 1.4.1 1.6-.6l3.2-15.2c.2-.9-.7-1.6-1.9-1.8ZM9.9 14.6l-.4 3.7-1.4-4.4 9.6-6.2-7.8 6.9Z"/></svg>',
}


def socials():
    links = ''.join(f'<a class="sf-soc" href="{esc(h)}" target="_blank" rel="noopener" aria-label="Run To Your Bets on {esc(t)}">'
                    f'{SOCIAL_ICONS.get(t, "")}<span>{esc(t)}</span></a>' for t, h in sports.SOCIALS)
    return f'<p class="sf-socials">{links}</p>' if links else ''


def _tab_item(href):
    import signup
    return f'<a class="hm-item" href="{href}">The Running Tab</a>' if signup.ON else ''


def _footer_signup():
    import signup
    if not signup.ON:   # newsletter boxes off (Chris, Dec 21)
        return ''
    return ('<div class="sf-signup" id="running-tab"><h2>Get the Running Tab</h2><p>Free newsletter: last night&rsquo;s results, '
            'tonight&rsquo;s spots.</p><!--signup:footer--></div>')


def footer():
    def col(head, links):
        return (f'<div class="sf-col"><h2 class="sf-h"><button type="button" class="sf-tog" aria-expanded="false">'
                f'<span>{esc(head)}</span><i class="sf-pm" aria-hidden="true"></i></button></h2>'
                f'<ul class="sf-links">' + ''.join(f'<li><a href="{rooted(h)}">{esc(t)}</a></li>' for t, h in links) + '</ul></div>')
    row1, row2 = footer_rows()
    # Desktop (Chris, Dec 19): every link column in one row across, then the logo, the Running Tab signup and the
    # socials in one row under them. Phones: the logo and signup first, the columns as tap-to-open rows, then the socials.
    return f'''<footer class="sf">
  <div class="sf-inner">
    <div class="sf-main">
    <div class="sf-cols">
      {''.join(col(h, l) for h, l in row1 + row2)}
    </div>
    <div class="sf-base">
      <div class="sf-brand"><a class="sf-logo" href="__ROOT__" aria-label="Run To Your Bets home">__LOGO_SVG__</a>
        <p class="sf-line"><span class="sf-long">First period, quarter, half and inning betting. Odds, stats and trends for 7 sports, graded every night. Run to yours with the numbers.</span><span class="sf-short">First period, quarter, half and inning betting. Run to yours with the numbers.</span></p></div>
      {_footer_signup()}
      <div class="sf-follow"><h2 class="sf-fh">Follow us</h2>{socials()}</div>
    </div>
    </div>
    <div class="sf-bottom">
      <p class="sf-rg"><span class="sf-21">21+</span><span>Gambling problem? Call <a href="tel:18004262537">1-800-GAMBLER</a>. Please bet responsibly.</span></p>
      <p class="sf-small">Run To Your Bets is for information and entertainment. We don&rsquo;t take bets and we&rsquo;re not affiliated with any league, team or sportsbook. Records and units are for tracking only; past results don&rsquo;t predict future ones. Run To Your Bets may earn a commission from sportsbook links.</p>
      <div class="sf-legal"><p class="sf-copy">&copy; 2026 Run To Your Bets</p><p class="sf-meta"><a href="__ROOT__privacy/">Privacy</a> &middot; <a href="__ROOT__terms/">Terms</a> &middot; <a href="__ROOT__site-map/">Site Map</a> &middot; <a href="mailto:info@runtoyourbets.com">info@runtoyourbets.com</a></p></div>
    </div>
  </div>
  <script>
  (function() {{
    // phones: each column opens and closes on its own
    document.querySelectorAll('.sf-tog').forEach(function(b) {{
      b.addEventListener('click', function() {{
        var col = b.closest('.sf-col'), open = !col.classList.contains('open');
        col.classList.toggle('open', open);
        b.setAttribute('aria-expanded', open ? 'true' : 'false');
      }});
    }});
  }})();
  </script>
</footer>'''
