"""The third nav bar and the Stats index's Team Leaders (Chris, Dec 25)."""
import os
import re
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'scripts'))
import build_site  # noqa: E402
import front  # noqa: E402
import sports  # noqa: E402
import stats_index  # noqa: E402


class StatsNavTest(unittest.TestCase):
    def test_every_sport_lists_teams_second_and_college_conferences(self):
        for sp in sports.SPORTS:
            names = [x[1] for x in build_site.stats_links(sp)]
            want = ['Overview', 'Teams'] + (['Conferences'] if sp['key'] in sports.CONF_SPORTS else []) + ['Splits', 'Day of Week', 'Combos']
            self.assertEqual(names, want, sp['key'])

    def test_bar_marks_one_page_and_goes_in_once(self):
        nba = sports.BY_KEY['nba']
        page = '<header></header><div class="hm" id="hnMenu" hidden></div><main></main>'
        for cur, href in (('stats', '/nba/stats/'), ('teams', '/nba/teams/'), ('combos', '/nba/stats/combos/')):
            html = build_site.with_stats_bar(page, nba, cur)
            self.assertEqual(html.count('class="hr3"'), 1)
            self.assertEqual(re.findall(r'href="([^"]+)" aria-current="page"', html), [href])
            self.assertLess(html.index('hr3'), html.index('hnMenu'))
        self.assertEqual(build_site.with_stats_bar('<main></main>', nba, 'stats'), '<main></main>')

    def test_phone_cards_match_the_bar(self):
        for key in ('nfl', 'ncaaf'):
            sp = sports.BY_KEY[key]
            html = build_site.stats_tabs_html(sp, 'teams')
            self.assertEqual(html.count('class="stc"'), len(build_site.stats_links(sp)))
            self.assertEqual('stc-odd' in html, key == 'nfl')

    def test_leaders_leave_out_short_records(self):
        for sp in sports.LAUNCHED:
            doc = front.Sport(sp).doc
            top = stats_index.leaders(sp, doc)
            self.assertLessEqual(len(top), stats_index.LEADERS)
            if top:
                self.assertEqual([a.pct for _, a in top], sorted((a.pct for _, a in top), reverse=True))
                most = max(a.gp for _, a in stats_index.free_records.rows(sp, doc))
                self.assertTrue(all(a.gp * 2 >= most for _, a in top), sp['key'])


if __name__ == '__main__':
    unittest.main()
