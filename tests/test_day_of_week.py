"""
Stats · Day of Week (Chris, Dec 1; Dec 3 cleanup): All Games (the league on a day, every
segment and market) and Teams (every team ranked, no minimum). Every sport; NFL and
College Football pick Sunday / Saturday | Every Other Day.
"""
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
import build_site  # noqa: E402
import sports  # noqa: E402


class DayOfWeekTest(unittest.TestCase):
    def test_every_sport(self):
        for sp in sports.SPORTS:
            with self.subTest(sp['key']):
                self.assertIn('days', [x[0] for x in build_site.stats_pages(sp)])

    def test_a_tab_next_to_overview_and_splits(self):
        html = build_site.stats_tabs_html(sports.BY_KEY['nhl'], 'days')
        self.assertIn('Day of Week', html)
        self.assertIn('href="/nhl/stats/day-of-week/" aria-current="page"', html)
        self.assertIn('href="/nfl/stats/day-of-week/"', build_site.stats_tabs_html(sports.BY_KEY['nfl'], 'stats'))
        self.assertIn('href="/college-football/stats/day-of-week/"', build_site.stats_tabs_html(sports.BY_KEY['ncaaf'], 'stats'))

    def test_title_and_h1(self):
        self.assertEqual(sports.h1('nhl', 'days'), 'NHL First Period Day of Week Stats')

    def test_the_page_draws_from_the_sport_data(self):
        js = open(os.path.join(ROOT, 'assets', 'sport.js'), encoding='utf-8').read()
        self.assertIn("else if (SECTION === 'days') renderDays();", js)
        self.assertIn("'splits', 'days', 'edges'", js)   # NHL reads sport.json here too

    def test_views_groups_and_no_minimum(self):
        js = open(os.path.join(ROOT, 'assets', 'sport.js'), encoding='utf-8').read()
        self.assertNotIn('DW_MIN', js)                       # no 3-game minimum
        self.assertIn("[['all', 'All Games'], ['teams', 'Teams']]", js)
        self.assertIn("u.searchParams.set('view'", js)       # ?view=all|teams&day=...
        self.assertIn("u.searchParams.set('day', DW.day)", js)
        self.assertIn("D.sport === 'nfl' ? { n: 0, key: 'sun', name: 'Sunday' }", js)
        self.assertIn("D.sport === 'ncaaf' ? { n: 6, key: 'sat', name: 'Saturday' }", js)
        self.assertIn("['other', 'Every Other Day'", js)

    def test_how_to_read_has_no_minimum(self):
        for key in ('nba', 'nfl', 'ncaaf'):
            with self.subTest(key):
                html = build_site.how_to_read_html(sports.BY_KEY[key], 'days')
                self.assertNotIn('need 3 decided', html)
                self.assertNotIn('Small sample', html)
        self.assertIn('Every Other Day', build_site.how_to_read_html(sports.BY_KEY['nfl'], 'days'))


if __name__ == '__main__':
    unittest.main()
