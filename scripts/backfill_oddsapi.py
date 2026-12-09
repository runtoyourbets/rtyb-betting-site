"""
The Odds API backfill (step 2 of 3): closing lines for every finished game
we have scores for, this season and last, where the Unabated feed has no
book rows (market by market; a market only the admin saved still gets its
book rows here, and the admin's line stays the graded one). Run by hand from Actions (the
"oddsapi-backfill" job, .github/workflows/oddsapi.yml).

Per sport, per game day (newest first):
- historical_events at 14:00 UTC for the ET day (1 credit); each event is
  matched to our game on the ET date and both teams (oddsapi.match).
  Unmatched events go to the report, never guessed.
- The full game (segment "game", every sport): one bulk
  /historical/sports/{sport}/odds snapshot (h2h, spreads, totals) per start
  time, 5 minutes before it, covers every game starting then (30 credits).
  A game is taken only from its own start time's snapshot, and only if that
  snapshot is before its start; one the bulk pass misses gets the full-game
  markets in its own historical_event_odds call (5 minutes before its start).
- The first segments: historical_event_odds per game, 5 minutes before its
  start, with only the markets still missing (10 x markets returned).
- The closing line per market by fetch_odds_unabated.best_of (spread / total:
  the line most books post, the best price at it; moneyline, 3-way, BTTS,
  NRFI / YRFI: the best price per side), so these grade like the live ones.
  Each line keeps `books` (how many books posted it): NHL 1P BTTS is saved
  even from one book (FanDuel), and the count shows which grades rest on it.

Writes data_feed/oddsapi/history/{sport}/{season}.json:
  {"games": {"date|away|home": {date, away, home, start, source: "oddsapi",
     snapshot, game_snapshot (the full-game line's), segments: {seg: {market: line}},
     books: {seg: {market: {book: row}}}}}}
and data_feed/oddsapi/backfill_state.json (every game done, or tried and
empty, is skipped by the next run; unmatched games are tried again; --retry-game
clears the games with no full-game line, --retry-missing the games still missing
a market no source has book rows for) and data_feed/oddsapi/backfill_report.json
(the last run's report, with the API's names for events that matched no game). sport_build.merge_odds and build_site.py
read the history files under admin and Unabated.

--second-half: the 2nd half lines of past games (NHL: the full game's line
after the 1st), asked at the typical time to the break (see BREAK_AT below).

Budget: --max-credits per run (oddsapi.py stops before a call would pass it)
and oddsapi.py's 250,000 floor. Prints an estimate before the first paid call
and stops if it's over 1,500,000. Stops cleanly at 5h30m; with --commit it
commits and pushes the files every 30 minutes and at the end.
"""
import argparse
import glob
import os
import subprocess
import sys
import time
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import oddsapi as A  # noqa: E402
import sports  # noqa: E402
from fetch_odds_unabated import best_of, read_json, write_json  # noqa: E402

HIST_DIR = os.path.join(A.OUT_DIR, 'history')
STATE = os.path.join(A.OUT_DIR, 'backfill_state.json')
REPORT = os.path.join(A.OUT_DIR, 'backfill_report.json')   # the last run's report per sport and season
ORDER = ['nhl', 'nba', 'ncaab', 'nfl', 'ncaaf', 'mlb', 'wnba', 'ncaabase']
MAX_ESTIMATE = 1_500_000
INDOOR = ('nba', 'wnba', 'ncaab', 'nhl')
EVENT_HOURS = {'ncaabase': (14, 17, 20, 23)}
ODDS_HOURS = {'ncaabase': (14, 19, 23)}   # moneyline snapshots whose events fill_day joins too   # the snapshots (UTC) whose events fill_day joins
MOVED = ('mlb', 'ncaabase')   # rainouts and suspended games: an event can sit a day or two from ours (fill_day)   # no weather delays: the game starts by ESPN's time
LATE = 15   # minutes after ESPN's start: an indoor game's snapshot this late is in-play
BIG_ML = ('nba', 'nhl', 'nfl', 'wnba')
PICKEM = 130   # a full-game ML with both sides plus is a pick'em up to +130 a side   # a full-game ML of 1000+ (or both sides plus) here is flagged
TIME_LIMIT = 5.5 * 3600
COMMIT_EVERY = 30 * 60
NHL_FINAL = ('FINAL', 'OFF')


# ------------------------------------------------------------ our games
def nhl_season_start():
    import periods
    return periods.SEASON_START


def seasons_for(sport):
    """{'this': (season, games), 'last': (season, games)}; games: [{date, away, home, start}]
    finished with a score. NHL: build_site.py's schedule (this season) and
    the 2025-26 archive; the rest: data_seed/games/{sport}/{season}.json."""
    out = {}
    if sport == 'nhl':
        start = nhl_season_start()
        sched = read_json(os.path.join(A.ROOT, 'schedule_data.json'), {}).get('games') or {}
        this = [{'date': d, 'away': g['away'], 'home': g['home'], 'start': g.get('startTimeUTC')}
                for d, gs in sched.items() if d >= start for g in gs
                if g.get('state') in NHL_FINAL and g.get('awayFinal') is not None]
        last = [{'date': g['date'], 'away': g['away'], 'home': g['home'], 'start': g.get('startTimeUTC')}
                for g in read_json(os.path.join(A.ROOT, 'data_seed', 'nhl_2025_26_games.json'), [])
                if g.get('awayFinal') is not None]
        year = int(start[:4]) + 1
        out['this'] = (year, this)
        out['last'] = (year - 1, last)
        # the season before last (Dec 6: three seasons kept), its own archive
        third = [{'date': g['date'], 'away': g['away'], 'home': g['home'], 'start': g.get('startTimeUTC')}
                 for g in read_json(os.path.join(A.ROOT, 'data_seed', f'nhl_{year - 3}_{str(year - 2)[2:]}_games.json'), [])
                 if g.get('awayFinal') is not None]
        if third:
            out['third'] = (year - 2, third)
        return out
    d = os.path.join(A.ROOT, 'data_seed', 'games', sport)
    years = sorted(int(n[:4]) for n in os.listdir(d) if n[:4].isdigit() and n.endswith('.json')) if os.path.isdir(d) else []
    league = None
    if sport in sports.COLLEGE:   # games involving a Division I / FBS team
        league = sports.league_slugs(sport, read_json(os.path.join(A.ROOT, 'data_seed', 'teams', sport + '.json'), {}).get('teams') or [])
    # this season, last season and the one before (Dec 6: three seasons kept)
    for which, year in (('this', years[-1] if years else None), ('last', years[-2] if len(years) > 1 else None),
                        ('third', years[-3] if len(years) > 2 else None)):
        if year is None:
            continue
        doc = read_json(os.path.join(d, f'{year}.json'), {})
        games = [{'date': g['date'], 'away': g['away'], 'home': g['home'], 'start': g.get('start'),
                  'away_name': g.get('away_name'), 'home_name': g.get('home_name')}
                 for g in (doc.get('games') or {}).values()
                 if g.get('season_type') in (2, 3) and g.get('final') and g.get('away_score') is not None
                 and (league is None or g['away'] in league or g['home'] in league)]
        out[which] = (year, games)
    return out


def have(sport):
    """{game key: {seg: {markets}}} that already have book rows on the Odds
    page: the Unabated feed (live and its history) and, for the NHL, the
    schedule's odds. The admin's saved lines don't count: they're one price
    with no books behind them, so the backfill fetches the book rows for
    those games too (the admin's line stays the graded one)."""
    out = {}

    def add(key, seg, market):
        out.setdefault(key, {}).setdefault(seg, set()).add(market)
    if sport == 'nhl':
        sched = read_json(os.path.join(A.ROOT, 'schedule_data.json'), {}).get('games') or {}
        for d, gs in sched.items():
            for g in gs:
                o, key = g.get('odds') or {}, f"{d}|{g['away']}|{g['home']}"
                if (o.get('ml') or {}).get(g['away']) is not None:
                    add(key, '1p', 'ml')
                if (o.get('totals') or {}).get('1.5'):
                    add(key, '1p', 'total')
                if o.get('ml3'):
                    add(key, '1p', 'ml3')
                if o.get('btts_yes') is not None:
                    add(key, '1p', 'btts')
        return out
    doc = read_json(os.path.join(A.ROOT, 'data_feed', 'unabated', f'{sport}.json'), {})
    for key, g in (doc.get('games') or {}).items():
        for seg, markets in ((g or {}).get('segments') or {}).items():
            for m, v in (markets or {}).items():
                if v is not None:
                    add(key, seg, m)
    for path in glob.glob(os.path.join(A.ROOT, 'data_feed', 'unabated', 'history', sport, '*.json')):
        day = os.path.basename(path)[:-5]
        for teams, g in (read_json(path, {}).get('games') or {}).items():
            for seg, markets in ((g or {}).get('close') or {}).items():
                for m, by in (markets or {}).items():
                    if by:
                        add(f'{day}|{teams}', seg, m)
    return out


def wanted(sport):
    """[(seg, market, api key)]: the first segments, then the full game."""
    return [(seg, m, k) for seg, ms in A.MARKETS[sport].items() for m, k in ms.items()] + [('game', m, k) for m, k in A.GAME.items()]


# ------------------------------------------------------------ closing lines
def _prob(p):
    return 100 / (p + 100) if p > 0 else -p / (-p + 100)


def book_row(market, api_key, outcomes, away_name, home_name):
    """One book's market as a fetch_odds_unabated.best_of row, or None."""
    price = {}
    for o in outcomes or []:
        if o.get('price') is None:
            return None
    if market in ('ml', 'ml3'):
        for o in outcomes:
            side = 'away' if o['name'] == away_name else 'home' if o['name'] == home_name else 'draw' if o['name'] == 'Draw' else None
            if side is None:
                return None
            price[side] = {'price': int(o['price'])}
        need = {'away', 'home', 'draw'} if market == 'ml3' else {'away', 'home'}
        return price if set(price) == need else None
    if market == 'btts':
        for o in outcomes:
            price[str(o['name']).lower()] = {'price': int(o['price'])}
        return {k: price[k] for k in ('yes', 'no')} if {'yes', 'no'} <= set(price) else None
    if market == 'nrfi_yrfi':   # the 1st-inning total at 0.5: Under = NRFI, Over = YRFI
        for o in outcomes:
            if o.get('point') == 0.5:
                price['nrfi' if o['name'] == 'Under' else 'yrfi'] = {'price': int(o['price'])}
        return price if set(price) == {'nrfi', 'yrfi'} else None
    pairs = []
    if market == 'ats':
        aw = [o for o in outcomes if o['name'] == away_name and o.get('point') is not None]
        hm = [o for o in outcomes if o['name'] == home_name and o.get('point') is not None]
        for a in aw:
            for h in hm:
                if a['point'] == -h['point']:
                    pairs.append({'away': {'line': a['point'], 'price': int(a['price'])},
                                  'home': {'line': h['point'], 'price': int(h['price'])}})
        side = ('away', 'home')
    else:   # total
        ov = {o['point']: o for o in outcomes if o['name'] == 'Over' and o.get('point') is not None}
        un = {o['point']: o for o in outcomes if o['name'] == 'Under' and o.get('point') is not None}
        pairs = [{'line': p, 'over': {'price': int(ov[p]['price'])}, 'under': {'price': int(un[p]['price'])}}
                 for p in ov if p in un]
        side = ('over', 'under')
    if not pairs:
        return None
    # a book's main line: the pair priced nearest even (alternates are lopsided)
    return min(pairs, key=lambda r: abs(_prob(r[side[0]]['price']) - _prob(r[side[1]]['price'])))


ALT_GAP = 0.15   # implied probability: this much further from even than the main line = an alternate


def _gap(market, r):
    a, b = (r['away'], r['home']) if market == 'ats' else (r['over'], r['under'])
    return abs(_prob(a['price']) - _prob(b['price']))


def main_lines(market, rows, sport=None, seg=None):
    """Spreads and totals: drops a book whose only pair is an alternate (Hard
    Rock and BetRivers sometimes send just alternates in the main market):
    its line isn't the one most books post and it's priced ALT_GAP further
    from even than that line's books, or (spreads) it has the other team
    favored by a point or more. MLB's F5 run line is always 0.5 (closing
    keeps only that), so it's left alone; the full game's run line (1.5)
    isn't. {book: row} -> {book: row}."""
    if market not in ('ats', 'total') or len(rows) < 2 or (sport in ('mlb', 'ncaabase') and market == 'ats' and seg != 'game'):
        return rows
    key = (lambda r: r['away']['line']) if market == 'ats' else (lambda r: r['line'])
    by = {}
    for b, r in rows.items():
        by.setdefault(key(r), []).append(b)

    def evenness(x):
        return sum(_gap(market, rows[b]) for b in by[x]) / len(by[x])
    main = max(by, key=lambda x: (len(by[x]), -evenness(x)))
    even = evenness(main)
    out = {}
    for b, r in rows.items():
        x = key(r)
        flipped = market == 'ats' and x * main < 0 and min(abs(x), abs(main)) >= 1
        if x != main and (flipped or _gap(market, r) > even + ALT_GAP):
            continue
        out[b] = r
    return out


def closing(sport, bookmakers, keys, away_name, home_name, keep=None):
    """{seg: {market: line}}, {seg: {market: {book: row}}} from a bookmakers list.
    keys: [(seg, market, api key)]; keep: the books asked for (A.BOOKS)."""
    lines, books = {}, {}
    for seg, market, api_key in keys:
        if market == 'tt':
            got = team_totals(bookmakers, api_key, away_name, home_name, keep)
            if got:
                lines.setdefault(seg, {})['tt'], books.setdefault(seg, {})['tt'] = got
            continue
        rows = {}
        for b in bookmakers or []:
            if b.get('key') not in (keep or A.BOOKS):
                continue
            m = next((x for x in b.get('markets') or [] if x.get('key') == api_key), None)
            row = m and book_row(market, api_key, m.get('outcomes'), away_name, home_name)
            if row and sport in ('mlb', 'ncaabase') and seg == 'f5' and market == 'ats' and abs(row['away']['line']) != 0.5:
                row = None   # RTYB's F5 run line is always 0.5 (as the Unabated feed keeps it)
            if row:
                rows[b['key']] = row
        rows = main_lines(market, rows, sport, seg)
        if not rows:
            continue
        best = best_of('ml' if market in ('btts', 'nrfi_yrfi') else market, rows, ())
        if not best:
            continue
        lines.setdefault(seg, {})[market] = dict(best, books=len(rows))
        books.setdefault(seg, {})[market] = rows
    return lines, books


def team_totals(bookmakers, api_key, away_name, home_name, keep=None):
    """Team totals: (line, {book: row}) or None. A book's row is
    {away: total row, home: total row} (book_row's total shape, either side
    may be missing); the line is each side's best_of total plus the number
    of books: {away: {line, over, under}, home: {...}, books}."""
    rows = {}
    for b in bookmakers or []:
        if b.get('key') not in (keep or A.BOOKS):
            continue
        m = next((x for x in b.get('markets') or [] if x.get('key') == api_key), None)
        if not m:
            continue
        row = {}
        for side, name in (('away', away_name), ('home', home_name)):
            r = book_row('total', api_key, [o for o in m.get('outcomes') or [] if o.get('description') == name], away_name, home_name)
            if r:
                row[side] = r
        if row:
            rows[b['key']] = row
    line = {}
    for side in ('away', 'home'):
        by = main_lines('total', {b: r[side] for b, r in rows.items() if side in r})
        best = best_of('total', by, ()) if by else None
        if best:
            line[side] = best
    if not line:
        return None
    return dict(line, books=len(rows)), rows


# ------------------------------------------------------------ the run
class Run:
    def __init__(self, max_credits, commit):
        self.t0 = time.monotonic()
        self.last_commit = self.t0
        self.commit = commit
        self.state = read_json(STATE, {})
        self.files = {}
        self.report = {}
        self.day_games = {}   # (sport, date): every game of ours that day
        self.days = {}   # (sport, date): the live feed's day file (history/{sport}/{date}.json), for --tt-opens
        A.BUDGET = max_credits

    def out_of_time(self):
        return time.monotonic() - self.t0 > TIME_LIMIT

    def hist(self, sport, season):
        k = (sport, season)
        if k not in self.files:
            self.files[k] = read_json(os.path.join(HIST_DIR, sport, f'{season}.json'), {'games': {}})
        return self.files[k]

    def done(self, sport, season):
        return self.state.setdefault(sport, {}).setdefault(str(season), {})

    def day(self, sport, date):
        k = (sport, date)
        if k not in self.days:
            self.days[k] = read_json(os.path.join(HIST_DIR, sport, f'{date}.json'), {'games': {}})
        return self.days[k]

    def save(self, push=False):
        for (sport, season), doc in self.files.items():
            write_json(os.path.join(HIST_DIR, sport, f'{season}.json'), doc)
        for (sport, date), doc in self.days.items():
            write_json(os.path.join(HIST_DIR, sport, f'{date}.json'), doc)
        write_json(STATE, self.state)
        if self.report:
            write_json(REPORT, {'generated': datetime.now(timezone.utc).isoformat(timespec='seconds'),
                                'credits_used': A.used(), 'credits_remaining': A.remaining(),
                                'sports': list(self.report.values())})
        if push and self.commit:
            git_push()
            self.last_commit = time.monotonic()

    def maybe_commit(self):
        if self.commit and time.monotonic() - self.last_commit > COMMIT_EVERY:
            self.save(push=True)


def git_push():
    def git(*args):
        return subprocess.run(['git', *args], cwd=A.ROOT, capture_output=True, text=True)
    git('add', 'data_feed/oddsapi')
    if git('diff', '--cached', '--quiet').returncode == 0:
        return
    git('commit', '-q', '-m', 'The Odds API backfill (progress)')
    for _ in range(5):
        if git('push', '-q').returncode == 0:
            return
        git('fetch', '-q', 'origin', 'main')
        if git('rebase', 'origin/main').returncode != 0:
            git('rebase', '--abort')
            git('pull', '--no-rebase', '-X', 'theirs', 'origin', 'main', '--no-edit')   # a conflict: the refresh's side wins
        time.sleep(3)
    print('backfill: push failed; the files are saved and the next push takes them')


def pending(run, sport, which):
    """(season, {date: [(game, missing [(seg, market, api key)])]}) still to do."""
    seasons = seasons_for(sport)
    if which not in seasons:
        return None, {}
    season, games = seasons[which]
    today = datetime.now(A.ET).date().isoformat()
    got, done = have(sport), run.done(sport, season)
    for key, g in run.hist(sport, season)['games'].items():   # what earlier runs saved
        for seg, markets in (g.get('segments') or {}).items():
            got.setdefault(key, {}).setdefault(seg, set()).update(markets)
    keys = wanted(sport)
    days = {}
    for g in games:
        key = f"{g['date']}|{g['away']}|{g['home']}"
        run.day_games.setdefault((sport, g['date']), []).append(g)   # every game, for unmatched_events
        if g['date'] >= today or done.get(key) in ('filled', 'empty'):   # unmatched games are tried again
            continue
        has = got.get(key) or {}
        missing = [x for x in keys if x[1] not in has.get(x[0], set())]
        if missing:
            days.setdefault(g['date'], []).append((g, missing))
    return season, days


def estimate(days, sport):
    """Most credits the days can cost: events, a bulk snapshot per start time, event odds."""
    total = 0
    for gs in days.values():
        total += len(EVENT_HOURS.get(sport, (14,))) + 20 * len(ODDS_HOURS.get(sport, ()))
        total += 10 * len(A.GAME) * len({g['start'] for g, miss in gs if any(s == 'game' for s, _, _ in miss)})
        total += sum(10 * sum(1 for s, _, _ in miss if s != 'game') for _, miss in gs)
    return total


def start_of(e, seen=None):
    """An event's start: the earliest commence_time the events list or a snapshot gave it."""
    times = [t for t in (A.parse(e.get('commence_time')), A.parse((seen or {}).get('commence_time'))) if t]
    return min(times) if times else None


def pregame(snapshot, e, seen=None):
    t, start = A.parse(snapshot) if snapshot else None, start_of(e, seen)
    return bool(t and start and t < start)


def minutes_before(snapshot, e):
    t, start = A.parse(snapshot) if snapshot else None, start_of(e)
    return round((start - t).total_seconds() / 60) if t and start else None


def bulk_game_lines(sport, events):
    """{event id: (snapshot time, event)} from one bulk full-game snapshot per
    start time, 5 minutes before it. An event is taken (by id) only from the
    snapshot for its own start time, the latest one before it starts: an
    earlier one isn't its closing line, and one at or after its start is live
    (in-play prices). Events it misses get their own call (fill_day)."""
    by_start = {}
    for e in events:
        if start_of(e):
            by_start.setdefault(start_of(e), {})[e['id']] = e
    out = {}
    for t in sorted(by_start):
        data = A.historical_odds(sport, A.before(t, 5), list(A.GAME.values())) or {}
        snap = data.get('timestamp') or A.iso(A.before(t, 5))
        for ev in data.get('data') or []:
            e = by_start[t].get(ev.get('id'))
            if e and pregame(snap, e, ev):
                out[e['id']] = (snap, ev)
    return out


def fill_day(run, sport, season, day, todo, rep):
    """One ET day: events, the bulk full-game snapshots, then each game's first segments."""
    start = datetime.fromisoformat(day).replace(tzinfo=A.ET)
    evs, seen_ids = [], set()
    # College Baseball (Dec 7): books post the morning of the game, so the 2 PM UTC
    # list alone held ~5 events a day and every game went unmatched; the events from
    # later snapshots too (1 credit each), a game listed only until it starts
    for hr in EVENT_HOURS.get(sport, (14,)):
        snap = A.historical_events(sport, datetime.fromisoformat(day).replace(hour=hr, tzinfo=timezone.utc),
                                   start, start + timedelta(days=1)) or {}
        for e in snap.get('data') or []:
            if e.get('id') not in seen_ids:
                seen_ids.add(e.get('id'))
                evs.append(e)
    # the events list still skips most 2026 games; the moneyline snapshots list them
    # (oddsapi_baseball_teams found ~60 a team): their events too (20 credits each)
    for hr in ODDS_HOURS.get(sport, ()):
        snap = A.call(f'/historical/sports/{A.SPORT_KEYS[sport]}/odds',
                      {'date': A.iso(datetime.fromisoformat(day).replace(hour=hr, tzinfo=timezone.utc)), 'regions': 'us,us2', 'markets': 'h2h'},
                      sport, 20) or {}
        for e in snap.get('data') or []:
            t = A.parse(e.get('commence_time'))
            if e.get('id') not in seen_ids and t and start <= t < start + timedelta(days=1):
                seen_ids.add(e.get('id'))
                evs.append({k: e.get(k) for k in ('id', 'sport_key', 'commence_time', 'home_team', 'away_team')})
    done, hist = run.done(sport, season), run.hist(sport, season)['games']
    # a game another day's event already filled this run (moved_match) isn't asked again
    todo = [(g, miss) for g, miss in todo if done.get(f"{g['date']}|{g['away']}|{g['home']}") != 'filled']
    games = [dict(g, _miss=miss) for g, miss in todo]
    pairs, missed = A.match(sport, evs, games)
    # an event that's one of our games an earlier run already did isn't a miss;
    # the rest (no game of ours that day) are listed with the API's names, so
    # missing aliases can be added
    _, missed = A.match(sport, missed, [{k: v for k, v in g.items() if not k.startswith('_')} for g in run.day_games.get((sport, day), [])])
    if missed and sport in MOVED:   # a rainout or a suspended game: our game a day or two away (oddsapi.moved_match)
        near = []
        for dd in (1, -1, 2, -2):
            for g0 in run.day_games.get((sport, (datetime.fromisoformat(day) + timedelta(days=dd)).date().isoformat()), []):
                k0 = f"{g0['date']}|{g0['away']}|{g0['home']}"
                if done.get(k0) not in ('filled', 'empty') and not (hist.get(k0) or {}).get('segments', {}).get('game') and g0.get('start'):
                    near.append(dict(g0, _miss=[x for x in wanted(sport) if x[0] == 'game']))
        moved, missed = A.moved_match(sport, missed, near)
        for e, g, flipped in moved:
            rep['moved'].append(f"{e.get('commence_time', '')[:10]} event -> {g['date']}|{g['away']}|{g['home']}")
        pairs += moved
    for e in missed:
        rep['unmatched_events'].append(f"{day} {e.get('away_team')} @ {e.get('home_team')}")
    matched = {f"{g['date']}|{g['away']}|{g['home']}" for _, g, _ in pairs}
    rep['unmatched'] = [k for k in rep['unmatched'] if k not in matched]
    for g in games:
        key = f"{g['date']}|{g['away']}|{g['home']}"
        if key not in matched:
            rep['unmatched'].append(key)
            done[key] = 'unmatched'
    if sport in INDOOR:   # an indoor game starts by ESPN's time even when the API lists it later (SA @ SAC, Mar 17)
        for i, (e, g, flipped) in enumerate(pairs):
            ours, theirs = A.parse(g.get('start')), A.parse(e.get('commence_time'))
            if ours and theirs and not A.tbd(ours) and ours < theirs:
                pairs[i] = (dict(e, commence_time=A.iso(ours)), g, flipped)
    # the full game: one bulk snapshot per start time
    bulk = bulk_game_lines(sport, [e for e, g, _ in pairs if any(s == 'game' for s, _, _ in g['_miss'])])
    for e, g, flipped in pairs:
        key = f"{g['date']}|{g['away']}|{g['home']}"
        away_name, home_name = (e['home_team'], e['away_team']) if flipped else (e['away_team'], e['home_team'])
        lines, books, snapshot, game_snapshot = {}, {}, None, None
        game_keys = [x for x in g['_miss'] if x[0] == 'game']
        if game_keys and e['id'] in bulk:
            game_snapshot, ev = bulk[e['id']]
            lines, books = closing(sport, ev.get('bookmakers'), game_keys, away_name, home_name)
        first = [x for x in g['_miss'] if x[0] != 'game']
        if game_keys and 'game' not in lines:   # not in a pregame bulk snapshot: ask for it with the event's own call
            first += game_keys
        if first:
            resp = A.historical_event_odds(sport, e['id'], A.before(A.parse(e['commence_time']), 5), [k for _, _, k in first]) or {}
            snapshot = resp.get('timestamp')
            if snapshot and not pregame(snapshot, e):   # never a live price
                resp = {}
            ln, bk = closing(sport, (resp.get('data') or {}).get('bookmakers'), first, away_name, home_name)
            if 'game' in ln and 'game' not in lines:
                game_snapshot = snapshot
            for seg, v in ln.items():
                lines.setdefault(seg, {}).update(v)
            for seg, v in bk.items():
                books.setdefault(seg, {}).update(v)
        ml = (lines.get('game') or {}).get('ml')
        if ml and min(ml['away'], ml['home']) > 0 and max(ml['away'], ml['home']) > PICKEM:
            # both sides plus past a pick'em: in-play or mixed books. Never saved, so
            # the refresh's check (tests/test_oddsapi.py) can't stop the publish
            rep['big_ml'].append(f"{key} {ml['away']:+d}/{ml['home']:+d} (not saved)")
            lines['game'].pop('ml')
            books.get('game', {}).pop('ml', None)
            if not lines['game']:
                lines.pop('game')
        if lines:
            row = hist.setdefault(key, {'date': g['date'], 'away': g['away'], 'home': g['home'], 'start': g.get('start'),
                                        'source': 'oddsapi', 'segments': {}, 'books': {}})
            row['snapshot'] = snapshot or row.get('snapshot') or A.iso(A.before(A.parse(e['commence_time']), 5))
            if 'game' in lines:   # which snapshot the full-game line came from, and how long before the start
                row['game_snapshot'] = game_snapshot
                gap = minutes_before(game_snapshot, e)
                if gap is not None:
                    rep['game_minutes'].append(gap)
            for seg, v in lines.items():
                row['segments'].setdefault(seg, {}).update(v)
                for m in v:
                    rep['filled'][f'{seg}.{m}'] = rep['filled'].get(f'{seg}.{m}', 0) + 1
            for seg, v in books.items():
                row['books'].setdefault(seg, {}).update(v)
            done[key] = 'filled'
            ml = (lines.get('game') or {}).get('ml')
            if ml and sport in BIG_ML and (max(abs(ml['away']), abs(ml['home'])) >= 1000 or min(ml['away'], ml['home']) > 0):
                rep['big_ml'].append(f"{key} {ml['away']:+d}/{ml['home']:+d}")
            for seg, market, _ in g['_miss']:
                if market not in (lines.get(seg) or {}):
                    rep['no_market'][f'{seg}.{market}'] = rep['no_market'].get(f'{seg}.{market}', 0) + 1
        else:
            done[key] = 'empty'
            rep['empty'].append(key)


def run_sport(run, sport, which):
    season, days = pending(run, sport, which)
    rep = {'sport': sport, 'season': season, 'games_todo': sum(len(v) for v in days.values()), 'filled': {},
           'no_market': {}, 'unmatched': [], 'unmatched_events': [], 'moved': [], 'empty': [], 'big_ml': [], 'game_minutes': [],
           'credits': 0}
    run.report[(sport, which)] = rep
    if season is None:
        rep['note'] = f'no {which}-season games with scores in the repo'
        return rep
    used0 = A.used()
    try:
        for day in sorted(days, reverse=True):   # newest day first
            if run.out_of_time():
                rep['stopped'] = 'time limit (5h30m); the next run resumes'
                break
            fill_day(run, sport, season, day, days[day], rep)
            rep['credits'] = A.used() - used0
            run.save()
            run.maybe_commit()
    except (A.BudgetExceeded, A.BelowFloor) as e:
        rep['credits'], rep['stopped'] = A.used() - used0, f'stopped: {e}; the next run resumes'
        print(summary(rep))
        raise
    return rep


def clear_game(run, sport, season):
    """Drops the saved full-game lines (segment "game") and their games' state,
    so the next run pulls them again; the first segments stay. Returns how many."""
    done, n = run.done(sport, season), 0
    for key, g in run.hist(sport, season)['games'].items():
        if 'game' in (g.get('segments') or {}):
            g['segments'].pop('game')
            (g.get('books') or {}).pop('game', None)
            done.pop(key, None)
            n += 1
    return n


def retry_game(run, sport, season):
    """Clears the state of every game that has no full-game line saved, so
    the next run asks for it again (it pulls only what's still missing; the
    first segments stay). Returns how many."""
    done, hist, n = run.done(sport, season), run.hist(sport, season)['games'], 0
    for key in [k for k, v in done.items() if v in ('filled', 'empty')]:
        if 'game' not in ((hist.get(key) or {}).get('segments') or {}):
            done.pop(key)
            n += 1
    return n


def retry_missing(run, sport, season):
    """Clears the state of every filled game still missing a market that no
    source has book rows for (the games only the admin had lines for), so the
    next run asks for just those markets. Returns how many."""
    done, hist, got, n = run.done(sport, season), run.hist(sport, season)['games'], have(sport), 0
    for key in [k for k, v in done.items() if v == 'filled']:
        saved = ((hist.get(key) or {}).get('segments') or {})
        if any(m not in saved.get(seg, {}) and m not in got.get(key, {}).get(seg, set()) for seg, m, _ in wanted(sport)):
            done.pop(key)
            n += 1
    return n


def regrade(run, sport, season):
    """Picks a saved game's line again from its saved book rows wherever
    best_of's outlier guard changes it (a line the guard doesn't touch stays
    as saved); a market every book was dropped from loses its line. Returns
    {changed, dropped (lines)}."""
    import fetch_odds_unabated as U
    out = {'changed': 0, 'dropped': 0}
    for g in run.hist(sport, season)['games'].values():
        for seg, mk in (g.get('books') or {}).items():
            for market, rows in mk.items():
                m = 'ml' if market in ('btts', 'nrfi_yrfi') else market
                guard, U.OUTLIER = U.OUTLIER, float('inf')
                unguarded = rows and best_of(m, rows, ())
                U.OUTLIER = guard
                best = rows and best_of(m, rows, ())
                if best == unguarded:
                    continue
                new = dict(best, books=len(rows)) if best else None
                out['changed'] += 1
                if new:
                    g.setdefault('segments', {}).setdefault(seg, {})[market] = new
                else:
                    out['dropped'] += 1
                    g.get('segments', {}).get(seg, {}).pop(market, None)
    return out


def alt_lines(sport):
    """Runs main_lines over every saved book row of the sport (the live file,
    the day files and the season files) and picks a game's saved line again
    where its rows changed. No API calls. Returns {games, rows: {book: n},
    lines (saved lines that changed)}."""
    out = {'games': 0, 'rows': {}, 'lines': 0}
    paths = [os.path.join(A.OUT_DIR, sport + '.json')] + sorted(glob.glob(os.path.join(HIST_DIR, sport, '*.json')))
    for path in paths:
        doc = read_json(path, {})
        touched = False
        for g in (doc.get('games') or {}).values():
            hit = False
            for field in ('books', 'close', 'open', 'opens'):
                for seg, mk in (g.get(field) or {}).items():
                    for market, rows in (mk or {}).items():
                        keep = main_lines(market, rows or {}, sport, seg)
                        if keep == rows:
                            continue
                        for b in set(rows) - set(keep):
                            out['rows'][b] = out['rows'].get(b, 0) + 1
                        mk[market] = keep
                        hit = True
                        saved = (g.get('segments') or {}).get(seg) or {}
                        if field == 'books' and market in saved:
                            best = keep and best_of(market, keep, ())
                            new = best and (dict(best, books=len(keep)) if 'books' in saved[market] else best)
                            if new != saved[market]:
                                strip = lambda v: {k: x for k, x in (v or {}).items() if k != 'books'}
                                out['lines'] += strip(new) != strip(saved[market])
                                if new:
                                    saved[market] = new
                                else:
                                    saved.pop(market)
            if hit:
                out['games'] += 1
                touched = True
        if touched:
            write_json(path, doc)
    return out


def retry_late(run, sport, season):
    """Indoor sports: drops every saved game whose snapshot is more than LATE
    minutes after ESPN's start (in-play prices) and clears its state, so the
    next run asks again at ESPN's start minus 5. Returns the keys."""
    if sport not in INDOOR:
        return []
    done, hist, out = run.done(sport, season), run.hist(sport, season)['games'], []
    for key, g in list(hist.items()):
        ours = A.parse(g.get('start'))
        if not ours or A.tbd(ours):
            continue
        snaps = [A.parse(g.get(f)) for f in ('snapshot', 'game_snapshot') if g.get(f)]
        if any(t and (t - ours).total_seconds() > LATE * 60 for t in snaps):
            hist.pop(key)
            done.pop(key, None)
            out.append(key)
    return out


# ------------------------------------------------------------ the 2nd half
# (--second-half) Past games have no breaks.json, so each line is asked for
# at the typical time to the break: the start + BREAK_AT minutes, asking only
# the 2nd half's h2h_h2 / spreads_h2 / totals_h2, then +5, +10 and +15; none:
# "no line". NHL: the full game's line after the 1st ("live_p1", h2h /
# spreads / totals) at the start + 40, then +5 and +10. The same closing()
# (best_of and the outlier guard); one book is enough (college 2H lines are
# often one book). Saved under segment "2h" (NHL "live_p1") in
# history/{sport}/{season}.json, as the refresh's next-day capture does.
BREAK_AT = {'nba': 75, 'wnba': 75, 'ncaab': 55, 'nfl': 100, 'ncaaf': 100, 'nhl': 40}
BREAK_TRIES = {'nhl': (0, 5, 10)}   # the rest: 0, 5, 10, 15
BREAK_ORDER = ['nba', 'nfl', 'ncaaf', 'wnba', 'nhl', 'ncaab']   # NCAAB last: the most games
H2 = {'ml': 'h2h_h2', 'ats': 'spreads_h2', 'total': 'totals_h2'}


def break_seg(sport):
    """(segment, {market: api key}) asked at the break."""
    return ('live_p1', A.GAME) if sport == 'nhl' else ('2h', H2)


def break_done(run, sport, season):
    return run.state.setdefault('second_half', {}).setdefault(sport, {}).setdefault(str(season), {})


def break_pending(run, sport, which):
    """(season, {date: [game]}): finished games with no break line saved and
    not tried yet (an unmatched game is tried again)."""
    seasons = seasons_for(sport)
    if which not in seasons:
        return None, {}
    season, games = seasons[which]
    seg = break_seg(sport)[0]
    today = datetime.now(A.ET).date().isoformat()
    hist, done = run.hist(sport, season)['games'], break_done(run, sport, season)
    days = {}
    for g in games:
        key = f"{g['date']}|{g['away']}|{g['home']}"
        if g['date'] >= today or seg in ((hist.get(key) or {}).get('segments') or {}) or done.get(key) in ('filled', 'no line'):
            continue
        days.setdefault(g['date'], []).append(g)
    return season, days


def break_estimate(days, sport):
    """(expected, most) credits: a day's events, then one call per game
    (expected) or every try (most), 10 x 3 markets each."""
    n, calls = len(days), sum(len(v) for v in days.values())
    per = 10 * len(break_seg(sport)[1])
    return n + per * calls, n + per * calls * len(BREAK_TRIES.get(sport, (0, 5, 10, 15)))


def break_day(run, sport, season, day, games, rep):
    seg, markets = break_seg(sport)
    keys = [(seg, m, k) for m, k in markets.items()]
    start = datetime.fromisoformat(day).replace(tzinfo=A.ET)
    snap = A.historical_events(sport, datetime.fromisoformat(day).replace(hour=14, tzinfo=timezone.utc),
                               start, start + timedelta(days=1)) or {}
    pairs, _ = A.match(sport, snap.get('data') or [], games)
    done, hist = break_done(run, sport, season), run.hist(sport, season)['games']
    matched = {f"{g['date']}|{g['away']}|{g['home']}" for _, g, _ in pairs}
    for g in games:
        key = f"{g['date']}|{g['away']}|{g['home']}"
        if key not in matched:
            done[key] = 'unmatched'
            rep['unmatched'].append(key)
    for e, g, flipped in pairs:
        key = f"{g['date']}|{g['away']}|{g['home']}"
        away_name, home_name = (e['home_team'], e['away_team']) if flipped else (e['away_team'], e['home_team'])
        ours = A.parse(g.get('start'))
        t0 = (ours if ours and not A.tbd(ours) else A.parse(e.get('commence_time'))) + timedelta(minutes=BREAK_AT[sport])
        got = None
        for extra in BREAK_TRIES.get(sport, (0, 5, 10, 15)):
            resp = A.historical_event_odds(sport, e['id'], t0 + timedelta(minutes=extra), list(markets.values())) or {}
            lines, books = closing(sport, (resp.get('data') or {}).get('bookmakers'), keys, away_name, home_name)
            if lines:
                got = (lines, books, resp.get('timestamp'))
                break
        if not got:
            done[key] = 'no line'
            rep['no_line'] += 1
            continue
        lines, books, at = got
        row = hist.setdefault(key, {'date': g['date'], 'away': g['away'], 'home': g['home'], 'start': g.get('start'),
                                    'source': 'oddsapi', 'segments': {}, 'books': {}})
        row['segments'][seg] = lines[seg]
        row['books'][seg] = books[seg]
        row[seg + '_snapshot'] = at
        done[key] = 'filled'
        rep['saved'] += 1
        rep['books'].append(max(v.get('books') or 0 for v in lines[seg].values()))


def break_sport(run, sport, which):
    season, days = break_pending(run, sport, which)
    rep = {'sport': sport, 'season': season, 'segment': break_seg(sport)[0], 'games_todo': sum(len(v) for v in days.values()),
           'saved': 0, 'no_line': 0, 'unmatched': [], 'books': [], 'credits': 0}
    run.report[(sport, which, 'break')] = rep
    if season is None:
        return rep
    used0 = A.used()
    try:
        for day in sorted(days, reverse=True):   # newest day first
            if run.out_of_time():
                rep['stopped'] = 'time limit (5h30m); the next run resumes'
                break
            break_day(run, sport, season, day, days[day], rep)
            rep['credits'] = A.used() - used0
            run.save()
            run.maybe_commit()
    except (A.BudgetExceeded, A.BelowFloor) as e:
        rep['credits'], rep['stopped'] = A.used() - used0, f'stopped: {e}; the next run resumes'
        print(break_summary(run, rep))
        raise
    return rep


def break_summary(run, rep):
    """Games with a line per sport and season (all saved so far), and the books per line."""
    seg = rep['segment']
    saved = [g for g in run.hist(rep['sport'], rep['season'])['games'].values() if seg in (g.get('segments') or {})] if rep['season'] else []
    counts = [max((v.get('books') or 0) for v in g['segments'][seg].values()) for g in saved]
    out = [f"{rep['sport']} {rep['season']} {seg}: {rep['games_todo']} games to do, {rep['saved']} saved, {rep['no_line']} no line, "
           f"{len(rep['unmatched'])} unmatched, {rep['credits']:,} credits",
           f"  games with a {seg} line: {len(saved)}" + (f", {sum(counts) / len(counts):.1f} books on average" if counts else '')]
    if rep.get('stopped'):
        out.append('  ' + rep['stopped'])
    return '\n'.join(out)


def second_half(run, sports_, whiches):
    """--second-half: the plan, its estimate before the first paid call, then the run."""
    plan = [(s, w) for w in whiches for s in BREAK_ORDER if s in sports_]   # this season first
    total = [0, 0]
    for s, w in plan:
        season, days = break_pending(run, s, w)
        exp, most = break_estimate(days, s)
        total = [total[0] + exp, total[1] + most]
        print(f"estimate {s} {w} season ({season}) {break_seg(s)[0]}: {sum(len(v) for v in days.values())} games on {len(days)} days, "
              f"about {exp:,} credits (at most {most:,})")
    print(f'estimate total: about {total[0]:,} credits, at most {total[1]:,} (this run stops at {A.BUDGET:,})')
    if total[0] > MAX_ESTIMATE:
        print(f'stopped: the estimate is over {MAX_ESTIMATE:,}')
        return 1
    try:
        for s, w in plan:
            if run.out_of_time():
                break
            print(break_summary(run, break_sport(run, s, w)))
    except (A.BudgetExceeded, A.BelowFloor) as e:
        print(f'stopped: {e}')
    finally:
        run.save(push=True)
    print(f'backfill: {A.used():,} credits used this run, {A.remaining() if A.remaining() is not None else "?"} remaining')
    return 0


# ------------------------------------------------------------ team totals
TT_ORDER = ['nba', 'nhl', 'nfl', 'ncaaf', 'wnba', 'mlb']   # A.TT's sports (no NCAAB)


def tt_done(run, sport, season):
    return run.state.setdefault('team_totals', {}).setdefault(sport, {}).setdefault(str(season), {})


def tt_pending(run, sport, which):
    """(season, {date: [game]}): finished games with no team total saved in
    any segment and not tried yet (an unmatched game is tried again)."""
    seasons = seasons_for(sport)
    if sport not in A.TT or which not in seasons:
        return None, {}
    season, games = seasons[which]
    today = datetime.now(A.ET).date().isoformat()
    hist, done = run.hist(sport, season)['games'], tt_done(run, sport, season)
    days = {}
    for g in games:
        key = f"{g['date']}|{g['away']}|{g['home']}"
        segs = (hist.get(key) or {}).get('segments') or {}
        if g['date'] >= today or any('tt' in (segs.get(x) or {}) for x in A.TT[sport]) or done.get(key) in ('filled', 'no line'):
            continue
        days.setdefault(g['date'], []).append(g)
    return season, days


def tt_estimate(days, sport):
    """Most credits: a day's events, then one call per game, 10 x the sport's team-total markets."""
    return len(days) + 10 * len(A.TT[sport]) * sum(len(v) for v in days.values())


def tt_day(run, sport, season, day, games, rep):
    """One ET day: events, then each game's team totals 5 minutes before its start (never a live price)."""
    keys = [(seg, 'tt', k) for seg, k in A.TT[sport].items()]
    start = datetime.fromisoformat(day).replace(tzinfo=A.ET)
    snap = A.historical_events(sport, datetime.fromisoformat(day).replace(hour=14, tzinfo=timezone.utc),
                               start, start + timedelta(days=1)) or {}
    pairs, _ = A.match(sport, snap.get('data') or [], games)
    done, hist = tt_done(run, sport, season), run.hist(sport, season)['games']
    matched = {f"{g['date']}|{g['away']}|{g['home']}" for _, g, _ in pairs}
    for g in games:
        key = f"{g['date']}|{g['away']}|{g['home']}"
        if key not in matched:
            done[key] = 'unmatched'
            rep['unmatched'].append(key)
    for e, g, flipped in pairs:
        key = f"{g['date']}|{g['away']}|{g['home']}"
        if sport in INDOOR:   # an indoor game starts by ESPN's time even when the API lists it later
            ours, theirs = A.parse(g.get('start')), A.parse(e.get('commence_time'))
            if ours and theirs and not A.tbd(ours) and ours < theirs:
                e = dict(e, commence_time=A.iso(ours))
        away_name, home_name = (e['home_team'], e['away_team']) if flipped else (e['away_team'], e['home_team'])
        resp = A.historical_event_odds(sport, e['id'], A.before(A.parse(e['commence_time']), 5), [k for _, _, k in keys]) or {}
        if resp.get('timestamp') and not pregame(resp['timestamp'], e):
            resp = {}
        lines, books = closing(sport, (resp.get('data') or {}).get('bookmakers'), keys, away_name, home_name)
        if not lines:
            done[key] = 'no line'
            rep['no_line'] += 1
            continue
        row = hist.setdefault(key, {'date': g['date'], 'away': g['away'], 'home': g['home'], 'start': g.get('start'),
                                    'source': 'oddsapi', 'segments': {}, 'books': {}})
        for seg in lines:
            row['segments'].setdefault(seg, {})['tt'] = lines[seg]['tt']
            row['books'].setdefault(seg, {})['tt'] = books[seg]['tt']
            rep['filled'][seg] = rep['filled'].get(seg, 0) + 1
        row['tt_snapshot'] = resp.get('timestamp')
        done[key] = 'filled'
        rep['saved'] += 1


def tt_sport(run, sport, which):
    season, days = tt_pending(run, sport, which)
    rep = {'sport': sport, 'season': season, 'segment': 'tt', 'games_todo': sum(len(v) for v in days.values()),
           'saved': 0, 'no_line': 0, 'unmatched': [], 'filled': {}, 'credits': 0}
    run.report[(sport, which, 'tt')] = rep
    if season is None:
        return rep
    used0 = A.used()
    try:
        for day in sorted(days, reverse=True):   # newest day first
            if run.out_of_time():
                rep['stopped'] = 'time limit (5h30m); the next run resumes'
                break
            tt_day(run, sport, season, day, days[day], rep)
            rep['credits'] = A.used() - used0
            run.save()
            run.maybe_commit()
    except (A.BudgetExceeded, A.BelowFloor) as e:
        rep['credits'], rep['stopped'] = A.used() - used0, f'stopped: {e}; the next run resumes'
        raise
    return rep


def team_totals_run(run, sports_, whiches):
    """--team-totals: the plan, its estimate before the first paid call, then the run."""
    plan = [(s, w) for w in whiches for s in TT_ORDER if s in sports_]
    total = 0
    for s, w in plan:
        season, days = tt_pending(run, s, w)
        est = tt_estimate(days, s) if days else 0
        total += est
        print(f"estimate {s} {w} season ({season}) team totals: {sum(len(v) for v in days.values())} games on {len(days)} days, "
              f"at most {est:,} credits")
    print(f'estimate total: at most {total:,} credits (this run stops at {A.BUDGET:,})')
    if total > MAX_ESTIMATE:
        print(f'stopped: the estimate is over {MAX_ESTIMATE:,}')
        return 1
    try:
        for s, w in plan:
            if run.out_of_time():
                break
            r = tt_sport(run, s, w)
            print(f"{s} {r['season']} team totals: {r['games_todo']} to do, {r['saved']} saved {r['filled']}, "
                  f"{r['no_line']} no line, {len(r['unmatched'])} unmatched, {r['credits']:,} credits" + (f" ({r['stopped']})" if r.get('stopped') else ''))
    except (A.BudgetExceeded, A.BelowFloor) as e:
        print(f'stopped: {e}')
    finally:
        run.save(push=True)
    print(f'backfill: {A.used():,} credits used this run, {A.remaining() if A.remaining() is not None else "?"} remaining')
    return 0


# ------------------------------------------------------------ team total opens
# --tt-opens (Chris, Dec 6): the Open column for team totals on past games.
# The team-totals backfill saved the line 5 minutes before the start; the
# opening line is the earliest snapshot that has the market. Each game is asked
# at these hours before its start, earliest first; a segment takes the first
# snapshot that has it, and only the segments still missing are asked again.
# NBA / NHL / WNBA / MLB post the day before or the morning of; NFL / college
# football early in the week. Rows go to the day file's `open` (the same place
# the live pull's opens go), so the Odds page's Open column and the matchup
# pages read them with no other change.
OPEN_AT = {'nba': (30, 12, 4), 'wnba': (30, 12, 4), 'nhl': (30, 12, 4), 'mlb': (30, 12, 4),
           'nfl': (144, 72, 24, 6), 'ncaaf': (144, 72, 24, 6)}


def opens_pending(run, sport, which):
    """(season, {date: [game]}): finished games with a team total saved in some
    segment and no team total open in that segment, not tried yet."""
    seasons = seasons_for(sport)
    if sport not in A.TT or which not in seasons:
        return None, {}
    season, games = seasons[which]
    today = datetime.now(A.ET).date().isoformat()
    hist = run.hist(sport, season)['games']
    done = run.state.setdefault('tt_opens', {}).setdefault(sport, {}).setdefault(str(season), {})
    days = {}
    for g in games:
        key = f"{g['date']}|{g['away']}|{g['home']}"
        if g['date'] >= today or done.get(key):
            continue
        segs = (hist.get(key) or {}).get('segments') or {}
        day = run.day(sport, g['date'])['games'].get(f"{g['away']}|{g['home']}") or {}
        live = (day.get('close') or {})
        want = [x for x in A.TT[sport] if ('tt' in (segs.get(x) or {}) or 'tt' in (live.get(x) or {}))
                and 'tt' not in ((day.get('open') or {}).get(x) or {})]
        if want:
            days.setdefault(g['date'], []).append(dict(g, want=want))
    return season, days


def opens_estimate(days, sport):
    """Most credits: a day's events, then every rung for every missing segment."""
    return len(days) + 10 * len(OPEN_AT[sport]) * sum(len(g['want']) for v in days.values() for g in v)


def opens_day(run, sport, season, day, games, rep):
    start = datetime.fromisoformat(day).replace(tzinfo=A.ET)
    snap = A.historical_events(sport, datetime.fromisoformat(day).replace(hour=14, tzinfo=timezone.utc),
                               start, start + timedelta(days=1)) or {}
    pairs, _ = A.match(sport, snap.get('data') or [], games)
    done = run.state['tt_opens'][sport][str(season)]
    matched = {f"{g['date']}|{g['away']}|{g['home']}" for _, g, _ in pairs}
    for g in games:
        key = f"{g['date']}|{g['away']}|{g['home']}"
        if key not in matched:
            rep['unmatched'].append(key)   # not marked: tried again next run
    doc = run.day(sport, day)
    for e, g, flipped in pairs:
        key = f"{g['date']}|{g['away']}|{g['home']}"
        away_name, home_name = (e['home_team'], e['away_team']) if flipped else (e['away_team'], e['home_team'])
        t0 = A.parse(e['commence_time'])
        if sport in INDOOR:
            ours = A.parse(g.get('start'))
            if ours and not A.tbd(ours) and ours < t0:
                t0 = ours
        want, got = list(g['want']), {}
        for hours in OPEN_AT[sport]:
            if not want:
                break
            keys = [(seg, 'tt', A.TT[sport][seg]) for seg in want]
            resp = A.historical_event_odds(sport, e['id'], t0 - timedelta(hours=hours), [k for _, _, k in keys]) or {}
            if not resp.get('timestamp') or not (A.parse(resp['timestamp']) < t0):
                continue
            _, books = closing(sport, (resp.get('data') or {}).get('bookmakers'), keys, away_name, home_name)
            for seg in list(want):
                if (books.get(seg) or {}).get('tt'):
                    got[seg] = (books[seg]['tt'], resp['timestamp'])
                    want.remove(seg)
        if not got:
            done[key] = 'no line'
            rep['no_line'] += 1
            continue
        row = doc['games'].setdefault(f"{g['away']}|{g['home']}", {'away': g['away'], 'home': g['home'], 'start': g.get('start')})
        for seg, (rows, ts) in got.items():
            row.setdefault('open', {}).setdefault(seg, {})['tt'] = rows
            row.setdefault('tt_open_at', {})[seg] = ts
            rep['filled'][seg] = rep['filled'].get(seg, 0) + 1
        done[key] = 'filled' if not want else 'partial'
        rep['saved'] += 1


def opens_run(run, sports_, whiches):
    """--tt-opens: the plan, its estimate before the first paid call, then the run."""
    plan = [(s, w) for w in whiches for s in TT_ORDER if s in sports_]
    total = 0
    for s, w in plan:
        season, days = opens_pending(run, s, w)
        est = opens_estimate(days, s) if days else 0
        total += est
        print(f"estimate {s} {w} season ({season}) team total opens: {sum(len(v) for v in days.values())} games on "
              f"{len(days)} days, at most {est:,} credits (usually about a third: most opens come from the first ask)")
    print(f'estimate total: at most {total:,} credits (this run stops at {A.BUDGET:,})')
    if total > MAX_ESTIMATE:
        print(f'stopped: the estimate is over {MAX_ESTIMATE:,}')
        return 1
    try:
        for s, w in plan:
            season, days = opens_pending(run, s, w)
            rep = {'sport': s, 'season': season, 'segment': 'tt open', 'games_todo': sum(len(v) for v in days.values()),
                   'saved': 0, 'no_line': 0, 'unmatched': [], 'filled': {}, 'credits': 0}
            run.report[(s, w, 'tt_open')] = rep
            used0 = A.used()
            for day in sorted(days, reverse=True):
                if run.out_of_time():
                    rep['stopped'] = 'time limit (5h30m); the next run resumes'
                    break
                opens_day(run, s, season, day, days[day], rep)
                rep['credits'] = A.used() - used0
                run.save()
                run.maybe_commit()
            print(f"{s} {season} team total opens: {rep['games_todo']} to do, {rep['saved']} saved {rep['filled']}, "
                  f"{rep['no_line']} no line, {len(rep['unmatched'])} unmatched, {rep['credits']:,} credits"
                  + (f" ({rep['stopped']})" if rep.get('stopped') else ''))
            if run.out_of_time():
                break
    except (A.BudgetExceeded, A.BelowFloor) as e:
        print(f'stopped: {e}')
    finally:
        run.save(push=True)
    print(f'backfill: {A.used():,} credits used this run, {A.remaining() if A.remaining() is not None else "?"} remaining')
    return 0


# ------------------------------------------------------------ opening lines, every market
# --opens (Chris, Dec 9: "The Tell", the open-to-close move on every market): the
# morning line of every finished game that has a closing line and no open yet,
# every sport, segment and market (wanted(): ml / ats / total / ml3 / btts / nrfi_yrfi
# and the full game; team totals have --tt-opens). Asked earliest first:
#   1. the morning: 10 AM ET on the game's date (football: 10 AM ET two days before),
#      the full game for the whole slate in one bulk snapshot, the first segments
#      per game;
#   2. only what the morning didn't have, per game, 3 hours before the start
#      (football 6).
# A snapshot at or after the start is never taken. Rows go to the day file's `open`
# (as the live pull's and --tt-opens' do), with `open_at` {seg: {market: snapshot}}.
OPENS_LATE = {'nfl': 6, 'ncaaf': 6}   # hours before the start for the second ask (else 3)
# --opens --morning (Chris, Dec 9): the same 10 AM morning line for games that already have the
# live pull's first-seen open, so every season compares on one kind of open (the three-season
# backtest). Kept apart in `open_am` / `open_am_at`, so the site's Open column doesn't change.
FIELDS = {False: ('open', 'open_at', 'opens'), True: ('open_am', 'open_am_at', 'opens_am')}
OPENS_EARLY_DAYS = {'nfl': 2, 'ncaaf': 2}   # the morning ask, days before the game's date (else 0)


def opens_times(sport, day, t0):
    """The two asks for a game starting t0 on ET date `day`: [morning, late], each before the start."""
    d = datetime.fromisoformat(day) - timedelta(days=OPENS_EARLY_DAYS.get(sport, 0))
    morning = d.replace(hour=10, tzinfo=A.ET).astimezone(timezone.utc)
    late = t0 - timedelta(hours=OPENS_LATE.get(sport, 3))
    out = [t for t in (morning, late) if t < t0 - timedelta(minutes=30)]
    return sorted(set(out))


def _site_open(sport, day, away, home):
    """The site's own odds file's open for this game (the live pull's), {seg: {market}}."""
    sp = sports.BY_KEY.get(sport) or {}
    doc = read_json(os.path.join(A.ROOT, sp.get('slug', sport), 'odds', f'{day}.json'), {})
    for x in doc.get('games') or []:
        if x.get('away') == away and x.get('home') == home:
            out = {k: set((v or {}).keys()) for k, v in (x.get('open') or {}).items()}
            for k, v in (((x.get('full') or {}).get('open')) or {}).items():
                out.setdefault(k, set()).update((v or {}).keys())
            return out
    return {}


def all_opens_pending(run, sport, which, morning=False):
    """(season, {date: [game + want]}): finished games with a closing line in some
    market and no open in it, not tried yet. want: [(seg, market, api key)].
    morning: games with no morning line (open_am) yet, whatever open the live pull saved."""
    okey, _, skey = FIELDS[morning]
    seasons = seasons_for(sport)
    if which not in seasons:
        return None, {}
    season, games = seasons[which]
    today = datetime.now(A.ET).date().isoformat()
    hist = run.hist(sport, season)['games']
    shown = have(sport)
    done = run.state.setdefault(skey, {}).setdefault(sport, {}).setdefault(str(season), {})
    keys = wanted(sport)
    days = {}
    for g in games:
        key = f"{g['date']}|{g['away']}|{g['home']}"
        if g['date'] >= today or done.get(key):
            continue
        segs = (hist.get(key) or {}).get('segments') or {}
        day = run.day(sport, g['date'])['games'].get(f"{g['away']}|{g['home']}") or {}
        live, opened = day.get('close') or {}, day.get(okey) or {}
        site = _site_open(sport, g['date'], g['away'], g['home']) if which == 'this' and not morning else {}
        if morning and not site_or_open(sport, g, day):
            continue   # no live open: --opens (not --morning) fills its morning line as its open
        if morning:
            have_am = day.get('open_at') or {}   # a backfilled open already is the morning line
            opened = {sg: dict(ms, **{m: 1 for m in (have_am.get(sg) or {})}) for sg, ms in opened.items()} or \
                     {sg: {m: 1 for m in ms} for sg, ms in have_am.items()}
        want = [(seg, m, k) for seg, m, k in keys
                if (m in (segs.get(seg) or {}) or m in (live.get(seg) or {}) or m in (shown.get(key, {}).get(seg) or ()))
                and m not in (opened.get(seg) or {}) and m not in site.get(seg, set())]
        if want:
            days.setdefault(g['date'], []).append(dict(g, want=want))
    return season, days


def site_or_open(sport, g, day):
    """Whether the live pull saved an open for this game: the site's odds file has one, or the day
    file has an open market the backfill didn't write (the backfill's carry open_at)."""
    if _site_open(sport, g['date'], g['away'], g['home']):
        return True
    back = day.get('open_at') or {}
    return any(m != 'tt' and m not in (back.get(sg) or {})
               for sg, ms in (day.get('open') or {}).items() for m in (ms or {}))


def all_opens_estimate(days, sport):
    """Most credits: a day's events and its bulk morning snapshot, then both asks for every first-segment market."""
    seg = sum(len([w for w in g['want'] if w[0] != 'game']) for v in days.values() for g in v)
    game = sum(1 for v in days.values() for g in v if any(w[0] == 'game' for w in g['want']))
    return len(days) * (1 + 10 * len(A.GAME)) + 10 * 2 * seg + 10 * len(A.GAME) * game


def all_opens_day(run, sport, season, day, games, rep, morning=False):
    okey, akey, skey = FIELDS[morning]
    start = datetime.fromisoformat(day).replace(tzinfo=A.ET)
    snap = A.historical_events(sport, datetime.fromisoformat(day).replace(hour=14, tzinfo=timezone.utc),
                               start, start + timedelta(days=1)) or {}
    pairs, _ = A.match(sport, snap.get('data') or [], games)
    done = run.state[skey][sport][str(season)]
    matched = {f"{g['date']}|{g['away']}|{g['home']}" for _, g, _ in pairs}
    for g in games:
        key = f"{g['date']}|{g['away']}|{g['home']}"
        if key not in matched:
            rep['unmatched'].append(key)   # not marked: tried again next run
    if not pairs:
        return
    doc = run.day(sport, day)
    t0s = {}
    for e, g, flipped in pairs:
        t0 = A.parse(e['commence_time'])
        if sport in INDOOR:
            ours = A.parse(g.get('start'))
            if ours and not A.tbd(ours) and ours < t0:
                t0 = ours
        t0s[e['id']] = t0
    # the full game for the whole slate: one bulk snapshot at the morning ask
    bulk = {}
    if any(w[0] == 'game' for _, g, _ in pairs for w in g['want']):
        morning = min(opens_times(sport, day, max(t0s.values())) or [None], key=lambda t: t or datetime.max.replace(tzinfo=timezone.utc))
        if morning:
            data = A.historical_odds(sport, morning, list(A.GAME.values())) or {}
            ts = data.get('timestamp')
            for ev in data.get('data') or []:
                bulk[ev.get('id')] = (ts, ev)
    for e, g, flipped in pairs:
        key = f"{g['date']}|{g['away']}|{g['home']}"
        away_name, home_name = (e['home_team'], e['away_team']) if flipped else (e['away_team'], e['home_team'])
        t0 = t0s[e['id']]
        want, got = list(g['want']), {}

        def take(bookmakers, ts, asked):
            _, books = closing(sport, bookmakers, asked, away_name, home_name)
            for seg, m, k in asked:
                if (books.get(seg) or {}).get(m) and (seg, m, k) in want:
                    got[(seg, m)] = (books[seg][m], ts)
                    want.remove((seg, m, k))
        ts, ev = bulk.get(e['id'], (None, None))
        bulk_ok = bool(ev and ts and A.parse(ts) < t0)
        if bulk_ok:
            take(ev.get('bookmakers'), ts, [w for w in want if w[0] == 'game'])
        for i, at in enumerate(opens_times(sport, day, t0)):
            # the morning's full game came in bulk; a game the bulk missed asks for it here
            asked = [w for w in want if w[0] != 'game' or i > 0 or not bulk_ok]
            if not asked:
                continue
            resp = A.historical_event_odds(sport, e['id'], at, [k for _, _, k in asked]) or {}
            if not resp.get('timestamp') or not (A.parse(resp['timestamp']) < t0):
                continue
            take((resp.get('data') or {}).get('bookmakers'), resp['timestamp'], asked)
        if not got:
            done[key] = 'no line'
            rep['no_line'] += 1
            continue
        row = doc['games'].setdefault(f"{g['away']}|{g['home']}", {'away': g['away'], 'home': g['home'], 'start': g.get('start')})
        for (seg, m), (rows, ts) in got.items():
            row.setdefault(okey, {}).setdefault(seg, {})[m] = rows
            row.setdefault(akey, {}).setdefault(seg, {})[m] = ts
            rep['filled'][f'{seg} {m}'] = rep['filled'].get(f'{seg} {m}', 0) + 1
        done[key] = 'filled' if not want else 'partial'
        rep['saved'] += 1


def all_opens_run(run, sports_, whiches, morning=False):
    """--opens: the plan and its estimate before the first paid call, then the run."""
    plan = [(s, w) for w in whiches for s in ORDER if s in sports_]
    total = 0
    for s, w in plan:
        season, days = all_opens_pending(run, s, w, morning)
        est = all_opens_estimate(days, s) if days else 0
        total += est
        print(f"estimate {s} {w} season ({season}) opens: {sum(len(v) for v in days.values())} games on "
              f"{len(days)} days, at most {est:,} credits (usually well under: the second ask is only for what's missing)")
    print(f'estimate total: at most {total:,} credits (this run stops at {A.BUDGET:,})')
    if total > MAX_ESTIMATE:
        print(f'note: the estimate is over {MAX_ESTIMATE:,}; this run spends at most {A.BUDGET:,} and the next resumes')
    try:
        for s, w in plan:
            season, days = all_opens_pending(run, s, w, morning)
            rep = {'sport': s, 'season': season, 'segment': 'open_am' if morning else 'open', 'games_todo': sum(len(v) for v in days.values()),
                   'saved': 0, 'no_line': 0, 'unmatched': [], 'filled': {}, 'credits': 0}
            run.report[(s, w, 'open_am' if morning else 'open')] = rep
            used0 = A.used()
            for day in sorted(days, reverse=True):
                if run.out_of_time():
                    rep['stopped'] = 'time limit (5h30m); the next run resumes'
                    break
                all_opens_day(run, s, season, day, days[day], rep, morning)
                rep['credits'] = A.used() - used0
                run.save()
                run.maybe_commit()
            print(f"{s} {season} opens: {rep['games_todo']} to do, {rep['saved']} saved, {rep['no_line']} no line, "
                  f"{len(rep['unmatched'])} unmatched, {rep['credits']:,} credits {rep['filled']}"
                  + (f" ({rep['stopped']})" if rep.get('stopped') else ''))
            if run.out_of_time():
                break
    except (A.BudgetExceeded, A.BelowFloor) as e:
        print(f'stopped: {e}')
    finally:
        run.save(push=True)
    print(f'backfill: {A.used():,} credits used this run, {A.remaining() if A.remaining() is not None else "?"} remaining')
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--sport', default='all')
    ap.add_argument('--season', default='this', choices=('this', 'last', 'both', 'third', 'all'),
                    help='both: this and last; third: the season before last; all: the three kept')
    ap.add_argument('--max-credits', type=int, default=400_000)
    ap.add_argument('--commit', action='store_true', help='commit and push every 30 minutes and at the end')
    ap.add_argument('--clear-game', action='store_true', help='drop the saved full-game lines (no API calls)')
    ap.add_argument('--retry-game', action='store_true', help='retry the games with no full-game line (no API calls)')
    ap.add_argument('--retry-late', action='store_true',
                    help='drop and retry the indoor games saved from a snapshot after ESPN\'s start (no API calls)')
    ap.add_argument('--regrade', action='store_true', help='pick every saved line again from its book rows (no API calls)')
    ap.add_argument('--retry-missing', action='store_true',
                    help='retry the filled games still missing a market with no book rows (no API calls)')
    ap.add_argument('--second-half', action='store_true',
                    help='the 2nd half lines (NHL: the full game after the 1st) of past games, at the typical time to the break')
    ap.add_argument('--team-totals', action='store_true',
                    help='each team\'s total (A.TT segments) of past games, 5 minutes before the start')
    ap.add_argument('--tt-opens', action='store_true',
                    help='team total opening lines of past games (the earliest snapshot that has them); '
                         'with --team-totals, the closing lines first')
    ap.add_argument('--alt-lines', action='store_true',
                    help='drop the saved alternate spread / total rows and pick those lines again (no API calls)')
    ap.add_argument('--morning', action='store_true',
                    help='with --opens: the 10 AM morning line for games that already have the live open (kept as open_am)')
    ap.add_argument('--opens', action='store_true',
                    help='opening (morning) lines of past games, every market and segment (The Tell)')
    args = ap.parse_args(argv)
    todo_sports = ORDER if args.sport == 'all' else [args.sport]
    if args.alt_lines:
        for s in todo_sports:
            r = alt_lines(s)
            print(f"{s}: {r['games']} games, {r['lines']} saved lines changed, rows dropped: "
                  + (', '.join(f'{b} {n}' for b, n in sorted(r['rows'].items(), key=lambda x: -x[1])) or 'none'))
        return 0
    whiches = {'both': ['this', 'last'], 'all': ['this', 'last', 'third']}.get(args.season, [args.season])
    run = Run(args.max_credits, args.commit)
    tt_sports = TT_ORDER if args.sport == 'all' else args.sport.split(',')
    if args.opens:
        return all_opens_run(run, todo_sports if args.sport == 'all' else args.sport.split(','), whiches, args.morning)
    if args.team_totals and args.tt_opens:
        team_totals_run(run, tt_sports, whiches)
        return opens_run(run, tt_sports, whiches)
    if args.tt_opens:
        return opens_run(run, tt_sports, whiches)
    if args.team_totals:
        return team_totals_run(run, tt_sports, whiches)
    if args.second_half:
        return second_half(run, BREAK_ORDER if args.sport == 'all' else [args.sport], whiches)
    if args.regrade:
        import fetch_odds_unabated as U
        for s in todo_sports:
            for w in whiches:
                season = (seasons_for(s).get(w) or (None,))[0]
                if season is not None:
                    print(f'{s} {season}: {regrade(run, s, season)}')
        print('books dropped as outliers (rows): ' + ', '.join(f'{b} {n}' for b, n in sorted(U.OUTLIERS.items(), key=lambda x: -x[1])))
        run.save()
        return 0
    if args.retry_late:
        for s in todo_sports:
            for w in whiches:
                season = (seasons_for(s).get(w) or (None,))[0]
                keys = retry_late(run, s, season) if season is not None else []
                if keys:
                    print(f'{s} {season}: {len(keys)} games saved after the start will be tried again: {", ".join(keys)}')
        run.save()
        return 0
    if args.clear_game or args.retry_game or args.retry_missing:
        for s in todo_sports:
            for w in whiches:
                season = (seasons_for(s).get(w) or (None,))[0]
                if season is not None and args.clear_game:
                    print(f'{s} {season}: cleared the full-game line of {clear_game(run, s, season)} games')
                elif season is not None and args.retry_game:
                    print(f'{s} {season}: {retry_game(run, s, season)} games with no full-game line will be tried again')
                elif season is not None:
                    print(f'{s} {season}: {retry_missing(run, s, season)} games missing a market will be tried again')
        run.save()
        return 0
    plan = [(s, w) for w in whiches for s in todo_sports]   # this season (all sports) first, then last
    est = {}
    for s, w in plan:
        season, days = pending(run, s, w)
        est[(s, w)] = estimate(days, s)
        print(f"estimate {s} {w} season ({season}): {sum(len(v) for v in days.values())} games on {len(days)} days, "
              f"at most {est[(s, w)]:,} credits")
    total = sum(est.values())
    print(f'estimate total: at most {total:,} credits (this run stops at {args.max_credits:,})')
    if total > MAX_ESTIMATE:
        print(f'stopped: the estimate is over {MAX_ESTIMATE:,}')
        return 1
    reports = []
    try:
        for s, w in plan:
            if run.out_of_time():
                break
            reports.append(run_sport(run, s, w))
            print(summary(reports[-1]))
    except (A.BudgetExceeded, A.BelowFloor) as e:
        print(f'stopped: {e}')
    finally:   # a crash keeps what it did
        run.save(push=True)
    print(f'backfill: {A.used():,} credits used this run, {A.remaining() if A.remaining() is not None else "?"} remaining')
    return 0


def summary(rep):
    lines = [f"{rep['sport']} {rep['season']}: {rep['games_todo']} games to fill, {rep['credits']:,} credits"]
    if rep.get('note'):
        lines.append('  ' + rep['note'])
    if rep['filled']:
        lines.append('  filled: ' + ', '.join(f'{k} {v}' for k, v in sorted(rep['filled'].items())))
    if rep['no_market']:
        lines.append('  no line from the API: ' + ', '.join(f'{k} {v}' for k, v in sorted(rep['no_market'].items())))
    if rep['unmatched']:
        lines.append(f"  unmatched games: {len(rep['unmatched'])} (e.g. {', '.join(rep['unmatched'][:5])})")
    if rep['empty']:
        lines.append(f"  matched but no lines: {len(rep['empty'])} (e.g. {', '.join(rep['empty'][:5])})")
    if rep['unmatched_events']:
        lines.append(f"  API events with no game of ours: {len(rep['unmatched_events'])}")
        lines += ['    ' + x for x in rep['unmatched_events']]
    if rep['game_minutes']:
        m = sorted(rep['game_minutes'])
        lines.append(f"  full-game snapshot before the start: median {m[len(m) // 2]} min, max {m[-1]} min")
    if rep['big_ml']:
        lines.append(f"  check: full-game ML 1000+ or both sides plus: {len(rep['big_ml'])} ({', '.join(rep['big_ml'][:10])})")
    if rep.get('stopped'):
        lines.append('  ' + rep['stopped'])
    return '\n'.join(lines)


if __name__ == '__main__':
    sys.exit(main())
