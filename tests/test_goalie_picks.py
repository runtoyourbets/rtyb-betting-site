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
        nhl_sport.expected_goalies(gs, picks={}, dfo={})
        self.assertEqual(gs[1]['ag']['status'], 'expected')
        self.assertEqual(gs[1]['ag']['id'], 1)

    def test_pick_is_confirmed(self):
        gs = games()
        nhl_sport.expected_goalies(gs, picks={'11': {'away': {'id': 9, 'name': 'J. Korpisalo'}}}, dfo={})
        self.assertEqual(gs[1]['ag'], {'id': 9, 'name': 'J. Korpisalo', 'last': 'Korpisalo', 'status': 'confirmed'})
        self.assertEqual(gs[1]['hg']['status'], 'expected')   # the side not picked keeps the last starter

    def test_league_wins(self):
        gs = games()
        gs[1]['ag'] = {'id': 5, 'name': 'L. League', 'last': 'League', 'status': 'confirmed'}
        nhl_sport.expected_goalies(gs, picks={'11': {'away': {'id': 9, 'name': 'J. Korpisalo'}}}, dfo={})
        self.assertEqual(gs[1]['ag']['id'], 5)

    def test_slate(self):
        doc = {'games': {'2026-12-10': games()[:1], '2026-12-11': games()[1:]}}
        from datetime import datetime, timezone
        s = nhl_sport.goalie_slate(doc, now_utc=datetime(2026, 12, 11, 20, tzinfo=timezone.utc))
        self.assertEqual([g['id'] for g in s['games']], [11])
        self.assertIn(1, [o['id'] for o in s['games'][0]['awayOpts']])


if __name__ == '__main__':
    unittest.main()


class DailyFaceoffTest(unittest.TestCase):
    """Daily Faceoff's starters (Chris, Dec 13; scripts/fetch_goalies_dfo.py): after the box score and
    the admin's pick, before the team's last starter."""

    def page(self):
        import json
        data = {'props': {'pageProps': {'data': [{
            'awayTeamAbbreviation': 'TBL', 'homeTeamAbbreviation': 'STL', 'dateGmt': '2026-12-14T01:00:00.000Z',
            'awayGoalieName': 'Dennis Hildeby', 'awayNewsStrengthName': 'Confirmed', 'awayNewsDetails': 'Hildeby starts.',
            'homeGoalieName': 'Jordan Binnington', 'homeNewsStrengthName': None}]}}}
        return '<html><script id="__NEXT_DATA__" type="application/json">' + json.dumps(data) + '</script></html>'

    def test_parse_maps_codes_and_status(self):
        import fetch_goalies_dfo as dfo
        rows = dfo.parse(self.page())
        self.assertEqual((rows[0]['away'], rows[0]['home']), ('TB', 'STL'))
        self.assertEqual(rows[0]['ag']['status'], 'confirmed')
        self.assertEqual(rows[0]['hg']['status'], 'projected')
        self.assertEqual(dfo.parse('<html>no data</html>'), [])

    def test_order_box_score_pick_dfo_last(self):
        final = {'id': 1, 'state': 'final', 'start': '2026-12-12T00:00Z', 'away': 'TB', 'home': 'STL',
                 'ag': {'id': 5, 'name': 'A. Vasilevskiy', 'last': 'Vasilevskiy'}, 'hg': {'id': 6, 'name': 'J. Binnington', 'last': 'Binnington'}}
        g = {'id': 2, 'state': 'pre', 'start': '2026-12-14T01:00Z', 'away': 'TB', 'home': 'STL'}
        dfo = {('2026-12-13', 'TB', 'STL'): {'ag': {'name': 'Dennis Hildeby', 'status': 'confirmed'},
                                             'hg': {'name': 'Jordan Binnington', 'status': 'projected'}}}
        nhl_sport.expected_goalies([final, g], picks={}, dfo=dfo)
        self.assertEqual((g['ag']['last'], g['ag']['status']), ('Hildeby', 'confirmed'))
        self.assertIsInstance(g['hg']['id'], int)   # matched to his real id (the roster file, else this season's starts)
        self.assertEqual(g['hg']['status'], 'projected')
        g2 = dict(g, ag=None, hg=None)
        nhl_sport.expected_goalies([final, g2], picks={'2': {'away': {'id': 9, 'name': 'J. Doe'}}}, dfo=dfo)
        self.assertEqual(g2['ag']['last'], 'Doe')   # the admin's pick wins
        g3 = dict(g, ag=None, hg=None)
        nhl_sport.expected_goalies([final, g3], picks={}, dfo={})
        self.assertEqual((g3['ag']['last'], g3['ag']['status']), ('Vasilevskiy', 'expected'))
