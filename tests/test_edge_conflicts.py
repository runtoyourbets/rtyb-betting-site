import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'scripts'))
import nhl_edge_today as e


def spot(system, team, bet, game='g1', away='NJ', home='BOS'):
    return {'system': system, 'team': team, 'bet': bet, 'game': game, 'away': away, 'home': home}


class EdgeConflicts(unittest.TestCase):
    def test_under_vs_moneyline_same_team(self):
        s = [spot('hot3', 'NJ', 'NJ 1P Under'), spot('ml1p', 'NJ', 'NJ 1P ML')]
        e.mark_conflicts(s)
        self.assertEqual(s[0]['conflict'], ['NJ 1P ML'])
        self.assertEqual(s[1]['conflict'], ['NJ 1P Under'])

    def test_agreeing_spots_and_other_games(self):
        s = [spot('ml1p', 'BOS', 'BOS 1P ML'), spot('hot5', 'NJ', 'NJ TT Under'),
             spot('hot3', 'BOS', 'BOS 1P Under', game='g2')]
        e.mark_conflicts(s)
        self.assertEqual([x['conflict'] for x in s], [[], [], []])


if __name__ == '__main__':
    unittest.main()
