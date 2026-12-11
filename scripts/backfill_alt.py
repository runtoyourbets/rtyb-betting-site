"""
Alternate lines for the RTYB Edge parlay backtest (Chris, Dec 11: "backtest team totals with
alternate totals, then parlays"; credits approved). Every finished NHL game of the three kept
seasons: the alternate team totals and alternate game totals, full game and 1st period, from The
Odds API's history, 5 minutes before the start (never a live price), one region of US books.

  data_feed/oddsapi/alt/nhl_{season}.json   {game key: {snap, books: {book: {market: [[team or
                                             Over / Under name, point, price], ...]}}} | "no line" | "unmatched"}

Cost: a day's events 1 credit, then 10 x the markets returned per game (4 markets: 40). About 3,150
games: ~130,000 credits. Resumable (a game is never asked twice), stops at the budget or 5h30m.

  python3 scripts/backfill_alt.py [--budget 200000]
"""
import argparse
import json
import os
import sys
import time
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import backfill_oddsapi as B  # noqa: E402
import oddsapi as A  # noqa: E402

OUT = os.path.join(A.ROOT, 'data_feed', 'oddsapi', 'alt')
MARKETS = ['alternate_team_totals', 'alternate_totals', 'alternate_team_totals_p1', 'alternate_totals_p1']
BOOKS = ('draftkings', 'fanduel', 'betmgm', 'betrivers', 'williamhill_us', 'espnbet', 'fanatics', 'hardrockbet', 'ballybet')
STOP_AFTER = 5.5 * 3600


def path_of(season):
    return os.path.join(OUT, f'nhl_{season}.json')


def load(season):
    try:
        with open(path_of(season)) as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def save(season, doc):
    os.makedirs(OUT, exist_ok=True)
    with open(path_of(season), 'w') as f:
        json.dump(doc, f, separators=(',', ':'))


def rows(bookmakers):
    out = {}
    for b in bookmakers or []:
        for m in b.get('markets') or []:
            if m.get('key') in MARKETS:
                out.setdefault(b['key'], {})[m['key']] = [[o.get('description') or '', o.get('name'), o.get('point'), o.get('price')]
                                                        for o in m.get('outcomes') or []]
    return out


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument('--budget', type=int, default=200000)
    args = ap.parse_args(argv)
    A.BUDGET, A.JOB = args.budget, 'alt-lines'
    t0 = time.time()
    seasons = B.seasons_for('nhl')
    today = datetime.now(A.ET).date().isoformat()
    try:
        for which in ('this', 'last', 'third'):
            if which not in seasons:
                continue
            season, games = seasons[which]
            doc = load(season)
            days = {}
            for g in games:
                key = f"{g['date']}|{g['away']}|{g['home']}"
                if g['date'] < today and key not in doc:
                    days.setdefault(g['date'], []).append(g)
            print(f"nhl {season}: {sum(len(v) for v in days.values())} games on {len(days)} days to ask "
                  f"(at most {len(days) + 40 * sum(len(v) for v in days.values()):,} credits)")
            for day in sorted(days, reverse=True):
                if time.time() - t0 > STOP_AFTER:
                    print('time limit; the next run resumes')
                    return 0
                start = datetime.fromisoformat(day).replace(tzinfo=A.ET)
                snap = A.historical_events('nhl', datetime.fromisoformat(day).replace(hour=14, tzinfo=timezone.utc),
                                           start, start + timedelta(days=1)) or {}
                pairs, _ = A.match('nhl', snap.get('data') or [], days[day])
                matched = set()
                for e, g, flipped in pairs:
                    key = f"{g['date']}|{g['away']}|{g['home']}"
                    matched.add(key)
                    resp = A.historical_event_odds('nhl', e['id'], A.before(A.parse(e['commence_time']), 5), MARKETS, BOOKS) or {}
                    if resp.get('timestamp') and not B.pregame(resp['timestamp'], e):
                        resp = {}
                    r = rows((resp.get('data') or {}).get('bookmakers'))
                    doc[key] = {'snap': resp.get('timestamp'), 'flipped': flipped,
                                'teams': [e.get('away_team'), e.get('home_team')], 'books': r} if r else 'no line'
                for g in days[day]:
                    key = f"{g['date']}|{g['away']}|{g['home']}"
                    if key not in matched:
                        doc[key] = 'unmatched'
                save(season, doc)
            print(f'nhl {season}: done, {sum(1 for v in doc.values() if isinstance(v, dict))} games with alt lines')
    except (A.BudgetExceeded, A.BelowFloor) as e:
        print(f'stopped: {e}')
    finally:
        print(f'{A.used():,} credits used, {A.remaining()} remaining')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
