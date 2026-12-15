"""
Futures odds (Chris, Dec 14: "a futures look into all the sports we're covering... easy SEO wins").
The Odds API's outrights markets for our sports (oddsapi_futures_probe.py found them): every book's price
on every team, every 6 hours, 2 credits a sport a pull (us + us2), about 40 credits a day for five sports.

Writes data_feed/futures/{sport}.json:
  {key, title, updated, books: {book key: title}, prices: {team name: {book key: price}},
   open: {team name: best price the first time we saw it}, daily: {YYYY-MM-DD: {team name: best price}} (60 days)}
Run every refresh (refresh.yml); it fetches only when the saved file is 6+ hours old (or FUTURES_FORCE=1).
A sport's key that isn't active (MLB's World Series in the winter) is skipped.

ESPN backup (Chris, Dec 14): where The Odds API has no prices (WNBA and the College World Series aren't in it; MLB's
World Series is inactive in the winter), ESPN's futures feed (DraftKings' prices, free, no key) fills the same file,
every 6 hours, `source: "espn"`. The Odds API takes over whenever it has prices. Neither: content/futures/manual/.
"""
import re
import urllib.request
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


ESPN = {'mlb': ('baseball', 'mlb'), 'wnba': ('basketball', 'wnba'), 'ncaabase': ('baseball', 'college-baseball')}


def _get(url):
    # Python's default User-Agent, like fetch_sport_games (ESPN's feed rejects some custom labels)
    with urllib.request.urlopen(url, timeout=30) as resp:
        return json.loads(resp.read().decode('utf-8'))


def espn_prices(sport, now):
    """({team name: price}, title) from ESPN's championship futures (DraftKings), or ({}, None)."""
    grp, lg = ESPN[sport]
    for yr in (now.year + 1, now.year):
        try:
            doc = _get(f'https://sports.core.api.espn.com/v2/sports/{grp}/leagues/{lg}/seasons/{yr}/futures?limit=50')
        except Exception:
            continue
        item = next((i for i in doc.get('items') or [] if re.search(r'winner', i.get('name') or '', re.I)
                     and not re.search(r'mvp|cy young|conference|league -', i.get('name') or '', re.I)), None)
        if not item:
            continue
        fut = next(iter(item.get('futures') or []), {})
        books = fut.get('books') or []
        if not books:
            continue
        teams = {}
        try:
            td = _get(f'https://site.api.espn.com/apis/site/v2/sports/{grp}/{lg}/teams?limit=1000')
            for t in td['sports'][0]['leagues'][0]['teams']:
                teams[str(t['team']['id'])] = t['team'].get('displayName') or t['team'].get('name')
        except Exception:
            pass
        out = {}
        for b in books:
            m = re.search(r'/teams/(\d+)', ((b.get('team') or {}).get('$ref')) or '')
            try:
                price = int(str(b.get('value')).replace('+', ''))
            except ValueError:
                continue
            if m and teams.get(m.group(1)):
                out[teams[m.group(1)]] = price
        if out:
            return out, ' '.join((item.get('name') or '').split())
    return {}, None


def fetch_espn(sport, now):
    prev = load(sport) or {}
    if prev.get('prices') and prev.get('source') != 'espn':
        return False   # The Odds API has prices: they win
    got, title = espn_prices(sport, now)
    stamp = now.strftime('%Y-%m-%dT%H:%M:%SZ')
    os.makedirs(OUT, exist_ok=True)
    if not got:
        if prev.get('source') == 'espn':
            prev['updated'] = stamp
            with open(path(sport), 'w', encoding='utf-8') as f:
                json.dump(prev, f, ensure_ascii=False, separators=(',', ':'))
        return False
    prices = {t: {'draftkings': p} for t, p in got.items()}
    open_ = dict(prev.get('open') or {})
    for t, p in got.items():
        open_.setdefault(t, p)
    daily = dict(prev.get('daily') or {})
    daily[now.astimezone(ET).date().isoformat()] = got
    keep = sorted(daily)[-60:]
    doc = {'key': prev.get('key') or KEYS.get(sport), 'source': 'espn', 'title': title, 'updated': stamp,
           'books': {'draftkings': 'DraftKings'}, 'prices': prices, 'open': open_,
           'opened': prev.get('opened') or now.strftime('%Y-%m-%d'), 'daily': {d: daily[d] for d in keep}}
    with open(path(sport), 'w', encoding='utf-8') as f:
        json.dump(doc, f, ensure_ascii=False, separators=(',', ':'))
    print(f'futures: {sport} {len(prices)} teams from ESPN (DraftKings)')
    return True


def main():
    now = datetime.now(timezone.utc)
    A.BUDGET = BUDGET
    todo = [(s, k) for s, k in KEYS.items() if due(s, now)]
    espn_due = [s for s in ESPN if s not in KEYS and due(s, now)]
    if not todo and not espn_due:
        print('futures: none due')
        return
    for s, k in todo:
        try:
            if not fetch(s, k, now):
                print(f'futures: {s} ({k}) has no odds right now')
        except Exception as e:   # budget, floor or a bad answer: keep the saved file
            print(f'futures: {s} skipped ({e})')
    for s in [s for s, _ in todo if s in ESPN] + espn_due:   # the backup where the feed has nothing
        try:
            if not fetch_espn(s, now):
                print(f'futures: {s} nothing new from ESPN')
        except Exception as e:
            print(f'futures: {s} ESPN skipped ({e})')


if __name__ == '__main__':
    main()
