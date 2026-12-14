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
        # Continue with Google (Dec 4) on Register and Sign in; Apple not yet
        for page in (h, P.login_body()):
            self.assertIn('data-pl-oauth="google"', page)
            self.assertNotIn('Apple', page)
        self.assertIn('sb.auth.signInWithOAuth({ provider:', P.plans_js())
        # an email that already has an account says so (Supabase hides it: no identities)
        self.assertIn('id="plExists"', h)
        self.assertIn('!r.data.user.identities.length', P.plans_js())

    def test_table_rows_and_marks(self):
        h = P.pricing_body()
        self.assertEqual(h.count('<tr><th scope="row">'), 11)
        self.assertEqual(h.count('class="pl-no"'), 1)   # Dec 14: only Past seasons is a dash; text cells say what each plan gets
        self.assertIn('Picks &amp; Parlays', h)
        self.assertEqual(h.count('pl-c-txt'), 10)
        self.assertIn('class="pl-tbl-wrap"', h)
        self.assertEqual(len(re.findall(r'<details class="pl-q"', h)), 5)
        self.assertEqual(len(re.findall(r'<details class="pl-q" open>', h)), 1)

    def test_names_and_hyphens(self):
        # the page bodies say RTYB (Chris, Dec 2)
        self.assertIn('The Running Tab newsletter', visible(P.register_body()))
        pr = visible(P.pricing_body())
        for s in ('RTYB Premium', 'The Running Tab newsletter', 'Does RTYB take bets?', 'No. RTYB is information only.'):
            self.assertIn(s, pr)
        self.assertNotIn('Run To Your Bets', pr)
        for title, desc, _, _ in P.PAGES.values():
            self.assertNotIn('RTYB', title + desc)
        for body in (P.register_body(), P.pricing_body()):
            self.assertNotRegex(body, '[–—−]')

    def test_the_password_is_never_kept(self):
        # the password goes to Supabase Auth only (Dec 3): never into the site's account or storage
        js = P.plans_js()
        self.assertIn('sb.auth.signUp({ email: email, password: pass', js)
        self.assertIn('sb.auth.signInWithPassword({ email: email, password: pass })', js)
        self.assertNotRegex(js, r"setState\([^)]*(plPass|pass\b)")
        self.assertNotRegex(js, r"(localStorage|sessionStorage)\.setItem\([^)]*pass")

    def test_login_page_and_route(self):
        self.assertEqual(access.config()['routes']['login'], 'login/')
        h = P.login_body()
        self.assertIn('id="plLogin"', h)
        self.assertIn('autocomplete="current-password"', h)
        self.assertIn('href="../login/" data-pl-next>Sign in</a>', P.register_body())

    def test_account_page(self):
        h = P.account_body()
        for i in ('acEmail', 'acTag', 'acAmt', 'acRenew', 'billing', 'acPortal', 'acCancel', 'acSwitch', 'acGo',
                  'acPass', 'acOut'):
            self.assertIn(f'id="{i}"', h)
        self.assertNotIn('acState', h)   # no state on the profile (Chris, Dec 4)
        self.assertIn('data-flow="cancel"', h)
        self.assertIn('data-flow="switch"', h)
        self.assertIn(P.BILLING_PORTAL, h)
        self.assertIn('account', P.PAGES)
        js = P.plans_js()
        self.assertIn("'?prefilled_email=' + encodeURIComponent(email)", js)
        for i in ('acNameEdit', 'acPassEdit', 'acMailEdit', 'acNameBox', 'acPassBox', 'acMailBox'):   # Name and Password open in place
            self.assertIn(f'id="{i}"', h)
        self.assertIn('sb.auth.updateUser({ password: pw.value })', js)
        # cancel / switch / payment open Stripe for this member through the Worker, with the member's own token
        self.assertIn("worker('/account/portal'", js)
        self.assertIn("'Authorization': 'Bearer ' + token", js)
        self.assertNotIn('state:', js)
        self.assertIn("sb.auth.updateUser({ email: ne }", js)   # email changes through Supabase's confirm link

    def test_checkout_carries_the_member(self):
        js = P.plans_js()
        self.assertIn("'&client_reference_id=' + encodeURIComponent(member.user.id)", js)
        self.assertNotIn("A.setState('premium')", js)
        # one plan at a time: the profile is checked before a second checkout (Dec 4)
        self.assertIn("status('You already have Premium'", js)   # Premium only from the member's profile (the Worker's Stripe check)


if __name__ == '__main__':
    unittest.main()


class DeviceLimitTest(unittest.TestCase):
    """2 devices per account (Dec 4): every page checks in with the Worker; a bumped device signs out."""

    def test_access_checks_in(self):
        import access
        js = access.script()
        self.assertIn("'/account/device'", js)
        self.assertIn('fresh: !known', js)
        self.assertIn('bumpedNote()', js)

    def test_worker_route_and_table(self):
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        w = open(os.path.join(root, 'worker', 'rtyb-admin-worker.js')).read()
        self.assertIn('path === "/account/device"', w)
        self.assertIn('DEVICE_LIMIT', w)
        sql = open(os.path.join(root, 'supabase', 'device_sessions.sql')).read()
        self.assertIn('enable row level security', sql)
