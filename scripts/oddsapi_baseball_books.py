"""
College baseball books check (Chris, Dec 2): how many books posted lines on
college baseball games, February to May 2026, mostly March. Run by hand from
Actions (oddsapi.yml, job "baseball-books"); writes
data_feed/oddsapi/baseball_books.json. Nothing on the site reads it.

Per sample day: the historical events list at noon UTC (1 credit), then for
up to EVENTS games spread over the slate the historical event-markets list
15 minutes before the start (1 credit a game). No odds are pulled, only
which books list which markets. BUDGET credits at most.
"""
import json
import os
import sys
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import oddsapi as A  # noqa: E402
from oddsapi_markets_probe import REGIONS, hist_events, spread  # noqa: E402

BUDGET = 150
EVENTS = 10
KEY = 'baseball_ncaa'
OUT = os.path.join(A.OUT_DIR, 'baseball_books.json')
# Saturdays (big slates) plus a Tuesday and a Friday in March
DAYS = ['2026-02-21', '2026-03-07', '2026-03-10', '2026-03-14', '2026-03-20', '2026-03-21', '2026-03-28',
        '2026-04-18', '2026-05-16']


def game_books(e):
    at = A.before(A.parse(e['commence_time']), 15)
    data = A.call(f'/historical/sports/{KEY}/events/{e["id"]}/markets', {'date': A.iso(at), 'regions': REGIONS},
                  'ncaa_baseball', 1) or {}
    return {b['key']: sorted(m['key'] for m in b.get('markets') or [])
            for b in (data.get('data') or {}).get('bookmakers') or []}


def main():
    A.BUDGET = BUDGET
    doc = {'generated': datetime.now(timezone.utc).isoformat(timespec='seconds'), 'budget': BUDGET,
           'regions': REGIONS, 'days': {}, 'stopped': None}
    try:
        for day in DAYS:
            evs = hist_events(KEY, 'ncaa_baseball', day)
            games = []
            for e in spread(evs, EVENTS):
                books = game_books(e)
                games.append({'away': e.get('away_team'), 'home': e.get('home_team'),
                              'start': e.get('commence_time'), 'books': books})
            doc['days'][day] = {'events': len(evs), 'games': games}
            counts = [len(g['books']) for g in games]
            print(f'{day}: {len(evs)} games listed, books per checked game {counts}, {A.used()} credits used')
    except (A.BudgetExceeded, A.BelowFloor) as e:
        doc['stopped'] = str(e)
        print(f'stopped: {e}')
    doc['credits_used'], doc['credits_remaining'] = A.used(), A.remaining()
    os.makedirs(A.OUT_DIR, exist_ok=True)
    with open(OUT, 'w', encoding='utf-8') as f:
        json.dump(doc, f, indent=1, sort_keys=True)
    print(f'baseball books: {A.used()} credits used; wrote {os.path.relpath(OUT, A.ROOT)}')


if __name__ == '__main__':
    main()
