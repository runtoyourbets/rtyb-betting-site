"""
NHL starting goalies from Daily Faceoff (Chris, Dec 13): the league names its
starters only at puck drop, hours after the beat reporters confirm them.
Every refresh reads dailyfaceoff.com/starting-goalies/{date} for today and
tomorrow (ET) and saves each team's goalie and Daily Faceoff's status:

  data_feed/starters/dfo_goalies.json
  {fetched, days: {date: [{away, home, start, ag: {name, status, news, src}, hg: {...}}]}}

status: "confirmed" (Confirmed), "likely" (Likely), "projected" (no word yet).
Team codes are ours (ANH, LA, NJ, SJ, TB). nhl_sport.expected_goalies reads
it: the league's box score first, then the admin's Goalies tab, then this,
then the team's last starter. A failed fetch keeps the last file.
"""
import json
import os
import re
import sys
import urllib.request
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'data_feed', 'starters', 'dfo_goalies.json')
URL = 'https://www.dailyfaceoff.com/starting-goalies/{day}'
ET = ZoneInfo('America/New_York')
CODES = {'ANA': 'ANH', 'TBL': 'TB', 'SJS': 'SJ', 'LAK': 'LA', 'NJD': 'NJ'}   # theirs -> ours
STATUS = {'confirmed': 'confirmed', 'likely': 'likely'}
NEXT_RE = re.compile(r'<script id="__NEXT_DATA__" type="application/json">(.*?)</script>', re.S)


def code(x):
    x = (x or '').upper()
    return CODES.get(x, x)


def parse(html):
    """[{away, home, start, ag, hg}] from the page's __NEXT_DATA__."""
    m = NEXT_RE.search(html or '')
    if not m:
        return []
    data = (((json.loads(m.group(1)).get('props') or {}).get('pageProps') or {}).get('data')) or []
    out = []
    for g in data:
        row = {'away': code(g.get('awayTeamAbbreviation')), 'home': code(g.get('homeTeamAbbreviation')),
               'start': g.get('dateGmt')}
        for side, k in (('away', 'ag'), ('home', 'hg')):
            name = (g.get(f'{side}GoalieName') or '').strip()
            if not name:
                continue
            st = (g.get(f'{side}NewsStrengthName') or '').strip().lower()
            row[k] = {'name': name, 'status': STATUS.get(st, 'projected'),
                      'news': (g.get(f'{side}NewsDetails') or '').strip()[:200] or None,
                      'src': (g.get(f'{side}NewsSourceName') or '').strip() or None}
        if row['away'] and row['home']:
            out.append(row)
    return out


def fetch(day):
    req = urllib.request.Request(URL.format(day=day), headers={
        'User-Agent': 'Mozilla/5.0 (compatible; RunToYourBets/1.0; +https://runtoyourbets.com)',
        'Accept': 'text/html'})
    with urllib.request.urlopen(req, timeout=20) as r:
        return r.read().decode('utf-8', 'replace')


def main():
    today = datetime.now(timezone.utc).astimezone(ET).date()
    try:
        with open(OUT, encoding='utf-8') as f:
            old = json.load(f) or {}
    except (OSError, ValueError):
        old = {}
    days = {}
    for d in (today, today + timedelta(days=1)):
        key = d.isoformat()
        try:
            rows = parse(fetch(key))
        except Exception as e:   # never stops the refresh: keep what we had for that day
            print(f'Daily Faceoff {key}: {e}')
            rows = None
        if rows is None or (not rows and (old.get('days') or {}).get(key)):
            rows = (old.get('days') or {}).get(key) or []
        days[key] = rows
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, 'w', encoding='utf-8') as f:
        json.dump({'fetched': datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%MZ'), 'days': days}, f, indent=1)
    n = sum(1 for rows in days.values() for g in rows for k in ('ag', 'hg') if (g.get(k) or {}).get('status') == 'confirmed')
    print(f"Daily Faceoff goalies: {sum(len(r) for r in days.values())} games, {n} confirmed")


if __name__ == '__main__':
    sys.exit(main())
