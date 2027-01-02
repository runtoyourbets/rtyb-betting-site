"""Today's Odds, Matchups, Trends and Streaks in plain words, and the page names Google reads (Chris, Jan 1)."""
import os
import sys
import unittest
from datetime import datetime, timezone

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'scripts'))
import plain_text as P   # noqa: E402
import seo_text as X   # noqa: E402
import sports   # noqa: E402


class FakeSport:
    key = 'nhl'

    def code(self, t):
        return t.upper()


class Words(unittest.TestCase):
    def test_prices(self):
        mk = {'ml': {'away': 100, 'home': -130}, 'total': {'line': 1.5, 'over': -125, 'under': 100}, 'btts': {'yes': 160, 'no': -210}}
        g = {'away': 'mtl', 'home': 'fla'}
        self.assertEqual(P.words(FakeSport(), g, mk), 'moneyline MTL +100, FLA -130; total Over 1.5 (-125), Under 1.5 (+100); both teams to score Yes +160, No -210')
        self.assertNotIn('moneyline', P.words(FakeSport(), g, mk, ml=False))

    def test_every_sport_never_breaks(self):
        now = datetime.now(timezone.utc)
        for sp in sports.SPORTS:
            for sec in P.PAGES:
                html = P.PAGES[sec](sp, now=now)
                self.assertTrue(html == '' or 'Run To Your Bets ' + sports.seo_name(sp) in html, (sp['key'], sec))

    def test_one_open_card(self):
        for sp in sports.LAUNCHED:
            for sec in ('trends', 'streaks'):
                self.assertLessEqual(P.PAGES[sec](sp).count('<li>'), 1)


class Names(unittest.TestCase):
    def test_brand(self):
        nhl = sports.BY_KEY['nhl']
        self.assertEqual(X.brand_name('nhl/odds/', nhl), 'Run To Your Bets NHL Odds')
        self.assertEqual(X.brand_name('nhl/odds/first-period/', nhl), 'Run To Your Bets NHL 1st Period Odds')
        self.assertEqual(X.brand_name('nhl/due-factor/', nhl), 'Run To Your Bets NHL Due Factor')
        self.assertEqual(X.brand_name('power-ratings/', None), 'Run To Your Bets Power Ratings')

    def test_own_page(self):
        nhl = sports.BY_KEY['nhl']
        self.assertTrue(all(X.own_page(r, nhl) for r in ('nhl/', 'nhl/odds/', 'nhl/odds/first-period/', 'nhl/stats/splits/')))
        self.assertFalse(any(X.own_page(r, nhl) for r in ('nhl/teams/bos/', 'nhl/matchups/bruins-vs-jets/', 'nhl/best-bets/a-vs-b-2027-01-01/')))

    def test_no_week_number(self):
        ctx = type('C', (), {'off': False, 'year': '2027'})()
        t, _ = X.head_text({'title': 'College Football Odds Week {{week}}: Lines', 'description': 'x'}, ctx, {'week': ''}, 'x')
        self.assertEqual(t, 'College Football Odds This Week: Lines')


if __name__ == '__main__':
    unittest.main()
