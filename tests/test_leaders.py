"""Leaders on home and every sport page (Chris, Dec 2): Yesterday's Results'
format (a pill per live sport on home, then the segment pills), each pane the
Teams index's Leaders, above Yesterday's Results."""
import os
import re
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'scripts'))
import front  # noqa: E402
import sports  # noqa: E402


class LeadersTest(unittest.TestCase):
    def setUp(self):
        self.S = {k: front.Sport(sports.BY_KEY[k]) for k in ('nba', 'nhl')}
        self.S = {k: s for k, s in self.S.items() if s.doc.get('teams')}
        if not self.S:
            self.skipTest('no sport data')

    def test_home_has_a_pill_per_sport_then_segments(self):
        h = front.leaders(self.S, '')
        self.assertIn('id="leaders"', h)
        self.assertIn('<h2>Leaders</h2>', h)
        for k in self.S:
            self.assertIn(f'data-pane="{k}"', h)
        self.assertIn('data-pills="Sport"', h)
        self.assertIn('tll-card', h)
        self.assertNotIn('__ROOT__', h)
        # top 5 a card
        for ol in re.findall(r'<ol class="tll-list">(.*?)</ol>', h):
            self.assertLessEqual(ol.count('<li>'), 5)

    def test_a_sport_page_has_no_sport_pills(self):
        k = next(iter(self.S))
        h = front.leaders({k: self.S[k]}, '../', hub=True)
        self.assertNotIn('data-pills="Sport"', h)

    def test_above_yesterdays_results(self):
        src = open(os.path.join(os.path.dirname(__file__), '..', 'scripts', 'front.py'), encoding='utf-8').read()
        self.assertLess(src.index("box('fv-leaders'"), src.index("box('fv-results', _no_rib(_res_with_rib(yesterdays_results(S, res_day"))


if __name__ == '__main__':
    unittest.main()
