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
  function segScore(ctx, g, k) {
    var r = segRes(g, k);
    if (r && r.sc) return r.sc;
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
  function gameCard(ctx, a, b, st) {
    var x = st.game, g = x && x.g, away = g ? g.away : a, home = g ? g.home : b, neu = neutral(g);
    var done = g && g.state === 'final', live = g && g.state === 'in';
    var sc = g && (done || live) && g.as != null && g.hs != null ? [g.as, g.hs] : null;
    var win = done && sc && sc[0] !== sc[1] ? (sc[0] > sc[1] ? 'away' : 'home') : null;
    function side(slug, which, i) {
      var cls = 'mx-gc-team mx-gc-' + which + (win && win !== which ? ' mx-gc-lose' : '');
      var nm = '<span class="mx-gc-name">' + teamLink(ctx, slug, nameHtml(ctx, slug)) + '</span>';
      var lbl = '<span class="t-label mx-gc-ha">' + (neu ? 'Neutral' : which === 'away' ? 'Away' : 'Home') + '</span>';
      var score = sc ? '<span class="mx-gc-score">' + esc(sc[i]) + '</span>' : '';
      return '<div class="' + cls + '">' + badge(ctx, slug, 48) + '<div class="mx-gc-who">' + nm + lbl + '</div>' + score + '</div>';
    }
    var c = !g ? chip('No meeting scheduled') : live ? chip(liveText(g), 'mx-chip-live') : done ? chip('FINAL · ' + mdy(x.d) + (g.ot ? ' · ' + g.ot : '')) : chip(dayChip(g.start, x.d));
    var where = g ? [g.ven ? (neu ? 'at ' : '') + g.ven : '', (g.tv || []).join(', ')].filter(Boolean).join(' · ') : '';
    var mid = '<div class="mx-gc-mid">' + c + '<span class="mx-gc-at">' + (neu ? 'vs' : '@') + '</span>' + (where ? '<span class="mx-sub">' + esc(where) + '</span>' : '') + '</div>';
    var card = '<div class="mx-card mx-gc">' + side(away, 'away', 0) + mid + side(home, 'home', 1) + '</div>';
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
          return u ? '<a href="' + u + '">' + esc(code(ctx, t)) + ' next: ' + esc(n.g.away === t ? '@ ' : 'vs ') + esc(code(ctx, n.g.away === t ? n.g.home : n.g.away)) + ' &rarr;</a>' : '';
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
  function ogBlock(og, k, what) { return k === 'game' ? (((og.full || {})[what] || {}).game || {}) : ((og[what] || {})[k] || {}); }
  function ogLined(og, k) {
    var bk = ogBlock(og, k, 'books');
    return Object.keys(bk).some(function(m) { return bk[m] && Object.keys(bk[m]).length; });
  }
  // a side's price and line in a market value ({away: {line, price}} | {away: -110} | {line, over})
  function sideVal(v, m, sd) {
    if (!v) return null;
    if (m === 'ats') { var a = v[sd]; return a && a.price != null ? { line: a.line, price: a.price } : null; }
    if (m === 'total') return v[sd] != null ? { line: v.line, price: v[sd] } : null;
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
  // ODDS: the best price and its book in each cell; a tap opens every book
  function oddsPane(ctx, og, x, k) {
    var g = x.g, ms = markets(ctx.sport, k).filter(function(m) { return m !== 'ml3'; }), best = ogBlock(og, k, 'best'), uid = 'mxb-' + k + '-';
    function cell(m, sd, row) {
      var b = sideVal(best[m], m, sd);
      if (!b) return '<td class="mc-cell">' + oddsCell('', null) + '</td>';
      var bk = bestBook(og, k, m, sd, b);
      return '<td class="mc-cell"><button type="button" class="mx-cellbtn" data-mx-open="' + uid + m + '" aria-expanded="false">' + oddsCell(lineTxt(m, sd, b), b.price) +
        (bk ? '<span class="mx-cb">' + bookLogo(ctx, bk, 14) + '</span>' : '') + '</button></td>';
    }
    var rows = ['away', 'home'].map(function(side, i) {
      return '<tr><th scope="row" class="mc-team">' + teamCellHtml(ctx, g[side]) + '</th>' + ms.map(function(m) { return cell(m, SIDES[m][i], i); }).join('') + '</tr>';
    }).join('');
    var head = '<thead><tr><th scope="col" class="mc-st">' + esc(dayChip(g.start, x.d)) + '</th>' + ms.map(function(m) { return '<th scope="col"><span class="mk-h">' + esc(mktShort(ctx.sport, k, m)) + '</span></th>'; }).join('') + '</tr></thead>';
    var three = '';
    if (markets(ctx.sport, k).indexOf('ml3') !== -1 && best.ml3) {
      three = '<div class="mx-3way"><span class="t-label">Tie · 3-Way</span>' + SIDES.ml3.map(function(sd) {
        var v = sideVal(best.ml3, 'ml3', sd), bk = v && bestBook(og, k, 'ml3', sd, v);
        return '<button type="button" class="mx-cellbtn mx-3c" data-mx-open="' + uid + 'ml3" aria-expanded="false"><span class="t-label">' + esc(sideLabel(ctx, g, 'ml3', sd)) + '</span>' +
          oddsCell('', v ? v.price : null) + (bk ? '<span class="mx-cb">' + bookLogo(ctx, bk, 14) + '</span>' : '') + '</button>';
      }).join('') + '</div>';
    }
    var books = markets(ctx.sport, k).map(function(m) { return allBooks(ctx, og, g, k, m, uid + m); }).join('');
    return '<table class="mc-grid mx-ogrid" style="--mc-n:' + ms.length + '">' + head + '<tbody>' + rows + '</tbody></table>' + three + books +
      '<p class="mx-sub">Best price across the books we track. Tap a price for every book, the opening line first.</p>';
  }
  function teamCellHtml(ctx, slug) { return '<span class="mx-tc">' + badge(ctx, slug, 22) + '<span class="mx-tcode">' + esc(code(ctx, slug)) + '</span></span>'; }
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
    var none = line == null && price == null, ou = m === 'total' || m === 'btts' || m === 'rfi';
    var hl = none || !res ? '' : ou ? (res === 'W' ? (row === 0 ? ' mc-warm' : ' mc-cool') : res === 'P' ? ' mc-p' : '') : res === 'W' ? ' mc-w' : res === 'L' ? ' mc-l' : ' mc-p';
    return '<td class="mc-cell' + hl + '">' + oddsCell(line, price) + '</td>';
  }
  function resultPane(ctx, x, k) {
    var g = x.g, ms = markets(ctx.sport, k).filter(function(m) { return m !== 'ml3'; }), sc = segScore(ctx, g, k);
    var st = segDone(g, k) ? 'FINAL' : g.state === 'in' ? liveText(g) : '';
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
    register: register, page: page, liveText: liveText, segScore: segScore, pairUrl: pairUrl, teamSlug: teamSlug, WINDOW_BACK_DAYS: WINDOW_BACK, WINDOW_AHEAD_DAYS: WINDOW_AHEAD
  };
  module.exports = API;
})(this);
