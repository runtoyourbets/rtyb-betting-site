/*
 * Team pages: /{sport}/teams/{team}/ (Chris's team page rebuild, Nov 28).
 * ONE renderer for every sport, built on the matchup pages' components
 * (scripts/matchup_render.js: section shell, pills and panes, result tags,
 * heat cells, team chips, the records and odds helpers): no copies.
 *
 *   Build time (Node): scripts/render_teams.js -> page(ctx, slug) for every
 *   team; scripts/build_site.py puts the HTML in the page. The browser gets
 *   assets/matchup.js (pills, "Show 10 more"): nothing fetched, no "Loading…".
 *
 * Order: Next Game | Last Game · Season Markets · Current Streaks | Lines &
 * Results · Goalies (NHL) / Starting Pitchers (MLB) · Game Log · Situational
 * Results (then the page's About, FAQ and Betting Guides, written by seo_text).
 * Segments: the first ones, Game, then 2nd Half (spread sports); NHL 1P,
 * Game; MLB 1st Inning, First 5, Game. The 2nd Half has scores and results
 * but no saved lines: its line markets read "-".
 */
(function() {
  'use strict';
  var R = require('./matchup_render.js'), I = R.internals;
  var esc = R.esc, section = R.section, pills = R.pills, pane = R.pane, tag = R.tag, heat = R.heat, badge = R.badge, code = R.code,
      nameHtml = R.nameHtml, teamLink = R.teamLink, teamUrl = R.teamUrl, segRes = R.segRes, segOdds = R.segOdds, mdy = R.mdy;
  var SEG_NAME = R.SEG_NAME, SEG_TAG = R.SEG_TAG;

  // the team pages' segments: the matchup pages' plus the 2nd Half (spread sports), after Game
  function segs(ctx) {
    var s = R.SPORTS[ctx.sport].segs.slice();
    if (R.SPORTS[ctx.sport].family === 'spread' && s.indexOf('2h') === -1 && (ctx.D.fullRun || []).some(function(x) { return x.key === '2h'; })) s.push('2h');
    return s;
  }
  // the 2nd Half: results only (no saved lines): the moneyline as a straight-up result
  function mkts(ctx, k) { return k === '2h' ? ['ats', 'total', 'ml'] : R.markets(ctx.sport, k); }
  function segPills(ctx, group, ks) { return pills(group, ks.map(function(k) { return [k, esc(SEG_NAME[k])]; }), ks[0]); }
  var MIN_N = 5;   // fewer games in a split: the record only, dimmed, no %
  function finalsOf(ctx, slug) { return I.teamFinals(ctx, slug); }
  function gamesOf(tf) { return tf.list.map(function(x) { return x.g; }); }
  // one team's result in a market; the 2nd Half's moneyline counts every game (no lines saved)
  function bet(ctx, g, k, m, slug) {
    if (k === '2h' && m === 'ml' && !((segOdds(g, k) || {}).ml)) {
      var r = segRes(g, k);
      if (!r || !r.sc || !r.su || r.su === 'NA') return null;
      var x = g.home === slug ? I.flipRes(r.su) : r.su;
      return { r: x === 'P' ? 'T' : x, u: null };
    }
    return I.bet(g, k, m, slug);
  }
  function agg(ctx, games, slug, k, m, side) {
    var a = { w: 0, l: 0, t: 0, gp: 0, units: 0, priced: 0 };
    games.forEach(function(g) {
      if ((side === 'home' && g.home !== slug) || (side === 'away' && g.away !== slug)) return;
      var b = bet(ctx, g, k, m, slug);
      if (!b) return;
      a.gp++;
      if (b.r === 'W') a.w++; else if (b.r === 'L') a.l++; else a.t++;
      if (b.u != null) { a.units += b.u; a.priced++; }
    });
    var d = m === 'ml3' ? a.w + a.l + a.t : a.w + a.l;
    a.pct = d ? a.w / d : null;
    a.tiePct = a.gp ? a.t / a.gp : null;
    return a;
  }
  var TIES = { nhl: 1, mlb: 1, nfl: 1 };   // a tied segment is its own result (W-L-T); else a push (W-L-P)
  // a cell: % (bold), the record, units; ties: "W-L-T · Win % · T %"; under 5 games: the record, dimmed
  function cellHtml(ctx, a, m, k) {
    if (!a.gp) return heat(null, '<span class="tp2-dash">-</span>');
    var rec = a.w + '-' + a.l + (a.t ? '-' + a.t : '');
    if (a.gp < MIN_N) return '<div class="mx-heat tp2-thin"><span class="mx-rec nw">' + rec + '</span></div>';
    var units = a.priced ? ' ' + I.unitsHtml(a.units) : '';
    if (m === 'ml' && a.t && TIES[ctx.sport]) {
      return heat(a.pct, '<b class="tp2-p">' + I.pctTxt(a.pct) + '</b> <span class="mx-rec nw">' + rec + '</span><span class="tp2-sub">Win ' + I.pctTxt(a.pct) + ' · T ' + I.pctTxt(a.tiePct) + units + '</span>');
    }
    return heat(a.pct, '<b class="tp2-p">' + I.pctTxt(a.pct) + '</b> <span class="mx-rec nw">' + rec + '</span>' + (units ? '<span class="tp2-sub">' + units + '</span>' : ''));
  }
  // the headers: "Spread %", "Over %", "BTTS Yes %", "Tie %" (the side the % counts)
  function colHead(ctx, k, m) {
    var n = R.mktName(ctx.sport, k, m);
    return n + ({ total: ' · Over', btts: ' · Yes', ml3: '', rfi: '' }[m] || '');
  }
  function teamGamesAll(ctx, slug) {
    return R.allGames(ctx.D.games).filter(function(x) { return x.g.away === slug || x.g.home === slug; });
  }
  function nextOf(ctx, slug) {
    return teamGamesAll(ctx, slug).filter(function(x) { return (x.g.state === 'pre' || x.g.state === 'in') && x.d >= R.addDays(ctx.today, -1); })[0] || null;
  }
  function lastOf(ctx, slug) {
    var f = finalsOf(ctx, slug).list;
    return f[f.length - 1] || null;
  }
  // a game's opponent line: "vs / @" + the opponent's logo and name (linked)
  function oppHtml(ctx, slug, g, size) {
    var home = g.home === slug, opp = home ? g.away : g.home;
    return '<span class="tp2-opp">' + (I.neutral(g) ? 'vs ' : home ? 'vs ' : '@ ') + I.teamChip(ctx, opp, size || 18) + '</span>';
  }
  function matchupLine(ctx, g) {
    return '<span class="tp2-ml">' + teamLink(ctx, g.away, badge(ctx, g.away, 22) + nameHtml(ctx, g.away)) + '<span class="tp2-at">' + (I.neutral(g) ? 'vs' : '@') + '</span>' +
      teamLink(ctx, g.home, badge(ctx, g.home, 22) + nameHtml(ctx, g.home)) + '</span>';
  }

  // ------------------------------------------------------------ 2. NEXT GAME | LAST GAME
  function sideOf(g, slug) { return g.home === slug ? 'home' : 'away'; }
  // Next Game cells: the best current price for the team's side (totals: the Over; BTTS: Yes; NRFI; the Tie)
  function nextCell(ctx, og, x, k, m, slug) {
    var g = x.g;
    var sd = m === 'total' ? 'over' : m === 'btts' ? 'yes' : m === 'rfi' ? 'nrfi' : m === 'ml3' ? 'draw' : sideOf(g, slug);
    var best = og ? I.sideVal(I.ogBlock(og, k, 'best')[m], m, sd) : null;
    if (!best) return '<td class="mc-cell">' + I.oddsCell('', null) + '</td>';
    var who = sd === 'away' || sd === 'home' ? code(ctx, g[sd]) : { over: 'Over', yes: 'Yes', nrfi: 'NRFI', draw: 'Tie' }[sd];
    var bk = I.bestBook(og, k, m, sd, best);
    return '<td class="mc-cell">' + I.oddsCell(I.lineTxt(m, sd, best), best.price) + '<span class="tp2-note">' + esc(who) + (bk ? ' ' + I.bookLogo(ctx, bk, 12) : '') + '</span></td>';
  }
  // Last Game cells: the closing line and price of the side that won, that cell green
  function lastCell(ctx, g, k, m) {
    var r = segRes(g, k), o = segOdds(g, k) || {};
    if (!r || !r.sc || r.na) return '<td class="mc-cell">' + I.oddsCell('', null) + '</td>';
    var v = null, who = '';
    if (m === 'ml' && o.ml && r.su && r.su !== 'NA') {
      if (r.su === 'T' || r.su === 'P') return '<td class="mc-cell mc-p">' + I.oddsCell('Tie', null) + '</td>';
      var w = r.su === 'W' ? 'away' : 'home'; v = { line: code(ctx, g[w]), price: o.ml[w] };
    } else if (m === 'ats' && o.ats && r.ats && r.ats !== 'NA') {
      if (r.ats === 'P') return '<td class="mc-cell mc-p">' + I.oddsCell('Push', null) + '</td>';
      var c = r.ats === 'W' ? 'away' : 'home', a = o.ats[c] || {}; v = { line: code(ctx, g[c]) + ' ' + I.signed(a.line), price: a.price };
    } else if (m === 'total' && o.total && r.tot && r.tot !== 'NA') {
      if (r.tot === 'P') return '<td class="mc-cell mc-p">' + I.oddsCell('Push', null) + '</td>';
      v = { line: (r.tot === 'O' ? 'O ' : 'U ') + o.total.line, price: o.total[r.tot === 'O' ? 'over' : 'under'] };
    } else if (m === 'btts' && o.btts && (r.btts === 'Y' || r.btts === 'N')) {
      v = { line: r.btts === 'Y' ? 'Yes' : 'No', price: o.btts[r.btts === 'Y' ? 'yes' : 'no'] };
    } else if (m === 'rfi' && o.nrfi_yrfi && (r.rfi === 'Y' || r.rfi === 'N')) {
      v = { line: r.rfi === 'Y' ? 'YRFI' : 'NRFI', price: o.nrfi_yrfi[r.rfi === 'Y' ? 'yrfi' : 'nrfi'] };
    } else if (m === 'ml3' && o.ml3 && r.su && r.su !== 'NA') {
      var s3 = r.su === 'W' ? 'away' : r.su === 'L' ? 'home' : 'draw';
      v = { line: s3 === 'draw' ? 'Tie' : code(ctx, g[s3]), price: o.ml3[s3] };
    }
    if (!v) return '<td class="mc-cell">' + I.oddsCell('', null) + '</td>';
    return '<td class="mc-cell mc-w">' + I.oddsCell(v.line, v.price) + '</td>';
  }
  function gameGrid(ctx, x, slug, which) {
    // Next Game: no 2nd Half row (results only; Chris, Nov 29)
    var g = x.g, ks = segs(ctx).filter(function(k) { return which !== 'next' || k !== '2h'; }), og = which === 'next' ? I.oddsGame(ctx, x) : null;
    var allM = [];
    ks.forEach(function(k) { mkts(ctx, k).forEach(function(m) { if (allM.indexOf(m) === -1) allM.push(m); }); });
    // columns: the first segment's markets (NHL Game's Puck Line joins under Spread's column)
    var cols = mkts(ctx, ks[0]).slice();
    ks.forEach(function(k) { mkts(ctx, k).forEach(function(m) { if (cols.indexOf(m) === -1) cols.push(m); }); });
    var head = '<tr><th scope="col" class="mc-st"></th>' + cols.map(function(m) { return '<th scope="col"><span class="mk-h">' + esc(R.mktShort(ctx.sport, ks[0], m).replace(/^F5 /, '')) + '</span></th>'; }).join('') + '</tr>';
    var rows = ks.map(function(k) {
      var sc = R.segScore(ctx, g, k), label = '<span class="tp2-seg">' + esc(SEG_TAG[k]) + '</span>';
      if (which === 'last' && sc) {
        var w = sc[0] > sc[1] ? g.away : sc[1] > sc[0] ? g.home : null, hi = Math.max(sc[0], sc[1]), lo = Math.min(sc[0], sc[1]);
        label += '<span class="tp2-sc">' + (w ? esc(code(ctx, w)) + ' ' : 'Tied ') + hi + '-' + lo + '</span>';
      }
      return '<tr><th scope="row" class="mc-team">' + label + '</th>' + cols.map(function(m) {
        if (mkts(ctx, k).indexOf(m) === -1) return '<td class="mc-cell mc-none"></td>';
        return which === 'next' ? nextCell(ctx, og, x, k, m, slug) : lastCell(ctx, g, k, m);
      }).join('') + '</tr>';
    }).join('');
    return '<table class="mc-grid tp2-grid" style="--mc-n:' + cols.length + '"><thead>' + head + '</thead><tbody>' + rows + '</tbody></table>';
  }
  function nextLast(ctx, slug) {
    var nx = nextOf(ctx, slug), ls = lastOf(ctx, slug), cards = [];
    if (nx) {
      var g = nx.g, chip = g.state === 'in' && R.SHOW_LIVE ? R.liveText(g) : R.dayChip(g.start, nx.d);
      var where = [g.ven, (g.tv || []).join(', ')].filter(Boolean).join(' · ');
      var u = R.pairUrl(ctx, g.away, g.home);
      cards.push('<div class="mx-card tp2-gc"><div class="tp2-gh"><h3 class="mx-h3">Next Game</h3><span class="mx-chip">' + esc(chip) + '</span></div>' + matchupLine(ctx, g) +
        (where ? '<p class="mx-sub">' + esc(where) + '</p>' : '') + gameGrid(ctx, nx, slug, 'next') +
        (u ? '<p class="mx-link"><a class="mu-link" href="' + u + '">Matchup</a></p>' : '') + '</div>');
    } else {
      var tf = finalsOf(ctx, slug), a = agg(ctx, gamesOf(tf), slug, 'game', 'ml', 'all');
      cards.push('<div class="mx-card tp2-gc"><div class="tp2-gh"><h3 class="mx-h3">Next Game</h3><span class="mx-chip">Season over</span></div>' +
        '<p class="mx-none">' + (a.gp ? 'Final record ' + a.w + '-' + a.l + (a.t ? '-' + a.t : '') + '. ' : '') + 'The next season&rsquo;s opener shows here once it&rsquo;s scheduled.</p></div>');
    }
    if (ls) {
      var lg = ls.g, lu = R.pairUrl(ctx, lg.away, lg.home);
      cards.push('<div class="mx-card tp2-gc"><div class="tp2-gh"><h3 class="mx-h3">Last Game</h3><span class="mx-chip">FINAL · ' + esc(mdy(ls.d)) + '</span></div>' + matchupLine(ctx, lg) +
        '<p class="mx-sub">Closing lines' + (lg.as != null ? ' · Final ' + esc(code(ctx, lg.away)) + ' ' + lg.as + '-' + lg.hs + ' ' + esc(code(ctx, lg.home)) : '') + '</p>' +
        gameGrid(ctx, ls, slug, 'last') + (lu ? '<p class="mx-link"><a href="' + lu + '">Recap &rarr;</a></p>' : '') + '</div>');
    }
    return '<section class="mx-sec tp2-nl" id="tp-games" data-mx-sec="Games"><div class="tp2-two">' + cards.join('') + '</div></section>';
  }

  // ------------------------------------------------------------ 3. SEASON MARKETS
  var FOOT = {
    nhl: 'Moneyline: W-L-T, the Win % leaves ties out; T % is how often the period ended tied. Totals 1.5 and BTTS can’t push. Units at the closing price.',
    mlb: 'Moneyline: W-L-T, the Win % leaves ties out. Run line: pushes stay in the record, not the %. Totals: pushes are left out. Units at the closing price.',
    spread: 'Spread and Moneyline: pushes stay in the record, not the %. Totals: pushes are left out. The 2nd Half: results only (no lines saved). Units at the closing price.'
  };
  function seasonMarkets(ctx, slug) {
    var tf = finalsOf(ctx, slug), gs = gamesOf(tf), ks = segs(ctx);
    if (!gs.length) return '';
    var cols = [];
    ks.forEach(function(k) { mkts(ctx, k).forEach(function(m) { if (cols.indexOf(m) === -1) cols.push(m); }); });
    var body = ['all', 'home', 'away'].map(function(side, si) {
      // a column's name from the first segment that has the market (NHL: Game's Puck Line)
      function kOf(m) { return ks.filter(function(k) { return mkts(ctx, k).indexOf(m) !== -1; })[0]; }
      var head = '<tr><th scope="col">Segment</th>' + cols.map(function(m) { return '<th scope="col">' + esc(colHead(ctx, kOf(m), m)) + '</th>'; }).join('') + '</tr>';
      var rows = ks.map(function(k) {
        return '<tr><th scope="row" class="tp2-rs">' + esc(SEG_NAME[k]) + '</th>' + cols.map(function(m) {
          if (mkts(ctx, k).indexOf(m) === -1) return '<td></td>';
          var a = agg(ctx, gs, slug, k, m, side);
          var rk = side === 'all' && !tf.last && a.gp >= MIN_N ? I.leagueRank(ctx, slug, k, m) : null;
          return '<td>' + cellHtml(ctx, a, m, k).replace('</div>', rk && rk <= 5 ? '<span class="tp2-top" title="Top 5 in the league">Top 5</span></div>' : '</div>') + '</td>';
        }).join('') + '</tr>';
      }).join('');
      // phones: one market at a time (the market pills), a line per segment
      var phone = cols.map(function(m, mi) {
        return pane('tsmk', m, mi === 0, ks.filter(function(k) { return mkts(ctx, k).indexOf(m) !== -1; }).map(function(k) {
          return '<div class="mx-prow"><span class="mx-pname">' + esc(SEG_NAME[k]) + '</span>' + cellHtml(ctx, agg(ctx, gs, slug, k, m, side), m, k) + '</div>';
        }).join(''));
      }).join('');
      return pane('tsm', side, si === 0, '<table class="mx-tbl tp2-mk"><thead>' + head + '</thead><tbody>' + rows + '</tbody></table><div class="mx-spots-p">' + phone + '</div>');
    }).join('');
    function kOf2(m) { return ks.filter(function(k) { return mkts(ctx, k).indexOf(m) !== -1; })[0]; }
    var mp = '<div class="mx-spm">' + pills('tsmk', cols.map(function(m) { return [m, esc(colHead(ctx, kOf2(m), m))]; }), cols[0]) + '</div>';
    var lines2h = gs.some(function(g) { var o = segOdds(g, '2h'); return o && Object.keys(o).length; });
    var note = FOOT[ctx.sport] || FOOT.spread;
    if (lines2h) note = note.replace(' The 2nd Half: results only (no lines saved).', '');
    var foot = '<p class="mx-sub">' + esc(note) + '</p>';
    var title = tf.last ? (ctx.prevLabel ? ctx.prevLabel + ' Season · Final' : 'Last Season · Final') : ctx.off ? (ctx.seasonLabel || '') + ' Season · Final' : 'Season Markets';
    return section('markets', title, '<div class="mx-card">' + mp + body + foot + '</div>', { nav: 'Markets', pills: pills('tsm', [['all', 'All'], ['home', 'Home'], ['away', 'Away']], 'all') });
  }

  // ------------------------------------------------------------ 4. CURRENT STREAKS | LINES & RESULTS
  function streaksCard(ctx, slug) {
    var S = ctx.streaks, ks = segs(ctx).filter(function(k) { return k !== '2h'; });
    var label = { ncaab: 'College Basketball', ncaaf: 'College Football' }[ctx.sport] || ctx.label;
    var head = '<div class="tp2-gh"><h3 class="mx-h3">' + (ctx.off ? 'Longest streaks of ' + esc(ctx.seasonLabel || '') : 'Current Streaks') + '</h3></div>';
    var rows = [];
    if (S && S.running && !ctx.off) {
      rows = S.running.filter(function(s) { return s.t === slug && s.v === 'all' && ks.indexOf(s.k) !== -1 && s.n >= (S.min_run || 3); }).sort(function(a, b) { return b.n - a.n; });
    } else if (S && S.records && S.records[0]) {
      var L = S.records[0].list || {};
      Object.keys(L).forEach(function(key) {
        var p = key.split('|');
        if (p[2] !== 'all' || ks.indexOf(p[0]) === -1) return;
        var r = (L[key] || []).filter(function(x) { return x.t === slug; })[0];
        if (r) rows.push({ t: slug, k: p[0], m: p[1], kd: r.kd, n: r.n, a: r.a, b: r.b });
      });
      rows.sort(function(a, b) { return b.n - a.n; });
      rows = rows.slice(0, 8);
    }
    var list = rows.length ? '<ul class="mx-list">' + rows.map(function(s) {
      return '<li class="mx-stk"><span class="sk-len ' + I.heatCls(s.n) + '">' + s.n + '</span><span class="mx-stk-w">' + esc(I.stkWhat(ctx, s)) + ' · ' + s.n + ' straight</span>' +
        (s.a && s.b && ctx.off ? '<span class="mx-rec">' + esc(mdy(s.a) + ' - ' + mdy(s.b)) + '</span>' : '') + '</li>';
    }).join('') + '</ul>' : '<p class="mx-none">No active streaks of ' + ((S && S.min_run) || 3) + ' or more.</p>';
    return '<div class="mx-card tp2-gc">' + head + list + '<p class="mx-link"><a href="' + ctx.root + ctx.slug + '/streaks/">All ' + esc(label) + ' streaks &rarr;</a></p></div>';
  }
  function avg(xs) { return xs.length ? xs.reduce(function(a, b) { return a + b; }, 0) / xs.length : null; }
  // an average American price, through the implied probability
  function avgPrice(xs) {
    if (!xs.length) return null;
    var q = avg(xs.map(function(p) { return p < 0 ? -p / (-p + 100) : 100 / (p + 100); }));
    return q >= 0.5 ? -100 * q / (1 - q) : 100 * (1 - q) / q;
  }
  function tile(label, value, sub) { return '<div class="tp2-tile"><span class="t-label">' + esc(label) + '</span><b>' + value + '</b>' + (sub ? '<span class="tp2-tsub">' + sub + '</span>' : '') + '</div>'; }
  // Lines & Results, per segment: avg moneyline (road under it), avg total (or the ML range), avg scored
  // (allowed under it), avg margin (in wins / losses), the best win, the longest win run
  function linesResults(ctx, slug) {
    var tf = finalsOf(ctx, slug), ks = segs(ctx);
    if (!tf.list.length) return '';
    var word = I.scoreWord(ctx).toLowerCase();
    var panes = ks.map(function(k, i) {
      var list = tf.list.filter(function(x) { var r = segRes(x.g, k); return r && r.sc && !r.na; });
      if (!list.length) return pane('tlr', k, i === 0, '<p class="mx-none">No ' + esc(SEG_NAME[k]) + ' results yet.</p>');
      function sd(x) { return sideOf(x.g, slug); }
      function mine(x) { var sc = segRes(x.g, k).sc; return sd(x) === 'home' ? sc[1] : sc[0]; }
      function theirs(x) { var sc = segRes(x.g, k).sc; return sd(x) === 'home' ? sc[0] : sc[1]; }
      var ml = function(x) { var o = segOdds(x.g, k) || {}; return o.ml && typeof o.ml[sd(x)] === 'number' ? o.ml[sd(x)] : null; };
      var priced = list.filter(function(x) { return ml(x) != null; });
      var road = priced.filter(function(x) { return sd(x) === 'away'; });
      var t1 = tile('Avg ' + SEG_TAG[k] + ' ML', priced.length ? I.priceTxt(avgPrice(priced.map(ml))) : '-', road.length ? 'Road ' + I.priceTxt(avgPrice(road.map(ml))) : 'Road -');
      var tots = list.map(function(x) { var o = segOdds(x.g, k) || {}; return o.total && typeof o.total.line === 'number' ? o.total.line : null; }).filter(function(v) { return v != null; });
      // NHL 1P's total is always 1.5: its ML range says more
      var t2 = ctx.sport === 'nhl' && k !== 'game' || !tots.length
        ? (priced.length >= 2 ? tile(SEG_TAG[k] + ' ML range', I.priceTxt(Math.min.apply(null, priced.map(ml))) + ' to ' + I.priceTxt(Math.max.apply(null, priced.map(ml))), priced.length + ' games') : tile(SEG_TAG[k] + ' ML range', '-', 'No lines saved'))
        : tile('Avg ' + SEG_TAG[k] + ' total', I.num1(avg(tots)), 'Actual ' + I.num1(avg(list.map(function(x) { return mine(x) + theirs(x); }))));
      var t3 = tile('Avg ' + SEG_TAG[k] + ' ' + word, I.num1(avg(list.map(mine))), 'Against ' + I.num1(avg(list.map(theirs))));
      var wins = list.filter(function(x) { return mine(x) > theirs(x); }), losses = list.filter(function(x) { return mine(x) < theirs(x); });
      var t4 = tile('Avg ' + SEG_TAG[k] + ' margin', I.sgn1(avg(list.map(function(x) { return mine(x) - theirs(x); }))),
        'In wins ' + (wins.length ? I.sgn1(avg(wins.map(function(x) { return mine(x) - theirs(x); }))) : '-') + ' · in losses ' + (losses.length ? I.sgn1(avg(losses.map(function(x) { return mine(x) - theirs(x); }))) : '-'));
      var best = wins.slice().sort(function(a, b) { return (mine(b) - theirs(b)) - (mine(a) - theirs(a)); })[0];
      var t5 = best ? tile('Best ' + SEG_TAG[k] + ' win', mine(best) + '-' + theirs(best), oppHtml(ctx, slug, best.g, 14) + ' · ' + esc(mdy(best.d))) : tile('Best ' + SEG_TAG[k] + ' win', '-', 'No wins yet');
      var run = 0, top = 0, a0 = null, from = null, to = null;
      list.forEach(function(x) {
        if (mine(x) > theirs(x)) { if (!run) a0 = x.d; run++; if (run > top) { top = run; from = a0; to = x.d; } } else run = 0;
      });
      var t6 = tile('Longest ' + SEG_TAG[k] + ' win run', top ? String(top) : '-', top ? esc(mdy(from) + ' - ' + mdy(to)) : 'No wins yet');
      return pane('tlr', k, i === 0, '<div class="tp2-tiles">' + t1 + t2 + t3 + t4 + t5 + t6 + '</div>');
    }).join('');
    return '<div class="mx-card tp2-gc"><div class="tp2-gh"><h3 class="mx-h3">Lines &amp; Results</h3>' + segPills(ctx, 'tlr', ks) + '</div>' + panes + '</div>';
  }
  function streaksLines(ctx, slug) {
    var lr = linesResults(ctx, slug);
    return '<section class="mx-sec" id="tp-streaks" data-mx-sec="Streaks"><div class="tp2-two">' + streaksCard(ctx, slug) + lr + '</div></section>';
  }

  // ------------------------------------------------------------ 5. GOALIES / STARTING PITCHERS
  function starters(ctx, slug) {
    if (ctx.sport !== 'nhl' && ctx.sport !== 'mlb') return '';
    var rows = I.starterRows(ctx, slug).filter(function(r) { return r.games.length >= 1; });
    if (!rows.length) return '';
    var nx = nextOf(ctx, slug), cur = nx ? I.starterOf(ctx, nx.g, sideOf(nx.g, slug)) : null;
    if (cur) rows.sort(function(a, b) { return (String(b.p.id) === String(cur.id)) - (String(a.p.id) === String(cur.id)); });
    var ks = R.SPORTS[ctx.sport].segs, mlb = ctx.sport === 'mlb';
    var panes = ks.map(function(k, ki) {
      var ms = mkts(ctx, k).filter(function(m) { return m !== 'ml3'; });
      var extra = ctx.sport === 'nhl' && k !== 'game';
      var head = '<div class="gl-row gl-head"><span class="gl-who t-label">' + (mlb ? 'Pitcher' : 'Goalie') + '</span>' +
        ms.map(function(m) { return '<span class="gl-c t-label">' + esc(R.mktShort(ctx.sport, k, m)) + '</span>'; }).join('') + (extra ? '<span class="gl-c t-label">1P GA / game</span>' : '') + '</div>';
      var list = rows.map(function(r) {
        var hand = mlb && r.p.throws ? ' · ' + (r.p.throws === 'L' ? 'LHP' : 'RHP') : '';
        var cells = ms.map(function(m) { return '<div class="gl-c"><span class="gl-l t-label">' + esc(R.mktShort(ctx.sport, k, m)) + '</span>' + cellHtml(ctx, agg(ctx, r.games, slug, k, m, 'all'), m, k) + '</div>'; }).join('');
        if (extra) {
          var ga = r.games.map(function(g) { var s = segRes(g, k); return s && s.sc ? s.sc[g.home === slug ? 0 : 1] : null; }).filter(function(v) { return v != null; });
          cells += '<div class="gl-c"><span class="gl-l t-label">1P GA / game</span>' + heat(null, ga.length ? (Math.round(avg(ga) * 100) / 100).toFixed(2) : '-') + '</div>';
        }
        return '<div class="gl-row"><div class="gl-who"><span class="gl-nm">' + esc(r.p.name || r.p.last) + '</span><span class="gl-gp">' + r.games.length + (r.games.length === 1 ? ' start' : ' starts') + esc(hand) + '</span></div>' + cells + '</div>';
      }).join('');
      return pane('tst', k, ki === 0, '<div class="gl-list" style="--gl-n:' + (ms.length + (extra ? 1 : 0)) + '">' + head + list + '</div>');
    }).join('');
    // tonight's starter is first, with no tag (Chris, Nov 28)
    return section('starters', mlb ? 'Starting Pitchers' : 'Goalies', '<div class="mx-card">' + panes + '<p class="mx-sub">This season&rsquo;s starts. Records count only games with a line for the market.</p></div>',
      { pills: segPills(ctx, 'tst', ks), nav: mlb ? 'Pitchers' : 'Goalies' });
  }

  // ------------------------------------------------------------ 6. GAME LOG
  var LOG_FIRST = 5, LOG_MORE = 10;
  function gameLog(ctx, slug) {
    var tf = finalsOf(ctx, slug), list = tf.list.slice().reverse(), ks = segs(ctx);
    if (!list.length) return '';
    var panes = ks.map(function(k, ki) {
      var ms = (k === '2h' ? ['su'] : I.logMarkets(ctx, k)).filter(function(m) { return true; });
      var head = '<tr><th scope="col">Game</th>' + ms.map(function(m) { return '<th scope="col">' + esc(m === 'su' ? SEG_TAG[k] : I.colName(ctx, k, m)) + '</th>'; }).join('') + '<th scope="col" class="mx-fin">Final</th></tr>';
      var rows = list.slice(0, LOG_FIRST + LOG_MORE).map(function(x, i) {
        var g = x.g, u = R.pairUrl(ctx, g.away, g.home);
        var fin = g.as != null ? I.teamChip(ctx, g.away, 14) + ' <span class="nw">' + g.as + '-' + g.hs + '</span> ' + I.teamChip(ctx, g.home, 14) : '';
        return '<tr' + (i >= LOG_FIRST ? ' class="tp2-more" hidden' : '') + '><td class="mx-gcol">' + oppHtml(ctx, slug, g, 16) +
          '<span class="mx-at">' + (u ? '<a href="' + u + '">' + esc(mdy(x.d)) + '</a>' : esc(mdy(x.d))) + '</span><span class="mx-fin-m">' + fin + '</span></td>' +
          ms.map(function(m) { return '<td>' + I.marketCell(ctx, g, k, m, slug) + '</td>'; }).join('') + '<td class="mx-fin">' + fin + '</td></tr>';
      }).join('');
      return pane('tlg', k, ki === 0, '<table class="mx-tbl"><thead>' + head + '</thead><tbody>' + rows + '</tbody></table>');
    }).join('');
    var more = list.length > LOG_FIRST ? '<button type="button" class="tr-more" data-mx-more="tp2-more">Show ' + Math.min(LOG_MORE, list.length - LOG_FIRST) + ' more</button>' : '';
    return section('log', 'Game Log', '<div class="mx-card">' + panes + more + (tf.last ? '<p class="mx-sub">Last season (no game yet this season).</p>' : '') + '</div>',
      { pills: segPills(ctx, 'tlg', ks), nav: 'Game Log' });
  }

  // ------------------------------------------------------------ 7. SITUATIONAL RESULTS
  // the situational engine's rows (the team's, 5+ games), grouped; Day of Week and Rest as rows;
  // "Next game" shows only the rows the next game fits (each tagged NEXT)
  var GROUPS = { ha: 'Venue', spread: 'Line', size: 'Line', opp: 'Opponent', rank: 'Opponent', tip: 'Schedule', drop: 'Schedule', ko: 'Schedule', rest: 'Rest', prev: 'Form', goalie: 'Goalie' };
  var ORDER = ['Venue', 'Line', 'Opponent', 'Schedule', 'Day of week', 'Rest', 'Form', 'Goalie'];
  var DAYS = ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday'];
  function restBuckets(sport) {
    if (sport === 'nfl') return { f: 'rest', of: 'oppRest', cells: [['Short week', 0, 5], ['Normal week', 6, 7], ['Extra rest', 8, 999]] };
    if (sport === 'ncaaf') return { f: 'rest', of: 'oppRest', cells: [['Short week', 0, 5], ['Normal week', 6, 8], ['Extra rest', 9, 999]] };
    if (sport === 'mlb') return { f: 'restDays', of: 'oppRestDays', cells: [['No off day', -1, 0], ['After an off day', 1, 999]] };
    return { f: 'restDays', of: 'oppRestDays', cells: [['Back-to-back', 0, 0], ['1 day off', 1, 1], ['2 days off', 2, 2], ['3+ days off', 3, 999]] };
  }
  function situational(ctx, slug) {
    var E = ctx.sit;
    if (!E) return '';
    // the first segments, then Game and (spread sports) the 2nd Half (Chris, Nov 29)
    var ks = segs(ctx), nx = nextOf(ctx, slug);
    var SM = { su: 'ml', tot: 'total', ats: 'ats', btts: 'btts', rfi: 'rfi', ml3: 'ml3' };
    var any = false;
    var panes = ks.map(function(k, ki) {
      var want = R.markets(ctx.sport, k), ms = E.markets.filter(function(m) { return SM[m.id] && want.indexOf(SM[m.id]) !== -1; });   // the segment's own markets
      ms.sort(function(a, b) { return want.indexOf(SM[a.id]) - want.indexOf(SM[b.id]); });
      var fit = {};
      if (nx && nx.g.state === 'pre') E.nextFits(k, slug, nx.g.id).forEach(function(r) { fit[r.id] = 1; });
      var groups = {};
      E.teamTable(k, slug).forEach(function(G) {
        G.rows.forEach(function(xr) {
          var n = GROUPS[G.group.id] || G.group.label || 'Other';
          (groups[n] = groups[n] || []).push({ label: E.label(xr.row, k), agg: xr.agg, next: !!fit[xr.row.id] });
        });
      });
      // Day of week and Rest, from the engine's team-games
      var ctxs = E.contexts(k).filter(function(e) { return e.c.team === slug && e.c.season === 'current'; });
      function tally(list) {
        var a = { gp: list.length };
        ms.forEach(function(m) {
          var x = { a: 0, b: 0, p: 0, d: 0, n: 0, ua: 0, na: 0 };
          list.forEach(function(e) {
            var v = e.r[m.id];
            if (v == null) return;
            x.n++;
            if (m.pair) { if (v === m.pair[0]) x.a++; else if (v === m.pair[1]) x.b++; else x.p++; var ua = e.r[m.id + 'A']; if (ua != null) { x.ua += ua; x.na++; } }
            else { if (v === 'W') x.a++; else if (v === 'L') x.b++; else x.p++; if (e.r[m.id + 'Tie']) x.d++; var u = e.r[m.id + 'U']; if (u != null) { x.ua += u; x.na++; } }
          });
          a[m.id] = x;
        });
        return a;
      }
      var nd = nx ? new Date(nx.g.start).toLocaleDateString('en-US', { weekday: 'long', timeZone: 'America/New_York' }) : null;
      DAYS.forEach(function(d, di) {
        var l = ctxs.filter(function(e) { return e.c.dow === di; });
        if (l.length) (groups['Day of week'] = groups['Day of week'] || []).push({ label: d, agg: tally(l), next: d === nd });
      });
      var RB = restBuckets(ctx.sport);
      [['Team rest: ', RB.f], ['Opponent rest: ', RB.of]].forEach(function(p) {
        RB.cells.forEach(function(c) {
          var l = ctxs.filter(function(e) { var v = e.c[p[1]]; return v != null && v >= c[1] && v <= c[2]; });
          if (l.length) (groups.Rest = groups.Rest || []).push({ label: p[0] + c[0], agg: tally(l), next: false });
        });
      });
      var order = ORDER.filter(function(n) { return groups[n]; }).concat(Object.keys(groups).filter(function(n) { return ORDER.indexOf(n) === -1; }));
      if (!order.length) return pane('tss', k, ki === 0, '<p class="mx-none">No situational results yet.</p>');
      any = true;
      function cell(m, x, gp) {
        if (!x || !x.n) return '<td>' + heat(null, '-') + '</td>';
        var tieCol = m.id === 'ml3';   // the Tie bet: how often the period ended tied (Yes-No)
        var a = tieCol ? x.d : x.a, b = tieCol ? x.n - x.d : x.b, p = tieCol ? 0 : x.p;
        var rec = a + '-' + b + (p ? '-' + p : '');
        if (gp < MIN_N) return '<td><div class="mx-heat tp2-thin"><span class="mx-rec nw">' + rec + '</span></div></td>';
        var pct = a + b ? a / (a + b) : null;
        return '<td>' + heat(pct, '<b class="tp2-p">' + I.pctTxt(pct) + '</b> <span class="mx-rec nw">(' + rec + ')</span>' + (!tieCol && x.na ? '<span class="tp2-sub">' + I.unitsHtml(x.ua) + '</span>' : '')) + '</td>';
      }
      var head = '<tr><th scope="col">Split</th><th scope="col">GP</th>' + ms.map(function(m) { return '<th scope="col">' + esc(R.mktName(ctx.sport, k, SM[m.id])) + '</th>'; }).join('') + '</tr>';
      var rows = order.map(function(n) {
        var some = groups[n].some(function(r) { return r.next; });
        return '<tr class="mx-grp' + (some ? '' : ' tp2-nofit') + '"><th colspan="' + (ms.length + 2) + '">' + esc(n) + '</th></tr>' + groups[n].map(function(r) {
          return '<tr class="' + (r.next ? 'tp2-fit' : 'tp2-nofit') + '"><td>' + esc(r.label) + (r.next ? ' <span class="tp2-next">Next</span>' : '') + '</td><td>' + r.agg.gp + '</td>' +
            ms.map(function(m) { return cell(m, r.agg[m.id], r.agg.gp); }).join('') + '</tr>';
        }).join('');
      }).join('');
      // phones: one market at a time, a line per split (its name, games and one cell)
      var phone = ms.map(function(m, mi) {
        return pane('tssm', SM[m.id], mi === 0, order.map(function(n) {
          var some = groups[n].some(function(r) { return r.next; });
          return '<p class="mx-pgrp' + (some ? '' : ' tp2-nofit') + '">' + esc(n) + '</p>' + groups[n].map(function(r) {
            return '<div class="mx-prow ' + (r.next ? 'tp2-fit' : 'tp2-nofit') + '"><span class="mx-pname">' + esc(r.label) + ' <span class="mx-rec">(' + r.agg.gp + ')</span>' +
              (r.next ? ' <span class="tp2-next">Next</span>' : '') + '</span>' + cell(m, r.agg[m.id], r.agg.gp).replace(/^<td>|<\/td>$/g, '') + '</div>';
          }).join('');
        }).join(''));
      }).join('');
      return pane('tss', k, ki === 0, '<table class="mx-tbl tp2-sit"><thead>' + head + '</thead><tbody>' + rows + '</tbody></table><div class="mx-spots-p">' + phone + '</div>');
    }).join('');
    var ms0 = E.markets.filter(function(m) { return SM[m.id]; }), w0 = R.markets(ctx.sport, ks[0]);
    ms0.sort(function(a, b) { return w0.indexOf(SM[a.id]) - w0.indexOf(SM[b.id]); });
    var mp = '<div class="mx-spm">' + pills('tssm', ms0.map(function(m) { return [SM[m.id], esc(R.mktName(ctx.sport, ks[0], SM[m.id]))]; }), SM[ms0[0].id]) + '</div>';
    if (!any) return '';
    var filt = nx && nx.g.state === 'pre' ? pills('tsf', [['all', 'All splits'], ['next', 'Next game']], 'all') : '';
    return section('sit', 'Situational Results', '<div class="mx-card" data-tsf="all"><div class="mx-pillrow">' + filt + segPills(ctx, 'tss', ks) + mp + '</div>' + panes +
      '<p class="mx-legend"><span class="mx-heat mx-hot">60%+</span><span class="mx-heat mx-cold">40% or less</span><span>Under 5 games: the record only</span></p></div>', { nav: 'Situational' });
  }

  // ------------------------------------------------------------ the page
  function page(ctx, slug) {
    var parts = [nextLast(ctx, slug), seasonMarkets(ctx, slug), streaksLines(ctx, slug), starters(ctx, slug), gameLog(ctx, slug), situational(ctx, slug)].filter(Boolean);
    return '<div class="mx-page tp2-page">' + parts.join('') + '</div>';
  }
  module.exports = { page: page, segs: segs };
})();
