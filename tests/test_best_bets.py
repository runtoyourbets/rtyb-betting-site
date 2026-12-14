"""Best Bets (Chris, Dec 13; scripts/best_bets.py): grading at the posted
price, the page address, what shows on Home and when, and Bet it or fade
it's free / Premium split."""
import os
import sys
import unittest
from datetime import datetime, timezone

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'scripts'))
import best_bets as bb  # noqa: E402

FINAL = {'state': 'final', 'as': 20, 'hs': 24, 'res': {'1h': {'sc': [10, 7]}, '1q': {'sc': [3, 3]}}}


class GradeTest(unittest.TestCase):
    def test_spread_at_the_posted_line(self):
        self.assertEqual(bb.grade_bet({'seg': '1h', 'mk': 'ats', 'side': 'away', 'line': 3.5}, FINAL), 'W')
        self.assertEqual(bb.grade_bet({'seg': 'game', 'mk': 'ats', 'side': 'away', 'line': 3.5}, FINAL), 'L')
        self.assertEqual(bb.grade_bet({'seg': 'game', 'mk': 'ats', 'side': 'away', 'line': 4}, FINAL), 'P')
        self.assertEqual(bb.grade_bet({'seg': 'game', 'mk': 'ats', 'side': 'home', 'line': -3.5}, FINAL), 'W')

    def test_total_and_moneyline(self):
        self.assertEqual(bb.grade_bet({'seg': '1q', 'mk': 'total', 'side': 'under', 'line': 9.5}, FINAL), 'W')
        self.assertEqual(bb.grade_bet({'seg': 'game', 'mk': 'total', 'side': 'over', 'line': 44}, FINAL), 'P')
        self.assertEqual(bb.grade_bet({'seg': '1q', 'mk': 'ml', 'side': 'home'}, FINAL), 'P')
        self.assertEqual(bb.grade_bet({'seg': '1h', 'mk': 'ml', 'side': 'away'}, FINAL), 'W')

    def test_not_over_yet(self):
        g = dict(FINAL, state='in', res={})
        self.assertIsNone(bb.grade_bet({'seg': 'game', 'mk': 'ats', 'side': 'away', 'line': 3.5}, g))
        self.assertIsNone(bb.grade_bet({'seg': '1h', 'mk': 'ats', 'side': 'away', 'line': 3.5}, g))

    def test_units_at_the_price(self):
        self.assertEqual(bb.units('W', -110, 1), 0.91)
        self.assertEqual(bb.units('W', 150, 2), 3.0)
        self.assertEqual(bb.units('L', -110, 2), -2.0)
        self.assertEqual(bb.units('P', -110, 1), 0.0)


class PageTest(unittest.TestCase):
    def test_address_is_teams_then_date(self):
        a = {'id': 'nfl-2026-12-13-rams-vs-49ers', 'sport': 'nfl'}
        self.assertEqual(bb.page_dir(a), 'nfl/best-bets/rams-vs-49ers-2026-12-13/')
        self.assertEqual(bb.hub_dir('ncaaf'), 'college-football/best-bets/')

    def test_on_home_until_kickoff(self):
        now = datetime(2026, 12, 13, 18, 0, tzinfo=timezone.utc)
        a = {'status': 'live', 'start': '2026-12-13T21:25Z', 'show': 'kickoff'}
        self.assertTrue(bb.on_front(a, now))
        self.assertFalse(bb.on_front(dict(a, start='2026-12-13T17:00Z'), now))
        self.assertFalse(bb.on_front(dict(a, show='none'), now))
        self.assertFalse(bb.on_front(dict(a, go_live='2026-12-13T19:00Z'), now))   # scheduled, not yet live
        self.assertFalse(bb.on_front(dict(a, status='draft'), now))
        self.assertTrue(bb.on_front(dict(a, show='2026-12-13T20:00Z'), now))
        self.assertFalse(bb.on_front(dict(a, show='2026-12-13T17:30Z'), now))

    def test_pinned_first_then_soonest(self):
        arts = [{'id': 'b', 'start': '2026-12-13T21:00Z'}, {'id': 'a', 'start': '2026-12-13T18:00Z'}, {'id': 'p', 'start': '2026-12-13T23:00Z', 'pin': True}]
        self.assertEqual([a['id'] for a in bb.front_order(arts)], ['p', 'a', 'b'])


class BetFadeTest(unittest.TestCase):
    def test_free_lines_and_the_rest_count(self):
        sp = bb.sport_of('nfl')
        g = {'away': 'lar', 'home': 'sf', 'odds': {}}
        row = {'seg': '1h', 'mk': 'ats', 'yes': 'covered the 1H spread', 'no': 'failed to cover the 1H spread',
               'splits': {'season': {'games': 12, '_w': 9, '_l': 3}, 'road': {'games': 10, '_w': 2, '_l': 8}}}
        boxes, _ = bb.bf_items(sp, g, {'lar': [row]}, {}, '/')
        self.assertTrue(boxes['bet_a'][0]['t'].startswith('LAR covered the 1H spread 75% (9-3)'))
        self.assertTrue(boxes['fade_a'][0]['t'].startswith('LAR failed to cover the 1H spread 80% (8-2) on the road'))
        self.assertEqual(boxes['bet_h'], [])

    def test_line_check_moves_go_to_the_side_they_moved_toward(self):
        sp = bb.sport_of('nfl')
        g = {'away': 'lar', 'home': 'sf', 'odds': {}}
        moves = {'1h': {'ats': {'o': [-3.5, -110], 'n': [-2.5, -110], 'd': -1, 'pts': 1.0, 'kind': 'line'},
                        'total': {'o': [23.5, -110, -110], 'n': [22.5, -110, -110], 'd': -1, 'pts': 1.0, 'kind': 'line'}}}
        boxes, _ = bb.bf_items(sp, g, {}, moves, '/')
        self.assertIn('toward the Rams', boxes['bet_a'][0]['t'])
        self.assertIn('+3.5 to +2.5', boxes['bet_a'][0]['t'])
        self.assertIn('23.5 to 22.5', boxes['under'][0]['t'])


class AllMarketsTest(unittest.TestCase):
    """Chris, Dec 14: every market in the bet builder: team totals, BTTS, 3-way, the full game."""
    def test_grades(self):
        import best_bets as B
        g = {'state': 'final', 'as': 24, 'hs': 31, 'res': {'1p': {'sc': [1, 1]}, '1h': {'sc': [10, 17]}}}
        self.assertEqual(B.grade_bet({'seg': 'game', 'mk': 'ats', 'side': 'away', 'line': 11.5}, g), 'W')
        self.assertEqual(B.grade_bet({'seg': '1h', 'mk': 'tt', 'side': 'home', 'ou': 'over', 'line': 16.5}, g), 'W')
        self.assertEqual(B.grade_bet({'seg': '1h', 'mk': 'tt', 'side': 'away', 'ou': 'under', 'line': 10}, g), 'P')
        self.assertEqual(B.grade_bet({'seg': '1p', 'mk': 'btts', 'side': 'yes'}, g), 'W')
        self.assertEqual(B.grade_bet({'seg': '1p', 'mk': 'ml3', 'side': 'draw'}, g), 'W')
        self.assertEqual(B.grade_bet({'seg': '1p', 'mk': 'ml3', 'side': 'home'}, g), 'L')


if __name__ == '__main__':
    unittest.main()


class RedraftAroundBetsTest(unittest.TestCase):
    """Dec 14: a redraft writes The Numbers Behind Our Lean around the posted bets."""

    def test_bets_in_words(self):
        import best_bets_draft as d
        sp = bb.sport_of('nba')
        g = {'away': 'mil', 'home': 'dal'}
        out = d.bets_of(sp, g, {'bets': [{'seg': '1q', 'mk': 'ats', 'side': 'away', 'line': 1.5, 'price': 100, 'u': 1}]})
        self.assertEqual(len(out), 1)
        self.assertIn('+1.5', out[0])
        self.assertEqual(d.bets_of(sp, g, None), [])
