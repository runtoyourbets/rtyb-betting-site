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
  function mkts(ctx, k) { return R.withTT(ctx, k, k === '2h' ? ['ats', 'total', 'ml'] : R.markets(ctx.sport, k)); }
  function segPills(ctx, group, ks) { return pills(group, ks.map(function(k) { return [k, esc(SEG_NAME[k])]; }), ks[0]); }
  // fewer games in a split: the record only, dimmed, no % or color (Chris, Nov 30:
  // 5 for daily sports, 3 for weekly)
  function minN(ctx) { return I.minEdge(ctx); }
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
  // a cell: the % or the units (the section's % / Units pills), then the
  // record; ties only when there were some. Win markets: green 60%+, red 40%
  // or less; O/U and BTTS: the Over / Under colors. Under 5 games: the record, dimmed
  function cellHtml(ctx, a, m, k) {
    if (!a.gp) return heat(null, '<span class="tp2-dash">-</span>');
    var rec = a.w + '-' + a.l + (a.t ? '-' + a.t : '');
    if (a.gp < minN(ctx)) return '<div class="mx-heat tp2-thin"><span class="mx-rec nw">' + rec + '</span></div>';
    var units = a.priced ? I.unitsHtml(a.units) : '-';
    var pair = m === 'total' || m === 'btts' || m === 'rfi' || m === 'tt', p = a.pct;
    var cls = p == null ? '' : pair ? (p >= 0.6 ? ' res-over' : p <= 0.4 ? ' res-under' : '') : (p >= 0.6 ? ' mx-hot' : p <= 0.4 ? ' mx-cold' : '');
    // % view: "55% (6-5-4)"; Units view: "+1.20u (6-5-4)"; ties stay in the record (no separate tie %)
    return '<div class="mx-heat' + cls + '"><span class="sx-pct"><b class="tp2-p">' + I.pctTxt(p) + '</b></span><span class="sx-u"><b class="tp2-p">' + units + '</b></span> ' +
      '<span class="mx-rec nw">(' + rec + ')</span></div>';
  }
  // the headers: O/U (over-under record), BTTS (yes-no), NRFI, the rest by name
  function colHead(ctx, k, m) {
    if (m === 'total') return 'O/U';
    if (m === 'tt') return 'TT O/U';   // the team's own total, its over-under record
    return R.mktName(ctx.sport, k, m);
  }
  function teamGamesAll(ctx, slug) {
    // plus the postseason games whose opponent is still to be decided (data.json tbd; Chris, Dec 7)
    var tbd = (ctx.D.tbd || []).filter(function(x) { return x.g.away === slug || x.g.home === slug; });
    return R.allGames(ctx.D.games).filter(function(x) { return x.g.away === slug || x.g.home === slug; }).concat(tbd)
      .sort(function(a, b) { return a.d < b.d ? -1 : a.d > b.d ? 1 : String(a.g.start || '') < String(b.g.start || '') ? -1 : 1; });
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
    if (m === 'tt') {   // the team's own total: its best Over (as the Total column shows the Over)
      var tv = og ? R.ttVal(I.ogBlock(og, k, 'best').tt, sideOf(g, slug)) : null;
      if (!tv) return '<td class="mc-cell">' + I.oddsCell('', null) + '</td>';
      var tbk = null, rows = I.ogBlock(og, k, 'books').tt || {};
      Object.keys(rows).forEach(function(b) { var w = R.ttVal(rows[b], sideOf(g, slug)); if (!tbk && w && w.line === tv.line && w.price === tv.price) tbk = b; });
      return '<td class="mc-cell">' + I.oddsCell('O ' + I.num1(tv.line), tv.price) + '<span class="tp2-note">' + esc(code(ctx, slug)) + (tbk ? ' ' + I.bookLogo(ctx, tbk, 12) : '') + '</span></td>';
    }
    var sd = m === 'total' ? 'over' : m === 'btts' ? 'yes' : m === 'rfi' ? 'nrfi' : m === 'ml3' ? 'draw' : sideOf(g, slug);
    var best = og ? I.sideVal(I.ogBlock(og, k, 'best')[m], m, sd) : null;
    if (!best) return '<td class="mc-cell">' + I.oddsCell('', null) + '</td>';
    var who = sd === 'away' || sd === 'home' ? code(ctx, g[sd]) : { over: 'Over', yes: 'Yes', nrfi: 'NRFI', draw: 'Tie' }[sd];
    var bk = I.bestBook(og, k, m, sd, best);
    return '<td class="mc-cell">' + I.oddsCell(I.lineTxt(m, sd, best), best.price) + '<span class="tp2-note">' + esc(who) + (bk ? ' ' + I.bookLogo(ctx, bk, 12) : '') + '</span></td>';
  }
  // Last Game cells (Chris, Nov 30): THIS team's line and price; the win
  // color only when it went this team's way (won the segment, covered),
  // transparent otherwise; totals: the Over or Under color, as on Matchups
  function lastCell(ctx, g, k, m, slug) {
    var r = segRes(g, k), o = segOdds(g, k) || {}, sd = sideOf(g, slug), home = sd === 'home';
    // every cell keeps the team-code line (empty when none), so the boxes line up across the row (Chris, Dec 14)
    function cell(line, price, cls, who) { return '<td class="mc-cell' + (cls ? ' ' + cls : '') + '">' + I.oddsCell(line, price) + '<span class="tp2-note">' + (who ? esc(who) : '&nbsp;') + '</span></td>'; }
    if (!r || !r.sc || r.na) return cell('', null);
    function mineRes(x) { return home ? I.flipRes(x) : x; }
    if (m === 'ml' && o.ml && r.su && r.su !== 'NA') {
      var x = mineRes(r.su);
      return cell(I.priceTxt(o.ml[sd]), null, x === 'W' ? 'mc-w' : '', code(ctx, slug));
    }
    if (m === 'ats' && o.ats && r.ats && r.ats !== 'NA') {
      var a = o.ats[sd] || {}, y = mineRes(r.ats);
      return cell(I.signed(a.line), a.price, y === 'W' ? 'mc-w' : '', code(ctx, slug));
    }
    if (m === 'total' && o.total && r.tot && r.tot !== 'NA') {
      if (r.tot === 'P') return cell('P ' + o.total.line, null);
      return cell((r.tot === 'O' ? 'O ' : 'U ') + o.total.line, o.total[r.tot === 'O' ? 'over' : 'under'], r.tot === 'O' ? 'mc-o' : 'mc-u');
    }
    if (m === 'btts' && o.btts && (r.btts === 'Y' || r.btts === 'N')) {
      return cell(r.btts === 'Y' ? 'Yes' : 'No', o.btts[r.btts === 'Y' ? 'yes' : 'no'], r.btts === 'Y' ? 'mc-o' : 'mc-u');
    }
    if (m === 'rfi' && o.nrfi_yrfi && (r.rfi === 'Y' || r.rfi === 'N')) {
      return cell(r.rfi === 'Y' ? 'YRFI' : 'NRFI', o.nrfi_yrfi[r.rfi === 'Y' ? 'yrfi' : 'nrfi'], r.rfi === 'Y' ? 'mc-o' : 'mc-u');
    }
    if (m === 'tt') {   // this team's own total: the side that happened, Over warm / Under cool
      var tq = (o.tt || {})[sd], tx = (r.tt || [])[home ? 1 : 0];
      if (tq && typeof tq.line === 'number' && tx && tx !== 'NA') {
        if (tx === 'P') return cell('P ' + I.num1(tq.line), null);
        return cell((tx === 'O' ? 'O ' : 'U ') + I.num1(tq.line), tq[tx === 'O' ? 'over' : 'under'], tx === 'O' ? 'mc-o' : 'mc-u');
      }
      return cell('', null);
    }
    if (m === 'ml3' && o.ml3 && r.su && r.su !== 'NA') {
      var z = mineRes(r.su);
      return cell(I.priceTxt(o.ml3[sd]), null, z === 'W' ? 'mc-w' : '', code(ctx, slug));
    }
    return cell('', null);
  }
  function gameGrid(ctx, x, slug, which) {
    // Next Game: no 2nd Half row (results only; Chris, Nov 29)
    var g = x.g, ks = segs(ctx).filter(function(k) { return which !== 'next' || k !== '2h'; }), og = which === 'next' ? I.oddsGame(ctx, x) : null;
    var allM = [];
    ks.forEach(function(k) { mkts(ctx, k).forEach(function(m) { if (allM.indexOf(m) === -1) allM.push(m); }); });
    // columns: the first segment's markets (NHL Game's Puck Line joins under Spread's column)
    var cols = mkts(ctx, ks[0]).slice();
    ks.forEach(function(k) { mkts(ctx, k).forEach(function(m) { if (cols.indexOf(m) === -1) cols.push(m); }); });
    if (cols.indexOf('tt') !== -1) cols = cols.filter(function(m) { return m !== 'tt'; }).concat(['tt']);   // TT last
    // phones: a 6-column grid (NHL) drops TT, which Season Markets and the Game Log still show (Dec 5)
    var ttc = function(m) { return m === 'tt' && cols.length >= 6 ? ' class="tp2-ttc"' : ''; };
    var head = '<tr><th scope="col" class="mc-st"></th>' + cols.map(function(m) { return '<th scope="col"' + ttc(m) + '><span class="mk-h">' + esc(R.mktShort(ctx.sport, ks[0], m).replace(/^F5 /, '')) + '</span></th>'; }).join('') + '</tr>';
    var rows = ks.map(function(k) {
      var sc = R.segScore(ctx, g, k), label = '<span class="tp2-seg">' + esc(SEG_TAG[k]) + '</span>';
      if (which === 'last' && sc) {
        var w = sc[0] > sc[1] ? g.away : sc[1] > sc[0] ? g.home : null, hi = Math.max(sc[0], sc[1]), lo = Math.min(sc[0], sc[1]);
        label += '<span class="tp2-sc">' + (w ? esc(code(ctx, w)) + ' ' : 'Tied ') + hi + '-' + lo + '</span>';
      }
      return '<tr data-seg-row="' + k + '"><th scope="row" class="mc-team">' + label + '</th>' + cols.map(function(m) {
        if (mkts(ctx, k).indexOf(m) === -1) return '<td class="mc-cell mc-none' + (ttc(m) ? ' tp2-ttc' : '') + '"></td>';   // an empty slot (no box)
        var c = which === 'next' ? nextCell(ctx, og, x, k, m, slug) : lastCell(ctx, g, k, m, slug);
        return ttc(m) ? c.replace('class="mc-cell', 'class="mc-cell tp2-ttc') : c;
      }).join('') + '</tr>';
    }).join('');
    return '<table class="mc-grid tp2-grid" style="--mc-n:' + cols.length + '"><thead>' + head + '</thead><tbody>' + rows + '</tbody></table>';
  }
  // Next Game's odds (Chris, Dec 11): the matchup page's layout: segment pills, both teams, no sportsbook logos
  function nextOdds(ctx, nx) {
    var og = I.oddsGame(ctx, nx);
    if (!og || !nextPriced(ctx, nx)) return '';
    var ks = segs(ctx).filter(function(k) { return k !== '2h' && I.ogLined(og, k); });
    if (!ks.length) return '';
    return R.segPills(ctx, 'tnext', ks) + ks.map(function(k, i) { return R.pane('tnext', k, i === 0, I.oddsPane(ctx, og, nx, k)); }).join('');
  }
  // the next game's odds are posted (any segment has a best price)
  function nextPriced(ctx, nx) {
    var og = I.oddsGame(ctx, nx);
    return !!og && segs(ctx).some(function(k) { var b = I.ogBlock(og, k, 'best'); return Object.keys(b).some(function(m) { return b[m] && Object.keys(b[m]).length; }); });
  }
  function nextLast(ctx, slug) {
    var nx = nextOf(ctx, slug), ls = lastOf(ctx, slug), cards = [];
    // Next Game: every team with a game still to play (Chris, Dec 7), the grid once its odds are posted
    if (nx) {
      var g = nx.g, chip = g.state === 'in' && R.SHOW_LIVE ? R.liveText(g) : R.dayChip(g.start, nx.d);
      var where = [g.ven, (g.tv || []).join(', ')].filter(Boolean).join(' · ');
      var u = g.tbd ? null : R.pairUrl(ctx, g.away, g.home);
      cards.push('<div class="mx-card tp2-gc"><div class="tp2-gh"><h3 class="mx-h3">Next Game</h3><span class="mx-chip">' + esc(chip) + '</span></div>' + matchupLine(ctx, g) +
        (g.note ? '<p class="mx-sub">' + esc(g.note) + '</p>' : '') +
        (where ? '<p class="mx-sub">' + esc(where) + '</p>' : '') + nextOdds(ctx, nx) +
        (u ? '<p class="mx-link"><a class="mu-link" href="' + u + '">Matchup</a></p>' : '') + '</div>');
    } else {
      // the final record straight up, from the scores (every final, lined or not)
      var tf = finalsOf(ctx, slug), a = { gp: 0, w: 0, l: 0, t: 0 };
      teamGamesAll(ctx, slug).forEach(function(x) {
        var g = x.g, h = g.home === slug;
        if ((g.state !== 'final' && g.state !== 'post') || g.as == null || g.hs == null) return;
        var me = h ? g.hs : g.as, op = h ? g.as : g.hs;
        a.gp++; if (me > op) a.w++; else if (me < op) a.l++; else a.t++;
      });
      cards.push('<div class="mx-card tp2-gc"><div class="tp2-gh"><h3 class="mx-h3">Next Game</h3><span class="mx-chip">Season over</span></div>' +
        '<p class="mx-none">' + (a.gp ? 'Final record ' + a.w + '-' + a.l + (a.t ? '-' + a.t : '') + '. ' : '') + 'The next season&rsquo;s opener shows here once it&rsquo;s scheduled.</p></div>');
    }
    if (ls) {
      var lg = ls.g, lu = R.pairUrl(ctx, lg.away, lg.home);
      cards.push('<div class="mx-card tp2-gc"><div class="tp2-gh"><h3 class="mx-h3">Last Game</h3><span class="mx-chip">FINAL · ' + esc(mdy(ls.d)) + '</span></div>' + matchupLine(ctx, lg) +
        (lg.as != null ? '<p class="mx-sub">Final ' + esc(code(ctx, lg.away)) + ' ' + lg.as + '-' + lg.hs + ' ' + esc(code(ctx, lg.home)) + '</p>' : '') +   // no "Closing lines" (Chris, Dec 14)
        gameGrid(ctx, ls, slug, 'last') + (lu ? '<p class="mx-link"><a href="' + lu + '">Recap &rarr;</a></p>' : '') + '</div>');
    }
    if (!cards.length) return '';
    return '<section class="mx-sec tp2-nl" id="tp-games" data-mx-sec="Games"><div class="tp2-two' + (cards.length === 1 ? ' tp2-one' : '') + '">' + cards.join('') + '</div></section>';
  }

  // ------------------------------------------------------------ 3. SEASON MARKETS
  var FOOT = {
    nhl: 'Moneyline: W-L-T, the Win % leaves ties out; T % is how often the period ended tied. Totals 1.5 and BTTS can’t push. Units at the closing price.',
    mlb: 'Moneyline: W-L-T, the Win % leaves ties out. Run line: pushes stay in the record, not the %. Totals: pushes are left out. Units at the closing price.',
    spread: 'Spread and Moneyline: pushes stay in the record, not the %. Totals: pushes are left out. The 2nd Half: results only (no lines saved). Units at the closing price.',
    ncaabase: 'Run line: pushes stay in the record, not the %. Totals: pushes are left out. Every market is the full game. Units at the closing price.'
  };
  var FOOT_TT = ' TT: the team’s own total (O-U, the Over %); pushes are left out.';
  function seasonMarkets(ctx, slug) {
    var tf = finalsOf(ctx, slug), gs = gamesOf(tf), ks = segs(ctx);
    if (!gs.length) return '';
    var cols = [];
    ks.forEach(function(k) { mkts(ctx, k).forEach(function(m) { if (cols.indexOf(m) === -1) cols.push(m); }); });
    if (cols.indexOf('tt') !== -1) cols = cols.filter(function(m) { return m !== 'tt'; }).concat(['tt']);   // TT last
    // the rows: one per segment; College Baseball (Chris, Dec 7) All Games · Regular Season · Postseason
    var rowSpec = ks.map(function(k) { return { k: k, name: SEG_NAME[k], gs: gs }; });
    if (ctx.sport === 'ncaabase') {
      var post = gs.filter(function(g) { return g.post; });
      rowSpec = [{ k: 'game', name: 'All Games', gs: gs }, { k: 'game', name: 'Regular Season', gs: gs.filter(function(g) { return !g.post; }) }]
        .concat(post.length ? [{ k: 'game', name: 'Postseason', gs: post }] : []);
    }
    var body = ['all', 'home', 'away'].map(function(side, si) {
      // a column's name from the first segment that has the market (NHL: Game's Puck Line)
      function kOf(m) { return ks.filter(function(k) { return mkts(ctx, k).indexOf(m) !== -1; })[0]; }
      var head = '<tr><th scope="col">' + (ctx.sport === 'ncaabase' ? 'Games' : 'Segment') + '</th>' + cols.map(function(m) { return '<th scope="col">' + esc(colHead(ctx, kOf(m), m)) + '</th>'; }).join('') + '</tr>';
      var rows = rowSpec.map(function(r) {
        var k = r.k;
        return '<tr data-seg-row="' + k + '"><th scope="row" class="tp2-rs">' + esc(r.name) + '</th>' + cols.map(function(m) {
          if (mkts(ctx, k).indexOf(m) === -1) return '<td></td>';
          return '<td>' + cellHtml(ctx, agg(ctx, r.gs, slug, k, m, side), m, k) + '</td>';   // no Top 5 chip in the cells (Chris, Dec 7)
        }).join('') + '</tr>';
      }).join('');
      // phones: one market at a time (the market pills), a line per segment
      var phone = cols.map(function(m, mi) {
        return pane('tsmk', m, mi === 0, rowSpec.filter(function(r) { return mkts(ctx, r.k).indexOf(m) !== -1; }).map(function(r) {
          return '<div class="mx-prow" data-seg-row="' + r.k + '"><span class="mx-pname">' + esc(r.name) + '</span>' + cellHtml(ctx, agg(ctx, r.gs, slug, r.k, m, side), m, r.k) + '</div>';
        }).join(''));
      }).join('');
      return pane('tsm', side, si === 0, '<table class="mx-tbl tp2-mk"><thead>' + head + '</thead><tbody>' + rows + '</tbody></table><div class="mx-spots-p">' + phone + '</div>');
    }).join('');
    function kOf2(m) { return ks.filter(function(k) { return mkts(ctx, k).indexOf(m) !== -1; })[0]; }
    var mp = '<div class="mx-spm">' + pills('tsmk', cols.map(function(m) { return [m, esc(colHead(ctx, kOf2(m), m))]; }), cols[0]) + '</div>';
    var lines2h = gs.some(function(g) { var o = segOdds(g, '2h'); return o && Object.keys(o).length; });
    var note = (FOOT[ctx.sport] || FOOT.spread) + (cols.indexOf('tt') !== -1 ? FOOT_TT : '');
    if (lines2h) note = note.replace(' The 2nd Half: results only (no lines saved).', '');
    var foot = '<p class="mx-sub">' + esc(note) + '</p>';
    var title = tf.last ? (ctx.prevLabel ? ctx.prevLabel + ' Season · Final' : 'Last Season · Final') : ctx.off ? (ctx.seasonLabel || '') + ' Season · Final' : 'Season Markets';
    // one row of pills, left-aligned: All / Home / Away, then % / Units
    return section('markets', title, '<div class="mx-card">' + mp + body + foot + '</div>', { nav: 'Markets',
      pills: pills('tsm', [['all', 'All'], ['home', 'Home'], ['away', 'Away']], 'all') + pills('sxv', [['pct', '%'], ['units', 'Units']], 'pct') });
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
      return '<li class="mx-stk"><span class="sk-len ' + I.heatCls(s.n) + '">' + s.n + '</span><span class="mx-stk-w">' + I.lineAbbr(esc(I.stkWhat(ctx, s))) + ' · ' + s.n + ' straight</span>' +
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
    return { pills: segPills(ctx, 'tlr', ks), body: '<div class="mx-card tp2-gc">' + panes + '</div>' };
  }
  // Team Trends for the team's next game (the Trends page's engine and card),
  // next to Streaks on desktop, under it on phones (Chris, Nov 30)
  function teamTrendsCard(ctx, slug) {
    var nx = nextOf(ctx, slug), head = '<div class="tp2-gh"><h3 class="mx-h3">Team Trends</h3></div>';
    var body;
    if (!nx || !ctx.trends) body = '<p class="mx-none">No upcoming game.</p>';
    else {
      var tt = I.ttOf(ctx), list = tt.cards({ games: [nx.g], before: nx.d }, { only: slug });
      body = list.length ? tt.box(list, I.ttHelpers(ctx), {}) : '<p class="mx-none">No team trends for the next game.</p>';
    }
    return '<div class="mx-card tp2-gc tp2-tt">' + head + body + '</div>';
  }
  function streaksTrends(ctx, slug) {
    return '<section class="mx-sec" id="tp-streaks" data-mx-sec="Streaks"><div class="tp2-two">' + streaksCard(ctx, slug) + teamTrendsCard(ctx, slug) + '</div></section>';
  }
  // Lines & Results: its own section at the bottom, after Situational Results (Chris, Nov 30)
  function linesSection(ctx, slug) {
    // a standard section head (Dec 7), so its season pills sit under the header like the others
    var lr = linesResults(ctx, slug);
    return lr ? section('lines', 'Lines & Results', lr.body, { pills: lr.pills, nav: 'Lines & Results' }) : '';
  }

  // ------------------------------------------------------------ 5. GOALIES / STARTING PITCHERS
  function starters(ctx, slug) {
    if (ctx.sport !== 'nhl' && ctx.sport !== 'mlb') return '';   // College Baseball: no starters feed
    var rows = I.starterRows(ctx, slug).filter(function(r) { return r.games.length >= 1; });
    if (!rows.length) return '';
    var nx = nextOf(ctx, slug), cur = nx ? I.starterOf(ctx, nx.g, sideOf(nx.g, slug)) : null;
    if (cur) rows.sort(function(a, b) { return (String(b.p.id) === String(cur.id)) - (String(a.p.id) === String(cur.id)); });
    var ks = R.SPORTS[ctx.sport].segs, mlb = (ctx.sport === 'mlb' || ctx.sport === 'ncaabase');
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
  // the shared log (matchup_render logTable): colored cells, plain dates,
  // Final = the score, this team's first; 5 games, then Show more
  // the whole season: 5 games, then Show 10 more at a time (Chris, Nov 30)
  var LOG_FIRST = 5, LOG_MORE = 10;
  // ---- Upcoming (Chris, Dec 7): the team's games still to play, in the log's
  // columns: the team's side at the best price once books post it; a segment
  // with no line yet shows the full game's under a GAME chip; nothing posted,
  // "-". A muted line under the opponent: a rematch (the earlier
  // meeting this season), a conference game (college), a back-to-back (daily sports).
  var WEEKLY = { nfl: 1, ncaaf: 1 };
  function upcomingOf(ctx, slug) {
    return teamGamesAll(ctx, slug).filter(function(x) { return x.g.state === 'pre' && x.d >= ctx.today; });
  }
  function upContext(ctx, slug, x, all) {
    var g = x.g, opp = g.home === slug ? g.away : g.home, bits = [];
    var met = finalsOf(ctx, slug).list.filter(function(y) { return y.g.away === opp || y.g.home === opp; });
    if (met.length && !finalsOf(ctx, slug).last) {
      var y = met[met.length - 1], yh = y.g.home === slug, mine = yh ? y.g.hs : y.g.as, theirs = yh ? y.g.as : y.g.hs;
      if (mine != null && theirs != null) bits.push(I.ordinal(met.length + 1) + ' meeting · ' + (mine > theirs ? 'W' : mine < theirs ? 'L' : 'T') + ' ' + mine + '-' + theirs + ' on ' + mdy(y.d).replace(/\/\d+$/, ''));
    }
    var T = ctx.D.teams || {};
    if ({ ncaab: 1, ncaaf: 1, ncaabase: 1 }[ctx.sport] && T[slug] && T[opp] && T[slug].conference && T[slug].conference === T[opp].conference) bits.push('Conference');
    if (!WEEKLY[ctx.sport]) {
      var prev = all.filter(function(y) { return y.d < x.d; }).pop();
      if (prev && R.addDays(prev.d, 1) === x.d) bits.push('Back-to-back');
    }
    return bits.length ? '<span class="tp2-up-ctx">' + esc(bits.join(' · ')) + '</span>' : '';
  }
  var GAME_OF = { su: 'su', ml: 'su', ats: 'ats', total: 'total', tt: 'tt' };
  // a segment has a best price posted in any market
  function hasBest(og, k) { var b = og ? I.ogBlock(og, k, 'best') : {}; return Object.keys(b).some(function(m) { return b[m] && Object.keys(b[m]).length; }); }
  // an upcoming cell, the log's style: the team's line (totals: the Over; BTTS: Yes; NRFI) and its best price under it
  function upCell(ctx, og, x, k, m, slug) {
    function td(txt, px) { return '<td class="mx-lc"><span class="nw">' + esc(txt) + '</span>' + (px ? '<span class="mx-px nw">' + esc(px) + '</span>' : '') + '</td>'; }
    var g = x.g, sd = sideOf(g, slug);
    if (m === 'tt') { var tv = R.ttVal(I.ogBlock(og, k, 'best').tt, sd); return tv ? td('O ' + I.num1(tv.line), I.priceTxt(tv.price)) : td('-'); }
    var s2 = m === 'total' ? 'over' : m === 'btts' ? 'yes' : m === 'rfi' ? 'nrfi' : m === 'ml3' ? 'draw' : sd;
    var v = I.sideVal(I.ogBlock(og, k, 'best')[m], m, s2);
    if (!v) return td('-');
    if (m === 'ml') return td(I.priceTxt(v.price));
    if (m === 'ats') return td(I.signed(v.line), I.priceTxt(v.price));
    if (m === 'total') return td('O ' + v.line, I.priceTxt(v.price));
    return td({ yes: 'Yes', nrfi: 'NRFI', draw: 'Tie' }[s2] || '', I.priceTxt(v.price));
  }
  function upTable(ctx, list, slug, k, first, more) {
    var ms = k === '2h' ? ['su', 'ats', 'total'] : I.logMarkets(ctx, k), all = teamGamesAll(ctx, slug);
    var head = '<tr><th scope="col">Date</th><th scope="col">Opp</th>' + ms.map(function(m) {
      return '<th scope="col">' + esc(m === 'su' ? 'ML' : I.colName(ctx, k, m)) + '</th>';
    }).join('') + '</tr>';
    var rows = list.map(function(x, i) {
      var g = x.g, og = I.oddsGame(ctx, x), fb = false, cells = null;
      // the segment's prices; none at all, the full game's (GAME); none of those either, "-"
      function row(kk, map) {
        if (!og || !hasBest(og, kk)) return null;
        var any = false, html = ms.map(function(m) {
          var mm = map ? GAME_OF[m] : m;
          var c = mm ? upCell(ctx, og, x, kk, mm === 'su' ? 'ml' : mm, slug) : '<td class="mx-lc"><span class="nw">-</span></td>';
          if (c.indexOf('<span class="nw">-</span>') === -1) any = true;
          return c;
        }).join('');
        return any ? html : null;
      }
      if (k !== '2h') cells = row(k, false);
      if (!cells && k !== 'game') { cells = row('game', true); fb = !!cells; }
      if (!cells) cells = ms.map(function() { return '<td class="mx-lc"><span class="nw">-</span></td>'; }).join('');   // no line yet: "-" (Chris, Dec 7)
      var dd = mdy(x.d), tm = g.start ? R.timeET(g.start).replace(' ET', '') : '';
      return '<tr' + (i >= first ? ' class="' + more + '" hidden' : '') + '><td class="mx-d"><span class="nm-full">' + esc(dd) + '</span><span class="nm-abbr">' + esc(dd.replace(/\/\d+$/, '')) + '</span>' +
        (tm ? '<span class="tp2-up-t">' + esc(tm) + '</span>' : '') + (fb ? '<span class="mk-h tp2-up-fb" title="Full-game odds: no ' + esc(SEG_NAME[k] || k) + ' lines yet">Game</span>' : '') + '</td>' +
        '<td class="mx-oc"><span class="nw">' + (I.neutral(g) ? 'vs ' : g.home === slug ? 'vs ' : '@ ') + I.teamChip(ctx, g.home === slug ? g.away : g.home, 16) + '</span>' + upContext(ctx, slug, x, all) + '</td>' +
        cells + '</tr>';
    }).join('');
    return '<table class="mx-tbl mx-log2 tp2-up"><thead>' + head + '</thead><tbody>' + rows + '</tbody></table>';
  }
  function gameLog(ctx, slug) {
    var tf = finalsOf(ctx, slug), list = tf.list.slice().reverse(), ks = segs(ctx), up = upcomingOf(ctx, slug);
    if (!list.length && !up.length) return '';
    // College Baseball (Chris, Dec 7): All Games · Regular Season · Postseason in place of the segments
    var phases = ctx.sport === 'ncaabase' ? [['all', 'All Games', list], ['reg', 'Regular Season', list.filter(function(x) { return !x.g.post; })],
      ['post', 'Postseason', list.filter(function(x) { return x.g.post; })]].filter(function(p) { return p[0] !== 'post' || p[2].length; }) : null;
    var res = list.length ? (phases ? phases.map(function(p, pi) { return pane('tlg', p[0], pi === 0, I.logTable(ctx, p[2], slug, 'game', LOG_FIRST, 'tp2-more')); }).join('')
      : ks.map(function(k, ki) { return pane('tlg', k, ki === 0, I.logTable(ctx, list, slug, k, LOG_FIRST, 'tp2-more')); }).join('')) +
      (list.length > LOG_FIRST ? '<button type="button" class="tr-more" data-mx-more="tp2-more" data-mx-step="' + LOG_MORE + '">More</button>' : '') +
      (tf.last ? '<p class="mx-sub">Last season (no game yet this season).</p>' : '') : '<p class="mx-none">No games played yet.</p>';
    var logPills = phases ? pills('tlg', phases.map(function(p) { return [p[0], p[1]]; }), 'all') : segPills(ctx, 'tlg', ks);
    if (!up.length) return section('log', 'Game Log', '<div class="mx-card">' + res + '</div>', { pills: logPills, nav: 'Game Log' });
    var upc = (phases ? phases.map(function(p, pi) { return pane('tlg', p[0], pi === 0, upTable(ctx, up, slug, 'game', LOG_FIRST, 'tp2-umore')); }).join('')
      : ks.map(function(k, ki) { return pane('tlg', k, ki === 0, upTable(ctx, up, slug, k, LOG_FIRST, 'tp2-umore')); }).join('')) +
      (up.length > LOG_FIRST ? '<button type="button" class="tr-more" data-mx-more="tp2-umore" data-mx-step="' + LOG_MORE + '">More</button>' : '') +
      '<p class="mx-sub">The team&rsquo;s side at the best price once books post it. GAME: no ' + esc(ks.filter(function(k) { return k !== 'game' && k !== '2h'; }).map(function(k) { return SEG_NAME[k]; }).join(' or ') || 'segment') + ' line yet, so the full game&rsquo;s.</p>';
    var view = pills('tlv', [['results', 'Results'], ['upcoming', 'Upcoming (' + up.length + ')']], 'results');
    return section('log', 'Game Log', '<div class="mx-card">' + pane('tlv', 'results', true, res) + pane('tlv', 'upcoming', false, upc) + '</div>',
      { pills: view + logPills, nav: 'Game Log' });
  }

  // ------------------------------------------------------------ 7. SITUATIONAL RESULTS
  // the league Splits page's board (assets/situational.js boardHtml, the
  // definition in assets/splits/sections.js) filtered to this team: the 5
  // sections, Sides / Totals, % / Units, the ties rule. One row of pills:
  // segment, Sides / Totals, % / Units, Next game (the rows the next game
  // fits). Each game is one team-game, so Totals is the team's games.
  function situational(ctx, slug) {
    var E = ctx.sit;
    if (!E || !E.boardHtml || !E.sections) return '';
    var ks = segs(ctx), nx = nextOf(ctx, slug), any = false;
    var nextOn = !!(nx && nx.g.state === 'pre');
    var panes = ks.map(function(k, ki) {
      var fit = nextOn ? E.boardFit(k, slug, nx.g.id) : null;
      var view = { mode: 'team', slug: slug, small: 'record', fit: fit };
      var sides = E.boardHtml(k, 'sides', view), totals = E.boardHtml(k, 'totals', view);
      if (sides || totals) any = true;
      var none = '<p class="mx-none">No situational results yet.</p>';
      // a segment with no sides market (MLB's 1st inning) shows its Totals under both pills
      if (/no sides market/.test(sides)) sides = totals;
      return pane('tss', k, ki === 0, pane('sxs', 'sides', true, E.boardLegend('sides') + (sides || none)) + pane('sxs', 'totals', false, E.boardLegend('totals') + (totals || none)));
    }).join('');
    if (!any) return '';
    var row = segPills(ctx, 'tss', ks) + pills('sxs', [['sides', 'Sides'], ['totals', 'Totals']], 'sides') + pills('sxv', [['pct', '%'], ['units', 'Units']], 'pct') +
      (nextOn ? pills('tsf', [['all', 'All splits'], ['next', 'Next game']], 'all') : '');
    return section('sit', 'Situational Results', '<div class="mx-card sx tp2-sx">' + panes +
      '<p class="mx-legend"><span>Under 5 games: the record only</span></p></div>', { nav: 'Situational', pills: row });
  }

  // ------------------------------------------------------------ LEADERS
  // Home and every sport page, above Yesterday's Results (Chris, Dec 2): the
  // Teams index's Leaders, built into the page. [[segment, html]]: per segment
  // a card per market (top 5: units where most teams have prices, else win %).
  var LEAD_N = 5;
  function leaders(ctx) {
    if (ctx.off) return [];
    var min = minN(ctx), slugs = Object.keys(ctx.D.teams || {});
    var games = {};
    slugs.forEach(function(s) { var tf = finalsOf(ctx, s); games[s] = tf.last ? [] : gamesOf(tf); });
    function row(i, s, val) {
      var u = teamUrl(ctx, s), inner = '<span class="tll-rank">' + (i + 1) + '</span>' + badge(ctx, s, 20) + '<span class="tll-name">' + nameHtml(ctx, s) + '</span><span class="tll-val">' + val + '</span>';
      return '<li>' + (u ? '<a class="tll-row" href="' + u + '">' + inner + '</a>' : '<span class="tll-row">' + inner + '</span>') + '</li>';
    }
    function card(title, rows) {
      return rows.length ? '<div class="st-card tll-card"><div class="st-head"><h4>' + esc(title) + '</h4></div><ol class="tll-list">' + rows.join('') + '</ol></div>' : '';
    }
    return segs(ctx).filter(function(k) { return k !== '2h'; }).map(function(k) {
      // the market cards only (Chris, Dec 2: no streaks box); NHL and MLB in Chris's order:
      // ML, Total, BTTS, Tie (1P); ML, Total, Puck / Run Line (Game); YRFI (MLB's 1st inning)
      var ORDER = { ml: 0, total: 1, btts: 2, ml3: 3, ats: 4, rfi: 0, tt: 5 };
      var ms = mkts(ctx, k).slice(), tag = SEG_TAG[k] || k;
      if (ctx.sport === 'nhl' || ctx.sport === 'mlb') ms.sort(function(a, b) { return ORDER[a] - ORDER[b]; });
      var out = ms.map(function(m) {
        var list = slugs.map(function(s) { return { s: s, a: agg(ctx, games[s], s, k, m, 'all') }; }).filter(function(x) { return x.a.gp >= min; });
        var side = m === 'ml' || m === 'ats';
        var byU = side && list.filter(function(x) { return x.a.priced; }).length * 2 > list.length;
        function rate(a) { return m === 'btts' ? (a.w + a.l ? a.l / (a.w + a.l) : null) : a.pct; }   // BTTS No
        list = list.filter(function(x) { return byU ? x.a.priced : rate(x.a) != null; });
        list.sort(function(x, y) { return byU ? y.a.units - x.a.units : rate(y.a) - rate(x.a) || y.a.gp - x.a.gp; });
        var name = { total: ctx.sport === 'nhl' && k !== 'game' ? 'Over 1.5' : 'Over', btts: 'BTTS No', ml3: 'Tie', tt: 'Team Total Over' }[m] || R.mktName(ctx.sport, 'game', m);
        if (m === 'rfi') name = 'YRFI';
        return card(tag + ' ' + name, list.slice(0, LEAD_N).map(function(x, i) {
          var rec = m === 'btts' ? x.a.l + '-' + x.a.w : x.a.w + '-' + x.a.l + (x.a.t ? '-' + x.a.t : '');
          return row(i, x.s, (byU ? I.unitsHtml(x.a.units) : I.pctTxt(rate(x.a))) + ' <span class="tll-sub">(<span class="nw">' + rec + '</span>)</span>');
        }));
      }).join('');
      return [k, out];
    }).filter(function(x) { return x[1]; });
  }

  // ------------------------------------------------------------ the page
  function page(ctx, slug) {
    var parts = [nextLast(ctx, slug), seasonMarkets(ctx, slug), streaksTrends(ctx, slug), starters(ctx, slug), gameLog(ctx, slug), situational(ctx, slug), linesSection(ctx, slug)].filter(Boolean);
    return '<div class="mx-page tp2-page">' + parts.join('') + '</div>';
  }
  // a past season (Dec 6: the season picker): its season markets, game log,
  // situational results and lines; no next game, streaks or starters
  function seasonPage(ctx, slug) {
    var parts = [seasonMarkets(ctx, slug), gameLog(ctx, slug), situational(ctx, slug), linesSection(ctx, slug)].filter(Boolean);
    return parts.length ? '<div class="mx-page tp2-page">' + parts.join('') + '</div>' : '';
  }
  module.exports = { page: page, seasonPage: seasonPage, segs: segs, leaders: leaders };
})();
