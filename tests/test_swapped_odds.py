"""Lines saved with the other team as home (a neutral-site game ESPN relabeled) still grade (Dec 11)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'scripts'))
import sport_build  # noqa: E402


class SwapTest(unittest.TestCase):
    def test_sides_swap_totals_stay(self):
        o = {'date': 'd', 'away': 'u', 'home': 'k', 'segments': {'1h': {
            'ats': {'away': {'line': -0.5, 'price': -110}, 'home': {'line': 0.5, 'price': -105}},
            'ml': {'away': -120, 'home': 114}, 'total': {'line': 68.5, 'over': -110, 'under': -105}}}}
        s = sport_build.swapped_odds(o)
        self.assertEqual((s['away'], s['home']), ('k', 'u'))
        seg = s['segments']['1h']
        self.assertEqual(seg['ats']['away'], {'line': 0.5, 'price': -105})
        self.assertEqual(seg['ml'], {'away': 114, 'home': -120})
        self.assertEqual(seg['total'], {'line': 68.5, 'over': -110, 'under': -105})
        self.assertIsNone(sport_build.swapped_odds(None))


if __name__ == '__main__':
    unittest.main()
