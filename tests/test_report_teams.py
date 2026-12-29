"""Midseason report cards by team (scripts/report_teams.py, Chris Dec 28)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'scripts'))
import recaps   # noqa: E402
import report_card   # noqa: E402
import report_teams   # noqa: E402


class ReportTeamsTest(unittest.TestCase):
    def setUp(self):
        self.d = next((x for x in recaps.docs(live_only=False) if '[[teamgrades' in (x.get('body') or '')), None)
        if not self.d:
            self.skipTest('no team report card')

    def test_totals_never_grade(self):
        for c in report_teams.CFG.values():
            self.assertFalse([m for m in c['m'] if m[1] not in ('ml', 'ats')])

    def test_card_builds(self):
        h = recaps.body_html(self.d, '../../../../')
        self.assertNotIn('[[', h)
        self.assertIn('data-rgmore', h)
        self.assertIn('rgmore', recaps.report_card_js(self.d))

    def test_stretches_add_up(self):
        for r in report_teams.rows(self.d):
            for k, z in r['s']['m'].items():
                self.assertEqual(z['n'], r['a']['m'][k]['n'] + r['b']['m'][k]['n'])
                self.assertEqual(z['g'], report_card.letter(z['roi']))

    def test_bounce(self):
        for way in ('up', 'down'):
            for r in report_teams.bounce_rows(self.d, way):
                self.assertTrue(all(0 < r[k] < 100 for k in ('a', 'b', 'exp', 'be')), r)
                z = (r['a'] + r['b']) / 2   # the estimate always sits closer to normal than the season so far
                self.assertTrue(r['exp'] > z if way == 'up' else r['exp'] < z, r)


if __name__ == '__main__':
    unittest.main()
