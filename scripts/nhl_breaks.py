"""NHL prices inside each intermission of finished games (Chris, Dec 26: "can we do it for nhl live bets?";
admin only, the backtest behind NHL in the 2nd Half tab). The saved live_p1 lines can't grade it: they
were taken about 35 minutes after the listed start, often before the 1st period ended, so a late goal
would look like a better number.

The league's play-by-play report prints each period's end on the clock ("Period End- Local time: 7:46
EST"). Each break is asked for WAIT minutes after that: the live game's moneyline and total plus the
next period's (80 credits a game, two breaks). Every book's row is kept with its last_update, so a price
the book stopped moving before the period ended can be dropped.

-> data_feed/oddsapi/nhl_breaks/{season end year}.json {games: {id: {ends, b1, b2}}}. Resumable.
Run: python3 scripts/nhl_breaks.py --max-credits 50000 [--season last] [--limit 3] [--commit]
"""
import argparse
import json
import os
import re
import urllib.request
from datetime import datetime, timedelta, timezone

import backfill_oddsapi as B
import oddsapi as A

WAIT = 6
OUT = os.path.join(A.OUT_DIR, 'nhl_breaks')
TZ = {'EST': -5, 'EDT': -4, 'CST': -6, 'CDT': -5, 'MST': -7, 'MDT': -6, 'PST': -8, 'PDT': -7}
END = re.compile(r'Period End-?\s*Local time:\s*(\d{1,2}):(\d{2})\s*([A-Z]{3})')
BREAKS = {'b1': ('h2h', 'totals', 'h2h_p2', 'totals_p2'), 'b2': ('h2h', 'totals', 'h2h_p3', 'totals_p3')}
# last season grades only the angles this season's test turned up (Chris, Dec 26; 40 credits a game), fixed before
# the pull: the moneyline after the 1st 1+ point better than fair; a team that won its last four 2nd periods (ties
# skipped) in the next 2nd; the live game Under after the 2nd 2+ points better than fair; the 3rd period Under 2.5
# when tied or within one.
CONFIRM = {'b1': ('h2h', 'h2h_p2'), 'b2': ('totals', 'totals_p3')}


def period_ends(html, start):
    """[UTC end of the 1st, 2nd, ...] from the report; start: the game's UTC start (picks AM or PM and the day)."""
    out, after = [], start
    for h, m, tz in END.findall(re.sub(r'&nbsp;|\s+', ' ', html)):
        if tz not in TZ:
            return out
        zone = timezone(timedelta(hours=TZ[tz]))
        t = after.astimezone(zone).replace(hour=int(h) % 12, minute=int(m), second=0, microsecond=0)
        while t < after:
            t += timedelta(hours=12)
        if t - after > timedelta(hours=3):
            return out
        out.append(t.astimezone(timezone.utc))
        after = t
    return out


def report(gid):
    season, num = int(gid[:4]), gid[4:]
    url = f'https://www.nhl.com/scores/htmlreports/{season}{season + 1}/PL{num}.HTM'
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 (rtyb)'})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode('utf-8', 'replace')


def rows(data, away, home):
    """{market: {book: {away, home | line, over, under, at}}} from an event's bookmakers."""
    out = {}
    for b in (data or {}).get('bookmakers') or []:
        for m in b.get('markets') or []:
            o = {x.get('name'): x for x in m.get('outcomes') or []}
            if m['key'].startswith('h2h') and away in o and home in o:
                row = {'away': o[away]['price'], 'home': o[home]['price']}
            elif m['key'].startswith('totals') and 'Over' in o and 'Under' in o:
                row = {'line': o['Over'].get('point'), 'over': o['Over']['price'], 'under': o['Under']['price']}
            else:
                continue
            out.setdefault(m['key'], {})[b['key']] = dict(row, at=m.get('last_update') or b.get('last_update'))
    return out


def finals(which='this'):
    with open(os.path.join(A.ROOT, 'nhl', 'history-games.json' if which == 'last' else 'sport.json'), encoding='utf-8') as f:
        got = {}

        def walk(o):
            if isinstance(o, dict):
                if 'als' in o and 'away' in o and o.get('state') == 'final' and not o.get('post'):
                    got[str(o['id'])] = o
                else:
                    for v in o.values():
                        walk(v)
            elif isinstance(o, list):
                for v in o:
                    walk(v)
        walk(json.load(f))
    return got


def tt_probe():
    """Do books post live team totals at the 1st intermission? (Chris, Dec 26: about 100 credits.) Three games of the
    last saved night, printed and saved to nhl_breaks/tt_probe.json; 91 credits."""
    A.BUDGET = 100
    files = sorted(f for f in os.listdir(OUT) if re.fullmatch(r'\d{4}\.json', f))
    with open(os.path.join(OUT, files[-1]), encoding='utf-8') as f:
        saved = json.load(f)['games']
    games = {k: g for k, g in finals().items() if k in saved}
    night = max(A.parse(g['start']).astimezone(A.ET).date().isoformat() for g in games.values())
    ours = [{'id': k, 'away': g['away'], 'home': g['home'], 'start': g['start']} for k, g in sorted(games.items())
            if A.parse(g['start']).astimezone(A.ET).date().isoformat() == night]
    start = datetime.fromisoformat(night).replace(tzinfo=A.ET)
    snap = A.historical_events('nhl', start + timedelta(hours=10), start, start + timedelta(days=1)) or {}
    out = {}
    for e, g, _ in A.match('nhl', snap.get('data') or [], ours)[0][:3]:
        end = A.parse(saved[g['id']]['ends'][0])
        resp = A.historical_event_odds('nhl', e['id'], end + timedelta(minutes=WAIT),
                                       ['team_totals', 'alternate_team_totals', 'team_totals_p2']) or {}
        out[g['id']] = {'away': g['away'], 'home': g['home'], 'end1': A.iso(end), 'seen': resp.get('timestamp'),
                        'books': (resp.get('data') or {}).get('bookmakers') or []}
    with open(os.path.join(OUT, 'tt_probe.json'), 'w', encoding='utf-8') as f:
        json.dump(out, f, separators=(',', ':'))
    print('tt_probe:', night, len(out), 'games', A.used(), 'credits')
    B.git_push()


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--max-credits', type=int, default=0)
    p.add_argument('--tt-probe', action='store_true')
    p.add_argument('--season', choices=['this', 'last'], default='this')
    p.add_argument('--limit', type=int, default=0)
    p.add_argument('--commit', action='store_true')
    a = p.parse_args()
    if a.tt_probe:
        return tt_probe()
    A.BUDGET = a.max_credits
    games, breaks = finals(a.season), CONFIRM if a.season == 'last' else BREAKS
    season = max(int(g[:4]) for g in games) + 1
    games = {k: g for k, g in games.items() if int(k[:4]) == season - 1}
    path = os.path.join(OUT, f'{season}.json')
    os.makedirs(OUT, exist_ok=True)
    try:
        with open(path, encoding='utf-8') as f:
            saved = json.load(f)
    except (OSError, ValueError):
        saved = {'games': {}}
    days, n = {}, 0
    for k, g in sorted(games.items(), key=lambda x: x[1]['start']):
        if k not in saved['games']:
            days.setdefault(A.parse(g['start']).astimezone(A.ET).date().isoformat(), []).append((k, g))

    def save(push=False):
        with open(path, 'w', encoding='utf-8') as f:
            json.dump(saved, f, separators=(',', ':'), sort_keys=True)
        if push and a.commit:
            B.git_push()
    try:
        for i, (day, todo) in enumerate(sorted(days.items(), reverse=bool(a.limit))):
            start = datetime.fromisoformat(day).replace(tzinfo=A.ET)
            snap = A.historical_events('nhl', start + timedelta(hours=10), start, start + timedelta(days=1)) or {}
            ours = [{'id': k, 'away': g['away'], 'home': g['home'], 'start': g['start']} for k, g in todo]
            for e, g, flipped in A.match('nhl', snap.get('data') or [], ours)[0]:
                try:
                    ends = period_ends(report(g['id']), A.parse(g['start']))
                except OSError as err:
                    print(g['id'], 'report failed', err)
                    continue
                if len(ends) < 2 or flipped:
                    print(g['id'], 'no period times', len(ends))
                    continue
                rec = {'away': g['away'], 'home': g['home'], 'ends': [A.iso(t) for t in ends[:2]]}
                for j, (b, markets) in enumerate(breaks.items()):
                    resp = A.historical_event_odds('nhl', e['id'], ends[j] + timedelta(minutes=WAIT), list(markets)) or {}
                    rec[b] = dict(rows(resp.get('data'), e['away_team'], e['home_team']), seen=resp.get('timestamp'))
                saved['games'][g['id']] = rec
                n += 1
                if a.limit:
                    print(json.dumps(rec)[:3000])
                if a.limit and n >= a.limit:
                    return
            save(push=i % 15 == 14)
    except (A.BudgetExceeded, A.BelowFloor) as err:
        print('stopped:', err)
    finally:
        save(push=True)
        print(f'nhl_breaks: {n} games this run, {len(saved["games"])} saved, {A.used()} credits, {A.remaining()} left')


if __name__ == '__main__':
    main()
