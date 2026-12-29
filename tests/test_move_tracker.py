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

    def test_private(self):
        self.assertIn(os.path.join('premium', 'second_half'), M.OUT)   # never a public path


if __name__ == '__main__':
    unittest.main()
