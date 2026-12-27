"""Betting Recaps (scripts/recaps.py, Chris Dec 21): only live recaps build; blocks fill in; URLs carry the season."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'scripts'))
import recaps   # noqa: E402


class RecapsTest(unittest.TestCase):
    def test_url_has_season(self):
        d = {'_slug': 'nfl', 'season': 2026, 'week': 15}
        self.assertEqual(recaps.rel(d), 'nfl/recaps/2026/week-15/')

    def test_drafts_never_build(self):
        for d in recaps.docs():
            self.assertEqual(d.get('status'), 'live')

    def test_record_format(self):
        from collections import Counter
        self.assertEqual(recaps.rec(Counter({'W': 9, 'L': 5, 'T': 1})), '9-5-1')
        self.assertEqual(recaps.rec(Counter({'O': 9, 'U': 6}), 'O', 'U'), '9-6')

    def test_blocks_fill(self):
        ds = recaps.docs(live_only=False)
        if not ds:
            self.skipTest('no recaps yet')
        h = recaps.body_html(ds[-1], '../../../../')
        self.assertNotIn('[[', h)

    def test_team_under_its_heading(self):
        d = next((x for x in recaps.docs(live_only=False) if x['_slug'] == 'nhl'), None)
        if not d:
            self.skipTest('no NHL recap')
        h = recaps.subheads('<h2>Team of the week: St. Louis</h2><h2>Our Best Bets</h2>', d, '/')
        self.assertIn('St. Louis Blues', h)
        self.assertIn('<h2 class="rc-hs">Team of the week</h2>', h)
        self.assertIn('<h2>Our Best Bets</h2>', h)

    def test_five_upsets_at_most(self):
        for d in recaps.docs(live_only=False):
            if not d.get('kind'):
                self.assertLessEqual(recaps.dogs_block(d, '/').count('class="rc-dog"'), 5)


if __name__ == '__main__':
    unittest.main()
