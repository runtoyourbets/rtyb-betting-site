"""Right side or wrong side with 2:00 left (Chris, Jan 2): last night's two games."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'scripts'))
import late_grade as L  # noqa: E402


class Late(unittest.TestCase):
    NBA, NCAAB = [(9.0, 4.3, 4.0)] * 4, [(9.8, 3.9, 4), (12.2, 4.3, 4), (13.2, 4.2, 4), (8.1, 2.6, 4)]

    def test_magic_pistons(self):   # Over 103.5: 97 in the half with 2:00 left, finished on 104
        g = L.grade({'market': 'over', 'side': 'over', 'line': 103.5}, {'t2': 104, 'tt': 223, 'm2': 0, 'hm': 15}, (102, 114), self.NBA)
        self.assertEqual(g['g'], 'right')
        self.assertIn('97 points. It needed 7+ more', g['t'])
        self.assertIn('They scored 7.', g['t'])

    def test_radford(self):   # Under 73.5: 66 already, 13 is normal once they start fouling
        g = L.grade({'market': 'under', 'side': 'under', 'line': 73.5}, {'t2': 81, 'tt': 146, 'm2': 0, 'hm': 8}, (59, 72), self.NCAAB)
        self.assertEqual(g['g'], 'wrong')
        self.assertIn('It could take 7 more, and about 13 is normal in a 9 to 14 point game. They scored 15.', g['t'])

    def test_sides(self):
        r = {'t2': 100, 'tt': 200, 'm2': 4, 'hm': 10}   # home led by 6 at the half, won by 10
        home = L.grade({'market': 'side', 'side': 'home', 'line': -1.5}, r, (90, 102), self.NBA)   # +6 in the half with 2:00 left
        away = L.grade({'market': 'side', 'side': 'away', 'line': 1.5}, r, (90, 102), self.NBA)
        self.assertEqual((home['g'], away['g'], round(home['p'] + away['p'], 1)), ('right', 'wrong', 1.0))
        self.assertIn('covering by 4.5', home['t'])


if __name__ == '__main__':
    unittest.main()
