"""Recap cards never cut their text off (Chris, Dec 27)."""
import glob
import json
import os
import re
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
import recaps  # noqa: E402


class Cards(unittest.TestCase):
    def test_written_cards_fit(self):
        for p in glob.glob(os.path.join(ROOT, 'content', 'recaps', '**', '*.json'), recursive=True):
            d = json.load(open(p, encoding='utf-8'))
            if d.get('card'):
                self.assertLessEqual(len(d['card']), recaps.CARD_MAX, p)

    def test_a_missing_card_uses_the_first_thought(self):
        for head, want in (('Commanders stun the Vikings 17-10 as NHL home teams go 10-1', 'Commanders stun the Vikings'),
                           ('Bulls stun the Spurs at +500, BYU tops No. 8 Indiana in the Playoff', 'Bulls stun the Spurs'),
                           ('Florida International +1300 stuns UCF; Bucks rally', 'Florida International stuns UCF')):
            self.assertEqual(recaps.card_text({'headline': head}), want)
        self.assertEqual(recaps.card_text({'headline': 'Long one', 'card': 'Short one'}), 'Short one')

    def test_the_css_never_clamps(self):
        css = open(os.path.join(ROOT, 'template.html'), encoding='utf-8').read()
        for rule in re.findall(r'\.rcx-t \{[^}]*\}', css):
            self.assertNotIn('ellipsis', rule)
            self.assertNotIn('line-clamp', rule)


if __name__ == '__main__':
    unittest.main()
