"""
Team pages (scripts/team_render.js, Chris's rebuild, Nov 28): one renderer
for every sport, on the matchup pages' components. Run in Node on small
made-up seasons.
"""
import json
import os
import shutil
import subprocess
import unittest

ROOT = os.path.join(os.path.dirname(__file__), '..')


def run(js):
    src = f'var T = require({json.dumps(os.path.abspath(os.path.join(ROOT, "scripts", "team_render.js")))});\n{js}'
    out = subprocess.run(['node', '-e', src], capture_output=True, text=True)
    if out.returncode:
        raise AssertionError(out.stderr)
    return json.loads(out.stdout)


def fin(gid, d, away, home, res, fr=None, odds=None):
    return {'id': gid, 'away': away, 'home': home, 'state': 'final', 'start': d + 'T23:00:00Z', 'as': 100, 'hs': 90, 'res': res, 'fr': fr or {}, 'odds': odds or {}}


TEAMS = {'bos': {'name': 'Boston Celtics', 'short': 'Celtics', 'code': 'BOS'}, 'sac': {'name': 'Sacramento Kings', 'short': 'Kings', 'code': 'SAC'}}


def ctx(games, sport='nba', full_run=True):
    D = {'teams': TEAMS, 'games': games, 'segments': [{'key': '1q', 'label': '1st Quarter', 'tag': '1Q'}, {'key': '1h', 'label': '1st Half', 'tag': '1H'}]}
    if full_run:
        D['fullRun'] = [{'key': 'game'}, {'key': '2h'}]
    return {'sport': sport, 'slug': sport, 'label': sport.upper(), 'root': '../../../', 'today': '2026-11-28', 'now': 0,
            'D': D, 'prev': {}, 'previewDays': [], 'odds': {}, 'sources': {}}


@unittest.skipUnless(shutil.which('node'), 'node is not installed')
class TeamPageTest(unittest.TestCase):
    def page(self, c, slug='bos'):
        return run(f'console.log(JSON.stringify(T.page({json.dumps(c)}, {json.dumps(slug)})))')

    def games(self, n):
        out = {}
        for i in range(n):
            d = f'2026-11-{10 + i:02d}'
            out[d] = [fin(i, d, 'bos', 'sac', {'1q': {'sc': [30, 20], 'su': 'W', 'ats': 'W', 'tot': 'O', 'u': {'ats': [0.91, -1]}}},
                          fr={'game': {'sc': [100, 90], 'su': 'W'}, '2h': {'sc': [50, 45], 'su': 'W'}},
                          odds={'1q': {'ats': {'away': {'line': -1.5, 'price': -110}, 'home': {'line': 1.5, 'price': -110}}, 'total': {'line': 50.5}}})]
        return out

    def test_order_and_2nd_half_after_game(self):
        html = self.page(ctx(self.games(6)))
        self.assertLess(html.index('id="tp-games"'), html.index('id="mx-markets"'))
        self.assertLess(html.index('id="mx-markets"'), html.index('id="tp-streaks"'))
        self.assertLess(html.index('id="tp-streaks"'), html.index('id="mx-log"'))
        self.assertLess(html.index('>Game<'), html.index('>2nd Half<'))   # 2H always after Game
        self.assertNotIn('Loading', html)

    def test_under_5_games_the_record_only_dimmed(self):
        html = self.page(ctx(self.games(3)))
        self.assertIn('tp2-thin', html)

    def test_every_team_mention_links_with_its_logo(self):
        html = self.page(ctx(self.games(6)))
        self.assertIn('<a class="gm-team" href="../../../nba/teams/sac/"><span class="mx-tm">', html)
        self.assertIn('href="../../../nba/matchups/celtics-vs-kings/"', html)   # a log row links to its matchup

    def test_numeric_dates(self):
        self.assertIn('11/15/26', self.page(ctx(self.games(6))))


@unittest.skipUnless(shutil.which('node'), 'node is not installed')
class GameLogAndRecordsTest(TeamPageTest):
    """Chris, Nov 30: the whole season in the Game Log (5, then 10 more at a
    time), the closing price in each cell, no Final column; records as
    "55% (6-5)", the record after the % or units; color from 5 games
    (3 for weekly sports)."""

    def test_season_log_five_then_ten_at_a_time(self):
        html = self.page(ctx(self.games(18)))
        log = html[html.index('id="mx-log"'):]
        log = log[:log.index('</section>')]
        pane = log[:log.index('</table>')]
        self.assertEqual(pane.count('<tr'), 1 + 18)   # header + every game
        self.assertEqual(pane.count(' hidden>'), 13)
        self.assertIn('data-mx-step="10">More</button>', log)
        self.assertNotIn('>Final<', log)
        self.assertIn('<span class="mx-px nw">-110</span>', log)   # the spread's price

    def test_record_after_the_percent_in_parentheses(self):
        html = self.page(ctx(self.games(6)))
        self.assertIn('<span class="mx-rec nw">(6-0)</span>', html)
        self.assertNotIn('>T ', html)

    def test_weekly_sports_color_from_3_games(self):
        html = self.page(ctx(self.games(3), sport='nfl'))
        self.assertIn('<span class="mx-rec nw">(3-0)</span>', html)
        html = self.page(ctx(self.games(3)))
        self.assertNotIn('<span class="mx-rec nw">(3-0)</span>', html)   # daily: the record only, dimmed


@unittest.skipUnless(shutil.which('node'), 'node is not installed')
class TeamTrendsPlacementTest(TeamPageTest):
    """Chris, Nov 30: Team Trends next to Streaks; Lines & Results last."""

    def test_team_trends_next_to_streaks_lines_last(self):
        c = ctx(self.games(6))
        c['trends'] = {'markets': [['1q', 'ats'], ['1q', 'total']]}
        html = self.page(c)
        streaks = html[html.index('id="tp-streaks"'):]
        streaks = streaks[:streaks.index('</section>')]
        self.assertIn('<h3 class="mx-h3">Team Trends</h3>', streaks)
        self.assertNotIn('Lines &amp; Results', streaks)
        self.assertGreater(html.index('id="mx-lines"'), html.index('id="mx-sit"') if 'id="mx-sit"' in html else 0)
        self.assertEqual(html.rindex('</section>'), html.index('id="mx-lines"') + html[html.index('id="mx-lines"'):].index('</section>'))


@unittest.skipUnless(shutil.which('node'), 'node is not installed')
class GameLogScoreMlTest(TeamPageTest):
    """Chris, Nov 30: Score and ML columns (phones: the price under the score)."""

    def test_score_then_ml(self):
        games = self.games(6)
        for d in games:
            games[d][0]['odds']['1q']['ml'] = {'away': -150, 'home': 130}
        html = self.page(ctx(games))
        log = html[html.index('id="mx-log"'):]
        self.assertIn('<th scope="col">Score</th><th scope="col" class="mx-mlc">ML</th>', log)
        self.assertIn('<td class="mx-lc mx-mlc res-win"><span class="nw">-150</span></td>', log)   # BOS won the 1Q at -150
        self.assertIn('<span class="mx-px mx-px-m nw">-150</span>', log)


@unittest.skipUnless(shutil.which('node'), 'node is not installed')
class UpcomingTest(unittest.TestCase):
    """Game Log's Upcoming (Chris, Dec 7): games still to play, the rematch, "-" cells with no line."""

    def test_upcoming_toggle_rematch_and_lines_soon(self):
        res = {'1q': {'sc': [30, 20], 'su': 'W'}}
        games = {'2026-11-20': [fin('1', '2026-11-20', 'bos', 'sac', res)],
                 '2026-12-01': [{'id': '2', 'away': 'sac', 'home': 'bos', 'state': 'pre', 'start': '2026-12-02T00:30:00Z'}]}
        html = run(f'process.stdout.write(JSON.stringify(T.page({json.dumps(ctx(games))}, "bos")));')
        self.assertIn('data-v="upcoming"', html)
        self.assertIn('Upcoming (1)', html)
        self.assertIn('2nd meeting', html)          # the earlier meeting this season
        self.assertNotIn('Lines soon', html)        # no odds file for the day: "-" cells
        self.assertIn('data-mx-pane="tlv:results"', html)

    def test_no_upcoming_no_toggle(self):
        res = {'1q': {'sc': [30, 20], 'su': 'W'}}
        html = run(f'process.stdout.write(JSON.stringify(T.page({json.dumps(ctx({"2026-11-20": [fin("1", "2026-11-20", "bos", "sac", res)]}))}, "bos")));')
        self.assertNotIn('data-v="upcoming"', html)


class SeasonPillsTest(unittest.TestCase):
    """The season pills sit under each section's header (Chris, Dec 7), not one bar on top."""

    def test_each_section_gets_its_own_row(self):
        import sys
        sys.path.insert(0, os.path.join(ROOT, 'scripts'))
        import build_site
        html = ('<section class="mx-sec" id="mx-markets" data-mx-sec="Markets"><div class="mx-head"><h2 class="mx-title">Season Markets</h2></div><p>m</p></section>'
                '<section class="mx-sec" id="tp-streaks"><p>s</p></section>'
                '<section class="mx-sec" id="mx-log" data-mx-sec="Game Log"><div class="mx-head"><h2 class="mx-title">Game Log</h2></div><p>l</p></section>')
        out = build_site.season_sections(html, '2026-27', [('last', '2025-26', 'season-2026.html')])
        self.assertEqual(out.count('data-tps="'), 2)                       # Streaks has no past season
        self.assertIn('</h2></div><div class="seg-toggle mx-pills tp-seasons"', out)
        self.assertIn('data-tps-file="season-2026.html"', out)
        self.assertEqual(out.count('<div data-tps-body="past" hidden></div></section>'), 2)
