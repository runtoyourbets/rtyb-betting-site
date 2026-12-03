"""/register/ and /pricing/ (Chris, Dec 2): plan names and prices from
config/access.json "plans", every sign-up and Premium link routed there."""
import os
import re
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'scripts'))
import access  # noqa: E402
import plans_pages as P  # noqa: E402


def visible(h):
    h = re.sub(r'<script.*?</script>', '', h, flags=re.S)
    return re.sub(r'<[^>]+>', ' ', h)


class PlansPagesTest(unittest.TestCase):
    def test_routes_are_the_pages(self):
        R = access.config()['routes']
        self.assertEqual((R['register'], R['pricing']), ('register/', 'pricing/'))
        js = access.script()
        self.assertIn("'?next=' + encodeURIComponent(location.pathname)", js)
        self.assertIn("return 'plans'", js)

    def test_prices_come_from_the_config(self):
        c = access.config()['plans']
        h = P.pricing_body()
        self.assertIn(P.money(c['monthly']['price']), h)
        self.assertIn(P.money(c['yearly']['price']), h)
        self.assertIn(P.money(c['yearly']['price'] / 12) + '/month', h)
        self.assertIn(c['yearly']['badge'], h)

    def test_register_has_one_price_a_link(self):
        h = P.register_body()
        self.assertEqual(len(re.findall(r'\$\d', h)), 1)
        self.assertRegex(h, r'(?s)<a class="pl-up" href="\.\./pricing/"[^>]*>.*\$9\.99/mo')
        for f in ('plEmail', 'plPass'):
            self.assertIn(f'<label class="pl-l" for="{f}">', h)
        self.assertNotIn('Google', h)   # not built yet: hidden

    def test_table_rows_and_marks(self):
        h = P.pricing_body()
        self.assertEqual(h.count('<tr><th scope="row">'), 11)
        self.assertEqual(h.count('class="pl-no"'), 5)
        self.assertIn('class="pl-tbl-wrap"', h)
        self.assertEqual(len(re.findall(r'<details class="pl-q"', h)), 5)
        self.assertEqual(len(re.findall(r'<details class="pl-q" open>', h)), 1)

    def test_names_and_hyphens(self):
        # /register/ says the full name; /pricing/ says RTYB (Chris, Dec 2)
        self.assertNotIn('RTYB', visible(P.register_body()))
        pr = visible(P.pricing_body())
        for s in ('RTYB Premium', 'RTYB Newsletter', 'Does RTYB take bets?', 'No. RTYB is information only.'):
            self.assertIn(s, pr)
        self.assertNotIn('Run To Your Bets', pr)
        for title, desc, _, _ in P.PAGES.values():
            self.assertNotIn('RTYB', title + desc)
        for body in (P.register_body(), P.pricing_body()):
            self.assertNotRegex(body, '[–—−]')

    def test_the_password_is_never_kept(self):
        js = P.plans_js()
        self.assertIn("A.setState('free', document.getElementById('plEmail').value.trim())", js)
        self.assertNotRegex(js, r"setState\([^)]*plPass")


if __name__ == '__main__':
    unittest.main()
