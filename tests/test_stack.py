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

    def test_with_tested(self):
        sig = {('2027-01-02', 'a', 'h'): {'v': {'due': -1, 'rest': -1}}}
        rs = [{'d': d, 'id': '2027-01-02|a|h', 'final': True, 'side': 'home', 'ctot': 110, 'btot': 110, 'cpo': -110, 'cpu': -110, 't2': 100, 'season': '2026-27'} for d in ('2026-12-01', '2027-01-02')]
        rules, tot, by = S.with_tested([{'market': 'under', 'rec': [0, 0, 0]}], {}, rs, sig, lambda p: 0.9)
        self.assertEqual((rules[0]['rec'][:2], by['under']['2026-27'][:2], by['over']['2026-27'][:2], tot['2024-25'][:2]), ([138, 80], [46, 23], [19, 15], [122, 92]))   # only the new game adds

    def test_sent_rules(self):
        import second_half as H
        doc = {'sport': 'nba', 'angles': {'side': {str(n): {'a': [30, 10, 9.0], 'b': [30, 10, 9.0]} for n in (4, 5)}}, 'tag_rules': []}
        self.assertEqual([r['min'] for r in H.rules_of(doc)], [5.0])
        self.assertEqual(H.rules_of({'sport': 'ncaab', 'tag_rules': [{'kind': 'tag', 'tag': 'high'}]}), [])   # tracked, never sent


if __name__ == '__main__':
    unittest.main()
