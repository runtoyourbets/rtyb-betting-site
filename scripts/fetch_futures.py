"""
Futures odds (Chris, Dec 14: "a futures look into all the sports we're covering... easy SEO wins").
The Odds API's outrights markets for our sports (oddsapi_futures_probe.py found them): every book's price
on every team, every 6 hours, 2 credits a sport a pull (us + us2), about 40 credits a day for five sports.

Writes data_feed/futures/{sport}.json:
  {key, title, updated, books: {book key: title}, prices: {team name: {book key: price}},
   open: {team name: best price the first time we saw it}, daily: {YYYY-MM-DD: {team name: best price}} (60 days)}
Run every refresh (refresh.yml); it fetches only when the saved file is 6+ hours old (or FUTURES_FORCE=1).
A sport's key that isn't active (MLB's World Series in the winter) is skipped.
"""
import json
import os
import sys
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import oddsapi as A  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'data_feed', 'futures')
EVERY = timedelta(hours=6)
ET = ZoneInfo('America/New_York')
REGIONS = 'us,us2'
BUDGET = 40
KEYS = {   # our sport -> The Odds API's outrights key
    'nfl': 'americanfootball_nfl_super_bowl_winner',
    'nba': 'basketball_nba_championship_winner',
    'nhl': 'icehockey_nhl_championship_winner',
    'mlb': 'baseball_mlb_world_series_winner',
    'ncaab': 'basketball_ncaab_championship_winner',
    'ncaaf': 'americanfootball_ncaaf_championship_winner',
}


def path(sport):
    return os.path.join(OUT, sport + '.json')


def load(sport):
    try:
        with open(path(sport), encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def best(prices):
    """{team: best (highest) American price across the books}."""
    return {t: max(v.values()) for t, v in prices.items() if v}


def due(sport, now):
    if os.environ.get('FUTURES_FORCE') == '1':
        return True
    doc = load(sport)
    if not doc or not doc.get('updated'):
        return True
    try:
        last = datetime.fromisoformat(doc['updated'].replace('Z', '+00:00'))
    except ValueError:
        return True
    return now - last >= EVERY


def fetch(sport, key, now):
    data = A.call(f'/sports/{key}/odds', {'regions': REGIONS, 'markets': 'outrights'}, key, 2)
    prev = load(sport) or {}
    if not data:   # not offered right now: stamp the check so the next try waits 6 hours; the saved prices stay
        os.makedirs(OUT, exist_ok=True)
        with open(path(sport), 'w', encoding='utf-8') as f:
            json.dump(dict(prev, key=key, updated=now.strftime('%Y-%m-%dT%H:%M:%SZ')), f, ensure_ascii=False, separators=(',', ':'))
        return False
    books, prices, title = {}, {}, None
    for ev in data:
        title = title or ev.get('sport_title')
        for bk in ev.get('bookmakers') or []:
            books[bk.get('key')] = bk.get('title') or bk.get('key')
            for m in bk.get('markets') or []:
                for o in m.get('outcomes') or []:
                    try:
                        p = int(o.get('price'))
                    except (TypeError, ValueError):
                        continue
                    prices.setdefault(o.get('name'), {})[bk.get('key')] = p
    if not prices:
        return False
    b = best(prices)
    open_ = dict(prev.get('open') or {})
    for t, p in b.items():
        open_.setdefault(t, p)
    daily = dict(prev.get('daily') or {})
    daily[now.astimezone(ET).date().isoformat()] = b
    keep = sorted(daily)[-60:]
    doc = {'key': key, 'title': title, 'updated': now.strftime('%Y-%m-%dT%H:%M:%SZ'), 'books': books,
           'prices': prices, 'open': open_, 'opened': prev.get('opened') or now.strftime('%Y-%m-%d'),
           'daily': {d: daily[d] for d in keep}}
    os.makedirs(OUT, exist_ok=True)
    with open(path(sport), 'w', encoding='utf-8') as f:
        json.dump(doc, f, ensure_ascii=False, separators=(',', ':'))
    print(f'futures: {sport} {len(prices)} teams, {len(books)} books')
    return True


def main():
    now = datetime.now(timezone.utc)
    A.BUDGET = BUDGET
    todo = [(s, k) for s, k in KEYS.items() if due(s, now)]
    if not todo:
        print('futures: none due')
        return
    for s, k in todo:
        try:
            if not fetch(s, k, now):
                print(f'futures: {s} ({k}) has no odds right now')
        except Exception as e:   # budget, floor or a bad answer: keep the saved file
            print(f'futures: {s} skipped ({e})')


if __name__ == '__main__':
    main()
