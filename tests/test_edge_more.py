import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'scripts'))
import edge_more as E


def row(gid, d, tid, ha, pts, fga=60, oreb=10, tov=12, fta=20, ftm=14, tpa=20, tpm=7):
    return {'game_id': gid, 'game_date': d, 'team_id': tid, 'team_home_away': ha, 'team_score': pts,
            'field_goals_attempted': fga, 'offensive_rebounds': oreb, 'total_turnovers': tov,
            'free_throws_attempted': fta, 'free_throws_made': ftm,
            'three_point_field_goals_attempted': tpa, 'three_point_field_goals_made': tpm}


class EdgeMore(unittest.TestCase):
    def test_minor_teams_left_out(self):
        rows = []
        n = 0
        for i in range(10):   # A, B, C play each other a lot; X once
            for h, a in (('A', 'B'), ('B', 'C'), ('C', 'A')):
                n += 1
                rows += [row(str(n), f'2026-11-{i + 1:02d}', h, 'home', 80), row(str(n), f'2026-11-{i + 1:02d}', a, 'away', 70)]
        rows += [row('x1', '2026-11-20', 'A', 'home', 120), row('x1', '2026-11-20', 'X', 'away', 40)]
        games = E.box_games(rows)
        self.assertEqual(E.minor_teams(games), {'X'})
        R = E.Rater()
        E.replay(R, games)
        self.assertNotIn('X', R.r)
        self.assertEqual(R.get('A')['n'], 20)

    def test_luck_adjusted(self):
        # same points, but one team made its threes at a hot rate: its luck-adjusted offense is lower
        R1, R2 = E.Rater(), E.Rater()
        R1.update('H', 'A', E.team_line(row('1', 'd', 'H', 'home', 80, tpm=7)), E.team_line(row('1', 'd', 'A', 'away', 70)), 0)
        R2.update('H', 'A', E.team_line(row('1', 'd', 'H', 'home', 80, tpm=12)), E.team_line(row('1', 'd', 'A', 'away', 70)), 0)
        self.assertGreater(R1.get('H')['o'], R2.get('H')['o'])

    def test_outside_window(self):
        from datetime import datetime, timezone
        spots, note = E.ncaab_spots(datetime(2027, 1, 15, 15, tzinfo=timezone.utc))
        self.assertEqual((spots, note), ([], 'outside Nov-Dec'))


if __name__ == '__main__':
    unittest.main()
