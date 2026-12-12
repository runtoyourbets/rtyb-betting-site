"""Premium lockdown, stage 1 (Chris, Dec 11): a matchup page's Premium cards leave the page."""
import json
import os
import re
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'scripts'))
import premium  # noqa: E402

TEAM = '<a class="gm-team" href="../t/"><span class="mx-tcode">{c}</span></a>'


def tt(i):
    return (f'<div class="tr-card tt-card" data-seg="game" data-mk="total" data-b="lockdown" data-s="" data-w="last10" '
            f'data-side="home" data-u="{i}.5" data-r="0.{i}"><div class="tr-top">{TEAM.format(c="DET")}'
            f'<span class="tt-split">Last 10</span></div><div class="tr-rec"><span class="tt-mkt">Game Total</span> '
            f'<span class="tr-pr">SECRET{i}% (8-2)</span></div><div class="tr-rows"><div class="tr-row">'
            f'<span class="tr-time">7:00 PM ET</span><span class="tr-match">NYR @ DET</span>'
            f'<span class="tr-bet">Under <span class="tr-num">SECRETBET{i}</span></span></div></div></div>')


def stk(i):
    return f'<li class="mx-stk"><span class="sk-len heat heat-1">{i}</span>{TEAM.format(c="NYR")}<span class="mx-stk-w">SECRETSTK{i} straight</span></li>'


PAGE = ('<section class="mx-sec" id="mx-streaks"><div class="mx-card"><div data-mx-pane="stk:NYR"><ul class="mx-list">'
        + ''.join(stk(i) for i in range(5)) + '</ul></div><div data-mx-pane="stk:DET" hidden><ul class="mx-list">'
        + ''.join(stk(i) for i in range(5, 7)) + '</ul></div></div></section>'
        '<section class="mx-sec" id="mx-trends"><div class="tt-box"><div class="tr-cards tt-cards">'
        + ''.join(tt(i) for i in range(6)) + '</div><p class="tt-none" hidden>None</p></div></section>'
        '<section class="mx-sec" id="mx-logs"><ul class="mx-list"><li>open log row</li></ul></section>')


class SplitTest(unittest.TestCase):
    def setUp(self):
        self.pub, self.items = premium.split_h2h(PAGE)

    def test_free_cards_stay(self):
        # the first 3 of each kind on the page (config/access.json: Free 3 a page)
        for i in range(3):
            self.assertIn(f'SECRETSTK{i} ', self.pub)
            self.assertIn(f'SECRET{i}%', self.pub)

    def test_premium_cards_leave(self):
        for i in range(3, 7):
            self.assertNotIn(f'SECRETSTK{i} ', self.pub)
        for i in range(3, 6):
            self.assertNotIn(f'SECRET{i}%', self.pub)
            self.assertNotIn(f'SECRETBET{i}', self.pub)
            self.assertNotIn(f'data-u="{i}.5"', self.pub)   # no rate or units for sorting either
        self.assertEqual(len(self.items), 4 + 3)
        self.assertEqual(self.pub.count('data-pv="'), 7)

    def test_stub_keeps_filters_and_public_facts(self):
        stub = re.search(r'<div class="tr-card tt-card"[^>]*data-pv="[^"]+">.*?</div></div></div>', self.pub).group(0)
        for want in ('data-seg="game"', 'data-mk="total"', 'data-b="lockdown"', 'data-side="home"',
                     'Game Total', '7:00 PM ET', 'NYR @ DET', 'DET'):
            self.assertIn(want, stub)

    def test_every_stand_in_has_its_card(self):
        for pv in re.findall(r'data-pv="([0-9a-f]+)"', self.pub):
            self.assertIn(pv, self.items)

    def test_other_sections_untouched(self):
        self.assertIn('<li>open log row</li>', self.pub)

    def test_bundle_ok(self):
        with tempfile.TemporaryDirectory() as tmp:
            old = premium.OUT
            premium.OUT = tmp
            try:
                self.assertFalse(premium.bundle_ok('nhl/matchups', 'a-vs-b', self.pub))
                premium.write_bundle('nhl/matchups', 'a-vs-b', self.items)
                self.assertTrue(premium.bundle_ok('nhl/matchups', 'a-vs-b', self.pub))
                with open(premium.bundle_path('nhl/matchups', 'a-vs-b')) as f:
                    self.assertEqual(json.load(f)['items'], self.items)
                self.assertTrue(premium.bundle_ok('nhl/matchups', 'a-vs-b', '<p>no premium</p>'))
                premium.write_bundle('nhl/matchups', 'a-vs-b', {})
                self.assertFalse(os.path.exists(premium.bundle_path('nhl/matchups', 'a-vs-b')))
            finally:
                premium.OUT = old


if __name__ == '__main__':
    unittest.main()


class TeamSplitTest(unittest.TestCase):
    """Stage 3 (Dec 11): a team page's Premium streaks and Team Trends leave the page too."""
    def test_team_lists(self):
        page = ('<section class="mx-sec" id="tp-streaks"><div class="mx-card"><ul class="mx-list">'
                + ''.join(stk(i) for i in range(5)) + '</ul></div><div class="tt-box"><div class="tr-cards tt-cards">'
                + ''.join(tt(i) for i in range(5)) + '</div></div></section>')
        pub, items = premium.split_team(page)
        self.assertEqual(len(items), 2 + 2)
        self.assertNotIn('SECRETSTK4 ', pub)
        self.assertNotIn('SECRET4%', pub)
        self.assertIn('SECRET2%', pub)
