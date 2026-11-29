#!/usr/bin/env node
/*
 * Renders every matchup page's body for one sport (scripts/h2h.py calls it).
 *
 *   node scripts/render_matchups.js IN.json OUT.json
 *
 * IN:  {sport, slug, label, root, today (ET date), now (ms), dataFile,
 *       prevLabel, prevGames: {date: [game]}, pairs: [[a, b, pageSlug]]}
 * OUT: {pageSlug: {html, state, full, game}}
 * The sport's data: scripts/render_ctx.js.
 */
'use strict';
var fs = require('fs');
var R = require('./matchup_render.js');
var C = require('./render_ctx.js');
var input = C.readJson(process.argv[2], null);
if (!input) { console.error('render_matchups: no input'); process.exit(1); }
var ctx = C.load(input);
var out = {};
input.pairs.forEach(function(p) {
  try { out[p[2]] = R.page(ctx, p[0], p[1]); }
  catch (e) { console.error('render_matchups: ' + input.sport + ' ' + p[2] + ': ' + (e && e.stack || e)); process.exitCode = 1; }
});
fs.writeFileSync(process.argv[3], JSON.stringify(out));
