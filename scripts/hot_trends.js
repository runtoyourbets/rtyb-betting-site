#!/usr/bin/env node
/*
 * Hottest Trends' Matchup and Team picks (Chris, Nov 30; scripts/front.py
 * builds the cards). For each sport: the games still to play on the slate
 * (today; football: the next 7 days), every Matchup Trend (matchup_render's
 * rules) and Team Trend (assets/team_trends.js) on them, best first:
 * Matchup Trends by the two teams' average rate, Team Trends by units, then
 * the rate. The page shows the first whose game hasn't started (FRONT_JS).
 *
 *   node scripts/hot_trends.js IN.json OUT.json
 *
 * IN:  {sports: [{sport, slug, label, dataFile, today, now, weekly}]}
 * OUT: {sport: {matchup: [{id, k, m, label, icon, rate, lines: [{t, word, pct, rec}], bet}],
 *               team: [{id, k, m, badge, icon, name, slug, split, w, l, rate, units, side, word, tip}]}}
 */
'use strict';
var fs = require('fs');
var path = require('path');
var C = require('./render_ctx.js');
var R = require('./matchup_render.js');
var I = R.internals;
var BUFFER = 12;   // candidates per kind, so the next moves up as games start
// the Trends page's order (Chris, Dec 1: the cards match what each section shows first):
// Matchup Trends by label (its pill order), then the rate; Team Trends by badge, then %, then units
var MT_ORDER = ['fireworks', 'lockdown', 'heavyweights', 'dumpster_fire', 'mismatch', 'tug_of_war', 'stalemate'];
var TT_ORDER = ['fireworks', 'lockdown', 'steamroller', 'dumpster_fire', 'trading_blows', 'clean_sheet', 'knotted_up'];

var input = C.readJson(process.argv[2], null);
if (!input) { console.error('hot_trends: no input'); process.exit(1); }
var out = {};
(input.sports || []).forEach(function(sp) {
  try {
    var ctx = C.load({ sport: sp.sport, slug: sp.slug, label: sp.label, root: '', today: sp.today, now: sp.now, dataFile: sp.dataFile });
    var days = sp.weekly ? [0, 1, 2, 3, 4, 5, 6].map(function(i) { return R.addDays(sp.today, i); }) : [sp.today];
    var slate = [];
    days.forEach(function(d) {
      (ctx.D.games[d] || []).forEach(function(g) {
        if (g.state === 'pre' && (!g.start || Date.parse(g.start) > sp.now)) slate.push({ g: g, d: d });
      });
    });
    var labels = ((ctx.trends || {}).tips || {}).matchup_labels || {};
    // Matchup Trends: both teams lean the same way (or opposite); the average rate ranks them
    var mt = [];
    slate.forEach(function(x) {
      I.matchupTrends(ctx, x).forEach(function(t) {
        if (t.k === '2h') return;   // no 2nd Half trends in the cards (Chris, Dec 1)
        var lab = labels[t.id] || {}, parts = String(lab.label || t.id).split(' ');
        var icon = /^[A-Za-z]/.test(parts[0]) ? '' : parts.shift();
        var rates = (t.lines || []).map(function(l) { return l.rate; });
        if (rates.length < 2) return;
        var lo = MT_ORDER.indexOf(t.id);
        mt.push({ id: x.g.id, k: t.k, m: t.m, label: parts.join(' '), icon: icon, rate: (rates[0] + rates[1]) / 2, ord: [lo === -1 ? 99 : lo, -(rates[0] + rates[1]) / 2, 0],
          def: I.labelText(ctx, lab, t.k, t.m === 'btts'), mkt: I.mktTag ? I.mktTag(ctx, t.k, t.m) : '',
          lines: (t.lines || []).map(function(l) { return { t: l.slug, word: l.word, pct: l.pct, rec: l.rec }; }),
          bet: t.id === 'fireworks' ? (t.m === 'btts' ? 'BTTS Yes' : 'Over') : t.id === 'lockdown' ? (t.m === 'btts' ? 'BTTS No' : 'Under') : '' });
      });
    });
    function byOrd(a, b) { for (var i = 0; i < 3; i++) { if (a.ord[i] !== b.ord[i]) return a.ord[i] - b.ord[i]; } return 0; }
    mt.sort(byOrd);
    // Team Trends: the Trends page's engine, units first
    var tt = [], E = I.ttOf(ctx);
    E.cards({ games: slate.map(function(x) { return x.g; }) }).forEach(function(c) {
      var b = E.bet(c);
      var bo = TT_ORDER.indexOf(c.id);
      tt.push({ id: c.g.id, k: c.k, m: c.m, badge: c.id, slug: c.slug, split: E.splitTag(c), w: c.w, l: c.l, rate: c.rate, units: c.units, ord: [bo === -1 ? 99 : bo, -c.rate, -c.units],
        side: b.side, word: b.word, num: b.num, mkt: E.mktHead(c.k, c.m), tip: E.tipText(c) });
    });
    tt.sort(byOrd);
    out[sp.sport] = { matchup: mt.slice(0, BUFFER), team: tt.slice(0, BUFFER) };
    // conference pages (scripts/conferences.py): the same lists for each group's teams
    if (sp.groups) {
      out[sp.sport].groups = {};
      Object.keys(sp.groups).forEach(function(name) {
        var mem = {};
        sp.groups[name].forEach(function(t) { mem[t] = 1; });
        var ids = {};
        slate.forEach(function(x) { if (mem[x.g.away] || mem[x.g.home]) ids[x.g.id] = 1; });
        out[sp.sport].groups[name] = { matchup: mt.filter(function(p) { return ids[p.id]; }).slice(0, BUFFER),
          team: tt.filter(function(p) { return mem[p.slug]; }).slice(0, BUFFER) };
      });
    }
  } catch (e) {
    console.error('hot_trends: ' + sp.sport + ': ' + (e && e.stack || e));
    process.exitCode = 1;
  }
});
fs.writeFileSync(process.argv[3], JSON.stringify(out));
