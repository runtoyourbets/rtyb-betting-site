/*
 * Matchup pages: /{sport}/matchups/{a}-vs-{b}/ (Chris's matchup rebuild,
 * Nov 28). ONE renderer for every sport: data in, HTML out.
 *
 *   Build time (Node): scripts/render_matchups.js loads the sport's data and
 *   calls page(ctx, a, b) for every pair; scripts/h2h.py puts the HTML in
 *   the page. Pairs with a game near today (WINDOW) get every
 *   section; the others the parts that rarely change (game card, Head to
 *   Head, About, links).
 *   Browser: assets/matchup.js only drives the pills and the Jump to menu.
 *   Nothing is fetched and nothing shows "Loading…".
 *
 * Site rules kept (CLAUDE.md): the naming rule (desktop nickname / school,
 * phones the code, codes inside cards), design tokens only, plain hyphens,
 * Over / Yes warm and Under / No purple (never blue), heat chips for runs,
 * no sideways scrolling on phones, pill names as on every page (Nov 28).
 */
(function(root) {
  'use strict';

  // ------------------------------------------------------------ the config
  // Segments on these pages (no 2nd Half; Chris): the first is the default.
  // Markets per segment, in the site's order and names (Nov 28, option A).
  var SPORTS = {
    nfl: { family: 'spread', segs: ['1q', '1h', 'game'] },
    ncaaf: { family: 'spread', segs: ['1q', '1h', 'game'] },
    nba: { family: 'spread', segs: ['1q', '1h', 'game'] },
    wnba: { family: 'spread', segs: ['1q', '1h', 'game'] },
    ncaab: { family: 'spread', segs: ['1h', 'game'] },
    nhl: { family: 'moneyline', segs: ['1p', 'game'] },
    mlb: { family: 'moneyline', segs: ['1i', 'f5', 'game'] }
  };
  var SEG_NAME = { '1q': '1st Quarter', '1h': '1st Half', '1p': '1st Period', '1i': '1st Inning', f5: 'First 5', game: 'Game' };
  var SEG_TAG = { '1q': '1Q', '1h': '1H', '1p': '1P', '1i': '1st Inn', f5: 'F5', game: 'Game' };
  // a window around today: these pairs get every section (the rest, the stable parts)
  var WINDOW_BACK = 3, WINDOW_AHEAD = 7;
  // a final stays the page's game until 6 AM ET two days after its date
  var FINAL_HOLD_DAYS = 1;

  function markets(sport, k) {
    if (sport === 'nhl') return k === 'game' ? ['ml', 'ats', 'total'] : ['ml', 'total', 'btts', 'ml3'];
    if (sport === 'mlb') return k === '1i' ? ['rfi'] : ['ml', 'ats', 'total'];
    return ['ats', 'total', 'ml'];
  }
  function lineWord(sport) { return sport === 'nhl' ? 'Puck Line' : sport === 'mlb' ? 'Run Line' : 'Spread'; }
  // a market's name (the pills' names everywhere on the site)
  function mktName(sport, k, m) {
    if (k === 'game') return { ml: 'Moneyline', ats: lineWord(sport), total: 'Total' }[m] || m;
    if (sport === 'mlb') return { rfi: 'NRFI / YRFI', ml: 'F5 Moneyline', ats: 'F5 Run Line', total: 'F5 Total' }[m] || m;
    return { ats: 'Spread', total: sport === 'nhl' ? 'Total 1.5' : 'Total', ml: 'Moneyline', btts: 'BTTS', ml3: 'Tie · 3-Way', rfi: 'NRFI / YRFI' }[m] || m;
  }
  // short heads in tight spots: SPREAD · O/U · ML, NHL ML · O/U · BTTS · TIE
  function mktShort(sport, k, m) {
    var line = sport === 'mlb' ? 'RL' : sport === 'nhl' ? 'PL' : 'Spread';
    var s = { ml: 'ML', ml3: 'Tie', ats: line, total: 'O/U', btts: 'BTTS', rfi: 'NRFI' }[m] || m;
    return sport === 'mlb' && k === 'f5' ? 'F5 ' + s : s;
  }

  // ------------------------------------------------------------ helpers
  function esc(s) {
    return String(s == null ? '' : s).replace(/[&<>"']/g, function(c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  }
  function etDate(iso) {
    try { return new Date(iso).toLocaleDateString('en-CA', { timeZone: 'America/New_York' }); } catch (e) { return ''; }
  }
  function addDays(d, n) { return new Date(Date.parse(d + 'T12:00:00Z') + n * 864e5).toISOString().slice(0, 10); }
  // dates on these pages: M/D/YY (11/29/26)
  function mdy(d) { return d ? +d.slice(5, 7) + '/' + +d.slice(8, 10) + '/' + d.slice(2, 4) : ''; }
  function timeET(iso) {
    try { return new Date(iso).toLocaleTimeString('en-US', { hour: 'numeric', minute: '2-digit', timeZone: 'America/New_York' }) + ' ET'; } catch (e) { return ''; }
  }
  function dayChip(iso, d) {
    var x = iso ? new Date(iso) : new Date(d + 'T17:00:00Z');
    var w = x.toLocaleDateString('en-US', { weekday: 'short', month: 'short', day: 'numeric', timeZone: 'America/New_York' }).toUpperCase();
    return w + (iso ? ' · ' + timeET(iso) : '');
  }

  // the context: one sport's data (render_matchups.js / tests)
  // ctx = {sport, D, prev: {date: [game]}, prevLabel, root, today, now (ms), odds: {day: oddsFile}, sources,
  //        streaks, trends, splits, previewDays}
  function team(ctx, slug) {
    var D = ctx.D;
    if (D.teams[slug]) return D.teams[slug];
    if ((D.formerTeams || {})[slug]) return D.formerTeams[slug];
    var full = (D.otherTeams || {})[slug] || slug, college = ctx.sport === 'ncaab' || ctx.sport === 'ncaaf';
    return { name: full, short: college ? full.replace(/\s+\S+$/, '') || full : full, code: (D.otherCodes || {})[slug] || '', color: null, logo: (D.otherLogos || {})[slug] || null };
  }
  function code(ctx, slug) { var t = team(ctx, slug); return t.code || String(t.short || slug).slice(0, 4).toUpperCase(); }
  function shortName(ctx, slug) { var t = team(ctx, slug); return t.short || t.name; }
  // the naming rule: desktop the nickname (college the school), phones the code
  function nameHtml(ctx, slug) {
    return '<span class="nm-full">' + esc(shortName(ctx, slug)) + '</span><span class="nm-abbr">' + esc(code(ctx, slug)) + '</span>';
  }
  function teamUrl(ctx, slug) {
    return ctx.D.teams[slug] ? ctx.root + ctx.slug + '/teams/' + (ctx.sport === 'nhl' ? slug.toLowerCase() : slug) + '/' : null;
  }
  function badge(ctx, slug, size) {
    var t = team(ctx, slug), R = ctx.root;
    size = size || 26;
    var st = ' style="width:' + size + 'px;height:' + size + 'px"';
    if (t.svg) {
      var sv = R + 'assets/logos/' + slug + '_';
      return '<span class="tlogo"' + st + '><img class="tl-light" src="' + sv + 'light.svg" alt="" loading="lazy"><img class="tl-dark" src="' + sv + 'dark.svg" alt="" loading="lazy"></span>';
    }
    if (t.logo) {
      var base = R + 'assets/logos/' + ctx.sport + '/' + slug;
      return t.logo === 'd'
        ? '<span class="tlogo"' + st + '><img class="tl-light" src="' + base + '.png" alt="" loading="lazy"><img class="tl-dark" src="' + base + '-dark.png" alt="" loading="lazy"></span>'
        : '<span class="tlogo"' + st + '><img src="' + base + '.png" alt="" loading="lazy"></span>';
    }
    var hex = (t.color || '5B6674').replace('#', '');
    var r = parseInt(hex.slice(0, 2), 16), g = parseInt(hex.slice(2, 4), 16), b = parseInt(hex.slice(4, 6), 16);
    var fg = (0.299 * r + 0.587 * g + 0.114 * b) > 150 ? '#111' : '#FFF', c = code(ctx, slug);
    return '<span class="team-badge" style="width:' + size + 'px;height:' + size + 'px;background:#' + hex + ';color:' + fg +
      ';font-size:' + Math.max(8, Math.round(size * (c.length > 3 ? 0.27 : 0.34))) + 'px">' + esc(c) + '</span>';
  }
  function teamLink(ctx, slug, inner) {
    var u = teamUrl(ctx, slug);
    return u ? '<a class="gm-team" href="' + u + '">' + inner + '</a>' : '<span class="gm-team">' + inner + '</span>';
  }

  // ------------------------------------------------------------ the games
  function allGames(games) {
    var out = [];
    Object.keys(games || {}).sort().forEach(function(d) { (games[d] || []).forEach(function(g) { out.push({ d: d, g: g }); }); });
    out.sort(function(x, y) { return (x.d + (x.g.start || '')).localeCompare(y.d + (y.g.start || '')); });
    return out;
  }
  // meetings by pair, indexed once per games object (thousands of college pairs)
  var PAIR_IX = typeof WeakMap !== 'undefined' ? new WeakMap() : null;
  function pairKey(a, b) { return a < b ? a + '|' + b : b + '|' + a; }
  function meetings(games, a, b) {
    if (a === b || !games) return [];
    var ix = PAIR_IX && PAIR_IX.get(games);
    if (!ix) {
      ix = {};
      allGames(games).forEach(function(x) { var k = pairKey(x.g.away, x.g.home); (ix[k] = ix[k] || []).push(x); });
      if (PAIR_IX) PAIR_IX.set(games, ix);
    }
    return (ix[pairKey(a, b)] || []).slice();
  }
  function gone(g) { return g.state === 'postponed' || g.state === 'canceled'; }

  // GAME STATE: one function decides, every section reads it.
  //   upcoming     the next meeting is still to play (and no final is held)
  //   live         a meeting is being played
  //   final        a meeting ended (held until 6 AM ET two days after its date)
  //   series_done  no meeting left this season (the last one is past its hold)
  //   never_met    no meeting this season or last, none scheduled
  // -> {state, game: {d, g} | null, next: {d, g} | null, last: {d, g} | null, cur, prev}
  function gameState(ctx, a, b) {
    var cur = meetings(ctx.D.games, a, b).filter(function(x) { return !gone(x.g); });
    var prev = meetings(ctx.prev, a, b).filter(function(x) { return x.g.state === 'final'; });
    var live = cur.filter(function(x) { return x.g.state === 'in'; })[0] || null;
    var finals = prev.concat(cur.filter(function(x) { return x.g.state === 'final'; }));
    var last = finals[finals.length - 1] || null;
    var next = cur.filter(function(x) { return x.g.state === 'pre'; })[0] || null;
    var out = { cur: cur, prev: prev, last: last, next: next, game: null, state: 'never_met' };
    if (live) { out.state = 'live'; out.game = live; out.next = cur.filter(function(x) { return x.g.state === 'pre' && x !== live; })[0] || null; return out; }
    var held = last && cur.indexOf(last) !== -1 && ctx.today <= addDays(last.d, FINAL_HOLD_DAYS);
    if (held) { out.state = 'final'; out.game = last; return out; }
    if (next) { out.state = 'upcoming'; out.game = next; return out; }
    if (last) { out.state = 'series_done'; out.game = last; return out; }
    return out;
  }
  // a finished segment shows FINAL even while the game is live
  function segDone(g, k) {
    if (g.state === 'final') return true;
    var r = segRes(g, k);
    return !!(r && r.sc && !r.na);
  }
  function segRes(g, k) { return k === 'game' ? ((g.fr || {}).game || null) : ((g.res || {})[k] || null); }
  function segOdds(g, k) { return k === 'game' ? ((g.fo || {}).game || null) : ((g.odds || {})[k] || null); }
  // the pair gets every section: a meeting from WINDOW_BACK days ago to WINDOW_AHEAD ahead
  function inWindow(ctx, st) {
    var lo = addDays(ctx.today, -WINDOW_BACK), hi = addDays(ctx.today, WINDOW_AHEAD);
    return st.cur.some(function(x) { return x.d >= lo && x.d <= hi; }) || st.state === 'live';
  }

  // ------------------------------------------------------------ components
  // a section: an anchor, the condensed title, the pills slot on the right,
  // an optional link under the body. Empty body: the section isn't drawn.
  function section(id, title, body, opts) {
    opts = opts || {};
    if (!body) return '';
    return '<section class="mx-sec" id="mx-' + id + '" data-mx-sec="' + esc(opts.nav || title) + '">' +
      '<div class="mx-head"><h2 class="mx-title">' + esc(title) + '</h2>' + (opts.pills || '') + '</div>' + body +
      (opts.link ? '<p class="mx-link"><a href="' + opts.link[0] + '">' + esc(opts.link[1]) + ' &rarr;</a></p>' : '') + '</section>';
  }
  // a pill row: [[value, label]]; the panes it drives carry data-mx-pane="{group}:{value}"
  function pills(group, opts, cur) {
    if (!opts || opts.length < 2) return '';
    return '<div class="seg-toggle mx-pills" role="group" data-mx-pills="' + esc(group) + '">' + opts.map(function(o) {
      return '<button type="button" class="seg-btn" data-v="' + esc(o[0]) + '" aria-pressed="' + (o[0] === cur) + '">' + o[1] + '</button>';
    }).join('') + '</div>';
  }
  function pane(group, v, on, html) {
    return '<div data-mx-pane="' + esc(group) + ':' + esc(v) + '"' + (on ? '' : ' hidden') + '>' + html + '</div>';
  }
  // segment pills: the sport's segments that have something to show
  function segPills(ctx, group, ks) { return pills(group, ks.map(function(k) { return [k, esc(SEG_NAME[k])]; }), ks[0]); }
  // a result tag, text always present: W green, L dims, T / P yellow;
  // O / YES warm, U / NO purple (CLAUDE.md color rule); a team code plain
  function tag(kind, text) {
    var cls = { W: 'mx-t-w', L: 'mx-t-l', T: 'mx-t-p', P: 'mx-t-p', O: 'mx-t-warm', Y: 'mx-t-warm', U: 'mx-t-cool', N: 'mx-t-cool' }[kind] || 'mx-t-team';
    return '<span class="mx-tag ' + cls + '">' + esc(text) + '</span>';
  }
  // status text: a small dot and words, no boxed chip
  function status(text, tone) { return '<span class="mx-status mx-s-' + (tone || 'muted') + '"><i aria-hidden="true"></i>' + esc(text) + '</span>'; }
  // a heat cell: green tint at 60%+, red at 40% or less, else neutral
  function heat(p, inner) {
    var cls = p == null ? '' : p >= 0.6 ? ' mx-hot' : p <= 0.4 ? ' mx-cold' : '';
    return '<div class="mx-heat' + cls + '">' + inner + '</div>';
  }
  // a mirrored row: away value (rank) | the label | home value (rank), a split
  // bar under it, then the Away / Home sub-row; the better side full strength
  // o = {label, away: {v, rank, sub}, home: {v, rank, sub}, a: number, b: number, lowerBetter}
  function mirror(o) {
    var x = o.a, y = o.b, better = x == null || y == null || x === y ? null : (x > y) !== !!o.lowerBetter ? 'away' : 'home';
    var tot = (x || 0) + (y || 0), w = tot > 0 ? Math.round(100 * (x || 0) / tot) : 50;
    function side(s, which) {
      return '<span class="mx-mv' + (better && better !== which ? ' mx-dim' : '') + '">' + s.v + (s.rank ? ' <span class="mx-rank">(' + esc(s.rank) + ')</span>' : '') + '</span>';
    }
    return '<div class="mx-mrow"><div class="mx-mline">' + side(o.away, 'away') + '<span class="mx-mlabel">' + esc(o.label) + '</span>' + side(o.home, 'home') + '</div>' +
      '<div class="mx-bar" aria-hidden="true"><span class="mx-bar-a" style="width:' + w + '%"></span><span class="mx-bar-h"></span></div>' +
      (o.away.sub || o.home.sub ? '<div class="mx-msub"><span>' + (o.away.sub || '') + '</span><span>' + (o.home.sub || '') + '</span></div>' : '') + '</div>';
  }

  // ------------------------------------------------------------ the page
  // The sections in order; each returns '' when it has nothing to show.
  // Later phases fill them in (Game card, Odds/Results, Streaks, Trends,
  // Side by Side, Head to Head, Situational Spots, Scoring, Game Logs,
  // Goalies / Pitchers, About), then the Preview link.
  var SECTIONS = [];
  function register(id, fn, full) { SECTIONS.push({ id: id, fn: fn, full: !!full }); }

  // the Preview link (every sport): the game's day's Preview, else the sport's
  function previewLink(ctx, st) {
    var label = { ncaab: 'College Basketball', ncaaf: 'College Football' }[ctx.sport] || ctx.label;
    var day = st.game && st.game.d, has = day && (ctx.previewDays || []).indexOf(day) !== -1;
    return '<p class="mx-preview"><a class="fr-more" href="' + ctx.root + ctx.slug + '/preview/' + (has ? day + '/' : '') + '">Read the ' + esc(label) + ' Preview &rarr;</a></p>';
  }

  // the page body: {html, state, full, game: {d, id} | null}
  function page(ctx, a, b) {
    var st = gameState(ctx, a, b), full = inWindow(ctx, st);
    var parts = SECTIONS.map(function(s) { return !s.full || full ? s.fn(ctx, a, b, st) : ''; }).filter(Boolean);
    var nav = parts.map(function(h) { var m = /id="mx-([a-z0-9-]+)" data-mx-sec="([^"]*)"/.exec(h); return m ? [m[1], m[2]] : null; }).filter(Boolean)
      .filter(function(x) { return x[0] !== 'game'; });
    // phones: a sticky "Jump to" menu of the sections on the page (no sideways scrolling)
    var jump = nav.length > 2 ? '<div class="mx-jump"><label class="t-label" for="mxJump">Jump to</label><select id="mxJump" class="conf-select" data-mx-jump>' +
      '<option value="">Sections</option>' + nav.map(function(x) { return '<option value="mx-' + x[0] + '">' + esc(x[1]) + '</option>'; }).join('') + '</select></div>' : '';
    return {
      html: '<div class="mx-page" data-state="' + st.state + '">' + jump + parts.join('') + previewLink(ctx, st) + '</div>',
      state: st.state, full: full, game: st.game ? { d: st.game.d, id: String(st.game.g.id || ''), state: st.game.g.state } : null
    };
  }

  var API = {
    SPORTS: SPORTS, SEG_NAME: SEG_NAME, SEG_TAG: SEG_TAG, markets: markets, mktName: mktName, mktShort: mktShort, lineWord: lineWord,
    esc: esc, mdy: mdy, timeET: timeET, dayChip: dayChip, etDate: etDate, addDays: addDays,
    team: team, code: code, shortName: shortName, nameHtml: nameHtml, teamUrl: teamUrl, badge: badge, teamLink: teamLink,
    allGames: allGames, meetings: meetings, gameState: gameState, segDone: segDone, segRes: segRes, segOdds: segOdds, inWindow: inWindow,
    section: section, pills: pills, pane: pane, segPills: segPills, tag: tag, status: status, heat: heat, mirror: mirror,
    register: register, page: page, WINDOW_BACK_DAYS: WINDOW_BACK, WINDOW_AHEAD_DAYS: WINDOW_AHEAD
  };
  module.exports = API;
})(this);
