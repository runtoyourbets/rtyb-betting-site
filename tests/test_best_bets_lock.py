"""Best Bets post at the line when they go live (Chris, Dec 23): best_bets.lock_lines."""
import copy
import os
import sys
import unittest
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'scripts'))
import best_bets as bb  # noqa: E402

NOW = datetime(2026, 12, 26, 14, 0, tzinfo=timezone.utc)


def art(**kw):
    a = {'id': 'nfl-2026-12-27-panthers-vs-steelers', 'sport': 'nfl', 'game': '1', 'away': 'car', 'home': 'pit',
         'status': 'live', 'go_live': (NOW - timedelta(minutes=5)).strftime('%Y-%m-%dT%H:%MZ'),
         'start': (NOW + timedelta(hours=20)).strftime('%Y-%m-%dT%H:%MZ'), 'headline': 'H',
         'bets': [{'seg': '1h', 'mk': 'ats', 'side': 'home', 'line': 1.5, 'price': -110, 'u': 1}]}
    a.update(kw)
    return a


class LockLinesTest(unittest.TestCase):
    def run_lock(self, arts, rows):
        saved, sent = [], []
        keep = (bb.load, bb.find_game, bb.market_rows, bb.sport_of, bb.write_json)
        bb.load = lambda: [copy.deepcopy(a) for a in arts]
        bb.find_game = lambda sp, gid: ('2026-12-27', {'id': gid})
        bb.market_rows = lambda sp, og: rows
        sp = keep[3]('nfl')
        sp.odds_game = lambda d, g: {}
        bb.sport_of = lambda k: sp
        bb.write_json = lambda path, a, pretty=False: saved.append(a)
        import alert
        keep_alert = alert.send
        alert.send = lambda m: sent.append(m)
        try:
            out = bb.lock_lines(NOW)
        finally:
            bb.load, bb.find_game, bb.market_rows, bb.sport_of, bb.write_json = keep
            alert.send = keep_alert
        return out, saved, sent

    def test_small_move_takes_the_line_now(self):
        out, saved, sent = self.run_lock([art()], {'1h': {'ats': {'home': [2.5, -105]}}})
        self.assertEqual(saved[0]['bets'][0]['line'], 2.5)
        self.assertEqual(saved[0]['bets'][0]['price'], -105)
        self.assertTrue(saved[0]['lines_at'])
        self.assertEqual(saved[0]['status'], 'live')
        self.assertFalse(sent)

    def test_big_move_or_flip_is_held(self):
        for now_line in (4.0, -1.5):
            out, saved, sent = self.run_lock([art()], {'1h': {'ats': {'home': [now_line, -110]}}})
            self.assertEqual(saved[0]['status'], 'draft')
            self.assertIn('held', saved[0])
            self.assertEqual(saved[0]['bets'][0]['line'], 1.5)
            self.assertTrue(sent)

    def test_left_alone(self):
        arts = [art(lines_at='2026-12-26T13:00:00Z'), art(go_live=None), art(status='draft'),
                art(go_live=(NOW + timedelta(hours=1)).strftime('%Y-%m-%dT%H:%MZ')),
                art(go_live=(NOW - timedelta(hours=8)).strftime('%Y-%m-%dT%H:%MZ')),
                art(start=(NOW - timedelta(minutes=1)).strftime('%Y-%m-%dT%H:%MZ'))]
        out, saved, sent = self.run_lock(arts, {'1h': {'ats': {'home': [2.5, -105]}}})
        self.assertEqual(saved, [])


if __name__ == '__main__':
    unittest.main()
