"""
The Odds API market check (Chris, Dec 2): which market keys the books list,
per sport and segment, team totals included, for our 7 sports and 3 we may
add (men's college baseball, women's college basketball, CFL). Run by hand
from Actions (oddsapi.yml, job "markets"); writes
data_feed/oddsapi/markets_probe.json. Nothing on the site reads it.

Per sport: a few finished days (historical events at noon UTC, 1 credit),
then for up to EVENTS games each the historical event-markets list 15
minutes before the start (1 credit a game); plus, while the sport has
games coming up, the live event-markets list for the next EVENTS games
(1 credit each). No odds are pulled, only the market keys each book lists.
BUDGET credits at most (oddsapi.py stops before a call would pass it).
"""
import json
import os
import sys
from datetime import date, datetime, time, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import oddsapi as A  # noqa: E402

BUDGET = 400
EVENTS = 5
OUT = os.path.join(A.OUT_DIR, 'markets_probe.json')
REGIONS = 'us,us2'

# sport -> (API key, finished days to sample, ET)
SPORTS = {
    'nhl': ('icehockey_nhl', ['2026-01-15', '2026-11-14']),
    'nba': ('basketball_nba', ['2026-01-15', '2026-11-14']),
    'ncaab': ('basketball_ncaab', ['2026-01-17', '2026-11-14']),
    'nfl': ('americanfootball_nfl', ['2025-11-16', '2026-11-15']),
    'ncaaf': ('americanfootball_ncaaf', ['2025-11-15', '2026-11-14']),
    'mlb': ('baseball_mlb', ['2025-06-20', '2026-06-20']),
    'wnba': ('basketball_wnba', ['2025-06-20', '2026-06-20']),
    'ncaa_baseball': ('baseball_ncaa', ['2025-04-12', '2025-06-14', '2026-04-11', '2026-05-16']),
    'wncaab': ('basketball_wncaab', ['2025-01-19', '2026-01-18', '2026-11-15']),
    'cfl': ('americanfootball_cfl', ['2025-08-08', '2025-10-24', '2026-08-07']),
}


def hist_events(key, sport, day):
    d = date.fromisoformat(day)
    start = datetime.combine(d, time(0, 0), tzinfo=A.ET)
    snap = A.call(f'/historical/sports/{key}/events',
                  {'date': A.iso(datetime.combine(d, time(12), tzinfo=timezone.utc)),
                   'commenceTimeFrom': A.iso(start), 'commenceTimeTo': A.iso(start + timedelta(days=1))}, sport, 1) or {}
    return snap.get('data') or []


def hist_markets(key, sport, e):
    at = A.before(A.parse(e['commence_time']), 15)
    data = A.call(f'/historical/sports/{key}/events/{e["id"]}/markets', {'date': A.iso(at), 'regions': REGIONS}, sport, 1) or {}
    return {b['key']: [m['key'] for m in b.get('markets') or []] for b in (data.get('data') or {}).get('bookmakers') or []}


def live_markets(key, sport, e):
    data = A.call(f'/sports/{key}/events/{e["id"]}/markets', {'regions': REGIONS}, sport, 1) or {}
    return {b['key']: [m['key'] for m in b.get('markets') or []] for b in data.get('bookmakers') or []}


def spread(evs, n):
    """n games spread over the day's slate."""
    evs = sorted((e for e in evs if e.get('commence_time')), key=lambda e: e['commence_time'])
    if len(evs) <= n:
        return evs
    step = len(evs) / n
    return [evs[int(i * step)] for i in range(n)]


def add(out, books):
    """Count, per market key, the games any book listed it for and which books."""
    out['games'] += 1
    seen = set()
    for book, keys in books.items():
        for k in keys:
            m = out['markets'].setdefault(k, {'games': 0, 'books': []})
            if book not in m['books']:
                m['books'].append(book)
            seen.add(k)
    for k in seen:
        out['markets'][k]['games'] += 1


def main():
    A.BUDGET = BUDGET
    doc = {'generated': datetime.now(timezone.utc).isoformat(timespec='seconds'), 'budget': BUDGET,
           'regions': REGIONS, 'sports': {}, 'stopped': None}
    try:
        for sport, (key, days) in SPORTS.items():
            s = doc['sports'][sport] = {'key': key, 'history': {'games': 0, 'markets': {}, 'days': {}},
                                        'live': {'games': 0, 'markets': {}}}
            for day in days:
                evs = hist_events(key, sport, day)
                pick = spread(evs, EVENTS)
                s['history']['days'][day] = {'events': len(evs), 'checked': len(pick)}
                for e in pick:
                    add(s['history'], hist_markets(key, sport, e))
            now = datetime.now(timezone.utc)
            up = A.call(f'/sports/{key}/events', {'commenceTimeFrom': A.iso(now), 'commenceTimeTo': A.iso(now + timedelta(days=4))}, sport, 0) or []
            for e in spread(up, EVENTS):
                add(s['live'], live_markets(key, sport, e))
            print(f'{sport}: {s["history"]["games"]} past games, {s["live"]["games"]} upcoming, {A.used()} credits used')
    except (A.BudgetExceeded, A.BelowFloor) as e:
        doc['stopped'] = str(e)
        print(f'stopped: {e}')
    doc['credits_used'], doc['credits_remaining'] = A.used(), A.remaining()
    os.makedirs(A.OUT_DIR, exist_ok=True)
    with open(OUT, 'w', encoding='utf-8') as f:
        json.dump(doc, f, indent=1, sort_keys=True)
    print(f'markets probe: {A.used()} credits used; wrote {os.path.relpath(OUT, A.ROOT)}')


if __name__ == '__main__':
    main()
