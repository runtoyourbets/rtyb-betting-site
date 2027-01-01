"""
NHL shot data for the Run To Your Bets xG model (Chris, Dec 11: the "RTYB Edge" rabbit hole).

From the NHL's free play-by-play (api-web.nhle.com/v1/gamecenter/{id}/play-by-play), every
unblocked and blocked shot attempt and every goal of every regular-season game, with what the
model needs: where it came from, the shot type, the strength (situationCode), the goalie in net
and the play just before it (rebound / rush context). Our own data, our own model: nothing from
MoneyPuck or Natural Stat Trick.

  data_feed/nhl_shots/{season}.json.gz   {"games": {game id: {"d": date, "h": home, "a": away,
                                           "hs": final, "as": final, "s": [shot rows], "n": {scorer id: name}}}}

A shot row: [period, seconds into the period, event (0 shot on goal, 1 missed, 2 blocked, 3 goal),
home (1 / 0), x, y, shot type, situationCode, goalie in net (0: empty net), shooter,
previous event type, seconds since it, same team (1 / 0), previous x, previous y].

  python3 scripts/nhl_pbp.py                  the last three seasons and this one (only what's missing)
  python3 scripts/nhl_pbp.py 20252026         one season
Runs in GitHub Actions (.github/workflows/nhl_pbp.yml): the NHL's API isn't reachable from Claude's workspace.
"""
import gzip
import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fetch_schedule import fetch_json  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'data_feed', 'nhl_shots')
SEASONS = ['20232024', '20242025', '20252026', '20262027']
MAX_GAMES = 1312          # a regular season (32 teams x 82 / 2)
SHOTS = {'shot-on-goal': 0, 'missed-shot': 1, 'blocked-shot': 2, 'goal': 3}
PREV = {'faceoff': 'F', 'hit': 'H', 'takeaway': 'T', 'giveaway': 'G', 'shot-on-goal': 'S', 'missed-shot': 'M',
        'blocked-shot': 'B', 'goal': 'L', 'penalty': 'P', 'stoppage': 'X', 'period-start': 'X',
        'delayed-penalty': 'D'}
DONE = ('OFF', 'FINAL')
WORKERS = 8


def secs(t):
    try:
        m, s = (t or '0:0').split(':')
        return int(m) * 60 + int(s)
    except ValueError:
        return 0


def game_rows(pbp):
    """The game's record, or None when it isn't finished."""
    if not pbp or pbp.get('gameState') not in DONE:
        return None
    home_id = (pbp.get('homeTeam') or {}).get('id')
    rows, prev = [], None
    for p in pbp.get('plays') or []:
        kind = p.get('typeDescKey')
        d = p.get('details') or {}
        per = (p.get('periodDescriptor') or {}).get('number') or 0
        t = secs(p.get('timeInPeriod'))
        if kind in SHOTS and per <= 4:   # regulation and the 5-minute overtime (no shootout)
            team = d.get('eventOwnerTeamId')
            shooter = d.get('shootingPlayerId') or d.get('scoringPlayerId') or 0
            pr = prev if prev and prev[0] == per else None
            rows.append([per, t, SHOTS[kind], int(team == home_id), d.get('xCoord'), d.get('yCoord'),
                         d.get('shotType') or '', p.get('situationCode') or '', d.get('goalieInNetId') or 0, shooter,
                         pr[2] if pr else '', (t - pr[1]) if pr else -1, int(pr[3] == team) if pr else -1,
                         pr[4] if pr else None, pr[5] if pr else None])
        if kind in PREV:
            prev = (per, t, PREV[kind], d.get('eventOwnerTeamId'), d.get('xCoord'), d.get('yCoord'))
    # the goal scorers' names (Run It Back, Chris Dec 15): {player id: "First Last"}
    scorers = {r[9] for r in rows if r[2] == 3 and r[9]}
    names = {}
    for x in pbp.get('rosterSpots') or []:
        if x.get('playerId') in scorers:
            names[str(x['playerId'])] = f"{(x.get('firstName') or {}).get('default', '')} {(x.get('lastName') or {}).get('default', '')}".strip()
    return {'d': pbp.get('gameDate'), 'h': (pbp.get('homeTeam') or {}).get('abbrev'),
            'a': (pbp.get('awayTeam') or {}).get('abbrev'),
            'hs': (pbp.get('homeTeam') or {}).get('score'), 'as': (pbp.get('awayTeam') or {}).get('score'), 's': rows, 'n': names}


def path_of(season):
    return os.path.join(OUT, f'{season}.json.gz')


def load(season):
    try:
        with gzip.open(path_of(season), 'rt', encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return {'games': {}}


def season(s):
    doc = load(s)
    have = doc.setdefault('games', {})
    todo = [f'{s[:4]}02{n:04d}' for n in range(1, MAX_GAMES + 1) if f'{s[:4]}02{n:04d}' not in have]
    if not todo:
        print(f'{s}: {len(have)} games, nothing new')
        return

    def one(gid):
        return gid, game_rows(fetch_json(f'https://api-web.nhle.com/v1/gamecenter/{gid}/play-by-play', timeout=30))
    got = 0
    with ThreadPoolExecutor(WORKERS) as pool:
        for gid, rec in pool.map(one, todo):
            if rec:
                have[gid] = rec
                got += 1
    os.makedirs(OUT, exist_ok=True)
    with gzip.open(path_of(s), 'wt', encoding='utf-8') as f:
        json.dump(doc, f, separators=(',', ':'))
    print(f'{s}: {got} new games, {len(have)} in all, {sum(len(g["s"]) for g in have.values())} shot attempts')


def event_of(pbp):
    """A special game's name (the Winter Classic, a Stadium Series game), without the sponsor's "Discover"; else None."""
    name = ((pbp.get('specialEvent') or {}).get('name') or {}).get('default') or ''
    return name.replace('Discover ', '').strip() or None


def night(days):
    """The nights' finals for Run It Back (Chris, Jan 1): every goal, scorer and clock, and a special game's name, right
    after the last game. data_feed/pbp/nhl/{date}.json {"games": {id: game_rows + "ev"}}; only games still missing."""
    try:
        with open(os.path.join(ROOT, 'nhl', 'sport.json'), encoding='utf-8') as f:
            slate = json.load(f).get('games') or {}
    except (OSError, ValueError):
        return
    total = 0
    for day in days:
        ids = [str(g['id']) for g in slate.get(day) or [] if g.get('state') == 'final' and g.get('id')]
        path = os.path.join(ROOT, 'data_feed', 'pbp', 'nhl', f'{day}.json')
        try:
            with open(path, encoding='utf-8') as f:
                doc = json.load(f)
        except (OSError, ValueError):
            doc = {'games': {}}
        todo = [i for i in ids if i not in doc['games']]
        if not todo:
            continue
        with ThreadPoolExecutor(WORKERS) as pool:
            got = list(pool.map(lambda i: (i, fetch_json(f'https://api-web.nhle.com/v1/gamecenter/{i}/play-by-play', timeout=30)), todo))
        for i, pbp in got:
            rec = game_rows(pbp)
            if rec:
                rec['s'] = [r for r in rec['s'] if r[2] == 3]   # the goals are all Run It Back needs
                doc['games'][i] = {**rec, 'd': day, 'ev': event_of(pbp)}
                total += 1
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, 'w', encoding='utf-8') as f:
            json.dump(doc, f, separators=(',', ':'))
    print(f'pbp: {total} hockey games')


if __name__ == '__main__':
    for s in (sys.argv[1:] or SEASONS):
        season(s)
