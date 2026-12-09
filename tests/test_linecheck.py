"""Line Check (Chris, Dec 9): scripts/linecheck.py's moves and the badge's picks."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'scripts'))
import linecheck  # noqa: E402
import front  # noqa: E402


class MoveTest(unittest.TestCase):
    def test_spread_points_toward_home(self):
        x = linecheck.line_move('ats', {'home': {'line': -8.5, 'price': -110}, 'away': {'line': 8.5, 'price': -110}},
                                {'home': {'line': -10.5, 'price': -110}, 'away': {'line': 10.5, 'price': -110}})
        self.assertEqual((x['d'], x['pts'], x['b']), (1, 2.0, '1.5+'))

    def test_spread_half_point_toward_away(self):
        x = linecheck.line_move('ats', {'home': {'line': -3, 'price': -110}}, {'home': {'line': -2.5, 'price': -110}})
        self.assertEqual((x['d'], x['b']), (-1, '0.5-1'))

    def test_puck_line_flip_is_not_a_move(self):
        x = linecheck.line_move('ats', {'home': {'line': -1.5, 'price': 230}}, {'home': {'line': 1.5, 'price': -300}}, fixed=True)
        self.assertEqual(x['d'], 0)

    def test_total_price_to_the_over(self):
        x = linecheck.line_move('total', {'line': 1.5, 'over': -110, 'under': -110}, {'line': 1.5, 'over': -135, 'under': 110})
        self.assertEqual(x['d'], 1)
        self.assertTrue(x['b'].endswith('to Over'))

    def test_small_price_change_is_steady(self):
        x = linecheck.line_move('total', {'line': 5.5, 'over': -110, 'under': -110}, {'line': 5.5, 'over': -112, 'under': -108})
        self.assertEqual(x['d'], 0)

    def test_moneyline_two_percent(self):
        x = linecheck.line_move('ml', {'away': 115, 'home': -125}, {'away': 130, 'home': -150})
        self.assertEqual(x['d'], 1)
        x = linecheck.line_move('ml', {'away': 115, 'home': -125}, {'away': 113, 'home': -123})
        self.assertEqual(x['d'], 0)


class PickTest(unittest.TestCase):
    def test_picks(self):
        self.assertEqual(front.lc_pick('ats', 'home'), 'home')
        self.assertEqual(front.lc_pick('total', bet='under'), 'under')
        self.assertEqual(front.lc_pick('tt', 'away', 'over'), 'away-over')
        self.assertEqual(front.lc_pick('btts', 'home', 'over'), '')


if __name__ == '__main__':
    unittest.main()


class CollegeBooksTest(unittest.TestCase):
    """College games need 2+ books to show (Chris, Dec 9; sports.MIN_BOOKS)."""
    def test_game_lined_needs_two_books(self):
        import sports
        sp = next(s for s in sports.SPORTS if s['key'] == 'ncaab')
        sport = front.Sport(sp)
        g = {'state': 'pre', 'odds': {'1h': {'total': {'line': 70.5, 'over': -110, 'under': -110}}}}
        self.assertTrue(front.game_lined(sport, dict(g, nb=3)))
        self.assertFalse(front.game_lined(sport, dict(g, nb=1)))
        self.assertFalse(front.game_lined(sport, dict(g, nb=0)))

    def test_book_count(self):
        import sport_build
        row = {'books': {'1h': {'ats': {'dk': {'home': {}}, 'fd': {'home': {}}}}}, 'full': {'books': {'game': {'ml': {'dk': {'home': -110}, 'mgm': {'home': -105}}}}}}
        self.assertEqual(sport_build.book_count(row), 3)


class ProjectedTotalTest(unittest.TestCase):
    """Picks' Projected total row: the numbers, never the sentence's last period (Chris, Dec 9)."""
    def test_no_trailing_period(self):
        import picks_pages
        row = picks_pages.stat_row('Season scoring averages project 149.5 in the 1st half, against a total of 142.5.', 'total')
        self.assertEqual(row[1], '149.5 vs 142.5')
