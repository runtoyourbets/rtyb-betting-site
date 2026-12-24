"""The free team table (scripts/free_records.py; Chris, Dec 24)."""
import os
import re
import sys
import unittest

ROOT = os.path.join(os.path.dirname(__file__), '..')
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
import free_records  # noqa: E402
import seo_text  # noqa: E402
import sports  # noqa: E402


def game(away, home, ats, state='final'):
    return {'away': away, 'home': home, 'state': state, 'start': '2026-12-01T00:00Z',
            'res': {'1h': {'sc': [10, 7], 'su': 'W', 'ats': ats, 'tot': 'O'}}}


DOC = {'teams': {t: {'name': t.upper(), 'short': t.title()} for t in ('aa', 'bb', 'cc')},
       'games': {'2026-12-01': [game('aa', 'bb', 'W'), game('aa', 'cc', 'P')],
                 '2026-12-02': [game('bb', 'aa', 'W', 'in'), {'away': 'aa', 'home': 'bb', 'state': 'pre'}]}}


class FreeRecordsTest(unittest.TestCase):
    def test_every_sport_has_a_market_it_grades(self):
        import sport_build
        for sp in sports.SPORTS:
            k, m = free_records.spec(sp['key'])
            self.assertIn((k, m), [(x[0], x[1]) for x in sport_build.page_markets(sp)], sp['key'])

    def test_finals_only_and_order(self):
        rs = free_records.rows(sports.BY_KEY['nba'], DOC)
        self.assertEqual([t for t, _ in rs], ['aa', 'bb', 'cc'])
        self.assertEqual([a.rec() for _, a in rs], ['1-0-1', '0-1-0', '0-0-1'])   # the game under way doesn't count

    def test_table_lists_every_team(self):
        sp = sports.BY_KEY['nba']
        html = free_records.table(sp, DOC, free_records.rows(sp, DOC), lambda t: '', lambda t: f'/{t}/')
        self.assertEqual(html.count('class="tl-row"'), 3)
        self.assertIn('100%', html)
        self.assertNotIn('data-pm-top', html)

    def test_only_the_free_view_skips_the_bar(self):
        with open(os.path.join(ROOT, 'assets', 'sport.js'), encoding='utf-8') as f:
            js = f.read()
        body = re.search(r'function tlOpen\(k, m\) \{(.*?)\n  \}', js, re.S).group(1)
        for part in ("tl.side === 'all'", '!tl.today', "SP.which === 'this'", "CF_SCOPE === 'all'", '!tlPrem()'):
            self.assertIn(part, body)

    def test_team_page_text_counts_finals_only(self):
        with open(seo_text.__file__, encoding='utf-8') as f:
            src = f.read()
        self.assertIn("g.get('res') and g.get('state') == 'final'", src)


if __name__ == '__main__':
    unittest.main()
