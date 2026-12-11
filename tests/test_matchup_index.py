"""College matchup pages stay in Google's index only when the pair meets this season (Chris, Dec 10;
h2h.indexed): a game with a line or one still to play. Pro pages always stay."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'scripts'))
import h2h  # noqa: E402

NCAAB, NBA = {'key': 'ncaab'}, {'key': 'nba'}


class MatchupIndexTest(unittest.TestCase):
    def test_pro_always_indexed(self):
        self.assertTrue(h2h.indexed(NBA, []))

    def test_college_no_meeting_this_season(self):
        self.assertFalse(h2h.indexed(NCAAB, []))

    def test_college_unlined_final(self):
        self.assertFalse(h2h.indexed(NCAAB, [('2026-12-01', {'state': 'final', 'nb': 1})]))

    def test_college_lined_final(self):
        self.assertTrue(h2h.indexed(NCAAB, [('2026-12-01', {'state': 'final', 'nb': 3})]))

    def test_college_still_to_play(self):
        self.assertTrue(h2h.indexed(NCAAB, [('2027-01-20', {'state': 'pre'})]))

    def test_older_games_without_a_count_use_saved_odds(self):
        self.assertTrue(h2h.lined({'state': 'final', 'fo': {'game': {'ml': {'away': 120, 'home': -140}}}}))
        self.assertFalse(h2h.lined({'state': 'final'}))


if __name__ == '__main__':
    unittest.main()
