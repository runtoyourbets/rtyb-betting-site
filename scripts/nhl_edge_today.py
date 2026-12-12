"""
RTYB Edge, tonight's NHL spots (Chris, Dec 11): the three systems that held up in every season of the
xG backtests, for the admin's Edge tab only (Chris picks the ones he likes and writes them up).

  1. Shutout bounce-back: shut out last game on 2.0+ xG -> 1P team total Over 0.5
  2. Hot finishing: scored more than its xG 3+ games straight -> 1P team total Under;
     5+ straight -> team total Under (full game)
  3. 1P moneyline gap: our model's 2-way 1st-period price 5+ points better than the market's

Written to premium/edge/nhl.json (the private repo, never the public site); the Worker's /edge/get
hands it to the admin page. Records: the backtests of Dec 11 (scripts/nhl_edge.py, /tmp work in the
session), at the saved prices.
"""
import json
import os
import sys
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import nhl_edge  # noqa: E402

ROOT = nhl_edge.ROOT
ET = ZoneInfo('America/New_York')
OUT = os.path.join(ROOT, 'premium', 'edge', 'nhl.json')
SYSTEMS = {
    'shutout': {'name': 'Shutout bounce-back', 'rule': 'Shut out last game on 2.0+ xG: 1P team total Over 0.5',
                'record': '2024-25 73-41 +8.5% · 2025-26 63-35 +4.9% · this season 28-10 +18.5%'},
    'hot3': {'name': 'Hot finishing', 'rule': 'Scored more than its xG 3+ games straight: 1P team total Under',
             'record': '2024-25 +2.7% · 2025-26 +3.0% · this season 43-51 +2.8% (Unders at plus prices)'},
    'hot5': {'name': 'Hot finishing, 5 straight', 'rule': 'Scored more than its xG 5+ games straight: team total Under',
             'record': '2024-25 34-28 +7.1% · 2025-26 25-23 +2.4% · this season 17-9 +26.3%'},
    'ml1p': {'name': '1P moneyline gap', 'rule': "Our model's 2-way 1st-period price 5+ points better than the market's",
             'record': '2024-25 +2.2% · 2025-26 +3.8% · this season 86-54 +8.6% (ties push)'},
}
GAP = 0.05


def fmt_price(p):
    return f'+{p}' if p and p > 0 else str(p)


def team_games(xg, team):
    """This season's games for a team, oldest first: [(date, me, opponent)]."""
    out = []
    for g in xg.values():
        if g['season'] != nhl_edge.NOW:
            continue
        if team == g['h']:
            out.append((g['d'], g['home'], g['away'], g['a']))
        elif team == g['a']:
            out.append((g['d'], g['away'], g['home'], g['h']))
    return sorted(out)


def leans(x):
    """Which way a spot leans on each team of its game: +1 for the team, -1 against it."""
    t = x['team']
    other = x['home'] if t == x['away'] else x['away']
    if x['system'] == 'ml1p':
        return {t: 1, other: -1}
    if x['system'] == 'shutout':  # an Over on the team's own total
        return {t: 1}
    return {t: -1}  # hot3 / hot5: an Under on the team's own total


def mark_conflicts(spots):
    """Chris, Dec 12: flag two spots in the same game that pull opposite ways on a team (NJ 1P Under 0.5
    with NJ 1P moneyline). Each gets conflict: the other bets' text, so the Edge tab can warn."""
    for x in spots:
        lx, against = leans(x), []
        for y in spots:
            if y is x or y['game'] != x['game']:
                continue
            ly = leans(y)
            if any(lx[t] * ly[t] < 0 for t in lx if t in ly):
                against.append(y['bet'])
        x['conflict'] = against


def build(now=None):
    now = now or datetime.now(timezone.utc)
    today = now.astimezone(ET).date()
    days = {today.isoformat(), (today + timedelta(days=1)).isoformat()}
    with open(nhl_edge.XG) as f:
        xg = json.load(f)
    with open(os.path.join(ROOT, 'nhl', 'sport.json')) as f:
        doc = json.load(f)
    _, model = nhl_edge.run(want_model=True)
    spots = []
    for d in sorted(days):
        for g in doc['games'].get(d) or []:
            if g.get('state') != 'pre':
                continue
            o1 = (g.get('odds') or {}).get('1p') or {}
            og = (g.get('fo') or {}).get('game') or {}
            base = {'date': d, 'start': g.get('start'), 'game': g.get('id'), 'away': g['away'], 'home': g['home'],
                    'goalies': {'away': (g.get('ag') or {}).get('name'), 'home': (g.get('hg') or {}).get('name'),
                                'confirmed': all((g.get(k) or {}).get('status') == 'confirmed' for k in ('ag', 'hg'))}}

            def add(system, team, bet, line, price, story, model_p=None, market_p=None):
                spots.append(dict(base, system=system, **{k: SYSTEMS[system][k] for k in ('name', 'rule', 'record')},
                                  team=team, bet=bet, line=line, price=price, story=story,
                                  model=round(model_p, 3) if model_p is not None else None,
                                  market=round(market_p, 3) if market_p is not None else None))
            for side, team in (('away', g['away']), ('home', g['home'])):
                past = team_games(xg, team)
                if not past:
                    continue
                last_d, me, op, opp = past[-1]
                tt1 = (o1.get('tt') or {}).get(side) or {}
                ttg = (og.get('tt') or {}).get(side) or {}
                if me.get('g', 0) == 0 and me.get('xg', 0) >= 2.0 and tt1.get('line') == 0.5 and tt1.get('over'):
                    add('shutout', team, f'{team} 1P team total Over 0.5', 0.5, tt1['over'],
                        f"Shut out {int(op.get('g', 0))}-0 by {opp} on {last_d} despite {me['xg']:.1f} xG "
                        f"({me.get('hd', 0):.0f} high-danger chances).")
                run_n = 0
                for _, m_, _, _ in reversed(past):
                    if m_.get('g', 0) > m_.get('xg', 0):
                        run_n += 1
                    else:
                        break
                if run_n >= 3:
                    last = past[-run_n:]
                    gl, xl = sum(x[1].get('g', 0) for x in last), sum(x[1].get('xg', 0) for x in last)
                    story = f'{run_n} straight games scoring above its xG: {int(gl)} goals on {xl:.1f} xG.'
                    if tt1.get('under') and tt1.get('line') is not None:
                        add('hot3', team, f"{team} 1P team total Under {tt1['line']:g}", tt1['line'], tt1['under'], story)
                    if run_n >= 5 and ttg.get('under') and ttg.get('line') is not None:
                        add('hot5', team, f"{team} team total Under {ttg['line']:g}", ttg['line'], ttg['under'], story)
            ml = o1.get('ml') or {}
            if ml.get('away') and ml.get('home'):
                p, la, lh = model(g['away'], g['home'], (g.get('ag') or {}).get('id'), (g.get('hg') or {}).get('id'))
                ma, mh = nhl_edge.novig(ml['away'], ml['home'])
                pa = p[('1p', 'ml2', 'away')]
                for side, team, pm, mk in (('away', g['away'], pa, ma), ('home', g['home'], 1 - pa, mh)):
                    if pm - mk >= GAP:
                        add('ml1p', team, f'{team} 1P moneyline (2-way)', None, ml[side],
                            f"Model {pm:.0%} vs market {mk:.0%}. Expected 1st-period goals "
                            f"{g['away']} {p[('1p', 'tt', 'away')]:.2f} - {g['home']} {p[('1p', 'tt', 'home')]:.2f}.",
                            pm, mk)
    mark_conflicts(spots)
    out = {'generated': now.strftime('%Y-%m-%dT%H:%M:%SZ'), 'systems': SYSTEMS, 'spots': spots}
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, 'w') as f:
        json.dump(out, f, indent=1)
    return out


if __name__ == '__main__':
    r = build()
    for x in r['spots']:
        print(x['date'], x['away'], '@', x['home'], '|', x['name'], '|', x['bet'], fmt_price(x['price']), '|', x['story'])
