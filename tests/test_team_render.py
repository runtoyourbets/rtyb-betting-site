"""
Team pages (scripts/team_render.js, Chris's rebuild, Nov 28): one renderer
for every sport, on the matchup pages' components. Run in Node on small
made-up seasons.
"""
import json
import os
import shutil
import subprocess
import unittest

ROOT = os.path.join(os.path.dirname(__file__), '..')


def run(js):
    src = f'var T = require({json.dumps(os.path.abspath(os.path.join(ROOT, "scripts", "team_render.js")))});\n{js}'
    out = subprocess.run(['node', '-e', src], capture_output=True, text=True)
    if out.returncode:
        raise AssertionError(out.stderr)
    return json.loads(out.stdout)


def fin(gid, d, away, home, res, fr=None, odds=None):
    return {'id': gid, 'away': away, 'home': home, 'state': 'final', 'start': d + 'T23:00:00Z', 'as': 100, 'hs': 90, 'res': res, 'fr': fr or {}, 'odds': odds or {}}


TEAMS = {'bos': {'name': 'Boston Celtics', 'short': 'Celtics', 'code': 'BOS'}, 'sac': {'name': 'Sacramento Kings', 'short': 'Kings', 'code': 'SAC'}}


def ctx(games, sport='nba', full_run=True):
    D = {'teams': TEAMS, 'games': games, 'segments': [{'key': '1q', 'label': '1st Quarter', 'tag': '1Q'}, {'key': '1h', 'label': '1st Half', 'tag': '1H'}]}
    if full_run:
        D['fullRun'] = [{'key': 'game'}, {'key': '2h'}]
    return {'sport': sport, 'slug': sport, 'label': sport.upper(), 'root': '../../../', 'today': '2026-11-28', 'now': 0,
            'D': D, 'prev': {}, 'previewDays': [], 'odds': {}, 'sources': {}}


@unittest.skipUnless(shutil.which('node'), 'node is not installed')
class TeamPageTest(unittest.TestCase):
    def page(self, c, slug='bos'):
        return run(f'console.log(JSON.stringify(T.page({json.dumps(c)}, {json.dumps(slug)})))')

    def games(self, n):
        out = {}
        for i in range(n):
            d = f'2026-11-{10 + i:02d}'
            out[d] = [fin(i, d, 'bos', 'sac', {'1q': {'sc': [30, 20], 'su': 'W', 'ats': 'W', 'tot': 'O', 'u': {'ats': [0.91, -1]}}},
                          fr={'game': {'sc': [100, 90], 'su': 'W'}, '2h': {'sc': [50, 45], 'su': 'W'}},
                          odds={'1q': {'ats': {'away': {'line': -1.5, 'price': -110}, 'home': {'line': 1.5, 'price': -110}}, 'total': {'line': 50.5}}})]
        return out

    def test_order_and_2nd_half_after_game(self):
        html = self.page(ctx(self.games(6)))
        self.assertLess(html.index('id="tp-games"'), html.index('id="mx-markets"'))
        self.assertLess(html.index('id="mx-markets"'), html.index('id="tp-streaks"'))
        self.assertLess(html.index('id="tp-streaks"'), html.index('id="mx-log"'))
        self.assertLess(html.index('>Game<'), html.index('>2nd Half<'))   # 2H always after Game
        self.assertNotIn('Loading', html)

    def test_under_5_games_the_record_only_dimmed(self):
        html = self.page(ctx(self.games(3)))
        self.assertIn('tp2-thin', html)

    def test_every_team_mention_links_with_its_logo(self):
        html = self.page(ctx(self.games(6)))
        self.assertIn('<a class="gm-team" href="../../../nba/teams/sac/"><span class="mx-tm">', html)
        self.assertIn('href="../../../nba/matchups/celtics-vs-kings/"', html)   # a log row links to its matchup

    def test_numeric_dates(self):
        self.assertIn('11/15/26', self.page(ctx(self.games(6))))
