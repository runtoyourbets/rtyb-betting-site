"""
Run It Back's late-game moments and players (Chris, Dec 15): ESPN's game summary for every final with a line,
yesterday and the day before, in basketball and football.

  data_feed/pbp/{sport}/{date}.json  {"games": {espn id: {
      "pre2": [away, home]           the score with 2:00 left in regulation (null: no plays),
      "late": [[period, "1:23", away, home, "text"], ...]   every score from then on (overtime too),
      "h2": {...}                    what happened after halftime (second_half_facts.py),
      "leaders": [{"side": "away"|"home", "name": "Jalen Brunson", "stat": "points", "value": "38"}, ...]}}}

Only games still missing are asked (one call each, no API key). Hockey's goals come from the NHL in the same step
(nhl_pbp.night: the big shot file is saved around midday, hours after Run It Back is written); College Baseball has no clock.
Runs in the refresh (ESPN isn't reachable from Claude's workspace).
"""
import json
import os
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import second_half_facts  # noqa: E402
import sports  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'data_feed', 'pbp')
PATHS = {'nba': 'basketball/nba', 'wnba': 'basketball/wnba', 'ncaab': 'basketball/mens-college-basketball',
         'nfl': 'football/nfl', 'ncaaf': 'football/college-football'}
REG = {'ncaab': 2}            # regulation periods (halves); the rest play 4 quarters
LATE = 120                    # the final 2:00
BACK, BACK_UNTIL, BACK_MAX = '2026-12-20', '2027-01-06', 120   # the nights ESPN refused (Dec 20-31), caught up a few games a run: Live Betting's right side / wrong side grades
STATS = {'basketball': ['points'], 'football': ['passingYards', 'rushingYards', 'receivingYards']}


def fetch(url):
    try:
        # Python's default User-Agent, like fetch_sport_games: ESPN's feed rejects our custom label (403 on every game, Dec 13-31)
        with urllib.request.urlopen(url, timeout=20) as r:
            return json.loads(r.read().decode('utf-8'))
    except Exception as e:   # noqa: BLE001 - one game's failure never stops the rest
        print(f'pbp: {url}: {e}', file=sys.stderr)
        return None


def secs(clock):
    try:
        s = str((clock or {}).get('displayValue') if isinstance(clock, dict) else clock or '')
        if ':' in s:
            m, x = s.split(':')
            return int(m) * 60 + float(x)
        return float(s or 0)
    except (TypeError, ValueError):
        return 0.0


def num(x):
    try:
        return int(x)
    except (TypeError, ValueError):
        return None


def summarize(sport, data):
    """The pieces Run It Back uses from one ESPN summary."""
    reg = REG.get(sport, 4)
    kind = PATHS[sport].split('/')[0]
    plays = data.get('plays') if kind == 'basketball' else data.get('scoringPlays')
    plays = plays or []
    pre2, late = None, []
    for p in plays:
        per = ((p.get('period') or {}).get('number')) or 0
        a, h = num(p.get('awayScore')), num(p.get('homeScore'))
        if a is None or h is None:
            continue
        t = secs(p.get('clock'))
        is_late = per > reg or (per == reg and t <= LATE)
        if not is_late:
            pre2 = [a, h]
        elif kind == 'football' or p.get('scoringPlay'):
            clock = (p.get('clock') or {}).get('displayValue') if isinstance(p.get('clock'), dict) else ''
            late.append([per, clock or '', a, h, str(p.get('text') or '')[:160]])
    if pre2 is None and late:
        pre2 = [0, 0]
    side_of = {}
    comp = next(iter((data.get('header') or {}).get('competitions') or []), {}) or {}
    for c in comp.get('competitors') or []:
        t = c.get('team') or {}
        for k in (str(t.get('id') or ''), str(t.get('abbreviation') or '')):
            if k:
                side_of[k] = c.get('homeAway')
    leaders = []
    for team in data.get('leaders') or []:
        t = team.get('team') or {}
        side = side_of.get(str(t.get('id') or '')) or side_of.get(str(t.get('abbreviation') or ''))
        for cat in team.get('leaders') or []:
            if cat.get('name') not in STATS[kind]:
                continue
            top = next(iter(cat.get('leaders') or []), None)
            if top and side:
                leaders.append({'side': side, 'name': ((top.get('athlete') or {}).get('displayName') or '').strip(),
                                'stat': cat.get('name'), 'value': str(top.get('displayValue') or '')})
    try:   # after halftime: shooting, turnovers, red zone, called back (Live Betting's notes, Jan 2)
        h2 = second_half_facts.facts(sport, data, side_of)
    except Exception as e:   # noqa: BLE001
        print(f'pbp: 2nd half facts: {e!r}', file=sys.stderr)
        h2 = {}
    return {'pre2': pre2, 'late': late, 'leaders': [x for x in leaders if x['name']], 'h2': h2}


def lined_finals(sport, day):
    """ESPN ids of the day's finals with a closing full-game line (the games the site shows)."""
    sp = sports.BY_KEY[sport]
    path = os.path.join(ROOT, sp['slug'], 'data.json')
    try:
        doc = json.load(open(path, encoding='utf-8'))
    except (OSError, ValueError):
        return []
    return [str(g['id']) for g in (doc.get('games') or {}).get(day) or []
            if g.get('state') == 'final' and ((g.get('fo') or {}).get('game')) and g.get('id')]


def run(days=None):
    from zoneinfo import ZoneInfo
    today = datetime.now(ZoneInfo('America/New_York')).date()
    days, asked = days or [(today - timedelta(days=i)).isoformat() for i in (1, 2)], bool(days)
    every, left = list(days), BACK_MAX
    if not asked and today.isoformat() <= BACK_UNTIL:
        d = today - timedelta(days=3)
        while d.isoformat() >= BACK:
            every.append(d.isoformat())
            d -= timedelta(days=1)
    total = 0
    for sport in PATHS:
        if sport not in {s['key'] for s in sports.SPORTS if s.get('launched')}:
            continue
        for day in every:
            ids = lined_finals(sport, day)
            if not ids:
                continue
            path = os.path.join(OUT, sport, f'{day}.json')
            try:
                doc = json.load(open(path, encoding='utf-8'))
            except (OSError, ValueError):
                doc = {'games': {}}
            todo = [i for i in ids if 'h2' not in (doc['games'].get(i) or {})]
            if day not in days:
                todo = todo[:max(left, 0)]
                left -= len(todo)
            if not todo:
                continue
            with ThreadPoolExecutor(max_workers=6) as pool:
                got = list(pool.map(lambda i: (i, fetch(f'https://site.api.espn.com/apis/site/v2/sports/{PATHS[sport]}/summary?event={i}')), todo))
            for i, data in got:
                if data:
                    try:
                        doc['games'][i] = summarize(sport, data)
                        total += 1
                    except Exception as e:   # noqa: BLE001
                        print(f'pbp: {sport} {i}: {e}', file=sys.stderr)
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, 'w', encoding='utf-8') as f:
                json.dump(doc, f, separators=(',', ':'))
    print(f'pbp: {total} games')
    try:
        import nhl_pbp
        nhl_pbp.night(days)
    except Exception as e:   # noqa: BLE001 - never stops the rest
        print(f'pbp: nhl: {e}', file=sys.stderr)


if __name__ == '__main__':
    run(sys.argv[1:] or None)
