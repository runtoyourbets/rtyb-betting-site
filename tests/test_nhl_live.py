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
        self.assertEqual(N.call_total(1, 2.5, c, 0.62), [('lead1', 'under')])
        self.assertEqual(N.call_total(1, 2.5, c, 0.58), [])     # -150 is 60%: worse than fair
        self.assertEqual(N.call_total(1, 2.5, c, None), [])
        self.assertEqual(N.call_total(0, 2.5, c, 0.9), [])

    def test_only_prices_after_the_period(self):
        rec = {'ends': ['2027-01-01T20:00:00Z', '2027-01-01T21:00:00Z'], 'b2': {'team_totals': {
            'x': ['2027-01-01T21:03:00Z', ['o', 'a', 1.5, -180], ['u', 'a', 1.5, 140], ['o', 'h', 3.5, 100], ['u', 'h', 3.5, -130]],
            'y': ['2027-01-01T20:59:00Z', ['o', 'a', 1.5, -180], ['u', 'a', 1.5, 140]]}}}
        self.assertEqual(N.quotes(rec, 'b2', 'team_totals', 'a'), {'x': {'line': 1.5, 'over': -180, 'under': 140}})

    def test_what_is_on(self):   # Jan 1: the third season turned the two-goal Over off
        seasons = {}
        for f in ('history-2025.json', 'history-games.json', 'sport.json'):
            for k, g in N.finals(os.path.join(ROOT, 'nhl', f)).items():
                seasons.setdefault(int(k[:4]), {})[k] = g
        if all(N.season_prices(y) for y in (2024, 2025)):
            back = N.backtest(seasons)
            self.assertEqual(back['lead2']['2024-25'][:2], [147, 168])
            self.assertEqual(back['down2a']['2024-25'][:2], [63, 39])
            self.assertNotIn('lead2', [r['key'] for r in N.rules_of(back)])

    def test_a_rule_needs_both_seasons(self):
        ok = {'2025-26': [30, 20, 5.0], '2026-27': [20, 10, 3.0]}
        self.assertEqual([r['rec'] for r in N.rules_of({'lead1': ok, 'down2a': {}})], [[50, 30, 8.0]])
        self.assertEqual(N.rules_of({'lead1': dict(ok, **{'2026-27': [10, 20, -8.0]})}), [])
        self.assertEqual(N.rules_of({'lead1': {'2025-26': [60, 20, 20.0]}}), [])

    def test_grade(self):
        g = lambda **k: N.grade(dict({'price': 100, 'size': 1}, **k), GAME)[0]   # noqa: E731
        self.assertEqual(g(market='under', side='under', line=5.5), 'L')
        self.assertEqual(g(market='over', side='over', line=5.5), 'W')
        self.assertEqual(g(market='over', side='CHI-over', team='CHI', line=1.5), 'W')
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
        const ou = (key, at, line, o, u, d) => ({ key, last_update: iso(at), outcomes: [{ name: "Over", description: d, point: line, price: o }, { name: "Under", description: d, point: line, price: u }] });
        const teams = { 1: ["Chicago Blackhawks", "Boston Bruins", 2, 1, 2], 2: ["Dallas Stars", "Utah Mammoth", 3, 1, 2], 3: ["Seattle Kraken", "Buffalo Sabres", 2, 2, 2], 4: ["Ottawa Senators", "New York Rangers", 1, 0, 2], 5: ["Nashville Predators", "Calgary Flames", 0, 2, 1] };
        const ev = (k) => ({ competitions: [{ status: { period: teams[k][4], type: { name: "STATUS_END_PERIOD" } }, competitors: [
          { homeAway: "home", score: String(teams[k][2]), team: { displayName: teams[k][0] } }, { homeAway: "away", score: String(teams[k][3]), team: { displayName: teams[k][1] } }] }] });
        const lines = { 1: (t, b) => [ou("totals", t, 5.5, 130, b ? -150 : -160)], 2: (t) => [ou("team_totals", t, 1.5, -180, 140, "Utah Mammoth"), ou("team_totals", t, 3.5, 110, -140, "Dallas Stars")],
          4: (t) => [ou("totals", t, 3.5, 200, -260)], 5: (t) => [ou("team_totals", t, 1.5, -150, 120, "Nashville Predators")] };
        globalThis.fetch = async (u) => ({ headers: { get: () => "2" }, json: async () => /scoreboard/.test(u) ? { events: [1, 2, 3, 4, 5].map(ev) }
          : /\/events\?/.test(u) ? [1, 2, 3, 4, 5].map((k) => ({ id: String(k), home_team: teams[k][0], away_team: teams[k][1], commence_time: "2027-01-01T20:00:00Z" }))
          : ((k) => ({ bookmakers: ["draftkings", "fanduel", "bovada"].map((b, i) => ({ key: b, markets: lines[k](T + 3e5, i === 2) })).concat([{ key: "betmgm", markets: [ou("totals", T - 9e5, 4.5, 100, -120)] }]) }))(u.match(/events\/(\d)/)[1]) });
        const game = (k) => ({ id: String(k), d: "2027-01-01", st: "2027-01-01T20:00:00Z", home: "H" + k, away: "A" + k, hfull: teams[k][0], afull: teams[k][1], fair: { "2.5": 0.64 } });
        const sp = { espn: "hockey/nhl", oddsapi: "icehockey_nhl", games: [1, 2, 3, 4, 5].map(game), pre: [
            { id: "7", st: "2027-01-02T00:00:00Z", sys: "shutout", team: "NJ", bet: "NJ 1P team total Over 0.5", line: 0.5, price: -140, name: "Shutout bounce-back", record: "r", story: "s" },
            { id: "8", st: "2027-01-02T00:00:00Z", sys: "ml1p", team: "MIN", bet: "MIN 1P moneyline", line: null, price: 110, name: "1P moneyline gap", record: "r", story: "s", wait: true }],
          rules: [{ key: "lead1", name: "one", rec: [444, 249, 31] }, { key: "down2a", name: "two", rec: [181, 103, 16.8] }, { key: "down2b", name: "three", rec: [364, 182, 13] }] };
        (async () => {
          const store = { games: {} }, spent = { used: 0, calls: 0 }, env = { ODDS_API_KEY: "k" };
          const a = await nhlScan(env, sp, store, spent, T, 16), calls0 = spent.calls, b = await nhlScan(env, sp, store, spent, T + 3e5, 16), c = await nhlScan(env, sp, store, spent, T + 42e4, 16);
          teams[5][4] = 2; teams[5][2] = 1;   // the 2nd ends 2-1: a new call for the same game
          lines[5] = (t) => [ou("totals", t + 5e6, 5.5, 130, -160)];
          await nhlScan(env, sp, store, spent, T + 3e6, 16); const d = await nhlScan(env, sp, store, spent, T + 33e5, 16);
          console.log(JSON.stringify({ a: a.msgs, b: b.msgs, c: c.msgs, d: d.msgs, calls0, games: store.games, early: nhlPre(sp, { games: {} }, T, 9) }));
        })();'''
        r = subprocess.run(['node', '-e', code], capture_output=True, text=True, timeout=30)
        self.assertEqual(r.returncode, 0, r.stderr)
        d = json.loads(r.stdout)
        self.assertEqual((len(d['a']), d['calls0'], len(d['b']), d['c'], len(d['d']), d['early']), (1, 0, 3, [], 1, []))
        self.assertIn('NJ 1P team total Over 0.5 (-140)', d['a'][0])
        self.assertNotIn('MIN', d['a'][0])                                 # goalies not confirmed, 2+ hours out
        b = '\n'.join(d['b'])
        self.assertIn('BET 1 UNIT: Under 5.5, live (-160)\nBest price: Bovada -150\nGood to -178', b)
        self.assertIn('after the 2nd\nBET 1 UNIT: Utah Mammoth team total Over 1.5, live (-180)', b)
        self.assertIn('after the 1st\nBET 1 UNIT: Nashville Predators team total Over 1.5, live (-150)', b)
        self.assertIn('3 of 3 books', b)                                   # BetMGM's line is from before the period ended
        self.assertEqual(d['games']['3']['pass'], 'tied')
        self.assertIn('fair is -178', d['games']['4']['pass'])
        self.assertEqual(d['games']['2']['plays'][0]['team'], 'A2')

    def js(self, code):
        src = open(os.path.join(ROOT, 'worker', 'rtyb-admin-worker.js'), encoding='utf-8').read()
        lib = src[src.index('const ESPN_BASE'):src.index('async function halftimeScan(env)')].replace('${PREMIUM_REPO}', 'x')
        r = subprocess.run(['node', '-e', lib + code], capture_output=True, text=True, timeout=30)
        self.assertEqual(r.returncode, 0, r.stderr)
        return json.loads(r.stdout)

    def test_the_stack(self):
        d = self.js(r"""
        const odds = (u) => ({ bookmakers: ["draftkings", "fanduel"].map((b) => ({ key: b, markets: [{ key: "totals", last_update: "2027-01-01T21:00:00Z", outcomes: [{ name: "Over", point: 5.5, price: 200 }, { name: "Under", point: 5.5, price: u }] }] })) });
        const rules = [{ key: "lead1", name: "one", rec: [1, 1, 1] }, { key: "stack1", name: "stk", rec: [2, 1, 1] }, { key: "tired2", name: "tired", rec: [3, 1, 1] }];
        const g = { away: "A", home: "H", afull: "Aa", hfull: "Hh", fair: { "2.5": 0.64 }, sig: { v: { rest: -1, due: -1, move: 1, dow: -1 }, w: [[-1, "Hh played last night"], [1, "Total moved up"]], pick: "over" } };
        const c = (per, u, sig) => nhlCall(rules, { ...g, sig: sig === undefined ? g.sig : sig }, 2, 1, per, odds(u), 0);
        const nba = { base: 1, btot: 110, sig: { v: { due: -1, dow: -1 }, w: [[-1, "x due"]] }, spots: [], hn: "H", an: "A" }, sp = { rules: [{ kind: "stack", market: "under", min: 2, name: "The Stack", rec: [99, 64, 19] }] };
        const best = (l) => ({ home: null, away: null, over: { line: l, price: -110, books: ["a", "b"], of: 2 }, under: { line: l, price: -110, books: ["a", "b"], of: 2 } });
        const t = c(2, -250);
        console.log(JSON.stringify({ one: c(1, -150).play, two: t.play, text: nhlText(g, 2, 1, 2, t.play), steep: c(1, -400), none: c(1, -150, null), fair: c(2, -150, null).play.rule, both: c(2, -150).play.rules,
          nba: [110, 109, 112].map((l) => htCall(sp, nba, best(l), 50, 50).plays.map((p) => [p.bet, p.stack, p.says])) }));""")
        self.assertEqual((d['one']['rule'], d['one']['stack'], d['two']['rule'], d['fair'], d['both']), ('stk', 1, 'tired', 'one', ['tired (3-1, +1u)', 'one (1-1, +1u)']))
        self.assertIn('THE STACK', d['text'])
        self.assertIn('For it: Hh played last night\nAgainst: Total moved up\nOur pick on the game: Over (the other way)', d['text'])
        self.assertTrue('pass' in d['steep'] and 'pass' in d['none'])
        self.assertEqual([len(x) for x in d['nba']], [1, 0, 1])    # a line a point worse takes a vote away
        self.assertIn('The line itself', d['nba'][2][0][2])

    def test_goes_to_his_own_chat(self):
        src = open(os.path.join(ROOT, 'worker', 'rtyb-admin-worker.js'), encoding='utf-8').read()
        self.assertTrue(re.search(r'mine\.length\) await tgSend\(env, mine\.join\([^)]*\)\);', src))


if __name__ == '__main__':
    unittest.main()
