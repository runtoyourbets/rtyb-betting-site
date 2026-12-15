"""The Picks Strip (scripts/picks_strip.py; Chris, Dec 15)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'scripts'))
import picks_strip  # noqa: E402


class Strip(unittest.TestCase):
    def test_short_names(self):
        self.assertEqual(picks_strip.short('NBA 1st Quarter Unders'), 'NBA 1Q Unders')
        self.assertEqual(picks_strip.short('College Basketball Game Moneyline'), 'CBB ML')

    def test_markup(self):
        orig = picks_strip.items
        picks_strip.items = lambda *a, **k: [(picks_strip.FLAME, 'Hot right now:', 'NBA 1st Quarter Unders went 8-3 (73%)', 'NBA 1Q Unders · 73%', '/nba/picks/')]
        try:
            h = picks_strip.strip(['nba'], '/')
        finally:
            picks_strip.items = orig
        self.assertIn('RTYB Picks', h)
        self.assertIn('View &rarr;', h)
        self.assertNotIn('Premium', h)
        self.assertIn('/nba/picks/', h)

    def test_nothing_green_nothing_shown(self):
        orig = picks_strip.items
        picks_strip.items = lambda *a, **k: []
        try:
            self.assertEqual(picks_strip.strip(['nba'], '/'), '')
        finally:
            picks_strip.items = orig


if __name__ == '__main__':
    unittest.main()
