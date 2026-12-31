"""
The site nav, the index pages' day, Betting Guides anchors and Preview's
page titles (scripts/nav.py, front.py, guides.py, preview.py).
"""
import os
import re
import sys
import unittest
from datetime import datetime, timezone

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'scripts'))
import daily  # noqa: E402
import front  # noqa: E402
import guides  # noqa: E402
import nav  # noqa: E402
import sports  # noqa: E402


def status():
    return [(sp, True, 'LIVE') for sp in sports.LAUNCHED]


class NavTest(unittest.TestCase):
    def test_picks_link_everywhere(self):
        # Picks shows in every menu (gold, except the white pills inside an
        # opened sport in the phone menu); its own pages, never Preview (Chris, Nov 29)
        self.assertTrue(sports.PICKS_LIVE)   # the Picks pages are live (Chris, Dec 1)
        html = nav.header('', status())
        self.assertIn('class="hn-link hn-gold" href="picks/">Picks', html)
        self.assertIn('class="hm-pill" href="nhl/picks/">Picks', html)
        self.assertNotIn('hm-pill gold', html)
        self.assertIn('hm-all-btn gold', html)
        self.assertIn('class="hn-picks-pill" href="picks/"', html)

    def test_page_order(self):
        # the order is Chris's to set in admin Site settings (sport_pages); every page is in it
        got = [s for s, _, _ in sports.page_links('nba')]
        self.assertEqual(got, [x['key'] for x in sports.SETTINGS['sport_pages'] if x['key'] in got] + ['ratings'])   # Power Ratings after Teams (Chris, Dec 29)
        self.assertEqual(sorted(got), sorted(['picks', 'games', 'odds', 'trends', 'streaks', 'stats', 'teams', 'ratings']))

    def test_main_menu(self):
        # the order is Chris's to set in admin Site settings; every page is in it
        self.assertEqual(sorted(k for k, _ in sports.MAIN_MENU), sorted(['sports', 'matchups', 'odds', 'trends', 'streaks', 'stats', 'picks']))

    def test_no_on_tap(self):
        self.assertFalse(sports.PREVIEW_LIVE)   # Preview retired for Best Bets (Chris, Dec 13)
        html = nav.header('', status(), current='matchups')
        self.assertNotIn('on-tap', html)
        self.assertNotIn('On Tap', re.sub(r'<script\b.*?</script>', '', html, flags=re.S))

    def test_bottom_bar_six_tabs_each_switchable(self):
        # up to six tabs, each on or off in admin Site settings (Chris, Nov 29):
        # the bar shows exactly the tabs switched on, in the saved order
        want = [m['key'] for m in sports.SETTINGS['bottom_bar'] if m.get('on', True) is not False]
        self.assertEqual([k for k, _ in sports.BOTTOM_BAR], want)
        self.assertTrue(2 <= len(want) <= 6)
        bar = nav.bottom_bar('/')
        self.assertIn(f'data-n="{len(want)}"', bar)
        for m in sports.SETTINGS['bottom_bar']:
            self.assertEqual(f'href="/{sports.INDEX_FOLDERS[m["key"]]}"' in bar, m.get('on', True) is not False, m['key'])
        worker = open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'worker', 'rtyb-admin-worker.js')).read()
        self.assertIn('bottom_bar: ["matchups", "odds", "trends", "streaks", "stats", "picks"]', worker)
        self.assertIn('main_menu: ["sports", "matchups", "odds", "trends", "streaks", "stats", "picks"]', worker)

    def test_bottom_bar_current(self):
        html = nav.header('../', status(), current='odds')
        bar = html[html.index('<nav class="bb"'):]
        self.assertIn('href="../odds/" aria-current="page"', bar)
        self.assertEqual(bar.count('aria-current'), 1)
        self.assertEqual(re.findall(r'<span>(\w+)</span>', bar), [label for _, label in sports.BOTTOM_BAR])
        # a sport's Stats page lights the Stats tab, when admin has it on
        if 'stats' in dict(sports.BOTTOM_BAR):
            bar = nav.bottom_bar('/', nav.SECTION_TAB.get('stats'))
            self.assertIn('href="/stats/" aria-current="page"', bar)

    def test_rows(self):
        # home: no row 2; an index page: the section, All and the sports to the same section
        self.assertNotIn('class="hr2"', nav.header('', status()))
        html = nav.header('../', status(), current='odds')
        self.assertIn('<p class="hr2-label">Odds</p>', html)
        self.assertIn('href="../nhl/odds/"', html)
        # a sport page: its eight links (Power Ratings since Dec 31), the current one marked; Due Factor
        # lights Trends (its hub card), Streaks its own link (Chris, Nov 29)
        row = nav.sport_row('/', sports.BY_KEY['nhl'], 'games')
        self.assertEqual(len(re.findall(r'class="hr2-link[ "]', row)), 8)
        self.assertIn('href="/nhl/matchups/" aria-current="page"', row)
        for section, lit in (('trends', 'trends'), ('due', 'trends'), ('streaks', 'streaks')):
            row = nav.sport_row('/', sports.BY_KEY['nhl'], section)
            self.assertIn(f'href="/nhl/{lit}/" aria-current="page"', row)
            self.assertEqual(row.count('aria-current'), 1)

    def test_menu_has_no_learn(self):
        html = nav.header('', status())
        self.assertNotIn('learn/', html)
        self.assertIn('betting-guides/', html)


class SettingsTest(unittest.TestCase):
    def test_defaults_and_order(self):
        # every sport, in the order the admin's Site settings saved (content/site_settings.json)
        self.assertEqual(sorted(s['key'] for s in sports.SPORTS), sorted(['nhl', 'nba', 'wnba', 'mlb', 'ncaab', 'nfl', 'ncaaf', 'ncaabase']))
        saved = [x['key'] for x in sports.SETTINGS.get('sports') or []]
        self.assertEqual([s['key'] for s in sports.SPORTS], [k for k in saved if k in sports.BY_KEY] or [s['key'] for s in sports.SPORTS])
        self.assertEqual(sports.BY_KEY['ncaab']['menu_label'], 'College Basketball')
        # every sport "on": WNBA and MLB stay on the site out of season
        self.assertTrue(sports.is_launched('mlb'))

    def test_bad_file_falls_back(self):
        import tempfile
        with tempfile.NamedTemporaryFile('w', suffix='.json', delete=False) as f:
            f.write('{not json')
        self.assertEqual(sports.load_settings(f.name)['switches']['FOOTER'], 'home-only')
        os.remove(f.name)


class CodeTest(unittest.TestCase):
    def test_college_list(self):
        self.assertEqual(sports.college_code('ncaab', 'chattanooga-mocs', 'UTC'), 'CHAT')
        self.assertEqual(sports.college_code('nba', 'utah', 'UTAH'), 'UTA')
        sports.college_code('ncaab', 'not-a-team', 'ZZZ')
        self.assertIn(('ncaab', 'not-a-team', 'ZZZ'), sports.COLLEGE_FALLBACKS)


class HeadingTest(unittest.TestCase):
    def test_h1s(self):
        self.assertEqual(sports.h1('nhl', 'hub'), 'NHL First Period Betting')
        self.assertEqual(sports.h1('ncaab', 'trends'), 'College Basketball First Half Betting Trends')
        self.assertEqual(sports.h1('mlb', 'odds'), 'MLB First Inning & First Five Lines & Odds')
        self.assertEqual(sports.h1('nba', 'edges'), 'NBA First Quarter & First Half Edges: Closers & Faders')

    def test_titles(self):
        self.assertEqual(sports.sport_title('nhl', 'odds'), 'NHL First Period Lines & Odds Today | Run To Your Bets')
        self.assertEqual(sports.sport_title('nhl', 'teams'), 'NHL First Period Team Records | Run To Your Bets')
        # past 65 characters "Today" goes first
        long = sports.sport_title('ncaaf', 'trends')
        self.assertNotIn('This Week', long)
        self.assertEqual(front.INDEX['odds']['title'], 'First Period, Quarter, Half & Inning Odds Today | Run To Your Bets')

    def test_hottest_trends_need_55(self):
        self.assertEqual(front.TREND_MIN_RATE, 0.55)


class IndexDayTest(unittest.TestCase):
    def test_rolls_over_at_6am_et(self):
        # 5:59 AM ET on Nov 18 is still Nov 17's page; 6:00 AM is Nov 18's
        self.assertEqual(front.index_day(datetime(2026, 11, 18, 10, 59, tzinfo=timezone.utc)), '2026-11-17')
        self.assertEqual(front.index_day(datetime(2026, 11, 18, 11, 0, tzinfo=timezone.utc)), '2026-11-18')

    def test_week_label(self):
        self.assertEqual(front.week_label([('2026-11-19', {'wk': '2-12'})]), 'Week 12')
        self.assertEqual(front.week_label([]), '')


class GuidesTest(unittest.TestCase):
    def test_anchors(self):
        self.assertEqual(guides.anchor('3-Way Moneyline'), '3-way-moneyline')
        self.assertEqual(guides.anchor('BTTS'), 'btts')
        html = guides.glossary_html('## Push\n\nThe line lands exactly.\n\n## BTTS\n\nBoth teams score.', '../')
        self.assertIn('<h2 class="gd-sh" id="push">Push</h2>', html)
        self.assertIn('<h2 class="gd-sh" id="btts">BTTS</h2>', html)

    def test_sport_titles(self):
        self.assertEqual(guides.sport_title(sports.BY_KEY['nhl']), 'NHL First Period Betting Guide')
        self.assertEqual(guides.sport_title(sports.BY_KEY['nba']), 'NBA First Quarter & First Half Betting Guide')

    def test_missing_file_is_noindexed(self):
        body, _, noindex, _ = guides.article('Units', None, 'betting-guides/units/', '../', 'units')
        self.assertTrue(noindex)
        self.assertIn(guides.COMING, body)


class PreviewTitleTest(unittest.TestCase):
    def test_titles(self):
        import preview
        # always the short form; the headline is the H1 (QA fixes, Nov 19)
        self.assertEqual(preview.title('all', 'Suns at Kings', '2026-11-19'), 'First Period, Quarter & Half Betting Preview · Nov 19 | Run To Your Bets')
        self.assertEqual(preview.title('nba', 'A very long headline that used to land in the tab', '2026-11-19'),
                         'NBA First Quarter & First Half Betting Preview · Nov 19 | Run To Your Bets')
        self.assertEqual(preview.title('nhl', 'X', '2026-11-19'), 'NHL First Period Betting Preview · Nov 19 | Run To Your Bets')
        self.assertEqual(preview.title('ncaab', 'X', '2026-11-19'), 'College Basketball First Half Betting Preview · Nov 19 | Run To Your Bets')
        self.assertEqual(preview.title('nfl', 'X', '2026-11-19', 11), 'NFL Week 11 First Quarter & First Half Betting Preview | Run To Your Bets')
        self.assertEqual(preview.title('mlb', 'X'), 'MLB First Inning & First Five Betting Preview | Run To Your Bets')

    def test_paths(self):
        import preview
        self.assertEqual(preview.page_dir('all', '2026-11-18'), 'preview/2026-11-18/')
        self.assertEqual(preview.page_dir('ncaab'), 'college-basketball/preview/')
        self.assertEqual(sports.preview_path(sports.BY_KEY['nba']), '/nba/preview/')

    def test_old_switch_name_still_reads(self):
        import tempfile
        with tempfile.NamedTemporaryFile('w', suffix='.json', delete=False) as f:
            f.write('{"switches": {"ON_TAP_LIVE": false}}')
        sw = sports.load_settings(f.name)['switches']
        os.remove(f.name)
        self.assertFalse(sw['PREVIEW_LIVE'])
        self.assertNotIn('ON_TAP_LIVE', sw)

if __name__ == '__main__':
    unittest.main()
