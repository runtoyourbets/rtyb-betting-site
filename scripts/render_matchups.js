#!/usr/bin/env node
/*
 * Renders every matchup page's body for one sport (scripts/h2h.py calls it).
 *
 *   node scripts/render_matchups.js IN.json OUT.json
 *
 * IN:  {sport, slug, label, root, today (ET date), now (ms), dataFile,
 *       prevLabel, prevGames: {date: [game]}, pairs: [[a, b, pageSlug]]}
 * OUT: {pageSlug: {html, state, full, game}}
 *
 * The sport's other files are read here: {slug}/odds.json (the books),
 * {slug}/odds/{day}.json for the days in the window, streaks.json,
 * trends.json, h2h.json (the Preview days) and the Situational Results
 * registry (assets/splits/{sport}.js).
 */
'use strict';
var fs = require('fs');
var path = require('path');
var R = require('./matchup_render.js');

var ROOT = path.join(__dirname, '..');
function readJson(p, fb) { try { return JSON.parse(fs.readFileSync(p, 'utf8')); } catch (e) { return fb; } }

var input = readJson(process.argv[2], null);
if (!input) { console.error('render_matchups: no input'); process.exit(1); }
var dir = path.join(ROOT, input.slug);
var ctx = {
  sport: input.sport, slug: input.slug, label: input.label, root: input.root, today: input.today, now: input.now,
  D: readJson(input.dataFile, {}), prev: input.prevGames || {}, prevLabel: input.prevLabel || '',
  sources: (readJson(path.join(dir, 'odds.json'), {}) || {}).sources || {},
  streaks: readJson(path.join(dir, 'streaks.json'), null),
  trends: readJson(path.join(dir, 'trends.json'), null),
  previewDays: (readJson(path.join(dir, 'h2h.json'), {}) || {}).previewDays || [],
  odds: {}
};
ctx.D.teams = ctx.D.teams || {};
ctx.D.games = ctx.D.games || {};
// the odds files of the days around today (the window's games)
for (var i = -R.WINDOW_BACK_DAYS; i <= R.WINDOW_AHEAD_DAYS; i++) {
  var day = R.addDays(ctx.today, i), f = readJson(path.join(dir, 'odds', day + '.json'), null);
  if (f) ctx.odds[day] = f;
}
// the Situational Results engine (assets/situational.js) and the sport's registry, run as in the browser
(function() {
  var vm = require('vm');
  var reg = path.join(ROOT, 'assets', 'splits', input.sport + '.js');
  if (!fs.existsSync(reg)) return;
  var sandbox = { window: {}, console: console, Intl: Intl, Date: Date, Math: Math, JSON: JSON };
  sandbox.window.window = sandbox.window;
  vm.createContext(sandbox);
  var deps = { nba: ['basketball'], wnba: ['basketball'] }[input.sport] || [];   // build_site.SPLIT_DEPS
  deps.concat([input.sport]).forEach(function(d) {
    vm.runInContext('(function(window) {' + fs.readFileSync(path.join(ROOT, 'assets', 'splits', d + '.js'), 'utf8') + '\n})(window);', sandbox);
  });
  vm.runInContext('(function(window) {' + fs.readFileSync(path.join(ROOT, 'assets', 'situational.js'), 'utf8') + '\n})(window);', sandbox);
  var D = ctx.D, Sit = sandbox.window.RTYBSit;
  if (!Sit) return;
  ctx.sit = Sit.create({ sport: input.sport, segments: D.segments || [], teams: D.teams, seasons: [{ key: 'current', label: D.seasonLabel, games: D.games }],
    conf: D.conf, rivals: D.rivals, totalCuts: D.totalCuts, tz: D.tz || null, today: ctx.today, ties: input.sport === 'nhl' || input.sport === 'mlb',
    comboLocked: function() { return false; }, tonightLocked: function() { return false; }, locked: function() { return false; }, lockHtml: function() { return ''; } });
})();

var out = {};
input.pairs.forEach(function(p) {
  try { out[p[2]] = R.page(ctx, p[0], p[1]); }
  catch (e) { console.error('render_matchups: ' + input.sport + ' ' + p[2] + ': ' + (e && e.stack || e)); process.exitCode = 1; }
});
fs.writeFileSync(process.argv[3], JSON.stringify(out));
