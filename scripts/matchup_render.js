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
  // Segments on these pages: the first is the default.
  // Markets per segment, in the site's order and names (Nov 28, option A).
  // the spread sports' 2nd Half: results and the halftime line only (no live lines); after Game (Chris, Nov 29)
  var SPORTS = {
    nfl: { family: 'spread', segs: ['1q', '1h', 'game', '2h'] },
    ncaaf: { family: 'spread', segs: ['1q', '1h', 'game', '2h'] },
    nba: { family: 'spread', segs: ['1q', '1h', 'game', '2h'] },
    wnba: { family: 'spread', segs: ['1q', '1h', 'game', '2h'] },
    ncaab: { family: 'spread', segs: ['1h', 'game', '2h'] },
    nhl: { family: 'moneyline', segs: ['1p', 'game'] },
    mlb: { family: 'moneyline', segs: ['1i', 'f5', 'game'] },
    ncaabase: { family: 'spread', segs: ['game'] }   // game markets only (Dec 7)
  };
  var SEG_NAME = { '1q': '1st Quarter', '1h': '1st Half', '1p': '1st Period', '1i': '1st Inning', f5: 'First 5', game: 'Game', '2h': '2nd Half' };
  var SEG_TAG = { '1q': '1Q', '1h': '1H', '1p': '1P', '1i': '1st Inn', f5: 'F5', game: 'Game', '2h': '2H' };
  // a window around today: these pairs get every section (the rest, the stable parts)
  var WINDOW_BACK = 3, WINDOW_AHEAD = 7;
  // a final stays the page's game until 6 AM ET two days after its date
  var FINAL_HOLD_DAYS = 1;

  function markets(sport, k) {
    if (sport === 'nhl') return k === 'game' ? ['ml', 'ats', 'total'] : ['ml', 'total', 'btts', 'ml3'];
    if (sport === 'mlb') return k === '1i' ? ['rfi'] : ['ml', 'ats', 'total'];
    if (sport === 'ncaabase') return ['ml', 'total', 'ats'];   // Moneyline · Total · Run Line (Chris, Dec 7)
    return ['ats', 'total', 'ml'];
  }
  // Team totals (Dec 5; data.json `tt`: the segments with team totals): each
  // team's own total, Over = the hit side. hasTT / withTT add its column
  function hasTT(ctx, k) { return ((ctx.D || {}).tt || []).indexOf(k) !== -1; }
  function withTT(ctx, k, ms) { return hasTT(ctx, k) && ms.indexOf('tt') === -1 ? ms.concat(['tt']) : ms; }
  function lineWord(sport) { return sport === 'nhl' ? 'Puck Line' : (sport === 'mlb' || sport === 'ncaabase') ? 'Run Line' : 'Spread'; }
  // a market's name (the pills' names everywhere on the site)
  function mktName(sport, k, m) {
    if (k === 'game') return { ml: 'Moneyline', ats: lineWord(sport), total: 'Total', tt: 'Team Total' }[m] || m;
    if (sport === 'mlb') return { rfi: 'NRFI / YRFI', ml: 'F5 Moneyline', ats: 'F5 Run Line', total: 'F5 Total', tt: 'F5 Team Total' }[m] || m;
    return { ats: 'Spread', total: sport === 'nhl' ? 'Total 1.5' : 'Total', ml: 'Moneyline', btts: 'BTTS', ml3: 'Tie · 3-Way', rfi: 'NRFI / YRFI', tt: 'Team Total' }[m] || m;
  }
  // short heads in tight spots: SPREAD · O/U · ML, NHL ML · O/U · BTTS · TIE
  function mktShort(sport, k, m) {
    var line = (sport === 'mlb' || sport === 'ncaabase') ? 'RL' : sport === 'nhl' ? 'PL' : 'Spread';
    var s = { ml: 'ML', ml3: 'Tie', ats: line, total: 'O/U', btts: 'BTTS', rfi: 'NRFI', tt: 'TT' }[m] || m;
    return sport === 'mlb' && k === 'f5' ? 'F5 ' + s : s;
  }

  // ------------------------------------------------------------ helpers
  // the definition line: the threshold ("70% or more", "60%+") in the text color (Chris, Dec 1)
  function defHi(html) { return html.replace(/(\d+%(?:\+| or more| or fewer| or less)?)/g, '<span class="def-hi">$1</span>'); }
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
    if (slug === 'tbd') return { name: 'TBD', short: 'TBD', code: 'TBD', color: null, logo: null };   // a Playoff opponent still to be decided
    if (D.teams[slug]) return D.teams[slug];
    if ((D.formerTeams || {})[slug]) return D.formerTeams[slug];
    var full = (D.otherTeams || {})[slug] || slug, college = ctx.sport === 'ncaab' || ctx.sport === 'ncaaf' || ctx.sport === 'ncaabase';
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
    if (slug === 'tbd') return '';   // an opponent still to be decided: the name "TBD" alone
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
  // a team anywhere on the page: its logo and code, linked to its team page (Chris, Nov 28)
  function teamChip(ctx, slug, size) {
    return teamLink(ctx, slug, '<span class="mx-tm">' + badge(ctx, slug, size || 18) + '<span class="mx-tcode">' + esc(code(ctx, slug)) + '</span></span>');
  }
  // a pill's team: its logo then the name (desktop) / code (phones); a button can't hold a link
  function pillTeam(ctx, slug, codeOnly) {
    return '<span class="mx-ptm">' + badge(ctx, slug, 16) + (codeOnly ? esc(code(ctx, slug)) : nameHtml(ctx, slug)) + '</span>';
  }
  function teamLink(ctx, slug, inner) {
    var u = teamUrl(ctx, slug);
    // no team page (outside the league): the school's name on hover (Chris, Dec 7)
    return u ? '<a class="gm-team" href="' + u + '">' + inner + '</a>' : '<span class="gm-team" title="' + esc(team(ctx, slug).name || slug) + '">' + inner + '</span>';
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
  // the Full Run's segments (Game, 2nd Half) ride in fr / fo; the first segments in res / odds
  var FULL_RUN = { game: 1, '2h': 1 };
  // a game-only sport (College Baseball, Dec 7) grades the full game as its segment: res / odds, not fr / fo
  function segRes(g, k) { return (FULL_RUN[k] ? (g.fr || {})[k] : null) || (g.res || {})[k] || null; }
  function segOdds(g, k) { return (FULL_RUN[k] ? (g.fo || {})[k] : null) || (g.odds || {})[k] || null; }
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
      // every pill row on the LEFT, directly under its header (Chris, Nov 30)
      '<div class="mx-head"><h2 class="mx-title">' + esc(title) + '</h2></div>' + (opts.pills ? '<div class="mx-pillbar">' + opts.pills + '</div>' : '') + body +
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
  // the page's order (Chris's spec): 2 Game card · 3 Odds / Results · 4 Streaks · 5 Trends · 6 Side by
  // Side · 7 Head to Head · 8 Situational Spots · 9 Scoring by Segment · 10 Game Logs · 11 Goalies /
  // Starting Pitchers · 12 About this matchup (then the Preview link, Betting Guides)
  // Chris, Nov 30: Odds · Streaks · Trends · Side by Side · Game Logs · Head to Head · Situational Spots · Scoring by Segment (last of these)
  var ORDER = ['game', 'odds', 'streaks', 'trends', 'sbs', 'logs', 'h2h', 'spots', 'starters', 'scoring', 'about'];
  // full: only pairs with a game near today (the rest get the parts that rarely change)
  function register(id, fn, full) {
    SECTIONS.push({ id: id, fn: fn, full: !!full });
    SECTIONS.sort(function(x, y) { return ORDER.indexOf(x.id) - ORDER.indexOf(y.id); });
  }


  // ------------------------------------------------------------ small words
  function signed(n) { return n == null ? '' : (n > 0 ? '+' : '') + n; }
  function priceTxt(p) { return typeof p === 'number' ? (p > 0 ? '+' : '') + Math.round(p) : ''; }
  function flipRes(r) { return { W: 'L', L: 'W' }[r] || r; }
  function teamSlug(name) {
    return String(name || '').toLowerCase().replace(/&/g, ' and ').replace(/['.]/g, '').replace(/[^a-z0-9]+/g, '-').replace(/^-+|-+$/g, '');
  }
  // a pair's page (scripts/h2h.py pair_slug): both names, alphabetical; only league teams have one
  function pairUrl(ctx, a, b) {
    if (!ctx.D.teams[a] || !ctx.D.teams[b] || a === b) return null;
    var x = [teamSlug(shortName(ctx, a)), teamSlug(shortName(ctx, b))].sort();
    return ctx.root + ctx.slug + '/matchups/' + x[0] + '-vs-' + x[1] + '/';
  }
  // "LIVE · 3RD 11:14", "LIVE · HALFTIME" (the same words as Matchups)
  function liveText(g) {
    var d = String(g.detail || '').trim();
    if (/\b(AM|PM)\b|\bE[SD]?T\b/.test(d)) d = '';
    var p = d.split(' - '), s;
    if (p.length > 1) s = p[p.length - 1].trim() + ' ' + p[0].trim();
    else s = d.replace(/^end of /i, 'End ');
    s = s.replace(/\s+(quarter|period|inning|half)\b/ig, '').trim().toUpperCase();
    return 'LIVE' + (s ? ' · ' + s : '');
  }
  function segPeriods(ctx, k) { return { '1q': 1, '1p': 1, '1i': 1, f5: 5 }[k] || (k === '1h' ? (ctx.sport === 'ncaab' ? 1 : 2) : 1); }
  // [away, home] in a segment so far (or final), null before it starts
  // Live games hidden (Chris, Nov 29; scripts/sports.py SHOW_LIVE)
  var SHOW_LIVE = false;
  function segScore(ctx, g, k) {
    var r = segRes(g, k);
    if (r && r.sc) return r.sc;
    if (!SHOW_LIVE && g.state !== 'final') return null;   // no score in progress
    if (k === 'game') return g.state !== 'pre' && g.as != null && g.hs != null ? [g.as, g.hs] : null;
    if (g.state === 'pre' || !g.als || !g.hls) return null;
    var n = segPeriods(ctx, k), a = g.als.slice(0, n).filter(function(x) { return typeof x === 'number'; }), h = g.hls.slice(0, n).filter(function(x) { return typeof x === 'number'; });
    if (!a.length || !h.length) return null;
    return [a.reduce(function(t, x) { return t + x; }, 0), h.reduce(function(t, x) { return t + x; }, 0)];
  }
  function neutral(g) { return !!(g && g.neutral); }
  // the book's name and logo (assets/books; a book missing from the list reads its key, capitalized)
  var BOOK_NAMES = { rebet: 'ReBet', ballybet: 'Bally Bet', betparx: 'betPARX', betrivers: 'BetRivers', hardrockbet: 'Hard Rock Bet', fliff: 'Fliff', betus: 'BetUS', bovada: 'Bovada', betonlineag: 'BetOnline', espnbet: 'ESPN BET' };
  function bookName(ctx, b) { var s = ctx.sources[b] || {}; return s.name || BOOK_NAMES[b] || (String(b).charAt(0).toUpperCase() + String(b).slice(1)); }
  function bookLogo(ctx, b, size) {
    var s = ctx.sources[b] || {}, logo = s.logo || (BOOK_NAMES[b] ? 'assets/books/' + b + '.png' : null);
    return logo ? '<img class="mx-book" src="' + ctx.root + logo + '" alt="' + esc(bookName(ctx, b)) + '" title="' + esc(bookName(ctx, b)) + '" width="' + (size || 16) + '" height="' + (size || 16) + '" loading="lazy">' : '';
  }

  // ------------------------------------------------------------ 2. GAME CARD
  function chip(text, cls) { return '<span class="mx-chip' + (cls ? ' ' + cls : '') + '">' + esc(text) + '</span>'; }
  // a football postseason game's name, the way ESPN lists it (Chris, Dec 6):
  // "CFP First Round", "CFP Quarterfinal · Vrbo Fiesta Bowl", "CFP National
  // Championship"; a bowl keeps its full (sponsor) name; the NFL's playoff round
  function bowlName(g, sport) {
    if (!g || !g.post || !g.note || (sport !== 'ncaaf' && sport !== 'nfl')) return '';
    var n = String(g.note).trim(), m = n.match(/^College Football Playoff\s+(.*)$/i);
    if (!m) return n;
    var r = m[1].replace(/\s+Presented by .*$/i, '').replace(/\s+Game$/i, ''), at = r.match(/^(.*?)\s+at the\s+(.*)$/i);
    return at ? 'CFP ' + at[1] + ' · ' + at[2].replace(/\s+Presented by .*$/i, '') : 'CFP ' + r;
  }
  function gameCard(ctx, a, b, st) {
    var x = st.game, g = x && x.g, away = g ? g.away : a, home = g ? g.home : b, neu = neutral(g);
    var done = g && g.state === 'final', live = g && g.state === 'in';
    var sc = g && (done || live) && g.as != null && g.hs != null ? [g.as, g.hs] : null;
    var win = done && sc && sc[0] !== sc[1] ? (sc[0] > sc[1] ? 'away' : 'home') : null;
    function side(slug, which, i) {
      var cls = 'mx-gc-team mx-gc-' + which + (win && win !== which ? ' mx-gc-lose' : '');
      // desktop: the full name ("Carolina Panthers"; college: the school); phones: the short name
      var t0 = team(ctx, slug), full = COLLEGE[ctx.sport] ? shortName(ctx, slug) : (t0.name || shortName(ctx, slug));
      var nm = '<span class="mx-gc-name">' + teamLink(ctx, slug, '<span class="nm-full">' + esc(full) + '</span><span class="nm-abbr">' + esc(shortName(ctx, slug)) + '</span>') + '</span>';
      var lbl = g ? '<span class="t-label mx-gc-ha">' + (neu ? 'Neutral' : which === 'away' ? 'Away' : 'Home') + '</span>' : '';   // no game: no sides
      var score = sc ? '<span class="mx-gc-score">' + esc(sc[i]) + '</span>' : '';
      return '<div class="' + cls + '">' + badge(ctx, slug, 48) + '<div class="mx-gc-who">' + nm + lbl + '</div>' + score + '</div>';
    }
    var c = !g ? chip('No meeting scheduled') : live && SHOW_LIVE ? chip(liveText(g), 'mx-chip-live') : done ? chip('FINAL · ' + mdy(x.d) + (g.ot ? ' · ' + g.ot : '')) : chip(dayChip(g.start, x.d));
    var where = g ? [g.ven ? (neu ? 'at ' : '') + g.ven : '', (g.tv || []).join(', ')].filter(Boolean).join(' · ') : '';
    var mid = '<div class="mx-gc-mid">' + c + '<span class="mx-gc-at">' + (neu ? 'vs' : '@') + '</span>' + (where ? '<span class="mx-sub">' + esc(where) + '</span>' : '') + '</div>';
    var bowl = bowlName(g, ctx.sport);
    var card = (bowl ? '<p class="t-label mc-note mx-bowl">' + esc(bowl) + '</p>' : '') + '<div class="mx-card mx-gc">' + side(away, 'away', 0) + mid + side(home, 'home', 1) + '</div>';
    // the strip under a final: the next meeting, else each team's next matchup
    var strip = '';
    if (st.state === 'final' || st.state === 'series_done') {
      if (st.next) {
        var nd = st.next.d, pv = (ctx.previewDays || []).indexOf(nd) !== -1;
        strip = '<div class="mx-strip"><span>Next meeting ' + esc(mdy(nd) + (st.next.g.start ? ' · ' + timeET(st.next.g.start) : '')) + '</span>' +
          (pv ? '<a class="mx-btn" href="' + ctx.root + ctx.slug + '/preview/' + nd + '/">Preview &rarr;</a>' : '') + '</div>';
      } else {
        var links = [a, b].map(function(t) {
          var n = nextGame(ctx, t), u = n && pairUrl(ctx, n.g.away, n.g.home);
          var o = n && (n.g.away === t ? n.g.home : n.g.away);
          return u ? '<span class="mx-nx">' + teamChip(ctx, t, 16) + ' next: ' + esc(n.g.away === t ? '@ ' : 'vs ') + badge(ctx, o, 16) + ' ' + esc(code(ctx, o)) + ' <a class="mu-link mu-inline" href="' + u + '">Matchup</a></span>' : '';
        }).filter(Boolean).join('');
        strip = '<div class="mx-strip"><span>No more meetings scheduled this season</span>' + (links ? '<span class="mx-strip-links">' + links + '</span>' : '') + '</div>';
      }
    }
    return '<section class="mx-sec mx-game" id="mx-game" data-mx-sec="Game">' + card + strip + '</section>';
  }
  // a team's next game still to play (any opponent)
  function nextGame(ctx, slug) {
    var all = allGames(ctx.D.games);
    for (var i = 0; i < all.length; i++) {
      var x = all[i];
      if (x.g.state === 'pre' && x.d >= ctx.today && (x.g.away === slug || x.g.home === slug)) return x;
    }
    return null;
  }
  register('game', gameCard, false);

  // ------------------------------------------------------------ 3. ODDS / RESULTS CARD
  var SIDES = { ml: ['away', 'home'], ats: ['away', 'home'], total: ['over', 'under'], btts: ['yes', 'no'], rfi: ['yrfi', 'nrfi'], ml3: ['away', 'draw', 'home'] };
  function oddsGame(ctx, x) {
    var f = ctx.odds[x.d];
    return f ? (f.games || []).filter(function(o) { return o.away === x.g.away && o.home === x.g.home; })[0] || null : null;
  }
  function ogBlock(og, k, what) { return k === 'game' ? ((((og.full || og)[what]) || {}).game || {}) : ((og[what] || {})[k] || {}); }
  function ogLined(og, k) {
    var bk = ogBlock(og, k, 'books');
    return Object.keys(bk).some(function(m) { return bk[m] && Object.keys(bk[m]).length; });
  }
  // a side's price and line in a market value ({away: {line, price}} | {away: -110} | {line, over})
  function sideVal(v, m, sd) {
    if (!v) return null;
    if (m === 'ats') { var a = v[sd]; return a && a.price != null ? { line: a.line, price: a.price } : null; }
    // totals: the best row is {line, over: -110}; a book's row is {line, over: {price, link}}
    if (m === 'total') {
      var t = v[sd];
      if (t && typeof t === 'object') return t.price != null ? { line: t.line != null ? t.line : v.line, price: t.price } : null;
      return t != null ? { line: v.line, price: t } : null;
    }
    var p = v[sd];
    if (p && typeof p === 'object') return p.price != null ? { line: p.line, price: p.price } : null;
    return p != null ? { line: null, price: p } : null;
  }
  function lineTxt(m, sd, val) {
    if (!val || val.line == null) return '';
    if (m === 'total') return (sd === 'over' ? 'O ' : 'U ') + val.line;
    return signed(val.line);
  }
  function oddsCell(line, price) {
    if (!line && price == null) return '<span class="cell"><span class="mc-dash">-</span></span>';
    if (!line) return '<span class="cell"><span class="ob-ln">' + esc(priceTxt(price)) + '</span></span>';
    return '<span class="cell"><span class="ob-ln">' + esc(line) + '</span>' + (price != null ? '<span class="ob-pr">' + esc(priceTxt(price)) + '</span>' : '') + '</span>';
  }
  // the book behind the best price on a side
  function bestBook(og, k, m, sd, best) {
    var bk = ogBlock(og, k, 'books')[m] || {}, hit = null;
    Object.keys(bk).forEach(function(b) {
      var v = sideVal(bk[b], m, sd);
      if (!hit && v && best && v.price === best.price && (best.line == null || v.line == null || v.line === best.line)) hit = b;
    });
    return hit;
  }
  function sideLabel(ctx, g, m, sd) {
    if (sd === 'draw') return 'Tie';
    if (sd === 'away' || sd === 'home') return code(ctx, g[sd]);
    return { over: 'Over', under: 'Under', yes: 'Yes', no: 'No', yrfi: 'YRFI', nrfi: 'NRFI' }[sd];
  }
  // every book on one market: OPEN first, the best price outlined
  function allBooks(ctx, og, g, k, m, id) {
    var sds = SIDES[m], bk = ogBlock(og, k, 'books')[m] || {}, open = ogBlock(og, k, 'open')[m], best = ogBlock(og, k, 'best')[m];
    var names = Object.keys(bk).filter(function(b) { return sds.some(function(sd) { return sideVal(bk[b], m, sd); }); })
      .sort(function(x, y) { return bookName(ctx, x).localeCompare(bookName(ctx, y)); });
    if (!names.length) return '';
    function row(label, logo, v) {
      return '<tr><th scope="row" class="mx-bk">' + logo + '<span>' + esc(label) + '</span></th>' + sds.map(function(sd) {
        var s = sideVal(v, m, sd), b = sideVal(best, m, sd);
        var isBest = label !== 'Open' && s && b && s.price === b.price && (b.line == null || s.line === b.line);
        return '<td class="mc-cell' + (isBest ? ' ob-best' : '') + '">' + (s ? oddsCell(lineTxt(m, sd, s), s.price) : oddsCell('', null)) + '</td>';
      }).join('') + '</tr>';
    }
    return '<div class="mx-books" id="' + id + '" hidden><table class="mc-grid mx-bgrid"><thead><tr><th scope="col" class="mc-st">' + esc(mktName(ctx.sport, k, m)) + ' · every book</th>' +
      sds.map(function(sd) { return '<th scope="col">' + esc(sideLabel(ctx, g, m, sd)) + '</th>'; }).join('') + '</tr></thead><tbody>' +
      (open ? row('Open', '', open) : '') + names.map(function(b) { return row(bookName(ctx, b), bookLogo(ctx, b, 16), bk[b]); }).join('') + '</tbody></table></div>';
  }
  // ODDS (Chris, Dec 11): the Matchups page's card cells: the best line and price, no sportsbook logos
  function bigCell(ctx, og, k, m, sd, v) {
    if (!v) return '<td class="mc-cell">' + oddsCell('', null) + '</td>';
    return '<td class="mc-cell">' + oddsCell(lineTxt(m, sd, v), v.price) + '</td>';
  }
  // a team total's best Over for one team: {line, price}
  function ttVal(v, side) { var t = (v || {})[side]; return t && typeof t.line === 'number' && t.over != null ? { line: t.line, price: typeof t.over === 'object' ? t.over.price : t.over } : null; }
  function ttCell(ctx, og, k, side, v) {
    if (!v) return '<td class="mc-cell">' + oddsCell('', null) + '</td>';
    return '<td class="mc-cell">' + oddsCell('o' + num1(v.line), v.price) + '</td>';
  }
  function oddsPane(ctx, og, x, k) {
    var g = x.g, ms = withTT(ctx, k, markets(ctx.sport, k).filter(function(m) { return m !== 'ml3'; })), best = ogBlock(og, k, 'best');
    var rows = ['away', 'home'].map(function(side, i) {
      return '<tr><th scope="row" class="mc-team">' + teamCellHtml(ctx, g[side]) + '</th>' + ms.map(function(m) {
        if (m === 'tt') return ttCell(ctx, og, k, side, ttVal(best.tt, side));
        return bigCell(ctx, og, k, m, SIDES[m][i], sideVal(best[m], m, SIDES[m][i])); }).join('') + '</tr>';
    }).join('');
    var head = '<thead><tr><th scope="col" class="mc-st">' + esc(dayChip(g.start, x.d)) + '</th>' + ms.map(function(m) { return '<th scope="col"><span class="mk-h">' + esc(mktShort(ctx.sport, k, m)) + '</span></th>'; }).join('') + '</tr></thead>';
    var three = '';
    if (markets(ctx.sport, k).indexOf('ml3') !== -1 && best.ml3) {
      three = '<table class="mc-grid mx-ogrid mx-3tbl" style="--mc-n:3"><thead><tr><th scope="col" class="mc-st">Tie · 3-Way</th>' + SIDES.ml3.map(function(sd) { return '<th scope="col"><span class="mk-h">' + esc(sideLabel(ctx, g, 'ml3', sd)) + '</span></th>'; }).join('') +
        '</tr></thead><tbody><tr><th scope="row" class="mc-team"></th>' + SIDES.ml3.map(function(sd) { return bigCell(ctx, og, k, 'ml3', sd, sideVal(best.ml3, 'ml3', sd)); }).join('') + '</tr></tbody></table>';
    }
    return '<table class="mc-grid mx-ogrid" style="--mc-n:' + ms.length + '">' + head + '<tbody>' + rows + '</tbody></table>' + three;
  }
  function teamCellHtml(ctx, slug) { return '<span class="mx-tc">' + teamChip(ctx, slug, 22) + '</span>'; }
  // CLOSING LINES & RESULT: the segment score, the closing line in each
  // cell; the side that won tinted green (Over / Yes / YRFI warm, Under / No /
  // NRFI purple, as on Matchups); finished segments FINAL
  function resultCell(ctx, g, k, m, row) {
    var o = segOdds(g, k) || {}, r = segRes(g, k), done = r && r.sc ? r : null, home = row === 1, res = null, line = null, price = null;
    function side(v) { if (!done) return null; if (done.na || !v || v === 'NA') return 'P'; v = home ? flipRes(v) : v; return v === 'W' || v === 'L' ? v : 'P'; }
    function yn(v, want) { if (!done) return null; if (done.na || !v || v === 'NA' || v === 'P') return 'P'; return v === want ? 'W' : 'L'; }
    if (m === 'ml') { price = o.ml ? o.ml[home ? 'home' : 'away'] : null; res = side(done && done.su); }
    else if (m === 'ats') { var a = o.ats && o.ats[home ? 'home' : 'away']; if (a) { line = signed(a.line); price = a.price; } res = side(done && done.ats); }
    else if (m === 'total') {
      if (o.total) { line = (home ? 'U ' : 'O ') + o.total.line; price = o.total[home ? 'under' : 'over']; }
      res = yn(done && done.tot, home ? 'U' : 'O');
    } else if (m === 'btts') { price = o.btts ? o.btts[home ? 'no' : 'yes'] : null; line = home ? 'No' : 'Yes'; res = yn(done && done.btts, home ? 'N' : 'Y'); if (price == null) line = null; }
    else if (m === 'rfi') { price = o.nrfi_yrfi ? o.nrfi_yrfi[home ? 'nrfi' : 'yrfi'] : null; line = home ? 'NRFI' : 'YRFI'; res = yn(done && done.rfi, home ? 'N' : 'Y'); if (price == null) line = null; }
    else if (m === 'tt') {
      // the row's team total: its Over line and price; warm Over, cool Under, push yellow
      var tq = (o.tt || {})[home ? 'home' : 'away'];
      if (tq && typeof tq.line === 'number') { line = 'o' + num1(tq.line); price = tq.over; }
      var tx = done && !done.na ? (done.tt || [])[row] : null;
      var tcls = line == null || !tx || tx === 'NA' ? '' : tx === 'O' ? ' mc-warm' : tx === 'U' ? ' mc-cool' : ' mc-p';
      return '<td class="mc-cell' + tcls + '">' + oddsCell(line, price) + '</td>';
    }
    var none = line == null && price == null, ou = m === 'total' || m === 'btts' || m === 'rfi';
    var hl = none || !res ? '' : ou ? (res === 'W' ? (row === 0 ? ' mc-warm' : ' mc-cool') : res === 'P' ? ' mc-p' : '') : res === 'W' ? ' mc-w' : res === 'L' ? ' mc-l' : ' mc-p';
    return '<td class="mc-cell' + hl + '">' + oddsCell(line, price) + '</td>';
  }
  function resultPane(ctx, x, k) {
    var g = x.g, ms = withTT(ctx, k, markets(ctx.sport, k).filter(function(m) { return m !== 'ml3'; })), sc = segScore(ctx, g, k);
    var st = segDone(g, k) ? 'FINAL' : g.state === 'in' && SHOW_LIVE ? liveText(g) : '';
    var rows = ['away', 'home'].map(function(side, i) {
      return '<tr><th scope="row" class="mc-team"><div class="mc-tw">' + teamCellHtml(ctx, g[side]) + (sc ? '<b class="mc-sc">' + esc(sc[i]) + '</b>' : '') + '</div></th>' +
        ms.map(function(m) { return resultCell(ctx, g, k, m, i); }).join('') + '</tr>';
    }).join('');
    var head = '<thead><tr><th scope="col" class="mc-st">' + esc((SEG_TAG[k] || k) + (st ? ' · ' + st : '')) + '</th>' +
      ms.map(function(m) { return '<th scope="col"><span class="mk-h">' + esc(mktShort(ctx.sport, k, m)) + '</span></th>'; }).join('') + '</tr></thead>';
    var three = '';
    var o3 = (segOdds(g, k) || {}).ml3, r = segRes(g, k);
    if (markets(ctx.sport, k).indexOf('ml3') !== -1 && o3) {
      three = '<div class="mx-3way"><span class="t-label">Tie · 3-Way</span>' + SIDES.ml3.map(function(sd, i) {
        var want = ['W', 'L', 'T'][i === 2 ? 1 : i === 1 ? 2 : 0], hit = r && r.sc && r.su && r.su !== 'NA' && (r.su === want || (want === 'T' && r.su === 'P'));
        return '<span class="mx-3c' + (hit ? ' mx-3hit' : '') + '"><span class="t-label">' + esc(sideLabel(ctx, g, 'ml3', sd)) + '</span>' + oddsCell('', o3[sd]) + '</span>';
      }).join('') + '</div>';
    }
    return '<table class="mc-grid mx-ogrid" style="--mc-n:' + ms.length + '">' + head + '<tbody>' + rows + '</tbody></table>' + three;
  }
  function hasResultData(g, k) { var o = segOdds(g, k), r = segRes(g, k); return !!((o && Object.keys(o).length) || (r && r.sc)); }
  function oddsCard(ctx, a, b, st) {
    var x = st.game, segs = SPORTS[ctx.sport].segs, title, body, ks, note = '', panes;
    if (st.state === 'upcoming') {
      var og = oddsGame(ctx, x);
      ks = og ? segs.filter(function(k) { return ogLined(og, k); }) : [];
      if (ks.length) {
        title = 'Odds';
        panes = ks.map(function(k, i) { return pane('odds', k, i === 0, oddsPane(ctx, og, x, k)); }).join('');
      } else if (st.last) {
        // no lines yet: the last meeting's closing lines and segment scores
        ks = segs.filter(function(k) { return hasResultData(st.last.g, k); });
        if (!ks.length) return section('odds', 'Odds', '<div class="mx-card"><p class="mx-none">Lines not posted yet.</p></div>');
        title = 'Odds';
        note = '<p class="mx-lm"><span class="mx-lm-h">Last meeting · ' + esc(mdy(st.last.d)) + '</span> Lines for ' + esc(mdy(x.d)) + ' aren&rsquo;t posted yet.</p>';
        panes = ks.map(function(k, i) { return pane('odds', k, i === 0, resultPane(ctx, st.last, k)); }).join('');
      } else return section('odds', 'Odds', '<div class="mx-card"><p class="mx-none">Lines not posted yet.</p></div>');
    } else if (x) {
      // live / final / series done: the closing lines and the result
      ks = segs.filter(function(k) { return hasResultData(x.g, k); });
      if (!ks.length) return '';
      title = 'Closing lines & result';
      panes = ks.map(function(k, i) { return pane('odds', k, i === 0, resultPane(ctx, x, k)); }).join('');
    } else return section('odds', 'Odds', '<div class="mx-card"><p class="mx-none">Lines not posted yet.</p></div>');
    return section('odds', title, '<div class="mx-card mx-odds">' + note + panes + '</div>', { nav: 'Odds', pills: segPills(ctx, 'odds', ks) });
  }
  register('odds', oddsCard, false);


  // ------------------------------------------------------------ team results (the Trends page's logic)
  function heatCls(n) { return 'heat heat-' + (n >= 9 ? 4 : n >= 7 ? 3 : n >= 5 ? 2 : 1); }
  function pct0(x) { return x == null ? '-' : Math.round(x * 100) + '%'; }
  var HIT = { ml: 'W', ats: 'W', total: 'O', btts: 'Y', rfi: 'Y' }, MISS = { ml: 'L', ats: 'L', total: 'U', btts: 'N', rfi: 'N' };
  var LEAN_MIN = 5, STALE_MIN = 0.4;
  // {team: {ml, ats, total, btts, rfi}} sequences from the finished games before `before`
  function teamSeqs(ctx, before, k) {
    ctx._seq = ctx._seq || {};
    var key = before + '|' + k;
    if (ctx._seq[key]) return ctx._seq[key];
    var out = {};
    allGames(ctx.D.games).forEach(function(x) {
      if (x.d >= before) return;
      var g = x.g, r = segRes(g, k);
      if (g.state !== 'final' || !r || !r.sc || r.na) return;
      ['away', 'home'].forEach(function(side) {
        var o = out[g[side]] || (out[g[side]] = { ml: [], ats: [], total: [], btts: [], rfi: [] });
        if (r.su && r.su !== 'NA') o.ml.push(side === 'away' ? r.su : flipRes(r.su));
        if (r.ats && r.ats !== 'NA') o.ats.push(side === 'away' ? r.ats : flipRes(r.ats));
        if (r.tot && r.tot !== 'NA') o.total.push(r.tot);
        if (r.btts === 'Y' || r.btts === 'N') o.btts.push(r.btts);
        if (r.rfi === 'Y' || r.rfi === 'N') o.rfi.push(r.rfi);
      });
    });
    return (ctx._seq[key] = out);
  }
  function streakOf(seq) {
    var n = 0, last = seq[seq.length - 1];
    if (!last || last === 'T' || last === 'P') return null;
    for (var i = seq.length - 1; i >= 0 && seq[i] === last; i--) n++;
    return { kind: last, n: n };
  }
  // a team's lean in one market: 60%+ of 5+ games ({kind, x, y, rate, a}) or null
  function leanOf(m, seq) {
    var a = 0, b = 0, t = 0;
    seq.forEach(function(v) { if (v === HIT[m]) a++; else if (v === MISS[m]) b++; else t++; });
    var y = m === 'ml' ? a + b + t : a + b;
    if (y < LEAN_MIN) return null;
    var kind = a >= b ? HIT[m] : MISS[m], x = Math.max(a, b);
    return x / y >= 0.6 ? { kind: kind, x: x, y: y, rate: x / y, a: a } : null;
  }
  function staleOf(seq) {
    var t = 0;
    seq.forEach(function(v) { if (v === 'T' || v === 'P') t++; });
    return seq.length >= LEAN_MIN && t / seq.length >= STALE_MIN ? { kind: 'T', x: t, y: seq.length, rate: t / seq.length } : null;
  }
  function mtLabelId(m, x) {
    if (!x || !x.away || !x.home) return null;
    if (m === 'total' || m === 'btts' || m === 'rfi') return x.away !== x.home ? 'tug_of_war' : x.away === HIT[m] ? 'fireworks' : 'lockdown';
    if (m === 'ml' || m === 'ats') return x.away !== x.home ? 'mismatch' : x.away === 'W' ? 'heavyweights' : 'dumpster_fire';
    return null;
  }
  var COLLEGE = { ncaab: 1, ncaaf: 1 };
  // the words for one team's side of a market: "1Q ATS", "1H Over", "NRFI"
  function sideWords(ctx, k, m, kind) {
    var t = SEG_TAG[k] || k, nhl15 = ctx.sport === 'nhl' && k !== 'game';
    if (m === 'ml') return t + ' ML';
    if (m === 'ats') return t + ' ATS';
    if (m === 'total') return t + ' ' + (kind === 'O' ? 'Over' : 'Under') + (nhl15 ? ' 1.5' : '');
    if (m === 'btts') return t + ' BTTS ' + (kind === 'Y' ? 'Yes' : 'No');
    if (m === 'ml3') return t + ' Tie';
    return kind === 'Y' ? 'YRFI' : 'NRFI';
  }
  // a pill's short market: "1Q Spread", "1H ML", "1P Total 1.5"
  function mktTag(ctx, k, m) {
    var t = SEG_TAG[k] || k;
    var w = { ats: SPORTS[ctx.sport].family === 'spread' ? 'Spread' : lineWord(ctx.sport),
              ml: 'ML', total: ctx.sport === 'nhl' && k !== 'game' ? 'Total 1.5' : 'Total', btts: 'BTTS', rfi: 'NRFI', ml3: 'Tie · 3-Way' }[m];
    return m === 'rfi' ? 'NRFI / YRFI' : t + ' ' + w;
  }

  // ------------------------------------------------------------ 4. STREAKS
  // the Streaks platform's running streaks (streaks.json: fixed for the day),
  // the overall ones (not home / away only), 3+ (College Basketball 5+), no 2nd half
  var STK_M = { su: 'ml', tot: 'total', tie: 'ml3' };
  // Market | Result (Chris, Nov 30): "Game Win", "1P Loss", "Game Puck Line W"
  function atsWord(ctx) { return (ctx.sport === 'mlb' || ctx.sport === 'ncaabase') ? 'Run Line' : ctx.sport === 'nhl' ? 'Puck Line' : 'ATS'; }
  // phones: "Puck Line Win" -> "PL W", "ATS Loss" -> "ATS L"; desktop keeps the words
  function lineAbbr(h) {
    function ab(w) { return w === 'Puck Line' ? 'PL' : w === 'Run Line' ? 'RL' : w; }
    return String(h).replace(/(Puck Line|Run Line|ATS)( (?:Win|Loss))?/g, function(all, w, r) {
      return '<span class="nm-full">' + all + '</span><span class="nm-abbr">' + ab(w) + (r ? (r === ' Win' ? ' W' : ' L') : '') + '</span>';
    });
  }
  function stkWhat(ctx, s) {
    var t = SEG_TAG[s.k] || s.k, nhl15 = ctx.sport === 'nhl' && s.k !== 'game';
    if (s.m === 'su') return t + (s.kd === 'W' ? ' Win' : ' Loss');
    var aw = atsWord(ctx);
    var w = { ats: { W: aw + ' Win', L: aw + ' Loss' }, tie: { Y: 'Tie Yes', N: 'Tie No' },
      tot: { O: nhl15 ? 'Over 1.5' : 'Over', U: nhl15 ? 'Under 1.5' : 'Under' },
      btts: { Y: 'BTTS Yes', N: 'BTTS No' }, rfi: { Y: 'YRFI', N: 'NRFI' } }[s.m];
    w = w ? w[s.kd] : s.m;
    return s.m === 'rfi' ? w : t + ' ' + w;
  }
  function streaksSec(ctx, a, b, st) {
    var S = ctx.streaks;
    if (!S || !S.running) return '';
    var segs = SPORTS[ctx.sport].segs.filter(function(k) { return k !== '2h'; }), min = S.min_run || 3;   // no 2nd Half streaks
    var g = st.game && st.game.g, order = g ? [g.away, g.home] : [a, b];
    var by = {};
    order.forEach(function(t) {
      by[t] = S.running.filter(function(s) { return s.t === t && s.v === 'all' && segs.indexOf(s.k) !== -1 && s.n >= min; })
        .sort(function(x, y) { return y.n - x.n || segs.indexOf(x.k) - segs.indexOf(y.k); });
    });
    var name = { ncaab: 'College Basketball', ncaaf: 'College Football' }[ctx.sport] || ctx.label;
    var link = [ctx.root + ctx.slug + '/streaks/', 'All ' + name + ' streaks'];
    if (!by[order[0]].length && !by[order[1]].length) return section('streaks', 'Streaks', '<div class="mx-card"><p class="mx-none">No active streaks of ' + min + ' or more.</p></div>', { link: link });
    // open on a team that has one (never on a team showing 0)
    var cur = by[order[0]].length ? order[0] : order[1];
    var body = order.map(function(t) {
      var rows = by[t].map(function(s) {
        return '<li class="mx-stk"><span class="sk-len ' + heatCls(s.n) + '">' + s.n + '</span>' + teamChip(ctx, t, 20) +
          '<span class="mx-stk-w">' + lineAbbr(esc(stkWhat(ctx, s))) + ' · ' + s.n + ' straight</span></li>';
      }).join('');
      return pane('stk', t, t === cur, rows ? '<ul class="mx-list">' + rows + '</ul>' : '<p class="mx-none">No active streaks of ' + min + ' or more.</p>');
    }).join('');
    var p = pills('stk', order.map(function(t) { return [t, pillTeam(ctx, t, true) + ' · ' + by[t].length]; }), cur);
    return section('streaks', 'Streaks', '<div class="mx-card">' + body + '</div>', { pills: p, link: link });
  }
  register('streaks', streaksSec, true);

  // ------------------------------------------------------------ 5. TRENDS
  // Matchup Trends this game qualifies for (the Trends page's labels and
  // rules), then the League Trends that pick a side or total in this game
  function labelText(ctx, l, k, btts) {
    var seg = ((ctx.trends || {}).segments || {})[k] || 'segment';
    var t = (btts && l.tooltip_btts) || l.tooltip || '';
    return t.replace(/\{segment\}s/g, seg === 'first five' ? seg : seg + 's').replace(/\{segment\}/g, seg);
  }
  function matchupTrends(ctx, x) {
    var labels = ((ctx.trends || {}).tips || {}).matchup_labels || {}, g = x.g, out = [];
    SPORTS[ctx.sport].segs.forEach(function(k) {
      var seqs = teamSeqs(ctx, x.d, k);
      markets(ctx.sport, k).forEach(function(m) {
        if (COLLEGE[ctx.sport] && m === 'ml') return;   // no college moneyline on Trends (Chris, Nov 28)
        var leans = {}, lines = [];
        ['away', 'home'].forEach(function(side) {
          var slug = g[side], seq = ((seqs[slug] || {})[m === 'ml3' ? 'ml' : m]) || [];
          var ln = m === 'ml3' ? staleOf(seq) : leanOf(m, seq);
          if (!ln) return;
          leans[side] = ln.kind;
          var own = m === 'ml' || m === 'ats', px = own ? ln.a : ln.x, pr = own ? ln.a / ln.y : ln.rate;
          var run = m === 'ml3' ? null : streakOf(seq), n = 0;
          if (m === 'ml3') { for (var i = seq.length - 1; i >= 0 && (seq[i] === 'T' || seq[i] === 'P'); i--) n++; }
          var stN = m === 'ml3' ? n : run ? run.n : 0;
          lines.push({ rate: ln.rate, slug: slug, word: sideWords(ctx, k, m, ln.kind), pct: pct0(pr), rec: px + '-' + (ln.y - px), html: '<li class="mx-tline">' + teamChip(ctx, slug, 18) +
            '<span class="mx-tw">' + esc(sideWords(ctx, k, m, ln.kind)) + '</span><span class="mx-tp">' + pct0(pr) + ' <span class="mx-rec nw">(' + px + '-' + (ln.y - px) + ')</span></span>' +
            (stN >= 3 ? '<span class="mt-streak ' + heatCls(stN) + '">' + stN + ' straight</span>' : '') + '</li>' });
        });
        var id = m === 'ml3' ? (lines.length === 2 && ctx.sport === 'nhl' ? 'stalemate' : null) : mtLabelId(m, leans);
        if (!id || !labels[id]) return;
        lines.sort(function(p, q) { return q.rate - p.rate; });
        out.push({ k: k, m: m, id: id, label: labels[id], lines: lines });
      });
    });
    return out;
  }
  // League Trends cards that include this game, by the bet they make
  function leagueTrends(ctx, x) {
    var T = ctx.trends;
    if (!T || !T.slates) return [];
    if (!ctx._trIx) {
      ctx._trIx = {};
      Object.keys(T.slates).forEach(function(key) {
        (T.slates[key].cards || []).forEach(function(c) {
          if (c.scope === 'conf') return;   // conference cards: the Trends page only (Dec 17)
          (c.games || []).forEach(function(r) { (ctx._trIx[String(r.id)] = ctx._trIx[String(r.id)] || []).push({ c: c, r: r }); });
        });
      });
    }
    var g = x.g, segs = SPORTS[ctx.sport].segs, groups = {}, order = [];
    (ctx._trIx[String(g.id)] || []).forEach(function(o) {
      var c = o.c, r = o.r;
      if (segs.indexOf(c.seg) === -1 || (COLLEGE[ctx.sport] && c.mk === 'ml')) return;
      var who = r.side ? code(ctx, g[r.side]) + ' ' : '', bet = r.side ? mktTag(ctx, c.seg, c.mk) : (SEG_TAG[c.seg] || c.seg) + ' ' + (r.label || r.bet || '');
      var key = who + bet;
      if (!groups[key]) { groups[key] = { key: key, label: (who + bet).trim(), team: r.side ? g[r.side] : null, bet: bet, cards: [] }; order.push(key); }
      if (!groups[key].cards.some(function(y) { return y.id === c.id; })) groups[key].cards.push(c);
    });
    return order.map(function(k) { return groups[k]; }).sort(function(p, q) { return q.cards.length - p.cards.length; });
  }
  function unitsHtml(u) {
    var r = Math.round(u * 100) / 100, cls = r > 0.5 ? 'pos' : r < -0.5 ? 'neg' : 'mid';
    return '<span class="tm-u ' + cls + '">' + (r > 0 ? '+' : '') + r.toFixed(2) + 'u</span>';
  }
  // ---- League Trends on a matchup = the Trends index's (Chris, Nov 30):
  // All | Segment, then Segment · Market · Home / Away; Sort Units | %
  // (assets/matchup.js ltApply filters and sorts in place); the index's card:
  // the tag (Puck Line / Run Line), the i, the record, this game's bet
  function ltEntries(ctx, x) {
    var T = ctx.trends, g = x.g, segs = SPORTS[ctx.sport].segs, seen = {}, out = [];
    if (!T || !T.slates) return out;
    leagueTrends(ctx, x);   // builds ctx._trIx
    (ctx._trIx[String(g.id)] || []).forEach(function(o) {
      var c = o.c, r = o.r, id = c.id + '|' + (r.side || r.bet || '');
      if (segs.indexOf(c.seg) === -1 || (COLLEGE[ctx.sport] && c.mk === 'ml') || seen[id]) return;
      seen[id] = 1;
      out.push(o);
    });
    return out.sort(function(p, q) { return (q.c.units || 0) - (p.c.units || 0) || (q.c.rate || 0) - (p.c.rate || 0); });
  }
  function ltTag(ctx, c) {
    var t = String(c.tag || '').replace(/ ATS$/, ' Spread');
    return c.mk === 'ats' && lineWord(ctx.sport) !== 'Spread' ? t.replace(/ Spread$/, ' ' + lineWord(ctx.sport)) : t;
  }
  function ltBetNum(g, c, r) {
    var o = segOdds(g, c.seg) || {};
    if (r.side && c.mk === 'ats') { var a = (o.ats || {})[r.side]; return a && a.line != null ? signed(a.line) : ''; }
    if (r.side && c.mk === 'ml') { var p = (o.ml || {})[r.side]; return typeof p === 'number' ? priceTxt(p) : ''; }
    if (!r.side && c.mk === 'total' && o.total && o.total.line != null) return String(o.total.line);
    if (r.side && c.mk === 'tt') { var t = (o.tt || {})[r.side]; return t && t.line != null ? (r.bet === 'under' ? 'TT u' : 'TT o') + t.line : (r.bet === 'under' ? 'TT Under' : 'TT Over'); }   // Dec 6
    return '';
  }
  // the trend's (i), the Trends page's (assets/sport.js trInfo; Chris, Dec 17): what counts, the split, Last 5 | Last 10
  // a game's result in the (i): totals and team totals read O / U (warm / purple), the rest W / L / P (Chris, Dec 17)
  function tiRes(c, r) {
    if ((c.mk === 'total' || c.mk === 'tt') && r.r !== 'P') {
      var over = /(^|\s)(o\d|Over)/.test(String(r.b || '')), o = (r.r === 'W') === over;
      return '<span class="ti-r ti-' + (o ? 'o' : 'u') + '">' + (o ? 'O' : 'U') + '</span>';
    }
    return '<span class="ti-r ti-' + esc(String(r.r).toLowerCase()) + '">' + esc(r.r) + '</span>';
  }
  var TI_SPLIT = { nonconf: 'Non-conference', conf: 'Conference games', home: 'Home', road: 'Road', l30: 'Last 30 days', prior: 'Before that' };
  function ltInfo(ctx, c) {
    var I = c.info, head = c.title + ' · ' + ltTag(ctx, c);
    var split = (I.split || []).map(function(x) {
      var n = x[1] + x[2], lab = TI_SPLIT[x[0]] || x[0], p = n ? x[1] / n : null, tone = p == null ? '' : p > (c.base || 0.5) ? ' ti-up' : ' ti-dn';
      return '<span class="ti-box"><span class="ti-lab">' + esc(lab) + '</span><span class="ti-big' + tone + '">' + (n ? pct0(p) : '-') + '</span><span>' + (n ? x[1] + '-' + x[2] : 'No games') + '</span></span>';
    }).join('');
    var rows = I.recent.map(function(r, i) {
      var sc = r.sc && r.sc.length === 2 ? r.sc[0] + '-' + r.sc[1] : '';
      return '<span class="ti-row"' + (i >= 5 ? ' data-ti-x hidden' : '') + '><span class="ti-d">' + esc(r.d) + '</span><span class="ti-g">' + esc(r.b) +
        '<span class="ti-m">' + esc(r.a + ' @ ' + r.h) + '</span></span><span class="ti-sc">' + esc(sc) + '</span>' + tiRes(c, r) + '</span>';
    }).join('');
    function wl(xs) { var w = 0, l = 0; xs.forEach(function(r) { if (r.r === 'W') w++; else if (r.r === 'L') l++; }); return w + '-' + l; }
    var n10 = I.recent.length, tog = '<span class="ti-tog"><span role="button" tabindex="0" class="ti-pill on" data-ti-n="5">Last ' + Math.min(5, n10) + ' · ' + wl(I.recent.slice(0, 5)) + '</span>' +
      (n10 > 5 ? '<span role="button" tabindex="0" class="ti-pill" data-ti-n="10">Last ' + n10 + ' · ' + wl(I.recent) + '</span>' : '') + '</span>';
    return '<span class="ti"><span class="tip-t">' + esc(head) + '</span><span class="tip-d">' + esc(c.meaning || '') + '</span>' +
      '<span class="ti-split">' + split + '</span>' + tog + '<span class="ti-rows">' + rows + '</span>' +
      '<span class="tip-c">' + esc('League average: ' + pct0(c.base) + '. Pushes left out. ' + (c.seg === 'game' ? 'Final scores.' : (SEG_NAME[c.seg] || c.seg) + ' scores.')) + '</span></span>';
  }
  function ltCard(ctx, g, o) {
    var c = o.c, r = o.r, num = ltBetNum(g, c, r), n = num ? ' <span class="tr-num nw">' + esc(num) + '</span>' : '';
    var bet = r.side ? 'Bet ' + teamChip(ctx, g[r.side], 16) + n
      : (num ? esc(String(r.label || '').replace(/\s+\d+(\.\d+)?$/, '')) + n : esc(r.label || ''));
    var rec = c.mk === 'ml3' && c.avg != null ? 'Hit ' + c.w + ' of ' + (c.w + c.l) : '<span class="tr-pr">' + pct0(c.rate) + ' <span class="mx-rec nw">(' + c.w + '-' + c.l + ')</span></span>';
    var cmp = c.mk === 'ml3' && c.avg != null ? '' : c.base != null ? esc('Trend: ' + pct0(c.rate) + ' (' + c.w + '-' + c.l + ')') + '<br>' + esc('League Average: ' + pct0(c.base)) : '';
    var tip = '<button type="button" class="info-tip" aria-label="About ' + esc(c.title) + '">i<span class="tip-bubble" role="tooltip">' + (c.info && c.info.recent && c.info.recent.length ? ltInfo(ctx, c) : '<span class="tip-t">' + esc(c.title) + '</span>' +
      (c.meaning ? '<span class="tip-d">' + esc(c.meaning) + '</span>' : '') + (cmp ? '<span class="tip-c">' + cmp + '</span>' : '')) + '</span></button>';
    return '<div class="mx-card tr-card mx-ltc" data-seg="' + esc(c.seg) + '" data-mk="' + esc(c.mk) + '" data-side="' + esc(r.side || '') + '" data-u="' + (c.units || 0) + '" data-r="' + (c.rate || 0) + '">' +
      '<div class="tr-top"><span class="lt-tag">' + esc(ltTag(ctx, c)) + '</span>' + tip + '</div><h4 class="mx-tn">' + esc(c.title) + '</h4>' +
      '<p class="mx-ltr">' + rec + ' · ' + unitsHtml(c.units || 0) + '</p><p class="mx-ltbet">' + bet + '</p></div>';
  }
  function ltRow(f, opts, cur, label, attrs) {
    return '<div class="seg-toggle tr-frow" role="group" aria-label="' + label + '" data-ltf="' + f + '">' + opts.map(function(o) {
      return '<button type="button" class="seg-btn" data-v="' + esc(o[0]) + '"' + (o[2] || '') + ' aria-pressed="' + (o[0] === cur) + '">' + o[1] + '</button>';
    }).join('') + '</div>';
  }
  function ltBox(ctx, g, lt) {
    var list = ltEntries(ctx, { g: g, d: null });
    if (!list.length) return '<p class="mx-none">No league trends for this game.</p>';
    var segs = SPORTS[ctx.sport].segs.filter(function(k) { return list.some(function(o) { return o.c.seg === k; }); });
    // the sport's market order (NBA Spread · Total · Moneyline; NHL Moneyline · Puck Line · Total · BTTS)
    var order = [], mks = [];
    segs.forEach(function(k) { markets(ctx.sport, k).forEach(function(m) { if (order.indexOf(m) === -1) order.push(m); }); });
    if (order.indexOf('tt') === -1) order.push('tt');   // Team Total last (Dec 6)
    order.forEach(function(m) { var ss = segs.filter(function(k) { return list.some(function(o) { return o.c.seg === k && o.c.mk === m; }); }); if (ss.length) mks.push([m, ss]); });
    var seg0 = segs[0], mk0 = (mks.filter(function(x) { return x[1].indexOf(seg0) !== -1; })[0] || [])[0];
    var mode = ltRow('mode', [['all', 'All'], ['seg', 'Segment']], 'all', 'Show');
    var sort = ltRow('sort', [['pct', '%'], ['units', 'Units']], 'pct', 'Sort by');   // % first and the default (Chris, Dec 1)
    var segRow = segs.length > 1 ? ltRow('seg', segs.map(function(k) { return [k, esc(SEG_NAME[k])]; }), seg0, 'Segment') : '';
    var mkRow = ltRow('mkt', mks.map(function(x) {
      return [x[0], esc(mktName(ctx.sport, x[1].indexOf(seg0) !== -1 ? seg0 : x[1][0], x[0])), ' data-segs="' + x[1].join(' ') + '"' + (x[1].indexOf(seg0) === -1 ? ' hidden' : '')];
    }), mk0, 'Market');
    var sideRow = ltRow('side', [['all', 'All'], ['home', 'Home'], ['away', 'Away']], 'all', 'Side');
    return '<div class="mx-ltbox" data-lt-mode="all" data-lt-sort="pct" data-lt-seg="' + esc(seg0) + '" data-lt-mkt="' + esc(mk0 || '') + '" data-lt-side="all">' +
      '<div class="tr-filters"><div class="tr-frow2">' + mode + '<span class="tr-sortl t-label">Sort</span>' + sort + '</div>' +
      '<div class="mx-ltseg" hidden>' + segRow + mkRow + sideRow + '</div></div>' +
      '<div class="mx-lgrid mx-ltgrid">' + list.map(function(o) { return ltCard(ctx, g, o); }).join('') + '</div>' +
      '<p class="mx-none mx-ltnone" hidden>No league trends here for this game.</p></div>';
  }
  // Team Trends (assets/team_trends.js, the Trends page's engine and card)
  var TTM = require('../assets/team_trends.js');
  function ttOf(ctx) { return ctx._tt || (ctx._tt = TTM.create(ctx.D, (ctx.trends || {}).markets || [])); }
  function ttHelpers(ctx) {
    return {
      team: function(slug) { return teamChip(ctx, slug, 18); },
      code: function(slug) { return esc(code(ctx, slug)); },
      logo: function(slug) { return badge(ctx, slug, 16); },
      time: function(g) { return g.start ? timeET(g.start) : 'TBD'; }
    };
  }
  function trendsSec(ctx, a, b, st) {
    var x = st.game;
    if (!x || !ctx.trends) return '';
    var mt = matchupTrends(ctx, x), lt = leagueTrends(ctx, x), body = '', g = x.g;
    var tt = ttOf(ctx).cards({ games: [g], before: x.d });
    if (mt.length) {
      // one button per trend type, no repeats and no market labels; its cards: one per market it applies to
      var types = [], by = {};
      mt.forEach(function(t) { if (!by[t.id]) { by[t.id] = []; types.push(t.id); } by[t.id].push(t); });
      body += '<div class="mx-tsub"><h3 class="mx-h3">Matchup Trends</h3>' + pills('mt', types.map(function(id) { return [id, esc(by[id][0].label.label)]; }), types[0]) + '</div>' +
        types.map(function(id, i) {
          var list = by[id];
          // a lone type has no pill row: its name heads the cards
          return pane('mt', id, i === 0, (types.length === 1 ? '<p class="mx-ttype">' + esc(list[0].label.label) + '</p>' : '') +
            '<p class="mx-sub mx-tdesc"><span class="def-hi def-name">' + esc(list[0].label.label.replace(/^[^A-Za-z]+/, '')) + ':</span> ' + defHi(esc(labelText(ctx, list[0].label, list[0].k, list[0].m === 'btts'))) + '</p><div class="mx-lgrid">' + list.map(function(t) {
            return '<div class="mx-card"><h4 class="mx-tn">' + esc(mktTag(ctx, t.k, t.m)) + '</h4><ul class="mx-list">' + t.lines.map(function(l) { return l.html; }).join('') + '</ul></div>';
          }).join('') + '</div>');
        }).join('');
    }
    // Team Trends under Matchup Trends (first when there are none); neither: says so (Chris, Nov 30)
    if (tt.length) body += '<div class="mx-tsub"><h3 class="mx-h3">Team Trends</h3></div>' + ttOf(ctx).box(tt, ttHelpers(ctx), { past: g.state === 'final' });
    if (!mt.length && !tt.length) body += '<p class="mx-none">' + (lt.length ? 'No matchup or team trends for this game.' : 'No trends are available for this matchup.') + '</p>';
    if (lt.length) body += '<div class="mx-tsub"><h3 class="mx-h3">League Trends</h3></div>' + ltBox(ctx, g, lt);
    var name = { ncaab: 'College Basketball', ncaaf: 'College Football' }[ctx.sport] || ctx.label;
    return section('trends', 'Trends', body, { link: [ctx.root + ctx.slug + '/trends/', 'All ' + name + ' trends'] });
  }
  register('trends', trendsSec, true);


  // ------------------------------------------------------------ team records (the team pages' rules)
  function fbUnits(r) { return r === 'W' ? 0.9091 : r === 'L' ? -1 : 0; }   // -110 when only the line was saved
  // one team's result in a market: {r: W | L | T, u}; records count only games with a line
  function bet(g, k, m, slug) {
    var r = segRes(g, k);
    if (!r || !r.sc || r.na) return null;
    var home = g.home === slug, i = home ? 1 : 0, u = r.u || {}, o = segOdds(g, k) || {};
    function side(x) { if (!x || x === 'NA') return null; x = home ? flipRes(x) : x; return x === 'P' ? 'T' : x; }
    if (m === 'ml3') { var su3 = r.su; if (!su3 || su3 === 'NA' || !o.ml3) return null; return { r: su3 === 'T' || su3 === 'P' ? 'W' : 'L', u: u.ml3 ? u.ml3[2] : null }; }
    if (m === 'ml') { if (!u.su && !o.ml) return null; var x = side(r.su); return x ? { r: x, u: u.su ? u.su[i] : null } : null; }
    if (m === 'ats') { if (!o.ats && !u.ats) return null; var a = side(r.ats); return a ? { r: a, u: u.ats ? u.ats[i] : fbUnits(a) } : null; }
    if (m === 'total') {
      if (!r.tot || r.tot === 'NA' || (!o.total && !u.tot)) return null;
      var t = { O: 'W', U: 'L', P: 'T' }[r.tot];
      return { r: t, u: u.tot ? u.tot[0] : fbUnits(t) };
    }
    if (m === 'btts') return r.btts === 'Y' || r.btts === 'N' ? { r: r.btts === 'Y' ? 'W' : 'L', u: u.btts ? u.btts[0] : null } : null;
    if (m === 'rfi') return r.rfi === 'Y' || r.rfi === 'N' ? { r: r.rfi === 'N' ? 'W' : 'L', u: u.rfi ? u.rfi[1] : null } : null;
    if (m === 'tt') {   // the team's own total: Over = W, units its Over's; only games with its line
      var tx = (r.tt || [])[i];
      if (!tx || tx === 'NA' || !(o.tt || {})[home ? 'home' : 'away']) return null;
      var tr = { O: 'W', U: 'L', P: 'T' }[tx];
      return { r: tr, u: u.tt && u.tt[i * 2] != null ? u.tt[i * 2] : fbUnits(tr) };
    }
    return null;
  }
  function agg(games, slug, k, m, side) {
    var a = { w: 0, l: 0, t: 0, gp: 0, units: 0, priced: 0 };
    games.forEach(function(g) {
      if ((side === 'home' && g.home !== slug) || (side === 'away' && g.away !== slug)) return;
      var b = bet(g, k, m, slug);
      if (!b) return;
      a.gp++;
      if (b.r === 'W') a.w++; else if (b.r === 'L') a.l++; else a.t++;
      if (b.u != null) { a.units += b.u; a.priced++; }
    });
    var d = m === 'ml3' ? a.w + a.l + a.t : a.w + a.l;   // ties and pushes stay out of the % (the Tie bet counts every game)
    a.pct = d ? a.w / d : null;
    a.tiePct = a.gp ? a.t / a.gp : null;
    return a;
  }
  // a team's finished games, oldest first: this season, else (no game played yet) last season's
  function teamFinals(ctx, slug) {
    ctx._tf = ctx._tf || {};
    if (ctx._tf[slug]) return ctx._tf[slug];
    var cur = allGames(ctx.D.games).filter(function(x) { return x.g.state === 'final' && (x.g.away === slug || x.g.home === slug); });
    var out = { list: cur, last: false };
    if (!cur.length) out = { list: allGames(ctx.prev).filter(function(x) { return x.g.state === 'final' && (x.g.away === slug || x.g.home === slug); }), last: true };
    return (ctx._tf[slug] = out);
  }
  function recTxt(a, m) {
    if (!a.gp) return '-';
    if (m === 'ml' && ctx_ties(a)) return a.w + '-' + a.l + '-' + a.t;
    return a.w + '-' + a.l + (a.t ? '-' + a.t : '');
  }
  function ctx_ties(a) { return a.t > 0; }
  function ordinal(n) { var s = ['th', 'st', 'nd', 'rd'], v = n % 100; return n + (s[(v - 20) % 10] || s[v] || s[0]); }
  // the team's rank in the league by % in a market (this season, 1st = the highest)
  function leagueRank(ctx, slug, k, m) {
    ctx._rk = ctx._rk || {};
    var key = k + '|' + m;
    if (!ctx._rk[key]) {
      var rows = Object.keys(ctx.D.teams).map(function(t) {
        var tf = teamFinals(ctx, t);
        return tf.last ? null : { t: t, a: agg(tf.list.map(function(x) { return x.g; }), t, k, m, 'all') };
      }).filter(function(r) { return r && r.a.pct != null && r.a.gp >= 3; });
      rows.sort(function(p, q) { return q.a.pct - p.a.pct; });
      var out = {}, prev = null, rank = 0;
      rows.forEach(function(r, i) { if (prev === null || r.a.pct !== prev) rank = i + 1; prev = r.a.pct; out[r.t] = rank; });
      ctx._rk[key] = out;
    }
    return ctx._rk[key][slug] || null;
  }
  function pctTxt(x) { return x == null ? '-' : Math.round(x * 100) + '%'; }
  // games before a record gets a color (Chris, Nov 30): 5 for daily sports, 3 for weekly
  function minEdge(ctx) { return { nfl: 3, ncaaf: 3 }[ctx.sport] || 5; }
  // "58% (11-8) +2.30u"; ties in the record when the market has them (NHL 1P ML: "80% (4-1-11)")
  function recordHtml(a, m, k, ctx) {
    if (!a.gp) return '-';
    if (m === 'ml' && ctx.sport === 'nhl' && k !== 'game') {
      return pctTxt(a.pct) + ' <span class="mx-rec nw">(' + a.w + '-' + a.l + '-' + a.t + ')</span>' + (a.priced ? ' ' + unitsHtml(a.units) : '');
    }
    return pctTxt(a.pct) + ' <span class="mx-rec nw">(' + recTxt(a, m) + ')</span>' + (a.priced ? ' ' + unitsHtml(a.units) : '');
  }
  function pairOrder(st, a, b) { var g = st.game && st.game.g; return g ? [g.away, g.home] : [a, b]; }
  function segsWithData(ctx, ks, has) { return ks.filter(has); }

  // ------------------------------------------------------------ 6. SIDE BY SIDE
  // SIDE BY SIDE (Chris, Nov 30): no "who has the edge" highlighting, no wide
  // gap; desktop 4 cards (1Q, 1H, Game, 2H) in one row, 2 rows of 2 when they
  // don't fit; phones one card and a segment toggle. Away record under the
  // away team, Home record under the home team. No league ranks (Dec 6).
  function sideBySide(ctx, a, b, st) {
    var t = pairOrder(st, a, b), neu = neutral(st.game && st.game.g);
    var A = teamFinals(ctx, t[0]), B = teamFinals(ctx, t[1]);
    if (!A.list.length && !B.list.length) return '';
    var ga = A.list.map(function(x) { return x.g; }), gb = B.list.map(function(x) { return x.g; });
    var ks = SPORTS[ctx.sport].segs.filter(function(k) {
      return markets(ctx.sport, k).some(function(m) { return agg(ga, t[0], k, m, 'all').gp || agg(gb, t[1], k, m, 'all').gp; });
    });
    if (!ks.length) return '';
    var cards = ks.map(function(k, i) {
      var rows = markets(ctx.sport, k).map(function(m) {
        var xa = agg(ga, t[0], k, m, 'all'), xb = agg(gb, t[1], k, m, 'all');
        if (!xa.gp && !xb.gp) return '';
        var sa = neu ? null : agg(ga, t[0], k, m, 'away'), sb = neu ? null : agg(gb, t[1], k, m, 'home');
        var what = { total: ' · Over %', btts: ' · Yes %', ml3: ' · Tie %', rfi: ' · NRFI %' }[m] || '';
        // no league rank after the record (Chris, Dec 6: it took up space)
        var val = function(x, sub, word) {
          return '<div class="mx-sv"><span class="mx-svm">' + recordHtml(x, m, k, ctx) + '</span>' +
            (sub && sub.gp ? '<span class="mx-svs">' + word + ' ' + recordHtml(sub, m, k, ctx) + '</span>' : '') + '</div>';
        };
        return '<div class="mx-sbr"><p class="mx-sbl t-label">' + esc(mktName(ctx.sport, k, m) + what) + '</p><div class="mx-sb2">' + val(xa, sa, 'Away') + val(xb, sb, 'Home') + '</div></div>';
      }).join('');
      var head = '<div class="mx-sb2 mx-sbh">' + teamChip(ctx, t[0], 18) + teamChip(ctx, t[1], 18) + '</div>';
      return pane('sbs', k, i === 0, '<div class="mx-card mx-sbc"><h3 class="mx-h3">' + esc(SEG_NAME[k]) + '</h3>' + head + rows + '</div>');
    }).join('');
    var note = A.last || B.last ? '<p class="mx-sub">' + [A, B].map(function(x, i) { return x.last ? esc(code(ctx, t[i])) + ': last season (no game yet this season)' : ''; }).filter(Boolean).join(' · ') + '</p>' : '';
    return section('sbs', 'Side by Side', '<div class="mx-segcards mx-n' + ks.length + '">' + cards + '</div>' + note, { pills: '<div class="mx-mob">' + segPills(ctx, 'sbs', ks) + '</div>' });
  }
  register('sbs', sideBySide, true);

  // ------------------------------------------------------------ 7. HEAD TO HEAD
  // the columns per segment: the period family's and the spread family's markets (no Tie · 3-Way here)
  function logMarkets(ctx, k) {
    var ms = ctx.sport === 'nhl' ? (k === 'game' ? ['su', 'ats', 'total'] : ['su', 'total', 'btts'])
      : ctx.sport === 'mlb' ? (k === '1i' ? ['su', 'rfi'] : ['su', 'ats', 'total']) : ctx.sport === 'ncaabase' ? ['su', 'total', 'ats'] : ['su', 'ats', 'total'];
    return withTT(ctx, k, ms);   // the team total last (the log's team's own)
  }
  // one market's cell for one meeting, from a team's side (log) or the game's (null)
  function marketCell(ctx, g, k, m, slug) {
    var r = segRes(g, k), o = segOdds(g, k) || {};
    if (!r || !r.sc || r.na) return '-';
    if (m === 'su') {
      var sc = r.sc, home = slug ? g.home === slug : false;
      if (!slug) {
        var w = sc[0] > sc[1] ? g.away : sc[1] > sc[0] ? g.home : null;
        return '<span class="nw">' + sc[0] + '-' + sc[1] + '</span> ' + (w ? teamChip(ctx, w, 16) : tag('T', 'T'));
      }
      var mine = home ? sc[1] : sc[0], theirs = home ? sc[0] : sc[1], res = mine > theirs ? 'W' : mine < theirs ? 'L' : 'T';
      return '<span class="nw">' + mine + '-' + theirs + '</span> ' + tag(res, res);
    }
    if (m === 'ats') {
      if (!o.ats || !r.ats || r.ats === 'NA') return '-';
      if (!slug) {
        var cov = r.ats === 'W' ? 'away' : r.ats === 'L' ? 'home' : null, ln = o.ats.away || {};
        return '<span class="nw">' + esc(code(ctx, g.away) + ' ' + signed(ln.line)) + '</span> ' + (cov ? teamChip(ctx, g[cov], 16) : tag('P', 'P'));
      }
      var h = g.home === slug, mine2 = (o.ats[h ? 'home' : 'away'] || {}).line, x = h ? flipRes(r.ats) : r.ats;
      return '<span class="nw">' + esc(signed(mine2)) + '</span> ' + tag(x === 'W' || x === 'L' ? x : 'P', x === 'W' || x === 'L' ? x : 'P');
    }
    if (m === 'total') {
      if (!o.total || !r.tot || r.tot === 'NA') return '-';
      return '<span class="nw">' + esc(o.total.line) + '</span> ' + tag(r.tot, r.tot);
    }
    if (m === 'btts') return r.btts === 'Y' || r.btts === 'N' ? tag(r.btts, r.btts === 'Y' ? 'Yes' : 'No') : '-';
    if (m === 'rfi') return r.rfi === 'Y' || r.rfi === 'N' ? tag(r.rfi === 'Y' ? 'O' : 'U', r.rfi === 'Y' ? 'YRFI' : 'NRFI') : '-';
    return '-';
  }
  function colName(ctx, k, m) { return m === 'su' ? (SEG_TAG[k] || k) : mktShort(ctx.sport, k, m); }
  // ---- the shared game log (team pages' Game Log, matchup pages' Game Logs
  // and Head to Head; Chris, Nov 30): one team's side. Colored cells, the
  // number kept in them, no W / L / O / U pills: the segment score and the
  // spread get the win color when this team won or covered (transparent
  // otherwise); the O/U gets the Over or Under color (BTTS Yes / YRFI warm,
  // No / NRFI cool). Dates are plain text. Each cell carries its closing
  // price (Chris, Nov 30): the score with this team's moneyline, the spread
  // with its price, the total / BTTS / NRFI with the price of the side that
  // hit ("o -150"); beside the number on desktop, under it on phones. No
  // Final column: the segment's score is the first column (the Game pane's
  // is the final).
  function priceTxt(p) { return p == null || p === '' || isNaN(+p) ? '' : (+p > 0 ? '+' : '') + Math.round(+p); }
  function logCell(ctx, g, k, m, slug) {
    var r = segRes(g, k), o = segOdds(g, k) || {}, home = g.home === slug, sd = home ? 'home' : 'away';
    function td(txt, cls, px) {
      return '<td class="mx-lc' + (cls ? ' ' + cls : '') + '"><span class="nw">' + esc(txt) + '</span>' +
        (px ? '<span class="mx-px nw">' + esc(px) + '</span>' : '') + '</td>';
    }
    if (!r || !r.sc || r.na) return td('-');
    if (m === 'su') {
      // Score (green when the team won the segment; phones: its price under it), then ML (desktop)
      var mine = home ? r.sc[1] : r.sc[0], theirs = home ? r.sc[0] : r.sc[1], px = priceTxt((o.ml || {})[sd]);
      var won = mine > theirs ? 'res-win' : mine === theirs ? 'res-push' : '';   // a tied segment: the push color (Dec 6)
      var score = '<td class="mx-lc' + (won ? ' ' + won : '') + '"><span class="nw">' + esc(mine + '-' + theirs) + '</span>' +
        (px ? '<span class="mx-px mx-px-m nw">' + esc(px) + '</span>' : '') + '</td>';
      return score + '<td class="mx-lc mx-mlc' + (px && won ? ' res-win' : '') + '"><span class="nw">' + esc(px || '-') + '</span></td>';
    }
    if (m === 'ats') {
      if (!o.ats || !r.ats || r.ats === 'NA') return td('-');
      var row = o.ats[sd] || {}, x = home ? flipRes(r.ats) : r.ats;
      return td(row.line == null ? '-' : signed(row.line), x === 'W' ? 'res-win' : x === 'P' || x === 'T' ? 'res-push' : '', priceTxt(row.price));
    }
    if (m === 'total') {
      if (!o.total || !r.tot || r.tot === 'NA') return td('-');
      var hit = r.tot === 'O' ? 'over' : r.tot === 'U' ? 'under' : null, tp = hit ? priceTxt(o.total[hit]) : '';
      return td(String(o.total.line), hit === 'over' ? 'res-over' : hit === 'under' ? 'res-under' : r.tot === 'P' ? 'res-push' : '', tp ? hit.charAt(0) + ' ' + tp : r.tot === 'P' ? 'push' : '');
    }
    if (m === 'btts') {
      if (r.btts !== 'Y' && r.btts !== 'N') return td('-');
      return td(r.btts === 'Y' ? 'Yes' : 'No', r.btts === 'Y' ? 'res-over' : 'res-under', priceTxt((o.btts || {})[r.btts === 'Y' ? 'yes' : 'no']));
    }
    if (m === 'rfi') {
      if (r.rfi !== 'Y' && r.rfi !== 'N') return td('-');
      return td(r.rfi === 'Y' ? 'YRFI' : 'NRFI', r.rfi === 'Y' ? 'res-over' : 'res-under', priceTxt((o.nrfi_yrfi || {})[r.rfi === 'Y' ? 'yrfi' : 'nrfi']));
    }
    if (m === 'tt') {   // this team's own total: the line, Over warm / Under cool, the hit side's price
      var tq = (o.tt || {})[sd], tx = (r.tt || [])[home ? 1 : 0];
      if (!tq || typeof tq.line !== 'number' || !tx || tx === 'NA') return td('-');
      var th = tx === 'O' ? 'over' : tx === 'U' ? 'under' : null, tpx = th ? priceTxt(tq[th]) : '';
      return td(num1(tq.line), th === 'over' ? 'res-over' : th === 'under' ? 'res-under' : tx === 'P' ? 'res-push' : '', tpx ? th.charAt(0) + ' ' + tpx : tx === 'P' ? 'push' : '');
    }
    return td('-');
  }
  // list: [{g, d}] newest first; first: rows shown before "Show more"
  // (5 is the site standard); more: the class the button reveals
  function logTable(ctx, list, slug, k, first, more) {
    var ms = k === '2h' ? ['su', 'ats', 'total'] : logMarkets(ctx, k);
    var head = '<tr><th scope="col">Date</th><th scope="col">Opp</th>' + ms.map(function(m) {
      return m === 'su' ? '<th scope="col">Score</th><th scope="col" class="mx-mlc">ML</th>' : '<th scope="col">' + esc(colName(ctx, k, m)) + '</th>';
    }).join('') + '</tr>';
    var rows = list.map(function(x, i) {
      var g = x.g, home = g.home === slug, opp = home ? g.away : g.home;
      var dd = mdy(x.d);
      return '<tr' + (i >= first ? ' class="' + more + '" hidden' : '') + '><td class="mx-d"><span class="nm-full">' + esc(dd) + '</span><span class="nm-abbr">' + esc(dd.replace(/\/\d+$/, '')) + '</span></td>' +
        '<td class="mx-oc"><span class="nw">' + (neutral(g) ? 'vs ' : home ? 'vs ' : '@ ') + teamChip(ctx, opp, 16) + '</span></td>' +
        ms.map(function(m) { return logCell(ctx, g, k, m, slug); }).join('') + '</tr>';
    }).join('');
    return '<table class="mx-tbl mx-log2"><thead>' + head + '</thead><tbody>' + rows + '</tbody></table>';
  }
  function headToHead(ctx, a, b, st) {
    var meets = st.prev.concat(st.cur.filter(function(x) { return x.g.state === 'final'; })).reverse();
    if (!meets.length) return section('h2h', 'Head to Head', '<div class="mx-card"><p class="mx-none">First meeting in our tracked history.</p></div>');
    var ks = SPORTS[ctx.sport].segs.filter(function(k) { return meets.some(function(x) { var r = segRes(x.g, k); return r && r.sc; }); });
    if (!ks.length) return '';
    // the shared game log, from the first team's side: the last 5 meetings, then Show more (5 is the site standard)
    var me = pairOrder(st, a, b)[0];
    var panes = ks.map(function(k, i) { return pane('h2h', k, i === 0, logTable(ctx, meets, me, k, 5, 'h2h-more')); }).join('');
    var more = meets.length > 5 ? '<button type="button" class="tr-more" data-mx-more="h2h-more">More</button>' : '';
    return section('h2h', 'Head to Head', '<div class="mx-card"><p class="mx-sub mx-side">From the ' + esc(shortName(ctx, me)) + ' side.</p>' + panes + more + '</div>', { pills: segPills(ctx, 'h2h', ks) });
  }
  register('h2h', headToHead, false);

  // ------------------------------------------------------------ 10. GAME LOGS
  var LOG_FIRST = 5;
  function gameLogs(ctx, a, b, st) {
    var t = pairOrder(st, a, b), segs = SPORTS[ctx.sport].segs;
    var lists = t.map(function(slug) { var tf = teamFinals(ctx, slug); return tf.list.slice(-LOG_FIRST).reverse(); });
    if (!lists[0].length && !lists[1].length) return '';
    var ks = segs.filter(function(k) { return lists.some(function(l) { return l.some(function(x) { var r = segRes(x.g, k); return r && r.sc; }); }); });
    if (!ks.length) return '';
    // the team pages' log: the last 5 games; the team page has the season (Chris, Nov 30)
    var body = t.map(function(slug, ti) {
      var list = lists[ti];
      var inner = ks.map(function(k, i) { return pane('lgs', k, i === 0, list.length ? logTable(ctx, list, slug, k, LOG_FIRST, 'lg-more') : '<p class="mx-none">No games yet.</p>'); }).join('');
      var url = teamUrl(ctx, slug);
      return pane('lgt', slug, ti === 0, inner + (url ? '<p class="mx-link"><a href="' + url + '#mx-log">Full game log &rarr;</a></p>' : '') +
        (teamFinals(ctx, slug).last ? '<p class="mx-sub">Last season (no game yet this season).</p>' : ''));
    }).join('');
    var tp = pills('lgt', t.map(function(slug) { return [slug, pillTeam(ctx, slug)]; }), t[0]);
    return section('logs', 'Game Logs', '<div class="mx-card">' + body + '</div>', { pills: tp + segPills(ctx, 'lgs', ks) });
  }
  register('logs', gameLogs, true);


  // ------------------------------------------------------------ 8. SITUATIONAL SPOTS
  // the team's own record in tonight's spots (assets/situational.js: the rows its
  // game fits, 5+ games), a heat cell per market; grouped under small labels
  var SPOT_GROUP = { tip: 'Schedule', drop: 'Schedule', ko: 'Schedule', rest: 'Rest & travel', opp: 'Opponent', rank: 'Opponent',
                     prev: 'Form', ha: 'Line', spread: 'Line', size: 'Line', goalie: 'Goalie' };
  var SPOT_ORDER = ['Schedule', 'Rest & travel', 'Opponent', 'Form', 'Line', 'Conditions', 'Goalie'];
  function spotsSec(ctx, a, b, st) {
    var E = ctx.sit, x = st.game;
    if (!E || !E.boardHtml || !E.sections || !x || st.state !== 'upcoming') return '';
    var g = x.g, t = [g.away, g.home], ks = SPORTS[ctx.sport].segs, any = false;
    // the Splits and team pages' board: the same rows, names and colors, only the spots that apply to this game
    var body = t.map(function(slug, ti) {
      var inner = ks.map(function(k, ki) {
        var fit = E.boardFit(k, slug, g.id);
        var view = { mode: 'team', slug: slug, small: 'record', fit: fit, only: true };
        var sides = fit ? E.boardHtml(k, 'sides', view) : '', totals = fit ? E.boardHtml(k, 'totals', view) : '';
        if (/no sides market/.test(sides)) sides = totals;
        if (sides || totals) any = true;
        var none = '<p class="mx-none">No spots with games yet for this one.</p>';
        return pane('sps', k, ki === 0, pane('sxs', 'sides', true, sides || none) + pane('sxs', 'totals', false, totals || none));
      }).join('');
      return pane('spt', slug, ti === 0, inner);
    }).join('');
    if (!any) return section('spots', 'Situational Spots', '<div class="mx-card"><p class="mx-none">No situational spots for this game yet.</p></div>', { nav: 'Spots' });
    var row = pills('spt', t.map(function(slug) { return [slug, pillTeam(ctx, slug)]; }), t[0]) + segPills(ctx, 'sps', ks) +
      pills('sxs', [['sides', 'Sides'], ['totals', 'Totals']], 'sides') + pills('sxv', [['pct', '%'], ['units', 'Units']], 'pct');
    return section('spots', 'Situational Spots', '<div class="mx-card sx">' + E.boardLegend('sides') + body +
      '<p class="mx-legend"><span>Only spots that apply to this game · under 5 games: the record only</span></p></div>', { nav: 'Spots', pills: row });
  }
  register('spots', spotsSec, true);

  // ------------------------------------------------------------ 9. SCORING BY SEGMENT
  function scoreWord(ctx) { return ctx.sport === 'nhl' ? 'Goals' : (ctx.sport === 'mlb' || ctx.sport === 'ncaabase') ? 'Runs' : 'Points'; }
  // {all, away, home: {f, a, n}} a team's average scored / allowed in a segment
  function scoring(ctx, slug, k) {
    var out = { all: { f: 0, a: 0, n: 0 }, away: { f: 0, a: 0, n: 0 }, home: { f: 0, a: 0, n: 0 } };
    teamFinals(ctx, slug).list.forEach(function(x) {
      var sc = segScore(ctx, x.g, k);
      if (!sc) return;
      var home = x.g.home === slug, f = home ? sc[1] : sc[0], a = home ? sc[0] : sc[1];
      [out.all, out[home ? 'home' : 'away']].forEach(function(o) { o.f += f; o.a += a; o.n++; });
    });
    ['all', 'away', 'home'].forEach(function(v) { var o = out[v]; o.fa = o.n ? o.f / o.n : null; o.aa = o.n ? o.a / o.n : null; o.ma = o.n ? (o.f - o.a) / o.n : null; });
    return out;
  }
  function scoreRank(ctx, slug, k, what) {
    ctx._sr = ctx._sr || {};
    var key = k + '|' + what;
    if (!ctx._sr[key]) {
      var rows = Object.keys(ctx.D.teams).map(function(t) { var tf = teamFinals(ctx, t); return tf.last ? null : { t: t, v: scoring(ctx, t, k).all[what] }; })
        .filter(function(r) { return r && r.v != null; });
      rows.sort(function(p, q) { return what === 'aa' ? p.v - q.v : q.v - p.v; });
      var o = {}; rows.forEach(function(r, i) { o[r.t] = i + 1; });
      ctx._sr[key] = o;
    }
    return teamFinals(ctx, slug).last ? null : ctx._sr[key][slug] || null;
  }
  function num1(x) { return x == null ? '-' : (Math.round(x * 10) / 10).toFixed(1); }
  function sgn1(x) { return x == null ? '-' : (x > 0 ? '+' : '') + num1(x); }
  // tonight's total in the segment: the best line, else the closing line
  function segTotal(ctx, x, k) {
    if (!x) return null;
    var og = x.g.state === 'pre' ? oddsGame(ctx, x) : null, t = og ? (ogBlock(og, k, 'best').total || null) : (segOdds(x.g, k) || {}).total;
    return t && typeof t.line === 'number' ? t.line : null;
  }
  // Offense vs. Defense (Chris, Nov 30): AVERAGE offense and defense, never add them:
  //   away projection = (away team's AWAY scoring + home team's HOME allowed) / 2
  //   home projection = (home team's HOME scoring + away team's AWAY allowed) / 2
  // projected total = the two; difference = projected total - tonight's posted
  // total. A neutral site uses each team's whole season. 4 cards (toggle on phones).
  function scoringSec(ctx, a, b, st) {
    var t = pairOrder(st, a, b), word = scoreWord(ctx), neu = neutral(st.game && st.game.g);
    var ks = SPORTS[ctx.sport].segs.filter(function(k) { return scoring(ctx, t[0], k).all.n && scoring(ctx, t[1], k).all.n; });
    if (!ks.length) return '';
    var line = function(label, v, cls, sub) {
      return '<div class="mx-scl"><span class="mx-scn">' + label + (sub ? '<small>' + sub + '</small>' : '') + '</span><b class="' + (cls || '') + '">' + v + '</b></div>';
    };
    var cards = ks.map(function(k, i) {
      var A = scoring(ctx, t[0], k), B = scoring(ctx, t[1], k);
      var As = neu ? A.all : A.away, Bs = neu ? B.all : B.home, ca = esc(code(ctx, t[0])), cb = esc(code(ctx, t[1]));
      var tot = segTotal(ctx, st.game, k);
      var pa = As.fa != null && Bs.aa != null ? (As.fa + Bs.aa) / 2 : null, pb = Bs.fa != null && As.aa != null ? (Bs.fa + As.aa) / 2 : null;
      var proj = pa != null && pb != null ? pa + pb : null, diff = proj != null && tot != null ? proj - tot : null;
      var wa = neu ? '' : ' away', wb = neu ? '' : ' home';
      var od = line(ca + ' projection', num1(pa), '', '(' + num1(As.fa) + ' ' + ca + wa + ' scored + ' + num1(Bs.aa) + ' ' + cb + wb + ' allowed) / 2') +
        line(cb + ' projection', num1(pb), '', '(' + num1(Bs.fa) + ' ' + cb + wb + ' scored + ' + num1(As.aa) + ' ' + ca + wa + ' allowed) / 2') +
        line('Projected total', num1(proj)) + (tot != null ? line('Posted total', esc(tot)) + line('Difference', sgn1(diff), diff > 0 ? 'mx-warm' : diff < 0 ? 'mx-cool' : '') : '');
      var sum = As.fa != null && Bs.fa != null ? As.fa + Bs.fa : null, d2 = sum != null && tot != null ? sum - tot : null;
      var pair = function(label, what, fmt) {
        var ra = scoreRank(ctx, t[0], k, what), rb = scoreRank(ctx, t[1], k, what);
        return '<div class="mx-sbr"><p class="mx-sbl t-label">' + esc(label) + '</p><div class="mx-sb2">' +
          '<div class="mx-sv"><span class="mx-svm">' + fmt(A.all[what]) + (ra ? ' <span class="mx-rank">(' + ordinal(ra) + ')</span>' : '') + '</span>' + (A.away.n && !neu ? '<span class="mx-svs">Away ' + fmt(A.away[what]) + '</span>' : '') + '</div>' +
          '<div class="mx-sv"><span class="mx-svm">' + fmt(B.all[what]) + (rb ? ' <span class="mx-rank">(' + ordinal(rb) + ')</span>' : '') + '</span>' + (B.home.n && !neu ? '<span class="mx-svs">Home ' + fmt(B.home[what]) + '</span>' : '') + '</div></div></div>';
      };
      var off = line(ca + wa + ' + ' + cb + wb + ' scoring', num1(sum)) + (tot != null ? line('Posted total', esc(tot)) + line('Difference', sgn1(d2), d2 > 0 ? 'mx-warm' : d2 < 0 ? 'mx-cool' : '') : '') +
        '<div class="mx-sb2 mx-sbh">' + teamChip(ctx, t[0], 18) + teamChip(ctx, t[1], 18) + '</div>' +
        pair(word + ' scored', 'fa', num1) + pair(word + ' allowed', 'aa', num1) + pair('Margin', 'ma', sgn1);
      return pane('scr', k, i === 0, '<div class="mx-card mx-sbc"><h3 class="mx-h3">' + esc(SEG_NAME[k]) + '</h3>' + pane('scv', 'od', true, od) + pane('scv', 'off', false, off) + '</div>');
    }).join('');
    var pl = pills('scv', [['od', 'Offense vs. Defense'], ['off', 'Offensive Scoring by Segment']], 'od') + '<div class="mx-mob">' + segPills(ctx, 'scr', ks) + '</div>';
    return section('scoring', 'Scoring by Segment', '<div class="mx-segcards mx-n' + ks.length + '">' + cards + '</div>' +
      '<p class="mx-sub">Offense vs. Defense averages each team&rsquo;s scoring with what the other side allows (never adds them): ' +
      (neu ? 'season numbers at a neutral site.' : 'the away team on the road, the home team at home.') + '</p>', { pills: pl, nav: 'Scoring' });
  }
  register('scoring', scoringSec, true);


  // ------------------------------------------------------------ 11. GOALIES (NHL) / STARTING PITCHERS (MLB)
  function starterOf(ctx, g, side) { return ctx.sport === 'mlb' ? g[side === 'away' ? 'asp' : 'hsp'] : g[side === 'away' ? 'ag' : 'hg']; }
  // every goalie with a start this season for the team: {p, games}, most starts first
  function starterRows(ctx, slug) {
    var by = {}, ids = [];
    allGames(ctx.D.games).forEach(function(x) {
      var g = x.g;
      if (g.state !== 'final' || (g.away !== slug && g.home !== slug)) return;
      var p = starterOf(ctx, g, g.home === slug ? 'home' : 'away');
      if (!p || p.id == null) return;
      var id = String(p.id);
      if (!by[id]) { by[id] = { p: p, games: [] }; ids.push(id); }
      by[id].games.push(g);
    });
    return ids.map(function(id) { return by[id]; }).sort(function(p, q) { return q.games.length - p.games.length; });
  }
  function goaliesSec(ctx, a, b, st) {
    if (ctx.sport !== 'nhl') return '';
    var x = st.game, t = pairOrder(st, a, b), ks = SPORTS.nhl.segs;
    var lists = t.map(function(slug) { return starterRows(ctx, slug); });
    if (!lists[0].length && !lists[1].length) return '';
    var body = t.map(function(slug, ti) {
      var rows = lists[ti], cur = x && x.g.state !== 'final' ? starterOf(ctx, x.g, x.g.home === slug ? 'home' : 'away') : null;
      // tonight's expected (or confirmed) goalie first, no tag (Chris, Nov 28)
      if (cur) rows.sort(function(p, q) { return (String(q.p.id) === String(cur.id)) - (String(p.p.id) === String(cur.id)); });
      var inner = ks.map(function(k, ki) {
        var ms = markets('nhl', k);
        if (!rows.length) return pane('gls', k, ki === 0, '<p class="mx-none">No starts yet this season.</p>');
        var head = '<div class="gl-row gl-head"><span class="gl-who t-label">Goalie</span>' + ms.map(function(m) { return '<span class="gl-c t-label">' + esc(mktName('nhl', k, m)) + '</span>'; }).join('') + '</div>';
        var list = rows.map(function(r) {
          return '<div class="gl-row"><div class="gl-who"><span class="gl-nm">' + esc(r.p.name || r.p.last) + '</span><span class="gl-gp">' + r.games.length + (r.games.length === 1 ? ' start' : ' starts') + '</span></div>' +
            ms.map(function(m) {
              var ag = agg(r.games, slug, k, m, 'all'), v = ag.gp ? recordHtml(ag, m, k, ctx) : '-';
              return '<div class="gl-c"><span class="gl-l t-label">' + esc(mktName('nhl', k, m)) + '</span>' + heat(ag.gp >= minEdge(ctx) ? ag.pct : null, '<span class="gl-v">' + v + '</span>') + '</div>';
            }).join('') + '</div>';
        }).join('');
        return pane('gls', k, ki === 0, '<div class="gl-list" style="--gl-n:' + ms.length + '">' + head + list + '</div>');
      }).join('');
      return pane('glt', slug, ti === 0, inner);
    }).join('');
    var tp = pills('glt', t.map(function(slug) { return [slug, pillTeam(ctx, slug)]; }), t[0]);
    return section('starters', 'Goalies', '<div class="mx-card"><div class="mx-pillrow">' + tp + segPills(ctx, 'gls', ks) + '</div>' + body +
      '<p class="mx-sub">This season&rsquo;s starts. Records count only games with a line for the market; units at the closing price.</p></div>');
  }
  // MLB: the two starting pitchers, his hand, no records, no status tag
  function pitchersSec(ctx, a, b, st) {
    if (ctx.sport !== 'mlb' || !st.game) return '';   // college baseball: no starting pitchers feed
    var g = st.game.g;
    var cards = ['away', 'home'].map(function(side) {
      var p = starterOf(ctx, g, side), hand = p && p.throws ? (p.throws === 'L' ? 'LHP' : 'RHP') : '';
      var stt = '';   // no Probable / Confirmed tag: the goalies' logic (Chris, Nov 28)
      return '<div class="mx-card mx-sp"><span class="mx-hand' + (hand ? '' : ' mx-hand-none') + '">' + esc(hand || 'TBD') + '</span><div class="mx-sp-who">' +
        '<span class="mx-sp-team">' + teamLink(ctx, g[side], badge(ctx, g[side], 20) + nameHtml(ctx, g[side])) + '</span><span class="mx-sp-name">' + esc(p ? p.name || p.last : 'TBD') + '</span>' + stt + '</div></div>';
    }).join('');
    return section('starters', 'Starting Pitchers', '<div class="mx-sps">' + cards + '</div>', { nav: 'Pitchers' });
  }
  register('starters', function(ctx, a, b, st) { return ctx.sport === 'mlb' ? pitchersSec(ctx, a, b, st) : ctx.sport === 'ncaabase' ? '' : goaliesSec(ctx, a, b, st); }, true);


  // ------------------------------------------------------------ 12. ABOUT THIS MATCHUP
  // 2-4 sentences from the data; a sentence missing any value is dropped
  var PRO = { nfl: 1, nba: 1, wnba: 1, nhl: 1, mlb: 1 };
  // "an AFC", "an NFC", "an SEC" (said letter by letter), "an Eastern", "a Western"
  function an(w) {
    w = String(w || '');
    var first = w.split(/[\s-]/)[0];
    if (/^[A-Z]{2,5}$/.test(first)) return /^[AEFHILMNORSX]/.test(first) ? 'an' : 'a';
    if (/^\d/.test(first)) { var n = parseInt(first, 10); return /^8/.test(first) || n === 11 || n === 18 ? 'an' : 'a'; }
    return /^[aeiou]/i.test(w) && !/^(one|uni|eu)/i.test(w) ? 'an' : 'a';
  }
  function proName(ctx, slug) { return (PRO[ctx.sport] ? 'the ' : '') + shortName(ctx, slug); }
  function cap(t) { return t.charAt(0).toUpperCase() + t.slice(1); }
  // the conferences' everyday names (College Football's data.json conf.short, and these)
  var CONF_SHORT = { 'Atlantic Coast Conference': 'ACC', 'Southeastern Conference': 'SEC', 'Big Ten Conference': 'Big Ten', 'Big 12 Conference': 'Big 12',
    'Big East Conference': 'Big East', 'American Conference': 'American', 'Atlantic 10 Conference': 'Atlantic 10', 'Coastal Athletic Association': 'CAA',
    'Mid-American Conference': 'MAC', 'Mid-Eastern Athletic Conference': 'MEAC', 'Southwestern Athletic Conference': 'SWAC', 'West Coast Conference': 'WCC',
    'Missouri Valley Conference': 'Missouri Valley', 'Mountain West Conference': 'Mountain West', 'Atlantic Sun Conference': 'ASUN', 'United Athletic Conference': 'UAC',
    'FBS Independents': 'independent' };
  function confShort(ctx, c) {
    if (!c) return '';
    var m = ((ctx.D.conf || {}).short || {})[c] || CONF_SHORT[c];
    return m || String(c).replace(/\s+Conference$/, '');
  }
  // "an AFC South division game", "an AFC vs NFC matchup", "an Eastern Conference game", "an interleague matchup"
  function relation(ctx, a, b) {
    var A = team(ctx, a), B = team(ctx, b), sp = ctx.sport;
    if (!PRO[sp]) {
      var ca = confShort(ctx, A.conference), cb = confShort(ctx, B.conference);
      if (!ca || !cb) return null;
      return ca === cb ? { same: true, text: an(ca) + ' ' + ca + ' conference game', ca: ca, cb: cb } : { same: false, ca: ca, cb: cb };
    }
    var da = A.division, db = B.division;
    function confOf(t) {
      if (sp === 'nfl') return (t.division || '').split(' ')[0];   // AFC / NFC
      if (sp === 'nhl') return t.conference ? t.conference.replace(/^(East|West)$/, '$1ern Conference') : '';
      if (sp === 'mlb') return t.conference || '';
      return t.conference || '';
    }
    var fa = confOf(A), fb = confOf(B);
    if (da && db && da === db) {
      var dv = sp === 'nfl' || sp === 'mlb' ? da + ' division' : da + ' Division';
      return { text: an(dv) + ' ' + dv + (sp === 'mlb' ? ' matchup' : ' game') };
    }
    if (fa && fb && fa === fb) {
      if (sp === 'nfl') return { text: an(fa) + ' ' + fa + ' conference game between the ' + (da || '').split(' ').slice(1).join(' ') + ' and ' + (db || '').split(' ').slice(1).join(' ') };
      if (sp === 'mlb') return { text: an(fa) + ' ' + fa + ' matchup' };
      return { text: an(fa) + ' ' + fa + ' game' };
    }
    if (fa && fb) {
      if (sp === 'nfl') return { text: an(fa) + ' ' + fa + ' vs ' + fb + ' matchup' };
      if (sp === 'mlb') return { text: 'an interleague matchup' };
      var vs = fa.replace(/ Conference$/, '') + ' vs ' + fb.replace(/ Conference$/, '') + ' Conference game';
      return { text: an(vs) + ' ' + vs };
    }
    return null;
  }
  // MLB: Game n of an m-game series (same home team on back-to-back days)
  function seriesOf(st, x) {
    var run = [], list = st.cur;
    var i = list.indexOf(x);
    if (i === -1) return null;
    var lo = i, hi = i;
    while (lo > 0 && list[lo - 1].g.home === x.g.home && addDays(list[lo - 1].d, 1) >= list[lo].d) lo--;
    while (hi < list.length - 1 && list[hi + 1].g.home === x.g.home && addDays(list[hi].d, 1) >= list[hi + 1].d) hi++;
    run = list.slice(lo, hi + 1);
    return run.length > 1 ? { n: i - lo + 1, of: run.length } : null;
  }
  function setupLine(ctx, st) {
    var x = st.game;
    if (!x) return null;
    var g = x.g, past = g.state === 'final', A = proName(ctx, g.away), H = proName(ctx, g.home);
    var at = g.ven ? (neutral(g) ? ' at ' + g.ven + ', a neutral site,' : ' at ' + g.ven) : '';
    var on = ' on ' + mdy(x.d), rel = relation(ctx, g.away, g.home), post = g.post && g.note ? ' in the ' + g.note : '';
    if (!PRO[ctx.sport]) {
      if (rel && rel.same === false && !neutral(g) && !post) {
        return 'This ' + (past ? 'was' : 'is') + ' a non-conference matchup between ' + rel.ca + ' school ' + shortName(ctx, g.away) + ' and ' + rel.cb + ' school ' + shortName(ctx, g.home) + at + on + '.';
      }
      var v = neutral(g) ? (past ? ' met' : ' meet') : (past ? ' visited ' : ' visits ');
      var who = neutral(g) ? shortName(ctx, g.away) + ' and ' + shortName(ctx, g.home) + v : shortName(ctx, g.away) + v + shortName(ctx, g.home);
      return who + at + on + (post || (rel && rel.same ? ' in ' + rel.text : '')) + '.';
    }
    var ser = ctx.sport === 'mlb' ? seriesOf(st, x) : null;
    if (ser) return 'Game ' + ser.n + ' of a ' + ser.of + '-game series' + at + on + (rel ? ', ' + rel.text : '') + ': ' + shortName(ctx, g.away) + ' at ' + shortName(ctx, g.home) + '.';
    var verb = neutral(g) ? (past ? ' and ' + H + ' met' : ' and ' + H + ' meet') : (past ? ' visited ' + H : ' visit ' + H);
    return cap(A) + verb + at + on + (post || (rel ? ' in ' + rel.text : '')) + '.';
  }
  function historyLines(ctx, st) {
    var out = [], shown = st.game;
    var before = st.prev.concat(st.cur.filter(function(x) { return x.g.state === 'final' && x !== shown; }));
    var last = before[before.length - 1];
    if (last && last.g.as != null && last.g.hs != null && last.g.as !== last.g.hs) {
      var w = last.g.as > last.g.hs ? 'away' : 'home', hi = Math.max(last.g.as, last.g.hs), lo = Math.min(last.g.as, last.g.hs);
      out.push('They last met on ' + mdy(last.d) + ', ' + an(String(hi)) + ' ' + hi + '-' + lo + ' ' + shortName(ctx, last.g[w]) + ' win.');
    } else if (!last && (!shown || shown.g.state !== 'final')) out.push('This is the first meeting in our tracked history.');
    var after = st.cur.filter(function(x) { return x.g.state === 'pre' && (!shown || x.d > shown.d || (x.d === shown.d && x !== shown)); })[0];
    if (after) out.push('They meet again on ' + mdy(after.d) + '.');
    else if (shown && (shown.g.state === 'pre' || shown.g.state === 'in')) out.push('This is their final scheduled meeting this season.');
    return out;
  }
  // the page's data line: its top streak, else its first Matchup Trend, else the Side by Side leader
  var SEGW = { '1q': '1st quarter', '1h': '1st half', '1p': '1st period', '1i': '1st inning', f5: 'first five', game: 'game' };
  function streakSentence(ctx, s) {
    var w = SEGW[s.k] || s.k, c = code(ctx, s.t), n = ' ' + s.n + ' straight';
    if (s.m === 'su') return c + ' has ' + (s.kd === 'W' ? 'won' : 'lost') + ' the ' + w + n + '.';
    if (s.m === 'ats') return c + ' has ' + (s.kd === 'W' ? 'covered' : 'failed to cover') + ' the ' + w + ' spread' + n + '.';
    if (s.m === 'tot') return c + ' has gone ' + (s.kd === 'O' ? 'Over' : 'Under') + ' in the ' + w + n + '.';
    if (s.m === 'btts') return c + '’s ' + w + 's have gone BTTS ' + (s.kd === 'Y' ? 'Yes' : 'No') + n + '.';
    if (s.m === 'rfi') return c + '’s games have gone ' + (s.kd === 'Y' ? 'YRFI' : 'NRFI') + n + '.';
    if (s.m === 'tie') return c + '’s ' + w + 's have ' + (s.kd === 'Y' ? 'ended tied' : 'not ended tied') + n + '.';
    return null;
  }
  function dataLine(ctx, a, b, st) {
    var S = ctx.streaks, t = pairOrder(st, a, b), segs = SPORTS[ctx.sport].segs.filter(function(k) { return k !== '2h'; });
    if (S && S.running) {
      var top = S.running.filter(function(s) { return (s.t === t[0] || s.t === t[1]) && s.v === 'all' && segs.indexOf(s.k) !== -1 && s.n >= (S.min_run || 3); })
        .sort(function(x, y) { return y.n - x.n; })[0];
      if (top) return streakSentence(ctx, top);
    }
    if (st.game && ctx.trends) {
      var mt = matchupTrends(ctx, st.game)[0];
      if (mt) return mt.label.label.replace(/^[^A-Za-z]+/, '') + ' in the ' + (SEGW[mt.k] || mt.k) + ': ' + labelText(ctx, mt.label, mt.k, mt.m === 'btts').replace(/\s*\(.*\)\.?$/, '') + '.';
    }
    // the Side by Side leader: the best record in the first segment's first market (minEdge+ games)
    var k = segs[0], m = markets(ctx.sport, k)[0], best = null;
    t.forEach(function(slug) {
      var tf = teamFinals(ctx, slug);
      if (tf.last) return;
      var x = agg(tf.list.map(function(y) { return y.g; }), slug, k, m, 'all');
      if (x.w + x.l >= minEdge(ctx) && (!best || x.pct > best.x.pct)) best = { slug: slug, x: x };
    });
    if (!best) return null;
    var verb = { ats: 'covered the ', ml: 'won the ', total: 'gone Over in the ', btts: 'gone BTTS Yes in the ', rfi: 'gone NRFI in the ' }[m];
    return verb ? code(ctx, best.slug) + ' has ' + verb + (SEGW[k] || k) + ' in ' + best.x.w + ' of ' + (best.x.w + best.x.l) + '.' : null;
  }
  function aboutSec(ctx, a, b, st, full) {
    var lines = [setupLine(ctx, st)].concat(historyLines(ctx, st));
    if (full) lines.push(dataLine(ctx, a, b, st));
    lines = lines.filter(function(l) { return l && !/undefined|null|NaN/.test(l); }).slice(0, 4);
    if (!lines.length) return '';
    return section('about', 'About this matchup', '<div class="mx-card mx-about"><p>' + esc(lines.join(' ')) + '</p></div>', { nav: 'About' });
  }
  register('about', aboutSec, false);

  // SportsEvent data for the next meeting (none when the series is done)
  function eventLd(ctx, st) {
    var x = st.state === 'upcoming' || st.state === 'live' ? st.game : st.next;
    if (!x || !x.g.start) return '';
    var g = x.g, ev = { '@context': 'https://schema.org', '@type': 'SportsEvent', name: team(ctx, g.away).name + ' at ' + team(ctx, g.home).name,
      startDate: g.start, sport: { nfl: 'American football', ncaaf: 'American football', nba: 'Basketball', wnba: 'Basketball', ncaab: 'Basketball', nhl: 'Ice hockey', mlb: 'Baseball', ncaabase: 'Baseball' }[ctx.sport],
      eventStatus: 'https://schema.org/EventScheduled', eventAttendanceMode: 'https://schema.org/OfflineEventAttendanceMode',
      awayTeam: { '@type': 'SportsTeam', name: team(ctx, g.away).name }, homeTeam: { '@type': 'SportsTeam', name: team(ctx, g.home).name } };
    if (g.ven) ev.location = { '@type': 'Place', name: g.ven.split(',')[0], address: g.ven.split(',').slice(1).join(',').trim() || g.ven };
    // the fields Search Console asks for (Chris, Dec 10: its Events report): the teams as performers, an
    // estimated end, the sport's share image, the league as organizer, a description
    var LEAGUE = { nfl: ['National Football League', 'https://www.nfl.com', 3.25], ncaaf: ['NCAA', 'https://www.ncaa.com', 3.5],
      nba: ['National Basketball Association', 'https://www.nba.com', 2.5], wnba: ["Women's National Basketball Association", 'https://www.wnba.com', 2],
      ncaab: ['NCAA', 'https://www.ncaa.com', 2], nhl: ['National Hockey League', 'https://www.nhl.com', 2.5],
      mlb: ['Major League Baseball', 'https://www.mlb.com', 3], ncaabase: ['NCAA', 'https://www.ncaa.com', 3] }[ctx.sport] || ['', '', 3];
    ev.performer = [ev.awayTeam, ev.homeTeam];
    var t0 = Date.parse(g.start);
    if (!isNaN(t0)) ev.endDate = new Date(t0 + LEAGUE[2] * 3600000).toISOString().replace(/\.000Z$/, 'Z');
    ev.image = ['https://runtoyourbets.com/assets/share/' + (ctx.sport === 'nhl' || ctx.sport === 'nba' ? ctx.sport : 'home') + '.jpg'];
    if (LEAGUE[0]) ev.organizer = { '@type': 'Organization', name: LEAGUE[0], url: LEAGUE[1] };
    ev.description = ev.name + ': odds, betting trends and records for every market, from Run To Your Bets.';
    return '<script type="application/ld+json">' + JSON.stringify(ev).replace(/</g, '\\u003c') + '</script>';
  }

  // the Preview link (every sport): the game's day's Preview, else the sport's
  function previewLink(ctx, st) {
    var label = { ncaab: 'College Basketball', ncaaf: 'College Football' }[ctx.sport] || ctx.label;
    var day = st.game && st.game.d, has = day && (ctx.previewDays || []).indexOf(day) !== -1;
    return '<p class="mx-preview"><a class="fr-more" href="' + ctx.root + ctx.slug + '/preview/' + (has ? day + '/' : '') + '">Read the ' + esc(label) + ' Preview &rarr;</a></p>';
  }

  // the page body: {html, state, full, game: {d, id} | null}
  function page(ctx, a, b) {
    var st = gameState(ctx, a, b), full = inWindow(ctx, st);
    var parts = SECTIONS.map(function(s) { return !s.full || full ? s.fn(ctx, a, b, st, full) : ''; }).filter(Boolean);
    var nav = parts.map(function(h) { var m = /id="mx-([a-z0-9-]+)" data-mx-sec="([^"]*)"/.exec(h); return m ? [m[1], m[2]] : null; }).filter(Boolean)
      .filter(function(x) { return x[0] !== 'game'; });
    // phones: a sticky "Jump to" menu of the sections on the page (no sideways scrolling)
    var jump = nav.length > 2 ? '<div class="mx-jump"><label class="t-label" for="mxJump">Jump to</label><select id="mxJump" class="conf-select" data-mx-jump>' +
      '<option value="">Sections</option>' + nav.map(function(x) { return '<option value="mx-' + x[0] + '">' + esc(x[1]) + '</option>'; }).join('') + '</select></div>' : '';
    return {
      html: '<div class="mx-page" data-state="' + st.state + '">' + jump + parts.join('') + previewLink(ctx, st) + '</div>' + eventLd(ctx, st),
      state: st.state, full: full, game: st.game ? { d: st.game.d, id: String(st.game.g.id || ''), state: st.game.g.state, away: st.game.g.away, home: st.game.g.home,
        as: st.game.g.as, hs: st.game.g.hs } : null,
      next: st.next ? { d: st.next.d } : null, meetings: st.prev.length + st.cur.filter(function(x) { return x.g.state === 'final'; }).length
    };
  }

  var API = {
    SPORTS: SPORTS, SEG_NAME: SEG_NAME, SEG_TAG: SEG_TAG, markets: markets, mktName: mktName, mktShort: mktShort, lineWord: lineWord,
    esc: esc, mdy: mdy, timeET: timeET, dayChip: dayChip, etDate: etDate, addDays: addDays,
    team: team, code: code, shortName: shortName, nameHtml: nameHtml, teamUrl: teamUrl, badge: badge, teamLink: teamLink,
    allGames: allGames, meetings: meetings, gameState: gameState, segDone: segDone, segRes: segRes, segOdds: segOdds, inWindow: inWindow,
    section: section, pills: pills, pane: pane, segPills: segPills, tag: tag, status: status, heat: heat, mirror: mirror,
    register: register, page: page, hasTT: hasTT, withTT: withTT, ttVal: ttVal, teamSeqs: teamSeqs, leanOf: leanOf, matchupTrends: matchupTrends, leagueTrends: leagueTrends, liveText: liveText, SHOW_LIVE: SHOW_LIVE, segScore: segScore, pairUrl: pairUrl, teamSlug: teamSlug, WINDOW_BACK_DAYS: WINDOW_BACK, WINDOW_AHEAD_DAYS: WINDOW_AHEAD
  };
  // the team pages' renderer (scripts/team_render.js) builds on these: one set of components, no copies
  API.internals = { labelText: labelText, matchupTrends: matchupTrends, ttOf: ttOf, ttHelpers: ttHelpers, lineAbbr: lineAbbr, minEdge: minEdge, bet: bet, agg: agg, teamFinals: teamFinals, recordHtml: recordHtml, unitsHtml: unitsHtml, teamChip: teamChip, pillTeam: pillTeam,
    heatCls: heatCls, stkWhat: stkWhat, oddsGame: oddsGame, ogBlock: ogBlock, ogLined: ogLined, sideVal: sideVal, lineTxt: lineTxt, oddsCell: oddsCell, bestBook: bestBook,
    bookLogo: bookLogo, resultCell: resultCell, marketCell: marketCell, logMarkets: logMarkets, colName: colName, starterRows: starterRows,
    starterOf: starterOf, pctTxt: pctTxt, ordinal: ordinal, leagueRank: leagueRank, scoring: scoring, num1: num1, sgn1: sgn1, signed: signed,
    priceTxt: priceTxt, SIDES: SIDES, neutral: neutral, segPeriods: segPeriods, flipRes: flipRes, mdy: mdy, nextGame: nextGame, COLLEGE: COLLEGE,
    SEGW: SEGW, scoreWord: scoreWord, pct0: pct0, logCell: logCell, logTable: logTable, oddsPane: oddsPane };
  module.exports = API;
})(this);
