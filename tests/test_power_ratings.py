"""Power Ratings (Chris, Dec 29; scripts/power_ratings.py)."""
import os
import re
import sys
import unittest
from datetime import date, timedelta

ROOT = os.path.join(os.path.dirname(__file__), '..')
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
import power_ratings as P  # noqa: E402
import sports  # noqa: E402


class PowerRatingsTest(unittest.TestCase):
    def test_fit_finds_the_teams_and_the_home_edge(self):
        true, d0, obs, tot = {'a': 6, 'b': 1, 'c': -2, 'd': -5}, date(2026, 11, 1), [], []
        T = {'a': 4, 'b': -4, 'c': 3, 'd': -3}
        for i in range(20):
            for x in true:
                for y in true:
                    if x != y:
                        obs.append((x, y, true[y] - true[x] + 2, d0 + timedelta(days=i), False))
                        tot.append((x, y, 220 + T[x] + T[y], d0 + timedelta(days=i)))
        r, edge = P.fit(obs, 21, d0 + timedelta(days=21))
        self.assertAlmostEqual(edge, 2, delta=0.1)
        for t in true:
            self.assertAlmostEqual(r[t], true[t], delta=0.4)
        x, avg = P.fit_total(tot, 21, d0 + timedelta(days=21))
        self.assertAlmostEqual(avg, 220, delta=0.1)
        self.assertAlmostEqual(x['a'], 4, delta=0.4)

    def test_every_sport_with_ratings_is_in_the_menu(self):
        self.assertEqual(set(P.CFG), set(sports.RATINGS_SPORTS))
        for k in P.CFG:
            self.assertIn('ratings', [s for s, _l, _p in sports.page_links(k)])

    def test_the_index_order(self):
        self.assertEqual(set(P.HUB_ORDER), set(P.KEYS))   # a new sport needs its spot
        docs = {k: d for k in P.KEYS for d in [P.load(k)] if d}
        at = [P.hub_page(docs, '').index(f'<a href="{P.path(k)}">{P.label(k)}</a>') for k in sorted(docs, key=lambda k: (P.over(docs[k]), P.HUB_ORDER.index(k)))]
        self.assertEqual(at, sorted(at))

    def test_ratings_add_up(self):
        for k in P.KEYS:
            doc = P.load(k)
            if not doc:
                continue
            T = doc['now']['teams']
            self.assertAlmostEqual(sum(x['power'] for x in T.values()) / len(T), 0, delta=0.05)   # 100 is the average team
            for x in T.values():
                self.assertAlmostEqual(x['off'] + x['def'], x['power'])
                self.assertAlmostEqual(x['off'] - x['def'], x['total'])
                mix = P.CFG[k].get('mix', 0.5)
                self.assertAlmostEqual(x['books'] * (1 - mix) + x['played'] * mix, x['power'])

    def test_pages(self):
        for rel, title, desc, build, _k in P.pages():
            body = build('../')
            self.assertLessEqual(len(desc), 165, rel)
            self.assertNotRegex(body, '[\u2013\u2014\u2212]')
            self.assertNotIn('RTYB', re.sub(r'<[^>]+>', ' ', re.sub(r'>RTYB</(?:th|b)>', '>', body)))   # only the matchups' column (Chris, Dec 31)
            self.assertNotIn('nan', re.sub(r'<[^>]+>', ' ', body))

    def test_a_game_stays_up_after_it_ends(self):
        # Chris, Dec 29: "the logic shouldn't take down the games after they start"
        from datetime import datetime, timezone
        for k in P.KEYS:
            doc = P.load(k)
            if not doc:
                continue
            d = doc['last']   # that night, just before midnight ET
            old = P.load(k, datetime(d.year, d.month, d.day, 23, 50, tzinfo=P.front.ET).astimezone(timezone.utc))
            if old:
                box = P.tonight(k, old, P.sport(k), '../')
                self.assertIn('<tr><th scope="row"><a ', box)   # still up
                self.assertNotIn('Final', box)   # Chris, Dec 31: no final score in the box
                self.assertLess(old['last'], d)   # and its result doesn't move the ratings until morning
            P._CACHE.clear()

    def test_a_point_here_is_a_point_on_the_line(self):
        # Chris, Dec 30: "our spreads look too small". This season's closing lines against each game's rating gap, near 1 to 1
        for k in ('nba', 'nfl'):
            doc = P.load(k)
            if not doc:
                continue
            xy = [(P.parts(doc['now'], g)['spread'], -ln) for g, ln, _tl, _sc, d in doc['games'] if (doc['last'] - d).days <= 14]
            slope = sum(x * y for x, y in xy) / sum(x * x for x, _ in xy)
            self.assertGreater(slope, 0.7, k)
            self.assertLess(slope, 1.3, k)

    def test_the_moneyline(self):
        # Chris, Dec 31: the gap, the chance to win, the price
        self.assertAlmostEqual(P.implied(-195), 0.661, places=3)
        self.assertAlmostEqual(P.implied(175), 0.364, places=3)
        self.assertEqual([P.fair(p) for p in (0.5, 0.6, 0.4)], ['Even', '-150', '+150'])
        for k in P.KEYS:
            self.assertAlmostEqual(P.chance(k, 0), 0.5)
            self.assertAlmostEqual(P.chance(k, 6) + P.chance(k, -6), 1)
            self.assertGreater(P.chance(k, 10), P.chance(k, 5))
        self.assertAlmostEqual(P.chance('nhl', 1), 0.51, places=3)   # a point is 1% in a close game
        self.assertLess(P.by_two('nhl', 0.65), 0.5)

    def test_every_page_teaches_the_moneyline(self):
        for k in P.KEYS:
            doc = P.load(k)
            if doc:
                body = P.sport_page(k, doc, '../../')
                self.assertIn('Chance to win', body)
                self.assertIn('Projected moneyline', body)
                for gone in ('We tested', 'lost money', 'coin flip', 'covered <span class="nw">'):   # Chris, Dec 31: no test records on these pages
                    self.assertNotIn(gone, body)
                self.assertNotIn('RTYB', body.split('<script')[0].replace('>RTYB</th>', '').replace('<b>RTYB</b>', ''))
                if 'pwr-day' in body:
                    self.assertIn('data-pwr-g="1"', body)   # Spread | Total on the day's matchups

    def test_how_a_total_is_made_adds_up(self):
        """Chris, Dec 31: the average game, plus or minus each team, on every sport's Totals view."""
        import re
        import power_ratings as P
        for key in P.KEYS:
            doc = P.load(key)
            if not doc:
                continue
            page = P.sport_page(key, doc, '../../')
            self.assertIn('How a Total (Over-Under) Is Made', page, key)
            m = re.search(r'The math:</b> <span class="nw">([\d.]+) ([+-]) ([\d.]+) ([+-]) ([\d.]+) = ([\d.]+)', page)
            a, s1, b, s2, c, out = m.groups()
            self.assertAlmostEqual(float(a) + float(s1 + b) + float(s2 + c), float(out), 1, key)
            self.assertIn('<th scope="col">Change</th>', page, key)

    def test_every_pro_team_and_the_college_top_25(self):
        """Chris, Dec 31: pros show every team on a computer; college 25, then 10 more, with a conference and a search; 10 games."""
        import re
        import power_ratings as P
        for key in P.KEYS:
            doc = P.load(key)
            if not doc:
                continue
            page = P.sport_page(key, doc, '../../')
            for tab in re.findall(r'<table class="pwr-tab.*?</table>', page, re.S):
                body = tab.split('<tbody>')[1]
                shown = len(re.findall(r'<tr(?! hidden)[^>]*><td class="pwr-n">', body))
                n = len(doc['now']['teams'])
                self.assertEqual(shown, 25 if key.startswith('ncaa') else n, key)
            self.assertEqual('data-pwr-conf' in page, key.startswith('ncaa'), key)
            self.assertEqual('data-pwr-ten' in page, key.startswith('ncaa'), key)

    def test_the_sport_page(self):
        for k in P.KEYS:
            doc = P.load(k)
            if not doc:
                continue
            body = P.sport_page(k, doc, '../../')
            for gone in ('Books early', 'Really played', 'always get it right', 'How do totals work'):   # Chris, Dec 30
                self.assertNotIn(gone, body)
            m = P.movers(k, doc, P.sport(k), '../../')
            if m:   # Current is the table's own number
                top = max((t for t in doc['weeks'][0][1] if t in doc['now']['teams']), key=lambda t: round(doc['now']['teams'][t]['power'], 1) - round(doc['weeks'][0][1][t]['power'], 1))
                self.assertIn(P.r100(doc['now']['teams'][top]['power']), m)

    def test_notes_are_for_real_teams(self):
        for k in P.KEYS:
            doc = P.load(k)
            import json
            p = os.path.join(P.NOTES, P.slug(k) + '.json')
            if doc and os.path.exists(p):
                with open(p, encoding='utf-8') as f:
                    for t, ns in json.load(f).items():
                        self.assertIn(t, doc['now']['teams'])
                        for n in ns:
                            date.fromisoformat(n['date'])
                            self.assertTrue(n['label'] and n['text'])


if __name__ == '__main__':
    unittest.main()
