"""llms.txt (Chris, Dec 14; scripts/llms.py): the site map for AI search tools."""
import os
import re
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
import llms  # noqa: E402


class LlmsTest(unittest.TestCase):
    def test_format_and_links(self):
        t = llms.text('https://runtoyourbets.com/')
        self.assertTrue(t.startswith('# Run To Your Bets\n\n> '))
        self.assertNotRegex(t, '[–—−]')
        self.assertNotIn('RTYB', t)
        for u in re.findall(r'\]\(https://runtoyourbets\.com/([^)]*)\)', t):
            if u.startswith('best-bets/') and u.count('/') > 2:
                continue   # an article written by this build
            self.assertTrue(os.path.exists(os.path.join(ROOT, u, 'index.html')) or os.path.exists(os.path.join(ROOT, u)), u)

    def test_written_by_the_build(self):
        src = open(os.path.join(ROOT, 'scripts', 'seo.py'), encoding='utf-8').read()
        self.assertIn('llms.write(base)', src)


if __name__ == '__main__':
    unittest.main()
