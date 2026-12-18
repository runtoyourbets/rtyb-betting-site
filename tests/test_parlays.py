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
    label = 'NBA'
    weekly = False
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
        self.assertIn('How Do You Parlay?', html)             # under the cards, the Picks page's way (Chris, Dec 18)
        self.assertLess(html.index('data-plset="all"'), html.index('How Do You Parlay?'))
        self.assertIn('>Parlay Type</button>', html)           # Persona | Parlay Type (Chris, Dec 18)
        self.assertEqual(len(re.findall(r'data-acc-tier="guest"', html)), 1)   # 1 random open card for guests, 2 with an account
        self.assertEqual(len(re.findall(r'data-acc-tier="(guest|free)"', html)), 2)
        for k in parlays.TYPES_KEYS:                          # every kind's icon, on its pill and its tile
            self.assertIn(f'data-plk="{k}"', html)
        self.assertIn('RTYB 101</span>Read more', html)
        self.assertNotIn('FAQPage', html)                      # the FAQ is in content/seo/{slug}__parlays.md now
        self.assertIn('data-plp="contrarian" aria-disabled="true"', html)   # a persona with nothing tonight is grayed

    def test_multi_three_of_each(self):
        legs = [leg(i, i) for i in range(30)]
        cards = parlays.build(legs, parlays.MULTI_PER)
        for t in ('anchor', 'trifecta', '10xer', 'wheel'):
            self.assertEqual(len(cards.get(t, [])), 3, t)

    def test_open_slots_stable_for_the_day(self):
        cards = parlays.build([leg(i, i) for i in range(30)], parlays.MULTI_PER)
        a = parlays.open_slots(cards, 'multi', '2026-12-18', 'multi')
        self.assertEqual(a, parlays.open_slots(cards, 'multi', '2026-12-18', 'multi'))
        self.assertEqual(sorted(a.values()), ['free', 'guest'])   # Chris, Dec 18 pm: guests 1, free 2

    def test_no_tie_and_no_best_bet_other_side(self):
        """Chris, Dec 18: no 3-way tie legs; a live Best Bet's other side stays out."""
        def pick(**k):
            p = {'id': 'p', 'game': '9', 'seg': 'game', 'mkt': 'ats', 'sel': 'home', 'price': -110, 'away': 'sea', 'home': 'phi',
                 'pick': 'PHI +11.5', 'says': ['x']}
            p.update(k)
            return p
        self.assertIsNone(parlays.leg_of_pick(Sp(), pick(mkt='ml3', sel='draw', price=170), set()))
        bb = {('9', 'game', 'ats', 'home')}
        self.assertIsNone(parlays.leg_of_pick(Sp(), pick(sel='away', pick='SEA -11.5'), bb))
        self.assertTrue(parlays.leg_of_pick(Sp(), pick(), bb)['bb'])

    def test_offseason(self):
        import sports
        if sports.in_season(sports.BY_KEY['mlb']):
            self.skipTest('MLB is in season today')
        html, items = parlays.body(parlays.Empty(sports.BY_KEY['mlb']), {}, '/', NOW)
        self.assertIn(f'The MLB season has ended. Parlays will be available when the {sports.next_season(sports.BY_KEY["mlb"])} season begins.', html)
        self.assertNotIn('data-plby', html)
        self.assertEqual(items, {})

    def test_an(self):
        self.assertEqual([parlays.an(x) for x in ('NBA', 'NHL', 'NFL', 'MLB', 'WNBA', 'College Basketball')],
                         ['an', 'an', 'an', 'an', 'a', 'a'])

    def test_every_sport_has_its_seo_file(self):
        import sports
        for sp in sports.SPORTS:
            path = os.path.join(ROOT, 'content', 'seo', f"{sp['slug']}__parlays.md")
            self.assertTrue(os.path.exists(path), path)
            with open(path, encoding='utf-8') as f:
                md = f.read()
            self.assertIn('PARLAYS_GUIDE', md)
            self.assertNotRegex(md, r'\ba (NBA|NHL|NFL|MLB)\b')   # an NBA, an NHL (Chris, Dec 18)

    def test_hub(self):
        """Chris, Dec 18: the hub follows Picks: each sport's section (one of each kind, 1 open for guests, 1 more free,
        the rest stand-ins, the left-out counts on the grid), Multi-Sport last with its own page."""
        import re
        multi_legs = [dict(l, sport_obj=Sp(), sp_label='NBA', game='nba:' + l['game']) for l in self.legs]
        multi = {'all': parlays.build(multi_legs, parlays.MULTI_PER)}
        html, items = parlay_hub.body('../', multi, [(Sp(), {'all': parlays.build(self.legs)})], NOW)
        for x in ('NBA Parlays', 'All NBA parlays', 'Multi-Sport Parlays', 'parlays/multi-sport/', 'parlays/parlay-calculator/',
                  'How Do You Parlay?', 'data-acc-extra=', 'data-acc-sport="NBA"'):
            self.assertIn(x, html)
        self.assertNotIn('Top parlay in each sport', html)
        sec = html.split('id="ix-nba"')[1].split('</section>')[0]
        self.assertEqual(len(re.findall(r'data-acc-tier="guest"', sec)), 1)
        self.assertEqual(len(re.findall(r'data-acc-tier="free"', sec)), 1)
        self.assertEqual(html.count('data-pv='), len(items))
        self.assertNotIn('__ROOT__', html)

    def test_hub_three_kinds(self):
        cards = parlays.build([leg(i, i) for i in range(30)], parlays.MULTI_PER)
        show, extra = parlay_hub.few(cards)
        self.assertNotIn('wheel', show)
        self.assertLessEqual(len(show), 3)
        self.assertEqual(sum(len(v) for v in show.values()) + sum(extra.values()), sum(len(v) for v in cards.values()))

    def test_multi_page(self):
        import re
        multi_legs = [dict(l, sport_obj=Sp(), sp_label='NBA', game='nba:' + l['game']) for l in [leg(i, i) for i in range(30)]]
        multi = {'all': parlays.build(multi_legs, parlays.MULTI_PER)}
        html, items = parlay_hub.multi_body('../../', multi, NOW)
        self.assertIn('pl-multi', html)
        self.assertIn('data-plrow-kind="anchor"', html)
        self.assertEqual(len(re.findall(r'data-acc-tier="guest"', html)), 1)
        self.assertEqual(len(re.findall(r'data-acc-tier="(guest|free)"', html)), 2)
        self.assertNotIn('pl-story', html)                     # no story live: nothing, no "check back"
        self.assertEqual(html.count('data-pv='), len(items))

    def test_calc_pages(self):
        for rel, (h1, k, _) in parlay_hub.CALC_PAGES.items():
            self.assertTrue(rel.startswith('parlays/'))         # under /parlays/ (Chris, Dec 18)
            html = parlay_hub.calc_page_body(rel, '../../')
            if k != 'pay':
                self.assertIn('data-sg', html)                 # the -/+ button (phones have no minus key)
            self.assertNotIn('__ROOT__', html)

    def test_payout_table_math(self):
        t = parlay_hub.table_html()
        self.assertIn('+596', t)        # 3 legs at -110
        self.assertIn('+700', t)        # 3 legs, true odds
        self.assertIn('+1000', t)       # 4 legs, a Vegas card's 10 to 1


if __name__ == '__main__':
    unittest.main()


class StoryTest(unittest.TestCase):
    """Today's Parlay Story (Chris, Dec 18): each leg's numbers and take; gone once the first leg starts."""
    def _write(self, day, legs, status='live'):
        import json, os, tempfile
        import parlay_hub
        d = tempfile.mkdtemp()
        self._old = parlay_hub.STORIES
        parlay_hub.STORIES = d
        json.dump({'day': day, 'status': status, 'headline': 'Two legs, one story', 'dek': 'Short.', 'author': 'CD',
                   'kind': 'anchor', 'price': 264, 'legs': legs}, open(os.path.join(d, f'{day}.json'), 'w'))
        return parlay_hub

    def tearDown(self):
        import parlay_hub
        if hasattr(self, '_old'):
            parlay_hub.STORIES = self._old

    def test_story_shows_numbers_and_take(self):
        import datetime as dt
        legs = [{'id': 'a', 'sport': 'nba', 'seg': '1q', 'label': 'TOR +1.5', 'price': -110, 'start': '2026-12-19T00:00',
                 'says': ['TOR covered 8 of 10.'], 'take': 'Raptors start fast at home.'},
                {'id': 'b', 'sport': 'nhl', 'seg': '1p', 'label': 'CAR ML', 'price': 120, 'start': '2026-12-19T00:30', 'says': [], 'take': ''}]
        ph = self._write('2026-12-18', legs)
        html = ph.story('2026-12-18', '../', dt.datetime(2026, 12, 18, 20, 0, tzinfo=dt.timezone.utc))
        self.assertIn('Two legs, one story', html)
        self.assertIn('TOR covered 8 of 10.', html)
        self.assertIn('Raptors start fast at home.', html)
        self.assertIn('data-exp="2026-12-19T00:00Z"', html)
        self.assertIn('Anchor', html)

    def test_story_gone_once_first_leg_starts(self):
        import datetime as dt
        legs = [{'id': 'a', 'sport': 'nba', 'seg': '1q', 'label': 'TOR +1.5', 'price': -110, 'start': '2026-12-19T00:00'},
                {'id': 'b', 'sport': 'nba', 'seg': '1h', 'label': 'GS -2', 'price': -110, 'start': '2026-12-19T03:00'}]
        ph = self._write('2026-12-18', legs)
        self.assertEqual(ph.story('2026-12-18', '../', dt.datetime(2026, 12, 19, 0, 1, tzinfo=dt.timezone.utc)), '')

    def test_draft_never_shows(self):
        import datetime as dt
        ph = self._write('2026-12-18', [{'id': 'a', 'label': 'X', 'price': -110, 'start': '2026-12-19T00:00'}], status='draft')
        self.assertEqual(ph.story('2026-12-18', '../', dt.datetime(2026, 12, 18, 20, 0, tzinfo=dt.timezone.utc)), '')


class SiteMapTest(unittest.TestCase):
    def test_site_map(self):
        import site_map
        self.assertTrue(110 <= len(site_map.DESC) <= 165)
        heads = [h for h, _ in site_map.groups()]
        self.assertIn('Learn', heads)
        body = site_map.body('../')
        self.assertIn('Site Map', body)
        self.assertNotIn('preview/', body)   # a forward never shows
