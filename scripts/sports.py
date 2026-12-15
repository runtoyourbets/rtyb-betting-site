"""
Sport registry: the one place every sport RTYB covers is defined.

The build (build_site.py) generates each sport's pages from this list:
/{slug}/matchups, /{slug}/stats, /{slug}/trends, /{slug}/teams and
/{slug}/teams/{team-slug}, plus the sport selector in the top nav. Adding a
sport means adding an entry here, not copying pages.

Field reference
  key            short id used in code and data files ("nfl")
  label          what people see in headers, nav and titles ("NCAAF")
  slug           URL folder ("college-football" -> /college-football/)
  sport_type     "period" (NHL), "spread" (football / basketball), "baseball" (MLB)
  segments       the bet windows tracked, in display order; each has a key,
                 a label, a short tag for chips and cards, and its markets
                 (a segment without 'ML' shows no moneyline / SU anywhere:
                 game cards, stats, teams, trends, picks, home, admin)
  full_run       the Premium segments after the first ones (2nd Half,
                 NHL's 2nd / 3rd Period, Full Game), split out of segments
  season_start   month (1-12) the season starts, for "Soon" / return-month labels
  season_end     month (1-12) the last games are played (playoffs and bowls
                 included); between the two the sport is in season
  sections       URL folder for each section (the same for every sport)
  schedule       "day" (default) or "week": football's Matchups page and Admin
                 go week by week (ESPN's weeks: Week 1.., Wild Card, Bowls)
  launched       set from content/site_settings.json (below): False only
                 when the sport's switch is "off"

Site settings (content/site_settings.json, edited in admin's Site settings
tab): the main menu, the sports' order, menu labels and switches ("on" =
shown all year, off-season sports showing last season; "in_season" = shown
between season_start and season_end; "off" = hidden: its data is still
fetched, graded and built and its pages load by URL, noindexed, but nothing
links to them), each sport's page links, the phone bottom bar, and the
PREVIEW_LIVE / PICKS_LIVE / FOOTER switches. Every menu reads from here.
"""
import json
import os
import re

SETTINGS_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'content', 'site_settings.json')
DEFAULT_SETTINGS = {
    'main_menu': [{'key': k, 'label': k.title()} for k in ('sports', 'matchups', 'odds', 'trends', 'streaks', 'stats', 'picks')],
    'sports': [],
    'sport_pages': [{'key': 'picks', 'label': 'Picks'}, {'key': 'games', 'label': 'Matchups'}, {'key': 'odds', 'label': 'Odds'},
                    {'key': 'trends', 'label': 'Trends'}, {'key': 'streaks', 'label': 'Streaks'}, {'key': 'stats', 'label': 'Stats'},
                    {'key': 'teams', 'label': 'Teams'}],
    # the phone's bottom bar: up to six tabs, each switched on or off in admin (Chris, Nov 29)
    'bottom_bar': [{'key': k, 'label': k.title(), 'on': True} for k in ('matchups', 'odds', 'trends', 'streaks', 'stats', 'picks')],
    'switches': {'PREVIEW_LIVE': True, 'PICKS_LIVE': False, 'FOOTER': 'home-only', 'ADS_ON': False},
    # Preview drafting (admin Site settings): the earliest time the refresh
    # job drafts (ET), the weekly sports' draft day, and each sport's mode
    # (missing: NFL and College Football weekly, the rest daily)
    'drafts': {'DRAFT_TIME_ET': '08:00', 'WEEKLY_DRAFT_DAY': 'Tuesday', 'PREVIEW_MODE': {}},
    # the hubs' off-season dates the schedule doesn't have (admin Site
    # settings), per sport: OPENING_DAY (YYYY-MM-DD, or '') and up to two
    # MILESTONES [{label, date}] (scripts/seasons.py)
    'seasons': {},
}


def load_settings(path=SETTINGS_PATH):
    """content/site_settings.json over the defaults (a missing or broken
    file falls back to them, key by key)."""
    out = json.loads(json.dumps(DEFAULT_SETTINGS))
    try:
        with open(path, encoding='utf-8') as f:
            got = json.load(f)
    except (OSError, ValueError):
        got = {}
    for k, v in (got or {}).items():
        if k == 'switches' and isinstance(v, dict):
            v = dict(v)
            if 'ON_TAP_LIVE' in v:   # the old name (On Tap became Preview, 2026-11-18)
                v.setdefault('PREVIEW_LIVE', v['ON_TAP_LIVE'])
                del v['ON_TAP_LIVE']
            out['switches'].update(v)
        elif k == 'drafts' and isinstance(v, dict):
            out['drafts'].update({x: y for x, y in v.items() if x in out['drafts']})
        elif k == 'seasons' and isinstance(v, dict):
            out['seasons'] = v
        elif k in out and isinstance(v, list) and v:
            out[k] = v
    return out


SETTINGS = load_settings()
SWITCHES = SETTINGS['switches']
# the every-sport pages behind the main menu: key -> folder
# Picks links open the Picks pages either way (Chris, Nov 29: Preview's
# articles aren't Picks); while PICKS_LIVE is False they say no picks are posted
PICKS_LIVE = bool(SWITCHES.get('PICKS_LIVE'))
INDEX_FOLDERS = {'matchups': 'matchups/', 'odds': 'odds/', 'trends': 'trends/', 'streaks': 'streaks/', 'stats': 'stats/',
                 'picks': 'picks/', 'preview': 'preview/'}
MAIN_MENU = [(m['key'], m.get('label') or m['key'].title()) for m in SETTINGS['main_menu']
             if m.get('key') == 'sports' or m.get('key') in INDEX_FOLDERS]
BOTTOM_BAR = [(m['key'], m.get('label') or m['key'].title()) for m in SETTINGS['bottom_bar']
              if m.get('key') in INDEX_FOLDERS and m.get('on', True) is not False][:6]

SPREAD_MARKETS = ['ATS', 'ML', 'Total']
NO_ML_MARKETS = ['ATS', 'Total']
# The Full Run (Premium): everything after the first segment. Marked
# full_run: True here, then moved to sport['full_run'] (below), so
# sport['segments'] stays the first segments every page, guide and trend
# is built from. NHL's 2nd and 3rd periods are results only (no lines).
SECOND_HALF = {'key': '2h', 'label': '2nd Half', 'tag': '2H', 'markets': SPREAD_MARKETS, 'full_run': True}
FULL_GAME = {'key': 'game', 'label': 'Full Game', 'tag': 'GAME', 'markets': SPREAD_MARKETS, 'full_run': True}

# The bottom block (newsletter signup, 21+ line, about and commission lines,
# Privacy · Terms · email) on every page's footer. 'home-only' keeps it on
# the home page alone (until launch); 'everywhere' brings it back on every page.
FOOTER = SWITCHES.get('FOOTER') or 'home-only'


def footer_on(is_home=False):
    return FOOTER == 'everywhere' or is_home


# Picks (/picks/ and /{sport}/picks/). Picks links show in every menu (gold)
# either way. False: they open the Preview pages (/preview/, /{sport}/preview/)
# and the Picks pages forward there, out of the sitemap; True swaps in the
# real Picks pages. (PICKS_LIVE is read above, with INDEX_FOLDERS.)

# Preview (/preview/, /{sport}/preview/; was On Tap). True: drafted from
# 8 AM ET, shown as soon as it's published (the home hero, each hub's
# Preview section). False: no drafts (no API calls) and Yesterday's Best is
# the hero.
PREVIEW_LIVE = bool(SWITCHES.get('PREVIEW_LIVE', True))
# the Preview as the home page's and hubs' hero: off for now (Chris, Nov 29);
# Yesterday's Best (on its window) is the hero
PREVIEW_HERO = False

# Live games (Chris, Nov 29): False hides every LIVE status, clock and
# in-progress score; a started game shows its start time and each segment's
# score once that segment is final. True brings the live display back
# (assets/sport.js and scripts/matchup_render.js have the same switch).
SHOW_LIVE = False

# Ad slots (admin Site settings): False (the default) renders nothing; True
# writes the empty, invisible slots into the Preview pages (preview.ad_slot)
ADS_ON = bool(SWITCHES.get('ADS_ON', False))

# Drafting (content/site_settings.json "drafts"): the refresh job drafts at
# or after DRAFT_TIME_ET; weekly sports on WEEKLY_DRAFT_DAY.
DRAFTS = SETTINGS['drafts']
SEASON_DATES = SETTINGS['seasons']
DAYS = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']


def draft_time():
    """(hour, minute) of DRAFT_TIME_ET; a bad value falls back to 8:00."""
    m = re.fullmatch(r'([01]?\d|2[0-3]):([0-5]\d)', str(DRAFTS.get('DRAFT_TIME_ET') or ''))
    return (int(m.group(1)), int(m.group(2))) if m else (8, 0)


def weekly_draft_day():
    """WEEKLY_DRAFT_DAY as a weekday number (Monday 0); default Tuesday."""
    d = str(DRAFTS.get('WEEKLY_DRAFT_DAY') or '').title()
    return DAYS.index(d) if d in DAYS else 1


def preview_mode(key):
    """'weekly' or 'daily'. Weekly needs the schedule's weeks (ESPN), so
    only NFL and College Football can be weekly (their default)."""
    sp = BY_KEY.get(key) or {}
    if sp.get('schedule') != 'week':
        return 'daily'
    return 'daily' if (DRAFTS.get('PREVIEW_MODE') or {}).get(key) == 'daily' else 'weekly'


def preview_weekly(key):
    return preview_mode(key) == 'weekly'


# in nav order (menus, pills): NHL, NBA, NCAAB, NFL, NCAAF, then WNBA and MLB
SPORTS = [
    {
        'key': 'nhl', 'label': 'NHL', 'slug': 'nhl', 'sport_type': 'period',
        'launched': True,
        'segments': [
            {'key': '1p', 'label': '1st Period', 'tag': '1P', 'markets': ['ML', 'O/U 1.5', 'BTTS']},
            dict(FULL_GAME, markets=['ML', 'Puck Line', 'Total']),
            {'key': '2p', 'label': '2nd Period', 'tag': '2P', 'markets': [], 'full_run': True},
            {'key': '3p', 'label': '3rd Period', 'tag': '3P', 'markets': [], 'full_run': True},
        ],
        'season_start': 10, 'season_end': 6,
        'sections': {'games': 'matchups', 'stats': 'stats', 'trends': 'trends', 'odds': 'odds', 'teams': 'teams'},
    },
    {
        'key': 'nba', 'label': 'NBA', 'slug': 'nba', 'sport_type': 'spread',
        'launched': True,
        'segments': [
            {'key': '1q', 'label': '1st Quarter', 'tag': '1Q', 'markets': SPREAD_MARKETS},
            {'key': '1h', 'label': '1st Half', 'tag': '1H', 'markets': SPREAD_MARKETS},
            FULL_GAME, SECOND_HALF,
        ],
        'season_start': 10, 'season_end': 6,
    },
    {
        'key': 'ncaab', 'label': 'NCAAB', 'slug': 'college-basketball', 'sport_type': 'spread',
        'launched': True,
        'segments': [
            {'key': '1h', 'label': '1st Half', 'tag': '1H', 'markets': SPREAD_MARKETS},
            FULL_GAME, SECOND_HALF,
        ],
        'season_start': 11, 'season_end': 4,
    },
    {
        'key': 'nfl', 'label': 'NFL', 'slug': 'nfl', 'sport_type': 'spread', 'schedule': 'week',
        'launched': True,
        'segments': [
            {'key': '1q', 'label': '1st Quarter', 'tag': '1Q', 'markets': SPREAD_MARKETS},
            {'key': '1h', 'label': '1st Half', 'tag': '1H', 'markets': SPREAD_MARKETS},
            FULL_GAME, SECOND_HALF,
        ],
        'season_start': 9, 'season_end': 2,
    },
    {
        'key': 'ncaaf', 'label': 'NCAAF', 'slug': 'college-football', 'sport_type': 'spread', 'schedule': 'week',
        'launched': True,
        'segments': [
            {'key': '1q', 'label': '1st Quarter', 'tag': '1Q', 'markets': SPREAD_MARKETS},
            {'key': '1h', 'label': '1st Half', 'tag': '1H', 'markets': SPREAD_MARKETS},
            FULL_GAME, SECOND_HALF,
        ],
        'season_start': 8, 'season_end': 1,
    },
    {
        'key': 'wnba', 'label': 'WNBA', 'slug': 'wnba', 'sport_type': 'spread',
        'launched': True,
        'segments': [
            {'key': '1q', 'label': '1st Quarter', 'tag': '1Q', 'markets': SPREAD_MARKETS},
            {'key': '1h', 'label': '1st Half', 'tag': '1H', 'markets': SPREAD_MARKETS},
            FULL_GAME, SECOND_HALF,
        ],
        'season_start': 5, 'season_end': 10,
    },
    {
        'key': 'mlb', 'label': 'MLB', 'slug': 'mlb', 'sport_type': 'baseball',
        'launched': True,
        'segments': [
            {'key': '1i', 'label': '1st Inning', 'tag': 'NRFI', 'markets': ['NRFI/YRFI']},
            {'key': 'f5', 'label': 'First Five Innings', 'tag': 'F5', 'markets': SPREAD_MARKETS},
            dict(FULL_GAME, markets=['ML', 'Run Line', 'Total']),
        ],
        'season_start': 3, 'season_end': 10,
    },
    {
        # College Baseball (Dec 6, 2026): the Power 4 (SEC, ACC, Big 12, Big Ten) plus the Sun
        # Belt, American and Big West (CONFERENCES['ncaabase']). Books post full-game lines only
        # (no NRFI / YRFI, no First 5: data_feed/oddsapi/baseball_books.json), so (Chris, Dec 7)
        # its one segment is the full game: Moneyline, Run Line (whatever number the books post:
        # -1.5, -2.5, -3.5...) and Total, in the spread family's pages (FAMILY), graded on the final
        # score (grading.grade_game). Baseball words stay: Run Line, runs, pitch.
        'key': 'ncaabase', 'label': 'College Baseball', 'slug': 'college-baseball', 'sport_type': 'spread',
        'launched': True,
        'segments': [
            {'key': 'game', 'label': 'Full Game', 'tag': 'GAME', 'markets': ['ML', 'Total', 'Run Line']},
        ],
        'season_start': 2, 'season_end': 6,
    },
]
# the conferences a college sport covers when it doesn't take all of Division I
CONFERENCES = {
    'ncaabase': ['Southeastern Conference', 'Atlantic Coast Conference', 'Big 12 Conference', 'Big Ten Conference',
                 'Sun Belt Conference', 'American Conference', 'Big West Conference'],
}

# 'odds' is the book-by-book comparison page (Unabated feed). The 'games'
# section is the Matchups page (/{slug}/matchups/; /{slug}/games/ forwards).
DEFAULT_SECTIONS = {'games': 'matchups', 'stats': 'stats', 'trends': 'trends', 'odds': 'odds', 'teams': 'teams'}
SECTION_LABELS = {'games': 'Matchups', 'stats': 'Stats', 'trends': 'Trends', 'odds': 'Odds', 'teams': 'Teams', 'due': 'Due Factor',
                  'streaks': 'Streaks'}
OLD_SECTION_DIRS = {'games': 'games'}   # moved sections: old folder -> a forwarding stub
# Every sport's pages, in the order they're listed everywhere (menus, pills,
# the sport bar): Picks · Matchups · Odds · Trends · Due Factor · Stats · Teams. Picks
# only while PICKS_LIVE.
SITE_SECTIONS = ['picks', 'games', 'odds', 'trends', 'stats', 'teams']
MONTHS = ['January', 'February', 'March', 'April', 'May', 'June', 'July',
          'August', 'September', 'October', 'November', 'December']

for _s in SPORTS:
    _s['full_run'] = [seg for seg in _s['segments'] if seg.get('full_run')]
    _s['segments'] = [seg for seg in _s['segments'] if not seg.get('full_run')]
    _s.setdefault('sections', dict(DEFAULT_SECTIONS))
    _s['sections'].setdefault('due', 'due-factor')   # /{slug}/due-factor/ (scripts/due_factor.py)
    _s['sections'].setdefault('streaks', 'streaks')   # /{slug}/streaks/ (scripts/streaks.py)
    _s.setdefault('schedule', 'day')

# order, menu labels and switches from the settings file; sports it doesn't
# list keep their place after the listed ones, switched on
_ORDER = {x.get('key'): i for i, x in enumerate(SETTINGS['sports'])}
_SET = {x.get('key'): x for x in SETTINGS['sports']}
SPORTS.sort(key=lambda s: _ORDER.get(s['key'], len(_ORDER)))
for _s in SPORTS:
    _x = _SET.get(_s['key']) or {}
    _s['status'] = _x.get('status') if _x.get('status') in ('on', 'off', 'in_season') else 'on'
    _s['menu_label'] = _x.get('label') or _s['label']
    _s['launched'] = _s['status'] != 'off'

def has_ml(seg):
    """Whether a segment tracks the moneyline (SU); one with NO_ML_MARKETS doesn't."""
    return 'ML' in (seg.get('markets') or ['ML'])


# ---- Sport families (see CLAUDE.md) --------------------------------------
# Pages are driven from these, never from per-sport copies: a page change
# applies to every sport in the same session.
#
#   period  NHL, MLB: Yes/No style markets (BTTS, YRFI / NRFI)
#   spread  NBA, WNBA, NCAAB, NFL, NCAAF: Spread, Total, Moneyline
#
# calendar: 'daily', or 'weekly' (NFL, NCAAF: the date bar, calendar and
# day records become weeks).
# markets: the Odds / Trends / Stats tabs in order, as (segment, feed key,
# label, kind). kind 'yn' = a two-row Over/Yes over Under/No market (top row
# is always Over / Yes); 'ml3' = 3-way (away, Tie, home); 'side' = away/home.
# A market only shows where there's data for it.
FAMILY = {'nhl': 'period', 'mlb': 'period', 'ncaabase': 'spread',
          'nba': 'spread', 'wnba': 'spread', 'ncaab': 'spread', 'nfl': 'spread', 'ncaaf': 'spread'}
# 3-way ML is NHL only (CLAUDE.md)
SPREAD_FAMILY_MARKETS = [('ats', 'Spread', 'side'), ('total', 'Total', 'yn'), ('ml', 'Moneyline', 'side')]
FAMILY_MARKETS = {
    'nhl': [('1p', 'ml', 'Moneyline', 'side'), ('1p', 'total', 'Total 1.5', 'yn'), ('1p', 'btts', 'BTTS', 'yn'),
            ('1p', 'ml3', 'Tie · 3-Way', 'ml3')],
    # College Baseball (Chris, Dec 7): tracked like MLB, Moneyline · Total · Run Line, the full game only
    'ncaabase': [('game', 'ml', 'Moneyline', 'side'), ('game', 'total', 'Total', 'yn'), ('game', 'ats', 'Run Line', 'side')],
    'mlb': [('1i', 'rfi', 'NRFI/YRFI', 'yn'), ('f5', 'ml', 'F5 Moneyline', 'side'), ('f5', 'ats', 'F5 Run Line', 'side'),
            ('f5', 'total', 'F5 Total', 'yn')],
}
# Yes/No labels per yn market (top row first)
YES_NO = {'total': ('Over', 'Under'), 'btts': ('Yes', 'No'), 'rfi': ('YRFI', 'NRFI')}
# the words each sport uses for its segments
BASEBALL_WORDS = ('mlb', 'ncaabase')   # the spread is the Run Line (BASEBALL, below, for the rest)
SEGMENT_WORDS = {'game': 'full game', '1p': '1st period', '1i': '1st inning', 'f5': 'First 5', '1q': '1st quarter', '1h': '1st half'}

for _s in SPORTS:
    _s['family'] = FAMILY[_s['key']]
    _s['calendar'] = 'weekly' if _s.get('schedule') == 'week' else 'daily'
    _s['family_markets'] = FAMILY_MARKETS.get(_s['key']) or [
        (seg['key'], m, 'Run Line' if m == 'ats' and _s['key'] in BASEBALL_WORDS else label, kind)
        for seg in _s['segments'] for m, label, kind in SPREAD_FAMILY_MARKETS if m != 'ml' or has_ml(seg)]

BY_KEY = {s['key']: s for s in SPORTS}


def in_season(sp, day=None):
    """Whether `day` (a date; default today in New York) falls between the
    sport's season_start and season_end months (a season can span New Year)."""
    if day is None:
        from datetime import datetime
        from zoneinfo import ZoneInfo
        day = datetime.now(ZoneInfo('America/New_York')).date()
    a, b, m = sp['season_start'], sp.get('season_end') or sp['season_start'], day.month
    return a <= m <= b if a <= b else m >= a or m <= b


def shown(day=None):
    """The sports on the site today, in menu order: switched "on", or
    "in_season" and in season."""
    return [s for s in SPORTS if s['status'] == 'on' or s['status'] == 'in_season' and in_season(s, day)]


# the sports shown on the site, in menu order (menus, home, index pages,
# hubs' indexing, the sitemap): every page builds its list from this
LAUNCHED = shown()
# the "Due Factor today" strip on the home page and the hubs (due_factor.strip):
# off, nothing of it renders; True brings it back (in-season sports only)
DUE_STRIP = False

# Before launch: every page carried <meta name="robots" content="noindex,
# nofollow"> so search engines stayed out while Chris QA'd the site.
# Turned off Dec 4, 2026 (Chris: "let's get this baby going"): the site is open
# to search engines. Pages with their own noindex (account, login, hidden sports...)
# keep it. Next: verify the domain in Search Console and submit sitemap.xml.
PRELAUNCH_NOINDEX = False
# ...of those, the ones in season now (the phone sports row on index pages)
IN_SEASON = [s for s in LAUNCHED if in_season(s)]


def is_launched(key):
    return any(s['key'] == key for s in LAUNCHED)


def sport_names(sps=None):
    """'NHL, NBA, NCAAB, NFL and NCAAF' for copy that lists the sports."""
    labels = [s['label'] for s in (LAUNCHED if sps is None else sps)]
    return labels[0] if len(labels) == 1 else ', '.join(labels[:-1]) + ' and ' + labels[-1] if labels else ''


# ---- Team codes (CLAUDE.md "Team abbreviations") ---------------------------
# One code per team, the same everywhere: pro teams the league's standard
# code, 3 characters max; college teams 4 max. Teams outside the league
# (non-Division I opponents) get one made from the school name, so a badge
# and the text next to it never disagree.
COLLEGE = ('ncaab', 'ncaaf', 'ncaabase')
# college sports kept off moneyline rows and streaks (too many lopsided prices); College Baseball's moneyline is its main bet
COLLEGE_NO_ML = ('ncaab', 'ncaaf')
BASEBALL = ('mlb', 'ncaabase')   # the baseball sports' words (Run Line, runs, pitch); MLB alone has the baseball pages (sport_type 'baseball')
# a sport whose one segment is the full game (Chris, Dec 7: College Baseball): no separate Game pill or Full Run
GAME_ONLY = ('ncaabase',)

# College Baseball's postseason rounds (Chris, Dec 8): the pills under Postseason
# (All · Conf Tournaments · Regionals · Super Regionals · CWS), from ESPN's game note.
# The conference tournaments count as postseason here (ESPN files them as regular season).
POST_ROUNDS = {'ncaabase': [('conf', 'Conf Tournaments'), ('reg', 'Regionals'), ('super', 'Super Regionals'), ('cws', 'CWS')],
               # Chris, Dec 15: the same Postseason pills on College Basketball and College Football, so the futures
               # pages (and anyone) can link straight to a round (?phase=post&rnd=f4)
               'ncaab': [('conf', 'Conf Tournaments'), ('ff', 'First Four'), ('r64', 'Round of 64'), ('r32', 'Round of 32'),
                         ('s16', 'Sweet 16'), ('e8', 'Elite 8'), ('f4', 'Final Four'), ('nit', 'NIT & more')],
               'ncaaf': [('conf', 'Conf Championships'), ('bowl', 'Bowls'), ('cfp', 'Playoff')]}
# conference tournament names in ESPN's notes ("T. Rowe Price ACC Tournament - Quarterfinal", "America East Playoffs - Final");
# early-season events ("Baha Mar Championship", "Players Era 16 - Championship") don't match
_CONF_TOURNEY = re.compile(r'(Tournament|Championship|Playoffs) - ')
_CONF_NAMES = ('ACC', 'Big Ten', 'Big 12', 'Big East', 'SEC', 'American', 'CUSA', 'Conference USA', 'MAC', 'Mountain West',
               'Pac-12', 'Sun Belt', 'Atlantic 10', 'CAA', 'MAAC', 'SWAC', 'ASUN', 'Southland', 'West Coast', 'WCC', 'MVC',
               'Missouri Valley', 'Big West', 'Horizon League', 'OVC', 'Ohio Valley', 'Patriot League', 'Northeast Conference',
               'NEC', 'SoCon', 'Big Sky', 'America East', 'Big South', 'Summit League', 'Ivy League', 'MEAC', 'UAC', 'WAC')
_HOOPS = (('First Four', 'ff'), ('Opening Round', 'ff'), ('1st Round', 'r64'), ('2nd Round', 'r32'), ('Sweet 16', 's16'),
          ('Elite 8', 'e8'), ('Final Four', 'f4'), ('National Championship', 'f4'))


def _conf_tourney(note):
    m = _CONF_TOURNEY.search(note)
    return bool(m) and any(re.search(r'\b' + re.escape(n) + r'\b', note[:m.start()]) for n in _CONF_NAMES)


def post_round(sport, note, post=False):
    """The postseason round of a game, else None. College Baseball: 'conf', 'reg', 'super', 'cws'; College Basketball:
    'conf', then the NCAA rounds ('ff', 'r64', 'r32', 's16', 'e8', 'f4') and 'nit' (the other postseason events);
    College Football: 'conf' (the conference title games), 'cfp', 'bowl'."""
    if sport not in POST_ROUNDS or not note:
        return None
    if sport == 'ncaab':
        if "NCAA Men's Basketball Championship" in note:
            return next((k for w, k in _HOOPS if w in note), None)
        if post:
            return 'nit'
        return 'conf' if _conf_tourney(note) else None
    if sport == 'ncaaf':
        if 'College Football Playoff' in note:
            return 'cfp'
        if post and 'Bowl' in note:
            return 'bowl'
        if not post and re.search(r'Championship$', note.strip()) and any(re.search(r'\b' + re.escape(n) + r'\b', note) for n in _CONF_NAMES):
            return 'conf'
        return None
    if 'College World Series' in note:
        return 'cws'
    if 'NCAA' in note and 'Super Regional' in note:
        return 'super'
    if 'NCAA' in note and 'Regional' in note:
        return 'reg'
    if re.search(r'(Tournament|Championship)( - |$)', note) and 'NCAA' not in note:
        return 'conf'
    return None
CODE_FIX = {'UTAH': 'UTA'}   # pro only: college Utah stays UTAH (UT Arlington is UTA)


def code_max(sport_key):
    return 4 if sport_key in COLLEGE else 3


def team_code(sport_key, code):
    code = str(code or '').upper()
    if sport_key not in COLLEGE:
        code = CODE_FIX.get(code, code)
    return code[:code_max(sport_key)]


_COLLEGE_CODES = None
COLLEGE_FALLBACKS = []   # (sport, slug, code) for teams not in the curated list


def college_code(sport_key, slug, code):
    """A team's code: college teams from the curated list
    (data_seed/college_codes.json, by slug), else their current code (logged
    in COLLEGE_FALLBACKS); pro teams through team_code."""
    global _COLLEGE_CODES
    if sport_key not in COLLEGE:
        return team_code(sport_key, code)
    if _COLLEGE_CODES is None:
        try:
            with open(os.path.join(os.path.dirname(SETTINGS_PATH), '..', 'data_seed', 'college_codes.json'), encoding='utf-8') as f:
                _COLLEGE_CODES = json.load(f)
        except (OSError, ValueError):
            _COLLEGE_CODES = {}
    got = (_COLLEGE_CODES.get(sport_key) or {}).get(slug) or (_COLLEGE_CODES.get('ncaab') or {}).get(slug)   # same schools
    if got:
        return team_code(sport_key, got)
    if (sport_key, slug, code) not in COLLEGE_FALLBACKS:
        COLLEGE_FALLBACKS.append((sport_key, slug, code))
    return team_code(sport_key, code)


def other_code(sport_key, name):
    """A code for a team outside the league, from its school name: the
    first word's letters ('Reinhardt' -> REIN), or the initials of a
    longer name ('North American' -> NA); 4 characters max (3 for pro)."""
    words = re.findall(r"[A-Za-z]+", re.sub(r"\(.*?\)|'s\b|[.'’]", ' ', str(name or '')))
    if not words:
        return '?'
    n = code_max(sport_key)
    stop = {'of', 'the', 'at', 'and'}
    words = [w for w in words if w.lower() not in stop] or words
    if len(words) >= 2 and words[0].lower() in ('st', 'saint', 'north', 'south', 'east', 'west', 'new', 'san', 'santa', 'fort', 'mount', 'mt', 'la'):
        return ''.join(w[0] for w in words[:n]).upper()
    return words[0][:n].upper()


# Windows can't check out a file or folder with these names (any case, any
# extension), so no built path may use one (tests/test_windows_paths.py).
WINDOWS_RESERVED = {'con', 'prn', 'aux', 'nul'} | {f'{p}{i}' for p in ('com', 'lpt') for i in range(1, 10)}
# pro slugs that would be one: (sport, ESPN-code slug) -> the slug we use
SLUG_FIX = {('wnba', 'con'): 'conn'}


def pro_slug(sport_key, code):
    slug = str(code or '').lower()
    return SLUG_FIX.get((sport_key, slug), slug)


# Franchise moves. Games before `season` keep the old team (slug, code,
# name: 2026 stays Connecticut Sun, CON); from `season` on the franchise is
# the new team, and its team page's Last season is the old team's. The old
# team's logo is never refetched (ESPN reuses the franchise's id). `espn_ids`:
# extra ESPN ids for the new team, if ESPN gives it a new one.
MOVES = {
    'wnba': [{'from': 'conn', 'season': 2027, 'espn_ids': [],
              'team': {'slug': 'hou', 'code': 'HOU', 'name': 'Houston Comets', 'short': 'Comets',
                       'location': 'Houston', 'nickname': 'Comets', 'color': None}}],
}


def moves(sport_key, season=None):
    """The sport's moves, only those in effect in `season` when given."""
    return [m for m in MOVES.get(sport_key, []) if season is None or (season and season >= m['season'])]


def franchise_slug(sport_key, slug, season):
    """The slug a game of `season` files the team under."""
    for m in moves(sport_key, season):
        if slug == m['from']:
            return m['team']['slug']
    return slug


def season_teams(sport_key, teams, season):
    """The team list for `season`: a moved team becomes the new one (same
    ESPN id, conference and division) and remembers the old (`formerly`)."""
    out = []
    for t in teams:
        m = next((m for m in moves(sport_key, season) if m['from'] == t['slug']), None)
        if m:
            t = dict(t, **{k: v for k, v in m['team'].items()},
                     formerly={k: t.get(k) for k in ('slug', 'code', 'name', 'short', 'location', 'nickname', 'color')})
        out.append(t)
    return out


def league_slugs(sport_key, teams):
    """The league's team slugs, a moved franchise's new team included."""
    return {t['slug'] for t in teams} | {m['team']['slug'] for m in moves(sport_key)}


def section_path(sport, section):
    """Root-relative URL for a sport's section, e.g. ('nfl', 'stats') -> /nfl/stats/."""
    s = BY_KEY[sport] if isinstance(sport, str) else sport
    return f"/{s['slug']}/{s['sections'][section]}/"


# college sports with conference pages (scripts/conferences.py LAUNCH's keys)
CONF_SPORTS = ('ncaab', 'ncaaf', 'ncaabase')
# Run To Your Bets' social accounts (Chris, Dec 9): the footer's links and the home page's
# Organization sameAs (seo_text); add X, Instagram... here as they open
SOCIALS = [('Telegram', 'https://t.me/RunToYourBets')]
# College sports (Chris, Dec 9): a game shows on Odds and Matchups (and the slate cards built from
# them) only once this many books post a line for it; lower-division games never get lines. Game
# Logs and team pages still show every game. assets/sport.js MIN_BOOKS mirrors it.
MIN_BOOKS = {'ncaab': 2, 'ncaaf': 2, 'ncaabase': 2}


def page_links(sport):
    """[(section, label, root-relative path)] for the sport's pages in the
    settings' order and labels (sport_pages): Picks · Matchups · Odds ·
    Trends · Stats · Teams. Due Factor and Streaks are reached through
    Trends (its hub cards). Picks opens the Preview while PICKS_LIVE is False."""
    s = BY_KEY[sport] if isinstance(sport, str) else sport
    out = []
    for x in SETTINGS['sport_pages']:
        sec = x.get('key')
        if sec == 'picks':
            out.append(('picks', x.get('label') or 'Picks', picks_path(s)))
        elif sec in s['sections']:
            out.append((sec, x.get('label') or SECTION_LABELS[sec], section_path(s, sec)))
            if sec == 'teams' and s['key'] in CONF_SPORTS:   # Conferences next to Teams (Chris, Dec 7)
                out.append(('conferences', 'Conferences', f"/{s['slug']}/conferences/"))
    return out


def preview_path(sport):
    """The sport's Preview, /{slug}/preview/."""
    s = BY_KEY[sport] if isinstance(sport, str) else sport
    return f"/{s['slug']}/preview/"


def picks_path(sport):
    s = BY_KEY[sport] if isinstance(sport, str) else sport
    return f"/{s['slug']}/picks/"


def guide_path(sport):
    """The sport's Betting Guide, /{slug}/betting-guide/."""
    s = BY_KEY[sport] if isinstance(sport, str) else sport
    return f"/{s['slug']}/betting-guide/"


# H1s and page titles (every page): "[name] [segment words] [topic]".
# Pills, menus, tags and badges keep the short label.
SEO_NAME = {'ncaab': 'College Basketball', 'ncaaf': 'College Football'}
H1_TOPIC = {'hub': 'Betting', 'picks': 'Picks', 'games': 'Matchups', 'odds': 'Odds', 'trends': 'Betting Trends',
            'stats': 'Stats', 'splits': 'Splits', 'days': 'Day of Week Stats', 'combos': 'Combos', 'edges': 'Edges: Closers & Faders', 'teams': 'Team Records',
            'guide': 'Betting Guide', 'preview': 'Preview'}
DAILY_TOPICS = {'hub', 'picks', 'games', 'odds', 'trends'}   # "... Today" in the title
TITLE_MAX = 77   # 65 before the suffix became "Run To Your Bets"
CROSS_WORDS = 'First Period, Quarter, Half & Inning'   # the every-sport pages


def seo_name(sport):
    """'NHL', 'College Basketball'."""
    s = BY_KEY[sport] if isinstance(sport, str) else sport
    return SEO_NAME.get(s['key'], s['label'])


PLAIN_HEAD = ('ncaabase',)   # headers say "Betting", not the segments (books post full-game lines only)


def head_words(sport):
    """The segments in a page heading: '' for College Baseball (its headers read "College Baseball Betting ...")."""
    s = BY_KEY[sport] if isinstance(sport, str) else sport
    return '' if s['key'] in PLAIN_HEAD else seg_words(s)


def seg_words(sport):
    """'First Period', 'First Quarter & First Half', 'First Inning & First Five'."""
    s = BY_KEY[sport] if isinstance(sport, str) else sport
    return ' & '.join(seg['label'].replace('1st ', 'First ').replace(' Innings', '') for seg in s['segments'])


def h1(sport, topic):
    """'NHL First Period Odds'. The same text every day: dates, "Today",
    "Week N" and counts go on the line under it."""
    s = BY_KEY[sport] if isinstance(sport, str) else sport
    if s['key'] in PLAIN_HEAD:   # "College Baseball Betting Odds / Trends / Picks" (Chris, Dec 6: books post game lines only)
        t = H1_TOPIC[topic]
        return f"{seo_name(s)} Betting{'' if t == 'Betting' else ' ' + t.replace('Betting ', '')}"
    return f'{seo_name(sport)} {seg_words(sport)} {H1_TOPIC[topic]}'


def page_title(heading, daily=False, weekly=False):
    """'[H1] Today | Run To Your Bets' (weekly sports: 'This Week') for the daily pages,
    '[H1] | Run To Your Bets' for evergreen ones; past TITLE_MAX the "Today" goes first."""
    if daily:
        t = f"{heading} {'This Week' if weekly else 'Today'} | Run To Your Bets"
        if len(t) <= TITLE_MAX:
            return t
    return f'{heading} | Run To Your Bets'


def sport_title(sport, topic):
    s = BY_KEY[sport] if isinstance(sport, str) else sport
    return page_title(h1(s, topic), topic in DAILY_TOPICS, s.get('schedule') == 'week')


def segment_summary(sport):
    """'1st Quarter and 1st Half' -- for page descriptions."""
    labels = [seg['label'] for seg in sport['segments']]
    return labels[0] if len(labels) == 1 else ', '.join(labels[:-1]) + ' and ' + labels[-1]


def team_slug(name):
    """One team's part of a matchup URL: the pro nickname or the college
    school's short name, lowercased (Miami (OH) -> miami-oh)."""
    s = (name or '').lower().replace('&', ' and ')
    s = re.sub(r"['.]", '', s)
    return re.sub(r'[^a-z0-9]+', '-', s).strip('-')


def matchup_slug(a, b):
    """/{sport}/matchups/{a}-vs-{b}/: the two names in alphabetical order, so
    both orders give the same page."""
    x, y = sorted((team_slug(a), team_slug(b)))
    return f'{x}-vs-{y}'


# ---- streak labels (Chris, Nov 30): the spread is the Puck Line (NHL) or the
# Run Line (MLB), never ATS; on phones PL / RL (line_abbr, on escaped HTML)
def ats_word(sport_key):
    return {'nhl': 'Puck Line', 'mlb': 'Run Line', 'ncaabase': 'Run Line'}.get(sport_key, 'ATS')


def line_abbr(html_text):
    """Phones: "Puck Line Win" -> "PL W", "ATS Loss" -> "ATS L"; desktop keeps the words."""
    import re as _re
    ab = {'Puck Line': 'PL', 'Run Line': 'RL', 'ATS': 'ATS'}

    def rep(m):
        short = ab[m.group(1)] + ({' Win': ' W', ' Loss': ' L'}.get(m.group(2) or '', ''))
        return f'<span class="nm-full">{m.group(0)}</span><span class="nm-abbr">{short}</span>'
    return _re.sub(r'(Puck Line|Run Line|ATS)( (?:Win|Loss))?', rep, html_text)
