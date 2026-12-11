"""The admin's Goalies tab (Chris, Dec 11): a picked starter shows as confirmed until the league's own replaces it."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'scripts'))
import nhl_sport  # noqa: E402

G1 = {'id': 1, 'name': 'A. One', 'last': 'One'}


def games():
    return [{'id': 10, 'start': '2026-12-10T00:00:00Z', 'state': 'final', 'away': 'NYR', 'home': 'DET',
             'ag': dict(G1), 'hg': {'id': 2, 'name': 'B. Two', 'last': 'Two'}},
            {'id': 11, 'start': '2026-12-12T00:00:00Z', 'state': 'pre', 'away': 'NYR', 'home': 'DET', 'ag': None, 'hg': None}]


class PickTest(unittest.TestCase):
    def test_last_starter_expected(self):
        gs = games()
        nhl_sport.expected_goalies(gs, picks={})
        self.assertEqual(gs[1]['ag']['status'], 'expected')
        self.assertEqual(gs[1]['ag']['id'], 1)

    def test_pick_is_confirmed(self):
        gs = games()
        nhl_sport.expected_goalies(gs, picks={'11': {'away': {'id': 9, 'name': 'J. Korpisalo'}}})
        self.assertEqual(gs[1]['ag'], {'id': 9, 'name': 'J. Korpisalo', 'last': 'Korpisalo', 'status': 'confirmed'})
        self.assertEqual(gs[1]['hg']['status'], 'expected')   # the side not picked keeps the last starter

    def test_league_wins(self):
        gs = games()
        gs[1]['ag'] = {'id': 5, 'name': 'L. League', 'last': 'League', 'status': 'confirmed'}
        nhl_sport.expected_goalies(gs, picks={'11': {'away': {'id': 9, 'name': 'J. Korpisalo'}}})
        self.assertEqual(gs[1]['ag']['id'], 5)

    def test_slate(self):
        doc = {'games': {'2026-12-10': games()[:1], '2026-12-11': games()[1:]}}
        from datetime import datetime, timezone
        s = nhl_sport.goalie_slate(doc, now_utc=datetime(2026, 12, 11, 20, tzinfo=timezone.utc))
        self.assertEqual([g['id'] for g in s['games']], [11])
        self.assertIn(1, [o['id'] for o in s['games'][0]['awayOpts']])


if __name__ == '__main__':
    unittest.main()
