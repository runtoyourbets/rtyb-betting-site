"""Futures odds pages (Chris, Dec 14): the best price per team, shortest first; titles and descriptions to the SEO rules."""
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'scripts'))
import fetch_futures as F  # noqa: E402
import futures_pages as P  # noqa: E402


class FuturesTest(unittest.TestCase):
    def test_pages_from_saved_prices(self):
        d = tempfile.mkdtemp()
        old = F.OUT
        F.OUT = d
        try:
            json.dump({'updated': '2026-12-15T01:00:00Z', 'books': {'fanduel': 'FanDuel', 'draftkings': 'DraftKings'},
                       'prices': {'Boston Celtics': {'fanduel': 850, 'draftkings': 800}, 'San Antonio Spurs': {'fanduel': 270},
                                  'Utah Jazz': {'draftkings': 50000}},
                       'open': {'Boston Celtics': 900}}, open(os.path.join(d, 'nba.json'), 'w'))
            pages = P.pages()
            dirs = [p[0] for p in pages]
            self.assertIn('nba/futures/', dirs)
            self.assertIn('futures/', dirs)
            for dd, t, desc, build in pages:
                with self.subTest(dd):
                    self.assertTrue(t.endswith('| Run To Your Bets'))
                    self.assertTrue(110 <= len(desc) <= 165, (dd, len(desc), desc))
                    self.assertNotIn('RTYB', t + desc)
            body = dict((p[0], p[3]) for p in pages)['nba/futures/']('/')
            self.assertLess(body.index('+270'), body.index('+850'))   # the favorite first
            self.assertIn('from +900', body)
            self.assertIn('FAQPage', body)
        finally:
            F.OUT = old

    def test_no_data_no_pages(self):
        d = tempfile.mkdtemp()
        old, om = F.OUT, P.MANUAL
        F.OUT = P.MANUAL = d
        try:
            self.assertEqual(P.pages(), [])
        finally:
            F.OUT, P.MANUAL = old, om

    def test_manual_prices_when_feed_has_none(self):
        d = tempfile.mkdtemp()
        old = F.OUT
        F.OUT = d
        try:
            pages = dict((p[0], p) for p in P.pages())
            self.assertIn('wnba/futures/', pages)   # content/futures/manual/wnba.json
            body = pages['wnba/futures/'][3]('/')
            self.assertIn('odds as of', body)
            self.assertIn('fu-nomv', body)
        finally:
            F.OUT = old


if __name__ == '__main__':
    unittest.main()
