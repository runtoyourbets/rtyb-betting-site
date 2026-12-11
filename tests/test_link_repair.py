"""check_links --repair (Dec 11): a page with a broken link is held back, the rest publish."""
import os
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'scripts'))
import check_links  # noqa: E402


def write(root, rel, text):
    os.makedirs(os.path.dirname(os.path.join(root, rel)), exist_ok=True)
    with open(os.path.join(root, rel), 'w') as f:
        f.write(text)


class Repair(unittest.TestCase):
    def test_holds_back_broken_pages(self):
        with tempfile.TemporaryDirectory() as root:
            git = lambda *a: subprocess.run(['git', *a], cwd=root, check=True, capture_output=True)
            git('init', '-q'); git('config', 'user.email', 't@t'); git('config', 'user.name', 't')
            write(root, 'index.html', '<a href="a/">A</a>')
            write(root, 'a/index.html', 'old A')
            git('add', '-A'); git('commit', '-qm', 'one')
            # this run: A changes and links to a missing page; a new page B links to a missing page; home is fine
            write(root, 'a/index.html', 'new A <a href="../missing/">x</a>')
            write(root, 'b/index.html', '<a href="../gone/">y</a>')
            write(root, 'index.html', '<a href="a/">A</a> updated')
            git('add', '-A')
            old = check_links.ROOT
            check_links.ROOT = root
            try:
                held, first, bad = check_links.repair()
            finally:
                check_links.ROOT = old
            self.assertEqual(len(first), 2)
            self.assertEqual(bad, [])
            self.assertEqual(open(os.path.join(root, 'a/index.html')).read(), 'old A')
            self.assertFalse(os.path.exists(os.path.join(root, 'b/index.html')))
            self.assertIn('updated', open(os.path.join(root, 'index.html')).read())


if __name__ == '__main__':
    unittest.main()
