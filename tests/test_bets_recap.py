"""The bot's night and morning recap of its bets (Chris, Dec 31): what's due when, the tallies and the text."""
import json
import os
import re
import shutil
import subprocess
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


@unittest.skipUnless(shutil.which('node'), 'needs node')
class Recap(unittest.TestCase):
    def run_js(self, code):
        with open(os.path.join(ROOT, 'worker', 'rtyb-admin-worker.js'), encoding='utf-8') as f:
            src = f.read()
        lib = re.search(r'// recap:start\n(.*?)// recap:end', src, re.S).group(1)
        r = subprocess.run(['node', '-e', lib + code], capture_output=True, text=True, timeout=30)
        self.assertEqual(r.returncode, 0, r.stderr)
        return json.loads(r.stdout)

    def test_due(self):
        got = self.run_js('''const d=(m,s)=>rcDue("2027-01-01",m,s||{});console.log(JSON.stringify([d(405),d(405,{morning:"2026-12-31"}),d(700),d(1300),d(10),d(10,{night:"2026-12-31"}),d(200)]))''')
        self.assertEqual(got, [{'kind': 'morning', 'day': '2026-12-31'}, None, None, {'kind': 'night', 'day': '2027-01-01'},
                               {'kind': 'night', 'day': '2026-12-31'}, None, None])

    def test_text(self):
        plays = [{'id': '2026-12-31|a|b', 'day': '2027-01-01', 'sport': 'nba', 'game': 'Heat @ Thunder', 'market': 'under', 'side': 'under', 'bet': '2H Under 110.5', 'price': -110, 'res': 'W', 'u': 0.91, 'wind': True, 'at': '3'},
                 {'id': '2026-12-31|c|d', 'day': '2026-12-31', 'sport': 'ncaab', 'game': 'UConn @ Butler', 'market': 'side', 'side': 'home', 'bet': 'Butler 2H +4', 'price': -108, 'res': 'L', 'u': -1, 'at': '1'},
                 {'id': '2026-12-29|e|f', 'day': '2026-12-29', 'sport': 'nba', 'game': 'x', 'market': 'over', 'side': 'over', 'bet': 'y', 'price': 100, 'res': 'W', 'u': 1},
                 {'id': '2026-12-27|e|f', 'day': '2026-12-27', 'sport': 'nba', 'game': 'x', 'market': 'over', 'side': 'over', 'bet': 'y', 'price': 100, 'res': 'L', 'u': -1},
                 {'id': '2026-12-22|e|f', 'day': '2026-12-22', 'sport': 'nba', 'game': 'x', 'market': 'over', 'side': 'over', 'bet': 'y', 'price': 100, 'no_cons': 1}]
        store = {'day': '2026-12-31', 'games': {'2026-12-31|g|h': {'sport': 'nba', 'label': 'Nets @ Kings', 'at': '2', 'plays': [{'market': 'side', 'side': 'away', 'bet': 'Nets 2H -1', 'price': -105}]}}}
        t = self.run_js(f'const n={{nba:"NBA",ncaab:"NCAAB"}};console.log(JSON.stringify(rcText(rcAll({json.dumps({"plays": plays})},[{json.dumps(store)},null]),"2026-12-31",false,n)))')
        self.assertIn("Yesterday's bets, Thu, Dec 31\n50% (1-1), -0.09 units\n1 still to be graded", t)
        self.assertIn('✅🏃 NBA · Heat @ Thunder: 2H Under 110.5 (-110) +0.91u', t)   # a half after midnight stays with its night
        self.assertIn('⏳ NBA · Nets @ Kings: Nets 2H -1 (-105)', t)
        self.assertIn('Last 3 days: 67% (2-1), +0.91 units', t)
        self.assertIn('Last 7 days: 50% (2-2), -0.09 units', t)
        self.assertNotIn('undefined', t)
        empty = self.run_js('console.log(JSON.stringify(rcText([],"2026-12-31",true,{})))')
        self.assertIn('No bets.', empty)


if __name__ == '__main__':
    unittest.main()
