"""
College Baseball: every Division I team (Chris, Dec 8). Run once, offline (no network):

  python3 scripts/ncaabase_teams.py          # writes data_seed/teams/ncaabase.json, remaps the game files

The 98 teams of the old list keep their entries. Every other school in the season
files whose name matches a Division I basketball school (data_seed/teams/ncaab.json:
code, slug, colors) joins with its baseball ESPN id. Its baseball conference comes from
the data, not basketball membership: the conference tournament it played in (ESPN's
note, "Big East Tournament - Final"), else the teams it played conference games
against (conf_game), else basketball's conference (BASEBALL_CONF fixes the known
exceptions). Games saved as "espn-<id>" are renamed to the new slugs.
"""
import collections
import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEAMS = os.path.join(ROOT, 'data_seed', 'teams')
GAMES = os.path.join(ROOT, 'data_seed', 'games', 'ncaabase')
SEASON = 2026
# a conference tournament's name in ESPN's notes -> the teams file's conference name
TOURNEY_CONF = {
    'ACC': 'Atlantic Coast Conference', 'SEC': 'Southeastern Conference', 'Big 12': 'Big 12 Conference',
    'Big Ten': 'Big Ten Conference', 'Sun Belt': 'Sun Belt Conference', 'American Conference': 'American Conference',
    'Big West': 'Big West Conference', 'ASUN': 'Atlantic Sun Conference', 'America East': 'America East Conference',
    'Atlantic 10': 'Atlantic 10 Conference', 'Big East': 'Big East Conference', 'Big South': 'Big South Conference',
    'CAA': 'Coastal Athletic Association', 'Conference USA': 'Conference USA', 'Horizon League': 'Horizon League',
    'Ivy League': 'Ivy League', 'MAAC': 'Metro Atlantic Athletic Conference', 'MAC': 'Mid-American Conference',
    'Missouri Valley': 'Missouri Valley Conference', 'Mountain West': 'Mountain West Conference',
    'NEC': 'Northeast Conference', 'Ohio Valley': 'Ohio Valley Conference', 'Patriot League': 'Patriot League',
    'SWAC': 'Southwestern Athletic Conference', 'SoCon': 'Southern Conference', 'Southland': 'Southland Conference',
    'Summit League': 'Summit League', 'WAC': 'Western Athletic Conference', 'WCC': 'West Coast Conference',
}
# schools with baseball and no basketball entry, or a baseball home unlike basketball's
EXTRA = {'Dallas Baptist Patriots': {'code': 'DBU', 'short': 'Dallas Baptist', 'location': 'Dallas Baptist',
                                     'nickname': 'Patriots', 'color': '002d62', 'conference': 'Conference USA'}}
BASEBALL_CONF = {'Oregon State Beavers': 'Independent'}   # 2026: no baseball conference (Pac-12 from 2027)
BB_RENAME = {'Metro Conference': 'Metro Atlantic Athletic Conference'}   # basketball's file names the MAAC this way


def read(p):
    with open(p, encoding='utf-8') as f:
        return json.load(f)


def main():
    doc = read(os.path.join(TEAMS, 'ncaabase.json'))
    have = {t['slug']: t for t in doc['teams']}
    bb = {t['name']: t for t in read(os.path.join(TEAMS, 'ncaab.json'))['teams']}
    files = {y: os.path.join(GAMES, f'{y}.json') for y in (2025, 2026) if os.path.exists(os.path.join(GAMES, f'{y}.json'))}
    seasons = {y: read(p) for y, p in files.items()}
    games = [g for d in seasons.values() for g in d['games'].values()]
    names = {}
    for g in games:
        for s in ('away', 'home'):
            if str(g[s]).startswith('espn-') and not str(g[s]).startswith('espn--'):
                names[g[s]] = g[s + '_name']
    # the conference tournament each team played in (this season)
    tour = collections.defaultdict(collections.Counter)
    for g in seasons.get(SEASON, {}).get('games', {}).values():
        n = g.get('note') or ''
        m = re.match(r'^(.*?) (Tournament|Championship)( - |$)', n)
        if m and 'NCAA' not in n and 'College World' not in n and m.group(1) in TOURNEY_CONF:
            for s in ('away', 'home'):
                tour[g[s]][TOURNEY_CONF[m.group(1)]] += 1
    # conference opponents: the most common conference among a team's conf_game opponents, once known
    opp = collections.defaultdict(list)
    for g in seasons.get(SEASON, {}).get('games', {}).values():
        if g.get('conf_game') and g.get('season_type') == 2:
            opp[g['away']].append(g['home'])
            opp[g['home']].append(g['away'])
    conf = {s: t['conference'] for s, t in have.items()}
    for s, c in tour.items():
        conf.setdefault(s, c.most_common(1)[0][0])
    for _ in range(3):
        for s, os_ in opp.items():
            if s not in conf:
                c = collections.Counter(conf[o] for o in os_ if o in conf)
                if c:
                    conf[s] = c.most_common(1)[0][0]
    added, remap = [], {}
    for eslug, name in sorted(names.items(), key=lambda x: x[1]):
        base = bb.get(name)
        extra = EXTRA.get(name)
        if not base and not extra:
            continue   # not Division I
        if base:
            t = {k: base.get(k) for k in ('code', 'name', 'short', 'location', 'nickname', 'slug', 'color')}
        else:
            t = dict(name=name, slug=re.sub(r'[^a-z0-9]+', '-', name.lower()).strip('-'), **{k: v for k, v in extra.items() if k != 'conference'})
        if t['slug'] in have:
            continue
        t['conference'] = BASEBALL_CONF.get(name) or conf.get(eslug) or (extra or {}).get('conference') or (base or {}).get('conference')
        t['conference'] = BB_RENAME.get(t['conference'], t['conference'])
        t['division'] = None
        t['espn_id'] = eslug[len('espn-'):]
        added.append(t)
        remap[eslug] = t['slug']
    doc['teams'] = sorted(doc['teams'] + added, key=lambda t: t['name'])
    doc['note'] = ('College Baseball (Dec 8, 2026): every Division I school (scripts/ncaabase_teams.py). The Power 4 '
                   '(SEC, ACC, Big 12, Big Ten) are the featured conferences; the rest show under All. Baseball '
                   'conference from the conference tournament played in, else conference opponents, else basketball.')
    doc['fetched'] = doc.get('fetched')
    with open(os.path.join(TEAMS, 'ncaabase.json'), 'w', encoding='utf-8') as f:
        json.dump(doc, f, indent=1, ensure_ascii=False)
        f.write('\n')
    for t in doc['teams']:   # every listed team saved as espn-<id> (a re-run, or games fetched before the list)
        if t.get('espn_id') and f"espn-{t['espn_id']}" in names:
            remap.setdefault(f"espn-{t['espn_id']}", t['slug'])
    for y, d in seasons.items():
        n = 0
        for g in d['games'].values():
            for s in ('away', 'home'):
                if g[s] in remap:
                    g[s] = remap[g[s]]
                    n += 1
        with open(files[y], 'w', encoding='utf-8') as f:
            json.dump(d, f, separators=(',', ':'), ensure_ascii=False, sort_keys=True)
        print(f'{y}: {n} team slots renamed')
    by = collections.Counter(t['conference'] for t in added)
    print(f'added {len(added)} teams ({len(doc["teams"])} in all):', ', '.join(f'{c} {n}' for c, n in by.most_common()))


if __name__ == '__main__':
    main()
