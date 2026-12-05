"""Team totals (market "tt", Dec 5): saved on the live pull only, each
team's Over / Under per segment, kept out of the history backfill."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'scripts'))
import backfill_oddsapi as B  # noqa: E402
import fetch_odds_theoddsapi as F  # noqa: E402
import oddsapi as A  # noqa: E402


def book(key, rows):
    return {'key': key, 'markets': [{'key': 'team_totals_q1', 'outcomes': [
        {'name': ou, 'description': team, 'point': pt, 'price': pr} for team, ou, pt, pr in rows]}]}


class TeamTotalsTest(unittest.TestCase):
    def test_parse(self):
        bms = [book('draftkings', [('Boston Celtics', 'Over', 28.5, -115), ('Boston Celtics', 'Under', 28.5, -105),
                                   ('Miami Heat', 'Over', 26.5, -110), ('Miami Heat', 'Under', 26.5, -110)]),
               book('fanduel', [('Boston Celtics', 'Over', 28.5, -110), ('Boston Celtics', 'Under', 28.5, -110)])]
        line, rows = B.team_totals(bms, 'team_totals_q1', 'Boston Celtics', 'Miami Heat')
        self.assertEqual(line['away'], {'line': 28.5, 'over': -110, 'under': -105})
        self.assertEqual(line['home'], {'line': 26.5, 'over': -110, 'under': -110})
        self.assertEqual(line['books'], 2)
        self.assertNotIn('home', rows['fanduel'])

    def test_closing_carries_tt(self):
        bms = [book('draftkings', [('Boston Celtics', 'Over', 28.5, -115), ('Boston Celtics', 'Under', 28.5, -105)])]
        lines, books = B.closing('nba', bms, [('1q', 'tt', 'team_totals_q1')], 'Boston Celtics', 'Miami Heat')
        self.assertIn('tt', lines['1q'])
        self.assertIn('draftkings', books['1q']['tt'])

    def test_live_only(self):
        for sp in ('nba', 'wnba', 'nfl', 'ncaaf', 'nhl', 'mlb'):
            self.assertIn('game', A.TT[sp])
            self.assertTrue(any(m == 'tt' for _, m, _ in F.live_keys(sp)), sp)
            self.assertFalse(any(m == 'tt' for _, m, _ in B.wanted(sp)), sp)   # never backfilled
        self.assertNotIn('ncaab', A.TT)
        self.assertFalse(any('h2' in k for v in A.TT.values() for k in v.values()))
        self.assertEqual(F.MONTHLY_BUDGET, 200_000)


if __name__ == '__main__':
    unittest.main()
