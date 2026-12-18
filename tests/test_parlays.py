"""Parlays (Chris, Dec 17): Anchor, Trifecta, 10xer, Wheel, Game Script; every sport; personas; the /parlays/ index."""
import os
import sys
import unittest
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
import parlays  # noqa: E402
import parlay_hub  # noqa: E402

NOW = datetime(2026, 12, 17, 18, tzinfo=timezone.utc)


def leg(i, game, price=-110, seg='1q', mkt='ats', fav=False, sel='away', bb=False, pers=('momentum',), start=None):
    return {'id': f'l{i}', 'game': str(game), 'seg': seg, 'mkt': mkt, 'sel': sel, 'side': sel if sel in ('away', 'home') else None,
            'price': price, 'start': start or f'2099-01-01T{i % 24:02d}:00', 'away': 'a', 'home': 'h', 'label': f'L{i}', 'why': 'WHY', 'bb': bb,
            'stacked': False, 'per': 1, 'pers': list(pers), 'net': 10 - i, 'agree': 0, 'fav': fav}


class Sp:
    key = 'nba'
    sp = {'key': 'nba', 'label': 'NBA', 'slug': 'nba', 'segments': [{'key': '1q', 'label': '1st Quarter'}, {'key': '1h', 'label': '1st Half'}]}

    def code(self, s):
        return s.upper()

    def team(self, s):
        return {}


class ParlaysTest(unittest.TestCase):
    def setUp(self):
        segs = ['1q', '1h', 'game']
        self.legs = [leg(i, i, seg=segs[i % 3], fav=i % 2 == 0, price=(120 if i % 3 == 0 else -110)) for i in range(9)]
        self.legs += [leg(20, 3, mkt='total', sel='lo', seg='1q')]

    def test_math(self):
        self.assertEqual(parlays.price_of([leg(0, 0), leg(1, 1)]), 264)
        self.assertEqual(parlays.american(1.5), -200)

    def test_rules(self):
        cards = parlays.build(self.legs)
        uses = {}
        for t, cs in cards.items():
            for c in cs:
                games = [l['game'] for l in c['legs']]
                if t != 'script':
                    self.assertEqual(len(games), len(set(games)), t)   # one leg per game
                for l in c['legs']:
                    uses[l['id']] = uses.get(l['id'], 0) + 1
                    self.assertGreaterEqual(l['price'], parlays.MAX_MINUS)
        self.assertTrue(all(n <= parlays.MAX_USES for n in uses.values()))
        self.assertEqual(len(cards['anchor'][0]['legs']), 2)
        self.assertEqual(len(cards['trifecta'][0]['legs']), 3)
        self.assertEqual(len({l['seg'] for l in cards['trifecta'][0]['legs']}), 3)   # spread across segments
        self.assertEqual(len(cards['10xer'][0]['legs']), 4)
        self.assertGreaterEqual(cards['10xer'][0]['price'], parlays.TEN_X)
        self.assertEqual(cards['wheel'][0]['rr']['bets'], 26)
        sg = cards['script'][0]['legs']
        self.assertEqual(sg[0]['game'], sg[1]['game'])

    def test_big_slate_has_more(self):
        legs = [leg(i, i) for i in range(16)]
        cards = parlays.build(legs)
        self.assertEqual(len(cards['anchor']), 3)
        ids = [l['id'] for c in cards['anchor'] for l in c['legs']]
        self.assertEqual(len(ids), len(set(ids)))   # no leg twice among the Anchors
        self.assertEqual(len(cards['trifecta']), 2)

    def test_small_slate_one_each(self):
        cards = parlays.build([leg(i, i) for i in range(5)])
        self.assertEqual(len(cards['anchor']), 1)

    def test_best_bet_first(self):
        legs = sorted(self.legs[:3] + [leg(9, 9, seg='game', bb=True)], key=parlays.rank)
        self.assertEqual(legs[0]['id'], 'l9')

    def test_persona_sets(self):
        legs = self.legs + [leg(30, 30, pers=('contrarian',)), leg(31, 31, pers=('contrarian',))]
        sets = dict((k, ls) for k, _, ls in parlays.sets_of(legs))
        self.assertEqual({l['id'] for l in sets['contrarian']}, {'l30', 'l31'})
        self.assertEqual(len(sets['all']), len(legs))

    def test_page(self):
        sets = {'all': parlays.build(self.legs), 'momentum': parlays.build(self.legs)}
        html, items = parlays.body(Sp(), sets, '/', NOW)
        import re
        self.assertEqual(set(re.findall(r'data-pv="([0-9a-f]+)"', html)), set(items))
        self.assertNotIn('pl-tag-free', html)                 # no Free badge (Chris, Dec 17)
        self.assertNotIn('of the time', html)                 # no win-chance line
        self.assertNotIn('WHY', html + ''.join(items.values()))   # no reason line under a leg
        self.assertIn('Anchor <span class="pl-kind">| Two-Team Parlay</span>', html)
        self.assertIn('trends, streaks and data', html)
        self.assertIn('straight bets', html)
        self.assertIn('FAQPage', html)
        self.assertIn('Can you parlay 1st Quarter bets?', html)
        self.assertLessEqual(len(parlays.desc(Sp())), 165)
        self.assertIn('data-plp="contrarian" aria-disabled="true"', html)   # a persona with nothing tonight is grayed

    def test_hub(self):
        multi_legs = [dict(l, sport_obj=Sp(), sp_label='NBA', game='nba:' + l['game']) for l in self.legs]
        multi = {'all': parlays.build(multi_legs)}
        html, items = parlay_hub.body('../', multi, [(Sp(), {'all': parlays.build(self.legs)})], NOW)
        for x in ('Parlay calculator', 'Round robin calculator', 'True odds', 'Vegas parlay card', 'Best multi-sport parlays',
                  'Top parlay in each sport', 'FAQPage', '13 to 5', '+264'):
            self.assertIn(x, html)
        self.assertEqual(html.count('data-pv='), len(items))
        self.assertNotIn('__ROOT__', html)

    def test_payout_table_math(self):
        t = parlay_hub.table_html()
        self.assertIn('+596', t)        # 3 legs at -110
        self.assertIn('+700', t)        # 3 legs, true odds
        self.assertIn('+1000', t)       # 4 legs, a Vegas card's 10 to 1


if __name__ == '__main__':
    unittest.main()
