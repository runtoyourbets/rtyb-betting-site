"""Run It Back (Chris, Dec 15): the stories come from code, the page shows only approved nights."""
import os
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'scripts'))
import run_it_back as R  # noqa: E402


class FakeS:
    def team(self, slug):
        return {'short': slug.title()}

    def code(self, slug):
        return slug.upper()

    doc = {}


def night(key='nba'):
    n = object.__new__(R.Night)
    n.key, n.night, n.S, n.pbp, n.nhl = key, '2026-12-14', FakeS(), {}, {}
    n.first = {'key': '1q', 'label': '1st Quarter'}
    return n


def game(a, h, sa, sh, away_line, total, ml_a, ml_h):
    return {'id': '1', 'away': a, 'home': h, 'as': sa, 'hs': sh, 'state': 'final',
            'fo': {'game': {'ats': {'away': {'line': away_line}}, 'total': {'line': total}, 'ml': {'away': ml_a, 'home': ml_h}}}}


class Stories(unittest.TestCase):
    def test_easy_money_and_dog(self):
        n = night()
        x = n.game(game('phi', 'orl', 101, 133, -2.5, 211.5, -125, 115))
        self.assertIn('easy', x['tags'])
        self.assertIn('total_big', x['tags'])
        b = n.rows([x])
        self.assertEqual(b['easy'][0]['text'], 'Orl +2.5 won by 32')
        self.assertEqual(b['easy'][0]['pill'], ['win', 'Covered by 34.5'])
        y = n.game(game('bkn', 'det', 108, 106, 9, 211.5, 290, -330))
        self.assertIn('dog', y['tags'])
        self.assertEqual(n.rows([y])['dogs'][0]['text'], 'Bkn +290 won 108-106')

    def test_bad_beat_by_half_a_point(self):
        n = night()
        x = n.game(game('no', 'lal', 103, 111, 7.5, 225.5, 250, -280))
        self.assertIn('beat_spread', x['tags'])
        # Chris, Dec 17: a half-point miss on its own is not a bad beat
        self.assertEqual(n.rows([x])['beats'], [])

    def test_framed_from_the_winning_side(self):
        import run_it_back as r
        self.assertEqual(r.framed('Favorites (ATS)', '18-26-0'), 'Underdogs 26-18 ATS (59%)')
        self.assertEqual(r.framed('Over/Under', '25-18-0'), 'Over 25-18 (58%)')
        self.assertEqual(r.framed('Over/Under', '18-25-0'), 'Under 25-18 (58%)')
        self.assertEqual(r.framed('Favorites (ML)', '10-3-0'), 'Favorites 10-3 straight up (77%)')
        self.assertEqual(r.framed('Home (ML)', '4-8-1'), 'Road teams 8-4 straight up (67%)')
        self.assertEqual(r.framed('O/U 1.5', '4-0'), 'Over 1.5 4-0 (100%)')

    def test_late_flip_from_play_by_play(self):
        n = night()
        n.pbp = {'1': {'pre2': [110, 112], 'late': [[4, '0:03', 115, 112, 'Brunson three']], 'leaders': []}}
        x = n.game(game('ny', 'hou', 115, 112, 1.5, 230.5, 100, -115))
        self.assertIn('late_winner_flip', x['tags'])


class Walkthrough(unittest.TestCase):   # Chris's Dec 15 rules
    def test_boat_race_and_came_up_short(self):
        n = night()
        n.S.segments = [{'key': '1q', 'label': '1st Quarter'}, {'key': '1h', 'label': '1st Half'}]
        g = game('wsh', 'bos', 103, 134, 7.5, 212.5, 240, -265)
        g['res'] = {'1q': {'sc': [22, 40]}, '1h': {'sc': [47, 71]}}
        g['fr'] = {'2h': {'sc': [56, 63]}}
        h = game('mia', 'chi', 125, 120, -8.5, 233.5, -330, 285)
        h['res'] = {'1q': {'sc': [27, 33]}, '1h': {'sc': [74, 57]}}
        h['fr'] = {'2h': {'sc': [51, 63]}}
        xs = [n.game(g), n.game(h)]
        st = n.segment_stories(xs)
        self.assertEqual(st['boat_races'], ['Bos'])
        self.assertEqual(st['came_up_short'][0]['team'], 'Mia')
        self.assertEqual(n.pairings(xs), {'Favorite + Over': ['Bos'], 'Dog + Over': ['Chi']})


class Pages(unittest.TestCase):
    def test_only_live_nights_get_pages(self):
        docs = [{'night': '2026-12-14', 'status': 'draft', 'headline': 'x', 'facts': {}},
                {'night': '2026-12-13', 'status': 'live', 'headline': 'Nets stun Detroit', 'dek': 'd', 'facts': {}, 'sports': {}}]
        with mock.patch.object(R, 'live_nights', return_value=[d for d in docs if d['status'] == 'live']):
            out = R.pages()
        self.assertEqual([p[0] for p in out], ['run-it-back/2026-12-13/', 'run-it-back/'])
        body = out[0][3]('../../')
        self.assertIn("Missed yesterday&#x27;s action? Let&#x27;s run it back.", body)
        self.assertIn('By RTYB Betting Staff', body)
        self.assertNotIn('CD', body)
        self.assertNotIn('onight', body)


if __name__ == '__main__':
    unittest.main()
