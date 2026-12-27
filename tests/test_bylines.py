"""Best Bets bylines (Chris, Dec 27): from Dec 28 the writers rotate, one per article for good; older articles keep theirs."""
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
import best_bets as bb  # noqa: E402
import recaps  # noqa: E402


class Bylines(unittest.TestCase):
    def test_rotation(self):
        for sport, who in bb.ROTATE.items():
            got = {bb.author_of({'id': f'{sport}-2026-12-28-a{i}-vs-b', 'sport': sport, 'date': '2026-12-28'}) for i in range(80)}
            self.assertEqual(got, set(who), sport)

    def test_fixed_and_own_author_wins(self):
        a = {'id': 'nhl-2027-01-02-x-vs-y', 'sport': 'nhl', 'date': '2027-01-02'}
        self.assertEqual({bb.author_of(a) for _ in range(5)}, {bb.author_of(a)})
        self.assertEqual(bb.author_of(dict(a, author='staff')), 'staff')

    def test_older_articles_keep_their_writer(self):
        self.assertEqual(bb.author_of({'id': 'x', 'sport': 'nba', 'date': '2026-12-27'}), 'cd')
        self.assertEqual(bb.author_of({'id': 'x', 'sport': 'ncaab', 'date': '2026-12-27'}), 'dj')

    def test_every_writer_has_a_page(self):
        for k in ('cd', 'dj', 'tom'):
            self.assertIn(k, bb.ABOUT)
            self.assertEqual(recaps.AUTHORS[k][1], bb.AUTHORS[k]['dir'])


    def test_recaps_are_toms(self):
        for d in recaps.docs(live_only=False):
            self.assertEqual(d.get('author'), 'tom', d.get('headline'))
        self.assertIn('Betting Recaps', bb.author_recaps('tom', '../../'))


if __name__ == '__main__':
    unittest.main()
