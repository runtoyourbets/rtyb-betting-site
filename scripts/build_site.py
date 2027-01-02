"""
Merge everything into the final embedded data blob and write the site's
generated pages.

Inputs (all relative to repo root, where this runs from in CI):
  base_data.json          -- static: team names (from the archived 2025-26
                              season file). Its old season stats are no longer
                              published -- summary / streaks / gamelog are
                              rebuilt every run from this season's graded
                              games (SEASON_START onward), see
                              build_season_stats().
  schedule_fresh.json      -- freshly fetched this run by fetch_schedule.py
  schedule_data.json      -- the PREVIOUSLY COMMITTED schedule (if any) --
                              read here (not overwritten by fetch_schedule.py)
                              so closing odds already saved on now-completed
                              games survive even once an odds API stops
                              returning them for a finished game.
  data_feed/oddsapi/nhl.json -- The Odds API's live 1P moneyline, totals,
                              3-way and BTTS (fetch_odds_theoddsapi.py),
                              keyed "date|away|home"
  template.html           -- shared site shell (head/nav/CSS/JS) with
                              per-page content marked off with
                              <!-- PAGE:<key> --> ... <!-- /PAGE:<key> -->
                              blocks, so one template drives every generated
                              page without duplicating markup or JS. The
                              client JS fetches the shared nhl/data.json
                              blob (below) at load time rather than reading
                              it out of an inline <script> tag.

Output (all static files -- no server, GitHub Pages "deploy from branch,
root" compatible):
  index.html, betting-guides/ -- home page and Betting Guides (scripts/home.py, guides.py)
  nhl/data.json             -- the full merged data blob (summary/streaks/
                              gamelog/schedule/divisions for all teams),
                              written ONCE and fetched by every generated
                              page's client JS, instead of being inlined
                              into each page individually.
  nhl/matchups/index.html  -- the Matchups page (nhl/games/ forwards to it)
  nhl/stats/index.html (+ stats/splits/, stats/day-of-week/, stats/edges/), nhl/trends/index.html -- drawn by assets/sport.js from nhl/sport.json
                         (and nhl/trends.json, scripts/trends.py)
  nhl/1st-period-stats/, nhl/hit-rates/ -- redirect stubs to nhl/stats/ (old URLs)
  schedule_data.json       -- OVERWRITTEN with the merged result, so the next
                              run's "previous" read carries forward saved odds

nhl/trends/ and nhl/teams/ are NOT built here yet -- phase 2. The nav and
game-card links already point at their final URLs (/nhl/trends/,
/nhl/teams/<slug>/) so they'll light up once those pages exist; a
generic team-slug scheme is used consistently: the team's DATA code,
lowercased (e.g. "TOR" -> "tor").
"""
import glob
import html as html_lib
import json
import os
import re
import sys
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import account  # noqa: E402
import books as books_cfg  # noqa: E402
import definitions  # noqa: E402
import guides  # noqa: E402
import hyphens  # noqa: E402
import league_trends  # noqa: E402
import periods  # noqa: E402
import picks  # noqa: E402
import picks_v2  # noqa: E402
import access  # noqa: E402
import rtyb101  # noqa: E402
import parlays
import picks_pages  # noqa: E402
import plain_text  # noqa: E402

import seo  # noqa: E402
import daily  # noqa: E402
import due_factor  # noqa: E402
import streaks  # noqa: E402
import h2h  # noqa: E402
import premium  # noqa: E402
import preview  # noqa: E402
import home  # noqa: E402
import front  # noqa: E402
import conferences  # noqa: E402
import bignums  # noqa: E402
import hub  # noqa: E402
import icons  # noqa: E402
import nav  # noqa: E402
import nhl_sport  # noqa: E402
import sport_build  # noqa: E402
import trend_rules  # noqa: E402
import trends  # noqa: E402
import sports  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

PAGE_BLOCK_RE = re.compile(r'<!--\s*PAGE:(\w+)\s*-->(.*?)<!--\s*/PAGE:\1\s*-->', re.DOTALL)
TEAM_COLOR_RE = re.compile(r"(\w+):\s*'(#[0-9A-Fa-f]{6})'")

PAGE_META = {
    'games': {
        'title': sports.sport_title('nhl', 'games'),
        'h1': sports.h1('nhl', 'games'),
        'desc': ('First-period matchups, odds, and season hit rates for every NHL game day. '
                  'Pick a date above to see that day’s card.'),
    },
    'hitrates': {
        'title': sports.sport_title('nhl', 'stats'),
        'h1': sports.h1('nhl', 'stats'),
        'desc': ('League-wide 1st-period results for the 2026-27 regular season (since Sept. 29): '
                  'home/away, favorites/underdogs, Over 1.5 and BTTS, with units.'),
    },
    'trends': {
        'title': sports.sport_title('nhl', 'trends'),
        'h1': sports.h1('nhl', 'trends'),
        'desc': ('League trends and team trends for today’s games: 1st-period Moneyline, Total 1.5 and BTTS, from the side to bet.'),
    },
    'teamsindex': {
        'title': sports.sport_title('nhl', 'teams'),
        'h1': sports.h1('nhl', 'teams'),
        'desc': ('Every team’s 1st-period record, win % and units this season. '
                  'Pick a market, split by home/away, and tap any team for its full page.'),
    },
}

# 2025-26 NHL division alignment. Hardcoded here since base_data.json does not
# carry division info and this essentially never changes mid-season (phase 2
# spec explicitly allows this fallback).
TEAM_DIVISIONS = {
    'Atlantic': ['BOS', 'BUF', 'DET', 'FLA', 'MTL', 'OTT', 'TB', 'TOR'],
    'Metropolitan': ['CAR', 'CBJ', 'NJ', 'NYI', 'NYR', 'PHI', 'PIT', 'WSH'],
    'Central': ['CHI', 'COL', 'DAL', 'MIN', 'NSH', 'STL', 'UTA', 'WPG'],
    'Pacific': ['ANH', 'CGY', 'EDM', 'LA', 'SJ', 'SEA', 'VAN', 'VGK'],
}


# First day of the 2026-27 regular season. Stats, trends, team pages and
# the Matchups-page calendar only cover games from this date on -- anything
# earlier is preseason.
SEASON_START = periods.SEASON_START

# Short opponent names for team-page game logs (same style the archived
# season file used).
TEAM_CITY = {
    'ANH': 'Anaheim', 'BOS': 'Boston', 'BUF': 'Buffalo', 'CGY': 'Calgary',
    'CAR': 'Carolina', 'CHI': 'Chicago', 'COL': 'Colorado', 'CBJ': 'Columbus',
    'DAL': 'Dallas', 'DET': 'Detroit', 'EDM': 'Edmonton', 'FLA': 'Florida',
    'LA': 'Los Angeles', 'MIN': 'Minnesota', 'MTL': 'Montreal', 'NSH': 'Nashville',
    'NJ': 'New Jersey', 'NYI': 'NY Islanders', 'NYR': 'NY Rangers', 'OTT': 'Ottawa',
    'PHI': 'Philadelphia', 'PIT': 'Pittsburgh', 'SJ': 'San Jose', 'SEA': 'Seattle',
    'STL': 'St. Louis', 'TB': 'Tampa Bay', 'TOR': 'Toronto', 'UTA': 'Utah',
    'VAN': 'Vancouver', 'VGK': 'Vegas', 'WSH': 'Washington', 'WPG': 'Winnipeg',
}


def build_season_stats(merged_games, team_names):
    """summary / streaks / gamelog for every team, from this season's games
    (SEASON_START onward) that have a 1st-period score -- same shapes the
    archived base_data.json used, so the client JS reads them unchanged."""
    def empty_split():
        return {'gp': 0, 'w': 0, 'l': 0, 't': 0, 'o05': 0, 'o15': 0, 'o25': 0, 'btts': 0}

    summary = {code: {'name': name, 'splits': {'Both': empty_split(), 'Home': empty_split(), 'Away': empty_split()}}
               for code, name in team_names.items()}
    gamelog = {code: [] for code in team_names}

    for date_str in sorted(d for d in merged_games if d >= SEASON_START):
        games = sorted(merged_games[date_str], key=lambda g: g.get('startTimeUTC') or '')
        for g in games:
            if g.get('awayP1') is None or g.get('homeP1') is None:
                continue
            total = g['awayP1'] + g['homeP1']
            btts = g['awayP1'] >= 1 and g['homeP1'] >= 1
            for side, code, opp in (('Away', g['away'], g['home']), ('Home', g['home'], g['away'])):
                if code not in summary:
                    continue
                p1t, p1o = (g['awayP1'], g['homeP1']) if side == 'Away' else (g['homeP1'], g['awayP1'])
                ft, fo = (g.get('awayFinal'), g.get('homeFinal')) if side == 'Away' else (g.get('homeFinal'), g.get('awayFinal'))
                for split in (summary[code]['splits']['Both'], summary[code]['splits'][side]):
                    split['gp'] += 1
                    split['w' if p1t > p1o else 'l' if p1t < p1o else 't'] += 1
                    split['o05'] += total > 0
                    split['o15'] += total > 1
                    split['o25'] += total > 2
                    split['btts'] += btts
                odds = g.get('odds') or {}
                ml = odds.get('ml') or {}
                ml3 = odds.get('ml3') or {}
                tot = (odds.get('totals') or {}).get('1.5') or {}
                # Prices for the units math on Stats/team pages: this team's
                # moneyline, the Over 1.5 price and the BTTS Yes price.
                gamelog[code].append({
                    'date': date_str, 'side': side, 'opp': TEAM_CITY.get(opp, opp), 'oppCode': opp,
                    'p1t': p1t, 'p1o': p1o, 'ft': ft, 'fo': fo, 'ot': g.get('ot') or '',
                    'ml': ml.get(code), 'overPrice': tot.get('over'), 'bttsYesPrice': odds.get('btts_yes'),
                    # this team's 3-way price, only when the tie was priced too
                    'ml3': ml3.get(side.lower()) if ml3.get('draw') is not None else None,
                    'btts': btts,
                })

    def streak(log, result_fn):
        if not log:
            return None, 0
        last = result_fn(log[-1])
        n = 0
        for e in reversed(log):
            if result_fn(e) != last:
                break
            n += 1
        return last, n

    streaks = {}
    for code, log in gamelog.items():
        st = {}
        for key, fn in (
            ('wl', lambda e: 'W' if e['p1t'] > e['p1o'] else 'L' if e['p1t'] < e['p1o'] else 'T'),
            ('o05', lambda e: 'O' if e['p1t'] + e['p1o'] > 0 else 'U'),
            ('o15', lambda e: 'O' if e['p1t'] + e['p1o'] > 1 else 'U'),
            ('o25', lambda e: 'O' if e['p1t'] + e['p1o'] > 2 else 'U'),
            ('btts', lambda e: 'Y' if e['btts'] else 'N'),
        ):
            st[key + '_result'], st[key + '_streak'] = streak(log, fn)
        streaks[code] = st

    return summary, streaks, gamelog


def load(path, default):
    full = os.path.join(ROOT, path)
    if not os.path.exists(full):
        return default
    with open(full, encoding='utf-8') as f:
        return json.load(f)


def strip_pages(template, target_page):
    """Keep only the <!-- PAGE:<target_page> --> blocks (unwrapped); drop
    every other page's blocks entirely. Content outside any PAGE block
    (head, nav, footer, shared JS, etc.) is shared and always kept."""
    def repl(m):
        return m.group(2) if m.group(1) == target_page else ''
    return PAGE_BLOCK_RE.sub(repl, template)


def extract_team_true_colors(template):
    """Pull the JS TEAM_TRUE_COLOR map out of template.html so the Python
    build and the client JS never drift out of sync on team brand colors."""
    m = re.search(r'var TEAM_TRUE_COLOR = \{(.*?)\};', template, re.DOTALL)
    if not m:
        return {}
    return dict(TEAM_COLOR_RE.findall(m.group(1)))


def team_slug(code):
    # Team page URL slug scheme (phase 2 must match this exactly):
    # the team's DATA code, lowercased. e.g. "TOR" -> "tor", "NYR" -> "nyr".
    return code.lower()


def build_teams_menu_html(summary, team_colors):
    # Nav dropdown logos: rendered here as static HTML (this menu is built
    # once at build time, not re-rendered client-side), so the correct
    # light/dark variant is picked up -- and kept in sync on a theme
    # toggle -- by the shared updateNavTeamLogos() JS helper in
    # template.html, which matches on the .nav-team-logo[data-code] hook
    # below.
    #
    # IMPORTANT: this <img> deliberately has NO "src" attribute (only
    # data-code). If it had one, the browser starts fetching it the instant
    # the HTML parser creates the tag -- before ANY <script> later in the
    # document gets a chance to run, no matter how early that script calls
    # updateNavTeamLogos(). Since this site is hosted as a GitHub Pages
    # project site under a subpath, a root-relative src baked in here at
    # build time would be wrong (missing that subpath) and there's no way
    # for JS to "fix" it before the wrong request has already fired. Every
    # OTHER part of this site already requires JS anyway (the page is empty
    # without it -- see the "Loading data..." state), so there's no
    # meaningful no-JS case to preserve a static src for; JS sets the real,
    # correctly-prefixed src on first run instead (updateNavTeamLogos(),
    # called unconditionally at script start, not just on theme toggle).
    teams = sorted(summary.items(), key=lambda kv: kv[1]['name'])
    items = []
    for code, info in teams:
        name = html_lib.escape(info['name'])
        items.append(
            '<a class="nav-dropdown-item" href="/nhl/teams/{slug}/">'
            '<span class="team-logo-wrap nav-team-logo-wrap" style="width:20px;height:20px">'
            '<img class="nav-team-logo" data-code="{code}" '
            'width="20" height="20" alt="{name} logo" '
            'onerror="window.rtybLogoFallback(this,\'{code}\',20)"></span>'
            '{name}</a>'.format(
                slug=team_slug(code), name=name, code=code
            )
        )
    items.append('<a class="nav-dropdown-item nav-dropdown-item--all" href="/nhl/teams/">All Teams &rarr;</a>')
    return ''.join(items)


# Which nav section each page belongs to (for the sport selector, which keeps
# you on the same section when you switch sports).
PAGE_SECTION = {'games': 'games', 'hitrates': 'stats', 'trends': 'trends', 'teamsindex': 'teams', 'team': 'teams', 'empty': None}

# NHL keeps its exact existing text; other sports get generic versions.
NHL_META_DESC = 'Run To Your Bets: NHL 1st-period betting stats and trends.'


# Filled by build_sport_data() before any page renders: per sport, what
# sport_build.build() returned ({season, games, graded, today}).
SPORT_DATA = {}


def sport_has_data(key):
    """Sports with games loaded; the rest show "Soon" in the selector."""
    return key == 'nhl' or (SPORT_DATA.get(key) or {}).get('season') is not None


def build_sport_data():
    """Grade, total up and write {slug}/data.json for every non-NHL sport
    (scripts/sport_build.py), before any page is rendered."""
    for sp in sports.SPORTS:
        if sp['key'] != 'nhl':
            SPORT_DATA[sp['key']] = sport_build.build(sp, load_teams(sp))


# Off-season sports rebuild their pages once a day (Chris, Dec 8: the refresh had grown to
# 40+ minutes with College Baseball's 309 teams and every conference page). Their data
# (data.json) is still built every run; their pages (Stats, Matchups, Odds, Trends, Teams,
# team pages, conferences, hub, Due Factor, Streaks, head to head) are rewritten the first
# run of each ET day, on a push of code or template (FULL_BUILD=1, refresh.yml), and on a
# local build. data_feed/offseason_build.json keeps each sport's last full build date.
OFFSEASON_LOG = os.path.join(ROOT, 'data_feed', 'offseason_build.json')
_REBUILD = {}


def pages_due(sp):
    """Whether this run writes the sport's pages: in season, else once a day."""
    if sp['key'] not in _REBUILD:
        today = datetime.now(timezone.utc).astimezone(front.ET).date().isoformat()
        log = load('data_feed/offseason_build.json', {}) or {}
        due = (sports.in_season(sp) or os.environ.get('FULL_BUILD') == '1' or not os.environ.get('GITHUB_ACTIONS')
               or log.get(sp['key']) != today)
        _REBUILD[sp['key']] = due
        if due and not sports.in_season(sp) and os.environ.get('GITHUB_ACTIONS'):
            log[sp['key']] = today
            with open(OFFSEASON_LOG, 'w', encoding='utf-8') as f:
                json.dump(dict(sorted(log.items())), f, indent=1)
    return _REBUILD[sp['key']]


# Filled in main() once NHL's data is merged, before any page renders:
# home.sport_statuses(), so every Sports menu matches the home page.
SPORT_STATUS = {}


def site_nav(sport, section):
    """The shared nav (scripts/nav.py) for a sport page; the Sports menu
    keeps this page's section when switching sport."""
    status = [(sp, (SPORT_STATUS.get(sp['key']) or {}).get('live', False), (SPORT_STATUS.get(sp['key']) or {}).get('short', ''))
              for sp in sports.LAUNCHED]
    return nav.header('/', status, sport=sport, section=section, home_href='/')


# The PH4 logo: stopwatch + RTY with a leaning B, tagline the same width.
# Geometry from the logo sheet; the B position (132.9) and tagline length
# (94.8) were measured in Barlow Condensed 800. Colors are --logo-* tokens.
LOGO_SVG = (
    '<svg class="logo" viewBox="-8 19 176 72" role="img" aria-label="RTYB - Run to Your Bets">'
    '<g class="lg-ring" stroke-width="3" stroke-linecap="round">'
    '<line x1="-6" y1="46" x2="4" y2="46" opacity="0.6"/><line x1="-3" y1="58" x2="4" y2="58" opacity="0.35"/></g>'
    '<rect class="lg-fill" x="25" y="21" width="10" height="6" rx="2"/>'
    '<line class="lg-ring" x1="45.8" y1="36.2" x2="48.9" y2="33.1" stroke-width="3" stroke-linecap="round"/>'
    '<circle class="lg-ring" cx="30" cy="52" r="22" fill="none" stroke-width="3"/>'
    '<path class="lg-fill" d="M30 52 L30 36 A16 16 0 0 1 43.9 44.0 Z" opacity="0.85"/>'
    '<line class="lg-hand" x1="30" y1="52" x2="40.8" y2="43.0" stroke-width="3" stroke-linecap="round"/>'
    '<circle class="lg-dot" cx="30" cy="52" r="3"/>'
    '<text class="lg-rty" x="62" y="68" font-size="50" letter-spacing="1">RTY</text>'
    '<g transform="translate(132.9 68) skewX(-14)"><text class="lg-b" x="0" y="0" font-size="50">B</text></g>'
    '<text class="lg-tag" x="62" y="87" font-size="13" font-weight="700" textLength="94.8" lengthAdjust="spacingAndGlyphs">'
    'RUN TO YOUR <tspan class="lg-bets" font-weight="800">BETS</tspan></text>'
    '</svg>')


def sport_subnav(sport, section):
    """Retired: the sport's row is row 2 of the site nav (nav.sport_row)."""
    return ''


def apply_sport(out, sport, section):
    """Fill the sport-specific placeholders shared by every page."""
    is_nhl = sport['key'] == 'nhl'
    out = out.replace('__META_DESC__', NHL_META_DESC if is_nhl else
                      f'Run To Your Bets: {sport["label"]} {sports.segment_summary(sport)} betting stats and trends.')
    out = out.replace('__SITE_NAV__', site_nav(sport, section or 'games'))
    out = out.replace('__LOGO_SVG__', LOGO_SVG)
    out = out.replace('__THEME_HEAD__', nav.THEME_HEAD)
    if not sports.is_launched(sport['key']):   # hidden or out of season: reachable by URL, kept out of search
        out = out.replace('</title>', '</title>\n<meta name="robots" content="noindex">', 1)
    if '__SIT_JS__' in out:   # NHL Stats page: the shared split table, inlined
        js = ''.join(open(os.path.join(ROOT, 'assets', p), encoding='utf-8').read() for p in ('splits/nhl.js', 'splits/sections.js', 'situational.js'))
        out = out.replace('__SIT_JS__', f'<script>\n{js}</script>')
    out = out.replace('__SPORT_ICON__', icons.sport_icon(sport))
    out = out.replace('__PAGE_ICON__', '')   # arena pages: no sport icon by the heading (team pages fill in their logo first)
    out = out.replace('__SPORT_KEY__', sport['key'])
    out = out.replace('__SPORT_LABEL__', sport['label'])
    out = out.replace('__ACCOUNT_JS__', account.ACCOUNT_JS)
    out = out.replace('__SPORT_SUBNAV__', sport_subnav(sport, section))
    out = out.replace('__GUIDES_BLOCK__', '' if section == 'hub' else guides.sport_block(sport, '__ROOT__/'))   # hubs: under the results
    out = out.replace('__DATA_PATH__', f'/{sport["slug"]}/data.json')
    out = out.replace('__SPORT_SLUGS_JSON__', json.dumps([sp['slug'] for sp in sports.SPORTS]))
    return out


# Pages for the other sports don't need NHL's page code (~60 KB of script)
# or a private copy of the styles (~90 KB) -- with hundreds of college team
# pages that would add ~100 MB to the site. They share one stylesheet
# (assets/site.css, written by the build from template.html's <style>) and
# run this small script for the nav, menus and theme toggle.
SHELL_JS = """<script>
(function() {
  'use strict';
  var SPORT_SLUGS = __SPORT_SLUGS_JSON__;
  var SITE_ROOT = (function() {
    var best = -1;
    SPORT_SLUGS.forEach(function(slug) {
      var i = location.pathname.indexOf('/' + slug + '/');
      if (i >= 0 && (best < 0 || i < best)) best = i;
    });
    return best >= 0 ? location.pathname.slice(0, best) : '';
  })();
  if (SITE_ROOT) {
    document.querySelectorAll('a[href^="/"]:not([href^="//"])').forEach(function(a) {
      a.setAttribute('href', SITE_ROOT + a.getAttribute('href'));
    });
  }
  try {
    var saved = localStorage.getItem('rtyb-theme');
    // guests stay dark: only signed-in people have the switch (Chris, Dec 3)
    if (saved && (localStorage.getItem('rtyb-user') || /[?&]user=/.test(location.search))) document.documentElement.setAttribute('data-theme', saved);
  } catch (e) {}
  document.getElementById('themeToggle').addEventListener('click', function() {
    var cur = document.documentElement.getAttribute('data-theme');
    var isDark = cur ? cur === 'dark' : window.matchMedia('(prefers-color-scheme: dark)').matches;
    var next = isDark ? 'light' : 'dark';
    document.documentElement.setAttribute('data-theme', next);
    try { localStorage.setItem('rtyb-theme', next); } catch (e) {}
  });
""" + seo.TIP_JS + """  // Records and scores never wrap at the hyphen (12-3-8, 2-0): each one the
  // page draws goes in a .nw span, as seo.nowrap does for the static pages.
  (function() {
    var RE = /(^|[^\w.,-])(\d{1,3}(?:,\d{3})*(?:-\d{1,3}(?:,\d{3})*){1,2})(?![\w-])/g;
    function wrap(root) {
      if (!root || root.nodeType === 3 && !(root = root.parentNode)) return;
      var w = document.createTreeWalker(root, NodeFilter.SHOW_TEXT, null), list = [], n;
      while ((n = w.nextNode())) {
        var p = n.parentNode;
        if (!p || /^(SCRIPT|STYLE|TEXTAREA|TITLE)$/.test(p.nodeName) || (p.closest && p.closest('.nw'))) continue;
        RE.lastIndex = 0;
        if (!RE.test(n.nodeValue)) continue;
        var d = getComputedStyle(p).display;
        if (n.nodeValue.trim() !== n.nodeValue.match(RE)[0].trim() && /flex|grid/.test(d)) continue;   // would split into flex items
        list.push(n);
      }
      list.forEach(function(t) {
        var f = document.createDocumentFragment(), s = t.nodeValue, last = 0, m;
        RE.lastIndex = 0;
        while ((m = RE.exec(s))) {
          var at = m.index + m[1].length;
          f.appendChild(document.createTextNode(s.slice(last, at)));
          var sp = document.createElement('span'); sp.className = 'nw'; sp.textContent = m[2];
          f.appendChild(sp); last = at + m[2].length;
        }
        f.appendChild(document.createTextNode(s.slice(last)));
        if (t.parentNode) t.parentNode.replaceChild(f, t);
      });
    }
    var queued = [], raf = 0;
    function flush() { raf = 0; var q = queued; queued = []; q.forEach(wrap); }
    new MutationObserver(function(ms) {
      ms.forEach(function(m) { for (var i = 0; i < m.addedNodes.length; i++) queued.push(m.addedNodes[i]); });
      if (!raf && queued.length) raf = requestAnimationFrame(flush);
    }).observe(document.body, { childList: true, subtree: true });
    wrap(document.body);
  })();
  // the menus are wired by scripts/nav.py
})();
</script>"""

STYLE_RE = re.compile(r'<style>\n(.*?)\n</style>', re.S)
MAIN_SCRIPT_START = "<script>\n(function() {\n  'use strict';"


def site_css(template):
    return STYLE_RE.search(template).group(1)


# split registries built from a shared file (assets/splits/{dep}.js), loaded first
SPLIT_DEPS = {'nba': ['basketball'], 'wnba': ['basketball']}


_JS_VERSION = []


def js_version():
    """A short hash of assets/sport.js: on its script tag, and sport.js adds it
    to every data file it fetches (?v=), so a deploy never pairs the new code
    with a cached data file. It changes only when the code does, so the
    10-minute refresh doesn't rewrite every page."""
    if not _JS_VERSION:
        import hashlib
        with open(os.path.join(ROOT, 'assets', 'sport.js'), 'rb') as f:
            _JS_VERSION.append(hashlib.sha1(f.read()).hexdigest()[:10])
    return _JS_VERSION[0]


def lighten(html, page_dir):
    """Swap the inline styles for the shared stylesheet and NHL's page code
    for SHELL_JS. page_dir is the page's folder relative to the site root."""
    prefix = '../' * len([p for p in page_dir.split('/') if p])
    html = html.replace('<div class="no-games-note" id="rtybLoadNote">Loading data&hellip;</div>', '', 1)
    html = STYLE_RE.sub(lambda m: f'<link rel="stylesheet" href="{prefix}assets/site.css?v={home.css_version()}">', html, count=1)
    shell = SHELL_JS.replace('__SPORT_SLUGS_JSON__', json.dumps([sp['slug'] for sp in sports.SPORTS]))
    if 'id="sportApp"' in html:
        # the sport's Situational Results registry (assets/splits/), if it has one
        key = next((sp['key'] for sp in sports.SPORTS if sp['slug'] == page_dir.split('/')[0]), '')
        if os.path.exists(os.path.join(ROOT, 'assets', 'splits', f'{key}.js')) and not any(f'data-section="{x}"' in html for x in ('odds', 'due', 'streaks')):
            for dep in SPLIT_DEPS.get(key, []) + [key, 'sections']:
                shell += f'\n<script src="{prefix}assets/splits/{dep}.js"></script>'
            shell += f'\n<script src="{prefix}assets/situational.js"></script>'
        shell += f'\n<script src="{prefix}assets/team_trends.js?v={js_version()}"></script>'   # Team Trends (Chris, Nov 30)
        shell += f'\n<script src="{prefix}assets/sport.js?v={js_version()}"></script>'
        html = html.replace('<body ', f'<body data-sport-slug="{page_dir.split("/")[0]}" ', 1)
    html = html.replace('__ROOT__/', prefix)   # team logo paths (icons.team_logo)
    start = html.rindex(MAIN_SCRIPT_START)
    end = html.index('</script>', start) + len('</script>')
    return html[:start] + shell + html[end:]


def render_page(template, page_key, teams_menu_html, meta=None, team_code='', sport=None, empty_html='', sport_body=''):
    sport = sport or sports.BY_KEY['nhl']
    out = strip_pages(template, page_key)
    out = out.replace('__SITE_FOOTER__', nav.footer() if sports.footer_on() else '', 1)   # sports.FOOTER; scripts/nav.py
    if (meta or {}).get('icon') is not None:   # team pages: the team's logo, not the sport icon
        out = out.replace('__PAGE_ICON__', meta['icon'], 1)
    section = PAGE_SECTION.get(page_key) or (meta or {}).get('section')
    if (meta or {}).get('desc') and (section in ('preview', 'guide', 'bestbets') or (meta or {}).get('own_desc')):   # their own description, not the sport's
        out = out.replace('__META_DESC__', re.sub(r'<[^>]+>', '', meta['desc']), 1)
    out = apply_sport(out, sport, section)
    out = out.replace('__EMPTY_HTML__', empty_html)
    out = out.replace('__SPORT_BODY__', sport_body)
    meta = meta or PAGE_META[page_key]
    out = out.replace('__PAGE_TITLE__', meta['title'])
    out = out.replace('__PAGE_H1__', meta['h1'])
    out = out.replace('__PAGE_SUB__', meta.get('sub_html') or (f'<p class="page-sub">{meta["sub"]}</p>' if meta.get('sub') else ''))
    if not meta['desc']:   # team pages: no line under the H1
        out = out.replace('\n    <p>__PAGE_DESC__</p>', '', 1)
    out = out.replace('__PAGE_DESC__', meta['desc'])
    out = out.replace('__TEAMS_MENU_ITEMS__', teams_menu_html)
    out = out.replace('__PAGE_TEAM_CODE__', team_code)
    return out



def redirect_page_html(relative_target, keep_query=False, canonical=None):
    """A tiny redirect stub for a URL that moved -- e.g. the old
    /nhl/hit-rates/ now living at /nhl/1st-period-stats/. `relative_target`
    is relative to the redirect page's own folder (both pages sit one level
    under /nhl/, so a sibling rename is just "../new-slug/"), which keeps
    this correct under GitHub Pages' project-site subpath with no runtime
    detection needed."""
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="refresh" content="0; url={relative_target}">
<link rel="canonical" href="{canonical or relative_target}">
<title>RTYB</title>
<script>location.replace('{relative_target}'{" + location.search + location.hash" if keep_query else ""});</script>
</head>
<body>
<p>This page moved. Redirecting to <a href="{relative_target}">{relative_target}</a>&hellip;</p>
</body>
</html>
"""


EMPTY_COPY = {
    'games': ('No {label} matchups yet', 'odds, results and trends'),
    'stats': ('No {label} stats yet', 'records, hit rates and units'),
    'trends': ('No {label} trends yet', 'streaks and league trends'),
    'teams': ('No {label} teams yet', 'team pages with records and splits'),
    'odds': ('No {label} odds yet', 'odds from every sportsbook, exchange and prediction market'),
}


def empty_state_html(sport, section):
    title, what = EMPTY_COPY[section]
    tags = ''.join(f'<span>{seg["tag"]}</span>' for seg in sport['segments'])
    return (f'<h2>{html_lib.escape(title.format(label=sport["label"]))}</h2>'
            f'<p>{sport["label"]} {sports.segment_summary(sport)} {what} are coming to RTYB soon.</p>'
            f'<div class="empty-tags">{tags}</div>')



# ---------- Teams pages for the non-NHL sports (from data_seed/teams/) ----------
def esc(s):
    return html_lib.escape(s or '', quote=True)


def badge_html(team, size=40, sport_key=None):
    """The team's logo (assets/logos/{sport}/) when cached, else a
    team-color circle with the abbreviation, text color picked for contrast."""
    if sport_key == 'nhl':   # NHL logos: assets/logos/{CODE}_light.svg / _dark.svg
        base = f"__ROOT__/assets/logos/{team['code']}_"
        return icons.logo_html(base + 'light.svg', base + 'dark.svg', size)
    logo = icons.team_logo(sport_key, team['slug'], size, alt='') if sport_key else ''
    if logo:
        return logo
    color = '#' + (team.get('color') or '5B6674')
    r, g, b = (int(color[i:i + 2], 16) for i in (1, 3, 5))
    lum = 0.2126 * r + 0.7152 * g + 0.0722 * b
    text = '#111111' if lum > 150 else '#FFFFFF'
    code = esc(team['code'])
    fs = max(10, int(size * (0.36 if len(team['code']) <= 3 else 0.3)))
    return (f'<span class="team-badge" style="width:{size}px;height:{size}px;background:{color};color:{text};'
            f'font-size:{fs}px" aria-hidden="true">{code}</span>')


def short_group(name):
    """'American League East' -> 'AL East'; leaves others alone."""
    return (name or '').replace('American League', 'AL').replace('National League', 'NL')


def team_url(sport, team):
    # __ROOT__/ (lighten() swaps in the page's ../): a root "/" path 404s on GitHub Pages' project site
    return f"__ROOT__/{sport['slug']}/teams/{team['slug']}/"


def load_teams(sport):
    """The team list for the sport's current season (a moved franchise is
    the new team once its first season's games are in: sports.MOVES)."""
    doc = load(os.path.join('data_seed', 'teams', f"{sport['key']}.json"), None)
    teams = doc['teams'] if doc else []
    if sports.moves(sport['key']):
        season = max(sport_build.load_games(sport['key']), default=None)
        # off-season: the season ahead decides (Chris, Dec 15: the Comets' team page now, the Sun's 2026 as Last season)
        if season and not sports.in_season(sport) and any(m['season'] == season + 1 for m in sports.MOVES[sport['key']]):
            season += 1
        teams = sports.season_teams(sport['key'], teams, season)
    return teams


TEAM_FILTER_JS = """<script>
(function() {
  var search = document.getElementById('sportTeamSearch');
  var conf = document.getElementById('sportTeamConf');
  var count = document.getElementById('sportTeamCount');
  var none = document.getElementById('sportTeamNone');
  function apply() {
    var q = (search.value || '').trim().toLowerCase();
    var c = conf ? conf.value : '';
    var shown = 0;
    document.querySelectorAll('[data-team-item]').forEach(function(el) {
      var ok = (!q || el.getAttribute('data-search').indexOf(q) !== -1) && (!c || el.getAttribute('data-conf') === c);
      el.hidden = !ok;
      if (ok) shown++;
    });
    document.querySelectorAll('[data-team-group]').forEach(function(g) {
      g.hidden = !g.querySelector('[data-team-item]:not([hidden])');
    });
    if (count) count.textContent = shown + (shown === 1 ? ' team' : ' teams');
    if (none) none.hidden = shown !== 0;
  }
  search.addEventListener('input', apply);
  if (conf) conf.addEventListener('change', apply);
})();
</script>"""


# Divisions in the order leagues list them (East before Central before
# West); anything else, alphabetical.
DIVISION_ORDER = ['East', 'North', 'Central', 'South', 'West']


def group_order(key):
    conf, group = key
    word = next((w for w in DIVISION_ORDER if group.endswith(' ' + w)), None)
    return (conf, DIVISION_ORDER.index(word) if word else len(DIVISION_ORDER), group)


def teams_index_html(sport, teams):
    college = sport['key'] in ('ncaaf', 'ncaab', 'ncaabase')
    controls = ('<div class="controls"><div class="control-group">'
                f'<input class="search-box" id="sportTeamSearch" type="search" placeholder="Search team&hellip;" '
                f'aria-label="Search {esc(sport["label"])} teams" style="width:220px">')
    if college:
        confs = sorted({t['conference'] for t in teams if t['conference']})
        opts = ''.join(f'<option value="{esc(c)}">{esc(c)} ({sum(1 for t in teams if t["conference"] == c)})</option>' for c in confs)
        controls += (f'<select class="conf-select" id="sportTeamConf" aria-label="Filter by conference">'
                     f'<option value="">All conferences</option>{opts}</select>')
    controls += f'</div><span class="teams-count" id="sportTeamCount">{len(teams)} teams</span></div>'

    def search_text(t):
        return esc(' '.join(filter(None, [t['name'], t['code'], t.get('short'), t['conference'], t.get('division')])).lower())

    body = ''
    if college:
        letters = {}
        for t in teams:
            letters.setdefault(t['name'][0].upper(), []).append(t)
        for letter in sorted(letters):
            rows = ''.join(
                f'<a class="team-row" href="{team_url(sport, t)}" data-team-item data-search="{search_text(t)}" data-conf="{esc(t["conference"])}">'
                f'{badge_html(t, 34, sport["key"])}<span class="team-row-text"><span class="team-row-name">{esc(t["name"])}</span>'
                f'<span class="team-row-conf">{esc(t["conference"])}</span></span></a>'
                for t in letters[letter])
            body += (f'<div class="letter-group" data-team-group><h2 class="letter-title">{letter}</h2>'
                     f'<div class="team-list">{rows}</div></div>')
    else:
        groups = {}
        for t in teams:
            key = (t['conference'] or '', t.get('division') or t['conference'] or '')
            groups.setdefault(key, []).append(t)
        for (conf, group) in sorted(groups, key=group_order):
            tiles = ''.join(
                f'<a class="team-tile" href="{team_url(sport, t)}" data-team-item data-search="{search_text(t)}" data-conf="{esc(t["conference"])}">'
                f'<span class="team-tile-row">{badge_html(t, 40, sport["key"])}<span class="team-tile-name">{esc(t["name"])}</span></span></a>'
                for t in sorted(groups[(conf, group)], key=lambda x: x['name']))
            body += (f'<div class="division-group" data-team-group><h2 class="division-title">{esc(short_group(group))}</h2>'
                     f'<div class="team-tile-grid">{tiles}</div></div>')
    body += '<div class="teams-empty" id="sportTeamNone" hidden>No teams match that search.</div>'
    return controls + body + TEAM_FILTER_JS


def teams_app_html(sport, teams):
    """The Teams index's #sportApp: the free table (scripts/free_records.py) and a few sentences from it
    under the app; the plain team list until the season has a graded game."""
    import free_records
    import seasons
    doc = load(os.path.relpath(seasons.doc_path(sport), ROOT), None) or {}
    nhl = sport['key'] == 'nhl'
    by = {(t['code'] if nhl else t['slug']): t for t in teams}
    rs = free_records.rows(sport, doc, list(by)) if doc.get('teams') else []
    under = ''
    if free_records.played(rs):
        url = lambda k: team_url(sport, by[k])   # noqa: E731
        body = free_records.table(sport, doc, rs, lambda k: badge_html(by[k], 24, sport['key']), url)
        under = free_records.summary(sport, doc, rs, url, doc.get('seasonLabel') or '')
    else:
        body = teams_index_html(sport, teams)
    return f'<div id="sportApp" data-section="teams"{free_records.attr(sport["key"])}>{body}</div>{under}'


def season_info(sport):
    """(state, the season's data) for the team pages: scripts/seasons.py's
    state and the season the pages show (data.json; NHL: sport.json)."""
    import seasons
    doc = load(seasons.doc_path(sport), None) or {}
    return seasons.of(sport, doc), doc


def team_picker(sport, team, teams):
    """The team dropdown under the H1 (in place of "← All teams"): the
    team's logo + name + ▾; the list opens with "All [SPORT] teams →", then
    every team A-Z (college: the team's conference first, then All teams)."""
    college = sport['key'] in sports.COLLEGE
    def label(t):
        full = (t.get('location') if college else t.get('nickname') or t.get('short')) or t['name']
        return f'<span class="nm-full">{esc(full)}</span><span class="nm-abbr">{esc(t["code"])}</span>'
    def key(t):
        return ((t.get('location') if college else t.get('nickname') or t.get('short')) or t['name']).lower()
    cur = ' aria-current="page"'
    def links(ts):
        return ''.join(f'<a class="tp-pick-item"{cur if t["slug"] == team["slug"] else ""} href="{team_url(sport, t)}">{label(t)}</a>'
                       for t in sorted(ts, key=key))
    body = ''
    if college and team.get('conference'):
        conf = [t for t in teams if t.get('conference') == team['conference']]
        hit = conferences.launched(sport, team['conference'])
        head = (f'<a href="__ROOT__/{sport["slug"]}/conferences/{hit[0]}/">{esc(team["conference"])} &rarr;</a>' if hit
                else esc(team['conference']))   # a conference page: the heading links to it (Chris, Dec 7)
        body += f'<p class="tp-pick-h">{head}</p>{links(conf)}<p class="tp-pick-h">All teams</p>'
    body += links(teams)
    return (f'<details class="tp-pick"><summary>{badge_html(team, 24, sport["key"])}{label(team)}<span class="tp-pick-caret" aria-hidden="true">&#9662;</span></summary>'
            f'<div class="tp-pick-menu"><a class="tp-pick-all" href="__ROOT__/{sport["slug"]}/teams/">All {esc(sport["label"])} teams &rarr;</a>{body}</div></details>')


_TEAM_BODIES = {}


def team_bodies(sport):
    """{team key: html}: every team page's sections for the sport, built at
    once by scripts/team_render.js (Chris's team page rebuild, Nov 28; the
    matchup pages' components). Team key: NHL the code, else the slug."""
    if sport['key'] in _TEAM_BODIES:
        return _TEAM_BODIES[sport['key']]
    import subprocess, tempfile
    from datetime import datetime as _dt, timezone as _tz
    st, doc = season_info(sport)
    teams = list((doc or {}).get('teams') or {})
    label, prev = h2h.prev_season(sport)
    now = _dt.now(_tz.utc)
    inp = {'sport': sport['key'], 'slug': sport['slug'], 'label': sport['label'], 'root': '__ROOT__/',
           'today': now.astimezone(front.ET).date().isoformat(), 'now': int(now.timestamp() * 1000),
           'dataFile': os.path.join(ROOT, sport['slug'], 'sport.json' if sport['key'] == 'nhl' else 'data.json'),
           'prevLabel': label, 'prevGames': prev, 'off': st['layout'] == 'off', 'seasonLabel': str((doc or {}).get('seasonLabel') or ''),
           'teams': teams, 'former': (doc or {}).get('formerSlugs') or {},
           # the season picker (Dec 6): each archive's sections, "team@season"
           'archives': [{'season': a['season'], 'label': a['label'], 'path': os.path.join(ROOT, sport['slug'], a['file'])}
                        for a in (doc or {}).get('archives') or [] if os.path.exists(os.path.join(ROOT, sport['slug'], a['file']))]}
    out = {}
    if teams:
        with tempfile.TemporaryDirectory() as tmp:
            src, dst = os.path.join(tmp, 'in.json'), os.path.join(tmp, 'out.json')
            with open(src, 'w', encoding='utf-8') as f:
                json.dump(inp, f)
            run = subprocess.run(['node', os.path.join(ROOT, 'scripts', 'render_teams.js'), src, dst], capture_output=True, text=True)
            if run.returncode != 0:
                raise RuntimeError(f"render_teams ({sport['key']}): {run.stderr[-2000:]}")
            with open(dst, encoding='utf-8') as f:
                out = json.load(f)
    _TEAM_BODIES[sport['key']] = out
    return out


# the team page sections a past season has (scripts/team_render.js seasonPage)
SEASON_SECTIONS = ('mx-markets', 'mx-log', 'mx-sit', 'mx-lines')


def season_sections(html, cur, opts):
    """Put a season pill row under each SEASON_SECTIONS header and wrap the
    section's body as this season's: <div data-tps-body="this">, then an empty
    <div data-tps-body="past" hidden> the picked season's body goes into."""
    out, pos = [], 0
    while True:
        hits = [(html.find(f'id="{sid}"', pos), sid) for sid in SEASON_SECTIONS]
        hits = [h for h in hits if h[0] >= 0]
        if not hits:
            break
        i, sid = min(hits)
        start = html.rfind('<section', 0, i)
        end = html.find('</section>', i)
        head_end = html.find('</div>', html.find('class="mx-head"', start)) + len('</div>')
        bar = (f'<div class="seg-toggle mx-pills tp-seasons" role="group" aria-label="Season" data-tps="{sid}">'
               + f'<button type="button" class="seg-btn" data-tps-file="" aria-pressed="true">{esc(cur)}</button>'
               + ''.join(f'<button type="button" class="seg-btn" data-tps-file="{n}" aria-pressed="false">{esc(lb)}</button>' for _, lb, n in opts)
               + '</div>')
        out.append(html[pos:head_end] + bar + '<div data-tps-body="this">' + html[head_end:end] + '</div><div data-tps-body="past" hidden></div>')
        pos = end
    out.append(html[pos:])
    return ''.join(out)


def team_detail_html(sport, team, teams=None):
    """The team page body: the team dropdown, then every section built into
    the HTML (team_bodies: scripts/team_render.js). assets/matchup.js only
    drives the pills; no sport.js, nothing fetched."""
    key = team.get('code') if sport['key'] == 'nhl' else team['slug']
    bodies = team_bodies(sport)
    html = bodies.get(key) or ''
    if not html:
        html = f'<div class="section-empty">No {esc(sport["label"])} games tracked yet.</div>'
    st, doc = season_info(sport)
    # Season picker (Chris, Dec 6: three seasons kept): a bar on top; a past
    # season's sections are their own small file next to the page
    # (season-{season}.html), loaded by assets/matchup.js when picked
    team_dir = os.path.join(ROOT, sport['slug'], 'teams', team['slug'])
    opts = []
    folder = f"{sport['slug']}/teams"
    for a in (doc or {}).get('archives') or []:
        frag = bodies.get(f"{key}@{a['season']}")
        name = f"season-{a['season']}.html"
        if frag:
            # Premium lockdown, stage 3 (Dec 11): past seasons are Premium, so their sections go to
            # the private repo only; a Premium member's browser gets them from the Worker
            premium.write_fragment(folder, team['slug'], a['season'], frag.replace('__ROOT__/', '../../../'))
            opts.append((('last' if not opts else f'old{len(opts)}'), a['label'], name))
    for old in glob.glob(os.path.join(team_dir, 'season-*.html')):
        os.remove(old)   # the public copies (before Dec 11)
    # this season's Premium streaks and Team Trends leave the page (stage 3; the matchup pages' way)
    html, items = premium.split_team(html)
    # the bundle's cards go straight into the page by script, so their links and logos need the real path now
    # (Chris, Dec 17: the Panthers' logo broke on a Premium Team Trend; the page's __ROOT__ is filled later)
    premium.write_bundle(folder, team['slug'], {k: v.replace('__ROOT__/', '../../../') for k, v in items.items()})
    if opts:
        # the season pills under each section's header (Chris, Dec 7), not one bar on top:
        # every section picks its own season (assets/matchup.js swaps that section's body)
        cur = str((doc or {}).get('seasonLabel') or 'This season')
        html = season_sections(html, cur, opts)
    state = 'off' if st['layout'] == 'off' else 'early' if st['key'] == 'early' else ''
    attrs = (f' data-team="{esc(key)}" data-season="{state}" data-season-year="{esc(str((doc or {}).get("seasonLabel") or ""))}"'
             f' data-opening="{esc(st.get("opening") or "")}"')
    # the conference chip next to the picker, above Last Game (Chris, Dec 7)
    chip = conferences.team_chip(sport, team, '__ROOT__/')
    top = f'<div class="tp-top">{team_picker(sport, team, teams or [team])}{chip}</div>' if chip else team_picker(sport, team, teams or [team])
    try:   # the season chart, last on the page (Chris, Dec 29: "on the bottom of the team page")
        import power_ratings
        season = power_ratings.team_block(sport['key'], key, '__ROOT__/')
    except Exception as e:   # never stops a team page
        print(f'Power rating chart {team["slug"]}: skipped ({e!r})')
        season = ''
    return (top + f'<div id="tmBody"{attrs}>{html}</div>{season}'
            + f'<script src="__ROOT__/assets/team_trends.js?v={h2h.script_version()}" defer></script>'
            + f'<script src="__ROOT__/assets/matchup.js?v={h2h.script_version()}" defer></script>')


def champion_title(sport, team):
    """Between seasons, the title winner's "2026 World Series Champions"
    (assets/sport.js puts it, with the trophy, in the season card's title bar)."""
    import seasons
    from offseason import TITLE
    st, doc = season_info(sport)
    if st['layout'] != 'off':
        return ''
    ch = seasons.champion(doc)
    if not ch or str(ch['team']).lower() != str(team.get('code') if sport['key'] == 'nhl' else team['slug']).lower():
        return ''
    return f'{ch["date"][:4]} {TITLE[sport["key"]]}'


def sport_team_meta(sport, team, season_label):
    """Team page title and h1 (logo + name); no line under it."""
    heading = f"{team['name']} {sports.head_words(sport) or 'Betting'} Stats & Record"
    return {'title': sports.page_title(heading), 'h1': esc(heading), 'icon': badge_html(team, 44, sport['key']),
            'desc': '', 'section': 'teams'}


SECTION_DESC = {
    'games': '{label} matchups by date with {segs} odds, scores and results.',
    'trends': '{label} League Trends and Matchup Trends for every slate, graded as games finish.',
    'odds': '{label} {segs} odds from every sportsbook, exchange and prediction market we track, with the best price outlined.',
}


# "How to read this page" box under the Odds table and the Matchups cards:
# one template per page type, filled per sport. Static HTML (not drawn by assets/sport.js) so the
# SEO paragraph is in the page source.
# SEO_COPY: {(section, sport key): paragraph}. Empty for now; the SEO prompt
# fills it in. A page without one keeps an empty, marked spot.
SEO_COPY = {}


def row_order_line(sp, section):
    """Which row is which in the two-row markets this sport has."""
    words = ('O/U: the top row is the Over, the bottom row is the Under.' if section == 'odds'
             else 'O/U: top row is the Over, bottom row the Under.')
    if sp['key'] == 'nhl':
        words += ' BTTS: top is Yes, bottom is No.'
    if sp['key'] == 'mlb':
        words += ' YRFI/NRFI: top is YRFI, bottom is NRFI.'
    return words


def how_to_read_html(sp, section):
    if section == 'odds':
        lines = [row_order_line(sp, section),
                 'Open is the first price we saved. The green box is the best price on that side right now.']
    elif section == 'games':
        # the score next to each team: MLB's cards show First 5
        segs = ['f5'] if sp['key'] == 'mlb' else [s['key'] for s in sp['segments']]
        seg_words = ' or '.join(sports.SEGMENT_WORDS[k] for k in segs)
        lines = [row_order_line(sp, section),
                 'Green: the side that won. Yellow: a push. The big number next to each team is the final score.' if sp['key'] in sports.GAME_ONLY else
                 f'Green: the side that won. Yellow: a tie or push. The big number next to each team is the '
                 f'{seg_words} score; the full game is underneath.']
    elif section == 'stats':
        lines = [f"Each row is one side: its record (W-L-T on the moneyline, W-L-P on the {'run line' if sp['key'] in ('mlb', 'ncaabase') else 'spread'} and O/U), its win %, "
                 'then its units at the closing price. Win % leaves ties and pushes out.',
                 'Units: green is a profit, red a loss, yellow within half a unit either way.']
        if (sp['family'] == 'spread' or sp['key'] == 'mlb') and sp['key'] not in sports.GAME_ONLY:
            lines.append('A tied segment is a tie on the moneyline (0 units), counted in its own Tie row.')
        if sp['key'] == 'nhl':
            lines.append('Tie · 3-Way: the 3-way\'s Tie bet, a Yes when the 1st period ends tied.')
    elif section == 'splits':
        lines = ['Each row is a situation: the record, win % (ties and pushes left out) and units of every team-game that fits it.',
                 'Rows under 5 games stay hidden until they have enough. Green and red mark real edges: 60%+ (or 40% and under) '
                 'over 10+ games, or more than 5 units either way.']
    elif section == 'days':
        # Chris, Dec 3: All Games + Teams, no minimum; football every day separately (pm), college 50 at a time
        football = sp['key'] in ('nfl', 'ncaaf')
        fav = 'closing moneyline' if sp['key'] in ('nhl', 'mlb', 'ncaabase') else 'closing spread'
        lines = ['Pick a day of the week. A game\'s day is its start date in Eastern time; '
                 + ('only the days with a game this season are listed.' if football else 'a day with no games this season is greyed out.'),
                 'All Games: the whole league on that day this season, a row per segment and a column per market. Each cell shows both sides: '
                 f'the record, the % (ties and pushes left out) and the units at the closing price. Favorite and underdog come from the {fav}; '
                 'pick\'ems are left out and counted as PK. Home / Away below leaves out neutral-site games.',
                 'Teams: pick a segment. On a computer every market is a column (click one to rank by it); on a phone, pick the market. '
                 'Every team with a decided game on that day is ranked by % (or units), then by decided games, '
                 'so a 5-0 team sits above a 1-0 team. Teams with none sit at the bottom with a dash. Today\'s teams are marked.'
                 + (' College: 50 teams at a time (More shows the next 50), a conference filter and a team search.' if sp['key'] in ('ncaab', 'ncaaf', 'ncaabase') else '')]
    elif section == 'combos':
        # Chris, Dec 5: Pairings | Sides | Totals, results only
        ml = sp['key'] in ('nhl', 'mlb', 'ncaabase')
        chain = {'nhl': 'the 1st period and the game', 'mlb': 'the First 5 and the game', 'ncaab': 'the 1st half and the game'}.get(sp['key'], 'the 1st quarter, the 1st half and the game')
        if sp['key'] in sports.GAME_ONLY:   # College Baseball (Chris, Dec 10): the game's Pairings, Moneyline | Run Line
            lines = ['Pairings: every game lands in one box, the side and the total together: Fav/Over, Fav/Under, Dog/Over or Dog/Under. '
                     'Moneyline: Fav means the moneyline favorite won. Run Line: Fav means the run line favorite covered. The most common box is green. Pushes sit out.',
                     'All Games is the whole league; Teams lists every team (GP first, then Won-Over, Won-Under, Lost-Over and Lost-Under). '
                     'Click a column to sort (phones: Sort by). College: 50 teams at a time (More shows the next 50), a conference filter and a team search.']
        else:
          trio = sp['key'] not in ('nhl', 'mlb', 'ncaab')
          lines = ['Pairings: every game lands in one box, the side and the total together: Fav/Over, Fav/Under, Dog/Over or Dog/Under. '
                   + ('Fav means the moneyline favorite won; a segment that ended tied has its own Tied row. ' if ml else 'Fav means the spread favorite covered. ')
                   + 'The most common box is green. Pushes sit out.',
                   f'Sides and Totals follow {chain}. Wire to Wire: when the early result came in, how often the final matched it (Held) or turned (Flipped).',
                   'Teams: every team, GP first, then each combo as a count and the share of its games. Pairings: Won-Over, Won-Under, Lost-Over, Lost-Under'
                   + ('' if ml else ' (Won = covered the spread)') + '. Sides (Won | Lost) and Totals (Over | Under): each segment, '
                   + ('then the 1st half and the game together (1H Over-Game Over), then the Trifecta: the 1st quarter, the 1st half and the game. '
                      'Boat Race: won all three; Getting Run: lost all three. ' if trio else
                      'then both together (' + ('1P Over-Game Over' if sp['key'] == 'nhl' else 'F5 Over-Game Over' if sp['key'] == 'mlb' else '1H Over-Game Over') + '). ')
                   + 'Click a column to sort (phones: Sort by).',
                   'Leaders: the top 5 teams on each combo (Boat Racers, Getting Run, Fast Lane, Slow Lane' + (' and the 1st half with the game' if trio else '') + '), and the team that does it least.'
                   + (' College: 50 teams at a time (More shows the next 50), a conference filter and a team search.' if sp['key'] in ('ncaab', 'ncaaf', 'ncaabase') else '')]
    elif section == 'edges':
        lines = ['How often: the share of finished games where the row came true.',
                 'Worth it at: the break-even price for that rate. A live price better than it (a bigger plus number, or a '
                 'smaller minus one) has paid over the sample; worse has not. It is the rate turned into odds, not a pick.',
                 'Rows need 10 games to show. Best closers win the rest of the game most '
                 'often, biggest faders lose it most (win % leaves ties out; ties broken by the average margin).']
    else:
        return ''
    seo = SEO_COPY.get((section, sp['key']))
    # starts closed (one row, "How to read this page ▾"); the full text stays in the HTML
    return ('<details class="how-to-read"><summary><h2>How to read this page</h2><i class="htr-caret" aria-hidden="true">&#9662;</i></summary>'
            + ''.join(f'<p>{esc(x)}</p>' for x in lines)
            + f'<!-- SEO paragraph ({section}, {sp["key"]}): scripts/build_site.py SEO_COPY -->'
            + (f'<p class="htr-seo">{esc(seo)}</p>' if seo else '<div class="htr-seo" data-seo-slot></div>')
            + '</details>')


def section_title(sp, section):
    """The browser-tab title for a sport page: its H1 (sports.h1), then
    "Today" on the daily pages: "NHL First Period Odds Today | Run To Your Bets"."""
    return sports.sport_title(sp, section)


def matchups_meta(sp):
    """The Matchups page's title, h1 and description."""
    desc = SECTION_DESC['games'].format(label=sp['label'], segs=sports.segment_summary(sp))
    if sp.get('schedule') == 'week':
        desc = desc.replace('by date', 'by week')
    return {'title': sports.sport_title(sp, 'games'), 'h1': sports.h1(sp, 'games'), 'section': 'games', 'desc': desc}


def write_moved_stubs(sp):
    """A forwarding stub at each moved section's old address (/{slug}/games/
    -> /{slug}/matchups/), keeping ?date= / ?week=."""
    for sec, old in sports.OLD_SECTION_DIRS.items():
        new = sp['sections'][sec]
        if new == old:
            continue
        path = os.path.join(ROOT, sp['slug'], old)
        os.makedirs(path, exist_ok=True)
        with open(os.path.join(path, 'index.html'), 'w', encoding='utf-8') as f:
            f.write(redirect_page_html(f'../{new}/', keep_query=True))


def write_seg_pages(template, sp):
    """The segment Odds pages (scripts/seg_pages.py): the board opened on the segment, its own blocks under it."""
    import seg_pages
    for k in seg_pages.pages(sp):
        meta = seg_pages.meta(sp, k)
        # the segment's blocks under The Big Numbers and Top Moves (Chris, Dec 14)
        html = render_page(template, 'sport', '', meta=meta, sport=sp, sport_body=seg_pages.body(sp, k, sport_app_body(sp, 'odds', seg_pages.blocks(sp, k), seg=k)))
        write_light(html, seg_pages.rel(sp, k))


GUEST_JOIN_ON = {'teams', 'stats', 'splits', 'days', 'combos', 'edges'}
GUEST_JOIN = ('<div class="pf-hint gj-card"><div class="pf-hint-t"><b>Get more with a free account</b>'
              '<span>More of today&rsquo;s picks and trends, 2nd-half numbers, past days&rsquo; odds and matchups, and your teams and books first. '
              'No card needed.</span></div><a class="pf-card-go" rel="nofollow" href="__ROOT__register/">Join free</a></div>')

# guests only (Chris, Dec 27): the odds pages brought the most visits and no sign-ups; a slim box over every sport's odds
# table (and its segment Odds pages) with what an account does there: your books first, the best price among them
ODDS_JOIN = ('<div class="pf-hint gj-card gj-odds"><span class="gj-ic" aria-hidden="true">'
             + ''.join(f'<img src="__ROOT__assets/books/{f}" alt="" width="26" height="26">' for f in ('1.webp', '2.webp', '4.webp'))
             + '</span><div class="pf-hint-t"><b>See your books first</b><span class="gj-l">Pick your sportsbooks and get the best price at the ones you use. '
               'Free, no card.</span><span class="gj-s">Free, no card needed</span></div>'
               '<a class="pf-card-go" rel="nofollow" href="__ROOT__register/?next=/__SLUG__/odds/">Join free</a></div>')


def sport_app_body(sp, section, after='', seg=None):
    """A section page's body: the app assets/sport.js draws into, then the
    How to read box where the page type has one. The Odds page opens with
    The Big Numbers (scripts/bignums.py), under the H1."""
    # the Odds page (Chris, Dec 10): two chips on top, the odds table, then The Big Numbers and
    # Line Check: Top Moves stacked under it
    bn = bignums.odds_top(sp, datetime.now(timezone.utc), '__ROOT__/') if section == 'odds' else ''
    chips = ''
    if section == 'odds':   # Line Moves | Big Numbers | Futures (Chris, Dec 19)
        import futures_pages
        chips = bignums.odds_chips(bool(bn), '__ROOT__' + sp['slug'] + '/line-moves/',
                                   '__ROOT__' + sp['slug'] + '/futures/' if futures_pages.has_page(sp['key']) else '')
    under = (bn + (bignums.ODDS_JS if bn else '') + bignums.top_moves([sp], '__ROOT__/', link=True)) if section == 'odds' else ''
    # guests only (Chris, Dec 20): the pages ChatGPT sends people to (Teams lists and Stats) get one Join free card under the app
    join = GUEST_JOIN if section in GUEST_JOIN_ON else ''
    return (chips + (ODDS_JOIN.replace('__SLUG__', sp['slug']) if section == 'odds' else '') + (trends_tabs_html(sp, 'trends') if section == 'trends' else '') + f'<div id="sportApp" data-section="{section}"><div class="no-games-note">Loading&hellip;</div>'
            f'<noscript>This page needs JavaScript.</noscript></div>' + under + after + join
            + plain_text.page(sp, section, **({'seg': seg} if section == 'odds' else {})) + how_to_read_html(sp, section)   # today's page in plain words (Chris, Jan 1)
            + (front.running_tab() if section == 'trends' else ''))   # the Get the Tab lock's signup box


# The Trends hub: (section, tab name, line under it), the same cards as Stats'
TRENDS_PAGES = [('trends', 'Trends', 'League and Matchup Trends'), ('streaks', 'Streaks', 'What’s hot and what’s not'),
                ('due', 'Due Factor', 'Who’s due for a swing')]


def trends_tabs_html(sp, current):
    """Trends · Streaks · Due Factor: compact tabs under the heading (the
    current page tinted, the others with an arrow), on all three pages."""
    out = []
    for sec, name, line in TRENDS_PAGES:
        cur = sec == current
        out.append(f'<a class="stc" href="__ROOT__{sports.section_path(sp, sec).lstrip("/")}"' + (' aria-current="page"' if cur else '')
                   + f'><span class="stc-name">{name}' + ('' if cur else '<span class="stc-go" aria-hidden="true">&rarr;</span>')
                   + '</span></a>')
    # compact tabs, no line under the name (Chris, Nov 28)
    return '<nav class="stats-cards stc-tabs" aria-label="Trends pages">' + ''.join(out) + '</nav>'


def write_due_pages(template):
    """/{slug}/due-factor/ for every sport (scripts/due_factor.py): static
    HTML, hidden and off-season sports included."""
    now = datetime.now(timezone.utc)
    today = now.astimezone(front.ET).date()
    for sp in sports.SPORTS:
        if not pages_due(sp):   # off-season: once a day
            continue
        html = render_page(template, 'sport', '', meta=due_factor.page_meta(sp), sport=sp,
                           sport_body=trends_tabs_html(sp, 'due') + due_factor.page_body(sp, today, now))
        write_light(html, f"{sp['slug']}/{sp['sections']['due']}")


def write_streaks_pages(template):
    """/{slug}/streaks/ for every sport (scripts/streaks.py): static, drawn
    by assets/sport.js (renderStreaks) from {slug}/streaks.json."""
    today = datetime.now(timezone.utc).astimezone(sport_build.ET).date()
    for sp in sports.SPORTS:
        if not pages_due(sp):   # off-season: once a day
            continue
        meta = streaks.page_meta(sp)
        html = render_page(template, 'sport', '', meta=meta, sport=sp,   # the line under the title, as Trends (Chris, Dec 1)
                           sport_body=streaks.page_body(sp, today, trends_tabs_html(sp, 'streaks')))
        write_light(html, f"{sp['slug']}/{sp['sections']['streaks']}")


def write_h2h_pages(template):
    """/{slug}/matchups/{a}-vs-{b}/ for every pair (scripts/h2h.py): one
    shell per sport, rendered once, hidden and off-season sports included."""
    for sp in sports.SPORTS:
        if not pages_due(sp):   # off-season: once a day
            continue
        folder = sports.section_path(sp, 'games').strip('/')
        meta = {'title': h2h.TOKENS[0], 'h1': h2h.TOKENS[1], 'desc': '', 'section': 'games'}
        shell = lighten(render_page(template, 'sport', '', meta=meta, sport=sp, sport_body=h2h.TOKENS[2]), f'{folder}/pair')
        print(f"Head to head ({sp['key']}): {h2h.write_pages(sp, shell)} pages")


# The Stats pages: (data-section, folder under /{slug}/stats/, tab name, line under it)
STATS_PAGES = [('stats', '', 'Overview', 'The big picture'), ('splits', 'splits', 'Splits', 'Find your spot'),
               ('days', 'day-of-week', 'Day of Week', 'Who’s best each day'),
               ('combos', 'combos', 'Combos', 'Sides and totals together'),
               ('edges', 'edges', 'Edges', 'Live-bet angles')]


def stats_pages(sp):
    """The sport's Stats pages. Day of Week for every sport (Chris, Dec 3): NFL and
    College Football list every day with a game separately (Chris, Dec 3 pm).
    A game-only sport (sports.GAME_ONLY, College Baseball) gets Combos too (Chris, Dec 10):
    the game's Pairings only, Moneyline | Run Line (no chain to follow)."""
    return list(STATS_PAGES)


# Edges is hidden (Nov 20): no tab or link anywhere, noindexed and out of
# the sitemap; the page and its data stay
HIDDEN_STATS = {'edges'}


def stats_links(sp):
    """[(key, name, line, root-relative href)]: the Stats pages plus the Teams index and, in college,
    the Conferences index (Chris, Dec 25), Teams right after Overview."""
    base = sports.section_path(sp, 'stats')
    pages = [(sec, name, line, base + (sub + '/' if sub else '')) for sec, sub, name, line in stats_pages(sp) if sec not in HIDDEN_STATS]
    more = [('teams', 'Teams', 'Standings by team', sports.section_path(sp, 'teams'))]
    if sp['key'] in sports.CONF_SPORTS:
        more.append(('conferences', 'Conferences', 'Standings by group', f"/{sp['slug']}/conferences/"))
    return pages[:1] + more + pages[1:]


def with_stats_bar(page, sp, current):
    """The third nav bar (Chris, Dec 25; desktop only): the Stats pages as text tabs under the sport row,
    gold for the page you're on (purple stays the filters'). Phones and tablets get stats_tabs_html's cards."""
    mark = '<div class="hm" id="hnMenu"'
    if mark not in page:
        return page
    links = ''.join(f'<a class="hr3-link" href="{href}"' + (nav.CUR if key == current else '') + f'>{name}</a>'
                    for key, name, _, href in stats_links(sp))
    bar = f'<div class="hr3"><nav class="hr3-inner" aria-label="{esc(sp["menu_label"])} stats pages">{links}</nav></div>\n'
    return page.replace(mark, bar + mark, 1)


def stats_tabs_html(sp, current):
    """Phones: short pills, three a row, no line or arrow, gold for the current page (Chris, Dec 25).
    Tablets: tab cards, two a row (the current page tinted, the others with an arrow); hidden pages get no tab. Desktop: with_stats_bar."""
    out = []
    for sec, name, line, href in stats_links(sp):
        cur = sec == current
        out.append(f'<a class="stc" href="{href}"' + (' aria-current="page"' if cur else '')
                   + f'><span class="stc-name">{nav._page_name(sec, name)}' + ('' if cur else '<span class="stc-go" aria-hidden="true">&rarr;</span>')
                   + f'</span><span class="stc-sub">{line}</span></a>')
    return f'<nav class="stats-cards stc-pages{" stc-odd" if len(out) % 2 else ""}" aria-label="Stats pages">' + ''.join(out) + '</nav>'


def stats_meta(sp, page, season_label):
    segs = sports.segment_summary(sp)
    if page == 'stats':
        markets = ('moneyline, O/U 1.5, BTTS and Tie · 3-Way' if sp['key'] == 'nhl'
                   else 'moneyline, run line and O/U' if sp['key'] in sports.BASEBALL_WORDS   # baseball's spread is the run line
                   else 'moneyline, spread and O/U' if any(sports.has_ml(s) for s in sp['segments']) else 'spread and O/U')
        # the H1 in the words people search ("NHL 1st Period Stats"); the <title> from content/seo says "First" too (Chris, Dec 21)
        return {'title': sports.sport_title(sp, 'stats'), 'h1': sports.h1(sp, 'stats').replace('First ', '1st '), 'section': 'stats',
                'desc': f"{sp['label']} {segs} results league-wide: {markets} records with units, scoring and the Money Board."}
    if page == 'days':
        return {'title': sports.sport_title(sp, 'days'), 'h1': sports.h1(sp, 'days'), 'section': 'stats',
                'desc': (f"{sp['label']} {segs} records on {'each day they play, Thursday to Monday' if sp['key'] == 'nfl' else 'each day they play, Saturdays and weeknights' if sp['key'] == 'ncaaf' else 'each day of the week'}: "
                         f"the league's favorites, underdogs, Overs and Unders, and every team's win, cover and Over rates, with units.")}
    if page == 'combos' and sp['key'] in sports.GAME_ONLY:
        return {'title': sports.sport_title(sp, 'combos'), 'h1': sports.h1(sp, 'combos'), 'section': 'stats',
                'desc': f"{sp['label']} combos: how the moneyline or the run line and the total landed together, "
                        f"league-wide and for every team, with the most common pairing."}
    if page == 'combos':
        side = 'moneyline' if sp['key'] in ('nhl', 'mlb', 'ncaabase') else 'spread'
        return {'title': sports.sport_title(sp, 'combos'), 'h1': sports.h1(sp, 'combos'), 'section': 'stats',
                'desc': f"{sp['label']} {segs} combos: how the {side} and the total landed together, which early results held "
                        f"to the final, and the teams that won or lost every segment."}
    if page == 'splits':
        return {'title': sports.sport_title(sp, 'splits'), 'h1': sports.h1(sp, 'splits'), 'section': 'stats',
                'desc': f"{sp['label']} {segs} records by situation: home and road, favorite and underdog, rest and schedule."}
    return {'title': sports.sport_title(sp, 'edges'), 'h1': sports.h1(sp, 'edges'), 'section': 'stats',
            'desc': f"What happens after the {segs} in {league_in(sp)}: who holds a lead, who comes back, and which teams "
                    f"close or fade, with the price each spot is worth."}


def league_in(sp):
    """'the NBA', 'MLB', 'college basketball' (after "in")."""
    return {'ncaab': 'college basketball', 'ncaaf': 'college football', 'mlb': 'MLB', 'ncaabase': 'college baseball'}.get(sp['key'], f"the {sp['label']}")


def write_stats_pages(template, sp, teams_menu_html, season_label, has_data):
    """/{slug}/stats/ (Overview), /stats/splits/, /stats/day-of-week/ (daily sports) and /stats/edges/."""
    for sec, sub, _, _ in stats_pages(sp):
        meta = stats_meta(sp, sec, season_label)
        if has_data:
            html = render_page(template, 'sport', teams_menu_html, meta=meta, sport=sp,
                               sport_body=stats_tabs_html(sp, sec) + sport_app_body(sp, sec))
        else:
            html = render_page(template, 'empty', teams_menu_html, meta=meta, sport=sp, empty_html=empty_state_html(sp, 'stats'))
        html = with_stats_bar(html, sp, sec)
        if sec in HIDDEN_STATS and NOINDEX not in html:
            html = html.replace('</title>', '</title>\n' + NOINDEX, 1)
        write_light(html, f"{sp['slug']}/{sp['sections']['stats']}" + (f'/{sub}' if sub else ''))


def write_hub(template, sp, teams_menu_html=''):
    """/{slug}/: the sport's Arena hub, drawn by assets/sport.js from
    data.json (NHL: sport.json), trends.json and hub.json (scripts/hub.py)."""
    weekly = sp.get('schedule') == 'week'
    when = 'This Week' if weekly else 'Today'
    info = sport_build.read_json(os.path.join(ROOT, sp['slug'], 'hub.json'), None) or {}
    # the H1 is the same every day; the day (or week) goes on the line under it
    sub = str(info.get('h1') or when)
    sub = (sub[len(sp['label']):].strip(' ·') if sub.startswith(sp['label']) else sub) or when
    meta = {'title': sports.sport_title(sp, 'hub'), 'h1': esc(sports.h1(sp, 'hub')), 'sub': esc(sub), 'section': 'hub',
            'desc': (f"{sp['label']} {sports.segment_summary(sp)} betting {when.lower()}: the games, our Matchup of the "
                     f"{'Week' if weekly else 'Day'}, the trends and streaks to watch, and the best price at every sportsbook.")}
    st, doc = season_info(sp)
    if st['layout'] == 'off':
        # between seasons: the season just played, and when the next one starts
        import offseason
        year = offseason.season_label(offseason.season_doc(front.Sport(sp))) or str(doc.get('seasonLabel') or '')
        nxt = 'date TBA'
        if st.get('opening'):
            d = datetime.fromisoformat(st['opening']).date()
            nxt = f"{d.strftime('%b')} {d.day}, {d.year}"
        meta['sub'] = esc(f'{year} season in review · next season {nxt}')
        meta['desc'] = esc(f'The {year} {sp["label"]} season: the champions, the best bets and the Run To Your Bets Awards.')
    if sport_has_data(sp['key']):
        # Yesterday's Best, The Slate, Hottest Trends, Yesterday's Results: the
        # home page's sections (scripts/front.py) for this sport, in the HTML;
        # assets/sport.js draws the rest of the hub under them
        S = {sp['key']: front.Sport(sp)}
        # every slot is static HTML (scripts/front.py sections, by the sport's
        # season state); the Betting Guides block sits under the results
        body = (f'<div class="hub-front">{front.sections(S, datetime.now(timezone.utc), root="../", hub=True, learn=guides.hub_block(sp, "../"))}</div>'
                '<div id="sportApp" data-section="hub"></div>')
        import futures_pages   # the futures box, the arena's last block (Chris, Dec 15)
        body += futures_pages.hub_box(sp['key'], '../')
        html = render_page(template, 'sport', teams_menu_html, meta=meta, sport=sp, sport_body=body)
    else:
        html = render_page(template, 'empty', teams_menu_html, meta=meta, sport=sp, empty_html=empty_state_html(sp, 'games'))
    write_light(html, sp['slug'])


NOINDEX = '<meta name="robots" content="noindex">'


def write_sport_extras(template):
    """Every sport's Betting Guide (/{slug}/betting-guide/, scripts/guides.py).
    Its Picks page forwards to its Preview while sports.PICKS_LIVE is False
    (write_previews)."""
    bare = template.replace('__GUIDES_BLOCK__', '')   # the guide lists its own "More guides"
    for sp in sports.SPORTS:
        meta, body, noindex = guides.sport_page(sp)
        html = render_page(bare, 'sport', '', meta=meta, sport=sp, sport_body=body)
        html = html.replace('<div class="page-head">', meta['crumb'] + '<div class="page-head">', 1)   # Betting Guides › NHL
        if noindex and NOINDEX not in html:
            html = html.replace('</title>', '</title>\n' + NOINDEX, 1)
        write_light(html, sports.guide_path(sp).strip('/'))


# old addresses -> where they live now (a stub that forwards, with a canonical)
MOVED = {'daily': 'best-bets/', 'on-tap': 'best-bets/', 'learn': 'betting-guides/'}


# team pages whose code changed: old folder -> new (Montreal: MON -> MTL, 2026-11-18)
MOVED_TEAMS = {'nhl/teams/mon': 'nhl/teams/mtl/'}


def write_moved():
    moved = dict(MOVED_TEAMS)
    for sp in sports.SPORTS:   # a moved franchise's old team page forwards to the new one
        for t in load_teams(sp):
            if t.get('formerly'):
                moved[f"{sp['slug']}/teams/{t['formerly']['slug']}"] = f"{sp['slug']}/teams/{t['slug']}/"
    for old, new in moved.items():
        os.makedirs(os.path.join(ROOT, old), exist_ok=True)
        with open(os.path.join(ROOT, old, 'index.html'), 'w', encoding='utf-8') as f:
            f.write(redirect_page_html('../' + new.rstrip('/').split('/')[-1] + '/', canonical=seo.site_url() + new))
    for old, new in MOVED.items():
        path = os.path.join(ROOT, old)
        for d, dirs, files in os.walk(path, topdown=False):   # old pages under it go too
            for f in files:
                if f == 'index.html' and d != path:
                    os.remove(os.path.join(d, f))
        os.makedirs(path, exist_ok=True)
        with open(os.path.join(path, 'index.html'), 'w', encoding='utf-8') as f:
            f.write(redirect_page_html('../' + new, keep_query=True, canonical=seo.site_url() + new))


def write_stub(old_dir, new_dir):
    """A forward from old_dir to new_dir (both relative to the site root)."""
    up = '../' * len([x for x in old_dir.strip('/').split('/') if x])
    os.makedirs(os.path.join(ROOT, old_dir), exist_ok=True)
    with open(os.path.join(ROOT, old_dir, 'index.html'), 'w', encoding='utf-8') as f:
        f.write(redirect_page_html(up + new_dir, keep_query=True, canonical=seo.site_url() + new_dir))


def retire_previews():
    """Preview is retired (Chris, Dec 13: Best Bets replaces it): every
    Preview page forwards to the Best Bets hub of its sport (or all sports)."""
    n = 0
    tops = [('preview', 'best-bets/')] + [(f"{sp['slug']}/preview", f"{sp['slug']}/best-bets/") for sp in sports.SPORTS]
    for top, target in tops:
        base = os.path.join(ROOT, top)
        dirs = [top + '/']
        if os.path.isdir(base):
            for d, subs, files in os.walk(base):
                rel = os.path.relpath(d, ROOT).replace(os.sep, '/') + '/'
                if rel not in dirs:
                    dirs.append(rel)
        for d in dirs:
            write_stub(d, target)
            n += 1
    for key, day, _ in preview.dated_keys():   # the old On Tap addresses
        write_stub(f'on-tap/{day}/' + ('' if key == daily.ALL else sports.BY_KEY[key]['slug'] + '/'),
                   'best-bets/' if key == daily.ALL else f"{sports.BY_KEY[key]['slug']}/best-bets/")
    for sp in sports.SPORTS:
        write_stub(f"{sp['slug']}/on-tap/", f"{sp['slug']}/best-bets/")
    return n


BB_DIRS = []   # the Best Bets pages this run wrote (scripts/publish_best_bets.py finishes only these)


def write_best_bets(template, now_utc):
    """Best Bets (scripts/best_bets.py): every live article, the hubs, CD's page, forwards for articles
    taken down, and the admin's queue (ops-n2viaz/bestbets.json)."""
    import best_bets
    for aid, note in best_bets.lock_lines(now_utc):   # a scheduled article posts at the line when it goes live
        print('Best Bets lines:', aid, note)
    bare = template.replace('__GUIDES_BLOCK__', '')

    def render_sport(sp, title, desc, body, page_dir):
        meta = {'title': html_lib.escape(title), 'h1': '', 'section': 'bestbets', 'desc': html_lib.escape(desc)}
        out = render_page(bare, 'sport', '', meta=meta, sport=sp, sport_body=body)
        out = re.sub(r'\s*<div class="page-head">.*?</div>\n', '\n', out, count=1, flags=re.S)   # the page has its own H1
        return lighten(out, page_dir)
    status = [(sp, '', True, '') for sp in sports.LAUNCHED]
    n = 0
    for key, d, t, desc, build, img, noindex, kind in best_bets.pages(now_utc):
        if key is None:
            depth = '../' * d.count('/')
            out = home.page(t, desc[:300], build(depth), status, depth=depth, noindex=noindex, current='picks').replace('__LOGO_SVG__', LOGO_SVG)
        else:
            out = render_sport(sports.BY_KEY[key], t, desc[:300], build('__ROOT__/'), d)
        if img:
            out = out.replace('</title>', '</title>' + preview.share_meta(img), 1)
        os.makedirs(os.path.join(ROOT, d), exist_ok=True)
        with open(os.path.join(ROOT, d, 'index.html'), 'w', encoding='utf-8') as f:
            f.write(out)
        BB_DIRS.append(d.strip('/') + '/' if d.strip('/') else '')
        n += 1
    for old, hub in best_bets.taken_down(now_utc):
        write_stub(old, hub)
    best_bets.write_admin(now_utc)
    return {'pages': n}


def write_futures(now_utc):
    """Futures odds (scripts/futures_pages.py, Chris Dec 14): /futures/ and /{sport}/futures/ from data_feed/futures/."""
    import futures_pages
    status = [(sp, '', True, '') for sp in sports.LAUNCHED]
    n = 0
    by_slug = {sp['slug']: sp for sp in sports.SPORTS}
    for d, t, desc, build in futures_pages.pages(now_utc):
        depth = '../' * d.count('/')
        sp = by_slug.get(d.split('/')[0]) if d.count('/') > 1 else None   # a sport's Futures: its own row, Odds lit (Chris, Dec 19)
        out = home.page(t, desc[:300], build(depth), status, depth=depth, current='futures', sport=sp, section='odds').replace('__LOGO_SVG__', LOGO_SVG)
        os.makedirs(os.path.join(ROOT, d), exist_ok=True)
        with open(os.path.join(ROOT, d, 'index.html'), 'w', encoding='utf-8') as f:
            f.write(out)
        n += 1
    return {'pages': n}


def write_power_ratings(now_utc):
    """Power Ratings (scripts/power_ratings.py, Chris Dec 29): /power-ratings/ and /{sport}/power-ratings/."""
    import power_ratings
    power_ratings.write_script()
    status = [(sp, '', True, '') for sp in sports.LAUNCHED]
    n = 0
    for rel, title, desc, build, key in power_ratings.pages(now_utc):
        d = '../' * rel.count('/')
        out = home.page(title, desc, build(d), status, depth=d, current='power-ratings', sport=sports.BY_KEY[key] if key else None,
                        section='ratings').replace('__LOGO_SVG__', LOGO_SVG)
        os.makedirs(os.path.join(ROOT, rel), exist_ok=True)
        with open(os.path.join(ROOT, rel, 'index.html'), 'w', encoding='utf-8') as f:
            f.write(out)
        n += 1
    return {'pages': n}


def write_betting_tools(now_utc):
    """Let It Ride, the Bet Size Simulator and Sudden Death (scripts/ride_tools.py, Chris Dec 28)."""
    import ride_tools
    import sudden_death
    status = [(sp, '', True, '') for sp in sports.LAUNCHED]
    ride_tools.write_data()
    sudden_death.all_built(now_utc)
    n = 0
    for rel, title, desc, build in ride_tools.PAGES:
        d = '../' * rel.count('/')
        body = build(d)
        if not body:   # no tournament to roll right now: the address goes to Futures
            write_stub(rel, 'futures/')
            continue
        out = home.page(title, desc, body, status, depth=d, current='tools:' + rel).replace('__LOGO_SVG__', LOGO_SVG)
        os.makedirs(os.path.join(ROOT, rel), exist_ok=True)
        with open(os.path.join(ROOT, rel, 'index.html'), 'w', encoding='utf-8') as f:
            f.write(out)
        n += 1
    for old, new in ride_tools.OLD.items():
        write_stub(old, new)
    return {'pages': n}


def write_line_moves(now_utc):
    """Line Moves (scripts/line_moves.py, Chris Dec 19): /line-moves/ and /{sport}/line-moves/ from each linecheck.json."""
    import line_moves
    import picks_pages
    status = [(sp, '', True, '') for sp in sports.LAUNCHED]
    try:
        plog = sport_build.read_json(picks_v2.log_path(), {})
        by = picks_pages.todays(plog, now_utc)
        free = picks_pages.free_ids()
    except Exception as e:   # noqa: BLE001  the pages still build, without the picks section's cards
        print(f'Line Moves picks: skipped ({e!r})')
        by, free = {}, set()
    by_slug = {sp['slug']: sp for sp in sports.SPORTS}
    n = 0
    for d, t, desc, build in line_moves.pages(now_utc, by, free):
        depth = '../' * d.count('/')
        sp = by_slug.get(d.split('/')[0]) if d.count('/') > 1 else None   # Line Moves rows like Futures (Chris, Dec 19)
        out = home.page(t, desc[:300], build(depth), status, depth=depth, current='line-moves', sport=sp, section='odds').replace('__LOGO_SVG__', LOGO_SVG)
        os.makedirs(os.path.join(ROOT, d), exist_ok=True)
        with open(os.path.join(ROOT, d, 'index.html'), 'w', encoding='utf-8') as f:
            f.write(out)
        n += 1
    return {'pages': n}


def write_run_it_back(now_utc):
    """Run It Back (scripts/run_it_back.py, Chris Dec 15): /run-it-back/{night}/ for each approved night, /run-it-back/."""
    import run_it_back
    status = [(sp, '', True, '') for sp in sports.LAUNCHED]
    n = 0
    for d, t, desc, build in run_it_back.pages():
        depth = '../' * d.count('/')
        out = home.page(t, desc[:300], build(depth), status, depth=depth).replace('__LOGO_SVG__', LOGO_SVG)
        night = d[len(run_it_back.HUB):].strip('/') or None   # row 2 of the nav (Chris, Dec 16)
        out = out.replace('</header>', '</header>' + run_it_back.row2(depth, night), 1)
        os.makedirs(os.path.join(ROOT, d), exist_ok=True)
        with open(os.path.join(ROOT, d, 'index.html'), 'w', encoding='utf-8') as f:
            f.write(out)
        n += 1
    import staff_page   # /betting-staff/: the Betting Staff's author page (Chris, Dec 17)
    d = staff_page.DIR
    out = home.page(staff_page.TITLE, staff_page.DESC, staff_page.body('../', now_utc), status, depth='../').replace('__LOGO_SVG__', LOGO_SVG)
    os.makedirs(os.path.join(ROOT, d), exist_ok=True)
    with open(os.path.join(ROOT, d, 'index.html'), 'w', encoding='utf-8') as f:
        f.write(out)
    return {'pages': n + 1}


def write_recaps(now_utc):
    """Betting Recaps (scripts/recaps.py, Chris Dec 21): /recaps/, /{sport}/recaps/, /{sport}/recaps/{season}/week-{n}/."""
    import recaps
    status = [(sp, '', True, '') for sp in sports.LAUNCHED]
    by_slug = {s['slug']: s for s in sports.SPORTS}
    n = 0
    photos = {recaps.rel(x): recaps.share_image(x) for x in recaps.docs() if x.get('image')}
    for gone in recaps.stale_dirs(recaps.docs()):   # taken down in admin: the page goes too
        __import__("shutil").rmtree(gone, ignore_errors=True)
    for d, t, desc, build in recaps.pages():
        depth = '../' * d.count('/')
        sp = by_slug.get(d.split('/')[0]) if d != recaps.HUB else None
        out = home.page(t, desc[:300], build(depth), status, depth=depth, sport=sp, section='picks' if sp else None).replace('__LOGO_SVG__', LOGO_SVG)
        if d in photos:   # the link's picture is the recap's own photo (Dec 27: it was the home page's card)
            out = out.replace('</head>', f'<meta name="rtyb:image" content="{photos[d]}"></head>', 1)
        os.makedirs(os.path.join(ROOT, d), exist_ok=True)
        with open(os.path.join(ROOT, d, 'index.html'), 'w', encoding='utf-8') as f:
            f.write(out)
        n += 1
    return {'pages': n}


def write_tv(now_utc):
    """Games on TV (scripts/tv_pages.py, Chris Dec 14): /tv/, /tv/{sport}/, /tv/tomorrow/, /tv/bowl-games/."""
    import tv_pages
    status = [(sp, '', True, '') for sp in sports.LAUNCHED]
    n = 0
    for d, t, desc, build in tv_pages.pages(now_utc):
        depth = '../' * d.count('/')
        out = home.page(t, desc[:300], build(depth), status, depth=depth).replace('__LOGO_SVG__', LOGO_SVG)
        os.makedirs(os.path.join(ROOT, d), exist_ok=True)
        with open(os.path.join(ROOT, d, 'index.html'), 'w', encoding='utf-8') as f:
            f.write(out)
        n += 1
    return {'pages': n}


def write_previews(template, now_utc):
    """Preview's pages (scripts/preview.py), the old On Tap addresses
    forwarding to them, and, while sports.PICKS_LIVE is False, the Picks
    pages forwarding to them too. Retired (Dec 13): forwards to Best Bets."""
    bare = template.replace('__GUIDES_BLOCK__', '')
    if not sports.PREVIEW_LIVE:
        retire_previews()
        write_picks_pages(bare, now_utc)
        return

    def render_sport(sp, title, desc, body, page_dir, noindex):
        meta = {'title': html_lib.escape(title), 'h1': '', 'section': 'preview', 'desc': html_lib.escape(desc)}
        out = render_page(bare, 'sport', '', meta=meta, sport=sp, sport_body=body)
        out = re.sub(r'\s*<div class="page-head">.*?</div>\n', '\n', out, count=1, flags=re.S)   # the article has its own H1
        if noindex and NOINDEX not in out:
            out = out.replace('</title>', '</title>\n' + NOINDEX, 1)
        return lighten(out, page_dir)
    status = [(sp, '', True, '') for sp in sports.LAUNCHED]   # the nav reads only the sports
    preview.write_all(home.page, status, LOGO_SVG, now_utc, render_sport)
    preview.admin_pages(home.page, status, LOGO_SVG, now_utc, render_sport)   # the admin's Preview tab frame
    for key, day, target in preview.dated_keys():   # /on-tap/{date}/ and /on-tap/{date}/{sport}/ were the old pages
        write_stub(f'on-tap/{day}/' + ('' if key == daily.ALL else sports.BY_KEY[key]['slug'] + '/'), target)
        if target != preview.page_dir(key, day):   # a weekly piece's dated page: its week's
            write_stub(preview.page_dir(key, day), target)
    for sp in sports.SPORTS:
        write_stub(f"{sp['slug']}/on-tap/", preview.page_dir(sp['key']))
    write_picks_pages(bare, now_utc)


PICKS_NONE = 'No picks posted at this time.'


def write_picks_pages(bare, now_utc=None):
    """/{sport}/picks/: while sports.PICKS_LIVE is False (Chris, Nov 29: its
    own page, not the Preview) the page head and "No picks posted at this
    time.", out of the sitemap (noindex); live, the day's leans by theme
    (scripts/picks_pages.py, Chris, Dec 1)."""
    now_utc = now_utc or datetime.now(timezone.utc)
    S = leans = None
    plog = {}
    if sports.PICKS_LIVE:
        S = front.load(now_utc)
        plog = sport_build.read_json(picks_v2.log_path(), {})
        leans = picks_pages.todays(plog, now_utc, S)
    for sp in sports.SPORTS:
        h = sports.h1(sp, 'picks')
        meta = {'title': html_lib.escape(sports.page_title(h, daily=True, weekly=sp.get('schedule') == 'week')), 'h1': html_lib.escape(h),
                'section': 'picks', 'desc': html_lib.escape(f"{sports.seo_name(sp)} picks from Run To Your Bets.")}
        body = (f'<div class="pk-none"><p class="fr-empty">{PICKS_NONE}</p></div>' if sports.in_season(sp)
                else f'<div class="st-card off-msg"><p>{html_lib.escape(sports.offseason_line(sp, "Picks"))}</p></div>')   # Chris, Dec 18
        if sports.PICKS_LIVE and S and sp['key'] in S:
            import hot_hand   # Hot right now (Chris, Dec 15): the sport's hottest angle lately
            import bettor_types
            # Hot right now / Top Bettor cards off the Picks pages (Chris, Dec 15: "way too busy"; they move to rails
            # and small banners on Home, the arenas and other pages, rotating, all pointing to Picks)
            body = picks_pages.sport_body(S[sp['key']], leans.get(sp['key']) or [], now_utc=now_utc)
            body += bettor_types.section(plog, [sp['key']], leans.get(sp['key']) or [], '__ROOT__/', '#pk', weekly=sp.get('schedule') == 'week', now_utc=now_utc)
        import best_bets
        body = best_bets.picks_tabs('__ROOT__/', sp['key'], on='picks') + body   # Picks | Best Bets (Chris, Dec 13)
        out = render_page(bare, 'sport', '', meta=meta, sport=sp, sport_body=body)
        if not sports.PICKS_LIVE and 'name="robots"' not in out:
            out = out.replace('</title>', '</title>\n' + NOINDEX, 1)
        write_light(out, sports.picks_path(sp).strip('/') + '/')
        if sp['key'] in parlays.SPORTS:
            # Parlays (Chris, Dec 17), inside the Picks family, every sport (an off-season or empty one says so: every
            # page links them); the Premium cards go to the private bundle
            import best_bets as _bb
            live = sports.PICKS_LIVE and S and sp['key'] in S
            sport = S[sp['key']] if live else parlays.Empty(sp)
            cards = {}
            if live:
                today_bb = [a for a in _bb.load() if a.get('sport') == sp['key'] and _bb.is_live(a, now_utc)]
                cards = parlays.today(sport, leans.get(sp['key']) or [], today_bb, now_utc)
                PL_LEGS.append((sport, parlays.legs_today(sport, leans.get(sp['key']) or [], today_bb, now_utc)))
                if cards:
                    PL_CARDS.append((sport, cards))
            pbody, items = parlays.body(sport, cards, '__ROOT__/', now_utc)
            premium.write_bundle(f"{sp['slug']}/teams", 'parlays', {k: v.replace('__ROOT__/', '../../') for k, v in items.items()})
            pmeta = {'title': html_lib.escape(parlays.title(sport, now_utc)), 'h1': html_lib.escape(f"{sports.seo_name(sp)} Parlay Picks & Predictions {'This Week' if sp.get('schedule') == 'week' else 'Today'}"),
                     'section': 'picks', 'desc': html_lib.escape(parlays.desc(sport)), 'own_desc': True}
            pout = render_page(bare, 'sport', '', meta=pmeta, sport=sp, sport_body=best_bets.picks_tabs('__ROOT__/', sp['key'], on='parlays') + pbody)
            if not live and 'name="robots"' not in pout:
                pout = pout.replace('</title>', '</title>\n' + NOINDEX, 1)   # an off-season sport's empty page stays out of search
            write_light(pout, f"{sp['slug']}/parlays/")
    if sports.PICKS_LIVE:
        picks_pages.save_bodies(ROOT)   # the cards' picks, for assets/access.js
    write_parlay_hub(now_utc)   # always: the footer links it


PL_LEGS, PL_CARDS = [], []   # each sport's parlay legs and cards this build, for /parlays/


def write_story_legs(now_utc):
    """premium/parlays/legs.json (Chris, Dec 18): every leg still to start today, every sport, with the pick's numbers
    (says), for admin's Parlay Story tab (Worker /parlaystory/legs reads it from the private repo)."""
    import front
    keep = ('id', 'sport', 'game', 'seg', 'mkt', 'sel', 'side', 'price', 'start', 'away', 'home', 'label', 'says', 'bb', 'stacked', 'pers')
    legs = []
    for sport, ls in PL_LEGS:
        for l in ls:
            row = {k: l.get(k) for k in keep}
            row['sport'] = row.get('sport') or sport.key
            row['sp_label'] = sports.seo_name(sport.sp)
            legs.append(row)
    legs.sort(key=lambda r: (r.get('start') or '', r['sport'], r['id']))
    d = os.path.join(ROOT, 'premium', 'parlays')
    os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, 'legs.json'), 'w', encoding='utf-8') as f:
        json.dump({'day': front.index_day(now_utc), 'made': now_utc.strftime('%Y-%m-%dT%H:%MZ'), 'legs': legs}, f, ensure_ascii=False, separators=(',', ':'))


def write_parlay_hub(now_utc):
    """/parlays/ (Chris, Dec 17, night): the best multi-sport parlays, the top one in each sport, the calculators and tables."""
    import parlay_hub
    multi = parlays.multi(PL_LEGS, now_utc)
    write_story_legs(now_utc)   # the Parlay Story editor's legs (private: the picks' reasons are Premium)
    body, items = parlay_hub.body('../', multi, PL_CARDS, now_utc)
    premium.write_bundle('hub/teams', 'parlays', items)   # each sport's few (Chris, Dec 18: the hub follows Picks)
    status = [(sp, '', True, '') for sp in sports.LAUNCHED]
    out = home.page(parlay_hub.TITLE, parlay_hub.DESC, body, status, depth='../', current='parlays').replace('__LOGO_SVG__', LOGO_SVG)
    os.makedirs(os.path.join(ROOT, parlay_hub.DIR), exist_ok=True)
    with open(os.path.join(ROOT, parlay_hub.DIR, 'index.html'), 'w', encoding='utf-8') as f:
        f.write(out)
    mbody, mitems = parlay_hub.multi_body('../../', multi, now_utc)   # /parlays/multi-sport/ (Chris, Dec 18)
    premium.write_bundle('multi/teams', 'parlays', mitems)
    mout = home.page(parlay_hub.MULTI_TITLE, parlay_hub.MULTI_DESC, mbody, status, depth='../../', current='parlays-multi').replace('__LOGO_SVG__', LOGO_SVG)
    os.makedirs(os.path.join(ROOT, parlay_hub.MULTI_DIR), exist_ok=True)
    with open(os.path.join(ROOT, parlay_hub.MULTI_DIR, 'index.html'), 'w', encoding='utf-8') as f:
        f.write(mout)
    for rel, (h1, _, sub) in parlay_hub.CALC_PAGES.items():   # the tools' own pages under /parlays/ (Chris, Dec 18)
        d = '../' * rel.count('/')
        cout = home.page(f'{h1} | Run To Your Bets', html_lib.unescape(sub), parlay_hub.calc_page_body(rel, d), status,
                         depth=d, current='tools:' + rel).replace('__LOGO_SVG__', LOGO_SVG)
        os.makedirs(os.path.join(ROOT, rel), exist_ok=True)
        with open(os.path.join(ROOT, rel, 'index.html'), 'w', encoding='utf-8') as f:
            f.write(cout)
    for old, new in parlay_hub.OLD.items():   # the morning's addresses forward to the new ones
        os.makedirs(os.path.join(ROOT, old), exist_ok=True)
        with open(os.path.join(ROOT, old, 'index.html'), 'w', encoding='utf-8') as f:
            f.write(redirect_page_html('../' + new, canonical=seo.site_url() + new))
    PL_LEGS.clear()
    PL_CARDS.clear()


def write_light(template_html_page, page_dir):
    path = os.path.join(ROOT, page_dir)
    os.makedirs(path, exist_ok=True)
    with open(os.path.join(path, 'index.html'), 'w', encoding='utf-8') as f:
        f.write(lighten(template_html_page, page_dir))


def build_other_sports(template):
    """Pages for every non-NHL sport in the registry. Matchups / Stats / Trends
    are rendered in the browser by assets/sport.js from {slug}/data.json
    (written by build_sport_data); a sport with no games loaded yet gets a
    clean empty state instead."""
    os.makedirs(os.path.join(ROOT, 'assets'), exist_ok=True)
    with open(os.path.join(ROOT, 'assets', 'site.css'), 'w', encoding='utf-8') as f:
        f.write(site_css(template))
    access.write_asset()   # Guest / Free / Premium (config/access.json baked in)
    rtyb101.write_asset()   # RTYB 101 (Chris, Dec 10): the how-to pill's words, assets/rtyb101.json
    import prefs   # Set up your Run To Your Bets (Chris, Dec 12): the setup steps' sports, teams and books
    prefs.write_asset()
    # The Admin page reads the registry from here (sport menu, segments).
    with open(os.path.join(ROOT, 'assets', 'sports.json'), 'w', encoding='utf-8') as f:
        json.dump([{k: sp[k] for k in ('key', 'label', 'slug', 'sport_type', 'segments', 'schedule')} for sp in sports.SPORTS], f, indent=1)
    written = []
    for sp in sports.SPORTS:
        if sp['key'] == 'nhl':
            continue
        teams = load_teams(sp)
        if not pages_due(sp):   # off-season: pages once a day (pages_due)
            written.append(f"{sp['slug']} (off-season, pages kept from today's first build)")
            continue
        write_stats_pages(template, sp, '', (SPORT_DATA.get(sp['key']) or {}).get('seasonLabel'), sport_has_data(sp['key']))
        for section in ('games', 'trends', 'odds', 'teams'):
            h1 = sports.h1(sp, section)
            meta = {'title': section_title(sp, section), 'h1': h1,
                    'desc': f'{sp["label"]} {sports.segment_summary(sp)} {EMPTY_COPY[section][1]}.', 'section': section}
            if section == 'teams' and teams:
                meta['desc'] = (f'Every {sp["label"]} team’s {sports.segment_summary(sp)} record, win % and units this season. '
                                'Pick a period, market and side, filter by conference, and tap any team for its full page.')
                body = teams_index_html(sp, teams)
                if sport_has_data(sp['key']):
                    # assets/sport.js swaps the plain list for record cards
                    body = stats_tabs_html(sp, 'teams') + teams_app_html(sp, teams) + GUEST_JOIN + conferences.teams_index_extra(sp, '__ROOT__/')
                html = with_stats_bar(render_page(template, 'sport', '', meta=meta, sport=sp, sport_body=body), sp, 'teams')
            elif section != 'teams' and sport_has_data(sp['key']):
                meta['desc'] = SECTION_DESC[section].format(
                    label=sp['label'], segs=sports.segment_summary(sp),
                    markets='moneyline, spread and totals' if any(sports.has_ml(s) for s in sp['segments']) else 'spread and totals')
                if section == 'games':
                    meta = matchups_meta(sp)
                body = sport_app_body(sp, section)
                if section == 'odds':
                    import seg_pages
                    body = seg_pages.base_body(sp, sport_app_body(sp, section, '<div class="sg-blocks" id="segBlocks"></div>' if seg_pages.pages(sp) else ''))
                html = render_page(template, 'sport', '', meta=meta, sport=sp, sport_body=body)
            else:
                html = render_page(template, 'empty', '', meta=meta, sport=sp, empty_html=empty_state_html(sp, section))
            write_light(html, f"{sp['slug']}/{sp['sections'][section]}")
            if section == 'odds' and sport_has_data(sp['key']):
                write_seg_pages(template, sp)   # /{sport}/odds/first-half/ ... (Chris, Dec 14; scripts/seg_pages.py)
        write_hub(template, sp)
        write_moved_stubs(sp)
        # one page per team
        for t in teams:
            meta = sport_team_meta(sp, t, (SPORT_DATA.get(sp['key']) or {}).get('seasonLabel'))
            write_light(render_page(template, 'sport', '', meta=meta, sport=sp, sport_body=team_detail_html(sp, t, teams)),
                        f"{sp['slug']}/teams/{t['slug']}")
        # conference pages (scripts/conferences.py; College Basketball's Power 5 first, Dec 7)
        if sport_has_data(sp['key']):
            conferences.write_pages(template, sp, render_page, write_light, stats_tabs_html, with_stats_bar)
        info = SPORT_DATA.get(sp['key']) or {}
        written.append(f"{sp['slug']} ({len(teams)} teams, {info.get('graded', 0)} graded games)")
    return ', '.join(written)


def apply_admin_overrides(merged_games, odds_overrides, results_overrides):
    """Admin-published values (from the Admin page's Matchups Tool / Results
    Tool, committed by the Cloudflare Worker to data_admin/odds_overrides.json
    and data_admin/results_overrides.json) always win over whatever the
    automated odds/schedule fetchers found -- that's the point of publishing
    them by hand. Keyed the same way as odds_theoddsapi.json/
    odds_sportsgameodds.json: "date|away|home".

    Results overrides set awayP1/homeP1 directly -- these are 1st-period
    markets, so a published result is meaningful (and gradeable) the moment
    the admin enters it, independent of whether the full game has finished
    in the NHL's own feed yet."""
    for date_str, games in merged_games.items():
        for i, g in enumerate(games):
            key = f'{date_str}|{g["away"]}|{g["home"]}'
            odds_patch = odds_overrides.get(key)
            results_patch = results_overrides.get(key)
            if not odds_patch and not results_patch:
                continue
            g = dict(g)
            if odds_patch:
                odds = dict(g.get('odds') or {})
                odds.update(odds_patch)
                g['odds'] = odds
            if results_patch:
                g['awayP1'] = results_patch.get('awayP1')
                g['homeP1'] = results_patch.get('homeP1')
            games[i] = g


def nhl_oddsapi(key, oddsapi):
    """A game's 1st-period odds from The Odds API backfill
    (sport_build.oddsapi_odds) in the schedule's odds shape, or {}."""
    g = oddsapi.get(key) or {}
    p = (g.get('segments') or {}).get('1p') or {}
    out = {}
    if p.get('ml'):
        out['ml'] = {g['away']: p['ml']['away'], g['home']: p['ml']['home']}
    if p.get('total'):
        out['totals'] = {f"{p['total']['line']:g}": {'over': p['total']['over'], 'under': p['total']['under']}}
    if p.get('ml3'):
        out['ml3'] = p['ml3']
    if p.get('btts'):
        out['btts_yes'], out['btts_no'] = p['btts']['yes'], p['btts']['no']
    return out


def nhl_live_odds(games):
    """The Odds API's live feed (data_feed/oddsapi/nhl.json) in the schedule's
    odds shape: {key: {ml: {AWAY: price, HOME: price}, totals: {line: {over,
    under}}, ml3, btts_yes, btts_no}}. Totals carry every line a book posts
    (the best price at each; the pages read 1.5) while the books are there,
    then the closing line."""
    import fetch_odds_unabated as feed
    out = {}
    for key, g in (games or {}).items():
        p = (g.get('segments') or {}).get('1p') or {}
        o = {}
        if p.get('ml'):
            o['ml'] = {g['away']: p['ml']['away'], g['home']: p['ml']['home']}
        rows = ((g.get('books') or {}).get('1p') or {}).get('total') or {}
        for line in sorted({r['line'] for r in rows.values()}):
            best = feed.best_of('total', {b: r for b, r in rows.items() if r['line'] == line}, ())
            if best:
                o.setdefault('totals', {})[f'{line:g}'] = {'over': best['over'], 'under': best['under']}
        if not o.get('totals') and p.get('total'):
            o['totals'] = {f"{p['total']['line']:g}": {'over': p['total']['over'], 'under': p['total']['under']}}
        if p.get('ml3'):
            o['ml3'] = p['ml3']
        if p.get('btts'):
            o['btts_yes'], o['btts_no'] = p['btts'].get('yes'), p['btts'].get('no')
        if o:
            out[key] = o
    return out


def fill_from_oddsapi(games, key_of, oddsapi):
    """Each game's odds the other sources left empty, field by field, from
    The Odds API backfill (under the admin and Unabated; admin overrides are
    applied after this)."""
    for i, g in enumerate(games):
        extra = nhl_oddsapi(key_of(g), oddsapi)
        odds = dict(g.get('odds') or {})
        add = {k: v for k, v in extra.items() if not odds.get(k)}
        if add:
            odds.update(add)
            games[i] = dict(g, odds=odds)


def main():
    seo.STARTED = __import__('time').time()   # pages older than this weren't rewritten this run
    build_sport_data()
    if sports.COLLEGE_FALLBACKS:   # teams missing from data_seed/college_codes.json keep their ESPN code
        print('college codes not in the curated list: ' + ', '.join(f'{sp}/{slug} ({code})' for sp, slug, code in sports.COLLEGE_FALLBACKS))
    base = load('base_data.json', {'summary': {}, 'streaks': {}, 'gamelog': {}})
    fresh_schedule = load('schedule_fresh.json', {'gameCounts': {}, 'games': {}})
    prev_schedule = load('schedule_data.json', {'gameCounts': {}, 'games': {}})
    # The Odds API's live feed (fetch_odds_theoddsapi.py; it replaced
    # SportsGameOdds for BTTS, whose fetcher is switched off)
    odds_oddsapi = nhl_live_odds((load('data_feed/oddsapi/nhl.json', {}) or {}).get('games'))
    odds_unabated = (load('data_feed/unabated/nhl.json', {}) or {}).get('games') or {}
    odds_overrides = load('data_admin/odds_overrides.json', {})
    results_overrides = load('data_admin/results_overrides.json', {})

    prev_games_by_id = {}
    for date_str, games in prev_schedule.get('games', {}).items():
        for g in games:
            if g.get('id') is not None:
                prev_games_by_id[g['id']] = g

    # The fetch only covers a rolling window of dates (fetch_schedule.py),
    # so start from every previously saved date and let the fresh window
    # overwrite just its own dates. Otherwise finished games drop off the
    # site (and out of every season record) once they age out of the window.
    merged_games = {d: list(gs) for d, gs in prev_schedule.get('games', {}).items()}
    for date_str, games in fresh_schedule.get('games', {}).items():
        merged_list = []
        for g in games:
            key = f'{date_str}|{g["away"]}|{g["home"]}'
            odds = {}

            oa = odds_oddsapi.get(key)
            if oa:
                if oa.get('ml'):
                    odds['ml'] = oa['ml']
                if oa.get('totals'):
                    odds['totals'] = {
                        line: {'over': prices.get('over'), 'under': prices.get('under')}
                        for line, prices in oa['totals'].items()
                    }
                for k in ('btts_yes', 'btts_no'):
                    if oa.get(k) is not None:
                        odds[k] = oa[k]
            # Unabated (fetch_odds_unabated.py): the 1st-period 3-way
            # moneyline, and the 2-way ML / total when The Odds API had none
            un = ((odds_unabated.get(key) or {}).get('segments') or {}).get('1p') or {}
            if un.get('ml3'):
                odds['ml3'] = un['ml3']
            elif oa and oa.get('ml3'):
                odds['ml3'] = oa['ml3']
            if not odds.get('ml') and un.get('ml'):
                odds['ml'] = {g['away']: un['ml']['away'], g['home']: un['ml']['home']}
            if not odds.get('totals') and un.get('total'):
                t = un['total']
                odds['totals'] = {f"{t['line']:g}": {'over': t['over'], 'under': t['under']}}

            # Carry forward previously-saved odds for a now-completed game if
            # this run's odds fetch didn't return anything fresh for it (the
            # normal case once a game has ended -- odds feeds stop covering it).
            if not odds and g.get('id') in prev_games_by_id:
                prev_odds = prev_games_by_id[g['id']].get('odds')
                if prev_odds:
                    odds = prev_odds

            if odds:
                g = dict(g)
                g['odds'] = odds
            # Period scores saved earlier (or by backfill_periods.py) stay
            # when this fetch didn't produce them for the game.
            prev = prev_games_by_id.get(g.get('id'))
            if prev:
                keep = {k: prev[k] for k in ('awayP1', 'homeP1', 'awayGoalie', 'homeGoalie', 'fgMl') + periods.PERIOD_FIELDS
                        if k in prev and k not in g}
                if keep:
                    g = dict(g, **keep)
            merged_list.append(g)
        merged_games[date_str] = merged_list

    # If this run had no fresh schedule at all (e.g. schedule_fresh.json
    # missing, as in a local/manual build), fall back to the previously
    # committed schedule so the site still has data to render.
    merged_game_counts = dict(prev_schedule.get('gameCounts', {}))
    merged_game_counts.update(fresh_schedule.get('gameCounts') or {})

    # Applied unconditionally, after either path above, so admin-published
    # odds/results always take effect -- including on a local/manual build
    # with no fresh schedule fetch.
    odds_backfill = sport_build.oddsapi_odds('nhl', {'1p'})
    for date_str, games in merged_games.items():
        fill_from_oddsapi(games, lambda g, d=date_str: f"{d}|{g['away']}|{g['home']}", odds_backfill)
    apply_admin_overrides(merged_games, odds_overrides, results_overrides)

    merged_schedule = {
        'gameCounts': merged_game_counts,
        'games': merged_games,
    }

    # Persist the merged schedule so the NEXT run's "previous" read has
    # today's closing odds saved on it. Location/shape unchanged -- other
    # scripts depend on this.
    with open(os.path.join(ROOT, 'schedule_data.json'), 'w', encoding='utf-8') as f:
        json.dump(merged_schedule, f, separators=(',', ':'))

    team_names = {code: info['name'] for code, info in base.get('summary', {}).items()}
    summary, streaks, gamelog = build_season_stats(merged_games, team_names)
    full_data = {'summary': summary, 'streaks': streaks, 'gamelog': gamelog}
    # The site only sees this season (schedule_data.json above keeps
    # everything, so saved odds carry forward regardless).
    full_data['schedule'] = {
        'gameCounts': {d: n for d, n in merged_game_counts.items() if d >= SEASON_START},
        'games': {d: gs for d, gs in merged_games.items() if d >= SEASON_START},
    }
    full_data['seasonStart'] = SEASON_START
    full_data['seasonLabel'] = f'{SEASON_START[:4]}-{str(int(SEASON_START[:4]) + 1)[2:]}'
    # Situational Results: arena time zones, and 2025-26 for "Since last season"
    # (nhl/history.json, loaded only when picked)
    full_data['tz'] = (load('data_seed/conferences/nhl_timezones.json', {}) or {}).get('zones')
    archive = load('data_seed/nhl_2025_26_games.json', [])
    fill_from_oddsapi(archive, lambda g: f"{g['date']}|{g['away']}|{g['home']}", odds_backfill)
    if archive:
        with open(os.path.join(ROOT, 'nhl', 'history.json'), 'w', encoding='utf-8') as f:
            json.dump({'season': 2026, 'seasonLabel': '2025-26', 'games': archive}, f, separators=(',', ':'))
        full_data['historyInfo'] = {'season': 2026, 'label': '2025-26'}
    # Stats and Trends use this season only (from SEASON_START). The 2025-26
    # backfill (data_seed/nhl_2025_26_games.json, scripts/backfill_2025_26.py)
    # stays in the repo but isn't published; pass it below to bring it back.
    history_games = []

    # League Trends (scripts/league_trends.py): generated here rather than in
    # the browser so each date's list can be stored -- frozen once that
    # date's first game starts -- in league_trends_log.json.
    full_data['leagueTrends'] = league_trends.build(
        history_games, merged_games, SEASON_START, TEAM_DIVISIONS,
        os.path.join(ROOT, 'league_trends_log.json'))
    full_data['leagueTrendsConfig'] = {'shown': league_trends.CONFIG['shown']}
    full_data['trendRules'] = trend_rules.for_page()   # shared thresholds for the pages
    # Restrict divisions to teams actually present in base_data.json's summary
    # (keeps the Teams page grid in sync if a team code ever changes).
    known_codes = set(base.get('summary', {}).keys())
    full_data['divisions'] = {
        div: [c for c in codes if c in known_codes]
        for div, codes in TEAM_DIVISIONS.items()
    }
    data_json = json.dumps(full_data, separators=(',', ':'))

    template_path = os.path.join(ROOT, 'template.html')
    with open(template_path, encoding='utf-8') as f:
        template = f.read()
    SPORT_STATUS.update(home.sport_statuses(template, full_data))

    team_colors = extract_team_true_colors(template)
    teams_menu_html = build_teams_menu_html(full_data.get('summary', {}), team_colors)

    # /nhl/matchups/: the shared Matchups page (assets/sport.js), from nhl/sport.json
    nhl = sports.BY_KEY['nhl']
    games_html = render_page(template, 'sport', teams_menu_html, meta=matchups_meta(nhl), sport=nhl,
                             sport_body=sport_app_body(nhl, 'games'))

    nhl_dir = os.path.join(ROOT, 'nhl')
    games_dir = os.path.join(ROOT, 'nhl', nhl['sections']['games'])
    hitrates_dir = os.path.join(ROOT, 'nhl', '1st-period-stats')
    hitrates_old_dir = os.path.join(ROOT, 'nhl', 'hit-rates')  # old URL -- kept as a redirect stub, see below
    trends_dir = os.path.join(ROOT, 'nhl', 'trends')
    teams_dir = os.path.join(ROOT, 'nhl', 'teams')
    os.makedirs(nhl_dir, exist_ok=True)
    os.makedirs(games_dir, exist_ok=True)
    os.makedirs(hitrates_dir, exist_ok=True)
    os.makedirs(hitrates_old_dir, exist_ok=True)
    os.makedirs(trends_dir, exist_ok=True)
    os.makedirs(teams_dir, exist_ok=True)

    # The full merged data blob is written ONCE to a single shared static
    # file (rather than inlined into every generated page -- that used to
    # balloon each page to ~550-575KB and the whole site to ~20MB, and the
    # auto-refresh workflow re-commits it every 10 minutes). Every page's
    # client JS fetches this same file at load time instead. It's referenced
    # by every page as "/nhl/data.json" -- like every other internal link in
    # this file, that's root-relative, not a true relative path, since this
    # is a shared file stamped onto pages at different folder depths. It
    # works because template.html's client JS detects the real GitHub Pages
    # project-site subpath at runtime (SITE_ROOT) and prefixes it before
    # fetching -- see the comment at the top of that file's <script> block.
    with open(os.path.join(nhl_dir, 'data.json'), 'w', encoding='utf-8') as f:
        f.write(data_json)

    write_light(games_html, f"nhl/{nhl['sections']['games']}")
    write_moved_stubs(nhl)   # /nhl/games/ -> /nhl/matchups/
    for old in (hitrates_dir, hitrates_old_dir):   # old Stats URLs
        with open(os.path.join(old, 'index.html'), 'w', encoding='utf-8') as f:
            f.write(redirect_page_html('../stats/'))

    # /nhl/odds/: the book-by-book Odds page, rendered by assets/sport.js
    # like the other sports' (nhl/odds.json carries the team names and logos)
    # BTTS isn't on the Unabated feed: The Odds API's books show it (its
    # live feed and history, sport_build.write_odds_page); a game without
    # them shows the price entered in the admin as one price column, under
    # the sportsbook the admin copies it from (data_admin/settings.json;
    # default "Consensus")
    btts_book = str((load('data_admin/settings.json', {}) or {}).get('bttsSourceBook') or 'consensus')
    btts = []
    oa_btts = {k for k, g in ((load('data_feed/oddsapi/nhl.json', {}) or {}).get('games') or {}).items()
               if ((g.get('books') or {}).get('1p') or {}).get('btts') or ((g.get('segments') or {}).get('1p') or {}).get('btts')}
    for date_str, games in merged_games.items():
        for g in games:
            o = g.get('odds') or {}
            if o.get('btts_yes') is None and o.get('btts_no') is None or f"{date_str}|{g['away']}|{g['home']}" in oa_btts:
                continue
            row = {'yes': {'price': o['btts_yes']} if o.get('btts_yes') is not None else None,
                   'no': {'price': o['btts_no']} if o.get('btts_no') is not None else None}
            btts.append({'date': date_str, 'away': g['away'], 'home': g['home'], 'start': g.get('startTimeUTC'),
                         'books': {'1p': {'btts': {btts_book: row}}},
                         'best': {'1p': {'btts': {'yes': o.get('btts_yes'), 'no': o.get('btts_no')}}}})
    nhl_state = {'LIVE': 'live', 'CRIT': 'live', 'FINAL': 'final', 'OFF': 'final'}

    def nhl_odds_score(g):
        # the Odds page's score next to each team: the 1st period and the Game
        # (the final), so the Game pill shows it too (Chris, Nov 30)
        sc = {}
        if g.get('awayP1') is not None and g.get('homeP1') is not None:
            sc['1p'] = [g['awayP1'], g['homeP1']]
        if g.get('awayFinal') is not None and g.get('homeFinal') is not None:
            sc['game'] = [g['awayFinal'], g['homeFinal']]
        return sc or None
    nhl_schedule = {d: [{'away': g['away'], 'home': g['home'], 'start': g.get('startTimeUTC'),
                         'state': nhl_state.get(g.get('state'), 'pre'),
                         'score': nhl_odds_score(g),
                         'detail': g.get('detail') or '',
                         'res': nhl_sport.game(g, d).get('res') if nhl_state.get(g.get('state')) in ('live', 'final') else None}
                        for g in games]
                    for d, games in merged_games.items() if d >= SEASON_START}
    # last season's days too while the NHL is in season (the 2025-26 archive, every game final)
    if sports.in_season(nhl):
        for g in archive:
            if g['date'] < SEASON_START and g.get('awayFinal') is not None:
                nhl_schedule.setdefault(g['date'], []).append({
                    'away': g['away'], 'home': g['home'], 'start': g.get('startTimeUTC'), 'state': 'final',
                    'score': nhl_odds_score(g),
                    'detail': '', 'res': nhl_sport.game(dict(g, state='OFF'), g['date']).get('res')})
    two_word = ('Blue Jackets', 'Maple Leafs', 'Red Wings', 'Golden Knights')
    sport_build.write_odds_page(nhl, nhl_dir, datetime.now(timezone.utc), nhl_schedule, extra=btts, meta={
        'sport': 'nhl', 'label': 'NHL', 'sportType': 'period', 'segments': nhl['segments'],
        'teams': {code: {'name': info['name'], 'code': code,
                         'short': next((w for w in two_word if info['name'].endswith(w)), info['name'].split(' ')[-1]),
                         'mu': sports.team_slug(nhl_sport.nickname(info['name'])),   # the head to head pages' URL names
                         'color': (team_colors.get(code) or '').lstrip('#') or None, 'svg': 1}
                  for code, info in full_data.get('summary', {}).items()}})
    odds_meta = {'title': section_title(nhl, 'odds'), 'h1': sports.h1(nhl, 'odds'), 'section': 'odds',
                 'desc': SECTION_DESC['odds'].format(label='NHL', segs='1st Period')}
    import seg_pages
    write_light(render_page(template, 'sport', teams_menu_html, meta=odds_meta, sport=nhl,
                            sport_body=seg_pages.base_body(nhl, sport_app_body(nhl, 'odds', '<div class="sg-blocks" id="segBlocks"></div>' if seg_pages.pages(nhl) else ''))), 'nhl/odds')
    write_seg_pages(template, nhl)   # /nhl/odds/first-period/ (Chris, Dec 14)

    # /nhl/stats/: the Stats page, drawn by assets/sport.js like every
    # sport's, from NHL's games in the shared shape (scripts/nhl_sport.py)
    nhl_out = nhl_sport.doc(
        merged_games, SEASON_START, full_data['seasonLabel'], full_data.get('summary', {}), full_data['divisions'],
        team_colors, full_data.get('tz'), datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'),
        sport_build.oddsapi_odds('nhl', {'game', '1p'}))   # 1p: its team totals only (nhl_sport.game)
    # the admin's Goalies tab (Chris, Dec 11): tonight's and tomorrow's games, each side's choices
    sport_build.write_json(os.path.join(ROOT, 'data_feed', 'goalie_slate.json'), nhl_sport.goalie_slate(nhl_out))
    try:   # RTYB Edge (Chris, Dec 11): tonight's system spots for the admin's Edge tab, private repo only
        import nhl_edge_today
        nhl_edge_today.build()
    except Exception as e:   # never stops the build
        print(f'RTYB Edge: skipped ({e})')
    # 2025-26 in the shared shape (nhl/history-games.json, history.json is its
    # own shape): the team page's By Starting Goalie rows for last season
    # the archive seasons' full-game lines and team totals too (Dec 6: they showed "-"), from the backfill
    arch_odds = sport_build.oddsapi_odds('nhl', {'game', '1p'})

    def arch_game(g):
        return nhl_sport.game(dict(g, state='FINAL'), g['date'],
                              (arch_odds.get(f"{g['date']}|{g['away']}|{g['home']}") or {}).get('segments'))
    if archive:
        prev = {}
        for g in archive:
            if g.get('awayFinal') is not None and g.get('date'):
                prev.setdefault(g['date'], []).append(arch_game(g))
        sport_build.write_json(os.path.join(nhl_dir, 'history-games.json'), {'season': 2026, 'seasonLabel': '2025-26', 'games': prev})
        nhl_out['history'] = {'season': 2026, 'label': '2025-26', 'file': 'history-games.json'}
        # the season picker (Dec 6): three seasons kept, so 2024-25 too
        nhl_out['archives'] = [{'season': 2026, 'label': '2025-26', 'file': 'history-games.json'}]
        older = load('data_seed/nhl_2024_25_games.json', [])
        if older:
            fill_from_oddsapi(older, lambda g: f"{g['date']}|{g['away']}|{g['home']}", odds_backfill)
            prev2 = {}
            for g in older:
                if g.get('awayFinal') is not None and g.get('date'):
                    prev2.setdefault(g['date'], []).append(arch_game(g))
            sport_build.write_json(os.path.join(nhl_dir, 'history-2025.json'), {'season': 2025, 'seasonLabel': '2024-25', 'games': prev2})
            nhl_out['archives'].append({'season': 2025, 'label': '2024-25', 'file': 'history-2025.json'})
    sport_build.write_json(os.path.join(nhl_dir, 'sport.json'), nhl_out)
    nhl_doc = json.load(open(os.path.join(nhl_dir, 'sport.json'), encoding='utf-8'))
    nhl_trends = trends.page_doc(nhl, nhl_doc, datetime.now(timezone.utc))
    trends.write_doc(nhl, nhl_dir, nhl_trends, sport_build.write_json)   # Premium lockdown: the whole file stays private
    hub.build(nhl, nhl_doc, nhl_trends, nhl_dir)   # /nhl/'s Matchup of the Day (nhl/hub.json)
    h2h.build_data(nhl, nhl_doc, nhl_trends, nhl_dir)   # the head to head pages' angle (nhl/h2h.json)
    trends_meta = {'title': section_title(nhl, 'trends'), 'h1': sports.h1(nhl, 'trends'), 'section': 'trends',
                   'desc': SECTION_DESC['trends'].format(label='NHL', segs='1st Period')}
    write_light(render_page(template, 'sport', teams_menu_html, meta=trends_meta, sport=nhl,
                            sport_body=trends_tabs_html(nhl, 'trends') + '<div id="sportApp" data-section="trends"><div class="no-games-note">Loading&hellip;</div>'
                                       '<noscript>This page needs JavaScript.</noscript></div>' + plain_text.page(nhl, 'trends') + front.running_tab()), 'nhl/trends')
    # /nhl/teams/ and /nhl/teams/<code>/: the shared Teams list and team
    # pages (assets/sport.js), from nhl/sport.json like every sport's
    nhl_teams = sorted(({'slug': team_slug(code), 'code': code, 'name': t['name'], 'short': t['short'], 'color': t.get('color'),
                         'division': f"{t['division']} Division", 'conference': f"{t['conference']}ern Conference"}
                        for code, t in nhl_doc['teams'].items()), key=lambda t: t['name'])
    teams_meta = {'title': section_title(nhl, 'teams'), 'h1': sports.h1(nhl, 'teams'), 'section': 'teams',
                  'desc': 'Every NHL team’s 1st Period record, win % and units this season. Pick a market and side, and tap any team for its full page.'}
    write_light(with_stats_bar(render_page(template, 'sport', teams_menu_html, meta=teams_meta, sport=nhl,
                                           sport_body=stats_tabs_html(nhl, 'teams') + teams_app_html(nhl, nhl_teams)), nhl, 'teams'), 'nhl/teams')
    team_bytes = 0
    for t in nhl_teams:
        team_html = render_page(template, 'sport', teams_menu_html, meta=sport_team_meta(nhl, t, full_data['seasonLabel']),
                                sport=nhl, sport_body=team_detail_html(nhl, t, nhl_teams))
        write_light(team_html, f"nhl/teams/{t['slug']}")
        team_bytes += len(team_html)
    write_stats_pages(template, nhl, teams_menu_html, full_data['seasonLabel'], True)

    write_hub(template, nhl, teams_menu_html)
    other = build_other_sports(template)
    write_due_pages(template)
    write_streaks_pages(template)
    write_h2h_pages(template)
    import seasons   # every sport's season state, logged (and assets/seasons.json for the admin)
    seasons.all_states()
    # Preview's image cards (the home hero and hubs show them), then the
    # home page + Learn, last: they read every sport's data.json.
    now_utc = datetime.now(timezone.utc)
    cards = preview.build_cards(now_utc, LOGO_SVG)
    home_info = home.build(template, full_data, LOGO_SVG)
    # Today's Picks: after every data.json is written (picks.py reads them)
    picks_body, picks_info = picks.build(full_data, TEAM_CITY)
    # Picks engine v2 (scripts/picks_v2.py): posts, closes and grades picks in
    # picks_log_v2.json; the page waits for the backtest (PICKS_LIVE)
    try:
        _, fresh_v2 = picks_v2.update(now_utc)
        print(f'picks v2: {len(fresh_v2)} new picks')
    except Exception as e:   # never stops the refresh
        print(f'picks v2 failed: {e!r}')
    home.write_picks(template, full_data, LOGO_SVG, picks_body)
    write_sport_extras(template)
    write_moved()   # /daily/, /on-tap/ -> /preview/, /learn/ -> /betting-guides/
    definitions.write_meta()   # the admin's Definitions tab and the pages' Live text (assets/definitions*.json)
    # the admin's Books tab: each book's source, 7-day coverage per sport, last seen
    books_cfg.write_status(now_utc.astimezone(sport_build.ET).date().isoformat(), sport_build.all_book_names(),
                           set(sport_build.ODDSAPI_BOOKS.values()), sport_build.unabated_ids())
    write_previews(template, now_utc)
    # Last: share tags, analytics and footer links on every page; sitemap.xml, robots.txt
    # off-season sports' pages kept from today's first build are already finished: leave them as they are
    seo.KEEP = {sp['slug'] for sp in sports.SPORTS if sp['key'] in _REBUILD and not _REBUILD[sp['key']]}
    import linecheck
    print('Line Check:', linecheck.write_all())   # {slug}/linecheck.json: every game's open, now and move (the badge)
    try:   # RTYB Edge beyond the NHL (Chris, Dec 12): College Basketball 1H spots, after Line Check, private repo only
        import edge_more
        print('RTYB Edge (more):', edge_more.build())
    except Exception as e:   # never stops the build
        print(f'RTYB Edge (more): skipped ({e})')
    try:   # 2nd Half Spots (Chris, Dec 19): admin only, private repo (premium/second_half/)
        import second_half
        print('2nd Half Spots:', second_half.build())
    except Exception as e:   # never stops the build
        print(f'2nd Half Spots: skipped ({e})')
    try:   # Line Moves tracker (Chris, Dec 29): admin only, private repo (premium/second_half/linemoves.json)
        import move_tracker
        print('Line Moves tracker:', move_tracker.build())
    except Exception as e:   # never stops the build
        print(f'Line Moves tracker: skipped ({e})')
    try:   # Quarterly Reports (Chris, Jan 2): records due to turn; admin only, private repo (premium/second_half/quarters.json), before the coffee
        import quarters
        print('Quarterly Reports:', quarters.build())
    except Exception as e:   # never stops the build
        print(f'Quarterly Reports: skipped ({e!r})')
    try:   # The Cup of Coffee report (Chris, Dec 31): admin's Dashboard, private repo; after the two it reads
        import coffee
        print('Cup of Coffee:', coffee.build())
    except Exception as e:   # never stops the build
        print(f'Cup of Coffee: skipped ({e!r})')
    try:   # Best Bets (Chris, Dec 13): Bet it or fade it, the articles, hubs and author page, the admin's queue
        print('Best Bets:', write_best_bets(template, now_utc))
    except Exception as e:   # never stops the build
        import traceback
        traceback.print_exc()
        print(f'Best Bets: skipped ({e!r})')
    try:   # Line Moves (Chris, Dec 19): a search play off "lines"
        print('Line Moves pages:', write_line_moves(now_utc))
    except Exception as e:   # never stops the build
        import traceback
        traceback.print_exc()
        print(f'Line Moves pages: skipped ({e!r})')
    try:   # Futures odds (Chris, Dec 14): a search play
        print('Futures pages:', write_futures(now_utc))
    except Exception as e:   # noqa: BLE001
        print(f'Futures pages: skipped ({e!r})')
    try:   # Power Ratings (Chris, Dec 29); before the tools: Make Your Own Line uses its script
        print('Power ratings:', write_power_ratings(now_utc))
    except Exception as e:   # never stops the build
        import traceback
        traceback.print_exc()
        print(f'Power ratings: skipped ({e!r})')
    try:
        print('Betting tools:', write_betting_tools(now_utc))
    except Exception as e:   # never stops the build
        import traceback
        traceback.print_exc()
        print(f'Betting tools: skipped ({e!r})')
    try:   # Games on TV (Chris, Dec 14): a search play
        print('TV pages:', write_tv(now_utc))
    except Exception as e:   # never stops the build
        import traceback
        traceback.print_exc()
        print(f'TV pages: skipped ({e!r})')
    try:   # Run It Back (Chris, Dec 15): last night's games, the approved nights only
        print('Run It Back pages:', write_run_it_back(now_utc))
        print('Betting Recaps pages:', write_recaps(now_utc))
    except Exception as e:   # never stops the build
        import traceback
        traceback.print_exc()
        print(f'Run It Back pages: skipped ({e!r})')
    sitemap_urls = seo.finish()
    print('content/seo: {title} titles, {description} descriptions, {about} About blocks'.format(**seo.COUNTS))
    dashed = hyphens.plain_files()   # plain hyphens in everything written, content/ included
    if dashed:
        print(f'plain hyphens: {dashed} files had an en/em dash or minus sign')

    print(f"wrote index.html (home: {home_info['today']} games today, {home_info['trends']} trends), preview/ ({cards} image cards drawn), picks/ ({picks_info['plays']} plays logged), betting-guides/, nhl/data.json ({len(data_json)} bytes), "
          f"nhl/matchups/index.html ({len(games_html)} bytes), "
          f"nhl/stats/index.html, nhl/sport.json, "
          f"nhl/1st-period-stats/ + nhl/hit-rates/ (redirect stubs), "
          f"nhl/trends/index.html + nhl/trends.json, "
          f"nhl/teams/index.html, "
          f"{len(full_data.get('summary', {}))} nhl/teams/<slug>/index.html pages ({team_bytes} bytes total), "
          f"and schedule_data.json ({sum(len(v) for v in merged_games.values())} games); "
          f"other sports: {other}; sitemap.xml ({sitemap_urls} URLs)")


if __name__ == '__main__':
    main()
