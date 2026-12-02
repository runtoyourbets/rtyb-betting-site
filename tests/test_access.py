"""
Guest / Free / Premium, test mode (Chris, Dec 1): one rules file (config/access.json),
one helper (assets/access.js from scripts/access_client.js) on every page, and Picks
cards that keep the pick out of the page.
"""
import json
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
import access  # noqa: E402
import account  # noqa: E402
import picks_pages  # noqa: E402


class ConfigTest(unittest.TestCase):
    def setUp(self):
        self.c = access.config()

    def test_states_and_default(self):
        self.assertEqual(self.c['states'], ['guest', 'free', 'premium'])
        self.assertEqual(self.c['default_state'], 'guest')

    def test_the_rules_chris_set(self):
        L = self.c['lists']
        for k in ('front.picks', 'front.trends', 'front.streaks'):   # home and every Arena: Guest - Free - Free
            self.assertEqual((L[k]['guest'], L[k]['free'], L[k]['premium']), (1, 3, None))
        for k in ('index.picks', 'index.trends', 'index.streaks'):   # the index pages: Guest - Free - Premium
            self.assertEqual((L[k]['guest'], L[k]['free'], L[k]['premium']), (1, 2, None))
        self.assertEqual(self.c['where']['home'], self.c['where']['hub'])   # home and the Arenas the same
        for page in ('picks', 'trends', 'streaks'):   # each index page its own rules
            self.assertTrue(self.c['where']['index:' + page])
        # sport Streaks pages (Chris, Dec 2): Top G-F-P; In Play Today and Still Running G-F-F, rest Premium
        self.assertEqual((L['sport.streaks.top']['guest'], L['sport.streaks.top']['free']), (1, 2))
        # a free account sees 5 trend cards in all on a sport Trends page and a matchup page (Chris, Dec 2)
        pool = self.c['pools']['trends']
        self.assertEqual((pool['guest'], pool['free'], pool['premium']), (None, 5, None))
        self.assertEqual(set(pool['kinds']), {'sport.trends.matchup', 'sport.trends.team', 'sport.trends.league', 'h2h.trends'})
        for k in ('sport.streaks.inplay', 'sport.streaks.running', 'sport.streaks.longest'):
            self.assertEqual((L[k]['guest'], L[k]['free'], L[k]['premium']), (1, 3, None))
        for page in ('matchups', 'odds', 'stats'):   # open to every state, nothing gated (Chris, Dec 2)
            self.assertEqual(self.c['where']['index:' + page], [])
        self.assertEqual((L['sport.trends.matchup']['guest'], L['sport.trends.team']['guest'], L['sport.trends.league']['guest']), (1, 1, 2))
        self.assertEqual((L['sport.trends.matchup']['free'], L['sport.trends.team']['free'], L['sport.trends.league']['free']), (3, 3, 4))
        self.assertEqual(L['sport.picks']['guest'], {'page': 1})
        self.assertEqual(L['sport.picks']['free'], 1)
        for k in ('h2h.streaks', 'team.trends', 'team.streaks'):
            self.assertEqual((L[k]['guest'], L[k]['free']), ({'page': 1}, {'page': 3}))
        self.assertEqual((L['h2h.trends']['guest'], L['h2h.trends']['free']), ({'page': 1}, {'page': 5}))   # 5 trend cards (Chris, Dec 2)
        for f in ('due', 'days', 'odds_settings', 'stats_recent', 'stats_sort', 'units', 'games_past', 'h2h_history', 'daily_card'):
            self.assertEqual(self.c['features'][f], 'free')

    def test_every_list_and_click_is_defined(self):
        for page, rules in self.c['where'].items():
            if page.startswith('_'):
                continue
            for kind, sel in rules:
                self.assertIn(kind, self.c['lists'], page)
        for page, rules in self.c['clicks'].items():
            if page.startswith('_'):
                continue
            for feat, sel in rules:
                self.assertIn(feat, self.c['features'], page)
        for k in self.c['features']:
            self.assertIn(k, self.c['feature_words'])


class ScriptTest(unittest.TestCase):
    def test_the_helper_carries_the_config(self):
        js = access.script()
        self.assertNotIn('__ACCESS_CONFIG__', js)
        self.assertIn('"index.picks"', js)
        for name in ('getState', 'setState', 'canSee'):
            self.assertIn(name + ':', js)

    def test_every_page_loads_it(self):
        self.assertIn('assets/access.js?v=', account.ACCOUNT_JS)


class PicksCardTest(unittest.TestCase):
    def test_the_pick_stays_out_of_the_page(self):
        class S:
            key, weekly = 'nhl', False
            badge = staticmethod(lambda slug, size, root: '')
            code = staticmethod(lambda slug: slug.upper())
        p = {'id': 'nhl|1|1p|total|hi', 'away': 'tb', 'home': 'mtl', 'start': None, 'pick': '1P Over 1.5', 'price': -125,
             'net': 6, 'tags': ['Over', 'Hot'], 'says': ['TB has gone Over in the 1st period in 19 of 26 this season (73%).']}
        html = picks_pages.card(S, p, '', lead='Over')
        for leak in ('Over 1.5', '-125', '73%', 'total', '|hi'):
            self.assertNotIn(leak, html)
        key = html.split('data-pk-key="')[1].split('"')[0]
        self.assertIn('1P Over 1.5', picks_pages.BODIES[key])


if __name__ == '__main__':
    unittest.main()


class RowsTest(unittest.TestCase):
    """Chris, Dec 2: home and every Arena get a Today's Picks row under Hottest Trends; row
    cards show no badges (Stacked leads with the pick's own first narrative)."""

    def test_row_lead(self):
        p = {'tags': ['Over', 'Due', 'Fresh', 'Road Weary']}
        self.assertEqual(picks_pages.row_lead('Stacked', p), 'Over')
        self.assertEqual(picks_pages.row_lead('Hot', p), 'Hot')

    def test_picks_row_sits_under_hottest_trends(self):
        src = open(os.path.join(ROOT, 'scripts', 'front.py'), encoding='utf-8').read()
        i, j = src.index("box('fv-trends'"), src.index("box('fv-picks'")
        self.assertLess(i, j)
        css = open(os.path.join(ROOT, 'template.html'), encoding='utf-8').read()
        self.assertIn('"trends trends" "picks picks"', css)

    def setUp(self):
        self.c = access.config()

    def test_locked_card_face(self):
        js = access.script()
        # Chris, Dec 2: View Free Picks / Unlock All Picks; the sport icon and the logos; a
        # streak's logo blurred; no Free / Premium pill
        for bit in ('acc-face', 'acc-face-btn', 'sportIcon', 'logoLine', 'acc-face-blur'):
            self.assertIn(bit, js)
        self.assertNotIn('acc-tier-', js)
        self.assertNotIn('Free with an account', js)            # no extra line under the title
        self.assertIn("'View All '", js)                          # View All Streaks / Picks / Trends
        self.assertIn("'Go Premium'", js)                         # the premium call to action
        self.assertIn('acc-band', js)                             # rows: one centered band a section
        self.assertNotIn("'View Free '", js)
        self.assertNotIn('acc-face-t"', js)                       # just the lock, no text under it (Chris, Dec 2)
        self.assertEqual(self.c['phone_cards'], 2)               # phones: 2 cards a row section
