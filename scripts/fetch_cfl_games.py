"""
CFL schedules, scores and quarter scores from the CFL's official API
(api.cfl.ca, v1), saved in the same shape as fetch_sport_games.py's ESPN
games so every page reads CFL like the NFL: data_seed/games/cfl/{season}.json,
keyed by the CFL's game id. ESPN's CFL feed stopped after 2023 and the
cfl.ca pages draw quarter scores from a widget, so this is the one source
(Chris, Dec 6).

Needs CFL_API_KEY (a GitHub Actions secret; never written to a file or
printed: errors log the exception, never the URL).

  python3 scripts/fetch_cfl_games.py 2024 2025 2026   # whole seasons
  python3 scripts/fetch_cfl_games.py daily            # the current season

Unverified against a live response until the key arrives: the parser reads
the documented fields (game_id, date_start, week, event_type, event_status,
team_1 / team_2 with abbreviation, is_at_home, score, linescores) and skips a
game it can't read, listing it in the log, never guessing.
"""
import json
import os
import sys
import urllib.request
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GAMES_DIR = os.path.join(ROOT, 'data_seed', 'games', 'cfl')
TEAMS = os.path.join(ROOT, 'data_seed', 'teams', 'cfl.json')
ET = ZoneInfo('America/New_York')
API = 'https://api.cfl.ca/v1/games/{season}?key={key}&include=boxscore&page[size]=200'
# the CFL's event types -> ESPN's season_type (2 regular, 3 post); preseason is left out
EVENT = {'Regular Season': 2, 'Playoff': 3, 'Playoffs': 3, 'Grey Cup': 3}


def fetch(url):
    req = urllib.request.Request(url, headers={'User-Agent': 'rtyb (runtoyourbets.com)', 'Accept': 'application/json'})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read())


def slugs():
    doc = json.load(open(TEAMS, encoding='utf-8'))
    return {t['cfl_abbr']: t['slug'] for t in doc['teams']}, {t['slug']: t['name'] for t in doc['teams']}


def num(v):
    try:
        return int(v)
    except (TypeError, ValueError):
        return None


def parse(g, by_abbr, names):
    """One API game -> our game, or None when it can't be read."""
    kind = ((g.get('event_type') or {}).get('name') or '').strip()
    st = EVENT.get(kind)
    if st is None:
        return None
    t1, t2 = g.get('team_1') or {}, g.get('team_2') or {}
    home, away = (t1, t2) if t1.get('is_at_home') else (t2, t1)
    a, h = by_abbr.get(away.get('abbreviation')), by_abbr.get(home.get('abbreviation'))
    start = g.get('date_start')
    if not (a and h and start):
        return None
    t = datetime.fromisoformat(start.replace('Z', '+00:00'))
    status = ((g.get('event_status') or {}).get('name') or '').lower()
    final = status in ('final', 'complete', 'completed')

    def ls(team):
        q = sorted(team.get('linescores') or [], key=lambda x: num(x.get('quarter')) or 0)
        return [num(x.get('score')) for x in q] or None
    return {
        'id': str(g.get('game_id')), 'date': t.astimezone(ET).date().isoformat(), 'start': t.astimezone(timezone.utc).strftime('%Y-%m-%dT%H:%MZ'),
        'state': 'final' if final else 'pre' if status in ('pre-game', 'scheduled', '') else 'in',
        'detail': 'Final' if final else '', 'away': a, 'home': h, 'away_name': names[a], 'home_name': names[h],
        'away_score': num(away.get('score')) if final else None, 'home_score': num(home.get('score')) if final else None,
        'away_ls': ls(away) if final else None, 'home_ls': ls(home) if final else None,
        'periods_done': 4 if final else 0, 'final': final, 'season': num(g.get('season')), 'season_type': st,
        'week': num(g.get('week')), 'week_label': kind if st == 3 else f"Week {g.get('week')}",
        'conf_game': None, 'neutral': kind == 'Grey Cup', 'note': kind if st == 3 else '', 'country': 'CAN',
        'away_rank': None, 'home_rank': None, 'national_tv': True, 'tv': [], 'venue': ((g.get('venue') or {}).get('name') or ''), 'tv_any': '',
    }


def season(year, key):
    by_abbr, names = slugs()
    try:
        data = fetch(API.format(season=year, key=key)).get('data') or []
    except Exception as e:   # noqa: BLE001 -- never print the URL (it carries the key)
        print(f'cfl {year}: {type(e).__name__}')
        return 0
    games, skipped = {}, 0
    for g in data:
        x = parse(g, by_abbr, names)
        if x:
            games[x['id']] = x
        else:
            skipped += 1
    os.makedirs(GAMES_DIR, exist_ok=True)
    path = os.path.join(GAMES_DIR, f'{year}.json')
    json.dump({'sport': 'cfl', 'season': year, 'updated': datetime.now(timezone.utc).isoformat(timespec='seconds'), 'games': games},
              open(path, 'w', encoding='utf-8'), separators=(',', ':'))
    print(f'cfl {year}: {len(games)} games ({sum(1 for g in games.values() if g["away_ls"])} with quarter scores), {skipped} skipped')
    return len(games)


def main(argv):
    key = os.environ.get('CFL_API_KEY')
    if not key:
        print('cfl: no CFL_API_KEY; nothing fetched')
        return 0
    years = [datetime.now(ET).year] if not argv or argv[0] == 'daily' else [int(y) for y in argv]
    for y in years:
        season(y, key)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
