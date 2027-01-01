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


class Fades(unittest.TestCase):
    def test_two_teams_on_one_bet_count_once(self):
        rs = []
        for n in range(1, 13):   # both teams go Over every time; the line is 5 higher than expected, so the fade is the Under
            for side, t, o in (('home', 'a', 'b'), ('away', 'b', 'a')):
                rs.append(row(id=f'g{n}', d=f'2026-12-{n:02d}', st=f'2026-12-{n:02d}T20:00:00Z', season='2026-27', side=side, team=t, opp=o,
                              ha=side, gfav=None, line=None, tot=110.0, real=False, half=0, ats='W', am=1, ou='O', om=9, t2=119,
                              ctot=110.0, btot=105.0))
        rec, log = S.fade_leaders('nba', rs, S.settings(), {'a': ['Aces'], 'b': ['Bees']})
        self.assertEqual(rec['total']['2026-27']['better'][:2], [0, 4])   # 8 games to qualify, then 4 games, one bet each
        self.assertEqual(len([x for x in log if x['market'] == 'under']), 4)
        self.assertEqual(log[-1]['game'], 'Bees @ Aces')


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

    def test_results_has_every_sport_and_second_wind(self):   # Chris, Jan 1
        html = open(os.path.join(ROOT, 'ops-n2viaz', 'index.html'), encoding='utf-8').read()
        self.assertIn('data-sh-sport="all"', html)
        self.assertIn("['wind', 'Second Wind']", html)
        for sport, tag, *_ in S.TAGS:   # the page explains every Second Wind bet the engine has
            self.assertIn(f"['{sport}', '{tag}',", html)


class Tagged(unittest.TestCase):
    """Outlier and line-move games (Chris, Dec 30)."""
    def test_outlier_tag(self):
        six = [140, 142, 144, 146, 148, 170]   # average 148.3, high 170
        self.assertEqual(S.pregame('ncaab', {}, 160, [six, []]), ['high'])
        self.assertEqual(S.pregame('ncaab', {}, 171, [six, []]), [])      # a season high
        self.assertEqual(S.pregame('ncaab', {}, 154.5, [six, []]), [])    # under 155
        self.assertEqual(S.pregame('ncaab', {}, 160, [six[:5], []]), [])  # five games only
        self.assertEqual(S.pregame('nfl', {}, 50, [[], []]), [])

    def test_a_tag_needs_both_seasons(self):
        def many(season, w, l):
            return [row(id=f'{season}{i}', season=season, pre=['high'], t2=100 if i < w else 120) for i in range(w + l)]
        ok = S.tag_rules('ncaab', many('2025-26', 20, 8) + many('2026-27', 12, 6))
        self.assertEqual([(r['kind'], r['tag'], r['market'], r['rec'][:2]) for r in ok], [('tag', 'high', 'under', [32, 14])])
        self.assertEqual(S.tag_rules('ncaab', many('2025-26', 20, 8) + many('2026-27', 6, 12)), [])

    def test_worker_reads_tags_and_bets_one_unit(self):
        js = open(os.path.join(ROOT, 'worker', 'rtyb-admin-worker.js'), encoding='utf-8').read()
        self.assertIn('r.kind === "tag"', js)
        self.assertNotIn('strong ? 1 : 0.5', js)
        self.assertNotIn('PASS · ', js)   # passes are saved, never sent
        self.assertIn('SECOND WIND', js)


if __name__ == '__main__':
    unittest.main()
