/*
 * Team Trends (Chris, Nov 30): one team's outlier on the slate, the same on
 * the Trends page (assets/sport.js), team pages (scripts/team_render.js) and
 * matchup pages (scripts/matchup_render.js). 70%+ or 30% or less in one
 * segment's market over the season, the last 10, or tonight's split (home /
 * away, as an underdog, on no rest or off a bye, this day of the week).
 *
 *   var tt = RTYBTeamTrends.create(D, markets);   // D: data.json, markets: trends.json markets
 *   tt.cards({games, before}, {only: slug})       // the cards, units first
 *   tt.box(cards, h, {past})                      // the section's HTML (pills, cards, Show more)
 *   RTYBTeamTrends.apply(box)                     // browser: the pills filter it in place
 *
 * Spread sports: Spread and Total only; NHL / MLB: Moneyline, Puck / Run Line,
 * Total, NRFI. A moneyline Steamroller also needs positive units. Records count
 * only games with a line for the market, pushes and tied segments out; NCAAF
 * counts FBS opponents only. One card per team, segment and market: Last 10,
 * then Season, then the split with the most units.
 */
(function(root) {
  'use strict';
  var HI = 0.7, LO = 0.3, FIRST = 1000, STEP = 1000;   // all drawn: the shared pager (assets/access.js) shows 3, then More / Less (Chris, Dec 2)
  var MIN = {
    daily: { season: 8, last10: 10, split: 6, dow: 5 },
    nfl: { season: 5, last10: 0, split: 4, dow: 3 },
    ncaaf: { season: 4, last10: 0, split: 4, dow: 0 }
  };
  // the five badges (Chris, Nov 30): Over Magnet, Brick Wall, Cash Cow, Fade
  // Alert, Day Edge. ids stay the outcome's (fireworks = Over, lockdown =
  // Under, steamroller = covers / wins, dumpster_fire = fade); dow is the
  // day-of-week split
  var BADGES = ['fireworks', 'lockdown', 'steamroller', 'dumpster_fire', 'trading_blows', 'clean_sheet', 'knotted_up'];
  var BADGE = {
    fireworks: { icon: '🎯', name: 'Over Magnet' },
    lockdown: { icon: '🧱', name: 'Brick Wall' },
    steamroller: { icon: '💰', name: 'Cash Cow' },
    dumpster_fire: { icon: '🚨', name: 'Fade Alert' },
    // NHL (Chris, Dec 1): BTTS Yes / BTTS No / the 3-way tie
    trading_blows: { icon: '🔁', name: 'Trading Blows' },
    clean_sheet: { icon: '🥅', name: 'Clean Sheet' },
    knotted_up: { icon: '🪢', name: 'Knotted Up' }
  };
  var TIE_HI = 0.4, TIE_MIN = 8;   // Knotted Up: 40%+ of 1st periods tied, 8+ games (league ~34%)
  var SPLITS = ['dow'];
  var SPLIT = { dow: { icon: '📅', name: 'Day Edge' } };
  // the definition under the pills, for the picked badge
  var DEF = {
    fireworks: 'One team has gone Over in 70% or more of its games in this market.',
    lockdown: 'One team has gone Under in 70% or more of its games in this market.',
    steamroller: 'One team has covered (or won, with positive units) in 70% or more of its games in this market.',
    dumpster_fire: 'One team has covered or won in 30% or fewer of its games in this market. The card backs its opponent.',
    trading_blows: 'Both teams have scored in the 1st period in 70% or more of one team\u2019s games (BTTS Yes).',
    clean_sheet: 'At least one team has been held scoreless in the 1st period in 70% or more of one team\u2019s games (BTTS No).',
    knotted_up: 'One team\u2019s 1st period has ended tied in 40% or more of its games, with a profit at the tie price (3-Way).',
    dow: 'A team that hits 70% or more (or 30% or less) in this market on tonight’s day of the week.'
  };
  // MLB only (its 1st inning market): NRFI / YRFI in the words (Chris, Dec 1)
  var DEF_RFI = {
    fireworks: 'One team has gone Over (or YRFI) in 70% or more of its games in this market.',
    lockdown: 'One team has gone Under (or NRFI) in 70% or more of its games in this market.'
  };
  var DOW_NAME = ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday'];   // singular (Chris, Dec 1)
  var WIN_ORDER = { last10: 0, season: 1 };
  // the definition line: the threshold ("70% or more", "60%+") in the text color (Chris, Dec 1)
  function defHi(html) { return html.replace(/(\d+%(?:\+| or more| or fewer| or less)?)/g, '<span class="def-hi">$1</span>'); }
  function esc(s) {
    return String(s == null ? '' : s).replace(/[&<>"']/g, function(c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  }
  function flip(x) { return x === 'W' ? 'L' : x === 'L' ? 'W' : x; }
  function dow(d) { return new Date(d + 'T12:00:00Z').getUTCDay(); }
  function pct0(x) { return Math.round(x * 100) + '%'; }
  function fmtU(u) { var r = Math.round(u * 100) / 100; return (r > 0 ? '+' : '') + r.toFixed(2) + 'u'; }
  function uCls(u) { var r = Math.round(u * 100) / 100; return r > 0.5 ? 'pos' : r < -0.5 ? 'neg' : 'mid'; }
  function signed(x) { var r = Math.round(x * 10) / 10; return (r > 0 ? '+' : '') + r; }
  function price(p) { return (p > 0 ? '+' : '') + Math.round(p); }

  function create(D, markets) {
    var period = D.sport === 'nhl' || (D.sport === 'mlb' || D.sport === 'ncaabase');
    var FULL = {};
    (D.fullRun || []).forEach(function(s) { FULL[s.key] = 1; });
    var mins = MIN[D.sport] || MIN.daily;
    function segRes(g, k) { return ((FULL[k] ? g.fr : g.res) || {})[k] || null; }
    function segOdds(g, k) { return ((FULL[k] ? g.fo : g.odds) || {})[k] || null; }
    function dates() { return Object.keys(D.games || {}).sort(); }
    var DAY = null;
    function dayOf(g) {
      if (!DAY) { DAY = {}; dates().forEach(function(d) { D.games[d].forEach(function(x) { DAY[x.id] = d; }); }); }
      return DAY[g.id] || '';
    }
    function segTag(k) {
      if (k === 'game') return 'Game';
      var s = (D.segments || []).filter(function(x) { return x.key === k; })[0];
      return s ? s.tag : k.toUpperCase();
    }
    function lineWord() { return (D.sport === 'mlb' || D.sport === 'ncaabase') ? 'Run Line' : D.sport === 'nhl' ? 'Puck Line' : 'Spread'; }
    function mktHead(k, m) {
      var t = segTag(k);
      if (m === 'total') return t + (k === 'game' && period ? ' Total' : ' O/U' + (D.sport === 'nhl' ? ' 1.5' : ''));
      if (m === 'tt') return t + ' Team Total';
      return t + ' ' + ({ ml: 'ML', ats: lineWord(), rfi: 'NRFI', btts: 'BTTS', ml3: 'Tie (3-Way)' }[m] || m);
    }
    function mktName(k, m) {
      if (m === 'total') return k === 'game' && period ? 'Total' : D.sport === 'nhl' ? 'Total 1.5' : 'Total';
      return { ml: 'Moneyline', ats: lineWord(), rfi: 'NRFI / YRFI', btts: 'BTTS', ml3: 'Tie \u00b7 3-Way', tt: 'Team Total' }[m] || m;
    }
    function segName(k) {
      if (k === 'game') return 'Game';
      var s = (D.segments || []).filter(function(x) { return x.key === k; })[0];
      return k === 'f5' ? 'First 5' : s ? s.label : k;
    }
    // the markets per segment: spread sports Spread + Total (no Moneyline)
    function mkts(k) {
      // team totals (Dec 6): each team's own total, Over = W, every sport that has them
      var ok = period ? { ml: 1, ats: 1, total: 1, rfi: 1, btts: 1, ml3: 1, tt: 1 } : { ats: 1, total: 1, tt: 1 }, order = period ? ['ml', 'ats', 'total', 'rfi', 'btts', 'ml3', 'tt'] : ['ats', 'total', 'tt'];
      if (D.sport === 'ncaabase') { ok = { ml: 1, total: 1, ats: 1, tt: 1 }; order = ['ml', 'total', 'ats', 'tt']; }   // College Baseball like MLB: ML · Total · Run Line (Chris, Dec 7)
      var have = {};
      (markets || []).forEach(function(x) { if (x[0] === k && ok[x[1]]) have[x[1]] = 1; });
      return order.filter(function(m) { return have[m]; });
    }
    // the segments: the first ones, then the Game (no 2nd Half)
    function segs() {
      return (D.segments || []).map(function(s) { return s.key; }).concat(FULL.game ? ['game'] : []).filter(function(k) { return mkts(k).length; });
    }
    var DATES = null;
    function rested0(slug, d) {
      if (!DATES) {
        DATES = {};
        dates().forEach(function(x) { D.games[x].forEach(function(g) { [g.away, g.home].forEach(function(s) { (DATES[s] = DATES[s] || []).push(x); }); }); });
      }
      var prev = null;
      (DATES[slug] || []).forEach(function(x) { if (x < d) prev = x; });
      if (!prev) return false;
      var gap = Math.round((Date.parse(d + 'T12:00:00Z') - Date.parse(prev + 'T12:00:00Z')) / 864e5);
      return D.schedule === 'week' ? gap >= 13 : gap <= 1;
    }
    // one team's result in a market: {r: W | L | null (push / tie), u, uf, dog};
    // totals / NRFI: W = the Over / YRFI, u its units, uf the Under's (NRFI's)
    function res(g, k, m, side) {
      var r = segRes(g, k);
      if (!r || !r.sc || r.na) return null;
      var u = r.u || {}, i = side === 'home' ? 1 : 0, o = segOdds(g, k) || {};
      if (m === 'ats' || m === 'ml') {
        var key = m === 'ats' ? 'ats' : 'su', v = r[key], uu = u[key];
        if (!v || v === 'NA' || !uu) return null;   // no line: not counted
        if (side === 'home') v = flip(v);
        var dog = m === 'ats' ? (((o.ats || {})[side] || {}).line > 0) : (typeof (o.ml || {})[side] === 'number' && o.ml[side] > 0);
        return { r: v === 'W' || v === 'L' ? v : null, u: uu[i] || 0, uf: uu[1 - i] || 0, dog: dog };
      }
      if (m === 'total') {
        if (!r.tot || r.tot === 'NA' || !u.tot) return null;
        return { r: r.tot === 'O' ? 'W' : r.tot === 'U' ? 'L' : null, u: u.tot[0] || 0, uf: u.tot[1] || 0 };
      }
      if (m === 'tt') {
        var tv = (r.tt || [])[i];
        if (!tv || tv === 'NA' || !u.tt) return null;
        return { r: tv === 'O' ? 'W' : tv === 'U' ? 'L' : null, u: u.tt[2 * i] || 0, uf: u.tt[2 * i + 1] || 0 };
      }
      if (m === 'rfi') {
        if ((r.rfi !== 'Y' && r.rfi !== 'N') || !u.rfi) return null;
        return { r: r.rfi === 'Y' ? 'W' : 'L', u: u.rfi[0] || 0, uf: u.rfi[1] || 0 };
      }
      if (m === 'btts') {
        if ((r.btts !== 'Y' && r.btts !== 'N') || !u.btts) return null;
        return { r: r.btts === 'Y' ? 'W' : 'L', u: u.btts[0] || 0, uf: u.btts[1] || 0 };
      }
      if (m === 'ml3') {   // u.ml3: [away, home, tie]
        if (!r.su || r.su === 'NA' || !u.ml3) return null;
        return { r: r.su === 'T' || r.su === 'P' ? 'W' : 'L', u: u.ml3[2] || 0, uf: 0 };
      }
      return null;
    }
    var SEQ = {};
    function seqs(before, k) {
      var key = before + '|' + k;
      if (SEQ[key]) return SEQ[key];
      var out = {}, ms = mkts(k), fbs = D.sport === 'ncaaf';
      dates().forEach(function(d) {
        if (d >= before) return;
        D.games[d].forEach(function(g) {
          if (g.state !== 'final') return;
          ['away', 'home'].forEach(function(side) {
            var slug = g[side], opp = g[side === 'away' ? 'home' : 'away'];
            if (fbs && !(D.teams || {})[opp]) return;   // NCAAF: FBS opponents only
            var rr = {}, any = false;
            ms.forEach(function(m) { var x = res(g, k, m, side); if (x) { rr[m] = x; any = true; } });
            if (any) (out[slug] = out[slug] || []).push({ d: d, home: side === 'home', dow: dow(d), rest0: rested0(slug, d), res: rr, g: g, opp: opp });
          });
        });
      });
      return (SEQ[key] = out);
    }
    function tally(list, m) {
      var t = { w: 0, l: 0, u: 0, uf: 0 };
      list.forEach(function(e) {
        var x = e.res[m];
        if (!x) return;
        if (x.r === 'W') t.w++; else if (x.r === 'L') t.l++;
        t.u += x.u; t.uf += x.uf;
      });
      t.n = t.w + t.l;
      t.rate = t.n ? t.w / t.n : null;
      return t;
    }
    function badgeOf(m, t) {
      if (t.rate == null) return null;
      if (m === 'ml3') {   // Knotted Up: 40%+ tied, 8+ games, positive units at the tie price
        return t.n >= TIE_MIN && t.rate >= TIE_HI && t.u > 0 ? { id: 'knotted_up', units: t.u, rate: t.rate, w: t.w, l: t.l } : null;
      }
      if (m === 'btts') {
        if (t.rate >= HI) return { id: 'trading_blows', units: t.u, rate: t.rate, w: t.w, l: t.l };
        if (t.rate <= LO) return { id: 'clean_sheet', units: t.uf, rate: 1 - t.rate, w: t.l, l: t.w };
        return null;
      }
      var pair = m === 'total' || m === 'rfi' || m === 'tt';
      if (t.rate >= HI) {
        if (m === 'ml' && !(t.u > 0)) return null;   // a moneyline win trend needs positive units
        return { id: pair ? 'fireworks' : 'steamroller', units: t.u, rate: t.rate, w: t.w, l: t.l };
      }
      if (t.rate <= LO) return { id: pair ? 'lockdown' : 'dumpster_fire', units: t.uf, rate: pair ? 1 - t.rate : t.rate, w: pair ? t.l : t.w, l: pair ? t.w : t.l };
      return null;
    }
    function candidates(g, side, k, m, before) {
      var slug = g[side], seq = (seqs(before, k)[slug] || []).filter(function(e) { return e.res[m]; }), out = [];
      var d = dayOf(g) || before, o = segOdds(g, k) || {};
      var dogNow = m === 'ats' ? (((o.ats || {})[side] || {}).line > 0) : m === 'ml' ? (typeof (o.ml || {})[side] === 'number' && o.ml[side] > 0) : false;
      function add(w, list, min) {
        if (!min) return;
        var t = tally(list, m);
        if (t.n < min) return;
        var b = badgeOf(m, t);
        if (b) { b.w0 = w; b.slug = slug; b.side = side; b.k = k; b.m = m; b.g = g; b.list = list; b.season = seq; out.push(b); }
      }
      add('season', seq, mins.season);
      if (mins.last10) {
        var dec = seq.filter(function(e) { return e.res[m].r; });
        add('last10', dec.slice(-10), dec.length >= 10 ? mins.last10 : 0);
      }
      add(side, seq.filter(function(e) { return e.home === (side === 'home'); }), g.neutral ? 0 : mins.split);
      if (mins.dow) add('dow', seq.filter(function(e) { return e.dow === dow(d); }), mins.dow);
      return out;
    }
    // the slate's cards (opts.only: one team's; opts.win: one window's), one per team, segment and market, units first
    function cards(slate, opts) {
      opts = opts || {};
      var best = {};
      function better(a, b) {
        var pa = WIN_ORDER[a.w0] != null ? WIN_ORDER[a.w0] : 2, pb = WIN_ORDER[b.w0] != null ? WIN_ORDER[b.w0] : 2;
        if (pa !== pb) return pa < pb;
        return a.units !== b.units ? a.units > b.units : a.rate > b.rate;
      }
      (slate.games || []).forEach(function(g) {
        var before = slate.before || dayOf(g);
        segs().forEach(function(k) {
          mkts(k).forEach(function(m) {
            ['away', 'home'].forEach(function(side) {
              if (opts.only && g[side] !== opts.only) return;
              candidates(g, side, k, m, before).forEach(function(c) {
                if (opts.win && !(c.w0 === opts.win || (opts.win === 'venue' && (c.w0 === 'home' || c.w0 === 'away')))) return;   // one window's cards (tests)
                var id = g.id + '|' + side + '|' + k + '|' + m;
                if (!best[id] || better(c, best[id])) best[id] = c;
              });
            });
          });
        });
      });
      return Object.keys(best).map(function(id) { return best[id]; }).sort(function(a, b) { return (b.units - a.units) || (b.rate - a.rate); });
    }
    function splitTag(c) {
      var w = c.w0;
      // no icons, short words (Chris, Dec 1); the day in 3 letters (spelled out in the i)
      if (w === 'season') return 'Season';
      if (w === 'last10') return 'Last 10';
      if (w === 'home') return 'Home';
      if (w === 'away') return 'Road';
      return DOW_NAME[dow(dayOf(c.g))].slice(0, 3);
    }
    // the bet: {side (a team) | null, kind (for the result), num, word}
    function bet(c) {
      var o = segOdds(c.g, c.k) || {}, pair = c.m === 'total' || c.m === 'rfi';
      if (c.m === 'btts') {
        var yes = c.id === 'trading_blows', bp = (o.btts || {})[yes ? 'yes' : 'no'];
        return { side: null, kind: yes ? 'Y' : 'N', word: yes ? 'BTTS Yes' : 'BTTS No', num: typeof bp === 'number' ? price(bp) : '' };
      }
      if (c.m === 'tt') {   // the team's own total: "Bet BOS TT o28.5"
        var tov = c.id === 'fireworks', tl = (o.tt || {})[c.side];
        return { side: c.side, kind: tov ? 'O' : 'U', word: tov ? 'TT Over' : 'TT Under', num: tl && tl.line != null ? (tov ? 'TT o' : 'TT u') + tl.line : (tov ? 'TT Over' : 'TT Under') };   // no line yet: the word in full (Dec 17)
      }
      if (c.m === 'ml3') {
        var tp = (o.ml3 || {}).draw;
        return { side: null, kind: 'T', word: 'Tie', num: typeof tp === 'number' ? price(tp) : '' };
      }
      if (pair) {
        var over = c.id === 'fireworks';
        if (c.m === 'rfi') return { side: null, kind: over ? 'Y' : 'N', word: over ? 'YRFI' : 'NRFI', num: '' };
        var ln = o.total && o.total.line != null ? String(o.total.line) : D.sport === 'nhl' && c.k !== 'game' ? '1.5' : '';
        return { side: null, kind: over ? 'O' : 'U', word: over ? 'Over' : 'Under', num: ln };
      }
      var side = c.id === 'dumpster_fire' ? (c.side === 'away' ? 'home' : 'away') : c.side, num = '';
      if (c.m === 'ats') { var a = (o.ats || {})[side]; num = a && a.line != null ? signed(a.line) : ''; }
      if (c.m === 'ml') { var p = (o.ml || {})[side]; num = typeof p === 'number' ? price(p) : ''; }
      return { side: side, kind: 'W', word: '', num: num };
    }
    // a finished game's result for the card's bet: hit / miss / push, or null
    function result(c) {
      var b = bet(c), r = segRes(c.g, c.k);
      if (c.g.state !== 'final' || !r || !r.sc || r.na) return null;
      var v = c.m === 'ats' ? r.ats : c.m === 'ml' || c.m === 'ml3' ? r.su : c.m === 'total' ? r.tot : c.m === 'btts' ? r.btts : c.m === 'tt' ? (r.tt || [])[c.side === 'home' ? 1 : 0] : r.rfi;
      if (c.m === 'ml3') return v === 'T' || v === 'P' ? 'hit' : v && v !== 'NA' ? 'miss' : null;
      if (!v || v === 'NA') return null;
      if ((c.m === 'ats' || c.m === 'ml') && b.side === 'home') v = flip(v);   // tt: already the team's own
      return v === b.kind ? 'hit' : v === 'T' || v === 'P' ? 'push' : 'miss';
    }
    // the i: one plain sentence with the team's name (Chris, Dec 1), e.g. "Vegas Golden
    // Knights has won the 1P ML in 70% or more of games played on Tuesday this season."
    function tipText(c) {
      var t = (D.teams || {})[c.slug] || {}, name = t.name || t.short || t.code || String(c.slug).toUpperCase();
      var mk = mktHead(c.k, c.m);
      var what = { fireworks: c.m === 'rfi' ? 'gone YRFI in the' : 'gone Over the', lockdown: c.m === 'rfi' ? 'gone NRFI in the' : 'gone Under the',
        steamroller: (c.m === 'ml' ? 'won' : 'covered') + ' the', dumpster_fire: (c.m === 'ml' ? 'won' : 'covered') + ' the' }[c.id];
      var games = { season: 'its games this season', last10: 'its last 10 games', home: 'its home games this season',
        away: 'its road games this season', dog: 'its games as the underdog this season',
        rest: D.schedule === 'week' ? 'its games off a bye this season' : 'its games on no rest this season',
        dow: 'games played on ' + DOW_NAME[dow(dayOf(c.g))] + ' this season' }[c.w0];
      if (c.id === 'trading_blows' || c.id === 'clean_sheet' || c.id === 'knotted_up') {
        var seg = segName(c.k).toLowerCase();
        var did = { trading_blows: 'seen both teams score in the ' + seg, clean_sheet: 'seen at least one team held scoreless in the ' + seg,
          knotted_up: 'been tied after the ' + seg }[c.id];
        return name + ' has ' + did + ' in ' + (c.id === 'knotted_up' ? '40%' : '70%') + ' or more of ' + games + '.';
      }
      var lead = name + ' has ' + what + ' ' + mk + ' in ';
      return c.id === 'dumpster_fire' ? lead + '30% or fewer of ' + games + ', so the card backs the opponent.'
        : lead + '70% or more of ' + games + '.';
    }
    // the (i)'s split and games (Chris, Dec 17; canvas "Trend info circle", option C): home vs road this season, then
    // the window's last 5 | 10 games, each from the card's bet (a Fade Alert or Brick Wall hits when the team doesn't)
    function infoBody(c) {
      var inv = c.id === 'dumpster_fire' || c.id === 'lockdown' || c.id === 'clean_sheet';
      function hit(e) { var x = e.res[c.m]; if (!x || !x.r) return null; return (x.r === 'W') !== inv ? 'W' : 'L'; }
      function wl(xs) { var w = 0, l = 0; xs.forEach(function(e) { var r = hit(e); if (r === 'W') w++; else if (r === 'L') l++; }); return [w, l]; }
      function cd(slug) { var t = (D.teams || {})[slug] || {}; return t.code || ((D.otherCodes || {})[slug]) || String(slug).toUpperCase().slice(0, 4); }
      var season = (c.season || []).filter(function(e) { return hit(e); });
      var split = [['Home', season.filter(function(e) { return e.home; })], ['Road', season.filter(function(e) { return !e.home; })]].map(function(x) {
        var r = wl(x[1]), n = r[0] + r[1], p = n ? r[0] / n : null;
        return '<span class="ti-box"><span class="ti-lab">' + x[0] + '</span><span class="ti-big' + (p == null ? '' : p >= 0.5 ? ' ti-up' : ' ti-dn') + '">' + (n ? pct0(p) : '-') + '</span><span>' + (n ? r[0] + '-' + r[1] : 'No games') + '</span></span>';
      }).join('');
      var recent = (c.list || []).filter(function(e) { return hit(e); }).slice(-10).reverse();
      if (!recent.length) return '';
      var rows = recent.map(function(e, i) {
        var r = segRes(e.g, c.k) || {}, sc = r.sc && r.sc.length === 2 ? (e.home ? r.sc[1] + '-' + r.sc[0] : r.sc[0] + '-' + r.sc[1]) : '', h = hit(e);
        return '<span class="ti-row"' + (i >= 5 ? ' data-ti-x hidden' : '') + '><span class="ti-d">' + esc(e.d.slice(5).replace('-', '/')) + '</span><span class="ti-g">' +
          esc((e.home ? 'vs ' : '@ ') + cd(e.opp)) + '<span class="ti-m">' + esc(cd(c.slug) + ' ' + (e.home ? 'home' : 'road')) + '</span></span><span class="ti-sc">' + esc(sc) + '</span>' + res(e, h) + '</span>';
      }).join('');
      // totals and team totals read O / U (warm / purple); BTTS and NRFI / YRFI Y / N; the rest W / L (Chris, Dec 17)
      function res(e, h) {
        var raw = (e.res[c.m] || {}).r;
        if (c.m === 'total' || c.m === 'tt') return '<span class="ti-r ti-' + (raw === 'W' ? 'o' : 'u') + '">' + (raw === 'W' ? 'O' : 'U') + '</span>';
        if (c.m === 'btts' || c.m === 'rfi') return '<span class="ti-r ti-' + (raw === 'W' ? 'o' : 'u') + '">' + (raw === 'W' ? 'Y' : 'N') + '</span>';
        return '<span class="ti-r ti-' + h.toLowerCase() + '">' + h + '</span>';
      }
      var a = wl(recent.slice(0, 5)), z = wl(recent);
      return '<span class="ti-split">' + split + '</span><span class="ti-tog"><span role="button" tabindex="0" class="ti-pill on" data-ti-n="5">Last ' + Math.min(5, recent.length) + ' · ' + a[0] + '-' + a[1] + '</span>' +
        (recent.length > 5 ? '<span role="button" tabindex="0" class="ti-pill" data-ti-n="10">Last ' + recent.length + ' · ' + z[0] + '-' + z[1] + '</span>' : '') + '</span>' +
        '<span class="ti-rows">' + rows + '</span><span class="tip-c">' + esc('Scores are ' + cd(c.slug) + "'s first, " + (c.k === 'game' ? 'final' : segName(c.k)) + '. Pushes left out.') + '</span>';
    }
    // one card. h: {team(slug) -> logo + code html, code(slug) -> linked code, logo(slug) -> 16px logo, time(g) -> status text}
    function card(c, h, past) {
      var b = BADGE[c.id], bt = bet(c), rs = past ? result(c) : null;
      var tag = splitTag(c);
      var tip = '<button type="button" class="info-tip" aria-label="About ' + esc(b.name) + '">i<span class="tip-bubble" role="tooltip"><span class="ti"><span class="tip-t">' +
        esc(b.name + ' · ' + tag) + '</span><span class="tip-d">' + esc(tipText(c)) + '</span>' + infoBody(c) + '</span></span></button>';
      var betHtml = bt.side ? 'Bet ' + h.logo(c.g[bt.side]) + ' ' + h.code(c.g[bt.side]) + (bt.num ? ' <span class="tr-num nw">' + esc(bt.num) + '</span>' : '')
        : esc(bt.word) + (bt.num ? ' <span class="tr-num nw">' + esc(bt.num) + '</span>' : '');
      return '<div class="tr-card tt-card" data-seg="' + esc(c.k) + '" data-mk="' + esc(c.m) + '" data-b="' + c.id + '" data-s="' + (SPLIT[c.w0] ? c.w0 : '') + '" data-w="' + c.w0 + '" data-side="' + c.side + '" data-u="' + c.units + '" data-r="' + c.rate + '">' +
        '<div class="tr-top">' + h.team(c.slug) +
        '<span class="tt-split">' + esc(tag) + '</span>' + tip + '</div>' +
        '<div class="tr-rec"><span class="tt-mkt">' + esc(mktHead(c.k, c.m)) + '</span> &middot; <span class="tr-pr' + (c.id === 'dumpster_fire' ? ' tr-pr-bad' : '') + '">' + pct0(c.rate) + ' (' + c.w + '-' + c.l + ')</span> &middot; <span class="' + uCls(c.units) + '">' + fmtU(c.units) + '</span></div>' +
        '<div class="tr-rows"><div class="tr-row"><span class="tr-time">' + esc(past ? 'FINAL' : h.time(c.g)) + '</span>' +
        '<span class="tr-match">' + h.code(c.g.away) + ' @ ' + h.code(c.g.home) + '</span>' +
        '<span class="tr-bet">' + betHtml + (rs ? ' <span class="mt-res mt-r-' + rs + '">' + { hit: 'Hit', miss: 'Miss', push: 'Push' }[rs] + '</span>' : '') + '</span></div></div></div>';
    }
    // the section's body: All | Segment, then Segment · Market (Segment mode),
    // the badge pills with their counts, the cards (units first), Show more
    function box(list, h, opts) {
      opts = opts || {};
      if (!list.length) return '<p class="mx-none tt-empty">' + esc(opts.none || 'No team trends here yet.') + '</p>';
      var ks = segs().filter(function(k) { return list.some(function(c) { return c.k === k; }); });
      var ms = [];
      ks.forEach(function(k) { mkts(k).forEach(function(m) { if (ms.indexOf(m) === -1 && list.some(function(c) { return c.k === k && c.m === m; })) ms.push(m); }); });
      var k0 = ks[0], m0 = ms.filter(function(m) { return list.some(function(c) { return c.k === k0 && c.m === m; }); })[0];
      function row(f, items, cur, label, extra) {
        return '<div class="seg-toggle tr-frow" role="group" aria-label="' + label + '" data-ttf="' + f + '">' + items.map(function(x) {
          return '<button type="button" class="seg-btn" data-v="' + esc(x[0]) + '"' + (x[2] || '') + ' aria-pressed="' + (x[0] === cur) + '">' + x[1] + '</button>';
        }).join('') + '</div>' + (extra || '');
      }
      var segRows = (ks.length > 1 ? row('seg', ks.map(function(k) { return [k, esc(segName(k))]; }), k0, 'Segment') : '') +
        row('mkt', ms.map(function(m) {
          var at = ks.filter(function(k) { return list.some(function(c) { return c.k === k && c.m === m; }); });
          return [m, esc(mktName(at[0], m)), ' data-segs="' + at.join(' ') + '"'];
        }), m0, 'Market') +
        row('side', [['all', 'All'], ['home', 'Home'], ['away', 'Away']], 'all', 'Side');
      var badges = row('b', BADGES.map(function(id) { return [id, esc(BADGE[id].icon + ' ' + BADGE[id].name) + ' <span class="mt-n"></span>']; })
        .concat(SPLITS.map(function(id) { return [id, esc(SPLIT[id].icon + ' ' + SPLIT[id].name) + ' <span class="mt-n"></span>']; })), '', 'Badge');
      var modes = [['all', 'All'], ['seg', 'Segment']];
      var top = '<div class="tr-frow2">' + row('mode', modes, 'all', 'Show') + '<span class="tr-sortl t-label">Sort</span>' + row('sort', [['pct', '%'], ['units', 'Units']], 'pct', 'Sort by') + '</div>';   // % by default (Chris, Dec 1)
      var rfi = list.some(function(c) { return c.m === 'rfi'; }) ? ' data-tt-rfi="1"' : '';
      return '<div class="tt-box"' + rfi + ' data-tt-mode="all" data-tt-sort="pct" data-tt-side="all" data-tt-seg="' + esc(k0) + '" data-tt-mkt="' + esc(m0 || '') + '" data-tt-b="" data-tt-shown="' + FIRST + '" data-tt-step="' + STEP + '">' +
        '<div class="tr-filters">' + top + '<div class="tt-segrows" hidden>' + segRows + '</div>' + badges + '</div>' +
        '<p class="tp-sub mt-def tt-def"></p>' +
        '<div class="tr-cards tt-cards">' + list.map(function(c) { return card(c, h, opts.past); }).join('') + '</div>' +
        '<button type="button" class="tr-more" data-tt-more hidden>More</button>' +
        '<p class="mx-none tt-none" hidden>No team trends here.</p></div>';
    }
    return { cards: cards, box: box, segs: segs, mkts: mkts, bet: bet, result: result, splitTag: splitTag, mktHead: mktHead, tipText: tipText };
  }

  // ---- browser: the pills filter the cards in place (every page)
  var TT_EVERY = 4;   // All view: one team total card in every 4
  function apply(box) {
    function at(f) { return box.getAttribute('data-tt-' + f); }
    var mode = at('mode'), seg = at('seg');
    box.querySelector('.tt-segrows').hidden = mode !== 'seg';
    var first = null, keep = false;
    box.querySelectorAll('[data-ttf="mkt"] [data-v]').forEach(function(b) {
      var on = (' ' + b.getAttribute('data-segs') + ' ').indexOf(' ' + seg + ' ') !== -1;
      b.hidden = !on;
      if (on && !first) first = b.getAttribute('data-v');
      if (on && b.getAttribute('data-v') === at('mkt')) keep = true;
    });
    if (!keep && first) box.setAttribute('data-tt-mkt', first);
    var mkt = at('mkt'), cards = box.querySelectorAll('.tt-card'), counts = {};
    function inView(c) {
      if (mode === 'all') return true;
      var side = at('side');
      return c.getAttribute('data-seg') === seg && c.getAttribute('data-mk') === mkt && (side === 'all' || c.getAttribute('data-side') === side);
    }
    function hasBadge(c, id) { return c.getAttribute('data-b') === id || c.getAttribute('data-s') === id; }
    cards.forEach(function(c) {
      if (!inView(c)) return;
      [c.getAttribute('data-b'), c.getAttribute('data-s')].forEach(function(id) { if (id) counts[id] = (counts[id] || 0) + 1; });
    });
    // the badges with cards here only; the picked one, else the first
    var b = at('b');
    if (!counts[b]) {
      // the first badge with cards here; one with a card that's in the page first (Dec 11 lockdown:
      // a Premium card is a stand-in, [data-pv], until a Premium member's cards come in)
      var ids = BADGES.concat(SPLITS).filter(function(id) { return counts[id]; });
      var real = ids.filter(function(id) {
        return Array.prototype.some.call(cards, function(c) { return inView(c) && hasBadge(c, id) && !c.hasAttribute('data-pv'); });
      });
      b = real[0] || ids[0] || '';
      box.setAttribute('data-tt-b', b);
    }
    box.querySelectorAll('[data-ttf="b"] [data-v]').forEach(function(x) {
      var id = x.getAttribute('data-v');
      x.hidden = !counts[id];
      x.querySelector('.mt-n').textContent = counts[id] || '';
    });
    box.querySelectorAll('[data-ttf]').forEach(function(row) {
      var cur = at(row.getAttribute('data-ttf'));
      row.querySelectorAll('[data-v]').forEach(function(x) { x.setAttribute('aria-pressed', String(x.getAttribute('data-v') === cur)); });
    });
    // Sort: % (the rate, then units) or Units (units, then the rate)
    var byPct = at('sort') === 'pct', grid = box.querySelector('.tt-cards');
    cards = Array.prototype.slice.call(cards).sort(function(p, q) {
      var u = (+q.getAttribute('data-u')) - (+p.getAttribute('data-u')), r = (+q.getAttribute('data-r')) - (+p.getAttribute('data-r'));
      return byPct ? r || u : u || r;
    });
    // All: team totals take at most 1 slot in 4 (Dec 6: they crowded out the sides and totals);
    // a market picked in Segment shows its own cards in plain order
    if (mode === 'all') {
      var main = cards.filter(function(c) { return c.getAttribute('data-mk') !== 'tt'; }),
          tts = cards.filter(function(c) { return c.getAttribute('data-mk') === 'tt'; }), mixed = [];
      while (main.length || tts.length) {
        mixed = mixed.concat(main.splice(0, TT_EVERY - 1));
        if (tts.length) mixed.push(tts.shift());
        if (!main.length) { mixed = mixed.concat(tts); tts = []; }
      }
      cards = mixed;
    }
    cards.forEach(function(c) { grid.appendChild(c); });
    var shown = +at('shown') || FIRST, n = 0;
    cards.forEach(function(c) {
      var on = inView(c) && hasBadge(c, b);
      if (on) n++;
      c.hidden = !on || n > shown;
    });
    box.querySelector('[data-tt-more]').hidden = n <= shown;
    var def = box.querySelector('.tt-def');
    if (def) {   // the badge's name, then its rule, the threshold highlighted (Chris, Dec 1)
      var dt = (box.hasAttribute('data-tt-rfi') && DEF_RFI[b]) || DEF[b] || '', bn = (BADGE[b] || SPLIT[b] || {}).name;
      def.innerHTML = dt ? (bn ? '<span class="def-hi def-name">' + esc(bn) + ':</span> ' : '') + defHi(esc(dt)) : '';
    }
    box.querySelector('.tt-none').hidden = n > 0;
  }
  function wire(doc) {
    if (!doc || doc.__ttWired) return;
    doc.__ttWired = true;
    doc.addEventListener('click', function(e) {
      var t = e.target.closest ? e.target.closest('.tt-box [data-ttf] [data-v], .tt-box [data-tt-more]') : null;
      if (!t) return;
      var box = t.closest('.tt-box');
      if (t.hasAttribute('data-tt-more')) box.setAttribute('data-tt-shown', String((+box.getAttribute('data-tt-shown') || FIRST) + (+box.getAttribute('data-tt-step') || STEP)));
      else {
        box.setAttribute('data-tt-' + t.parentNode.getAttribute('data-ttf'), t.getAttribute('data-v'));
        box.setAttribute('data-tt-shown', String(FIRST));
      }
      apply(box);
    });
    var init = function() { doc.querySelectorAll('.tt-box').forEach(apply); };
    doc.addEventListener('rtyb-premium-filled', init);   // a Premium member's cards came in (Dec 11 lockdown)
    if (doc.readyState === 'loading') doc.addEventListener('DOMContentLoaded', init); else init();
  }
  var API = { create: create, apply: apply, wire: wire, BADGES: BADGES, SPLITS: SPLITS };
  if (typeof module !== 'undefined' && module.exports) module.exports = API;
  if (root) root.RTYBTeamTrends = API;
  if (typeof document !== 'undefined') wire(document);
})(typeof window !== 'undefined' ? window : null);
