"""Parlays (Chris, Dec 17): built from our own picks, NBA first."""
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
import parlays  # noqa: E402


def leg(i, game, price=-110, seg='1q', mkt='ats', fav=False, sel='away', bb=False):
    return {'id': f'l{i}', 'game': str(game), 'seg': seg, 'mkt': mkt, 'sel': sel, 'side': sel if sel in ('away', 'home') else None,
            'price': price, 'start': '2099-01-01T00:00', 'away': 'a', 'home': 'h', 'label': f'L{i}', 'why': '', 'bb': bb,
            'stacked': False, 'per': 1, 'net': 10 - i, 'agree': 0, 'fav': fav}


class ParlaysTest(unittest.TestCase):
    def setUp(self):
        self.legs = [leg(i, i, fav=i % 2 == 0) for i in range(8)] + [leg(20, 3, mkt='total', sel='lo')]

    def test_math(self):
        self.assertEqual(parlays.price_of([leg(0, 0), leg(1, 1)]), 264)
        self.assertEqual(parlays.american(1.5), -200)

    def test_rules(self):
        cards = parlays.build(self.legs)
        uses = {}
        for t, c in cards.items():
            games = [l['game'] for l in c['legs']]
            if t != 'sgp':
                self.assertEqual(len(games), len(set(games)), t)   # one leg per game
            for l in c['legs']:
                uses[l['id']] = uses.get(l['id'], 0) + 1
                self.assertGreaterEqual(l['price'], parlays.MAX_MINUS)
        self.assertTrue(all(n <= parlays.MAX_USES for n in uses.values()))
        self.assertEqual(len(cards['solid']['legs']), 2)
        self.assertTrue(all(l['fav'] for l in cards['chalk']['legs']))
        self.assertEqual(len(cards['lotto']['legs']), 4)
        self.assertEqual(cards['rr']['rr']['bets'], 26)
        sg = cards['sgp']['legs']
        self.assertEqual(sg[0]['game'], sg[1]['game'])

    def test_best_bet_first(self):
        legs = sorted(self.legs[:3] + [leg(9, 9, seg='game', bb=True)], key=parlays.rank)
        self.assertEqual(legs[0]['id'], 'l9')

    def test_free_and_premium(self):
        class Sp:
            key = 'nba'
            sp = {'key': 'nba', 'label': 'NBA', 'slug': 'nba'}

            def code(self, s):
                return s.upper()
        from datetime import datetime, timezone
        html, items = parlays.body(Sp(), parlays.build(self.legs), '/', datetime(2026, 12, 17, 18, tzinfo=timezone.utc))
        self.assertIn('data-pl="solid"', html)
        self.assertEqual(html.count('data-pv='), len(items))
        self.assertNotIn('L20', html.split('data-pl="solid"')[0] if 'L20' not in html else '')


if __name__ == '__main__':
    unittest.main()
