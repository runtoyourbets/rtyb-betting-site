"""
Schedules, scores and line scores for the non-NHL sports, from ESPN's
public scoreboard (one request per sport per date; no API key).

Games are saved per season in data_seed/games/{sport}/{season}.json, keyed
by ESPN's game id, so re-running any date just rewrites those games
(idempotent). Dates that fail are logged to data_seed/games/{sport}/
failures.json and retried on the next run that covers them.

  python3 scripts/fetch_sport_games.py daily                  # every sport: yesterday..+7 days
  python3 scripts/fetch_sport_games.py nfl 2026-09-01 2026-10-17
  python3 scripts/fetch_sport_games.py retry                  # dates in failures.json
  python3 scripts/fetch_sport_games.py coverage               # games / line scores per season
  python3 scripts/fetch_sport_games.py ncaab 2026-03-17 2026-04-06 --ncaa-tournament
                                    # only NCAA Tournament games (ESPN's game note
                                    # "NCAA Men's Basketball Championship"; not NIT etc.)

Saved game:
  {"id", "date" (ET), "start" (UTC ISO), "state": pre | in | final |
   postponed | canceled | suspended, "detail" ("Final", "Top 5th", ...),
   "away", "home" (team slugs; "espn-<id>" for teams not in
   data_seed/teams), "away_name", "home_name", "away_score", "home_score",
   "away_ls", "home_ls" (points or runs per period / inning),
   "periods_done", "final", "season", "season_type" (2 regular, 3 post),
   "week", "week_label" (football: ESPN's week number and its calendar
   label, e.g. 6 / "Week 6", or 1 / "Wild Card" in the postseason),
   "conf_game", "neutral", "note", "country" (venue country, e.g. "USA" /
   "England"), "away_rank", "home_rank" (college: the AP / CFP rank ESPN
   shows for the game, i.e. at kickoff; None when unranked), "national_tv"
   (on a national broadcast), "tv" (those networks), "venue" ("Rocket
   Arena, Cleveland, OH"), "tv_any" (the national networks, else the local
   ones: Preview's game lines)}

Football and basketball finals also get "fg_spread" (the home team's
closing full-game spread; negative = home favored), "fg_total" and
"fg_ml" ({away, home} moneylines) from ESPN's game summary (DraftKings
close), fetched once per game, LINES_PER_RUN per sport per run, newest
season first; None when ESPN has no line.

Games saved before a field existed are refetched by date in daily runs
(backfill_fields: up to BACKFILL_DATES dates per sport per run), so new
fields fill in across the season without a manual reload.
"""
import glob
import json
import os
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import date as Date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GAMES_DIR = os.path.join(ROOT, 'data_seed', 'games')
TEAMS_DIR = os.path.join(ROOT, 'data_seed', 'teams')
ET = ZoneInfo('America/New_York')

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sports  # noqa: E402  (franchise moves)

# ESPN path and extra query per sport (college: FBS = group 80, D-I = 50).
SOURCES = {
    'nfl': ('football/nfl', ''),
    'nba': ('basketball/nba', ''),
    'wnba': ('basketball/wnba', ''),
    'mlb': ('baseball/mlb', ''),
    'ncaaf': ('football/college-football', '&groups=80'),
    'ncaab': ('basketball/mens-college-basketball', '&groups=50'),
    'ncaabase': ('baseball/college-baseball', ''),   # College Baseball (Dec 6): every D-I game; pages keep the covered conferences
}
PRO = {'nfl', 'nba', 'wnba', 'mlb'}

STATE = {
    'STATUS_FINAL': 'final', 'STATUS_FINAL_OT': 'final', 'STATUS_FULL_TIME': 'final',
    'STATUS_POSTPONED': 'postponed', 'STATUS_CANCELED': 'canceled', 'STATUS_SUSPENDED': 'suspended',
    'STATUS_DELAYED': 'in', 'STATUS_RAIN_DELAY': 'in', 'STATUS_FORFEIT': 'canceled',
}


def fetch_json(url, tries=3):
    last = None
    for attempt in range(tries):
        try:
            # Python's default User-Agent; ESPN's feed rejects some custom labels.
            with urllib.request.urlopen(url, timeout=30) as resp:
                return json.loads(resp.read().decode('utf-8')), None
        except Exception as e:  # noqa: BLE001 -- report and retry
            last = str(e)
            time.sleep(2 * (attempt + 1))
    return None, last


def load_teams(sport):
    path = os.path.join(TEAMS_DIR, f'{sport}.json')
    if not os.path.exists(path):
        return {}
    with open(path, encoding='utf-8') as f:
        out = {t['espn_id']: t['slug'] for t in json.load(f)['teams']}
    for m in sports.moves(sport):   # a moved team's new ESPN id, if it gets one
        out.update({i: m['team']['slug'] for i in m.get('espn_ids') or []})
    return out


def num(v):
    try:
        f = float(v)
    except (TypeError, ValueError):
        return None
    return int(f) if f.is_integer() else f


def periods_done(sport, state, status, n_played):
    if state == 'final':
        return n_played
    if state != 'in':
        return 0
    period = status.get('period') or 0
    detail = (status.get('type') or {}).get('shortDetail', '')
    # "End 5th" / "End of 1st Quarter" / "Halftime" mean that period is over.
    if detail.startswith('End') or detail.startswith('Halftime'):
        return period
    return max(period - 1, 0)


def week_labels(data):
    """{(season type, week number): label} from a scoreboard's calendar."""
    out = {}
    for lg in data.get('leagues') or []:
        for part in lg.get('calendar') or []:
            if not isinstance(part, dict):
                continue  # non-football calendars are plain date lists
            for entry in part.get('entries') or []:
                try:
                    out[(int(part.get('value')), int(entry.get('value')))] = entry.get('label')
                except (TypeError, ValueError):
                    pass
    return out


def parse_event(sport, ev, team_slugs, labels=None):
    comp = ev['competitions'][0]
    status = comp.get('status') or ev.get('status') or {}
    stype = status.get('type') or {}
    name = stype.get('name', '')
    if name in STATE:
        state = STATE[name]
    else:
        state = {'pre': 'pre', 'in': 'in', 'post': 'final'}.get(stype.get('state'), 'pre')
    if state == 'final' and not stype.get('completed', True):
        state = 'postponed'
    side = {}
    for c in comp['competitors']:
        t = c['team']
        side[c['homeAway']] = {
            'slug': team_slugs.get(t['id'], f"espn-{t['id']}"),
            'name': t.get('displayName') or t.get('name'),
            'known': t['id'] in team_slugs,
            'score': num(c.get('score')) if state in ('in', 'final', 'suspended') else None,
            'ls': [num(x.get('value')) for x in c.get('linescores') or []],
        }
    if 'away' not in side or 'home' not in side:
        return None
    # Pro leagues: skip All-Star and exhibition games against non-league teams.
    if sport in PRO and not (side['away']['known'] and side['home']['known']):
        return None
    season = dict(ev.get('season') or {})
    if sport == 'ncaabase' and season.get('type') in (4, 5, 6):
        # College Baseball (Chris, Dec 7): ESPN files the super regionals (4), the
        # College World Series (5, "world-series") and its finals (6, "championship-series")
        # as their own season types; all postseason
        season['type'] = 3
    if season.get('type') not in (2, 3):  # regular season and postseason only
        return None
    for s in side.values():   # a moved franchise: the new team from its first season (sports.MOVES)
        s['slug'] = sports.franchise_slug(sport, s['slug'], season.get('year'))
    start = ev.get('date') or comp.get('date')
    try:
        local = datetime.fromisoformat(start.replace('Z', '+00:00')).astimezone(ET).date().isoformat()
    except (AttributeError, ValueError):
        return None
    # Periods both teams finished. (MLB: the home team skips the bottom of
    # the 9th when ahead, so its line score can be one inning shorter.)
    n_played = min(len(side['away']['ls']), len(side['home']['ls']))
    notes = [n.get('headline') for n in comp.get('notes') or [] if n.get('headline')]
    week = (ev.get('week') or {}).get('number')
    national = sorted({n for b in comp.get('broadcasts') or [] if b.get('market') == 'national' for n in b.get('names') or []})
    regional = [n for b in comp.get('broadcasts') or [] if b.get('market') != 'national' for n in b.get('names') or []]
    ven = comp.get('venue') or {}
    addr = ven.get('address') or {}
    place = ', '.join(x for x in (addr.get('city'), addr.get('state')) if x)
    ranks = {}
    for c in comp['competitors']:
        r = (c.get('curatedRank') or {}).get('current')
        ranks[c['homeAway']] = r if isinstance(r, int) and 1 <= r <= 25 else None
    return {
        'id': ev['id'],
        'date': local,
        'start': start,
        'state': state,
        'detail': stype.get('shortDetail') or stype.get('detail') or '',
        'away': side['away']['slug'], 'home': side['home']['slug'],
        'away_name': side['away']['name'], 'home_name': side['home']['name'],
        'away_score': side['away']['score'], 'home_score': side['home']['score'],
        'away_ls': side['away']['ls'], 'home_ls': side['home']['ls'],
        'periods_done': periods_done(sport, state, status, n_played),
        'final': state == 'final',
        'season': season.get('year'),
        'season_type': season.get('type'),
        'conf_game': bool(comp.get('conferenceCompetition')),
        'neutral': bool(comp.get('neutralSite')),
        'note': notes[0] if notes else None,
        'week': week,
        'week_label': (labels or {}).get((season.get('type'), week)) if week else None,
        'country': ((comp.get('venue') or {}).get('address') or {}).get('country'),
        'away_rank': ranks.get('away'), 'home_rank': ranks.get('home'),
        'national_tv': bool(national),
        'tv': national,
        'venue': ', '.join(x for x in (ven.get('fullName'), place) if x) or None,
        'tv_any': national or list(dict.fromkeys(regional)),
    }


def season_path(sport, season):
    return os.path.join(GAMES_DIR, sport, f'{season}.json')


def read_json(path, default):
    if os.path.exists(path):
        with open(path, encoding='utf-8') as f:
            return json.load(f)
    return default


def write_json(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(data, f, separators=(',', ':'), ensure_ascii=False, sort_keys=True)
    os.replace(tmp, path)


def fetch_dates(sport, dates, keep=None, verbose=True):
    """Fetch each date; merge into the season files. keep(game) can filter
    (e.g. NCAA Tournament only). Returns (games saved, failed dates)."""
    path, extra = SOURCES[sport]
    team_slugs = load_teams(sport)
    by_season, failed, seen_dates, skipped = {}, {}, set(), []

    def get(d):
        # limit=300: ESPN quietly caps some recent college days at 25 games
        # when asked for more (limit=1000), but returns the full day here.
        url = f'https://site.api.espn.com/apis/site/v2/sports/{path}/scoreboard?dates={d.replace("-", "")}&limit=300{extra}'
        return d, fetch_json(url)

    with ThreadPoolExecutor(max_workers=6) as pool:
        responses = list(pool.map(get, dates))
    for d, (data, err) in responses:
        if data is None:
            failed[d] = err or 'no response'
            if verbose:
                print(f'  {sport} {d}: FAILED ({failed[d]})', file=sys.stderr)
            continue
        seen_dates.add(d)
        labels = week_labels(data)
        for ev in data.get('events') or []:
            try:
                g = parse_event(sport, ev, team_slugs, labels)
            except (KeyError, IndexError, TypeError) as e:
                # A malformed entry (e.g. a game listed with no details) is
                # skipped and logged, not allowed to stop the whole load.
                skipped.append(f"{d} {ev.get('id')}: {e!r}")
                continue
            if g and (keep is None or keep(g)):
                by_season.setdefault(g['season'], {})[g['id']] = g
    if skipped and verbose:
        print(f'  {sport}: skipped {len(skipped)} malformed entries: {"; ".join(skipped[:5])}', file=sys.stderr)
    saved = 0
    for season, games in by_season.items():
        p = season_path(sport, season)
        doc = read_json(p, {'sport': sport, 'season': season, 'games': {}})
        for gid, g in games.items():
            old = doc['games'].get(gid) or {}
            for f in ('fg_spread', 'fg_total', 'fg_ml'):
                if f in old:
                    g[f] = old[f]
        doc['games'].update(games)
        doc['updated'] = datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
        write_json(p, doc)
        saved += len(games)
    # failures log: add new failures, clear dates that now worked
    fpath = os.path.join(GAMES_DIR, sport, 'failures.json')
    log = read_json(fpath, {})
    for d in seen_dates:
        log.pop(d, None)
    log.update(failed)
    if log or os.path.exists(fpath):
        write_json(fpath, dict(sorted(log.items())))
    return saved, sorted(failed)


def date_range(start, end):
    d, e = Date.fromisoformat(start), Date.fromisoformat(end)
    out = []
    while d <= e:
        out.append(d.isoformat())
        d += timedelta(days=1)
    return out


# Saved-game fields added after games were first loaded; a game without
# one has its date refetched (BACKFILL_DATES per sport per run).
NEW_FIELDS = ('country', 'away_rank', 'national_tv')
BACKFILL_DATES = 20


def backfill_dates(sport):
    """Dates in the sport's latest season with a game missing a NEW_FIELDS
    key, oldest first, capped."""
    d = os.path.join(GAMES_DIR, sport)
    seasons = sorted(n for n in os.listdir(d) if n[:4].isdigit()) if os.path.isdir(d) else []
    if not seasons:
        return []
    games = read_json(os.path.join(d, seasons[-1]), {}).get('games', {}).values()
    return sorted({g['date'] for g in games if any(f not in g for f in NEW_FIELDS)})[:BACKFILL_DATES]


LINE_SPORTS = {'nfl': 'football/nfl', 'ncaaf': 'football/college-football', 'nba': 'basketball/nba',
               'wnba': 'basketball/wnba', 'ncaab': 'basketball/mens-college-basketball', 'ncaabase': 'baseball/college-baseball'}
LINES_PER_RUN = 150


def fetch_lines(sport, cap=LINES_PER_RUN):
    """Closing full-game spread / total / moneylines for finals that don't
    have them yet, newest season first."""
    d = os.path.join(GAMES_DIR, sport)
    seasons = sorted((n for n in os.listdir(d) if n[:4].isdigit()), reverse=True) if os.path.isdir(d) else []
    if sport not in LINE_SPORTS or not seasons:
        return 0
    done = 0
    for name in seasons:
        if cap - done <= 0:
            break
        done += _fetch_lines_file(sport, os.path.join(d, name), cap - done)
    return done


def need_ls(sport, g):
    """College baseball: a final without the innings the segments grade (ESPN's
    scoreboard leaves most of them off; the game summary has them)."""
    # off (Chris, Dec 8): College Baseball grades the full game only, so the innings aren't needed
    return False and sport == 'ncaabase' and min(len(g.get('away_ls') or []), len(g.get('home_ls') or [])) < FULL_PERIODS[sport]


def _fetch_lines_file(sport, p, cap):
    doc = read_json(p, {})
    todo = [g for g in doc.get('games', {}).values() if g.get('final') and ('fg_spread' not in g or need_ls(sport, g))]
    if sport == 'ncaabase':   # only games with a covered team (the rest never show)
        todo = [g for g in todo if not (str(g['away']).startswith('espn-') and str(g['home']).startswith('espn-'))]
    todo = todo[:cap]
    if not todo:
        return 0

    def get(g):
        url = f'https://site.api.espn.com/apis/site/v2/sports/{LINE_SPORTS[sport]}/summary?event={g["id"]}'
        return g, fetch_json(url)
    with ThreadPoolExecutor(max_workers=6) as pool:
        results = list(pool.map(get, todo))
    done = 0
    for g, (data, err) in results:
        if data is None:
            continue
        pc = next(iter(data.get('pickcenter') or []), {}) or {}
        g['fg_spread'] = pc.get('spread') if isinstance(pc.get('spread'), (int, float)) else None
        g['fg_total'] = pc.get('overUnder') if isinstance(pc.get('overUnder'), (int, float)) else None
        ml = {s: (pc.get(f'{s}TeamOdds') or {}).get('moneyLine') for s in ('away', 'home')}
        g['fg_ml'] = ml if all(isinstance(v, (int, float)) for v in ml.values()) else None
        if need_ls(sport, g):   # the innings from the summary's header
            comp = next(iter((data.get('header') or {}).get('competitions') or []), {}) or {}
            for c in comp.get('competitors') or []:
                ls = [num(x.get('displayValue', x.get('value'))) for x in c.get('linescores') or []]
                if c.get('homeAway') in ('away', 'home') and ls:
                    g[c['homeAway'] + '_ls'] = ls
            g['periods_done'] = max(g.get('periods_done') or 0, min(len(g.get('away_ls') or []), len(g.get('home_ls') or [])))
        done += 1
    if done:
        write_json(p, doc)
    return done


def team_gaps(sport, season):
    """Games of our teams the scoreboard left off (Dec 7: ESPN's college
    baseball scoreboard lists about half of some 2025 days): every team's
    schedule (regular season and postseason), then each game the season file
    doesn't have, from its summary. Prints what it found. Returns games saved."""
    path, teams = LINE_SPORTS[sport], load_teams(sport)
    p = season_path(sport, season)
    doc = read_json(p, {'sport': sport, 'season': season, 'games': {}})
    have = set(doc['games'])

    def sched(job):
        tid, st = job
        return fetch_json(f'https://site.api.espn.com/apis/site/v2/sports/{path}/teams/{tid}/schedule?season={season}&seasontype={st}')
    with ThreadPoolExecutor(max_workers=6) as pool:
        results = list(pool.map(sched, [(t, st) for t in teams for st in ((2, 3, 4, 5, 6) if sport == 'ncaabase' else (2, 3))]))   # baseball: super regionals, CWS, its finals
    want = sorted({str(ev.get('id')) for data, _ in results for ev in (data or {}).get('events') or []
                   if ev.get('id') and str(ev.get('id')) not in have})
    print(f'{sport} {season}: {sum(1 for d, _ in results if d)} of {len(results)} team schedules, {len(want)} games not in the season file')

    def summ(eid):
        return eid, fetch_json(f'https://site.api.espn.com/apis/site/v2/sports/{path}/summary?event={eid}')
    with ThreadPoolExecutor(max_workers=6) as pool:
        got = list(pool.map(summ, want))
    saved, other, bad = {}, 0, []
    for eid, (data, err) in got:
        h = (data or {}).get('header') or {}
        comp = next(iter(h.get('competitions') or []), None)
        if not comp:
            bad.append(eid)
            continue
        for c in comp.get('competitors') or []:   # the summary's innings carry displayValue
            for x in c.get('linescores') or []:
                x.setdefault('value', x.get('displayValue'))
        ev = {'id': eid, 'date': comp.get('date'), 'competitions': [comp], 'season': h.get('season') or {}}
        try:
            g = parse_event(sport, ev, teams)
        except (KeyError, IndexError, TypeError):
            g = None
        if not g:
            bad.append(eid)
        elif g['season'] != season:
            other += 1
        else:
            saved[eid] = g
    if saved:
        doc['games'].update(saved)
        doc['updated'] = datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
        write_json(p, doc)
    finals = sum(1 for g in saved.values() if g['final'])
    print(f'{sport} {season}: saved {len(saved)} ({finals} final), {other} from another season, {len(bad)} unreadable {bad[:5]}')
    return len(saved)


# Matchups lists every scheduled game this far ahead; lines fill in as books post them
AHEAD_DAYS = 14


def tbd_ahead(sport, today):
    """Any game still to play with a team ESPN hasn't named (its stand-ins: espn--1, espn--2)."""
    t = today.isoformat()
    for path in glob.glob(os.path.join(GAMES_DIR, sport, '[0-9]*.json')):
        for g in (read_json(path, {}).get('games') or {}).values():
            if g.get('date', '') >= t and (str(g.get('away', '')).startswith('espn--') or str(g.get('home', '')).startswith('espn--')):
                return True
    return False


def hours_since(stamp):
    try:
        return (datetime.now(timezone.utc) - datetime.fromisoformat(stamp)).total_seconds() / 3600
    except (TypeError, ValueError):
        return 99


def far_dates(sport, today):
    """The rest of the season past AHEAD_DAYS (through the last day of the
    sport's season_end month), once a day while the sport is in season, so
    Matchups and Odds list every scheduled game (the NFL through the Super
    Bowl); [] once today's pull is done or out of season."""
    import calendar
    sp = sports.BY_KEY.get(sport)
    marker = os.path.join(GAMES_DIR, sport, 'ahead.json')
    if not sp or not sports.in_season(sp, today):
        return []
    done = read_json(marker, {})
    if done.get('day') == today.isoformat() and not (tbd_ahead(sport, today) and hours_since(done.get('at')) >= 1):
        return []   # once a day; hourly while a postseason game ahead still waits on its teams (bowls, Dec 6)
    m = sp.get('season_end') or sp['season_start']
    y = today.year + (1 if m < today.month else 0)
    end = Date(y, m, calendar.monthrange(y, m)[1])
    start = today + timedelta(days=AHEAD_DAYS + 1)
    return date_range(start.isoformat(), end.isoformat()) if start <= end else []


# Sports the 10-minute refresh leaves alone out of season (Dec 6: its copy of
# College Baseball's 2026 file kept overwriting the backfill job's); the
# seasons job fills them. Months: season start..end.
REST_MONTHS = {'ncaabase': (2, 6)}


def resting(sport, today):
    a, b = REST_MONTHS.get(sport, (1, 12))
    return not (a <= today.month <= b)


def daily():
    today = datetime.now(ET).date()
    dates = date_range((today - timedelta(days=1)).isoformat(), (today + timedelta(days=AHEAD_DAYS)).isoformat())
    for sport in SOURCES:
        if resting(sport, today):
            continue
        fails = sorted(read_json(os.path.join(GAMES_DIR, sport, 'failures.json'), {}))
        back = backfill_dates(sport)
        far = far_dates(sport, today)
        if far:
            n, bad = fetch_dates(sport, far, verbose=False)
            if len(bad) < len(far):
                write_json(os.path.join(GAMES_DIR, sport, 'ahead.json'), {'day': today.isoformat(), 'through': far[-1], 'count': n,
                                                                          'at': datetime.now(timezone.utc).isoformat(timespec='seconds')})
            print(f'{sport}: the rest of the season ({far[0]} to {far[-1]}): {n} games' + (f', {len(bad)} dates failed' if bad else ''))
        saved, failed = fetch_dates(sport, sorted(set(dates) | set(fails[-14:]) | set(back)), verbose=False)
        lines = fetch_lines(sport)
        print(f'{sport}: {saved} games' + (f' ({len(back)} older dates refetched for new fields)' if back else '')
              + (f', closing lines for {lines}' if lines else '') + (f', {len(failed)} dates failed' if failed else ''))


# Periods a final needs for every segment to grade (MLB: 5 innings for F5).
FULL_PERIODS = {'nfl': 2, 'ncaaf': 2, 'nba': 2, 'wnba': 2, 'ncaab': 1, 'mlb': 5, 'ncaabase': 5}


def coverage():
    """Per sport and season: games, finals, finals with the line scores the
    segments need, and seasons where that's incomplete (flagged)."""
    for sport in SOURCES:
        d = os.path.join(GAMES_DIR, sport)
        if not os.path.isdir(d):
            print(f'{sport}: no games loaded')
            continue
        for name in sorted(os.listdir(d)):
            if not name[:4].isdigit():
                continue
            games = list(read_json(os.path.join(d, name), {}).get('games', {}).values())
            finals = [g for g in games if g['final']]
            need = FULL_PERIODS[sport]
            full = sum(1 for g in finals if min(len(g['away_ls']), len(g['home_ls'])) >= need)
            pct = 100 * full / len(finals) if finals else 0
            flag = '' if not finals or pct >= 99 else '  <-- missing line scores'
            dates = sorted(g['date'] for g in games)
            print(f'{sport} {name[:-5]}: {len(games)} games ({dates[0]} to {dates[-1]}), {len(finals)} final, '
                  f'{full} with line scores ({pct:.1f}%){flag}')
        fails = read_json(os.path.join(d, 'failures.json'), {})
        if fails:
            print(f'{sport}: {len(fails)} failed dates: {", ".join(sorted(fails)[:10])}')


def main(argv):
    if argv and argv[0] == 'coverage':
        coverage()
    elif not argv or argv[0] == 'daily':
        daily()
    elif argv[0] == 'lines':   # e.g. lines ncaaf 1000
        print(argv[1], fetch_lines(argv[1], int(argv[2]) if len(argv) > 2 else LINES_PER_RUN))
    elif argv[0] == 'gaps':   # e.g. gaps ncaabase 2025: our teams' games the scoreboard missed
        team_gaps(argv[1], int(argv[2]))
    elif argv[0] == 'retry':
        for sport in SOURCES:
            fails = sorted(read_json(os.path.join(GAMES_DIR, sport, 'failures.json'), {}))
            if fails:
                print(sport, fetch_dates(sport, fails))
    else:
        sport, start, end = argv[0], argv[1], argv[2]
        keep = None
        if '--ncaa-tournament' in argv[3:]:
            keep = lambda g: (g.get('note') or '').startswith("NCAA Men's Basketball Championship")
        saved, failed = fetch_dates(sport, date_range(start, end), keep=keep)
        print(f'{sport} {start}..{end}: {saved} games, {len(failed)} failed dates')


if __name__ == '__main__':
    main(sys.argv[1:])
