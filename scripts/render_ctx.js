/*
 * One sport's data for the build-time renderers (scripts/render_matchups.js,
 * scripts/render_teams.js): data.json (NHL: sport.json), the odds files of
 * the days around today, the books, streaks.json, trends.json, the Preview
 * days, and the Situational Results engine run as in the browser.
 */
'use strict';
var fs = require('fs');
var path = require('path');
var R = require('./matchup_render.js');
var ROOT = path.join(__dirname, '..');
function readJson(p, fb) { try { return JSON.parse(fs.readFileSync(p, 'utf8')); } catch (e) { return fb; } }

// only the public file to hand: its Premium stand-ins ({pv}) are no cards or streaks
function dropStubs(doc) {
  if (!doc) return doc;
  var real = function(x) { return !(x && x.pv); };
  if (doc.slates) Object.keys(doc.slates).forEach(function(k) { doc.slates[k].cards = (doc.slates[k].cards || []).filter(real); });
  if (doc.running) doc.running = doc.running.filter(real);
  if (doc.tonight && doc.tonight.games) doc.tonight.games.forEach(function(g) { g.s = (g.s || []).filter(real); });
  (doc.records || []).forEach(function(r) { Object.keys(r.list || {}).forEach(function(k) { r.list[k] = r.list[k].filter(real); }); });
  return doc;
}

function load(input) {
  var dir = path.join(ROOT, input.slug);
  var ctx = {
    sport: input.sport, slug: input.slug, label: input.label, root: input.root, today: input.today, now: input.now,
    D: readJson(input.dataFile, {}), prev: input.prevGames || {}, prevLabel: input.prevLabel || '',
    off: !!input.off, seasonLabel: input.seasonLabel || '',
    sources: (readJson(path.join(dir, 'odds.json'), {}) || {}).sources || {},
    // Premium lockdown (Dec 11): the whole files (premium/, the private repo's checkout); the public ones hold stand-ins
    streaks: readJson(path.join(ROOT, 'premium', input.slug, 'streaks.json'), null) || dropStubs(readJson(path.join(dir, 'streaks.json'), null)),
    trends: readJson(path.join(ROOT, 'premium', input.slug, 'trends.json'), null) || dropStubs(readJson(path.join(dir, 'trends.json'), null)),
    previewDays: (readJson(path.join(dir, 'h2h.json'), {}) || {}).previewDays || [],
    odds: {}
  };
  ctx.D.teams = ctx.D.teams || {};
  ctx.D.games = ctx.D.games || {};
  for (var i = -R.WINDOW_BACK_DAYS; i <= R.WINDOW_AHEAD_DAYS; i++) {
    var day = R.addDays(ctx.today, i), f = readJson(path.join(dir, 'odds', day + '.json'), null);
    if (f) ctx.odds[day] = f;
  }
  sit(ctx, input.sport);
  return ctx;
}
// the Situational Results engine (assets/situational.js) and the sport's registry
function sit(ctx, sport) {
  var vm = require('vm');
  var reg = path.join(ROOT, 'assets', 'splits', sport + '.js');
  if (!fs.existsSync(reg)) return;
  var sandbox = { window: {}, console: console, Intl: Intl, Date: Date, Math: Math, JSON: JSON };
  sandbox.window.window = sandbox.window;
  vm.createContext(sandbox);
  var deps = { nba: ['basketball'], wnba: ['basketball'] }[sport] || [];   // build_site.SPLIT_DEPS
  deps.concat([sport, 'sections']).forEach(function(d) {
    vm.runInContext('(function(window) {' + fs.readFileSync(path.join(ROOT, 'assets', 'splits', d + '.js'), 'utf8') + '\n})(window);', sandbox);
  });
  vm.runInContext('(function(window) {' + fs.readFileSync(path.join(ROOT, 'assets', 'situational.js'), 'utf8') + '\n})(window);', sandbox);
  var D = ctx.D, Sit = sandbox.window.RTYBSit;
  if (!Sit) return;
  ctx.sit = Sit.create({ sport: sport, segments: D.segments || [], teams: D.teams, seasons: [{ key: 'current', label: D.seasonLabel, games: D.games }],
    conf: D.conf, rivals: D.rivals, totalCuts: D.totalCuts, tz: D.tz || null, today: ctx.today, ties: sport === 'nhl' || sport === 'mlb',
    comboLocked: function() { return false; }, tonightLocked: function() { return false; }, locked: function() { return false; }, lockHtml: function() { return ''; } });
}
// a past season's context (Dec 6: the team page's season picker): the same
// data with that season's games, season-over layout, its own Situational engine
function archive(ctx, a) {
  var doc = readJson(a.path, {}) || {};
  var D = Object.assign({}, ctx.D, { games: doc.games || {}, seasonLabel: a.label });
  var out = Object.assign({}, ctx, { D: D, prev: {}, prevLabel: '', off: true, seasonLabel: a.label, odds: {}, streaks: null, trends: null, previewDays: [] });
  Object.keys(out).forEach(function(k) { if (k.charAt(0) === '_') delete out[k]; });   // the renderer's caches (_tf...) are the current season's
  sit(out, ctx.sport);
  return out;
}
module.exports = { load: load, readJson: readJson, archive: archive };
