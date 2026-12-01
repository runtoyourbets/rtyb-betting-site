"""
Trend cards and streak labels (Chris, Nov 30): the NHL / MLB spread is the
Puck Line / Run Line, Bet rows carry the team's line (spreads), its price
(moneylines) or the total's line, and streak labels say Win / Loss on
desktop (W / L on phones).
"""
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
import front  # noqa: E402
import sports  # noqa: E402


class _Sport:
    def __init__(self, key):
        self.key = key


G = {'odds': {'1p': {'ml': {'away': 180, 'home': -210}, 'total': {'line': 1.5, 'over': -150, 'under': 137}}},
     'fo': {'game': {'ats': {'away': {'line': 1.5, 'price': -180}, 'home': {'line': -1.5, 'price': 150}},
                     'ml': {'away': 130, 'home': -150}, 'total': {'line': 6.5}}}}


class BetNumTest(unittest.TestCase):
    def test_spread_is_the_line(self):
        self.assertEqual(front.bet_num({'seg': 'game', 'mk': 'ats'}, {'side': 'home'}, G), '-1.5')
        self.assertEqual(front.bet_num({'seg': 'game', 'mk': 'ats'}, {'side': 'away'}, G), '+1.5')

    def test_moneyline_is_the_price(self):
        self.assertEqual(front.bet_num({'seg': 'game', 'mk': 'ml'}, {'side': 'away'}, G), '+130')
        self.assertEqual(front.bet_num({'seg': '1p', 'mk': 'ml'}, {'side': 'home'}, G), '-210')

    def test_total_is_the_line(self):
        self.assertEqual(front.bet_num({'seg': '1p', 'mk': 'total'}, {'bet': 'over', 'label': 'Over'}, G), '1.5')

    def test_no_line_yet(self):
        self.assertEqual(front.bet_num({'seg': '1q', 'mk': 'ats'}, {'side': 'home'}, {}), '')


class TagAndLabelTest(unittest.TestCase):
    def test_puck_line_and_run_line_tags(self):
        self.assertEqual(front.trend_tag(_Sport('nhl'), {'tag': 'Game Spread', 'mk': 'ats'}), 'Game Puck Line')
        self.assertEqual(front.trend_tag(_Sport('mlb'), {'tag': 'F5 ATS', 'mk': 'ats'}), 'F5 Run Line')
        self.assertEqual(front.trend_tag(_Sport('nba'), {'tag': '1Q ATS', 'mk': 'ats'}), '1Q Spread')

    def test_win_loss_on_desktop_w_l_on_phones(self):
        self.assertEqual(sports.line_abbr('Game Puck Line Win'),
                         'Game <span class="nm-full">Puck Line Win</span><span class="nm-abbr">PL W</span>')
        self.assertEqual(sports.line_abbr('1Q ATS Loss'), '1Q <span class="nm-full">ATS Loss</span><span class="nm-abbr">ATS L</span>')


if __name__ == '__main__':
    unittest.main()


class HottestTrendsTest(unittest.TestCase):
    """Chris, Nov 30: Hottest Trends shows one Matchup, one Team and one League
    card (FRONT_JS hot3); the Team Trend badges match assets/team_trends.js."""

    def test_badges_match_the_engine(self):
        js = open(os.path.join(ROOT, 'assets', 'team_trends.js'), encoding='utf-8').read()
        for _, (icon, name) in front.TT_BADGE.items():
            self.assertIn("name: '%s'" % name, js)
            self.assertIn(icon, js)

    def test_one_of_each_kind(self):
        self.assertIn("['matchup', 'team', 'league'].forEach", front.FRONT_JS)
        self.assertIn('data-hot3', front.FRONT_JS)


class LeaguePickTest(unittest.TestCase):
    """Chris, Dec 1: the index's League card matches the Trends page: Game
    trends qualify (their lines are in g['fo']) and repeats are judged by %."""

    def test_full_game_lines_count(self):
        sp = _Sport('nhl')
        sp.doc, sp.seg_keys = {}, (lambda: ['1p'])
        self.assertTrue(front.game_lined(sp, G, 'game'))
        self.assertTrue(front.game_lined(sp, G, '1p'))
        self.assertFalse(front.game_lined(sp, {'odds': G['odds']}, 'game'))

    def test_pct_order(self):
        import inspect
        src = inspect.getsource(front.hot_cards)
        self.assertIn("by_pct", src)
        self.assertIn('by_pct=True', inspect.getsource(front.hot3_pane))
        self.assertIn('by_pct=True', inspect.getsource(front.trends_index_body))


class WordsTest(unittest.TestCase):
    """Chris, Dec 1: NRFI / YRFI words only in MLB; the home Team card's split
    tag sits on the right."""

    def test_rfi_words_only_for_mlb(self):
        js = open(os.path.join(ROOT, 'assets', 'team_trends.js'), encoding='utf-8').read()
        defs = js.split('var DEF = {', 1)[1].split('};', 1)[0]
        self.assertNotIn('RFI', defs)
        self.assertIn("data-tt-rfi", js)

    def test_split_tag_on_the_right(self):
        import inspect
        self.assertIn('ht-split', inspect.getsource(front.hot_team_card))
        css = open(os.path.join(ROOT, 'template.html'), encoding='utf-8').read()
        self.assertIn('.ht3 .ht-split { margin-left: auto; }', css)
