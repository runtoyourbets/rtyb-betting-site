"""
Team logos for the non-NHL sports, from ESPN's public team feed (the same
source as data_seed/teams/), cached in assets/logos/{sport}/:

  {slug}.png        the standard logo (for light backgrounds)
  {slug}-dark.png   ESPN's version for dark backgrounds, only when it
                    differs from the standard one
  index.json        {slug: {"dark": true|false}} -- what the pages read

Logos are 96px PNGs (ESPN's image resizer), small enough for ~600 teams.
Idempotent like fetch_team_logos.py (NHL): a logo already on disk is never
requested again, so this is safe on every refresh. A team whose logo can't
be fetched keeps the colored circle badge until a later run gets it.

  python3 scripts/fetch_sport_logos.py           # every sport
  python3 scripts/fetch_sport_logos.py ncaab     # one sport
"""
import hashlib
import json
import os
import sys
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEAMS_DIR = os.path.join(ROOT, 'data_seed', 'teams')
LOGOS_DIR = os.path.join(ROOT, 'assets', 'logos')

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sports  # noqa: E402  (franchise moves)

# ESPN team-list path per sport, and the logo folder its CDN uses (college
# logos are filed by ESPN team id under "ncaa").
SOURCES = {
    'nfl': ('football/nfl', 'nfl'),
    'nba': ('basketball/nba', 'nba'),
    'wnba': ('basketball/wnba', 'wnba'),
    'mlb': ('baseball/mlb', 'mlb'),
    'ncaabase': ('baseball/college-baseball', 'ncaa'),
    'ncaaf': ('football/college-football', 'ncaa'),
    'ncaab': ('basketball/mens-college-basketball', 'ncaa'),
}
SIZE = 96
RESIZE = 'https://a.espncdn.com/combiner/i?img={path}&h={size}&w={size}'


def get(url, tries=3):
    for attempt in range(tries):
        try:
            with urllib.request.urlopen(url, timeout=30) as resp:
                return resp.read()
        except Exception as e:  # noqa: BLE001 -- report and retry
            last = e
            time.sleep(1.5 * (attempt + 1))
    print(f'WARN: {url}: {last}', file=sys.stderr)
    return None


def espn_logos(path):
    """{espn_id: {'default': url, 'dark': url}} from the team list."""
    raw = get(f'https://site.api.espn.com/apis/site/v2/sports/{path}/teams?limit=1000')
    out = {}
    if not raw:
        return out
    for lg in (json.loads(raw).get('sports') or [{}])[0].get('leagues', []):
        for entry in lg.get('teams', []):
            t = entry['team']
            urls = {}
            for logo in t.get('logos') or []:
                rel = logo.get('rel') or []
                if 'full' in rel and 'default' in rel:
                    urls['default'] = logo['href']
                elif 'full' in rel and 'dark' in rel:
                    urls['dark'] = logo['href']
            out[t['id']] = urls
    return out


def resized(url):
    """ESPN's resizer takes the CDN path; anything else is fetched as-is."""
    prefix = 'https://a.espncdn.com'
    if url.startswith(prefix):
        return RESIZE.format(path=urllib.parse.quote(url[len(prefix):]), size=SIZE)
    return url


GAMES_DIR = os.path.join(ROOT, 'data_seed', 'games')
RETRY_MISSING = 7 * 86400   # a logo ESPN doesn't have is asked for again a week later


def other_teams(key):
    """Opponents outside the league (non-Division I schools, slug "espn-<id>")
    from the saved games, as team rows the fetcher can use."""
    out = {}
    folder = os.path.join(GAMES_DIR, key)
    for name in sorted(os.listdir(folder)) if os.path.isdir(folder) else []:
        if not name.endswith('.json') or not name[:4].isdigit():   # season files only
            continue
        games = json.load(open(os.path.join(folder, name), encoding='utf-8')).get('games') or []
        for g in games.values() if isinstance(games, dict) else games:
            for side in ('away', 'home'):
                slug = g.get(side) or ''
                if slug.startswith('espn-'):
                    out[slug] = {'slug': slug, 'espn_id': slug[5:], 'code': ''}
    return list(out.values())


def fetch_sport(key):
    path, folder = SOURCES[key]
    teams = json.load(open(os.path.join(TEAMS_DIR, f'{key}.json'), encoding='utf-8'))['teams']
    if folder == 'ncaa':
        teams = teams + other_teams(key)
    out_dir = os.path.join(LOGOS_DIR, key)
    os.makedirs(out_dir, exist_ok=True)
    index_path = os.path.join(out_dir, 'index.json')
    index = json.load(open(index_path, encoding='utf-8')) if os.path.exists(index_path) else {}
    missing_path = os.path.join(out_dir, 'missing.json')   # {slug: last tried, epoch seconds}
    tried = json.load(open(missing_path, encoding='utf-8')) if os.path.exists(missing_path) else {}
    now = time.time()
    # a moved franchise's old team keeps the logo it has (ESPN's id now shows
    # the new team's); the new team waits for one added by hand
    frozen = {m['from'] for m in sports.moves(key)} | {m['team']['slug'] for m in sports.moves(key)}
    todo = [t for t in teams if not os.path.exists(os.path.join(out_dir, f"{t['slug']}.png"))
            and now - tried.get(t['slug'], 0) > RETRY_MISSING and t['slug'] not in frozen]
    listed = espn_logos(path) if todo else {}

    def one(t):
        urls = listed.get(t['espn_id']) or {}   # opponents outside the league aren't listed: the CDN path by id
        ident = t['espn_id'] if folder == 'ncaa' else (t['code'] or '').lower()
        default = urls.get('default') or f'https://a.espncdn.com/i/teamlogos/{folder}/500/{ident}.png'
        dark = urls.get('dark') or f'https://a.espncdn.com/i/teamlogos/{folder}/500-dark/{ident}.png'
        light_png = get(resized(default))
        if not light_png:
            return t['slug'], None
        dark_png = get(resized(dark))
        same = not dark_png or hashlib.sha1(dark_png).digest() == hashlib.sha1(light_png).digest()
        with open(os.path.join(out_dir, f"{t['slug']}.png"), 'wb') as f:
            f.write(light_png)
        if not same:
            with open(os.path.join(out_dir, f"{t['slug']}-dark.png"), 'wb') as f:
                f.write(dark_png)
        return t['slug'], {'dark': not same}

    with ThreadPoolExecutor(max_workers=6) as pool:
        results = list(pool.map(one, todo))
    missing = [slug for slug, info in results if info is None]
    for slug, info in results:
        if info is not None:
            index[slug] = info
    with open(index_path, 'w', encoding='utf-8') as f:
        json.dump(dict(sorted(index.items())), f, indent=0)
    if folder == 'ncaa':
        tried.update({slug: int(now) for slug in missing})
        for slug in index:
            tried.pop(slug, None)
        with open(missing_path, 'w', encoding='utf-8') as f:
            json.dump(dict(sorted(tried.items())), f, indent=0)
    print(f'{key}: {len(index)} of {len(teams)} logos'
          + (f' ({len(results) - len(missing)} new)' if results else '')
          + (f'; missing: {", ".join(missing[:8])}' if missing else ''))


# Conference logos (Chris, Dec 7): assets/logos/conf/{slug}.png (+ -dark),
# the same index.json shape, read by icons.team_logo('conf', slug, ...).
# One folder for every sport: the ACC's logo is the ACC's in any sport.
# slug -> the file name on ESPN's CDN (teamlogos/ncaa_conf/500/{name}.png,
# as the core API's groups list them: 2 acc, 7 big_ten, 8 big_12, 4 big_east, 23 sec)
CONF_LOGOS = {'acc': 'acc', 'big-ten': 'big_ten', 'big-12': 'big_12', 'big-east': 'big_east', 'sec': 'sec',
              # College Football's other FBS conferences (core API groups 151, 12, 15, 17, 9, 37)
              'american': 'american', 'cusa': 'conference_usa', 'mac': 'mid_american', 'mountain-west': 'mountain_west',
              'pac-12': 'pac_12', 'sun-belt': 'sun_belt',
              # every conference page (Chris, Dec 8): ESPN's names, best guesses; one that
              # isn't there keeps the short name on a chip (conferences.conf_logo)
              'america-east': 'america_east', 'atlantic-10': 'atlantic_10', 'atlantic-sun': 'atlantic_sun',
              'big-sky': 'big_sky', 'big-south': 'big_south', 'big-west': 'big_west', 'coastal-athletic-association': 'colonial',
              'horizon-league': 'horizon', 'ivy-league': 'ivy', 'metro': 'maac', 'metro-atlantic-athletic': 'maac',
              'mid-eastern-athletic': 'meac', 'missouri-valley': 'missouri_valley', 'northeast': 'northeast',
              'ohio-valley': 'ohio_valley', 'patriot-league': 'patriot', 'southern': 'southern', 'southland': 'southland',
              'southwestern-athletic': 'swac', 'summit-league': 'summit', 'united-athletic': 'united_athletic',
              'west-coast': 'wcc', 'western-athletic': 'wac'}
CONF_SIZE = 160


def fetch_conferences():
    out_dir = os.path.join(LOGOS_DIR, 'conf')
    os.makedirs(out_dir, exist_ok=True)
    index_path = os.path.join(out_dir, 'index.json')
    index = json.load(open(index_path, encoding='utf-8')) if os.path.exists(index_path) else {}
    got = []
    for slug, name in CONF_LOGOS.items():
        if slug in index and os.path.exists(os.path.join(out_dir, f'{slug}.png')):
            continue
        def url(kind):
            return RESIZE.format(path=urllib.parse.quote(f'/i/teamlogos/ncaa_conf/{kind}/{name}.png'), size=CONF_SIZE)
        light_png = get(url('500'))
        if not light_png:
            continue
        dark_png = get(url('500-dark'), tries=1)
        same = not dark_png or hashlib.sha1(dark_png).digest() == hashlib.sha1(light_png).digest()
        with open(os.path.join(out_dir, f'{slug}.png'), 'wb') as f:
            f.write(light_png)
        if not same:
            with open(os.path.join(out_dir, f'{slug}-dark.png'), 'wb') as f:
                f.write(dark_png)
        index[slug] = {'dark': not same}
        got.append(slug)
    with open(index_path, 'w', encoding='utf-8') as f:
        json.dump(dict(sorted(index.items())), f, indent=0)
    print(f'conferences: {len(index)} of {len(CONF_LOGOS)} logos' + (f' (new: {", ".join(got)})' if got else ''))


if __name__ == '__main__':
    for key in sys.argv[1:] or list(SOURCES) + ['conf']:
        if key == 'conf':
            fetch_conferences()
        else:
            fetch_sport(key)
