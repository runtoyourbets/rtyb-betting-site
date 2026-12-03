"""
College baseball games with odds, per team (Chris, Dec 2): for every day of
the 2026 season (Feb 13 - Jun 23), which games had a moneyline posted and by
how many books, so we can count per team how often odds were posted. Run by
hand from Actions (oddsapi.yml, job "baseball-teams"); writes
data_feed/oddsapi/baseball_teams.json. Nothing on the site reads it.

Per day: the historical moneyline snapshot of the whole slate (us and us2
books, 20 credits) at 14:00, 19:00 and 23:00 UTC. A game counts when any
book lists it in a snapshot taken before its start; its books are the union
over the snapshots. BUDGET credits at most.
"""
import json
import os
import sys
from collections import defaultdict
from datetime import date, datetime, time, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import oddsapi as A  # noqa: E402

BUDGET = 9000
KEY = 'baseball_ncaa'
REGIONS = 'us,us2'
FIRST, LAST = date(2026, 2, 13), date(2026, 6, 23)
SNAPS = (14, 19, 23)   # UTC hours
OUT = os.path.join(A.OUT_DIR, 'baseball_teams.json')


def snapshot(at):
    data = A.call(f'/historical/sports/{KEY}/odds', {'date': A.iso(at), 'regions': REGIONS, 'markets': 'h2h'},
                  'ncaa_baseball', 20) or {}
    return data.get('data') or []


def main():
    A.BUDGET = BUDGET
    games = {}
    stopped = None
    try:
        d = FIRST
        while d <= LAST:
            for h in SNAPS:
                at = datetime.combine(d, time(h), tzinfo=timezone.utc)
                for e in snapshot(at):
                    start = A.parse(e['commence_time'])
                    if start <= at:
                        continue
                    books = {b['key'] for b in e.get('bookmakers') or []}
                    if not books:
                        continue
                    g = games.setdefault(e['id'], {'away': e.get('away_team'), 'home': e.get('home_team'),
                                                   'start': e['commence_time'], 'books': set()})
                    g['books'] |= books
            print(f'{d}: {len(games)} games so far, {A.used()} credits used')
            d += timedelta(days=1)
    except (A.BudgetExceeded, A.BelowFloor) as e:
        stopped = str(e)
        print(f'stopped: {e}')
    teams = defaultdict(lambda: {'games': 0, 'home': 0, 'away': 0, 'books': 0, 'first': None, 'last': None})
    for g in games.values():
        day = A.parse(g['start']).astimezone(A.ET).date().isoformat()
        for side in ('home', 'away'):
            t = teams[g[side]]
            t['games'] += 1
            t[side] += 1
            t['books'] += len(g['books'])
            t['first'] = min(t['first'] or day, day)
            t['last'] = max(t['last'] or day, day)
    for t in teams.values():
        t['avg_books'] = round(t.pop('books') / t['games'], 1)
    doc = {'generated': datetime.now(timezone.utc).isoformat(timespec='seconds'), 'budget': BUDGET,
           'regions': REGIONS, 'season': [FIRST.isoformat(), LAST.isoformat()], 'snapshots_utc': SNAPS,
           'stopped': stopped, 'credits_used': A.used(), 'credits_remaining': A.remaining(),
           'teams': dict(sorted(teams.items(), key=lambda kv: (-kv[1]['games'], kv[0]))),
           'games': sorted(({**g, 'books': sorted(g['books'])} for g in games.values()), key=lambda g: g['start'])}
    os.makedirs(A.OUT_DIR, exist_ok=True)
    with open(OUT, 'w', encoding='utf-8') as f:
        json.dump(doc, f, indent=1)
    print(f'baseball teams: {len(games)} games, {len(teams)} teams, {A.used()} credits used')


if __name__ == '__main__':
    main()
