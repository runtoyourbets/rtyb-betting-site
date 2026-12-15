"""What Kind of Bettor Are You? (scripts/bettor_types.py; Chris, Dec 15)."""
import os
import sys
import unittest
from datetime import datetime, timezone

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'scripts'))
import bettor_types as bt  # noqa: E402


def pick(i, day, status, units, tags=(), ev=(), lines=(), mkt='btts', sel='hi'):
    return {'id': f'p{i}', 'sport': 'nhl', 'date': day, 'status': status, 'units': units, 'tags': list(tags),
            'evidence': list(ev), 'lines': list(lines), 'mkt': mkt, 'sel': sel, 'pick': f'SJ Pick {i}',
            'away': 'VAN', 'home': 'SJ', 'seg': '1p', 'lc': False}


class Personas(unittest.TestCase):
    def test_buckets(self):
        p = pick(1, '2026-12-14', 'W', 1, tags=['Rider', 'Road Weary'], ev=['E2', 'E8'], lines=['SJ 1P ml, season badge 70%'])
        self.assertEqual(bt.personas_of(p), ['momentum', 'situational', 'matchup', 'analytical', 'season'])
        self.assertEqual(bt.personas_of(dict(pick(2, '2026-12-14', 'W', 1, tags=['Due']), mkt='ml', sel='home', lc=True)),
                         ['contrarian', 'market'])

    def test_lean_is_not_season(self):
        self.assertEqual(bt.personas_of(pick(3, '2026-12-14', 'W', 1, lines=['SJ lean 60%'])), [])


class Section(unittest.TestCase):
    def setUp(self):
        ps = [pick(i, '2026-12-14', 'W', 1.0, tags=['Spot']) for i in range(4)]
        ps += [pick(10, '2026-12-14', 'W', 2.0, tags=['Due'])]   # 1-0: too few to lead
        ps += [pick(20 + i, '2026-12-14', 'L', -1.1, tags=['Rider']) for i in range(3)]
        ps += [pick(30, '2026-12-01', 'W', 5.0, tags=['Rider'])]
        self.log = {'picks': {p['id']: p for p in ps}}

    def test_top_bettor_of_the_day(self):
        h = bt.section(self.log, ['nhl'], [], '../', '#', now_utc=datetime(2026, 12, 15, 18, tzinfo=timezone.utc))
        day = h[h.index('data-bt-w="day"'):h.index('data-bt-w="recent"')]
        self.assertIn('Situational', day)
        self.assertIn('Stacked', h)
        self.assertIn('Yesterday', h)
        self.assertIn('Read more', h)
        tb = bt.top_card(self.log, ['nhl'], now_utc=datetime(2026, 12, 15, 18, tzinfo=timezone.utc))
        self.assertIn('Top Bettor of the Day', tb)
        self.assertIn('The Situational Bettor', tb)   # 4-0 leads; the Contrarian's 1-0 doesn't
        self.assertNotIn('RTYB<', h.replace('RTYB 101', ''))
        self.assertNotIn('_bt', str(self.log))
        self.assertNotIn('tm-u', h)   # percentages only (Chris, Dec 15)
        self.assertIn('100%', day)
        self.assertIn('bt-t-good', day)

    def test_empty(self):
        self.assertEqual(bt.section({'picks': {}}, ['nhl'], [], '../', '#'), '')


if __name__ == '__main__':
    unittest.main()
