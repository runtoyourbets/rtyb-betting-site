"""Team Leaders, the first row on Home and every arena (Chris, Dec 26): three
cards a segment ranked by win %, "81% (29-7)" (no units, no green or red);
Home has a pill per live sport and opens on the one with the most games today."""
import os
import re
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'scripts'))
import front  # noqa: E402
import seasons  # noqa: E402
import sports  # noqa: E402

SRC = open(os.path.join(os.path.dirname(__file__), '..', 'scripts', 'front.py'), encoding='utf-8').read()


def cards(h):
    return re.findall(r'<h4>(.*?)</h4>', h)


class LeadersTest(unittest.TestCase):
    def setUp(self):
        front._LEADERS.clear()
        self.of = seasons.of
        seasons.of = lambda sp, doc, now: {**self.of(sp, doc, now), 'layout': 'game_day'}   # any time of year
        self.S = {k: s for k, s in ((k, front.Sport(sports.BY_KEY[k])) for k in ('nba', 'nhl', 'mlb')) if s.doc.get('teams')}
        if not self.S:
            self.skipTest('no sport data')

    def tearDown(self):
        seasons.of = self.of
        front._LEADERS.clear()

    def test_home_has_a_pill_per_sport_and_one_open(self):
        h = front.leaders(self.S, '')
        self.assertIn('id="leaders"', h)
        self.assertIn('<h2>Team Leaders</h2>', h)
        self.assertNotIn('__ROOT__', h)
        self.assertNotIn(' segment"', h)
        shown = [k for k in self.S if f'data-pane="{k}" data-sub' in h]
        self.assertEqual(len(shown), 1)
        self.assertIn(f'data-pick="{shown[0]}" aria-pressed="true"', h)
        for ol in re.findall(r'<ol class="tll-list">(.*?)</ol>', h):
            self.assertLessEqual(ol.count('<li>'), 5)

    def test_home_opens_on_the_sport_with_the_most_games(self):
        if len(self.S) < 2:
            self.skipTest('one sport')
        old, last = front.games_on, list(self.S)[-1]
        front.games_on = lambda sport, day: 9 if sport.key == last else 2
        try:
            self.assertIn(f'data-pane="{last}" data-sub', front.leaders(self.S, ''))
        finally:
            front.games_on = old

    def test_three_cards_percent_then_record(self):
        for k, s in self.S.items():
            for seg, html in front.leader_panes(s):
                self.assertLessEqual(len(cards(html)), 3)
                for v in re.findall(r'<span class="tll-val">(.*?)</a>', html):
                    self.assertRegex(re.sub('<[^>]+>', '', v), r'^\d+% \(\d+-\d+(-\d+)?\)$')
                self.assertNotRegex(html, r'class="[^"]*\b(good|bad)\b')

    def test_the_markets(self):
        want = {('nba', '1h'): ['1H Spread', '1H Over', '1H Moneyline'], ('nhl', '1p'): ['1P Moneyline', '1P Over 1.5', '1P BTTS No'],
                ('mlb', 'f5'): ['NRFI', 'F5 Moneyline', 'F5 Over']}
        for (k, seg), names in want.items():
            if k in self.S:
                got = dict(front.leader_panes(self.S[k]))
                if got.get(seg):
                    self.assertEqual(cards(got[seg]), names)

    def test_a_sport_page_has_segment_pills_only(self):
        k = next(iter(self.S))
        h = front.leaders({k: self.S[k]}, '../', hub=True)
        self.assertNotIn('data-pills="Sport"', h)

    def test_the_first_row(self):
        for part in SRC.split('def sections(')[1].split("return (f'<div class=\"fv fv-v2")[1:]:
            self.assertLess(part.index("box('fv-leaders'"), part.index("box('fv-slate'"))


if __name__ == '__main__':
    unittest.main()
