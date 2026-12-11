"""
Matchup pages (scripts/matchup_render.js, Chris's rebuild, Nov 28): one
renderer for every sport. These run it in Node on small made-up seasons.
"""
import json
import os
import shutil
import subprocess
import unittest

ROOT = os.path.join(os.path.dirname(__file__), '..')
RENDER = os.path.join(ROOT, 'scripts', 'matchup_render.js')


def run(js):
    """The renderer's API as R, then js; returns its stdout as JSON."""
    src = f'var R = require({json.dumps(os.path.abspath(RENDER))});\n{js}'
    out = subprocess.run(['node', '-e', src], capture_output=True, text=True)
    if out.returncode:
        raise AssertionError(out.stderr)
    return json.loads(out.stdout)


def g(gid, away, home, state, start, **kw):
    return dict({'id': gid, 'away': away, 'home': home, 'state': state, 'start': start}, **kw)


TEAMS = {'bos': {'name': 'Boston Celtics', 'short': 'Celtics', 'code': 'BOS'}, 'sac': {'name': 'Sacramento Kings', 'short': 'Kings', 'code': 'SAC'}}


def ctx(games, prev=None, today='2026-11-28', sport='nba'):
    return {'sport': sport, 'slug': sport, 'label': sport.upper(), 'root': '../../../', 'today': today, 'now': 0,
            'D': {'teams': TEAMS, 'games': games}, 'prev': prev or {}, 'previewDays': [], 'odds': {}, 'sources': {}}


@unittest.skipUnless(shutil.which('node'), 'node is not installed')
class GameStateTest(unittest.TestCase):
    def state(self, c):
        return run(f'var s = R.gameState({json.dumps(c)}, "bos", "sac"); '
                   'console.log(JSON.stringify([s.state, s.game && s.game.g.id, s.next && s.next.g.id]));')

    def test_upcoming(self):
        c = ctx({'2026-12-04': [g(3, 'bos', 'sac', 'pre', '2026-12-05T00:00:00Z')]})
        self.assertEqual(self.state(c), ['upcoming', 3, 3])

    def test_live_then_the_next_meeting(self):
        c = ctx({'2026-11-28': [g(1, 'sac', 'bos', 'in', '2026-11-29T00:00:00Z')], '2026-12-04': [g(3, 'bos', 'sac', 'pre', '2026-12-05T00:00:00Z')]})
        self.assertEqual(self.state(c), ['live', 1, 3])

    def test_a_final_is_held_a_day_then_the_next_meeting(self):
        games = {'2026-11-27': [g(1, 'sac', 'bos', 'final', '2026-11-28T00:00:00Z')], '2026-12-04': [g(3, 'bos', 'sac', 'pre', '2026-12-05T00:00:00Z')]}
        self.assertEqual(self.state(ctx(games, today='2026-11-28')), ['final', 1, 3])
        self.assertEqual(self.state(ctx(games, today='2026-11-29')), ['upcoming', 3, 3])

    def test_series_done_and_never_met(self):
        games = {'2026-11-01': [g(1, 'sac', 'bos', 'final', '2026-11-02T00:00:00Z')]}
        self.assertEqual(self.state(ctx(games)), ['series_done', 1, None])
        self.assertEqual(self.state(ctx({})), ['never_met', None, None])
        # last season's meeting only, nothing scheduled: the series is done
        self.assertEqual(self.state(ctx({}, prev={'2026-01-01': [g(9, 'bos', 'sac', 'final', '2026-01-02T00:00:00Z')]})), ['series_done', 9, None])

    def test_postponed_games_dont_count(self):
        c = ctx({'2026-12-04': [g(3, 'bos', 'sac', 'postponed', '2026-12-05T00:00:00Z')]})
        self.assertEqual(self.state(c), ['never_met', None, None])

    def test_a_finished_segment_is_final_while_the_game_is_live(self):
        live = g(1, 'sac', 'bos', 'in', '2026-11-29T00:00:00Z', res={'1q': {'sc': [30, 25], 'su': 'W'}})
        self.assertEqual(run(f'console.log(JSON.stringify([R.segDone({json.dumps(live)}, "1q"), R.segDone({json.dumps(live)}, "1h")]))'), [True, False])


@unittest.skipUnless(shutil.which('node'), 'node is not installed')
class RulesTest(unittest.TestCase):
    def test_config_segments_and_market_names(self):
        got = run('console.log(JSON.stringify([R.SPORTS.ncaab.segs, R.SPORTS.mlb.segs, R.markets("nhl", "1p"), R.markets("nhl", "game"),'
                  ' R.mktName("nhl", "1p", "total"), R.mktName("nhl", "game", "ats"), R.mktName("mlb", "f5", "ml"), R.mktShort("nba", "1q", "ats")]))')
        self.assertEqual(got, [['1h', 'game', '2h'], ['1i', 'f5', 'game'], ['ml', 'total', 'btts', 'ml3'], ['ml', 'ats', 'total'],
                               'Total 1.5', 'Puck Line', 'F5 Moneyline', 'Spread'])

    def test_2nd_half_after_game_spread_sports_only(self):
        got = run('console.log(JSON.stringify([R.SPORTS.nba.segs, R.SPORTS.ncaab.segs, R.SPORTS.nhl.segs, R.SPORTS.mlb.segs]))')
        self.assertEqual(got, [['1q', '1h', 'game', '2h'], ['1h', 'game', '2h'], ['1p', 'game'], ['1i', 'f5', 'game']])

    def test_numeric_dates_and_tags(self):
        got = run('console.log(JSON.stringify([R.mdy("2026-11-29"), R.tag("O", "O"), R.tag("W", "W")]))')
        self.assertEqual(got[0], '11/29/26')
        self.assertIn('mx-t-warm', got[1])
        self.assertIn('mx-t-w', got[2])

    def test_one_segment_hides_the_pills(self):
        self.assertEqual(run('console.log(JSON.stringify(R.pills("x", [["1h", "1st Half"]], "1h")))'), '')

    def test_nothing_says_loading(self):
        page = run(f'console.log(JSON.stringify(R.page({json.dumps(ctx({"2026-12-04": [g(3, "bos", "sac", "pre", "2026-12-05T00:00:00Z")]}))}, "bos", "sac")))')
        self.assertNotIn('Loading', page['html'])
        self.assertEqual(page['state'], 'upcoming')
        self.assertTrue(page['full'])


if __name__ == '__main__':
    unittest.main()


def odds_file(away, home):
    return {'games': [{'away': away, 'home': home, 'state': 'pre',
                       'best': {'1q': {'ats': {'away': {'line': 3.5, 'price': -109}, 'home': {'line': -3.5, 'price': -106}}, 'ml': {'away': 275, 'home': -320}}},
                       'open': {'1q': {'ml': {'away': 260, 'home': -300}}},
                       'books': {'1q': {'ml': {'rebet': {'away': {'price': 275}, 'home': {'price': -330}}, 'fliff': {'away': {'price': 260}, 'home': {'price': -320}}},
                                        'ats': {'fliff': {'away': {'line': 3.5, 'price': -109}, 'home': {'line': -3.5, 'price': -106}}}}}}]}


@unittest.skipUnless(shutil.which('node'), 'node is not installed')
class OddsCardTest(unittest.TestCase):
    def body(self, c):
        return run(f'console.log(JSON.stringify(R.page({json.dumps(c)}, "bos", "sac").html))')

    def test_odds_mode_matchups_card_cells(self):
        # Chris, Dec 11: the Matchups page's card cells (best line and price), no sportsbook logos; no cells that open every book
        c = ctx({'2026-11-29': [g(3, 'sac', 'bos', 'pre', '2026-11-29T18:00:00Z')]})
        c['odds'] = {'2026-11-29': odds_file('sac', 'bos')}
        html = self.body(c)
        self.assertIn('<h2 class="mx-title">Odds</h2>', html)
        self.assertIn('<span class="ob-ln">+275</span>', html)
        self.assertNotIn('mx-big', html)
        self.assertNotIn('alt="ReBet"', html)
        self.assertNotIn('Best price across', html)
        self.assertNotIn('data-mx-open', html)
        self.assertNotIn('every book', html)
        self.assertNotIn('2nd Half', html)

    def test_total_cells_show_the_best_price(self):
        # the best O/U line and price in each cell (Chris, Dec 11: no sportsbook logos). A book's total row is
        # {line, over: {price, link}}, the best row {line, over: -105}
        c = ctx({'2026-11-29': [g(3, 'sac', 'bos', 'pre', '2026-11-29T18:00:00Z')]})
        f = odds_file('sac', 'bos')
        f['games'][0]['best']['1q']['total'] = {'line': 55.5, 'over': -105, 'under': -104}
        f['games'][0]['books']['1q']['total'] = {
            'fliff': {'line': 55.5, 'over': {'price': -110}, 'under': {'price': -104}},
            'rebet': {'line': 55.5, 'over': {'price': -105, 'link': 'x'}, 'under': {'price': -115}}}
        c['odds'] = {'2026-11-29': f}
        html = self.body(c)
        self.assertIn('<span class="ob-ln">O 55.5</span><span class="ob-pr">-105</span>', html)
        self.assertIn('<span class="ob-ln">U 55.5</span><span class="ob-pr">-104</span>', html)
        self.assertNotIn('alt="ReBet"', html)

    def test_last_meeting_mode_before_lines(self):
        last = g(1, 'bos', 'sac', 'final', '2026-11-02T00:00:00Z', **{'as': 110, 'hs': 99},
                 res={'1q': {'sc': [30, 25], 'su': 'W', 'ats': 'W'}}, odds={'1q': {'ats': {'away': {'line': -2.5, 'price': -110}, 'home': {'line': 2.5, 'price': -110}}}})
        c = ctx({'2026-11-01': [last], '2026-11-29': [g(3, 'sac', 'bos', 'pre', '2026-11-29T18:00:00Z')]})
        html = self.body(c)
        self.assertIn('Last meeting · 11/1/26', html)
        self.assertIn('Lines for 11/29/26 aren&rsquo;t posted yet.', html)

    def test_final_closing_lines_and_the_next_meeting(self):
        fin = g(1, 'bos', 'sac', 'final', '2026-11-28T00:00:00Z', **{'as': 110, 'hs': 99},
                res={'1q': {'sc': [30, 25], 'su': 'W', 'ats': 'W'}}, odds={'1q': {'ats': {'away': {'line': -2.5, 'price': -110}, 'home': {'line': 2.5, 'price': -110}}}})
        c = ctx({'2026-11-27': [fin], '2026-12-20': [g(3, 'sac', 'bos', 'pre', '2026-12-21T00:00:00Z')]})
        html = self.body(c)
        self.assertIn('FINAL · 11/27/26', html)
        self.assertIn('Closing lines &amp; result', html)
        self.assertIn('1Q · FINAL', html)
        self.assertIn('Next meeting 12/20/26', html)

    def test_never_met_says_lines_not_posted(self):
        self.assertIn('Lines not posted yet.', self.body(ctx({})))


def fin(gid, d, away, home, res):
    return g(gid, away, home, 'final', d + 'T23:00:00Z', res=res)


@unittest.skipUnless(shutil.which('node'), 'node is not installed')
class StreaksTrendsTest(unittest.TestCase):
    def page(self, c):
        return run(f'console.log(JSON.stringify(R.page({json.dumps(c)}, "bos", "sac").html))')

    def test_nhl_streaks_say_puck_line_pl_on_phones(self):
        # Chris, Nov 30: never ATS in the NHL; "Game Puck Line W", PL on phones
        c = ctx({'2026-11-29': [g(3, 'sac', 'bos', 'pre', '2026-11-29T23:00:00Z')]})
        c['sport'] = 'nhl'
        c['streaks'] = {'min_run': 3, 'running': [{'t': 'sac', 'k': 'game', 'm': 'ats', 'kd': 'W', 'n': 5, 'v': 'all'}]}
        html = run('var R2 = require(' + json.dumps(os.path.abspath(os.path.join(ROOT, 'scripts', 'matchup_render.js'))) + ');'
                   'console.log(JSON.stringify(R2.internals.lineAbbr(R2.internals.stkWhat({sport: "nhl"}, {k: "game", m: "ats", kd: "W"}))))')
        self.assertEqual(html, 'Game <span class="nm-full">Puck Line Win</span><span class="nm-abbr">PL W</span>')   # Win on desktop, W on phones
        mlb = run('var R2 = require(' + json.dumps(os.path.abspath(os.path.join(ROOT, 'scripts', 'matchup_render.js'))) + ');'
                  'console.log(JSON.stringify(R2.internals.stkWhat({sport: "mlb"}, {k: "f5", m: "ats", kd: "L"})))')
        self.assertIn('Run Line Loss', mlb)

    def test_streaks_from_the_platform_3_plus_no_2nd_half(self):
        c = ctx({'2026-11-29': [g(3, 'sac', 'bos', 'pre', '2026-11-29T23:00:00Z')]})
        c['streaks'] = {'min_run': 3, 'running': [
            {'t': 'sac', 'k': '1h', 'm': 'su', 'kd': 'L', 'n': 10, 'v': 'all'},
            {'t': 'sac', 'k': '2h', 'm': 'su', 'kd': 'L', 'n': 12, 'v': 'all'},      # no 2nd half
            {'t': 'sac', 'k': '1q', 'm': 'tot', 'kd': 'O', 'n': 4, 'v': 'home'},     # home-only: not here
            {'t': 'bos', 'k': '1q', 'm': 'ats', 'kd': 'W', 'n': 2, 'v': 'all'}]}     # under 3
        html = self.page(c)
        self.assertIn('1H Loss · 10 straight', html)   # Team | Market | Result (Chris, Nov 30)
        self.assertNotIn('12 straight', html)
        self.assertIn('SAC</span> · 1', html)
        self.assertIn('BOS</span> · 0', html)
        self.assertIn('<a class="gm-team" href="../../../nba/teams/sac/"><span class="mx-tm">', html)   # the streak row's team: logo, linked
        self.assertIn('No active streaks of 3 or more.', html)
        self.assertIn('All NBA streaks', html)

    def test_no_streaks_says_so(self):
        c = ctx({'2026-11-29': [g(3, 'sac', 'bos', 'pre', '2026-11-29T23:00:00Z')]})
        c['streaks'] = {'min_run': 3, 'running': []}
        html = self.page(c)
        self.assertIn('id="mx-streaks"', html)
        self.assertIn('No active streaks of 3 or more.', html)
        self.assertNotIn('data-mx-pills="stk"', html)

    def test_streaks_open_on_the_team_with_one(self):
        c = ctx({'2026-11-29': [g(3, 'sac', 'bos', 'pre', '2026-11-29T23:00:00Z')]})
        c['streaks'] = {'min_run': 3, 'running': [{'t': 'bos', 'k': '1q', 'm': 'ats', 'kd': 'W', 'n': 4, 'v': 'all'}]}
        html = self.page(c)
        self.assertIn('data-v="bos" aria-pressed="true"', html)
        self.assertIn('data-v="sac" aria-pressed="false"', html)

    def test_heavyweights_both_cover_the_1q(self):
        games = {'2026-11-29': [g(99, 'sac', 'bos', 'pre', '2026-11-29T23:00:00Z')]}
        for i in range(6):   # both teams cover the 1Q in all 6 of their games (against others)
            d = f'2026-11-{10 + i:02d}'
            games[d] = [fin(i * 2, d, 'bos', 'x', {'1q': {'sc': [30, 20], 'su': 'W', 'ats': 'W'}}),
                        fin(i * 2 + 1, d, 'sac', 'y', {'1q': {'sc': [30, 20], 'su': 'W', 'ats': 'W'}})]
        c = ctx(games)
        c['trends'] = {'segments': {'1q': '1st quarter'}, 'slates': {}, 'tips': {'matchup_labels': {
            'heavyweights': {'label': 'Heavyweights', 'tooltip': 'Both teams have won the {segment} or covered it in 60%+ of their games (5+ played).'}}}}
        html = self.page(c)
        # one button per trend type (no market label); a card per market under it
        self.assertIn('<p class="mx-ttype">Heavyweights</p>', html)   # the only type: no pill row, its name heads the cards
        self.assertNotIn('Heavyweights · 1Q Spread', html)
        self.assertIn('<h4 class="mx-tn">1Q Spread</h4>', html)
        self.assertIn('Both teams have won the 1st quarter', html)
        self.assertIn('100% <span class="mx-rec nw">(6-0)</span>', html)
        self.assertIn('All NBA trends', html)


@unittest.skipUnless(shutil.which('node'), 'node is not installed')
class MatchupLeagueTrendsTest(unittest.TestCase):
    """Chris, Nov 30: the Trends index's League Trends on matchup pages, every
    sport: All | Segment (Segment · Market · Home / Away), Sort Units | %, the
    index's cards. BTTS is its own market, never under Over."""

    def html(self):
        game = g(77, 'cbj', 'pit', 'pre', '2026-11-30T00:00:00Z',
                 odds={'1p': {'btts': {'yes': 160, 'no': -210}, 'total': {'line': 1.5}}},
                 fo={'game': {'ats': {'away': {'line': 1.5, 'price': -180}, 'home': {'line': -1.5, 'price': 150}}, 'ml': {'away': 130, 'home': -150}}})
        c = ctx({'2026-11-29': [game]}, today='2026-11-29', sport='nhl')
        c['D']['teams'] = {'cbj': {'name': 'Columbus Blue Jackets', 'short': 'Blue Jackets', 'code': 'CBJ'},
                           'pit': {'name': 'Pittsburgh Penguins', 'short': 'Penguins', 'code': 'PIT'}}
        cards = [
            {'id': 'btts1', 'seg': '1p', 'mk': 'btts', 'tag': '1P BTTS', 'title': 'BTTS Yes: team off a shutout', 'meaning': 'At least one team was shut out last game.',
             'w': 15, 'l': 17, 'rate': 0.47, 'base': 0.5, 'units': 7.2, 'games': [{'id': 77, 'bet': 'yes', 'label': 'BTTS Yes'}]},
            {'id': 'pl1', 'seg': 'game', 'mk': 'ats', 'tag': 'Game Spread', 'title': 'Back road underdogs', 'meaning': 'A road team getting goals.',
             'w': 178, 'l': 92, 'rate': 0.66, 'base': 0.6, 'units': 10.04, 'games': [{'id': 77, 'side': 'away'}]},
            {'id': 'ml1', 'seg': 'game', 'mk': 'ml', 'tag': 'Game ML', 'title': 'Back home favorites', 'meaning': 'A home favorite.',
             'w': 60, 'l': 40, 'rate': 0.6, 'base': 0.55, 'units': 2.0, 'games': [{'id': 77, 'side': 'home'}]}]
        c['trends'] = {'segments': {'1p': '1st period'}, 'slates': {'2026-11-29': {'cards': cards}}, 'tips': {'matchup_labels': {}}}
        out = run(f'console.log(JSON.stringify(R.page({json.dumps(c)}, "cbj", "pit").html))')
        sec = out[out.index('id="mx-trends"'):]
        return sec[:sec.index('</section>')]

    def test_index_controls_and_no_over_pill(self):
        h = self.html()
        self.assertIn('data-ltf="mode"', h)
        self.assertIn('data-ltf="sort"', h)
        self.assertIn('>Units</button>', h)
        self.assertIn('>%</button>', h)
        self.assertNotIn('>Over</button>', h)
        self.assertIn('data-mk="btts"', h)   # its own market
        self.assertIn('>BTTS</button>', h)

    def test_index_cards(self):
        h = self.html()
        self.assertIn('<span class="lt-tag">Game Puck Line</span>', h)
        self.assertIn('class="info-tip"', h)
        self.assertIn('League Average: 50%', h)   # stacked under Trend: (Chris, Dec 1)   # in the i, not under the record
        self.assertNotIn('ht-avg', h)
        self.assertIn('<span class="tr-num nw">+1.5</span>', h)    # CBJ +1.5 on the puck line
        self.assertIn('<span class="tr-num nw">-150</span>', h)    # PIT's moneyline price
        self.assertLess(h.index('data-u="10.04"'), h.index('data-u="7.2"'))   # Units first


@unittest.skipUnless(shutil.which('node'), 'node is not installed')
class SideBySideH2HLogsTest(unittest.TestCase):
    def setUp(self):
        games = {'2026-11-29': [g(99, 'sac', 'bos', 'pre', '2026-11-29T23:00:00Z')]}
        for i in range(7):
            d = f'2026-11-{10 + i:02d}'
            games[d] = [fin(i * 2, d, 'bos', 'x', {'1q': {'sc': [30, 20], 'su': 'W', 'ats': 'W', 'tot': 'O', 'u': {'ats': [0.91, -1]}}}),
                        fin(i * 2 + 1, d, 'y', 'sac', {'1q': {'sc': [30, 20], 'su': 'W', 'ats': 'W', 'tot': 'U', 'u': {'ats': [0.91, -1]}}})]
            for x in games[d]:
                x['odds'] = {'1q': {'ats': {'away': {'line': -1.5, 'price': -110}, 'home': {'line': 1.5, 'price': -110}}, 'total': {'line': 50.5, 'over': -110, 'under': -110}}}
        games['2026-11-20'] = [fin(50, '2026-11-20', 'sac', 'bos', {'1q': {'sc': [25, 31], 'su': 'L', 'ats': 'L', 'tot': 'O'}})]
        games['2026-11-20'][0].update({'as': 99, 'hs': 110, 'odds': {'1q': {'ats': {'away': {'line': 2.5, 'price': -110}, 'home': {'line': -2.5, 'price': -110}}, 'total': {'line': 50.5}}}})
        self.html = run(f'console.log(JSON.stringify(R.page({json.dumps(ctx(games))}, "bos", "sac").html))')

    def test_side_by_side_records_and_sub_rows(self):
        self.assertIn('id="mx-sbs"', self.html)
        self.assertIn('Spread', self.html)
        self.assertIn('Away ', self.html)   # the visitor's road record under the main row
        self.assertIn('Total · Over %', self.html)

    def test_head_to_head_is_the_shared_log(self):
        # the team page's log from the first team's side (SAC): colored cells, no pills
        h = self.html[self.html.index('id="mx-h2h"'):]
        h = h[:h.index('</section>')]
        self.assertIn('From the Kings side.', h)
        self.assertIn('11/20/26', h)
        self.assertIn('<td class="mx-lc"><span class="nw">25-31</span></td>', h)   # SAC lost the 1Q: transparent
        self.assertIn('<td class="mx-lc"><span class="nw">+2.5</span><span class="mx-px nw">-110</span></td>', h)   # the spread's price in the cell
        self.assertIn('<td class="mx-lc res-over"><span class="nw">50.5</span>', h)
        self.assertNotIn('mx-lf', h)   # no Final column (Chris, Nov 30)
        self.assertNotIn('mx-tag', h)

    def test_game_logs_five_then_the_team_page(self):
        # Chris, Nov 30: the last 5 games, then a link to the team page's full season
        h = self.html[self.html.index('id="mx-logs"'):]
        h = h[:h.index('</section>')]
        self.assertEqual(h.count('Full game log'), 2)
        self.assertNotIn('data-mx-more', h)
        self.assertEqual(h.count('<tr><td class="mx-d">'), 10)   # 5 per team (8 games each)
        self.assertIn('<span class="mx-px nw">o -110</span>', h)   # the Over's price where it hit
        self.assertNotIn('mx-tag', h)

    def test_never_met_head_to_head(self):
        html = run(f'console.log(JSON.stringify(R.page({json.dumps(ctx({"2026-11-29": [g(3, "sac", "bos", "pre", "2026-11-29T23:00:00Z")]}))}, "bos", "sac").html))')
        self.assertIn('First meeting in our tracked history.', html)


@unittest.skipUnless(shutil.which('node'), 'node is not installed')
class ScoringTest(unittest.TestCase):
    def test_strip_sum_total_difference_and_rows(self):
        games = {'2026-11-29': [g(99, 'sac', 'bos', 'pre', '2026-11-29T23:00:00Z')]}
        games['2026-11-10'] = [fin(1, '2026-11-10', 'sac', 'x', {'1q': {'sc': [30, 20]}}), fin(2, '2026-11-10', 'y', 'bos', {'1q': {'sc': [20, 28]}})]
        c = ctx(games)
        c['odds'] = {'2026-11-29': {'games': [{'away': 'sac', 'home': 'bos', 'best': {'1q': {'total': {'line': 55.5, 'over': -110, 'under': -110}}}, 'books': {}}]}}
        html = run(f'console.log(JSON.stringify(R.page({json.dumps(c)}, "bos", "sac").html))')
        # Offense vs. Defense (default): averages, never sums
        # SAC (30 scored away + 20 BOS allows at home) / 2 = 25.0; BOS (28 + 20 SAC allows away) / 2 = 24.0
        self.assertIn('SAC projection<small>(30.0 SAC away scored + 20.0 BOS home allowed) / 2</small></span><b class="">25.0</b>', html)
        self.assertIn('BOS projection<small>', html)
        self.assertIn('Projected total</span><b class="">49.0</b>', html)
        self.assertIn('Posted total</span><b class="">55.5</b>', html)
        self.assertIn('<b class="mx-cool">-6.5</b>', html)
        # Offensive Scoring by Segment: the sum, as before
        self.assertIn('SAC away + BOS home scoring</span><b class="">58.0</b>', html)
        self.assertIn('<b class="mx-warm">+2.5</b>', html)
        self.assertNotIn('mx-bar', html[html.index('id="mx-scoring"'):])
        self.assertIn('Points scored', html)
        self.assertIn('Points allowed', html)
        self.assertIn('Margin', html)


@unittest.skipUnless(shutil.which('node'), 'node is not installed')
class StartersTest(unittest.TestCase):
    def test_goalies_every_starter_tonights_first_no_tag(self):
        games = {'2026-11-29': [g(99, 'sac', 'bos', 'pre', '2026-11-29T23:00:00Z', ag={'id': 2, 'name': 'B. Backup', 'status': 'expected'}, hg={'id': 3, 'name': 'C. Home'})]}
        for i in range(4):
            d = f'2026-11-{10 + i:02d}'
            games[d] = [fin(i, d, 'sac', 'x', {'1p': {'sc': [1, 0], 'su': 'W', 'tot': 'U', 'btts': 'N'}})]
            games[d][0]['ag'] = {'id': 1 if i < 3 else 2, 'name': 'A. Starter' if i < 3 else 'B. Backup'}
            games[d][0]['odds'] = {'1p': {'ml': {'away': -110, 'home': -110}}}
        c = ctx(games, sport='nhl')
        html = run(f'console.log(JSON.stringify(R.page({json.dumps(c)}, "bos", "sac").html))')
        self.assertIn('<h2 class="mx-title">Goalies</h2>', html)
        self.assertLess(html.index('B. Backup'), html.index('A. Starter'))   # tonight's expected goalie first
        self.assertIn('3 starts', html)
        self.assertNotIn('Expected starter', html)

    def test_mlb_pitchers_hand_no_status_no_records(self):
        game = g(99, 'sac', 'bos', 'pre', '2026-11-29T23:00:00Z', asp={'id': 1, 'name': 'Lefty Arm', 'throws': 'L', 'probable': True})
        html = run(f'console.log(JSON.stringify(R.page({json.dumps(ctx({"2026-11-29": [game]}, sport="mlb"))}, "bos", "sac").html))')
        self.assertIn('Starting Pitchers', html)
        self.assertIn('>LHP<', html)
        self.assertNotIn('Probable starter', html)   # no tag, as with the goalies
        self.assertIn('>TBD<', html)   # the home team has none yet


@unittest.skipUnless(shutil.which('node'), 'node is not installed')
class AboutSeoTest(unittest.TestCase):
    def test_about_setup_history_next_and_event_data(self):
        teams = {'bos': {'name': 'Boston Celtics', 'short': 'Celtics', 'code': 'BOS', 'conference': 'Eastern Conference', 'division': 'Atlantic'},
                 'sac': {'name': 'Sacramento Kings', 'short': 'Kings', 'code': 'SAC', 'conference': 'Western Conference', 'division': 'Pacific'}}
        games = {'2026-11-01': [g(1, 'bos', 'sac', 'final', '2026-11-02T00:00:00Z', **{'as': 110, 'hs': 99})],
                 '2026-11-29': [g(2, 'sac', 'bos', 'pre', '2026-11-30T00:30:00Z', ven='TD Garden, Boston, MA')],
                 '2027-01-10': [g(3, 'bos', 'sac', 'pre', '2027-01-11T03:00:00Z')]}
        c = ctx(games)
        c['D']['teams'] = teams
        html = run(f'console.log(JSON.stringify(R.page({json.dumps(c)}, "bos", "sac").html))')
        self.assertIn('The Kings visit the Celtics at TD Garden, Boston, MA on 11/29/26 in a Western vs Eastern Conference game.', html)
        self.assertIn('They last met on 11/1/26, a 110-99 Celtics win.', html)
        self.assertIn('They meet again on 1/10/27.', html)
        self.assertIn('"@type":"SportsEvent"', html)
        self.assertIn('"startDate":"2026-11-30T00:30:00Z"', html)

    def test_never_met_and_no_event_when_the_series_is_done(self):
        c = ctx({'2026-11-01': [g(1, 'bos', 'sac', 'final', '2026-11-02T00:00:00Z', **{'as': 110, 'hs': 99})]})
        html = run(f'console.log(JSON.stringify(R.page({json.dumps(c)}, "bos", "sac").html))')
        self.assertNotIn('SportsEvent', html)
        self.assertNotIn('undefined', html)


@unittest.skipUnless(shutil.which('node'), 'node is not installed')
class MatchupTeamTrendsTest(unittest.TestCase):
    """Chris, Nov 30: Team Trends under Matchup Trends on matchup pages; with
    neither, the section says so."""

    def test_no_trends_says_so(self):
        c = ctx({'2026-11-29': [g(3, 'sac', 'bos', 'pre', '2026-11-29T23:00:00Z')]})
        c['trends'] = {'segments': {'1q': '1st quarter'}, 'slates': {}, 'markets': [['1q', 'ats'], ['1q', 'total']], 'tips': {'matchup_labels': {}}}
        html = run(f'console.log(JSON.stringify(R.page({json.dumps(c)}, "bos", "sac").html))')
        self.assertIn('No trends are available for this matchup.', html)

    def test_team_trends_under_matchup_trends(self):
        games = {'2026-11-29': [g(99, 'sac', 'bos', 'pre', '2026-11-29T23:00:00Z')]}
        for i in range(10):   # SAC covers the 1Q in all 10 of its games
            d = f'2026-11-{10 + i:02d}'
            games[d] = [fin(i, d, 'sac', 'x', {'1q': {'sc': [30, 20], 'su': 'W', 'ats': 'W', 'u': {'ats': [0.91, -1]}}})]
        c = ctx(games)
        c['D']['segments'] = [{'key': '1q', 'tag': '1Q', 'label': '1st Quarter'}]
        c['trends'] = {'segments': {'1q': '1st quarter'}, 'slates': {}, 'markets': [['1q', 'ats'], ['1q', 'total']], 'tips': {'matchup_labels': {}}}
        html = run(f'console.log(JSON.stringify(R.page({json.dumps(c)}, "bos", "sac").html))')
        sec = html[html.index('id="mx-trends"'):]
        self.assertIn('<h3 class="mx-h3">Team Trends</h3>', sec)
        self.assertIn('data-b="steamroller"', sec)
        self.assertIn('data-ttf="mode"', sec)
        self.assertNotIn('No trends are available', sec)
