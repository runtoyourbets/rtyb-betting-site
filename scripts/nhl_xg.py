"""
Run To Your Bets xG (Chris, Dec 11: the "RTYB Edge" rabbit hole). Our own expected-goals model on the
NHL's play-by-play (scripts/nhl_pbp.py), nothing from MoneyPuck or Natural Stat Trick.

The model: a logistic regression on every unblocked shot attempt (shot on goal, miss, goal; blocked
shots have the block's spot, not the shooter's): distance and angle to the net the team attacks,
shot type, strength (5v5, power play, shorthanded, empty net), rebound (a shot by the same team
within 3 seconds), rush (the play before it in the neutral or the other zone within 4 seconds),
the distance the puck moved since the play before, and the period. Trained on the 2023-24 and
2024-25 seasons, checked on 2025-26, which it never saw, then fit on all three for the scores.

High-danger chance: an unblocked attempt with xG of 0.15+ (the inner slot, rebounds, rushes in close).

  data_feed/nhl_xg/games.json  {game id: {d, h, a, hs, as, home / away: {g, xg, xg5, xg1, g1, hd, sa}}}
  data_feed/nhl_xg/model.json  the coefficients and the check on the season it never saw

  python3 scripts/nhl_xg.py
"""
import gzip
import json
import math
import os
from collections import defaultdict

import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import log_loss, roc_auc_score

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHOTS = os.path.join(ROOT, 'data_feed', 'nhl_shots')
OUT = os.path.join(ROOT, 'data_feed', 'nhl_xg')
SEASONS = ['20232024', '20242025', '20252026', '20262027']
TRAIN, CHECK = ['20232024', '20242025'], '20252026'
CODE = {'ANA': 'ANH', 'LAK': 'LA', 'NJD': 'NJ', 'SJS': 'SJ', 'TBL': 'TB'}   # the NHL's codes -> the site's
TYPES = ['wrist', 'snap', 'slap', 'backhand', 'tip-in', 'deflected', 'wrap-around', 'poke', 'bat', 'between-legs', 'cradle']
HD = 0.15


def load(season):
    with gzip.open(os.path.join(SHOTS, f'{season}.json.gz'), 'rt', encoding='utf-8') as f:
        return json.load(f)['games']


def sides(game):
    """{(period, home 1/0): +1 or -1}: the end each team attacks, from where its shots come from."""
    xs = defaultdict(list)
    for r in game['s']:
        if r[2] != 2 and r[4] is not None:
            xs[(r[0], r[3])].append(r[4])
    out = {}
    for k, v in xs.items():
        v.sort()
        out[k] = 1 if v[len(v) // 2] >= 0 else -1
    for (p, h), s in list(out.items()):   # a team with no shots in a period: the other way from its opponent
        out.setdefault((p, 1 - h), -s)
    return out


def strength(r):
    """(skaters for, skaters against, empty net against) for the shooting team."""
    sc = r[7] or '1551'
    try:
        ag, ask, hsk, hg = int(sc[0]), int(sc[1]), int(sc[2]), int(sc[3])
    except (ValueError, IndexError):
        ag, ask, hsk, hg = 1, 5, 5, 1
    if r[3]:
        return hsk, ask, int(ag == 0 or r[8] == 0)
    return ask, hsk, int(hg == 0 or r[8] == 0)


def features(game):
    """[(row, feature vector)] for the game's unblocked attempts."""
    sd = sides(game)
    out = []
    for r in game['s']:
        if r[2] == 2 or r[4] is None:
            continue
        s = sd.get((r[0], r[3]), 1 if r[4] >= 0 else -1)
        x, y = r[4] * s, r[5] * s                     # the attacked net at x = +89
        dx = 89 - x
        dist = math.hypot(dx, y)
        ang = math.degrees(math.atan2(abs(y), dx)) if dx > 0 else 90.0
        sf, sa, en = strength(r)
        gap, same = r[11], r[12]
        reb = int(r[10] in ('S', 'M', 'B') and same == 1 and 0 <= gap <= 3)
        px = (r[13] * s) if r[13] is not None else None
        rush = int(px is not None and px < 25 and 0 <= gap <= 4 and r[10] in ('T', 'G', 'H', 'F', 'S', 'M', 'B'))
        moved = math.hypot((r[13] - r[4]) if r[13] is not None else 0, (r[14] - r[5]) if r[14] is not None else 0) if 0 <= gap <= 4 else 0
        t = r[6] if r[6] in TYPES else 'wrist'
        v = [dist, math.log1p(dist), ang, ang * ang / 100.0, reb, rush, min(moved, 120) / 10.0,
             int(sf > sa), int(sf < sa), en, int(r[0] == 4), dist * reb, ang * reb / 10.0]
        v += [int(t == k) for k in TYPES[1:]]
        out.append((r, v))
    return out


def matrix(games):
    X, y = [], []
    for g in games.values():
        for r, v in features(g):
            X.append(v)
            y.append(int(r[2] == 3))
    return np.array(X, dtype=float), np.array(y)


def fit(X, y):
    m = LogisticRegression(max_iter=2000, C=1.0)
    m.fit(X, y)
    return m


def team_lines(game, model):
    """Per side: goals, xG (all, 5v5, 1st period), 1st-period goals, high-danger chances, attempts."""
    out = {'home': defaultdict(float), 'away': defaultdict(float)}
    rows = features(game)
    p = model.predict_proba(np.array([v for _, v in rows], dtype=float))[:, 1] if rows else []
    for (r, v), q in zip(rows, p):
        side = out['home' if r[3] else 'away']
        sf, sa, en = strength(r)
        side['xg'] += q
        side['sa'] += 1
        if sf == 5 and sa == 5 and not en:
            side['xg5'] += q
        if r[0] == 1:
            side['xg1'] += q
            side['g1'] += int(r[2] == 3)
        if q >= HD:
            side['hd'] += 1
        side['g'] += int(r[2] == 3)
    return {k: {a: round(b, 3) for a, b in v.items()} for k, v in out.items()}


def main():
    data = {s: load(s) for s in SEASONS}
    Xt, yt = matrix({k: v for s in TRAIN for k, v in data[s].items()})
    Xc, yc = matrix(data[CHECK])
    m = fit(Xt, yt)
    pc = m.predict_proba(Xc)[:, 1]
    check = {'season': CHECK, 'shots': int(len(yc)), 'goals': int(yc.sum()), 'xg': round(float(pc.sum()), 1),
             'log_loss': round(float(log_loss(yc, pc)), 4), 'base_log_loss': round(float(log_loss(yc, np.full(len(yc), yt.mean()))), 4),
             'auc': round(float(roc_auc_score(yc, pc)), 4)}
    print('check on', check)
    Xa, ya = matrix({k: v for s in SEASONS[:3] for k, v in data[s].items()})
    m = fit(Xa, ya)   # the scores: fit on the three full seasons
    games = {}
    for s in SEASONS:
        for gid, g in data[s].items():
            games[gid] = {'season': s, 'd': g['d'], 'h': CODE.get(g['h'], g['h']), 'a': CODE.get(g['a'], g['a']),
                          'hs': g.get('hs'), 'as': g.get('as'), **team_lines(g, m)}
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, 'games.json'), 'w') as f:
        json.dump(games, f, separators=(',', ':'))
    with open(os.path.join(OUT, 'model.json'), 'w') as f:
        json.dump({'features': 'dist, log dist, angle, angle^2/100, rebound, rush, moved/10, PP, SH, empty net, OT, '
                   'dist*rebound, angle*rebound/10, shot types ' + ', '.join(TYPES[1:]),
                   'coef': [round(float(c), 5) for c in m.coef_[0]], 'intercept': round(float(m.intercept_[0]), 5),
                   'check': check, 'high_danger': HD}, f, indent=1)
    print(f'{len(games)} games scored')


if __name__ == '__main__':
    main()
