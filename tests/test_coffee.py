"""The Cup of Coffee report (Chris, Dec 31): outlier rules, parlay grading, duplicate games."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'scripts'))
import coffee as C  # noqa: E402


def game(day, a, h, total, sc=None, state='final', home=None):
    o = {'total': {'line': total, 'over': -110, 'under': -110}} if total else {}
    if home is not None:
        o['ats'] = {'home': {'line': home, 'price': -110}, 'away': {'line': -home, 'price': -110}}
    return {'id': f'{day}{a}{h}', 'start': f'2026-12-{day:02d}T23:00Z', 'away': a, 'home': h, 'state': state,
            'fo': {'game': o}, 'fr': {'game': {'sc': sc}} if sc else None}


class Coffee(unittest.TestCase):
    def past(self, total, top=None):
        gs = [game(d, 'a', 'x%d' % d, total, [70, 70]) for d in range(1, 8)] + [game(d, 'b', 'y%d' % d, total, [70, 70]) for d in range(1, 8)]
        if top:
            gs.append(game(8, 'a', 'z', top, [70, 70]))
        return gs

    def test_outlier_high_is_over_seen_is_under(self):
        got = C.outliers_of('ncaab', self.past(140) + [game(20, 'a', 'b', 156.5, state='pre')])
        self.assertEqual([(r[0], r[2], r[3]) for r in got], [('ncaab-high', 'over', 156.5)])
        got = C.outliers_of('ncaab', self.past(140, top=170) + [game(20, 'a', 'c', 158.5, state='pre'), game(21, 'a', 'b', 160.5, state='pre')])
        self.assertEqual([r[0] for r in got], ['ncaab-high'])   # b has never seen 160.5, so it's still a season high
        self.assertEqual(C.outliers_of('ncaab', self.past(140) + [game(20, 'a', 'b', 148.5, state='pre')]), [])

    def test_seen_before(self):
        gs = self.past(140, top=170) + [game(9, 'b', 'q', 170, [80, 80])]
        got = C.outliers_of('ncaab', gs + [game(20, 'a', 'b', 160.5, state='pre')])
        self.assertEqual([(r[0], r[2]) for r in got], [('ncaab-seen', 'under')])

    def test_grade(self):
        g = game(20, 'a', 'b', 156.5, [80, 79])
        self.assertEqual([C.grade(g, s, 156.5) for s in ('over', 'under')], ['W', 'L'])
        self.assertEqual((C.grade(g, 'home', 1), C.grade(g, 'away', -2.5)), ('P', 'L'))

    def test_what_a_team_comes_off_of(self):
        g = game(20, 'a', 'b', 156.5, [34, 0])
        self.assertEqual((C.after_tags('nfl', g, 0), C.after_tags('nfl', g, 1), C.after_tags('ncaab', g, 1)), (['so_by'], ['so'], []))
        self.assertEqual(C.after_tags('nba', dict(g, als=[1, 2, 3, 4, 5]), 0), ['ot'])
        self.assertEqual(C.after_tags('ncaab', dict(g, als=[30, 30]), 0), [])
        self.assertEqual(C.after_tags('nhl', dict(g, als=[1, 0, 0], ot='SO'), 0), ['ot'])

    def test_parlays(self):
        log = {i: {'status': s} for i, s in (('w1', 'W'), ('w2', 'W'), ('l', 'L'), ('p', 'P'), ('o', 'pending'))}
        c = lambda *ids, **k: dict({'type': 'anchor', 'legs': [{'id': i, 'price': 100} for i in ids]}, **k)   # noqa: E731
        self.assertEqual(C.parlay_result(c('w1', 'w2'), log), ('W', 3.0))
        self.assertEqual(C.parlay_result(c('w1', 'p'), log), ('W', 1.0))       # a push drops out
        self.assertEqual(C.parlay_result(c('l', 'o'), log), ('L', -1.0))       # one loss settles it
        self.assertIsNone(C.parlay_result(c('w1', 'o'), log))
        self.assertIsNone(C.parlay_result(c('w1', 'gone'), log))
        r = C.parlay_result(c('w1', 'w2', 'w1', 'w2', 'l', type='wheel'), log)   # 4 of 5: 6x4 + 4x8 + 1x16 = 72 back on 26
        self.assertEqual(r, ('W', round(46 / 26, 2)))

    def test_a_game_twice_keeps_the_final(self):
        a, b = game(20, 'a', 'b', 150, [70, 71]), dict(game(20, 'a', 'b', 150, state='pre'), id='other')
        for order in ([a, b], [b, a]):
            self.assertEqual([g['state'] for g in C.games_of({'games': order})], ['final'])


if __name__ == '__main__':
    unittest.main()
