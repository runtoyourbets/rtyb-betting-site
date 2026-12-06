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
        self.assertEqual(F.MONTHLY_BUDGET, 250_000)

    def test_backfill_mode(self):
        import tempfile, json
        from unittest import mock
        run = B.Run(1000, False)
        run.state, run.files = {}, {}
        games = [{'date': '2026-11-20', 'away': 'bos', 'home': 'mia', 'start': '2026-11-21T00:30:00Z'}]
        with mock.patch.object(B, 'seasons_for', return_value={'this': (2027, games)}), \
             mock.patch.object(B.Run, 'hist', return_value={'games': {}}):
            season, days = B.tt_pending(run, 'nba', 'this')
        self.assertEqual((season, list(days)), (2027, ['2026-11-20']))
        self.assertEqual(B.tt_estimate(days, 'nba'), 1 + 30)
        self.assertEqual(B.tt_pending(run, 'ncaab', 'this'), (None, {}))

    def test_graded(self):
        import grading, sport_build
        g = grading.grade_spread_segment({'away': 28, 'home': 27}, {'tt': {'away': {'line': 29.5, 'over': 110, 'under': -122},
                                                                         'home': {'line': 27, 'over': -115, 'under': -105}}})
        c = sport_build.compact('1q', 'spread', g)
        self.assertEqual(c['tt'], ['U', 'P'])                 # 28 < 29.5; 27 = 27 pushes
        self.assertEqual(c['u']['tt'][:2], [-1.0, 0.8197])     # away Over, away Under
        self.assertEqual(c['u']['tt'][2:], [0.0, 0.0])

    def test_nhl_1p(self):
        import nhl_sport
        g = {'id': 1, 'away': 'BOS', 'home': 'TOR', 'state': 'FINAL', 'awayP1': 1, 'homeP1': 0, 'awayFinal': 3, 'homeFinal': 2}
        tt = {'away': {'line': 0.5, 'over': -150, 'under': 120}, 'home': {'line': 0.5, 'over': -140, 'under': 110}}
        out = nhl_sport.game(g, '2026-12-01', {'1p': {'tt': tt}})
        self.assertEqual(out['res']['1p']['tt'], ['O', 'U'])
        self.assertEqual(out['odds']['1p']['tt'], tt)
        self.assertNotIn('fo', out)                            # the 1P team totals aren't Full Run lines

    def test_best_price(self):
        import sport_build
        row = lambda a, b: {'away': {'line': a, 'over': {'price': -115}, 'under': {'price': -105}},
                            'home': {'line': b, 'over': {'price': -110}, 'under': {'price': -110}}}
        best = sport_build.best_price('tt', {'1': row(28.5, 27.5), '2': row(28.5, 27.5)})
        self.assertEqual(best['away'], {'line': 28.5, 'over': -115, 'under': -105})
        self.assertEqual(best['home']['line'], 27.5)

    def test_odds_page_pill(self):
        js = open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'assets', 'sport.js'), encoding='utf-8').read()
        self.assertIn("tt: 'TT'", js)                       # the short name
        self.assertIn("['game', 'tt', 'Team Total', 'tt']", js)   # the Game pill's last market
        self.assertIn("if (kind === 'tt') return [['away.' + TT_OU, null, 'away'], ['home.' + TT_OU, null, 'home']]", js)   # one row per team
        self.assertIn('id="ttOu"', js)                     # the Over | Under switch

    def test_live_tt_from_big_books(self):
        src = open(F.__file__, encoding='utf-8').read()
        self.assertIn("A.event_odds(sport, e['id'], [k for _, _, k in tt], A.BOOKS)", src)
        self.assertIn('draftkings', A.BOOKS)
        self.assertIn('fanduel', A.BOOKS)

    def test_weekly_odds_draw(self):
        # NFL / college football Odds stuck on Loading (Dec 5): draw's own
        # `var keys` shadowed the week list, so the segment bar read undefined
        js = open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'assets', 'sport.js'), encoding='utf-8').read()
        self.assertNotIn('oddsSegBar(k, h2, !one && (weeks ? keys.indexOf', js)
        self.assertIn('wkIdx(cur) < wkIdx(thisWeek)', js)


if __name__ == '__main__':
    unittest.main()
