"""
Stats · Day of Week (Chris, Dec 1): every team ranked by how it has done on one day of
the week. Its own page next to Overview and Splits, for the daily sports only.
"""
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
import build_site  # noqa: E402
import sports  # noqa: E402


class DayOfWeekTest(unittest.TestCase):
    def test_daily_sports_only(self):
        for sp in sports.SPORTS:
            with self.subTest(sp['key']):
                has = 'days' in [x[0] for x in build_site.stats_pages(sp)]
                self.assertEqual(has, sp.get('schedule') != 'week')

    def test_a_tab_next_to_overview_and_splits(self):
        html = build_site.stats_tabs_html(sports.BY_KEY['nhl'], 'days')
        self.assertIn('Day of Week', html)
        self.assertIn('href="/nhl/stats/day-of-week/" aria-current="page"', html)
        self.assertNotIn('Day of Week', build_site.stats_tabs_html(sports.BY_KEY['nfl'], 'stats'))

    def test_title_and_h1(self):
        self.assertEqual(sports.h1('nhl', 'days'), 'NHL First Period Day of Week Stats')

    def test_the_page_draws_from_the_sport_data(self):
        js = open(os.path.join(ROOT, 'assets', 'sport.js'), encoding='utf-8').read()
        self.assertIn("else if (SECTION === 'days') renderDays();", js)
        self.assertIn("'splits', 'days', 'edges'", js)   # NHL reads sport.json here too


if __name__ == '__main__':
    unittest.main()
