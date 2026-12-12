"""Premium lockdown, stage 1 (Chris, Dec 11): a matchup page's Premium cards leave the page."""
import json
import os
import re
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'scripts'))
import premium  # noqa: E402

TEAM = '<a class="gm-team" href="../t/"><span class="mx-tcode">{c}</span></a>'


def tt(i):
    return (f'<div class="tr-card tt-card" data-seg="game" data-mk="total" data-b="lockdown" data-s="" data-w="last10" '
            f'data-side="home" data-u="{i}.5" data-r="0.{i}"><div class="tr-top">{TEAM.format(c="DET")}'
            f'<span class="tt-split">Last 10</span></div><div class="tr-rec"><span class="tt-mkt">Game Total</span> '
            f'<span class="tr-pr">SECRET{i}% (8-2)</span></div><div class="tr-rows"><div class="tr-row">'
            f'<span class="tr-time">7:00 PM ET</span><span class="tr-match">NYR @ DET</span>'
            f'<span class="tr-bet">Under <span class="tr-num">SECRETBET{i}</span></span></div></div></div>')


def stk(i):
    return f'<li class="mx-stk"><span class="sk-len heat heat-1">{i}</span>{TEAM.format(c="NYR")}<span class="mx-stk-w">SECRETSTK{i} straight</span></li>'


PAGE = ('<section class="mx-sec" id="mx-streaks"><div class="mx-card"><div data-mx-pane="stk:NYR"><ul class="mx-list">'
        + ''.join(stk(i) for i in range(5)) + '</ul></div><div data-mx-pane="stk:DET" hidden><ul class="mx-list">'
        + ''.join(stk(i) for i in range(5, 7)) + '</ul></div></div></section>'
        '<section class="mx-sec" id="mx-trends"><div class="tt-box"><div class="tr-cards tt-cards">'
        + ''.join(tt(i) for i in range(6)) + '</div><p class="tt-none" hidden>None</p></div></section>'
        '<section class="mx-sec" id="mx-logs"><ul class="mx-list"><li>open log row</li></ul></section>')


class SplitTest(unittest.TestCase):
    def setUp(self):
        self.pub, self.items = premium.split_h2h(PAGE)

    def test_free_cards_stay(self):
        # the first 3 of each kind on the page (config/access.json: Free 3 a page)
        for i in range(3):
            self.assertIn(f'SECRETSTK{i} ', self.pub)
            self.assertIn(f'SECRET{i}%', self.pub)

    def test_premium_cards_leave(self):
        for i in range(3, 7):
            self.assertNotIn(f'SECRETSTK{i} ', self.pub)
        for i in range(3, 6):
            self.assertNotIn(f'SECRET{i}%', self.pub)
            self.assertNotIn(f'SECRETBET{i}', self.pub)
            self.assertNotIn(f'data-u="{i}.5"', self.pub)   # no rate or units for sorting either
        self.assertEqual(len(self.items), 4 + 3)
        self.assertEqual(self.pub.count('data-pv="'), 7)

    def test_stub_keeps_filters_and_public_facts(self):
        stub = re.search(r'<div class="tr-card tt-card"[^>]*data-pv="[^"]+">.*?</div></div></div>', self.pub).group(0)
        for want in ('data-seg="game"', 'data-mk="total"', 'data-b="lockdown"', 'data-side="home"',
                     'Game Total', '7:00 PM ET', 'NYR @ DET', 'DET'):
            self.assertIn(want, stub)

    def test_every_stand_in_has_its_card(self):
        for pv in re.findall(r'data-pv="([0-9a-f]+)"', self.pub):
            self.assertIn(pv, self.items)

    def test_other_sections_untouched(self):
        self.assertIn('<li>open log row</li>', self.pub)

    def test_bundle_ok(self):
        with tempfile.TemporaryDirectory() as tmp:
            old = premium.OUT
            premium.OUT = tmp
            try:
                self.assertFalse(premium.bundle_ok('nhl/matchups', 'a-vs-b', self.pub))
                premium.write_bundle('nhl/matchups', 'a-vs-b', self.items)
                self.assertTrue(premium.bundle_ok('nhl/matchups', 'a-vs-b', self.pub))
                with open(premium.bundle_path('nhl/matchups', 'a-vs-b')) as f:
                    self.assertEqual(json.load(f)['items'], self.items)
                self.assertTrue(premium.bundle_ok('nhl/matchups', 'a-vs-b', '<p>no premium</p>'))
                premium.write_bundle('nhl/matchups', 'a-vs-b', {})
                self.assertFalse(os.path.exists(premium.bundle_path('nhl/matchups', 'a-vs-b')))
            finally:
                premium.OUT = old


if __name__ == '__main__':
    unittest.main()


class TeamSplitTest(unittest.TestCase):
    """Stage 3 (Dec 11): a team page's Premium streaks and Team Trends leave the page too."""
    def test_team_lists(self):
        page = ('<section class="mx-sec" id="tp-streaks"><div class="mx-card"><ul class="mx-list">'
                + ''.join(stk(i) for i in range(5)) + '</ul></div><div class="tt-box"><div class="tr-cards tt-cards">'
                + ''.join(tt(i) for i in range(5)) + '</div></div></section>')
        pub, items = premium.split_team(page)
        self.assertEqual(len(items), 2 + 2)
        self.assertNotIn('SECRETSTK4 ', pub)
        self.assertNotIn('SECRET4%', pub)
        self.assertIn('SECRET2%', pub)


class TrendsJsonTest(unittest.TestCase):
    """League Trends (Dec 11): the public trends.json keeps each slate's free cards whole."""

    def test_free_cards_whole_rest_stubbed(self):
        import trends
        cards = [{'id': f'a{i}', 'seg': '1q', 'mk': 'ats', 'tag': '1Q Spread', 'title': f'T{i}', 'w': 30 + i, 'l': 20,
                  'rate': 0.55 + i / 100, 'units': i, 'games': [{'id': 1, 'side': 'home', 'label': 'x'}]} for i in range(6)]
        pub = trends.public_doc({'slates': {'2026-12-11': {'cards': cards}}}, False, free=3)
        out = pub['slates']['2026-12-11']['cards']
        whole = [c for c in out if not c.get('pv')]
        self.assertEqual(sorted(c['id'] for c in whole), ['a3', 'a4', 'a5'])   # the 3 best rates
        for c in out:
            if c.get('pv'):
                self.assertNotIn('title', c)
                self.assertNotIn('rate', c)
                self.assertNotIn('id', c)
                self.assertEqual(c['games'], [{'id': 1, 'side': 'home'}])

    def test_college_skips_moneyline(self):
        import trends
        cards = [{'id': 'ml', 'mk': 'ml', 'rate': 0.9}, {'id': 'ats', 'mk': 'ats', 'rate': 0.6}]
        out = trends.public_doc({'slates': {'k': {'cards': cards}}}, True, free=1)['slates']['k']['cards']
        self.assertTrue(out[0].get('pv'))
        self.assertEqual(out[1]['id'], 'ats')


class StreaksJsonTest(unittest.TestCase):
    """Streaks (Dec 11): the public streaks.json keeps what the page opens free."""

    def test_split(self):
        import streaks
        S = lambda t, n, v='all', k='1q': {'t': t, 'k': k, 'm': 'tot', 'kd': 'O', 'n': n, 'v': v}
        doc = {'tonight': {'games': [{'id': 'g', 'start': 'x', 's': [S('A', 9), S('B', 8), S('C', 7), S('D', 6), S('E', 5)]}]},
               'running': [S('A', 9), S('B', 8), S('C', 7), S('D', 6), S('F', 3, 'home')],
               'next': {'A': {}, 'F': {}},
               'records': [{'label': '2026-27', 'list': {'1q|tot|all': [{'t': 'A', 'n': 9, 'b': '2026-12-01'}, {'t': 'B', 'n': 8, 'b': '2026-12-01'},
                                                                       {'t': 'C', 'n': 7, 'b': '2026-12-01'}, {'t': 'D', 'n': 6, 'b': '2026-12-01'}]}}],
               'ended': {'label': 'x', 'list': [S('Z', 5)]}, 'rolls': {'running': []}}
        pub = streaks.public_doc(doc, free={'inplay': 3, 'running': 3, 'longest': 3})
        tn = pub['tonight']['games'][0]['s']
        self.assertEqual([s.get('t') for s in tn], ['A', 'B', 'C', None, None])
        self.assertNotIn('kd', tn[3])
        self.assertEqual([s.get('t') for s in pub['running']], ['A', 'B', 'C', None, None])
        self.assertEqual(set(pub['next']), {'A'})
        self.assertEqual([r.get('t') for r in pub['records'][0]['list']['1q|tot|all']], ['A', 'B', 'C', None])
        self.assertEqual(pub['ended']['list'], [])
        self.assertNotIn('rolls', pub)
        self.assertEqual(doc['running'][3]['t'], 'D')   # the whole doc is untouched


class RenderCtxTest(unittest.TestCase):
    """The build-time renderers read the whole trends / streaks files, never the public stand-ins (Dec 11)."""

    def test_reads_premium_first(self):
        src = open(os.path.join(premium.ROOT, 'scripts', 'render_ctx.js'), encoding='utf-8').read()
        for f in ('streaks.json', 'trends.json'):
            self.assertIn(f"path.join(ROOT, 'premium', input.slug, '{f}')", src)


class PublicFallbackTest(unittest.TestCase):
    """With only the public trends.json (no private checkout), the build sees no stand-ins (Dec 11)."""

    def test_drop_stubs(self):
        import trends
        doc = {'slates': {'d': {'cards': [{'id': 'a', 'title': 'T'}, {'pv': 2, 'seg': '1p'}]}}}
        self.assertEqual(trends.drop_stubs(doc)['slates']['d']['cards'], [{'id': 'a', 'title': 'T'}])
