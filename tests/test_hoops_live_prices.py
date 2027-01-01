"""The basketball live price pull (Chris, Jan 1): when it asks, and the box score it counts from the plays."""
import os
import sys
import unittest
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'scripts'))
import hoops_live_prices as P   # noqa: E402


def play(kind, made=False, worth=0, shot=False, pts=None, text=''):
    return {'type_text': kind, 'scoring_play': made, 'score_value': worth, 'shooting_play': shot, 'points_attempted': pts, 'text': text}


class Hoops(unittest.TestCase):
    def test_ask_at(self):
        end = datetime(2026, 12, 1, 1, 0, tzinfo=timezone.utc)
        self.assertEqual(P.ask_at(end, end + timedelta(minutes=15), True), end + timedelta(minutes=9))
        self.assertEqual(P.ask_at(end, end + timedelta(minutes=3), False), end + timedelta(minutes=3))

    def test_tally(self):
        t = [0] * len(P.STATS)
        for r in (play('Jump Shot', True, 3, True, 3), play('Jump Shot', False, 0, True, None, 'X misses 24-foot three point jumper'), play('Driving Layup Shot', True, 2, True, 2),
                  play('Free Throw - 1 of 2', True, 1, True, 1), play('Free Throw - 2 of 2', False, 1, True, 1), play('Offensive Rebound'),
                  play('Bad Pass Turnover'), play('Personal Foul')):
            P.tally(r, t)
        self.assertEqual(dict(zip(P.STATS, t)), {'pts': 6, 'fg2m': 1, 'fg2a': 1, 'rimm': 1, 'rima': 1, 'fg3m': 1, 'fg3a': 2, 'ftm': 1, 'fta': 2,
                                                 'oreb': 1, 'dreb': 0, 'tov': 1, 'foul': 1})


if __name__ == '__main__':
    unittest.main()
