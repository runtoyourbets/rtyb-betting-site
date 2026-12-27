"""Hot right now (Chris, Dec 15): the hottest angle lately, 5+ picks, winning and up, widening from yesterday."""
import os
import sys
import unittest
from unittest import mock
from datetime import datetime, timezone

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'scripts'))
import hot_hand as H  # noqa: E402

NOW = datetime(2026, 12, 15, 16, 0, tzinfo=timezone.utc)   # Dec 15 ET; yesterday is Dec 14


def pk(i, date, status, units, seg='1q', mkt='total', sel='lo', sport='nba'):
    return {'id': f'{sport}|{i}|{seg}|{mkt}|{sel}', 'sport': sport, 'date': date, 'status': status, 'units': units,
            'seg': seg, 'mkt': mkt, 'sel': sel}


def log(*ps):
    return {'picks': {p['id']: p for p in ps}}


class HotHand(unittest.TestCase):
    def test_yesterday_needs_five(self):
        # 1-0 yesterday never shows; 4-1 over the last 3 days does, labeled as such
        ps = [pk(0, '2026-12-14', 'W', 0.9, mkt='ml', sel='home')]
        ps += [pk(i, '2026-12-13', 'W', 0.9) for i in range(1, 5)] + [pk(9, '2026-12-12', 'L', -1)]
        h = H.best(log(*ps), 'nba', NOW)
        self.assertEqual((h['label'], h['w'], h['l'], h['name']), ('Last 3 days', 4, 1, 'NBA 1st Quarter Unders'))

    def test_yesterday_wins_when_it_qualifies(self):
        ps = [pk(i, '2026-12-14', 'W' if i < 4 else 'L', 0.9 if i < 4 else -1) for i in range(6)]
        h = H.best(log(*ps), 'nba', NOW)
        self.assertEqual(h['label'], 'Yesterday')

    def test_losing_or_even_never_shows(self):
        ps = [pk(i, '2026-12-14', 'W' if i % 2 else 'L', 2.0 if i % 2 else -1) for i in range(8)]   # 4-4 but up
        self.assertIsNone(H.best(log(*ps), 'nba', NOW))

    def test_card_words(self):
        ps = [pk(i, '2026-12-14', 'W', 0.9) for i in range(5)]
        c = H.card(H.best(log(*ps), 'nba', NOW), '../')
        self.assertIn('View Picks for Today', c)
        self.assertNotIn('onight', c)
        self.assertNotIn('Full record', c)
        self.assertIn('class="tm-u', c)   # units hidden from guests

    def test_index_one_per_sport(self):
        ps = [pk(i, '2026-12-14', 'W', 0.9) for i in range(5)] + [pk(10 + i, '2026-12-14', 'W', 0.9, sport='nhl', seg='1p', sel='hi') for i in range(5)]
        with mock.patch.object(H, 'playable', side_effect=lambda keys, *a, **k: set(keys)):
            b = H.index_block(log(*ps), ['nba', 'nhl', 'nfl'], '../', NOW)
        self.assertEqual(b.count('class="hh"'), 2)

    def test_only_sports_you_can_bet_today(self):
        # Chris, Dec 27: a lined game still to start today, or no card
        class Sp:
            def __init__(self, *gs):
                self.gs = gs

            def games(self, d):
                return [g for g in self.gs if g['d'] == d]
        line = {'1h': {}}
        S = {'nba': Sp({'d': '2026-12-15', 'start': '2026-12-16T00:00Z', 'odds': line}),
             'nhl': Sp({'d': '2026-12-15', 'start': '2026-12-15T15:00Z', 'odds': line}),     # already started
             'ncaab': Sp({'d': '2026-12-15', 'start': '2026-12-16T00:00Z', 'odds': None}),   # no line
             'nfl': Sp({'d': '2026-12-17', 'start': '2026-12-18T01:15Z', 'odds': line})}     # Thursday
        self.assertEqual(H.playable(list(S), NOW, S), {'nba'})


if __name__ == '__main__':
    unittest.main()
