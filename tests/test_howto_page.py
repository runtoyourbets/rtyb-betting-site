"""/how-to-use/ (Chris, Dec 11; scripts/howto_page.py): RTYB 101 on one page."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'scripts'))
import howto_page  # noqa: E402
import rtyb101  # noqa: E402


class HowTo(unittest.TestCase):
    def test_every_live_page_has_a_card(self):
        doc = howto_page.config()
        b = howto_page.body(doc)
        for key, p in doc['pages'].items():
            if (p.get('live') or {}).get('steps'):
                self.assertIn(f'data-key="{key}"', b)
        self.assertNotIn('{sport}', b.split('data-raw')[0])

    def test_groups_cover_every_page(self):
        keys = [k for _, _, _, ks in howto_page.GROUPS for k in ks]
        self.assertEqual(sorted(keys), sorted(rtyb101.PAGES))
        self.assertEqual(set(howto_page.PATHS), set(rtyb101.PAGES))

    def test_advanced_shows_live_only(self):
        doc = {'pages': {}, 'advanced': {'nhl': [{'title': 'A', 'text': 'B', 'live': True}, {'title': 'C', 'text': 'D'}],
                                         'nba': [{'title': 'E', 'text': 'F'}]}}
        b = howto_page.body(doc)
        self.assertIn('data-adv="nhl"', b)
        self.assertNotIn('data-adv="nba"', b)
        self.assertNotIn('>C<', b)


if __name__ == '__main__':
    unittest.main()
