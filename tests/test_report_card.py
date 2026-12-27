"""Report cards (scripts/report_card.py, Chris Dec 27): letters from profit per bet, no totals in the grades, team links."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'scripts'))
import recaps   # noqa: E402
import report_card   # noqa: E402


class ReportCardTest(unittest.TestCase):
    def test_letters(self):
        self.assertEqual([report_card.letter(v) for v in (6, 1, -3, -10, -20)], list('ABCDF'))
        self.assertEqual(report_card.average(['A', 'A', 'C', 'C']), 'B')

    def test_no_totals_in_grades(self):
        self.assertEqual([m for m, _ in report_card.MARKETS], ['ats', 'ml'])

    def test_card_builds(self):
        d = next((x for x in recaps.docs(live_only=False) if '[[confgrades' in (x.get('body') or '')), None)
        if not d:
            self.skipTest('no report card')
        h = recaps.body_html(d, '../../../../')
        self.assertNotIn('[[', h)
        self.assertIn('rg-roll', h)
        self.assertNotIn('>Ohio</a> Valley', h)
        for r in report_card.conf_rows(d, True) + report_card.conf_rows(d, False):
            for z in r['m'].values():
                self.assertEqual(z['g'], report_card.letter(z['roi']))


if __name__ == '__main__':
    unittest.main()
