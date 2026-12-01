#!/usr/bin/env node
/*
 * Picks engine v2 (scripts/picks_v2.py): the evidence that lives in the
 * browser engines, as of a date (no lookahead):
 *   Team Trends badges (assets/team_trends.js), by window: season, last10,
 *   venue (home / road), dow
 *   Situational Results (assets/situational.js): the rows a team's game fits
 *   with a 70%+ (or 30% or less) record over 6+ decided games
 *
 *   node scripts/picks_v2_node.js IN.json OUT.json
 *
 * IN:  {sport, data (path to a data.json-shaped file: games by ET date,
 *       segments, fullRun, teams, sport, schedule, conf, rivals, tz,
 *       totalCuts), markets ([[seg, market]]), dates: [ET date], sit: bool,
 *       sitRate, sitMin}
 * OUT: {date: {tt: [{g, side, k, m, w0, id, rate, w, l, units, bs, bk}],
 *              sit: [{g, team, k, mk, label, rec, pct, d}]}}
 *   bs / bk: the card's bet, side (a team side) or kind (O / U / Y / N / T)
 */
'use strict';
var fs = require('fs');
var path = require('path');
var ROOT = path.join(__dirname, '..');
global.window = global.window || {};
var TT = require(path.join(ROOT, 'assets', 'team_trends.js'));
var SIT = require('./sit_check.js');

var input = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
var D = JSON.parse(fs.readFileSync(input.data, 'utf8'));
var dates = Object.keys(D.games || {}).sort();
var SIT_MKT = { ml: 'su', ats: 'ats', total: 'tot', btts: 'btts', rfi: 'rfi' };
var out = {};

// the season as it stood on day d: finished games before it, its own games still to play
function asOf(d) {
  var games = {};
  dates.forEach(function(x) {
    if (x < d) games[x] = D.games[x];
    else if (x === d) {
      games[x] = D.games[x].map(function(g) {
        var c = {};
        for (var key in g) c[key] = g[key];
        c.state = 'pre'; delete c.res; delete c.fr; delete c.as; delete c.hs; delete c.als; delete c.hls;
        return c;
      });
    }
  });
  var D2 = {};
  for (var key in D) D2[key] = D[key];
  D2.games = games;
  return D2;
}

input.dates.forEach(function(d) {
  if (!D.games[d]) return;
  var D2 = asOf(d), day = D2.games[d], res = { tt: [], sit: [] };
  try {
    var E = TT.create(D2, input.markets || []);
    ['season', 'last10', 'venue', 'dow'].forEach(function(w) {
      E.cards({ games: day, before: d }, { win: w }).forEach(function(c) {
        var b = E.bet(c);
        res.tt.push({ g: String(c.g.id), side: c.side, k: c.k, m: c.m, w0: c.w0, id: c.id, rate: c.rate, w: c.w, l: c.l,
                      units: Math.round(c.units * 100) / 100, bs: b.side || null, bk: b.side ? null : b.kind });
      });
    });
  } catch (e) { console.error('picks_v2_node tt ' + input.sport + ' ' + d + ': ' + (e && e.stack || e)); }
  if (input.sit) {
    try {
      var X = SIT.engine(input.sport, D2), rate = input.sitRate || 0.7, min = input.sitMin || 6;
      var segs = X.segs.map(function(s) { return s.key; });
      day.forEach(function(g) {
        ['away', 'home'].forEach(function(side) {
          var slug = g[side];
          if (!(D.teams || {})[slug]) return;
          segs.forEach(function(k) {
            Object.keys(SIT_MKT).forEach(function(m) {
              var mid = SIT_MKT[m];
              if ((input.sitMarkets || []).indexOf(mid) === -1) return;
              X.E.spots(k, slug, g.id, mid).forEach(function(s) {
                var p = String(s.rec).split('-').map(Number), dd = (p[0] || 0) + (p[1] || 0);
                if (dd < min || s.pct == null || (s.pct < rate && s.pct > 1 - rate)) return;
                res.sit.push({ g: String(g.id), team: side, k: k, mk: m, label: s.label, rec: s.rec, pct: Math.round(s.pct * 1000) / 1000, d: dd });
              });
            });
          });
        });
      });
    } catch (e) { console.error('picks_v2_node sit ' + input.sport + ' ' + d + ': ' + (e && e.stack || e)); }
  }
  out[d] = res;
});
fs.writeFileSync(process.argv[3], JSON.stringify(out));
