"""Live Betting (Chris, Dec 27): one consensus 2nd-half line, in the engine, the record and the Worker."""
import json
import os
import re
import sys
import tempfile
import unittest
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
import second_half as S   # noqa: E402


def row(**k):
    r = {'id': 'g1', 'd': '2026-12-26', 'side': 'home', 'final': True, 'm2': -4, 't2': 100, 'base': -1.5, 'btot': 105.0,
         'cline': -2.5, 'cprice': -110, 'coprice': -105, 'cbooks': 3, 'ctot': 106.5, 'cpo': -115, 'cpu': -110, 'ctbooks': 4}
    r.update(k)
    return r


class Consensus(unittest.TestCase):
    def test_most_common_number(self):
        c = S.consensus([(106.5, -110, -110), (106.5, -120, -100), (107, -110, -110), (183.5, -300, 230)])
        self.assertEqual((c[0], c[3], c[4]), (106.5, 2, 4))

    def test_needs_two_books(self):
        self.assertIsNone(S.consensus([(106.5, -110, -110), (107, -110, -110)]))
        self.assertIsNone(S.consensus([(106.5, -110, -110)]))
        self.assertIsNone(S.consensus([]))

    def test_tie_goes_to_the_middle(self):
        self.assertEqual(S.consensus([(1, 0, 0), (1, 0, 0), (3, 0, 0), (3, 0, 0), (3.5, 0, 0)])[0], 3)

    def test_grade(self):
        self.assertEqual(S.grade({'list': 'under'}, row())[0], 'W')
        self.assertEqual(S.grade({'list': 'under'}, row())[3], 1.5)
        self.assertEqual(S.grade({'list': 'fade'}, row())[0], 'W')      # the home team lost the half by 4 at -2.5
        self.assertIsNone(S.grade({'list': 'over'}, row(ctot=None)))


class Results(unittest.TestCase):
    def test_old_calls_move_to_the_consensus(self):
        was = S.OUT, S.HALF_DIR
        with tempfile.TemporaryDirectory() as d:
            S.OUT, S.HALF_DIR = d, d
            try:
                plays = [{'market': 'under', 'side': 'under', 'line': 183.5, 'price': 230, 'size': 1, 'bet': '2H Under 183.5'},
                         {'market': 'side', 'side': 'home', 'line': 13.5, 'price': -110, 'size': 1, 'bet': 'Magic 2H +13.5'}]
                with open(os.path.join(d, '2026-12-26.json'), 'w') as fh:
                    json.dump({'games': {'g1': {'sport': 'nba', 'plays': plays}}}, fh)
                out = S.halftime_results({'nba': [row()]}, datetime(2026, 12, 27, 15, tzinfo=timezone.utc))
                by = {p['market']: p for p in out['plays']}
                self.assertEqual((by['under']['line'], by['under']['res'], by['under']['one_book']['line']), (106.5, 'W', 183.5))
                self.assertEqual((by['side']['line'], by['side']['res']), (-2.5, 'L'))
                out = S.halftime_results({'nba': [row(ctot=None)]}, datetime(2026, 12, 27, 15, tzinfo=timezone.utc))
                p = [x for x in out['plays'] if x['market'] == 'under'][0]
                self.assertTrue(p['no_cons'] and 'res' not in p)
            finally:
                S.OUT, S.HALF_DIR = was


class Page(unittest.TestCase):
    def test_worker_uses_the_same_rule(self):
        js = open(os.path.join(ROOT, 'worker', 'rtyb-admin-worker.js'), encoding='utf-8').read()
        self.assertEqual(int(re.search(r'const HT_MIN = (\d)', js)[1]), S.CONS_MIN)

    def test_features_come_before_sports(self):
        html = open(os.path.join(ROOT, 'ops-n2viaz', 'index.html'), encoding='utf-8').read()
        self.assertLess(html.index('id="shTabs"'), html.index('id="shSports"'))
        self.assertIn('Moneyline Sports', html)


if __name__ == '__main__':
    unittest.main()
