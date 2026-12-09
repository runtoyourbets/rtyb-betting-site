"""--opens (Chris, Dec 9, The Tell): past games' morning lines, every market and segment."""
import os
import sys
import unittest
from datetime import datetime, timezone

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'scripts'))
import backfill_oddsapi as B  # noqa: E402
import oddsapi as A  # noqa: E402


def market(key):
    if key.startswith('h2h'):
        return {'key': key, 'outcomes': [{'name': 'X', 'price': 120}, {'name': 'Y', 'price': -140}]}
    if key.startswith('spreads'):
        return {'key': key, 'outcomes': [{'name': 'X', 'point': 2.5, 'price': -110}, {'name': 'Y', 'point': -2.5, 'price': -110}]}
    return {'key': key, 'outcomes': [{'name': 'Over', 'point': 55.5, 'price': -110}, {'name': 'Under', 'point': 55.5, 'price': -110}]}


def books(keys):
    return [{'key': b, 'markets': [market(k) for k in keys]} for b in ('draftkings', 'fanduel')]


class Opens(unittest.TestCase):
    def setUp(self):
        self.run = B.Run(100_000, False)
        self.run.state = {'opens': {'nba': {'2026': {}}}}
        self.run.days[('nba', '2026-01-10')] = {'games': {}}
        self.g = {'date': '2026-01-10', 'away': 'phi', 'home': 'atl', 'start': '2026-01-11T00:00Z',
                  'want': [(s, m, k) for s, m, k in B.wanted('nba')]}
        self.saved = (A.historical_events, A.match, A.historical_event_odds, A.historical_odds)
        A.historical_events = lambda *a, **k: {'data': [{'id': 'E', 'commence_time': self.g['start'], 'away_team': 'X', 'home_team': 'Y'}]}
        A.match = lambda sport, ev, gs: ([(ev[0], gs[0], False)], [])

    def tearDown(self):
        A.historical_events, A.match, A.historical_event_odds, A.historical_odds = self.saved

    def test_morning_then_only_whats_missing(self):
        calls, bulk = [], []

        def event_odds(sport, eid, at, keys, books_=None):
            calls.append((at, list(keys)))
            posted = [k for k in keys if k.endswith('_q1')] if len(calls) == 1 else keys   # 1H posts later
            return {'timestamp': A.iso(at), 'data': {'bookmakers': books(posted)}}

        def slate(sport, at, keys, books_=None):
            bulk.append((at, list(keys)))
            return {'timestamp': A.iso(at), 'data': [{'id': 'E', 'bookmakers': books(keys)}]}
        A.historical_event_odds, A.historical_odds = event_odds, slate
        rep = {'saved': 0, 'no_line': 0, 'unmatched': [], 'filled': {}}
        B.all_opens_day(self.run, 'nba', 2026, '2026-01-10', [self.g], rep)
        row = self.run.days[('nba', '2026-01-10')]['games']['phi|atl']
        # the full game from one bulk snapshot at 10 AM ET (15:00 UTC in January)
        self.assertEqual(bulk[0][0], datetime(2026, 1, 10, 15, tzinfo=timezone.utc))
        for m in ('ml', 'ats', 'total'):
            self.assertIn('draftkings', row['open']['game'][m])
            self.assertIn('draftkings', row['open']['1q'][m])
            self.assertIn('draftkings', row['open']['1h'][m])
        # the morning asked the first segments only; the late ask only the 1st Half still missing
        self.assertNotIn('h2h', calls[0][1])
        self.assertEqual(sorted(calls[1][1]), ['h2h_h1', 'spreads_h1', 'totals_h1'])
        self.assertEqual(calls[1][0], datetime(2026, 1, 10, 21, tzinfo=timezone.utc))   # 3 hours before
        self.assertLess(row['open_at']['1q']['ml'], row['open_at']['1h']['ml'])
        self.assertEqual(self.run.state['opens']['nba']['2026']['2026-01-10|phi|atl'], 'filled')

    def test_morning_mode_keeps_the_live_open(self):
        self.run.state['opens_am'] = {'nba': {'2026': {}}}
        self.run.days[('nba', '2026-01-10')] = {'games': {'phi|atl': {'away': 'phi', 'home': 'atl', 'open': {'1q': {'ml': {'x': 1}}}}}}
        A.historical_odds = lambda sport, at, keys, books_=None: {'timestamp': A.iso(at), 'data': [{'id': 'E', 'bookmakers': books(keys)}]}
        A.historical_event_odds = lambda sport, eid, at, keys, books_=None: {'timestamp': A.iso(at), 'data': {'bookmakers': books(keys)}}
        rep = {'saved': 0, 'no_line': 0, 'unmatched': [], 'filled': {}}
        B.all_opens_day(self.run, 'nba', 2026, '2026-01-10', [self.g], rep, morning=True)
        row = self.run.days[('nba', '2026-01-10')]['games']['phi|atl']
        self.assertEqual(row['open'], {'1q': {'ml': {'x': 1}}})   # the live open is untouched
        self.assertIn('draftkings', row['open_am']['1q']['ml'])
        self.assertIn('ml', row['open_am_at']['game'])
        self.assertEqual(self.run.state['opens_am']['nba']['2026']['2026-01-10|phi|atl'], 'filled')

    def test_never_a_snapshot_after_the_start(self):
        A.historical_odds = lambda *a, **k: {'timestamp': '2026-01-11T00:05:00Z', 'data': [{'id': 'E', 'bookmakers': books(['h2h'])}]}
        A.historical_event_odds = lambda sport, eid, at, keys, books_=None: {'timestamp': '2026-01-11T00:05:00Z', 'data': {'bookmakers': books(keys)}}
        rep = {'saved': 0, 'no_line': 0, 'unmatched': [], 'filled': {}}
        B.all_opens_day(self.run, 'nba', 2026, '2026-01-10', [self.g], rep)
        self.assertEqual(rep['no_line'], 1)
        self.assertNotIn('phi|atl', self.run.days[('nba', '2026-01-10')]['games'])

    def test_asks_before_the_start(self):
        t0 = datetime(2026, 1, 10, 17, 0, tzinfo=timezone.utc)   # a noon ET tip: 10 AM and 9 AM
        self.assertEqual(B.opens_times('nba', '2026-01-10', t0), [datetime(2026, 1, 10, 14, tzinfo=timezone.utc),
                                                                 datetime(2026, 1, 10, 15, tzinfo=timezone.utc)])
        sun = datetime(2025, 10, 12, 17, 0, tzinfo=timezone.utc)   # an NFL 1 PM ET kickoff: Friday 10 AM, then 6 hours before
        self.assertEqual(B.opens_times('nfl', '2025-10-12', sun), [datetime(2025, 10, 10, 14, tzinfo=timezone.utc),
                                                                  datetime(2025, 10, 12, 11, tzinfo=timezone.utc)])


if __name__ == '__main__':
    unittest.main()
