"""
Set up your Run To Your Bets (Chris, Dec 12): what a free or Premium member can pick in the setup steps.

assets/prefs.json, written by every build:
  sports: every launched sport (sports.LAUNCHED), in the site's order: {key, slug, name, season}
  teams:  {sport key: [[slug, name, code, group]]}, the league's teams (college: every Division I team,
          group = its conference, so the picker can search and group them)
  books:  the Books tab's picker list (the admin's groups and order): [{id, name, g, logo}]

The member's picks live on their account (Supabase user metadata `rtyb_prefs`, scripts/prefs_client.js),
not here. See prefs_client.js for how the site uses them.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sports  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'assets', 'prefs.json')
NAMES = {'nba': 'NBA', 'nhl': 'NHL', 'nfl': 'NFL', 'ncaab': 'College Basketball', 'ncaaf': 'College Football',
         'mlb': 'MLB', 'ncaabase': 'College Baseball', 'wnba': 'WNBA'}


def _load(path):
    try:
        with open(path, encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def teams_of(sp):
    """[[slug, name, code, group]] for a sport, from its data.json (NHL: its sport file)."""
    d = _load(os.path.join(ROOT, sp['slug'], 'data.json')) or {}
    teams = d.get('teams') or {}
    if not teams:
        o = _load(os.path.join(ROOT, sp['slug'], 'odds.json')) or {}
        teams = o.get('teams') or {}
    college = sp['key'] in ('ncaab', 'ncaaf', 'ncaabase')
    out = []
    for slug, t in teams.items():
        if not isinstance(t, dict):
            continue
        name = (t.get('short') if college else t.get('name')) or t.get('name') or slug
        out.append([slug, name, t.get('code') or '', (t.get('conference') or '') if college else ''])
    out.sort(key=lambda x: x[1].lower())
    return out


def books():
    """The Books tab's picker (the first sport's odds.json that has one)."""
    for sp in sports.LAUNCHED:
        o = _load(os.path.join(ROOT, sp['slug'], 'odds.json')) or {}
        if o.get('picker'):
            return [{k: b.get(k) for k in ('id', 'name', 'g', 'logo')} for b in o['picker']]
    return []


def build():
    return {
        'sports': [{'key': sp['key'], 'slug': sp['slug'], 'name': NAMES.get(sp['key'], sp.get('label') or sp['key']),
                    'season': bool(sports.in_season(sp))} for sp in sports.LAUNCHED],
        'teams': {sp['key']: teams_of(sp) for sp in sports.LAUNCHED},
        'books': books(),
    }


def write_asset():
    doc = build()
    with open(OUT, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(doc, f, ensure_ascii=False, separators=(',', ':'))
    return {k: len(v) for k, v in doc.items()}


if __name__ == '__main__':
    print(write_asset())


# the "make it yours" box (Chris, Dec 12): the RTYB 101 page and the Odds index. The page ships the
# guest's version (join free); prefs_client.js swaps in a member's (set up / your picks, edit).
HINTS = {
    'howto': ('Make Run To Your Bets yours',
              'Pick your sports, star your teams and choose your books. Your sports lead every menu and row '
              'of pills, your teams\' games sit on top of Matchups and Odds, and Odds shows your books first.'),
    'futures': ('Want to see your books?',
                'Pick the sportsbooks you use, and futures put your books first, with the best price among them outlined. '
                'Phones show 3 books: don\'t see yours? Pick it, and it moves to the front.'),
    'odds': ('Want to see your books?',
             'Pick the sportsbooks you use, and this page shows the best price at your books, with their logos. '
             'Every sport\'s Odds page puts them first.'),
}


def hint_html(kind, root):
    title, text = HINTS[kind]
    return (f'<div class="pf-hint" data-pf-hint="{kind}"><div class="pf-hint-t"><b>{title}</b><span>{text}</span></div>'
            f'<a class="pf-card-go" rel="nofollow" href="{root}register/">Join free</a></div>')
