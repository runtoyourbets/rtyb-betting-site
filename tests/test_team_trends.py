"""
Team Trends (assets/sport.js, Chris, Nov 30): one team's 70%+ / 30%-or-less
outlier on the slate. The engine is cut out of sport.js and run in Node on
made-up seasons: market scope per sport, the uniform cutoffs with pushes out,
the minimum games per sport and window, the NCAAF FBS filter, the moneyline
units guardrail, Dumpster Fire backing the opponent, and one card per team,
segment and market (Last 10 > Season > splits).
"""
import json
import os
import re
import shutil
import subprocess
import unittest
from datetime import date, timedelta

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def engine():
    src = open(os.path.join(ROOT, 'assets', 'sport.js'), encoding='utf-8').read()
    a = src.index('  // ---------------------------------------------------------------- TEAM TRENDS')
    b = src.index('  function ttState()')
    return src[a:b]


STUBS = r"""
var D, TR, GAME_INDEX = null, GAME_DAY = {};
function esc(s) { return String(s == null ? '' : s); }
function allDates() { return Object.keys(D.games).sort(); }
function frSeg(k) { return k === 'game'; }
function segRes(g, k) { return (g.res || {})[k] || (frSeg(k) ? (g.fr || {})[k] : null); }
function segOdds(g, k) { return (g.odds || {})[k] || (frSeg(k) ? (g.fo || {})[k] : null); }
function flipR(x) { return x === 'W' ? 'L' : x === 'L' ? 'W' : x; }
function findGame(id) { if (!GAME_INDEX) { GAME_INDEX = {}; Object.keys(D.games).forEach(function(d) { D.games[d].forEach(function(g) { GAME_INDEX[g.id] = g; GAME_DAY[g.id] = d; }); }); } return GAME_INDEX[id]; }
function periodFamily() { return D.sport === 'nhl' || D.sport === 'mlb'; }
function trSegs() { return [{ key: '1q' }, { key: 'game' }]; }
function badge() { return ''; }
function codeLink(s) { return s.toUpperCase(); }
function signedLine(x) { return (x > 0 ? '+' : '') + x; }
function priceTxt(p) { return (p > 0 ? '+' : '') + p; }
function tcode(s) { return s.toUpperCase(); }
function mktHead(k, m) { return k + ' ' + m; }
"""


def units(x, a, b):
    """[away, home] (totals: [over, under]) units for a result: the winner +0.91, the loser -1, a push 0."""
    return [0.91, -1] if x == a else [-1, 0.91] if x == b else [0, 0]


def res(ats=None, su=None, tot=None):
    r = {'sc': [1, 0]}
    if ats:
        r['ats'], r.setdefault('u', {})['ats'] = ats, units(ats, 'W', 'L')
    if su:
        r['su'], r.setdefault('u', {})['su'] = su, units(su, 'W', 'L')
    if tot:
        r['tot'], r.setdefault('u', {})['tot'] = tot, units(tot, 'O', 'U')
    return r


def season(results, team='aaa', start=date(2026, 10, 1), step=2, home=False, opp='bbb', seg='1q'):
    """One game per result, `team` away (or home) against `opp`; results are
    (ats, su, tot) from the AWAY team's side, None = no line."""
    games = {}
    for i, (ats, su, tot) in enumerate(results):
        d = (start + timedelta(days=i * step)).isoformat()
        away, hm = (opp, team) if home else (team, opp)
        games.setdefault(d, []).append({'id': f'{team}{i}', 'away': away, 'home': hm, 'state': 'final',
                                        'start': d + 'T23:00:00Z', 'res': {seg: res(ats, su, tot)}})
    return games


def slate(games, d, away='aaa', home='zzz', odds=None):
    games = dict(games)
    games.setdefault(d, []).append({'id': 'tonight', 'away': away, 'home': home, 'state': 'pre', 'start': d + 'T23:00:00Z',
                                    'odds': {'1q': odds or {'ats': {'away': {'line': -1.5}, 'home': {'line': 1.5}}, 'ml': {'away': -120, 'home': 110}, 'total': {'line': 55.5}}}})
    return games


def run(sport, games, markets, teams=None, win='all', seg='all', schedule='day'):
    D = {'sport': sport, 'games': games, 'teams': teams or {}, 'schedule': schedule}
    TR = {'markets': markets}
    d = max(games)
    js = (STUBS + engine() + f"""
D = {json.dumps(D)}; TR = {json.dumps(TR)};
var o = {{ games: D.games[{json.dumps(d)}], before: {json.dumps(d)} }};
console.log(JSON.stringify(ttCards(o, {json.dumps(win)}, {json.dumps(seg)}).map(function(c) {{
  var b = ttBet(c); return {{ id: c.id, w0: c.w0, k: c.k, m: c.m, slug: c.slug, w: c.w, l: c.l, units: Math.round(c.units * 100) / 100, bet: b.side ? c.g[b.side] : b.kind }};
}})));""")
    out = subprocess.run(['node', '-e', js], capture_output=True, text=True)
    if out.returncode:
        raise AssertionError(out.stderr)
    return json.loads(out.stdout)


SPREAD_MK = [['1q', 'ats'], ['1q', 'total'], ['1q', 'ml']]
NHL_MK = [['1q', 'ml'], ['1q', 'total']]


@unittest.skipUnless(shutil.which('node'), 'node is not installed')
class TeamTrendsTest(unittest.TestCase):
    def test_spread_sports_never_show_moneyline(self):
        g = slate(season([(None, 'W', None)] * 12), '2026-11-30')
        self.assertEqual([c for c in run('nba', g, SPREAD_MK) if c['m'] == 'ml'], [])

    def test_70_percent_with_pushes_out(self):
        # 7-3 covering, 2 pushes: 70% of decided games -> Steamroller
        g = slate(season([('W', None, None)] * 7 + [('L', None, None)] * 3 + [('P', None, None)] * 2), '2026-11-30')
        c = [x for x in run('nba', g, SPREAD_MK, win='season') if x['m'] == 'ats']
        self.assertEqual((c[0]['id'], c[0]['w'], c[0]['l']), ('steamroller', 7, 3))

    def test_69_percent_misses(self):
        g = slate(season([('W', None, None)] * 9 + [('L', None, None)] * 4), '2026-11-30')   # 69%
        self.assertEqual([x for x in run('nba', g, SPREAD_MK, win='season') if x['m'] == 'ats'], [])

    def test_daily_season_needs_8_games(self):
        g = slate(season([('W', None, None)] * 7), '2026-11-30')
        self.assertEqual([x for x in run('nba', g, SPREAD_MK, win='season') if x['m'] == 'ats'], [])
        g = slate(season([('W', None, None)] * 8), '2026-11-30')
        self.assertTrue([x for x in run('nba', g, SPREAD_MK, win='season') if x['m'] == 'ats'])

    def test_nfl_needs_5_and_has_no_last_10(self):
        g = slate(season([('W', None, None)] * 5, step=7), '2026-11-30')
        c = run('nfl', g, SPREAD_MK, schedule='week')
        self.assertTrue([x for x in c if x['w0'] == 'season' and x['m'] == 'ats'])
        self.assertFalse([x for x in c if x['w0'] == 'last10'])
        g = slate(season([('W', None, None)] * 4, step=7), '2026-11-30')
        self.assertFalse([x for x in run('nfl', g, SPREAD_MK, win='season', schedule='week') if x['m'] == 'ats'])

    def test_ncaaf_needs_4_fbs_games(self):
        fbs = {'aaa': {}, 'bbb': {}, 'zzz': {}}
        g = season([('W', None, None)] * 4, step=7)                       # 4 FBS games
        g.update(season([('W', None, None)] * 3, step=7, start=date(2026, 8, 1), opp='fcs'))   # FCS: not counted
        c = [x for x in run('ncaaf', slate(g, '2026-11-30'), SPREAD_MK, teams=fbs, win='season', schedule='week') if x['m'] == 'ats']
        self.assertEqual((c[0]['w'], c[0]['l']), (4, 0))
        g = season([('W', None, None)] * 3, step=7)
        g.update(season([('W', None, None)] * 3, step=7, start=date(2026, 8, 1), opp='fcs'))
        self.assertFalse([x for x in run('ncaaf', slate(g, '2026-11-30'), SPREAD_MK, teams=fbs, win='season', schedule='week') if x['m'] == 'ats'])

    def test_day_of_week_needs_5_for_daily_sports(self):
        # Mondays (2026-11-30 is a Monday): every 7 days back
        g = season([('W', None, None)] * 4, step=7, start=date(2026, 10, 26))
        self.assertFalse([x for x in run('nba', slate(g, '2026-11-30'), SPREAD_MK, win='dow') if x['m'] == 'ats'])
        g = season([('W', None, None)] * 5, step=7, start=date(2026, 10, 19))
        self.assertTrue([x for x in run('nba', slate(g, '2026-11-30'), SPREAD_MK, win='dow') if x['m'] == 'ats'])

    def test_nhl_moneyline_win_needs_positive_units(self):
        # 8-2 on the moneyline at heavy prices: -0.2u a win -> no Steamroller
        heavy = [(None, 'W', None)] * 8 + [(None, 'L', None)] * 2
        g = season(heavy)
        for d in g:
            for x in g[d]:
                x['res']['1q']['u']['su'] = [0.2 if x['res']['1q']['su'] == 'W' else -1, 0.5]
        self.assertFalse([x for x in run('nhl', slate(g, '2026-11-30'), NHL_MK, win='season') if x['m'] == 'ml'])
        c = [x for x in run('nhl', slate(season(heavy), '2026-11-30'), NHL_MK, win='season') if x['m'] == 'ml']
        self.assertEqual(c[0]['id'], 'steamroller')

    def test_dumpster_fire_backs_the_opponent(self):
        g = slate(season([('L', None, None)] * 8 + [('W', None, None)] * 2), '2026-11-30')
        c = [x for x in run('nba', g, SPREAD_MK, win='season') if x['m'] == 'ats' and x['slug'] == 'aaa'][0]
        self.assertEqual((c['id'], c['bet']), ('dumpster_fire', 'zzz'))
        self.assertGreater(c['units'], 0)   # the fade's units: the other side's

    def test_totals_fireworks_and_lockdown(self):
        g = slate(season([(None, None, 'O')] * 8 + [(None, None, 'U')] * 2), '2026-11-30')
        self.assertEqual([x['id'] for x in run('nba', g, SPREAD_MK, win='season') if x['m'] == 'total' and x['slug'] == 'aaa'], ['fireworks'])
        g = slate(season([(None, None, 'U')] * 8 + [(None, None, 'O')] * 2), '2026-11-30')
        c = [x for x in run('nba', g, SPREAD_MK, win='season') if x['m'] == 'total' and x['slug'] == 'aaa'][0]
        self.assertEqual((c['id'], c['w'], c['l'], c['bet']), ('lockdown', 8, 2, 'U'))

    def test_one_card_per_team_market_last_10_first(self):
        # 14-4 on the season (78%) and 10-0 over the last 10: one card, Last 10
        g = slate(season([('L', None, None)] * 4 + [('W', None, None)] * 14), '2026-11-30')
        c = [x for x in run('nba', g, SPREAD_MK) if x['m'] == 'ats' and x['slug'] == 'aaa']
        self.assertEqual([x['w0'] for x in c], ['last10'])
        # the Season pill still shows the season's card
        self.assertEqual([x['w0'] for x in run('nba', g, SPREAD_MK, win='season') if x['m'] == 'ats' and x['slug'] == 'aaa'], ['season'])

    def test_games_without_a_line_dont_count(self):
        g = slate(season([('W', None, None)] * 7 + [(None, 'W', None)] * 5), '2026-11-30')   # 7 lined: under 8
        self.assertFalse([x for x in run('nba', g, SPREAD_MK, win='season') if x['m'] == 'ats'])


if __name__ == '__main__':
    unittest.main()
