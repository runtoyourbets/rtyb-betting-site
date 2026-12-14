"""
Stats · Combos (Chris, Dec 5): Pairings | Sides | Totals, All Games | Teams.
Spread for the spread sports, the moneyline for NHL and MLB (a Tied row);
the chains follow 1Q + 1H + Game, NCAAB 1H + Game, NHL 1P + Game, MLB F5 + Game.
Free for now; no "playing next" tags; college 50 at a time with a conference filter.
"""
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
import build_site  # noqa: E402
import sports  # noqa: E402

JS = open(os.path.join(ROOT, 'assets', 'sport.js'), encoding='utf-8').read()


class CombosTest(unittest.TestCase):
    def test_every_sport_has_the_page_and_a_tab(self):
        for sp in sports.SPORTS:
            with self.subTest(sp['key']):
                self.assertIn('combos', [x[0] for x in build_site.stats_pages(sp)])
                self.assertIn(f'href="/{sp["slug"]}/stats/combos/"', build_site.stats_tabs_html(sp, 'stats'))
                self.assertTrue(os.path.exists(os.path.join(ROOT, 'content', 'seo', f'{sp["slug"]}__stats__combos.md')))

    def test_title(self):
        self.assertEqual(sports.h1('nfl', 'combos'), 'NFL First Quarter & First Half Combos')

    def test_the_page_draws_from_the_sport_data(self):
        self.assertIn("else if (SECTION === 'combos') { renderCombos(); spMount(renderCombos); }", JS)   # the season picker (Dec 6)
        self.assertIn("'days', 'combos', 'edges'", JS)   # NHL reads sport.json
        self.assertIn("var want = D.sport === 'nhl' ? ['1p', 'game'] : D.sport === 'mlb' ? ['f5', 'game'] : ['1q', '1h', 'game'];", JS)
        self.assertIn("if (gameOnly()) return ['game'];", JS)   # College Baseball (Chris, Dec 10): the game's Pairings

    def test_views_and_names(self):
        self.assertIn("[['pairings', 'Pairings'], ['sides', 'Sides'], ['totals', 'Totals']]", JS)
        self.assertIn("[['all', 'All Games'], ['teams', 'Teams']].concat(chainView ? [['leaders', 'Leaders']] : [])", JS)
        self.assertIn("[['ml', 'Moneyline'], ['ats', spreadWord()]]", JS)   # College Baseball's side pill
        for name in ('Boat Racers', 'Getting Run', 'Fast Lane', 'Slow Lane', 'Wire to Wire'):
            self.assertIn(name, JS)
        self.assertIn("rows: tied ? ['Fav', 'Dog', 'Tied'] : ['Fav', 'Dog']", JS)   # moneyline ties

    def test_college_paging_and_no_next_game_tags(self):
        self.assertIn('var CB_PAGE = 50;', JS)
        self.assertIn('data-cb-more', JS)
        start, end = JS.index('var CB_PAGE'), JS.index('function renderSplits')
        block = JS[start:end]
        self.assertIn('confSel(', block)
        self.assertNotIn('dw-tag', block)       # no Today / playing next tags (Chris, Dec 5)
        self.assertNotIn('premiumLocked', block)   # free for now


if __name__ == '__main__':
    unittest.main()


class CombosPhoneTest(unittest.TestCase):
    def test_teams_never_scroll_sideways_on_phones(self):
        css = open(os.path.join(ROOT, 'template.html'), encoding='utf-8').read()
        self.assertIn('Teams on phones (Chris, Dec 5: never scroll sideways)', css)
        self.assertIn('.cb-ttable tbody tr { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr));', css)
        self.assertIn("short: a2[0] + '-' + a2[1]", JS)   # W-O, W-U... on phones (Chris, Dec 10)


class CombosHelpTest(unittest.TestCase):
    def test_every_view_explains_itself(self):
        self.assertIn('function cbHelp(k, P)', JS)
        self.assertIn('Every game lands in one box.', JS)
        self.assertIn('Did the early total hold?', JS)
        # Chris, Dec 13: no last 4 weeks; every-segment counts, a key for the Teams columns, colored cells
        self.assertNotIn('The last 4 weeks', JS)
        self.assertIn('function cbEvery(chains, sides)', JS)
        self.assertIn('Boat Race', JS)
        self.assertIn('function cbKey(p)', JS)
        self.assertIn('var CB_TONE = 0.10', JS)


class CombosSortTest(unittest.TestCase):
    """Chris, Dec 10: every Teams table sorts, GP first; Won-Over...; 1H Over-Game Over and the Trifecta."""
    def test_sorting_and_columns(self):
        self.assertIn('data-cb-sort', JS)
        self.assertIn('id="cbSortSel"', JS)
        self.assertIn("function cbGp(get) { return { id: 'gp', h: 'GP'", JS)
        self.assertIn("' Trifecta'", JS)
        self.assertIn("'-Game ' + w", JS)
        self.assertIn("(p === 'w' ? 'Boat Race' : 'Getting Run')", JS)
