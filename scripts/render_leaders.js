#!/usr/bin/env node
/*
 * The Leaders section for one sport (home and the sport page, scripts/front.py
 * leaders): scripts/team_render.js leaders(ctx).
 *
 *   node scripts/render_leaders.js IN.json OUT.json
 *
 * IN:  the team pages' input (scripts/render_teams.js) without teams
 * OUT: [[segment key, html]]
 */
'use strict';
var fs = require('fs');
var T = require('./team_render.js');
var C = require('./render_ctx.js');
var input = C.readJson(process.argv[2], null);
if (!input) { console.error('render_leaders: no input'); process.exit(1); }
fs.writeFileSync(process.argv[3], JSON.stringify(T.leaders(C.load(input))));
