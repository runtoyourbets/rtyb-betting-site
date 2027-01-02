"""Segment Odds pages (Chris, Dec 14; scripts/seg_pages.py)."""
import os
import re
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'scripts'))
import seg_pages  # noqa: E402
import sports  # noqa: E402


class SegPagesTest(unittest.TestCase):
    def setUp(self):
        self.sp = sports.BY_KEY['nba']

    def test_nba_pages_and_paths(self):
        self.assertEqual(seg_pages.pages(self.sp), ['1q', '1h', '2h'])
        self.assertEqual(seg_pages.rel(self.sp, '1h'), 'nba/odds/first-half')
        m = seg_pages.page_map(self.sp)
        self.assertEqual(m['_base'], 'nba/odds/')
        self.assertEqual(m['2h'], 'nba/odds/second-half/')

    def test_blocks_have_the_lesson_and_no_dashes(self):
        for k in ('1q', '1h', '2h'):
            h = seg_pages.blocks(self.sp, k)
            if not h:
                continue   # no saved data in this checkout
            with self.subTest(k):
                self.assertIn('id="segBlocks"', h)
                self.assertIn(f'lines work</h2>', h)
                self.assertIn('How I bet the NBA', h)
                self.assertIn('betting-guides/quarters-halves/', h)
                self.assertNotRegex(h, '[–—−]')
                self.assertNotIn('nan', re.sub(r'<[^>]+>', ' ', h))

    def test_body_opens_on_the_segment(self):
        base = '<div id="sportApp" data-section="odds"><div class="no-games-note">Loading</div><noscript>x</noscript></div>'
        out = seg_pages.body(self.sp, '1h', base)
        self.assertIn('data-seg-page="1h"', out)
        self.assertIn('data-seg-pages=', out)
        out = seg_pages.base_body(self.sp, base)
        self.assertIn('data-seg-pages=', out)
        # the blocks sit under The Big Numbers and Top Moves (Chris, Dec 14): sport_app_body's `after`
        src = open(os.path.join(os.path.dirname(seg_pages.__file__), 'build_site.py'), encoding='utf-8').read()
        self.assertIn("+ under + after + join\n", src)
        self.assertIn("+ plain_text.page(sp, section, ", src)   # today in plain words, under the board and the blocks


    def test_tips_are_clean(self):
        # How I bet it (Chris, Dec 14): content/seg_tips.json, plain hyphens, real sports, links that resolve
        import json
        doc = json.load(open(seg_pages.TIPS, encoding='utf-8'))
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        for k, tips in doc.items():
            if k.startswith('_'):
                continue
            self.assertIn(k, seg_pages.NAME)
            for t in tips:
                self.assertNotRegex(t['title'] + t['text'], '[–—−]')
                for s in t.get('sports') or []:
                    self.assertIn(s, sports.BY_KEY)
                if t.get('link'):
                    path = t['link'][1].replace('{slug}', 'nba')
                    self.assertTrue(os.path.exists(os.path.join(root, path, 'index.html')), path)


if __name__ == '__main__':
    unittest.main()
