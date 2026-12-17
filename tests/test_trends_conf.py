"""League & Conference Trends (Chris, Dec 17): college conference cards from the same engine."""
import json
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
import sports  # noqa: E402
import trends  # noqa: E402


class ConfTrendsTest(unittest.TestCase):
    def test_conference_cards(self):
        sp = sports.BY_KEY['ncaab']
        doc = json.load(open(os.path.join(ROOT, sp['slug'], 'data.json'), encoding='utf-8'))
        G = trends.prepare(sp, doc)
        groups = [x for x in trends.slates(sp, G) if len(x[2]) >= 10]
        self.assertTrue(groups)
        key, d, slate = groups[len(groups) // 2]
        cards = trends.conf_cards(sp, doc, G, slate, d, trends.tips())
        per = {}
        for c in cards:
            self.assertEqual(c['scope'], 'conf')
            self.assertTrue(c['conf'] and c['cfull'])
            self.assertNotEqual(c['mk'], 'ml')
            self.assertGreaterEqual(c['w'] + c['l'], trends.RULES['conf_min_games'])
            self.assertGreaterEqual(c['rate'], c['base'] + trends.RULES['min_edge'] - 1e-9)
            self.assertGreater(c['units'], 0)
            self.assertTrue(c['id'].startswith('c:'))
            per[c['conf']] = per.get(c['conf'], 0) + 1
        self.assertTrue(all(n <= trends.RULES['conf_per'] for n in per.values()))

    def test_info_circle(self):
        sp = sports.BY_KEY['ncaab']
        doc = json.load(open(os.path.join(ROOT, sp['slug'], 'data.json'), encoding='utf-8'))
        G = trends.prepare(sp, doc)
        groups = [x for x in trends.slates(sp, G) if len(x[2]) >= 10]
        key, d, slate = groups[len(groups) // 2]
        cards = trends.generate(sp, doc, G, slate, d, trends.tips()) + trends.conf_cards(sp, doc, G, slate, d, trends.tips())
        self.assertTrue(cards)
        for c in cards:
            i = c['info']
            self.assertEqual(len(i['split']), 2)
            self.assertLessEqual(len(i['recent']), trends.INFO_RECENT)
            self.assertLessEqual(sum(x[1] for x in i['split']), c['w'])
            for r in i['recent']:
                self.assertIn(r['r'], ('W', 'L', 'P'))

    def test_pro_sports_have_none(self):
        self.assertEqual(trends.conf_cards(sports.BY_KEY['nba'], {}, [], [], '2026-12-17', {}), [])

    def test_kept_off_other_pages(self):
        for f in ('front.py', 'h2h.py', 'hub.py', 'preview.py', 'seg_pages.py', 'matchup_render.js'):
            self.assertIn("scope", open(os.path.join(ROOT, 'scripts', f), encoding='utf-8').read(), f)


if __name__ == '__main__':
    unittest.main()
