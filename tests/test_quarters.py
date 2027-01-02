"""Quarterly Reports (Chris, Jan 2): who is due to turn, and our bets that lean on one."""
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
import quarters as Q  # noqa: E402


class Quarters(unittest.TestCase):
    def test_far(self):
        hot = [(True, .5)] * 15 + [(False, .5)] * 5
        self.assertIsNone(Q.far(hot[:10], 20))                                  # too few games
        self.assertIsNone(Q.far(hot, 20))                                       # all of it in the first half
        mix = ([(True, .5)] * 3 + [(False, .5)]) * 5
        self.assertAlmostEqual(Q.far(mix, 20), .25)
        self.assertAlmostEqual(Q.far([(not w, e) for w, e in mix], 20), -.25)
        self.assertIsNone(Q.far([(True, .7)] * 15 + [(False, .7)] * 5, 20))      # 75% at a price that said 70%

    def test_leans(self):
        g = {'away': 'a', 'home': 'b'}
        look = lambda t, seg, m, o: {('b', 'over', True): 'cool', ('b', 'ml', True): 'cool', ('a', 'ats', True): 'bounce'}.get((t, m, o))  # noqa: E731
        self.assertEqual(Q.leans(g, '1p', 'total', 'hi', None, look), [('cool', 'b')])
        self.assertEqual(Q.leans(g, '1p', 'total', 'lo', None, look), [('against', 'b')])
        self.assertEqual(Q.leans(g, 'game', 'ml', 'home', None, look), [('cool', 'b')])
        self.assertEqual(Q.leans(g, 'game', 'ml', 'away', None, look), [('against', 'b')])
        self.assertEqual(Q.leans(g, 'game', 'ats', 'away', None, look), [('bounce', 'a')])

    def test_admin_reads_it(self):
        html = open(os.path.join(ROOT, 'ops-n2viaz', 'index.html'), encoding='utf-8').read()
        for x in ('data-view="quarters"', 'id="quartersView"', "sport: 'quarters'", 'd.turn'):
            self.assertIn(x, html)


if __name__ == '__main__':
    unittest.main()
