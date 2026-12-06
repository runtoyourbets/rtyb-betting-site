"""
CFL scores source probe (Dec 6): which free source has CFL schedules and
quarter-by-quarter scores for 2024-2026? ESPN's CFL feed stopped after 2023.
Prints what each source returns (status, games, a sample with its periods);
never prints a key. Run from Actions (.github/workflows/seasons.yml, cfl-probe).
"""
import json
import os
import urllib.error
import urllib.request

UA = {'User-Agent': 'Mozilla/5.0 (rtyb probe)', 'Accept': 'application/json'}


def get(url, label):
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30) as r:
            body = r.read()
            if body[:2] == b'\x1f\x8b':
                import gzip
                body = gzip.decompress(body)
            print(f'{label}: HTTP {r.status}, {len(body):,} bytes')
            try:
                return json.loads(body)
            except ValueError:
                print(f'  not JSON: {body[:200]!r}')
                return None
    except urllib.error.HTTPError as e:
        print(f'{label}: HTTP {e.code}')
    except Exception as e:   # noqa: BLE001
        print(f'{label}: {type(e).__name__}')
    return None


def sgo():
    key = os.environ.get('SPORTSGAMEODDS_API_KEY')
    if not key:
        print('SportsGameOdds: no key in this run')
        return
    for start, end in (('2025-08-01', '2025-08-20'), ('2024-08-01', '2024-08-20'), ('2026-08-01', '2026-08-20')):
        d = get(f'https://api.sportsgameodds.com/v2/events?leagueID=CFL&startsAfter={start}&startsBefore={end}&limit=20&apiKey={key}',
                f'SportsGameOdds CFL {start}..{end}')
        ev = (d or {}).get('data') or []
        print(f'  events: {len(ev)}')
        for e in ev[:2]:
            res = e.get('results') or {}
            print('  sample:', json.dumps({'teams': {s: ((e.get("teams") or {}).get(s) or {}).get('names') for s in ('away', 'home')},
                                           'status': (e.get('status') or {}).get('finalized'),
                                           'result_periods': sorted(res)[:12],
                                           'q1': {k: v.get('points') for k, v in (res.get('1q') or {}).items() if isinstance(v, dict)}})[:600])


def page(url, label):
    """An HTML page: its size, every API-looking URL in it and the text around score words."""
    import re
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': UA['User-Agent']}), timeout=30) as r:
            body = r.read()
    except Exception as e:   # noqa: BLE001
        print(f'{label}: {type(e).__name__} {getattr(e, "code", "")}')
        return
    if body[:2] == b'\x1f\x8b':
        import gzip
        body = gzip.decompress(body)
    t = body.decode('utf-8', 'replace')
    print(f'{label}: {len(t):,} chars')
    urls = sorted(set(re.findall(r'https?://[\w.-]+(?:/[\w./?=&%-]*)?', t)))
    print('  urls:', [u for u in urls if any(w in u for w in ('api', 'json', 'feed', 'stats', 'game'))][:40])
    for w in ('linescore', 'lineScore', 'quarter', 'Quarter', 'periodScores', '"q1"', 'Q1', '1st', 'scoresByPeriod', 'period', 'fixture'):
        i = t.find(w)
        if i >= 0:
            print(f'  [{w}]', t[max(0, i - 200):i + 400].replace('\n', ' '))


def main():
    for u in ('https://stats.cfl.ca/modules/game-summary?fixture_id=6500', 'https://stats.cfl.ca/modules/boxscore?fixture_id=6500',
              'https://stats.cfl.ca/modules/scoring-summary?fixture_id=6500', 'https://stats.cfl.ca/modules/linescore?fixture_id=6500',
              'https://stats.cfl.ca/modules/team-stats?fixture_id=6500', 'https://stats.cfl.ca/modules/two-rosters?fixture_id=6500',
              'https://stats.cfl.ca/game/6500', 'https://stats.cfl.ca/games/6500', 'https://stats.cfl.ca/fixtures/6500',
              'https://stats.cfl.ca/schedule?season=2025', 'https://stats.cfl.ca/'):
        page(u, u.split('cfl.ca')[1])
    sgo()
    get('https://api.cfl.ca/v1/games/2025', 'api.cfl.ca (no key)')
    for y in (2024, 2025, 2026):
        d = get(f'https://www.cfl.ca/wp-json/cfl/v1/schedule?season={y}', f'cfl.ca wp-json schedule {y}')
        if d:
            print('  ', json.dumps(d)[:400])
    d = get('https://cflscoreboard.cfl.ca/json/scoreboard/rounds.json', 'cflscoreboard rounds.json')
    if d:
        print('  ', json.dumps(d)[:1500])
        def walk(o, path='', depth=0):
            if depth > 3:
                return
            if isinstance(o, dict):
                print('   key', path, list(o)[:20])
                for k, v in list(o.items())[:3]:
                    walk(v, path + '/' + str(k), depth + 1)
            elif isinstance(o, list) and o:
                print('   list', path, len(o))
                walk(o[0], path + '[0]', depth + 1)
        walk(d)
    for u in ('https://cflscoreboard.cfl.ca/json/scoreboard/tournament/13419665.json',
              'https://cflscoreboard.cfl.ca/json/tournament/13419665.json',
              'https://cflscoreboard.cfl.ca/json/scoreboard/tournaments/13419665.json',
              'https://cflscoreboard.cfl.ca/json/scoreboard/game/6582.json',
              'https://cflscoreboard.cfl.ca/json/game/13419665.json',
              'https://cflscoreboard.cfl.ca/json/scoreboard/13419665.json',
              'https://cflscoreboard.cfl.ca/json/scoreboard/rounds.json?season=2025&year=2025',
              'https://cflscoreboard.cfl.ca/json/scoreboard/rounds-2025.json',
              'https://www.cfl.ca/games/6582/',
              'https://cflscoreboard.cfl.ca/json/scoreboard/rounds.json?season=2024',
              'https://cflscoreboard.cfl.ca/json/scoreboard/2024/rounds.json',
              'https://cflscoreboard.cfl.ca/json/scoreboard/rounds/2024.json',
              'https://cflscoreboard.cfl.ca/json/scoreboard/season.json',
              'https://cflscoreboard.cfl.ca/json/scoreboard/games.json'):
        x = get(u, u.split('cfl.ca')[1])
        if x:
            t = json.dumps(x)
            print('  ', t[:800])
            for w in ('period', 'quarter', 'linescore', 'Q1', 'scores'):
                i = t.find(w)
                if i >= 0:
                    print(f'   [{w}]', t[max(0, i - 100):i + 300])
    d = get('https://site.api.espn.com/apis/site/v2/sports/football/cfl/scoreboard?dates=20250816', 'ESPN CFL 2025-08-16')
    print('  events:', len((d or {}).get('events') or []))


if __name__ == '__main__':
    main()
