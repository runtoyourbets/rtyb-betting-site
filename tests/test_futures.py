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
            self.assertNotIn('from +900', body)   # no Move column (Chris, Dec 15)
            self.assertIn('fu-best', body)        # every book side by side, the best outlined
            self.assertIn('fu-q', body)           # the search
            self.assertNotIn('fu-n"', body)       # no rank column
            self.assertIn('Odds are subject to change', body)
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
            self.assertIn('fu-bk', body)
        finally:
            F.OUT = old


    def test_espn_backup(self):
        from datetime import datetime, timezone
        d = tempfile.mkdtemp()
        old, og = F.OUT, F._get
        F.OUT = d

        def fake(url):
            if 'futures' in url:
                return {'items': [{'name': 'WNBA - Winner', 'futures': [{'books': [
                    {'team': {'$ref': 'http://x/teams/17?lang=en'}, 'value': '+370'},
                    {'team': {'$ref': 'http://x/teams/8?lang=en'}, 'value': '+400'}]}]}]}
            return {'sports': [{'leagues': [{'teams': [{'team': {'id': '17', 'displayName': 'Las Vegas Aces'}},
                                                       {'team': {'id': '8', 'displayName': 'Minnesota Lynx'}}]}]}]}
        F._get = fake
        try:
            self.assertTrue(F.fetch_espn('wnba', datetime(2026, 12, 15, tzinfo=timezone.utc)))
            doc = F.load('wnba')
            self.assertEqual(doc['source'], 'espn')
            self.assertEqual(doc['prices']['Las Vegas Aces'], {'draftkings': 370})
            json.dump(dict(doc, source=None), open(os.path.join(d, 'wnba.json'), 'w'))   # a multi-book feed's file wins
            self.assertFalse(F.fetch_espn('wnba', datetime(2026, 12, 15, tzinfo=timezone.utc)))
        finally:
            F.OUT, F._get = old, og


class ArenaBox(unittest.TestCase):   # Chris, Dec 15: the futures box at the bottom of each arena
    def test_top_five_linked(self):
        rows = [(f'T{i}', None, 500 + i, 'draftkings', None, {}) for i in range(8)]
        old = P.rows_of
        P.rows_of = lambda k: (rows, {'books': {'draftkings': 'DraftKings'}})
        try:
            h = P.hub_box('nba', '../')
        finally:
            P.rows_of = old
        self.assertEqual(h.count('<li>'), 5)
        self.assertIn('All NBA Finals odds', h)
        self.assertIn('<h2>NBA Finals Odds</h2>', h)
        self.assertIn('<span>Team</span><span>Odds</span>', h)

    def test_no_odds_fallback(self):
        old = P.rows_of
        P.rows_of = lambda k: ([], {})
        try:
            h = P.hub_box('nfl', '../')
        finally:
            P.rows_of = old
        self.assertIn('No Super Bowl futures odds are listed at this time. Check back soon.', h)


if __name__ == '__main__':
    unittest.main()
