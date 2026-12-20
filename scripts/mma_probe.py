"""
UFC market check (Chris, Dec 20): the two markets he'd track, "inside the distance" (the fight
does / doesn't go to a decision) and total rounds (mostly 2.5), from both feeds we have keys for:

  - SportsGameOdds (env SPORTSGAMEODDS_API_KEY): leagueID UFC, every oddID on the next card's fights,
    grouped by stat / period / bet type, with how many books price each and a sample price
  - The Odds API (env ODDS_API_KEY): mma_mixed_martial_arts h2h + totals for us,us2 (about 4 credits),
    and the market keys each book lists on the first 3 fights (/events/{id}/markets)

Writes data_feed/oddsapi/mma_probe.json. Keys are never printed (errors print the exception only).
"""
import collections
import json
import os
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone

OUT = 'data_feed/oddsapi/mma_probe.json'
SGO = os.environ.get('SPORTSGAMEODDS_API_KEY', '').strip()
TOA = os.environ.get('ODDS_API_KEY', '').strip()


def get(url):
    try:
        req = urllib.request.Request(url, headers={'User-Agent': 'rtyb-probe/1.0'})
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.loads(r.read().decode('utf-8')), dict(r.headers)
    except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError) as e:
        print(f'WARN: request failed: {e}', file=sys.stderr)
        return None, {}


def sgo():
    if not SGO:
        return {'error': 'no SPORTSGAMEODDS_API_KEY'}
    out = {'leagues': {}}
    for league in ('UFC', 'MMA'):
        data, _ = get(f'https://api.sportsgameodds.com/v2/events?apiKey={SGO}&leagueID={league}&oddsAvailable=true&limit=30')
        if not data:
            out['leagues'][league] = {'error': 'no answer'}
            continue
        events = data.get('data') or []
        kinds = collections.defaultdict(lambda: {'fights': 0, 'books': set(), 'sample': None})
        fights = []
        for ev in events:
            teams = ev.get('teams') or ev.get('players') or {}
            names = []
            for side in ('home', 'away'):
                t = teams.get(side) or {}
                names.append(((t.get('names') or {}).get('long')) or t.get('teamID') or t.get('playerID') or '?')
            start = (ev.get('status') or {}).get('startsAt') or ev.get('startsAt')
            fights.append({'fight': ' vs '.join(names), 'start': start})
            seen = set()
            for odd_id, odd in (ev.get('odds') or {}).items():
                parts = odd_id.split('-')
                kind = '-'.join([parts[0], parts[2] if len(parts) > 2 else '', parts[3] if len(parts) > 3 else '']) if len(parts) >= 4 else odd_id
                k = kinds[kind]
                if kind not in seen:
                    k['fights'] += 1
                    seen.add(kind)
                for b in (odd.get('byBookmaker') or {}):
                    k['books'].add(b)
                if not k['sample']:
                    k['sample'] = {'oddID': odd_id, 'line': odd.get('bookOverUnder') or odd.get('fairOverUnder') or odd.get('bookSpread'),
                                   'price': odd.get('bookOdds') or odd.get('fairOdds'), 'market': odd.get('marketName')}
        out['leagues'][league] = {
            'fights': fights[:30],
            'kinds': {k: {'fights': v['fights'], 'books': sorted(v['books']), 'sample': v['sample']}
                      for k, v in sorted(kinds.items(), key=lambda x: -x[1]['fights'])}}
    return out


def toa():
    if not TOA:
        return {'error': 'no ODDS_API_KEY'}
    base = 'https://api.the-odds-api.com/v4/sports/mma_mixed_martial_arts'
    data, h = get(f'{base}/odds?apiKey={TOA}&regions=us,us2&markets=h2h,totals&oddsFormat=american')
    out = {'credits_last': h.get('x-requests-last') or h.get('X-Requests-Last'), 'fights': []}
    for ev in (data or [])[:40]:
        row = {'fight': f"{ev.get('away_team')} vs {ev.get('home_team')}", 'start': ev.get('commence_time'), 'h2h_books': 0, 'totals': []}
        for b in ev.get('bookmakers') or []:
            for m in b.get('markets') or []:
                if m['key'] == 'h2h':
                    row['h2h_books'] += 1
                elif m['key'] == 'totals':
                    for o in m.get('outcomes') or []:
                        row['totals'].append([b['key'], o.get('name'), o.get('point'), o.get('price')])
        out['fights'].append(row)
    keys = collections.defaultdict(set)
    for ev in (data or [])[:3]:
        mk, _ = get(f"{base}/events/{ev['id']}/markets?apiKey={TOA}&regions=us,us2")
        for b in (mk or {}).get('bookmakers') or []:
            for m in b.get('markets') or []:
                keys[m['key']].add(b['key'])
    out['market_keys'] = {k: sorted(v) for k, v in sorted(keys.items())}
    return out


def main():
    doc = {'generated': datetime.now(timezone.utc).isoformat(timespec='minutes'), 'sportsgameodds': sgo(), 'theoddsapi': toa()}
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, 'w', encoding='utf-8') as f:
        json.dump(doc, f, indent=1)
    print(f'wrote {OUT}')


if __name__ == '__main__':
    main()
