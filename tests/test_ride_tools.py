"""Let It Ride, the Bet Size Simulator and Sudden Death (Chris, Dec 28): the math, the bracket and the pages."""
import json
import os
import re
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
import ride_tools as T  # noqa: E402
import sudden_death as S  # noqa: E402


def game(a, h, line=None, ml=None, **k):
    g = {'start': '2026-12-20T18:00Z', 'away': a, 'home': h, 'as': None, 'hs': None, 'state': 'pre', 'post': False, 'neutral': False,
         'note': None, 'fo': {'game': {'ats': {'home': {'line': line}}, 'ml': ml}}}
    g.update(k)
    return g


class RideTest(unittest.TestCase):
    ROWS = [['12/1', 'vs A', 1000, -1000], ['12/2', '@ B', 500, -1000], ['12/3', 'vs C', 0, 0], ['12/4', 'vs D', 1000, -1000],
            ['12/5', '@ E', -1000, 900], ['12/6', 'vs F', 1000, -1000], ['12/7', 'vs G', None, None], ['12/8', 'vs H', 1000, -1000]]

    def test_runs(self):
        r = T.runs(self.ROWS, 0)
        self.assertEqual([len(x[0]) for x in r], [3, 1, 1])   # a push doesn't end a run or add to it
        self.assertEqual(r[0][1][0], '12/5')
        self.assertEqual(r[1][1], 'gap')                      # a game with no price ends it
        self.assertIsNone(r[2][1])                            # still alive
        self.assertAlmostEqual(T.grown(r[0][0], 0), 600)

    def test_prices(self):
        self.assertAlmostEqual(S.payout(-200), 0.5)
        self.assertAlmostEqual(S.rolled([100, 150]), 500)
        self.assertEqual(T.as_price(3.5), '+250')
        self.assertEqual(T.as_price(1.5), '-200')
        self.assertLess(S.american(0.6), -150)                # the book's cut makes a favorite cost more
        self.assertGreater(S.american(0.2), 300)

    def test_every_bet_has_a_label_and_limit_slot(self):
        for key in T.SEGS:
            for s, mk, _b, lab in T.bets_of(key):
                self.assertTrue(lab)
                self.assertIsInstance(T.limit_of(key, s, mk), int)
        self.assertEqual(T.limit_of('nhl', '1p', 'tot'), 500)
        self.assertEqual(T.limit_of('nfl', '1q', 'tot'), 0)   # not posted: the page says it's our guess

    def test_champions_add_up(self):
        c = S.champions()
        paid = {k: (round(100 * (1 + v['future'] / 100)), round(S.rolled([g[2] for g in v['games']]))) for k, v in c.items()}
        self.assertEqual(paid, {'nfl': (450, 345), 'cfp': (400, 300), 'mm': (450, 459)})   # the FAQ quotes the Seahawks'
        html = T.champ_box('nfl', c['nfl'])
        self.assertIn('The future paid $105 more', html)
        self.assertIn('It was a wash', T.champ_box('mm', c['mm']))


class BracketTest(unittest.TestCase):
    def cfp(self, extra=()):
        q = 'College Football Playoff Quarterfinal'
        t = 'abcdefgh'
        g = [game(t[i], t[(i + 3) % 8], -3 + i) for i in range(8)]
        ml = {'away': 200, 'home': -240}
        g += [game('h', 'a', 7, ml, note=q, post=True, ar=8, hr=1), game('g', 'b', 7, ml, note=q, post=True, ar=7, hr=2),
              game('f', 'c', 7, ml, note=q, post=True, ar=6, hr=3), game('e', 'd', 7, ml, note=q, post=True, ar=5, hr=4)]
        return g + list(extra)

    def run_cfp(self, g):
        import datetime
        r = S.ratings(g, 2.5, datetime.date(2026, 12, 28))
        b = S.Bracket('cfp', r, g)
        return b, S.play_cfp(b, {'teams': {}}, g)

    def test_posted_price_wins(self):
        b, ids = self.run_cfp(self.cfp())
        self.assertEqual(len(ids), 8)
        rs = b.rounds('a', S.ROUNDS['cfp'], str, None)
        self.assertEqual(rs[0], ['Quarterfinal', -240, 'h', 1])
        self.assertEqual(len(rs), 3)

    def test_a_played_round_drops_out(self):
        g = self.cfp()
        g[8].update(state='final', **{'as': 10, 'hs': 30})
        b, _ = self.run_cfp(g)
        self.assertEqual([x[0] for x in b.rounds('a', S.ROUNDS['cfp'], str, None)], ['Semifinal', 'Title game'])
        self.assertEqual(b.rounds('h', S.ROUNDS['cfp'], str, None), [])   # knocked out

    def test_march_guess_steps_aside(self):
        g = [game('a', 'b', -3, note="NCAA Men's Basketball Championship - East Region - 1st Round")]
        self.assertEqual(S.play_mm(None, {'teams': {'a': {}, 'b': {}}}, g), [])


class PagesTest(unittest.TestCase):
    def test_titles_and_words(self):
        for rel, title, desc, _b in T.PAGES:
            with self.subTest(rel):
                self.assertTrue(110 <= len(desc) <= 165, len(desc))
                self.assertTrue(title.endswith('| Run To Your Bets'))
                self.assertNotIn('RTYB', title + desc)

    def test_systems(self):
        lose = [-1] * 6
        self.assertEqual(T.play(1, lose, roll=5000)[0], -630)
        self.assertEqual(T.play(2, lose, roll=5000)[0], -200)
        self.assertEqual(T.play(0, lose)[0], -60)
        self.assertAlmostEqual(T.play(1, [-1] * 4 + [100 / 110])[0], -4.5454, 2)     # the Martingale page's "still down about $5"
        self.assertAlmostEqual(T.play(2, [-1] * 5 + [100 / 110])[0], -47.27, 1)      # the Fibonacci page's $47
        self.assertAlmostEqual(T.play(3, [100 / 110] * 3)[0], 63.64, 1)              # the Paroli page's $64
        self.assertAlmostEqual(T.play(3, [100 / 110] * 2 + [-1])[0], -12.73, 1)      # and its $13
        self.assertEqual(T.play(1, [-1] * 9, roll=500), (-310, True))                # five losses, then $320 with $190 left

    def test_every_tool_has_a_card(self):
        rels = {r for _h, _l, g in T.HUB_GROUPS for r in g}
        self.assertEqual(rels, set(T.CARDS))
        self.assertTrue({p[0] for p in T.PAGES} - {T.HUB} <= rels)

    def test_no_book_is_named(self):   # Chris, Dec 28: "don't give attribution to anybody"
        names = ['betonline', 'draftkings', 'fanduel', 'betmgm', 'caesars', 'bovada', 'circa', 'betrivers', 'thescore', 'kalshi', 'polymarket', 'bet365']
        with open(T.CLIENT, encoding='utf-8') as f:
            text = f.read()
        kinds = S.all_built()
        text += T.ride_page('/') + T.sim_page('/') + T.hub_page('/') + ''.join(T.system_page(r, '/') for r in T.SYS) + (T.sudden_page('/') if kinds else '')
        for n in names:
            self.assertNotIn(n, text.lower())

    def test_guests_need_an_account_for_real_teams(self):
        with open(os.path.join(ROOT, 'config', 'access.json'), encoding='utf-8') as f:
            c = json.load(f)
        self.assertEqual(c['actions']['ride-real']['need'], 'free')
        self.assertIn(c['actions']['ride-real']['copy'], c['copy'])
        with open(T.CLIENT, encoding='utf-8') as f:
            js = f.read()
        self.assertIn('data-lr-real', js)
        self.assertIsNone(re.search('[\u2013\u2014\u2212]', js))


class WordsTest(unittest.TestCase):
    def test_nothing_dies_on_the_site(self):
        """Chris, Dec 31: "get died off the site": a streak ended or is active."""
        import glob
        root = os.path.join(os.path.dirname(__file__), '..')
        fs = ['scripts/ride_client.js', 'scripts/power_client.js', 'assets/sport.js', 'content/rtyb101.json', 'content/definitions.json']
        fs += [os.path.relpath(f, root) for g in ('content/betting-guides/*.md', 'content/seo/*.md', 'content/recaps/*/*/*.json') for f in glob.glob(os.path.join(root, g))]
        for f in fs:
            with open(os.path.join(root, f), encoding='utf-8') as h:
                body = h.read().replace('R.died', '').replace('var died', '').replace('(died ?', '').replace("+ died +", '')
            self.assertNotRegex(body, r'(?i)\bdied\b|still alive', f)

    def test_only_the_footer_has_the_gambling_line(self):
        """Chris, Dec 31: "take it off all the pages": the footer, the Terms section and the emails keep it."""
        import glob
        import nav
        self.assertIn('1-800-GAMBLER', nav.footer())
        root = os.path.join(os.path.dirname(__file__), '..')
        for f in glob.glob(os.path.join(root, 'content', '**', '*.md'), recursive=True) + glob.glob(os.path.join(root, 'scripts', '*.py')):
            if os.path.basename(f) in ('nav.py', 'seo.py', 'daily_content.py'):
                continue
            with open(f, encoding='utf-8') as h:
                self.assertNotIn('1-800-GAMBLER', h.read(), f)

    def test_the_tools_leave_21_to_the_footer(self):
        for rel, _t, _d, build in T.PAGES:
            self.assertNotIn('GAMBLER', build('../../'), rel)


if __name__ == '__main__':
    unittest.main()
