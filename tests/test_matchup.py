"""
Matchup pages (scripts/matchup_render.js, Chris's rebuild, Nov 28): one
renderer for every sport. These run it in Node on small made-up seasons.
"""
import json
import os
import shutil
import subprocess
import unittest

ROOT = os.path.join(os.path.dirname(__file__), '..')
RENDER = os.path.join(ROOT, 'scripts', 'matchup_render.js')


def run(js):
    """The renderer's API as R, then js; returns its stdout as JSON."""
    src = f'var R = require({json.dumps(os.path.abspath(RENDER))});\n{js}'
    out = subprocess.run(['node', '-e', src], capture_output=True, text=True)
    if out.returncode:
        raise AssertionError(out.stderr)
    return json.loads(out.stdout)


def g(gid, away, home, state, start, **kw):
    return dict({'id': gid, 'away': away, 'home': home, 'state': state, 'start': start}, **kw)


TEAMS = {'bos': {'name': 'Boston Celtics', 'short': 'Celtics', 'code': 'BOS'}, 'sac': {'name': 'Sacramento Kings', 'short': 'Kings', 'code': 'SAC'}}


def ctx(games, prev=None, today='2026-11-28', sport='nba'):
    return {'sport': sport, 'slug': sport, 'label': sport.upper(), 'root': '../../../', 'today': today, 'now': 0,
            'D': {'teams': TEAMS, 'games': games}, 'prev': prev or {}, 'previewDays': [], 'odds': {}, 'sources': {}}


@unittest.skipUnless(shutil.which('node'), 'node is not installed')
class GameStateTest(unittest.TestCase):
    def state(self, c):
        return run(f'var s = R.gameState({json.dumps(c)}, "bos", "sac"); '
                   'console.log(JSON.stringify([s.state, s.game && s.game.g.id, s.next && s.next.g.id]));')

    def test_upcoming(self):
        c = ctx({'2026-12-04': [g(3, 'bos', 'sac', 'pre', '2026-12-05T00:00:00Z')]})
        self.assertEqual(self.state(c), ['upcoming', 3, 3])

    def test_live_then_the_next_meeting(self):
        c = ctx({'2026-11-28': [g(1, 'sac', 'bos', 'in', '2026-11-29T00:00:00Z')], '2026-12-04': [g(3, 'bos', 'sac', 'pre', '2026-12-05T00:00:00Z')]})
        self.assertEqual(self.state(c), ['live', 1, 3])

    def test_a_final_is_held_a_day_then_the_next_meeting(self):
        games = {'2026-11-27': [g(1, 'sac', 'bos', 'final', '2026-11-28T00:00:00Z')], '2026-12-04': [g(3, 'bos', 'sac', 'pre', '2026-12-05T00:00:00Z')]}
        self.assertEqual(self.state(ctx(games, today='2026-11-28')), ['final', 1, 3])
        self.assertEqual(self.state(ctx(games, today='2026-11-29')), ['upcoming', 3, 3])

    def test_series_done_and_never_met(self):
        games = {'2026-11-01': [g(1, 'sac', 'bos', 'final', '2026-11-02T00:00:00Z')]}
        self.assertEqual(self.state(ctx(games)), ['series_done', 1, None])
        self.assertEqual(self.state(ctx({})), ['never_met', None, None])
        # last season's meeting only, nothing scheduled: the series is done
        self.assertEqual(self.state(ctx({}, prev={'2026-01-01': [g(9, 'bos', 'sac', 'final', '2026-01-02T00:00:00Z')]})), ['series_done', 9, None])

    def test_postponed_games_dont_count(self):
        c = ctx({'2026-12-04': [g(3, 'bos', 'sac', 'postponed', '2026-12-05T00:00:00Z')]})
        self.assertEqual(self.state(c), ['never_met', None, None])

    def test_a_finished_segment_is_final_while_the_game_is_live(self):
        live = g(1, 'sac', 'bos', 'in', '2026-11-29T00:00:00Z', res={'1q': {'sc': [30, 25], 'su': 'W'}})
        self.assertEqual(run(f'console.log(JSON.stringify([R.segDone({json.dumps(live)}, "1q"), R.segDone({json.dumps(live)}, "1h")]))'), [True, False])


@unittest.skipUnless(shutil.which('node'), 'node is not installed')
class RulesTest(unittest.TestCase):
    def test_config_segments_and_market_names(self):
        got = run('console.log(JSON.stringify([R.SPORTS.ncaab.segs, R.SPORTS.mlb.segs, R.markets("nhl", "1p"), R.markets("nhl", "game"),'
                  ' R.mktName("nhl", "1p", "total"), R.mktName("nhl", "game", "ats"), R.mktName("mlb", "f5", "ml"), R.mktShort("nba", "1q", "ats")]))')
        self.assertEqual(got, [['1h', 'game'], ['1i', 'f5', 'game'], ['ml', 'total', 'btts', 'ml3'], ['ml', 'ats', 'total'],
                               'Total 1.5', 'Puck Line', 'F5 Moneyline', 'Spread'])

    def test_no_2nd_half_anywhere(self):
        got = run('console.log(JSON.stringify(Object.keys(R.SPORTS).map(function(k) { return R.SPORTS[k].segs.indexOf("2h"); })))')
        self.assertTrue(all(x == -1 for x in got))

    def test_numeric_dates_and_tags(self):
        got = run('console.log(JSON.stringify([R.mdy("2026-11-29"), R.tag("O", "O"), R.tag("W", "W")]))')
        self.assertEqual(got[0], '11/29/26')
        self.assertIn('mx-t-warm', got[1])
        self.assertIn('mx-t-w', got[2])

    def test_one_segment_hides_the_pills(self):
        self.assertEqual(run('console.log(JSON.stringify(R.pills("x", [["1h", "1st Half"]], "1h")))'), '')

    def test_nothing_says_loading(self):
        page = run(f'console.log(JSON.stringify(R.page({json.dumps(ctx({"2026-12-04": [g(3, "bos", "sac", "pre", "2026-12-05T00:00:00Z")]}))}, "bos", "sac")))')
        self.assertNotIn('Loading', page['html'])
        self.assertEqual(page['state'], 'upcoming')
        self.assertTrue(page['full'])


if __name__ == '__main__':
    unittest.main()
