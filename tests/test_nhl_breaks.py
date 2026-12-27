import os, sys, unittest
from datetime import datetime, timezone
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'scripts'))
import nhl_breaks as N


class PeriodEnds(unittest.TestCase):
    def test_times(self):
        html = 'Period End- Local time: 7:46&nbsp;EST x Period End- Local time: 8:43 EST'
        got = N.period_ends(html, datetime(2026, 12, 23, 0, 0, tzinfo=timezone.utc))
        self.assertEqual([t.strftime('%d %H:%M') for t in got], ['23 00:46', '23 01:43'])

    def test_past_midnight_and_matinee(self):
        late = N.period_ends('Period End- Local time: 11:50 PST Period End- Local time: 12:45 PST', datetime(2026, 12, 23, 7, 0, tzinfo=timezone.utc))
        self.assertEqual([t.strftime('%d %H:%M') for t in late], ['23 07:50', '23 08:45'])
        noon = N.period_ends('Period End- Local time: 12:50 EST Period End- Local time: 1:45 EST', datetime(2026, 12, 26, 17, 0, tzinfo=timezone.utc))
        self.assertEqual([t.strftime('%H:%M') for t in noon], ['17:50', '18:45'])


if __name__ == '__main__':
    unittest.main()
