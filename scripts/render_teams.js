#!/usr/bin/env node
/*
 * Renders every team page's body for one sport (scripts/build_site.py calls it).
 *
 *   node scripts/render_teams.js IN.json OUT.json
 *
 * IN:  the matchup renderer's input (scripts/render_matchups.js), with
 *      teams: [team key] in place of pairs, off (between seasons) and seasonLabel
 * OUT: {team key: html}
 */
'use strict';
var fs = require('fs');
var T = require('./team_render.js');
var C = require('./render_ctx.js');
var input = C.readJson(process.argv[2], null);
if (!input) { console.error('render_teams: no input'); process.exit(1); }
var ctx = C.load(input);
var out = {};
input.teams.forEach(function(t) {
  try { out[t] = T.page(ctx, t); }
  catch (e) { console.error('render_teams: ' + input.sport + ' ' + t + ': ' + (e && e.stack || e)); process.exitCode = 1; }
});
fs.writeFileSync(process.argv[3], JSON.stringify(out));
