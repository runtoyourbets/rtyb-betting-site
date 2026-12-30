"""The private Line Moves tracker (Chris, Dec 29): the four watched moves, the units, and our picks against the move."""
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
import move_tracker as M  # noqa: E402


class MoveTracker(unittest.TestCase):
    def test_signals(self):
        self.assertEqual(M.signal_of('nba', '1q', 'ats', -1)[1], -1)          # follow: the side it moved toward
        self.assertEqual(M.signal_of('nba', 'game', 'total', -1)[1], -1)      # down: the Under
        self.assertIsNone(M.signal_of('nba', 'game', 'total', 1))             # up doesn't count
        self.assertEqual(M.signal_of('nfl', '1h', 'total', 1)[1], -1)         # fade: up means bet the Under
        self.assertIsNone(M.signal_of('wnba', '1q', 'ats', 1))

    def test_units_and_seasons(self):
        self.assertAlmostEqual(M.unit('W', -125), 0.8)
        self.assertAlmostEqual(M.unit('W', 130), 1.3)
        self.assertEqual((M.unit('L', 130), M.unit('P', -110)), (-1.0, 0.0))
        self.assertEqual((M.season('nfl', '2027-01-03'), M.season('mlb', '2026-09-01')), ('2026-27', '2026'))
        self.assertEqual([M.side_of(x) for x in ('home', 'hi', 'away', 'lo', 'yes')], [1, 1, -1, -1, 0])

    def test_bet_words(self):
        g, n = {'home': 'por', 'away': 'bkn'}, {'por': 'Trail Blazers', 'bkn': 'Nets'}
        x = {'n': [-2.5, -110]}
        self.assertEqual(M.bet_words(g, 'ats', 1, x, n), 'Trail Blazers -2.5')
        self.assertEqual(M.bet_words(g, 'ats', -1, x, n), 'Nets +2.5')
        self.assertEqual(M.bet_words(g, 'total', -1, {'n': [212.5]}, n), 'Under 212.5')

    def test_ranked(self):   # Chris, Dec 30: every move, the top 4 worked out each build
        t = lambda a, b: {'s': {'2026-27': a, '2025-26': b}, 'new': [0, 0, 0, 0.0, 0.0]}
        got = M.ranked({('nba', '1q', 'ats', ''): t([40, 30, 0, 8.0, -12.0], [40, 35, 0, 2.0, -9.0]),
                        ('nba', 'game', 'total', ''): t([40, 30, 0, 9.0, -12.0], [40, 35, 0, 9.0, -9.0]),
                        ('nba', 'game', 'total', 'down'): t([20, 15, 0, 7.0, -9.0], [20, 15, 0, 7.0, -9.0]),
                        ('nfl', '1h', 'total', ''): t([30, 40, 0, -12.0, 7.0], [30, 35, 0, -9.0, 3.0]),
                        ('nhl', '1p', 'ml', ''): t([5, 1, 0, 4.0, -5.0], [40, 35, 0, 2.0, -9.0])}, {}, {k: '2026-27' for k in ('nba', 'nfl', 'nhl')})
        by = {(r['sport'], r['seg'], r['m'], r['dir']): r for r in got}
        self.assertEqual(by[('nba', 'game', 'total', '')]['top'], 1)
        self.assertNotIn('top', by[('nba', 'game', 'total', 'down')])   # the same market takes one place
        self.assertEqual((by[('nfl', '1h', 'total', '')]['do'], by[('nfl', '1h', 'total', '')]['both']), ('fade', True))
        self.assertTrue(by[('nhl', '1p', 'ml', '')]['few'])             # too few games this season to turn green
        self.assertFalse(by[('nhl', '1p', 'ml', '')]['both'])

    def test_picks_groups(self):   # a pending pick counts as pending; the fade is graded at the last line, not flipped
        g = {'away': 'aaa', 'home': 'bbb', 'score': {'game': [100, 101]}}
        P = lambda st: {'sport': 'nba', 'date': '2026-12-30', 'away': 'aaa', 'home': 'bbb', 'seg': 'game', 'mkt': 'total', 'sel': 'over', 'price': -110, 'status': st, 'pick': 'Game Over 202.5'}
        was = M.linecheck.game_moves, M.linecheck._merge
        M.linecheck.game_moves = lambda *a: {'game': {'total': {'d': -1, 'o': [203.5], 'n': [200.5], 'kind': 'line'}}}
        M.linecheck._merge = lambda *a: {'total': {'line': 200.5, 'over': {'price': -110}, 'under': {'price': -110}}}
        try:
            got = M.picks_block({('nba', '2026-12-30', 'aaa', 'bbb'): g}, [P('L'), P('pending'), P('NA')], None, '2026-12-29')
        finally:
            M.linecheck.game_moves, M.linecheck._merge = was
        self.assertEqual((len(got['open']), len(got['rows'])), (1, 1))
        self.assertEqual(got['rows'][0]['g'], ['against', 'opposite'])
        self.assertEqual(got['split']['against'][:2], [0, 1])           # our Over 202.5 lost
        self.assertEqual(got['at']['against']['fade'][:2], [0, 1])      # and so did Under 200.5: 201 landed between

    def test_private(self):
        self.assertIn(os.path.join('premium', 'second_half'), M.OUT)   # never a public path


if __name__ == '__main__':
    unittest.main()
