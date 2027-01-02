"""Right side or wrong side with 2:00 left (Chris, Jan 2): last night's two games."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'scripts'))
import late_grade as L  # noqa: E402
import second_half_facts as F  # noqa: E402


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


SIDE = {'2294': 'away', '87': 'home'}


def play(per, kind, text='', yte=50, team='87', score=(21, 28), pts=False, yds=0):
    return {'period': {'number': per}, 'type': {'text': kind}, 'text': text, 'start': {'yardsToEndzone': yte, 'team': {'id': team}}, 'awayScore': score[0],
            'homeScore': score[1], 'scoringPlay': pts, 'statYardage': yds}


class Notes(unittest.TestCase):
    def football(self):   # the shapes ESPN sent for Iowa-Notre Dame, Jan 1
        d = lambda res, *p, t='87': {'team': {'id': t}, 'result': res, 'plays': list(p)}   # noqa: E731
        return F.facts('ncaaf', {'drives': {'previous': [
            d('FUMBLE', play(1, 'Rush', yte=5, score=(0, 0))), d('TD', play(2, 'Rushing Touchdown', pts=True, score=(14, 21), yds=67)),
            d('INT TD', play(3, 'Interception Return Touchdown', yte=74, score=(21, 21), pts=True, yds=27)),
            d('TD', play(3, 'Passing Touchdown', pts=True, yds=75)),
            d('FUMBLE', play(4, 'Rush', yte=19), play(4, 'Fumble Recovery (Opponent)', yte=18), play(4, 'Official Timeout', yte=0, team='2294')),
            d('DOWNS', play(4, 'Rush', yte=44, team='2294'), play(4, 'Official Timeout', yte=0), t='2294'),
            d('FG', play(4, 'Penalty', 'caught at IOWA13, for 14 yards to the IOWA00 TOUCHDOWN nullified by penalty'), play(4, 'Field Goal Good', pts=True, score=(21, 31)))]}}, SIDE)

    def test_football(self):
        ev = self.football()['ev']
        self.assertEqual(ev, [['ret', 'away', 0], ['give', 'home', 0], ['big', 'home', 75], ['give', 'home', 18], ['downs', 'away', 0], ['off', 'home', 0]])
        n = F.notes({'ev': ev}, {'market': 'over', 'side': 'over', 'sport': 'ncaaf'}, {'away': 'Iowa', 'home': 'Notre Dame'})
        self.assertEqual(n, [[1, 'Iowa scored on a return or a turnover'], [-1, 'Notre Dame got inside the 20 once and came away with nothing (a turnover)'],
                             [-1, 'Notre Dame had a touchdown called back'], [1, 'Notre Dame scored from 75 yards out']])
        side = F.notes({'ev': ev}, {'market': 'side', 'side': 'home', 'sport': 'ncaaf'}, {'away': 'Iowa', 'home': 'Notre Dame'})
        self.assertIn([-1, 'Notre Dame turned it over 2 times'], side)

    def test_basketball(self):
        def p(per, clock, kind, made, team, v=2):
            return {'period': {'number': per}, 'clock': {'displayValue': clock}, 'type': {'text': kind}, 'text': '', 'team': {'id': team}, 'shootingPlay': True,
                    'scoringPlay': made, 'scoreValue': v}
        plays = [p(1, '5:00', 'JumpShot', True, '87')] * 9 + [p(2, '9:00', 'LayUpShot', i < 14, '87') for i in range(21)] + \
                [p(2, '8:00', 'JumpShot', i < 1, '2294', 3) for i in range(20)] + [p(2, '0:38.5', 'MadeFreeThrow', i < 6, '87', 1) for i in range(9)]
        h = F.facts('ncaab', {'plays': plays}, SIDE)
        self.assertEqual((h['home']['fg'], h['away']['tp'], h['home']['lft']), ([14, 21], [1, 20], [6, 9]))
        n = F.notes(h, {'market': 'under', 'side': 'under', 'sport': 'ncaab'}, {'away': 'Iowa', 'home': 'Notre Dame'})
        self.assertIn([-1, 'late fouling: 9 free throws in the last 2:00, 6 made'], n)
        self.assertIn([-1, 'Notre Dame shot 67% (14 of 21)'], n)
        self.assertIn([1, 'Iowa made 1 of 20 threes'], n)
        self.assertEqual(F.notes(None, {'market': 'under'}, {}), [])


if __name__ == '__main__':
    unittest.main()
