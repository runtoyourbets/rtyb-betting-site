"""Series Price (Chris, Dec 31; scripts/series_price.py)."""
import os
import re
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'scripts'))
import power_ratings as P  # noqa: E402
import series_price as S  # noqa: E402


class SeriesPriceTest(unittest.TestCase):
    def win(self, *a):
        return sum(v for (w, l), v in S.outcomes(*a).items() if w > l)

    def test_the_math(self):
        for n in S.ORDER:
            self.assertEqual(len(S.ORDER[n]), n)
            self.assertAlmostEqual(self.win(0.5, 0.5, n), 0.5)
            self.assertAlmostEqual(sum(S.outcomes(0.7, 0.6, n).values()), 1)
        self.assertAlmostEqual(self.win(0.6, 0.6, 7), 0.710208)   # the textbook best of 7
        self.assertAlmostEqual(self.win(0.6, 0.6, 3), 0.648)
        self.assertGreater(self.win(0.55, 0.45, 7), 0.5)   # home court alone is a small edge
        self.assertAlmostEqual(self.win(0.6, 0.5, 7, (3, 3)), 0.6)   # game 7 is one home game
        self.assertAlmostEqual(self.win(0.6, 0.5, 7, (3, 0)), 1 - 0.5 * 0.4 * 0.5 * 0.4)   # down 0-3: win at home, at theirs, at home, at theirs

    def test_baseball_has_its_own_order(self):
        for n, o in S.ORDERS['mlb'].items():
            self.assertEqual(len(o), n)
        p = sum(v for (w, l), v in S.outcomes(0.6, 0.4, 3, key='mlb').items() if w > l)
        self.assertAlmostEqual(p, 0.648)   # the Wild Card: every game at the better seed
        two = lambda key: sum(v for (w, l), v in S.outcomes(0.6, 0.4, 7, (2, 2), key).items() if w > l)
        self.assertAlmostEqual(two('mlb'), two(None))   # 2-2: one more on the road, two at home either way

    def test_settings(self):   # Chris, Jan 2: a three-week slump must not make a -843
        self.assertEqual(set(S.SERIES), set(S.LENGTHS))
        for k, c in S.SERIES.items():
            self.assertGreaterEqual(c['books'], 60)
            self.assertEqual(P.CFG[k].get('mix', 0.5) == c['mix'], k == 'nhl')   # strength() puts the ratings pages' settings back
            if P.load(k):
                before = dict(P.CFG[k])
                T = S.strength(k)
                self.assertEqual(P.CFG[k], before)
                self.assertAlmostEqual(sum(T.values()), 0, places=6)

    def test_the_page(self):
        body = S.page('../../')
        self.assertTrue(body)
        words = re.sub(r'<[^>]+>', ' ', re.sub(r'<script.*?</script>', '', body, flags=re.S))
        self.assertNotRegex(words, '[\u2013\u2014\u2212]')
        self.assertNotIn('RTYB', words)
        for k, d in S.data('').items():
            self.assertTrue(all(t in d['teams'] for t in d['open']))
            self.assertEqual(set(d['teams']), set(P.load(k)['now']['teams']))


if __name__ == '__main__':
    unittest.main()
