"""The Running Tab for members (Chris, Dec 15): opt-in at sign-up, the Worker's /news/join."""
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
import access  # noqa: E402
import plans_pages  # noqa: E402


class News(unittest.TestCase):
    def test_bundled(self):
        self.assertIn('window.RTYBNews', access.script())

    def test_register_box_ticked(self):
        h = plans_pages.register_body() if hasattr(plans_pages, 'register_body') else open(os.path.join(ROOT, 'scripts', 'plans_pages.py')).read()
        self.assertIn('id="plNews" checked', h)

    def test_signup_saves_choice(self):
        src = open(os.path.join(ROOT, 'scripts', 'plans_pages.py'), encoding='utf-8').read()
        self.assertIn("rtyb_news: (document.getElementById('plNews') || {}).checked ? 'want' : 'no'", src)

    def test_worker_uses_sign_in_email_only(self):
        w = open(os.path.join(ROOT, 'worker', 'rtyb-admin-worker.js'), encoding='utf-8').read()
        self.assertIn('/news/join', w)
        self.assertIn('email: user.email', w)
        self.assertNotIn('email: body.email', w)


if __name__ == '__main__':
    unittest.main()
