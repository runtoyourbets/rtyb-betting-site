"""
The Odds API futures check (Chris, Dec 14: "a futures look into all the sports we're covering... easy SEO wins").
Run by hand from Actions (oddsapi.yml, job "futures"); writes data_feed/oddsapi/futures_probe.json. Nothing on the
site reads it yet.

1. /sports?all=true (free): every sport key The Odds API has, with has_outrights, so we see which futures markets
   exist for our sports (NBA, NHL, NFL, MLB, WNBA, college basketball, college football, college baseball).
2. For each futures key that's active: the outrights odds once (us + us2 regions: 2 credits a key): how many
   books post it, how many teams / players are priced, the favorites, and the market's last update.
BUDGET credits at most.
"""
import json
import os
import sys
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import oddsapi as A  # noqa: E402

BUDGET = 120
OUT = os.path.join(A.OUT_DIR, 'futures_probe.json')
REGIONS = 'us,us2'
# which of The Odds API's groups / keys are ours (matched on the key's start)
OURS = {
    'nba': 'basketball_nba', 'wnba': 'basketball_wnba', 'ncaab': 'basketball_ncaab',
    'nhl': 'icehockey_nhl', 'nfl': 'americanfootball_nfl', 'ncaaf': 'americanfootball_ncaaf',
    'mlb': 'baseball_mlb', 'ncaabase': 'baseball_ncaa',
}


def american(p):
    try:
        p = int(p)
    except (TypeError, ValueError):
        return None
    return p


def main():
    A.BUDGET = BUDGET
    sports = A.call('/sports', {'all': 'true'}, 'all', 0) or []
    out = {'at': datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%MZ'), 'keys': [], 'markets': {}}
    for s in sports:
        k = s.get('key', '')
        ours = next((o for o, pre in OURS.items() if k.startswith(pre)), None)
        if not ours:
            continue
        out['keys'].append({'key': k, 'ours': ours, 'title': s.get('title'), 'description': s.get('description'),
                            'active': s.get('active'), 'has_outrights': s.get('has_outrights')})
    print(f"{len(out['keys'])} keys for our sports:")
    for x in out['keys']:
        print(f"  {x['key']:<45} {x['ours']:<9} outrights={x['has_outrights']} active={x['active']}  {x['title']}")
    for x in out['keys']:
        if not (x['has_outrights'] and x['active']):
            continue
        try:
            data = A.call(f"/sports/{x['key']}/odds", {'regions': REGIONS, 'markets': 'outrights'}, x['key'], 2)
        except Exception as e:   # budget or floor: stop here, keep what we have
            print(f"stopped: {e}")
            break
        if not data:
            out['markets'][x['key']] = {'events': 0}
            continue
        books, prices = set(), {}
        updated = None
        for ev in data:
            for bk in ev.get('bookmakers') or []:
                books.add(bk.get('key'))
                for m in bk.get('markets') or []:
                    updated = max(updated or '', m.get('last_update') or '')
                    for o in m.get('outcomes') or []:
                        p = american(o.get('price'))
                        if p is None:
                            continue
                        prices.setdefault(o.get('name'), []).append(p)
        imp = lambda q: 100 / (q + 100) if q > 0 else -q / (-q + 100)
        best = sorted(((n, max(v)) for n, v in prices.items()), key=lambda t: -imp(t[1]))   # the favorite first (best price per team)
        out['markets'][x['key']] = {'events': len(data), 'event_titles': [ev.get('sport_title') or ev.get('home_team') for ev in data][:5],
                                    'books': sorted(b for b in books if b), 'outcomes': len(prices), 'favorites': best[:10],
                                    'last_update': updated}
        print(f"\n{x['key']}: {len(data)} market(s), {len(books)} books, {len(prices)} priced")
        print('  books:', ', '.join(sorted(b for b in books if b)))
        print('  favorites (best price):', '; '.join(f"{n} {'+' if p > 0 else ''}{p}" for n, p in best[:8]))
    os.makedirs(A.OUT_DIR, exist_ok=True)
    with open(OUT, 'w', encoding='utf-8') as f:
        json.dump(out, f, indent=1, ensure_ascii=False)
    print(f"\nwrote {OUT}; credits used this run: {A._state.get('used')}")


if __name__ == '__main__':
    main()
