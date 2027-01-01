"""The Stack (Chris, Jan 1): the votes, the net and the NBA rule."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'scripts'))
import stack as S   # noqa: E402


class Votes(unittest.TestCase):
    def test_due_and_streak(self):
        v = S.votes([(0, x) for x in [True, False] * 4 + [True, True] + [False] * 4], 3)
        self.assertEqual((v.get('due'), v.get('streak')), (1, -1))      # 1-4 to the Over lately, over .500 before: due Over
        self.assertEqual(S.votes([(0, True)] * 3, 3), {})

    def test_day_of_week(self):
        past = [(4, True)] * 4 + [(1, False)] * 4
        self.assertEqual((S.votes(past, 4).get('dow'), S.votes(past, 1).get('dow'), S.votes(past, 2).get('dow')), (1, -1, None))

    def test_net(self):
        s = {'v': {'due': -1, 'rest': -1, 'move': 1}}
        self.assertEqual((S.net(s, 'under'), S.net(s, 'over'), S.net(None, 'over')), (1, -1, 0))

    def test_half_rule(self):
        sig = {('d', 'a', 'h'): {'v': {'due': -1, 'rest': -1}}}
        rs = [{'id': 'd|a|h', 'final': True, 'side': 'home', 'ctot': 110, 'btot': b, 'cpo': -110, 'cpu': -110, 't2': 100, 'season': y} for y in ('1', '2') for b in [110] * 25 + [112] * 5]
        rules, per = S.half_rule(rs, sig, lambda p: 0.9)
        self.assertEqual(per['1'][:2], [25, 0])                       # the line 2 points worse for the Under: one vote short
        self.assertEqual([r['market'] for r in rules], ['over', 'under'])
        self.assertEqual(S.half_rule(rs[:30], sig, lambda p: 0.9)[0], [])   # one season is never enough


if __name__ == '__main__':
    unittest.main()
