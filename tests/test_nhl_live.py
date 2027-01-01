"""Hockey live betting (Chris, Jan 1): the two live rules, the pregame spots, the grading and the Worker's calls."""
import json
import os
import re
import shutil
import subprocess
import sys
import unittest
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
import nhl_live as N   # noqa: E402

GAME = {'id': 1, 'away': 'BOS', 'home': 'CHI', 'as': 4, 'hs': 2, 'als': [1, 1, 2], 'hls': [1, 0, 1]}


class Engine(unittest.TestCase):
    def test_consensus(self):
        c = N.consensus({'a': {'line': 5.5, 'over': 110, 'under': -140}, 'b': {'line': 5.5, 'over': 120, 'under': -150}, 'c': {'line': 6.5, 'over': 200, 'under': -250}})
        self.assertEqual((c['line'], c['under'], c['books']), (5.5, -150, 2))
        self.assertIsNone(N.consensus({'a': {'line': 5.5, 'over': 110, 'under': -140}, 'c': {'line': 6.5, 'over': 200, 'under': -250}}))

    def test_call(self):
        c = {'line': 5.5, 'over': 120, 'under': -150}
        self.assertEqual(N.call(1, 2.5, c, 0.62), ('lead1', 'under'))
        self.assertIsNone(N.call(1, 2.5, c, 0.58))     # -150 is 60%: worse than fair
        self.assertIsNone(N.call(1, 2.5, c, None))
        self.assertEqual(N.call(2, 2.5, c, None), ('lead2', 'over'))
        self.assertIsNone(N.call(2, 3.5, c, None))
        self.assertIsNone(N.call(0, 2.5, c, 0.9))

    def test_a_rule_needs_both_seasons(self):
        ok = {'2025-26': [30, 20, 5.0], '2026-27': [20, 10, 3.0]}
        self.assertEqual([r['rec'] for r in N.rules_of({'lead1': ok, 'lead2': {}})], [[50, 30, 8.0]])
        self.assertEqual(N.rules_of({'lead1': dict(ok, **{'2026-27': [10, 20, -8.0]})}), [])
        self.assertEqual(N.rules_of({'lead1': {'2025-26': [60, 20, 20.0]}}), [])

    def test_grade(self):
        g = lambda **k: N.grade(dict({'price': 100, 'size': 1}, **k), GAME)[0]   # noqa: E731
        self.assertEqual(g(market='under', side='under', line=5.5), 'L')
        self.assertEqual(g(market='over', side='over', line=5.5), 'W')
        self.assertEqual(g(market='pre', sys='shutout', team='BOS', line=0.5), 'W')
        self.assertEqual(g(market='pre', sys='hot3', team='CHI', line=1.5), 'W')
        self.assertEqual(g(market='pre', sys='hot5', team='BOS', line=3.5), 'L')
        self.assertEqual(g(market='pre', sys='ml1p', team='CHI', line=None), 'P')   # 1-1 after the 1st

    def test_pregame(self):
        x = {'date': '2027-01-01', 'start': '2027-01-02T00:00:00Z', 'game': 9, 'system': 'ml1p', 'team': 'BOS', 'bet': 'b', 'line': None, 'price': 110,
             'name': 'n', 'record': 'r', 'story': 's', 'conflict': [], 'goalies': {'confirmed': False}}
        now = datetime(2027, 1, 1, 18, tzinfo=timezone.utc)
        self.assertTrue(N.pregame({'spots': [x]}, now)[0]['wait'])
        self.assertEqual(N.pregame({'spots': [dict(x, conflict=['y']), dict(x, date='2027-01-02'), dict(x, price=None)]}, now), [])


@unittest.skipUnless(shutil.which('node'), 'needs node')
class Worker(unittest.TestCase):
    def test_a_night(self):
        src = open(os.path.join(ROOT, 'worker', 'rtyb-admin-worker.js'), encoding='utf-8').read()
        i, j = src.index('const ESPN_BASE'), src.index('async function halftimeScan(env)')
        code = src[i:j].replace('${PREMIUM_REPO}', 'x') + r'''
        const T = Date.parse("2027-01-01T21:45:00Z"), iso = (t) => new Date(t).toISOString();
        const tot = (at, line, o, u) => ({ key: "totals", last_update: iso(at), outcomes: [{ name: "Over", point: line, price: o }, { name: "Under", point: line, price: u }] });
        const teams = { 1: ["Chicago Blackhawks", "Boston Bruins", 2, 1], 2: ["Dallas Stars", "Utah Mammoth", 3, 1], 3: ["Seattle Kraken", "Buffalo Sabres", 2, 2], 4: ["Ottawa Senators", "New York Rangers", 1, 0] };
        const ev = (k) => ({ competitions: [{ status: { period: 2, type: { name: "STATUS_END_PERIOD" } }, competitors: [
          { homeAway: "home", score: String(teams[k][2]), team: { displayName: teams[k][0] } }, { homeAway: "away", score: String(teams[k][3]), team: { displayName: teams[k][1] } }] }] });
        const lines = { 1: [5.5, 130, -160], 2: [6.5, -105, -115], 4: [3.5, 200, -260] };
        globalThis.fetch = async (u) => ({ headers: { get: () => "2" }, json: async () => /scoreboard/.test(u) ? { events: [1, 2, 3, 4].map(ev) }
          : /\/events\?/.test(u) ? [1, 2, 3, 4].map((k) => ({ id: String(k), home_team: teams[k][0], away_team: teams[k][1], commence_time: "2027-01-01T20:00:00Z" }))
          : ((k) => ({ bookmakers: ["draftkings", "fanduel"].map((b) => ({ key: b, markets: [tot(T + 3e5, ...lines[k])] })).concat([{ key: "betmgm", markets: [tot(T - 9e5, 4.5, 100, -120)] }]) }))(u.match(/events\/(\d)/)[1]) });
        const game = (k) => ({ id: String(k), d: "2027-01-01", st: "2027-01-01T20:00:00Z", home: "H" + k, away: "A" + k, hfull: teams[k][0], afull: teams[k][1], fair: { "2.5": 0.64 } });
        const sp = { espn: "hockey/nhl", oddsapi: "icehockey_nhl", games: [1, 2, 3, 4].map(game), pre: [
            { id: "7", st: "2027-01-02T00:00:00Z", sys: "shutout", team: "NJ", bet: "NJ 1P team total Over 0.5", line: 0.5, price: -140, name: "Shutout bounce-back", record: "r", story: "s" },
            { id: "8", st: "2027-01-02T00:00:00Z", sys: "ml1p", team: "MIN", bet: "MIN 1P moneyline", line: null, price: 110, name: "1P moneyline gap", record: "r", story: "s", wait: true }],
          rules: [{ key: "lead1", name: "one", rec: [218, 115, 27.1] }, { key: "lead2", name: "two", rec: [228, 205, 14.1] }] };
        (async () => {
          const store = { games: {} }, spent = { used: 0, calls: 0 }, env = { ODDS_API_KEY: "k" };
          const a = await nhlScan(env, sp, store, spent, T, 16), calls0 = spent.calls, b = await nhlScan(env, sp, store, spent, T + 3e5, 16), c = await nhlScan(env, sp, store, spent, T + 42e4, 16);
          console.log(JSON.stringify({ a: a.msgs, b: b.msgs, c: c.msgs, calls0, games: store.games, early: nhlPre(sp, { games: {} }, T, 9) }));
        })();'''
        r = subprocess.run(['node', '-e', code], capture_output=True, text=True, timeout=30)
        self.assertEqual(r.returncode, 0, r.stderr)
        d = json.loads(r.stdout)
        self.assertEqual((len(d['a']), d['calls0'], len(d['b']), d['c'], d['early']), (1, 0, 2, [], []))
        self.assertIn('NJ 1P team total Over 0.5 (-140)', d['a'][0])
        self.assertNotIn('MIN', d['a'][0])                                 # goalies not confirmed, 2+ hours out
        self.assertIn('BET 1 UNIT: Under 5.5, on the live full-game total (-160)\nGood to -178', d['b'][0])
        self.assertIn('BET 1 UNIT: Over 6.5', d['b'][1])
        self.assertIn('2 of 2 books', d['b'][0])                           # BetMGM's line is from before the period ended
        self.assertEqual(d['games']['3']['pass'], 'tied')
        self.assertIn('fair is -178', d['games']['4']['pass'])

    def test_goes_to_his_own_chat(self):
        src = open(os.path.join(ROOT, 'worker', 'rtyb-admin-worker.js'), encoding='utf-8').read()
        self.assertTrue(re.search(r'mine\.length\) await tgSend\(env, mine\.join\([^)]*\)\);', src))


if __name__ == '__main__':
    unittest.main()
