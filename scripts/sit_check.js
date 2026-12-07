/*
 * The Situational Results board (assets/situational.js + assets/splits/)
 * run on one sport's saved data, for the tests (tests/test_situational_board.py):
 *
 *   node scripts/sit_check.js <sport key> <data file>
 *
 * prints JSON: {glossary, boards: {segment: {sides, totals}}, games:
 * {segment: graded games with an O/U result}}. League view, the whole season.
 */
'use strict';
var fs = require('fs');
var path = require('path');
var ROOT = path.join(__dirname, '..');

function engine(sport, D) {
  var vm = require('vm');
  var sandbox = { window: {}, console: console, Intl: Intl, Date: Date, Math: Math, JSON: JSON };
  sandbox.window.window = sandbox.window;
  vm.createContext(sandbox);
  var deps = { nba: ['basketball'], wnba: ['basketball'] }[sport] || [];   // build_site.SPLIT_DEPS
  deps.concat([sport, 'sections']).forEach(function(d) {
    vm.runInContext('(function(window) {' + fs.readFileSync(path.join(ROOT, 'assets', 'splits', d + '.js'), 'utf8') + '\n})(window);', sandbox);
  });
  vm.runInContext('(function(window) {' + fs.readFileSync(path.join(ROOT, 'assets', 'situational.js'), 'utf8') + '\n})(window);', sandbox);
  var segs = (D.segments || []).concat((D.fullRun || []).filter(function(x) { return x.key === 'game' || (x.key === '2h' && sport !== 'nhl' && (sport !== 'mlb' && sport !== 'ncaabase')); }));
  return { segs: segs, E: sandbox.window.RTYBSit.create({ sport: sport, segments: segs, teams: D.teams || {}, seasons: [{ key: 'current', label: D.seasonLabel, games: D.games || {} }],
    conf: D.conf, rivals: D.rivals, totalCuts: D.totalCuts, tz: D.tz || null, today: '2099-01-01',
    comboLocked: function() { return false; }, tonightLocked: function() { return false; }, locked: function() { return false; }, lockHtml: function() { return ''; } }) };
}
module.exports = { engine: engine };

if (require.main === module) {
  var sport = process.argv[2], D = JSON.parse(fs.readFileSync(process.argv[3], 'utf8'));
  var x = engine(sport, D), out = { glossary: x.E.boardGlossary(x.segs[0].key), boards: {}, games: {} };
  var FULL = { game: 1, '2h': 1 };
  x.segs.forEach(function(s) {
    out.boards[s.key] = { sides: x.E.boardHtml(s.key, 'sides', { mode: 'league' }), totals: x.E.boardHtml(s.key, 'totals', { mode: 'league' }) };
    var n = 0;
    Object.keys(D.games || {}).forEach(function(d) {
      (D.games[d] || []).forEach(function(g) {
        var r = ((FULL[s.key] ? g.fr : g.res) || {})[s.key];
        if (g.state === 'postponed' || g.state === 'canceled') return;
        // the first Totals market the segment has: O/U, else NRFI (MLB's 1st inning)
        if (r && r.sc && !r.na && ((r.tot && r.tot !== 'NA') || (s.key === '1i' && (r.rfi === 'Y' || r.rfi === 'N')))) n++;
      });
    });
    out.games[s.key] = n;
  });
  process.stdout.write(JSON.stringify(out));
}

// tier check (tests): for every segment and generated spread-tier row, the
// team-games it counts and their own segment spreads
module.exports.tiers = function(sport, D) {
  var x = engine(sport, D), out = {};
  x.segs.forEach(function(s) {
    var ctx = x.E.contexts(s.key);
    out[s.key] = ['$favSpread', '$dogSpread'].map(function(spec) {
      return x.E.rowsFor(spec, s.key).map(function(row) {
        var ss = ctx.filter(function(e) { return row.test(e.c, {}); }).map(function(e) { return e.c.ss; });
        return { id: row.id, label: row.label, n: ss.length, min: ss.length ? Math.min.apply(null, ss.map(Math.abs)) : null, max: ss.length ? Math.max.apply(null, ss.map(Math.abs)) : null,
                 bad: ss.filter(function(v) { return v == null; }).length };
      });
    });
  });
  return out;
};
