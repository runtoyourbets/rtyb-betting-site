/*
 * Matchups, Stats, Trends and team pages for every sport except NHL (NHL's
 * pages run their own code in template.html). Reads {slug}/data.json,
 * written by scripts/sport_build.py, and renders into #sportApp:
 *   <div id="sportApp" data-section="games|stats|trends|odds|team" data-team="slug">
 *
 * Wording rules: the straight-up market is "SU" (never "ML"); records are
 * ATS W-L-P, SU W-L-T, O-U-P. Anything that needs odds counts only games
 * with odds and says "based on N games with odds".
 */
(function() {
  'use strict';
  var app = document.getElementById('sportApp');
  if (!app) return;
  var ROOT = (document.currentScript && document.currentScript.src || '').replace(/assets\/sport\.js.*$/, '');
  var SPORT_SLUG = document.body.getAttribute('data-sport-slug');
  // the build's code version (scripts/build_site.py js_version) on every data
  // fetch, so new code never reads a data file cached from before the deploy
  var VER = ((document.currentScript && document.currentScript.src || '').match(/[?&]v=(\w+)/) || [])[1] || '';
  function dataUrl(path) { return ROOT + path + (VER ? (path.indexOf('?') === -1 ? '?' : '&') + 'v=' + VER : ''); }
  var SECTION = app.getAttribute('data-section');
  var TEAM = app.getAttribute('data-team');
  var D = null;
  // The selected segment pill (1st Quarter / 1st Half / ...). Every page
  // load starts on the sport's first segment -- its order in
  // scripts/sports.py, 1st Quarter first -- and nothing is remembered
  // between visits, so a new sport gets the right default automatically.
  // A ?seg= in the URL (a game card's trend link) picks it for this load.
  var SEG_CUR = new URLSearchParams(location.search).get('seg') || (function() {   // a segment Odds page opens on its segment (scripts/seg_pages.py)
    var a = document.getElementById('sportApp'); return a && a.getAttribute('data-seg-page');
  })();

  // ---------------------------------------------------------------- utils
  // the definition line: the threshold ("70% or more", "60%+") in the text color (Chris, Dec 1)
  function defHi(html) { return html.replace(/(\d+%(?:\+| or more| or fewer| or less)?)/g, '<span class="def-hi">$1</span>'); }
  function esc(s) {
    return String(s == null ? '' : s).replace(/[&<>"']/g, function(c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  }
  // a start time's ET date (YYYY-MM-DD)
  function etDay(iso) {
    if (!iso) return '';
    var p = new Intl.DateTimeFormat('en-CA', { timeZone: 'America/New_York', year: 'numeric', month: '2-digit', day: '2-digit' }).formatToParts(new Date(iso));
    var o = {}; p.forEach(function(x) { o[x.type] = x.value; });
    return o.year + '-' + o.month + '-' + o.day;
  }
  // the spread sports' 2nd Half pill: previous days only (results and the
  // halftime line; nothing live; Chris, Nov 29)
  function h2Past(g, has) { return g.state === 'final' && !!has && etDay(g.start) < todayET(); }
  function todayET() {
    var p = new Intl.DateTimeFormat('en-CA', { timeZone: 'America/New_York', year: 'numeric', month: '2-digit', day: '2-digit' }).formatToParts(new Date());
    var o = {}; p.forEach(function(x) { o[x.type] = x.value; });
    return o.year + '-' + o.month + '-' + o.day;
  }
  function dateLabel(d) {
    var t = todayET();
    if (d === t) return 'Today';
    var dt = new Date(d + 'T12:00:00Z');
    var y = new Date(dt.getTime() - 864e5).toISOString().slice(0, 10);
    var n = new Date(new Date(t + 'T12:00:00Z').getTime() - 864e5).toISOString().slice(0, 10);
    if (d === n) return 'Yesterday';
    return dt.toLocaleDateString('en-US', { weekday: 'short', month: 'short', day: 'numeric', timeZone: 'UTC' });
  }
  function timeET(iso) {
    if (!iso) return '';
    var t = new Date(iso).toLocaleTimeString('en-US', { hour: 'numeric', minute: '2-digit', timeZone: 'America/New_York' }) + ' ET';
    // Week view lists several days, so say which one.
    if (D && D.schedule === 'week') {
      t = new Date(iso).toLocaleDateString('en-US', { weekday: 'short', month: 'short', day: 'numeric', timeZone: 'America/New_York' }) + ' · ' + t;
    }
    return t;
  }
  function signed(n) { return n == null ? '' : (n > 0 ? '+' : '') + n; }

  // ------------------------------------------------------------ the member's picks (Chris, Dec 12)
  // Set up your Run To Your Bets (scripts/prefs_client.js): a signed-in member's sports, teams and
  // books, cached as localStorage rtyb-prefs. Their teams get a star and go first on Matchups and
  // Odds; their books go first on Odds (the rest after), and the best price is the best at their books.
  var PF = (function() {
    try {
      var s = JSON.parse(localStorage.getItem('sb-hctywjnsetqknxnysfpk-auth-token') || 'null');
      if (!s || !s.user) return null;
      return JSON.parse(localStorage.getItem('rtyb-prefs') || 'null');
    } catch (e) { return null; }
  })();
  var PB = PF && PF.books && PF.books.length ? PF.books : null;
  function favTeam(slug) { return !!(PF && PF.teams && D && (PF.teams[D.sport] || []).indexOf(slug) !== -1); }
  function favGame(g) { return favTeam(g.away) || favTeam(g.home); }
  // their teams' games first, the rest in the page's order
  function favFirst(games) {
    if (!PF || !PF.teams || !games.some(favGame)) return games;
    return games.filter(favGame).concat(games.filter(function(g) { return !favGame(g); }));
  }
  function favStar(slug) { return favTeam(slug) ? '<span class="pf-star" title="Your team" aria-label="Your team">&#9733;</span>' : ''; }
  // ------------------------------------------------------------ My books
  // The Books picker (Odds pages, the matchup page's odds table): the books
  // the admin shows ({slug}/odds.json `picker`: the Books tab's groups and
  // order). Sportsbooks are on by default, Offshore and Exchanges off. Saved
  // in this browser as rtyb-mybooks {on, known}: a book not in `known` (new
  // since the visitor saved) takes its group's default. Storage blocked: the
  // picks last until the page closes. Until the visitor picks, every page
  // shows the build's best price (the same books as the defaults).
  var MB_KEY = 'rtyb-mybooks';
  var MB_GROUPS = [['Sportsbook', 'Sportsbooks'], ['Offshore', 'Offshore'], ['Exchange', 'Exchanges & prediction markets']];
  function mbLoad() {
    try { var x = JSON.parse(localStorage.getItem(MB_KEY) || 'null'); return x && x.on && x.known ? x : null; } catch (e) { return null; }
  }
  var MB = mbLoad();
  function mbSave(on, known) {
    MB = { on: on, known: known };
    try { localStorage.setItem(MB_KEY, JSON.stringify(MB)); } catch (e) {}
  }
  // is book b picked (dflt: its group's default)
  function mbOn(b, dflt) { return MB && MB.known.indexOf(b) !== -1 ? MB.on.indexOf(b) !== -1 : !!dflt; }
  // a book's default from the picker list ({id, g}) or, without it, the
  // odds.json source (exchanges and offshore books off)
  function mbDefault(b, picker, sources) {
    var p = (picker || []).filter(function(x) { return x.id === b; })[0];
    if (p) return p.g === 'Sportsbook';
    var s = (sources || {})[b] || {};
    return !s.x && !s.off;
  }
  function mbPicked(b, picker, sources) { return PB ? PB.indexOf(b) !== -1 : mbOn(b, mbDefault(b, picker, sources)); }
  // the Odds table's columns: the source order, picked books only; a member's books first, in their
  // order, then the rest of the default books (Chris, Dec 12: every book still shows)
  function mbColumns(order, ids, picker, sources) {
    if (PB) return PB.filter(function(b) { return ids[b] && order.indexOf(b) !== -1; })
      .concat(order.filter(function(b) { return ids[b] && PB.indexOf(b) === -1 && mbDefault(b, picker, sources); }));
    var cols = order.filter(function(b) { return ids[b] && mbPicked(b, picker, sources); });
    // a guest's books in their order (the gear's Your order), books they never set after them
    if (MB) cols.sort(function(a, c) { var x = MB.on.indexOf(a), y = MB.on.indexOf(c); return (x === -1 ? 999 : x) - (y === -1 ? 999 : y); });
    return cols;
  }
  function mbImplied(p) { return p > 0 ? 100 / (p + 100) : -p / (-p + 100); }
  // fetch_odds_unabated.drop_outliers: a book this far (implied probability)
  // from the other books' median on any side is dropped (3+ books)
  function mbDropOutliers(rows, sides) {
    var ids = Object.keys(rows);
    if (ids.length < 3) return rows;
    function pr(v, s) { var x = v[s]; return x && typeof x === 'object' ? x.price : x; }
    var keep = {};
    ids.forEach(function(b) {
      var off = sides.some(function(s) {
        var o = ids.filter(function(x) { return x !== b; }).map(function(x) { return mbImplied(pr(rows[x], s)); }).sort(function(a, c) { return a - c; });
        var mid = o.length >> 1, med = o.length % 2 ? o[mid] : (o[mid - 1] + o[mid]) / 2;
        return Math.abs(mbImplied(pr(rows[b], s)) - med) > 0.08;
      });
      if (!off) keep[b] = rows[b];
    });
    return keep;
  }
  // fetch_odds_unabated.best_of over the visitor's books: the picked
  // sportsbooks with "counts for best price" on (no exchanges; the 3-way
  // falls back to any picked book, like the build). Spreads and totals at
  // the line most of them post.
  function mbBest(m, books, picker, sources) {
    var use = {}, all = {};
    Object.keys(books || {}).forEach(function(b) {
      var s = (sources || {})[b] || {}, r = books[b];
      if (!r || typeof r !== 'object' || b === 'consensus' || !mbPicked(b, picker, sources)) return;
      all[b] = r;
      if (!s.nb && !s.x) use[b] = r;
    });
    if (!Object.keys(use).length && m === 'ml3') use = all;
    var ids = Object.keys(use), out = null;
    if (!ids.length) return null;
    if (m === 'tt') {   // team totals: each team's total, by the total's rule
      out = {};
      ['away', 'home'].forEach(function(sd) {
        var by = {};
        Object.keys(books).forEach(function(b) { if (books[b] && books[b][sd]) by[b] = books[b][sd]; });
        var r = mbBest('total', by, picker, sources);
        if (r) out[sd] = r;
      });
      return Object.keys(out).length ? out : null;
    }
    if (m !== 'ats' && m !== 'total') {
      var sides = Object.keys(use[ids[0]]).filter(function(k) { return k !== 'line'; });
      use = mbDropOutliers(use, sides);
      if (!Object.keys(use).length) return null;
      out = {};
      sides.forEach(function(sd) {
        Object.keys(use).forEach(function(b) {
          var x = use[b][sd], p = x && typeof x === 'object' ? x.price : x;
          if (typeof p === 'number' && (out[sd] == null || p > out[sd])) out[sd] = p;
        });
      });
      return out;
    }
    var key = m === 'ats' ? function(v) { return v.away.line; } : function(v) { return v.line; };
    var sides2 = m === 'ats' ? ['away', 'home'] : ['over', 'under'], counts = {};
    ids.forEach(function(b) { var x = key(use[b]); counts[x] = (counts[x] || 0) + 1; });
    function evenness(x) {
      var at = ids.filter(function(b) { return key(use[b]) === x; });
      return at.reduce(function(t, b) { return t + Math.abs(mbImplied(use[b][sides2[0]].price) - mbImplied(use[b][sides2[1]].price)); }, 0) / at.length;
    }
    var posted = ids.map(function(b) { return key(use[b]); }).sort(function(a, c) { return a - c; }), median = posted[posted.length >> 1];
    // most books; ties: nearest the median, then priced nearest even, then the lower line
    var line = Object.keys(counts).map(Number).sort(function(a, c) {
      return counts[c] - counts[a] || Math.abs(a - median) - Math.abs(c - median) || evenness(a) - evenness(c) || a - c;
    })[0];
    var at = {};
    ids.forEach(function(b) { if (key(use[b]) === line) at[b] = use[b]; });
    at = mbDropOutliers(at, sides2);
    var keep = Object.keys(at).map(function(b) { return at[b]; });
    if (!keep.length) return null;
    function top(sd) { return Math.max.apply(null, keep.map(function(v) { return v[sd].price; })); }
    if (m === 'ats') return { away: { line: line, price: top('away') }, home: { line: line ? -line : 0, price: top('home') } };
    return { line: line, over: top('over'), under: top('under') };
  }
  // one game's best price for a segment and market (an odds file's game):
  // the build's until the visitor picks books (BTTS: the admin's one price)
  function pickedBest(g, k, m, picker, sources) {
    var b = (((g || {}).best || {})[k] || {})[m];
    if ((!MB && !PB) || m === 'btts' || !g) return b || null;
    return mbBest(m, ((g.books || {})[k] || {})[m], picker, sources);
  }
  function fmtUnits(u) { var r = Math.round(u * 100) / 100; return (r > 0 ? '+' : '') + r.toFixed(2) + 'u'; }
  function unitsPill(u, priced) {
    if (!priced) return '<span class="u-pill u-none">-</span>';
    var r = Math.round(u * 100) / 100;
    var cls = r >= 3 ? 'u-pos2' : r > 0.5 ? 'u-pos1' : r < -3 ? 'u-neg2' : r < -0.5 ? 'u-neg1' : 'u-mid';
    return '<span class="u-pill ' + cls + '">' + fmtUnits(r) + '</span>';
  }
  // green above +0.5u, red below -0.5u, yellow between (CLAUDE.md color rule)
  function unitCls(u) { var r = Math.round(u * 100) / 100; return r > 0.5 ? 'pos' : r < -0.5 ? 'neg' : 'mid'; }
  function pct(w, l) { return (w + l) ? Math.round(1000 * w / (w + l)) / 10 : null; }
  function pctTxt(w, l) { var p = pct(w, l); return p == null ? '-' : p.toFixed(1) + '%'; }
  // Win % leaves ties and pushes out (Favorites 2-0-4 is 100%); Tie % is out
  // of every game played. Same rule as winPct in template.html (NHL).
  function winPct(w, l, t) { var n = w + l; return n ? w / n : null; }
  function tiePct(w, l, t) { var n = w + l + (t || 0); return n ? (t || 0) / n : null; }
  function pct1(x) { return x == null ? null : Math.round(1000 * x) / 10; }
  function suPctTxt(r) { var p = pct1(winPct(r[0], r[1], r[2])); return p == null ? '-' : p.toFixed(1) + '%'; }
  function suTieTxt(r) { var p = pct1(tiePct(r[0], r[1], r[2])); return p == null ? '' : ' <small class="tie-pct">Tie ' + p.toFixed(1) + '%</small>'; }
  function rec(r) { return r ? r[0] + '-' + r[1] + '-' + r[2] : '0-0-0'; }
  // Teams outside the league (non-Division I opponents) have a name and
  // maybe a logo; college ones go by the school name (the nickname dropped)
  function team(slug) {
    if (D.teams[slug]) return D.teams[slug];
    if ((D.formerTeams || {})[slug]) return D.formerTeams[slug];   // a moved franchise's old team (last season's games)
    var full = (D.otherTeams || {})[slug] || slug, college = D.sport === 'ncaab' || D.sport === 'ncaaf' || D.sport === 'ncaabase';
    // one code for the badge and the text next to it (sport_build: otherCodes)
    return { name: full, short: college ? full.replace(/\s+\S+$/, '') || full : full, code: (D.otherCodes || {})[slug] || '', color: null, logo: (D.otherLogos || {})[slug] || null };
  }
  function teamUrl(slug) { return D.teams[slug] ? ROOT + SPORT_SLUG + '/teams/' + (D.sport === 'nhl' ? slug.toLowerCase() : slug) + '/' : null; }
  // The team's logo (assets/logos/{sport}/, light + dark versions switched
  // by CSS with the theme), or a team-color circle when there isn't one.
  function badge(slug, size) {
    var t = team(slug);
    size = size || 26;
    if (t.svg) {   // NHL's logos: assets/logos/{CODE}_light.svg / _dark.svg
      var sv = ROOT + 'assets/logos/' + slug + '_', sst = ' style="width:' + size + 'px;height:' + size + 'px"';
      return '<span class="tlogo"' + sst + '><img class="tl-light" src="' + sv + 'light.svg" alt="" loading="lazy"><img class="tl-dark" src="' + sv + 'dark.svg" alt="" loading="lazy"></span>';
    }
    if (t.logo) {
      var base = ROOT + 'assets/logos/' + D.sport + '/' + slug;
      var st = ' style="width:' + size + 'px;height:' + size + 'px"';
      return t.logo === 'd'
        ? '<span class="tlogo"' + st + '><img class="tl-light" src="' + base + '.png" alt="" loading="lazy"><img class="tl-dark" src="' + base + '-dark.png" alt="" loading="lazy"></span>'
        : '<span class="tlogo"' + st + '><img src="' + base + '.png" alt="" loading="lazy"></span>';
    }
    var hex = (t.color || '5B6674').replace('#', '');
    var r = parseInt(hex.slice(0, 2), 16), g = parseInt(hex.slice(2, 4), 16), b = parseInt(hex.slice(4, 6), 16);
    var fg = (0.299 * r + 0.587 * g + 0.114 * b) > 150 ? '#111' : '#FFF';
    var code = tcode(slug);
    return '<span class="team-badge" style="width:' + size + 'px;height:' + size + 'px;background:#' + hex + ';color:' + fg +
      ';font-size:' + Math.max(8, Math.round(size * (code.length > 3 ? 0.27 : 0.34))) + 'px">' + esc(code) + '</span>';
  }
  function teamLink(slug, text) {
    var u = teamUrl(slug);
    // no team page (outside the league): the school's name on hover (Chris, Dec 7)
    return u ? '<a class="gm-team" href="' + u + '">' + text + '</a>' : '<span class="gm-team" title="' + esc(team(slug).name || slug) + '">' + text + '</span>';
  }
  function shortName(slug) { var t = team(slug); return t.short || t.name; }
  function segs() { return D.segments; }
  function seg(k) { return D.segments.filter(function(s) { return s.key === k; })[0]; }
  // The Full Run (Premium; data.json fullRun): 2nd Half, NHL's 2nd / 3rd
  // Period and the Full Game. Their results and lines ride apart from the
  // first segments' (g.fr, g.fo), so the first-segment pages never see them.
  function frSeg(k) { return (D.fullRun || []).filter(function(s) { return s.key === k; })[0]; }
  function anySeg(k) { return seg(k) || frSeg(k); }
  function segRes(g, k) { return (g.res || {})[k] || (frSeg(k) ? (g.fr || {})[k] : null); }
  function segOdds(g, k) { return (g.odds || {})[k] || (frSeg(k) ? (g.fo || {})[k] : null); }
  // Starters (scripts/fetch_starters.py): MLB's starting pitcher (asp / hsp,
  // prob: the probable), NHL's starting goalie (ag / hg, status: expected /
  // confirmed on a game still to play). Other sports: none.
  function hasStarters() { return D.sportType === 'baseball' || D.sport === 'nhl'; }
  function starterOf(g, side) {
    if (!g || !hasStarters()) return null;
    return D.sportType === 'baseball' ? g[side === 'away' ? 'asp' : 'hsp'] : g[side === 'away' ? 'ag' : 'hg'];
  }
  function starterLast(p) { return p ? p.last || p.name || '' : ''; }
  // a starter's games for one team (a pitcher traded mid-season: only this team's)
  function starterGames(p, slug) {
    return teamGames(slug).filter(function(g) {
      var q = g.state === 'final' && starterOf(g, g.home === slug ? 'home' : 'away');
      return q && String(q.id) === String(p.id);
    });
  }
  // [{p, games}]: each starter of this team's side in these games (min+
  // starts), most starts first; a traded pitcher counts only this team's
  function starterRows(slug, games, min) {
    var by = {}, ids = [];
    games.forEach(function(g) {
      if (g.away !== slug && g.home !== slug) return;
      var p = starterOf(g, g.home === slug ? 'home' : 'away');
      if (!p || p.id == null) return;
      var id = String(p.id);
      if (!by[id]) { by[id] = { p: p, games: [] }; ids.push(id); }
      by[id].games.push(g);
    });
    return ids.map(function(id) { return by[id]; }).filter(function(r) { return r.games.length >= min; })
      .sort(function(a, b) { return b.games.length - a.games.length; });
  }
  // "Probable: Skubal (NRFI 71%) vs Gausman (NRFI 48%)", "Goalies: Oettinger
  // (expected · 1P 8-5-3) vs Hellebuyck (confirmed · 1P 9-4-2)": each with his
  // record with this team; rec false: names only (Matchups cards)
  function startersLine(g, rec) {
    var ps = ['away', 'home'].map(function(side) { return { side: side, p: starterOf(g, side) }; });
    if (!ps.some(function(x) { return x.p; })) return '';
    var parts = ps.map(function(x) {
      if (!x.p) return 'TBD';
      var bits = [];
      if (D.sport === 'nhl' && x.p.status) bits.push(x.p.status);
      if (rec) {
        var gs = starterGames(x.p, g[x.side]);
        if (gs.length) {
          if (D.sportType === 'baseball') bits.push('NRFI ' + tmPct(tmAgg(g[x.side], '1i', 'rfi', 'all', gs).pct));
          else bits.push('1P ' + tpRec(tmAgg(g[x.side], '1p', 'ml', 'all', gs), 'ml'));
        }
      }
      return esc(starterLast(x.p)) + (bits.length ? ' (' + bits.join(' &middot; ') + ')' : '');
    });
    var label = D.sport === 'nhl' ? 'Goalies' : g.state === 'pre' ? 'Probable' : 'Starters';
    return '<p class="tp-sps"><span class="t-label">' + label + '</span> ' + parts.join(' vs ') + '</p>';
  }
  // Matchups cards: the starters as a box, one line per team (logo, code,
  // name). Before the game, NHL "GOALIES · LIKELY / PROJECTED / LAST START" until both are confirmed
  // (Daily Faceoff's word, else his team's last starter; one confirmed: only the other is tagged); MLB "PITCHERS ·
  // PROBABLE". Played or live: who started, no tags.
  function startersBox(g) {
    var ps = ['away', 'home'].map(function(side) { return { side: side, p: starterOf(g, side) }; });
    if (!ps.some(function(x) { return x.p; })) return '';
    var nhl = D.sport === 'nhl', pre = g.state === 'pre';
    function unsure(p) { return !p || (nhl ? p.status !== 'confirmed' : true); }
    var allUnsure = pre && ps.every(function(x) { return unsure(x.p); });
    // NHL words (Chris, Dec 13): Daily Faceoff's "likely" / "projected", else the team's last starter
    function word(p) { var st = p && p.status; return st === 'likely' ? 'likely' : st === 'projected' ? 'projected' : 'last start'; }
    var words = ps.filter(function(x) { return unsure(x.p); }).map(function(x) { return word(x.p); });
    var same = words.length && words.every(function(w) { return w === words[0]; });
    var headWord = !nhl ? 'Probable' : (same ? words[0].charAt(0).toUpperCase() + words[0].slice(1) : '');
    var head = (nhl ? 'Goalies' : 'Pitchers') + (allUnsure && headWord ? ' &middot; ' + headWord : '');
    var rows = ps.map(function(x) {
      var tag = pre && nhl && unsure(x.p) && !(allUnsure && same) ? '<span class="sp-tag">' + word(x.p) + '</span>' : '';
      return '<div class="sp-row">' + badge(g[x.side], 18) + '<span class="sp-code">' + esc(tcode(g[x.side])) + '</span>' +
        '<span class="sp-name">' + (x.p ? esc(starterLast(x.p)) : 'TBD') + '</span>' + tag + '</div>';
    }).join('');
    return '<div class="sp-box"><span class="t-label">' + head + '</span>' + rows + '</div>';
  }
  // a list of starters (H2H Goalies / Pitchers, team page By Starting Goalie):
  // a row per starter, his name and starts, then a cell per column. Desktop:
  // one header row of labels; phones: each starter stacked, his cells in a
  // 2-up grid with their own labels (never scrolls sideways). cols:
  // [[label, fn(games) -> html]]; note(r): muted text after the name
  function starterList(rows, cols, note) {
    var mlb = D.sportType === 'baseball';
    var head = '<div class="gl-row gl-head"><span class="gl-who t-label">' + (mlb ? 'Pitcher' : 'Goalie') + '</span>' +
      cols.map(function(c) { return '<span class="gl-c t-label">' + esc(c[0]) + '</span>'; }).join('') + '</div>';
    return '<div class="gl-list" style="--gl-n:' + cols.length + '">' + head + rows.map(function(r) {
      var n = note ? note(r) : '';
      return '<div class="gl-row"><div class="gl-who"><span class="gl-nm">' + esc(r.p.name || starterLast(r.p)) + '</span>' +
        '<span class="gl-gp">' + r.games.length + (r.games.length === 1 ? ' start' : ' starts') + (n ? ' &middot; ' + n : '') + '</span></div>' +
        cols.map(function(c) { return '<div class="gl-c"><span class="gl-l t-label">' + esc(c[0]) + '</span><span class="gl-v">' + c[1](r.games) + '</span></div>'; }).join('') + '</div>';
    }).join('') + '</div>';
  }
  function starterCell(slug, k, m, units) {
    return function(gs) {
      var a = tmAgg(slug, k, m, 'all', gs);
      if (!a.gp) return '-';
      return '<span class="h2h-pct">' + tmPct(a.pct) + '</span> <span class="tp-hr2 nw">(' + h2Rec(a, m) + ')</span>' + (units && a.priced ? ' ' + tmUnits(a) : '');
    };
  }
  // a segment's short name in text: "2H", "2P", "Game"
  function segTag(k) { return k === 'game' ? 'Game' : anySeg(k).tag; }
  // ONE NAME PER PILL, every page and device (Chris, Nov 28, option A):
  // segments in full ("1st Quarter", "Game", MLB "First 5"); markets
  // Spread · Total · Moneyline, NHL Moneyline · Total 1.5 · BTTS · Tie · 3-Way,
  // the period family's Game Moneyline · Puck (Run) Line · Total, MLB
  // NRFI / YRFI · F5 Moneyline · F5 Run Line · F5 Total
  // tight column heads (Matchups cards, game log on phones, hub tables): short and the same everywhere
  function mktShort(k, m) {
    var line = runWords() ? 'RL' : D.sport === 'nhl' ? 'PL' : 'Spread';
    return { ml: 'ML', ml3: 'Tie', ats: line, total: 'O/U', btts: 'BTTS', rfi: 'NRFI', per: 'Result', tt: 'TT' }[m] || m;
  }
  function segName(s) { return s.key === 'game' ? 'Game' : s.key === 'f5' ? 'First 5' : s.label; }
  function mktName(k, m) {
    if (k === 'game') return { ml: 'Moneyline', ats: spreadWord(), total: 'Total', ml3: 'Tie · 3-Way', tt: 'Team Total' }[m] || m;
    if (D.sportType === 'baseball') return { rfi: 'NRFI / YRFI', ml: 'F5 Moneyline', ats: 'F5 Run Line', total: 'F5 Total', tt: 'F5 Team Total' }[m] || m;
    return { ats: spreadWord(), total: D.sport === 'nhl' ? 'Total 1.5' : 'Total', ml: 'Moneyline', btts: 'BTTS', ml3: 'Tie · 3-Way', rfi: 'NRFI / YRFI', tt: 'Team Total' }[m] || m;
  }
  function isRfi(k) { return D.sportType === 'baseball' && k === '1i'; }
  // Segments without 'ML' in their markets (NCAAB 1st half) show no moneyline / SU anywhere.
  function hasMl(k) { var s = seg(k); return !s || !s.markets || s.markets.indexOf('ML') !== -1; }
  // the Matchups page's Game pill (spread sports): the full game's lines and score
  function gameSegOn() { return (SECTION === 'games' && !!frSeg('game')) || SECTION === 'odds' || SECTION === 'h2h'; }   // NHL / MLB Matchups too (Chris, Nov 28)
  function getSeg() { return seg(SEG_CUR) || (SEG_CUR === 'game' && gameSegOn()) || (SEG_CUR === '2h' && h2SegOn()) ? SEG_CUR : D.segments[0].key; }
  function h2SegOn() { return !periodFamily() && (SECTION === 'games' && !!frSeg('2h') || SECTION === 'odds'); }
  function setSeg(k) {
    SEG_CUR = k;
    var u = new URL(location.href);
    if (u.searchParams.has('seg')) { u.searchParams.set('seg', k); history.replaceState(null, '', u); }
    segPage(k);
  }
  // the segment Odds pages (Chris, Dec 14; scripts/seg_pages.py): a pill moves the address to that segment's page
  // (/nba/odds/first-half/) and brings in its title, H1, intro and blocks, no reload; Back reloads the page it lands on
  function segPage(k) {
    var app = document.getElementById('sportApp');
    if (SECTION !== 'odds' || !app || !app.getAttribute('data-seg-pages')) return;
    var map; try { map = JSON.parse(app.getAttribute('data-seg-pages')); } catch (e) { return; }
    var to = ROOT + (map[k] || map._base);
    if (new URL(to, location.href).pathname === location.pathname) return;
    history.pushState({ segPage: k }, '', to);
    SEG_PATH = location.pathname;
    // a segment with no page of its own (Game, Team Total) goes back to the main Odds page: its title, H1 and intro too
    // (Chris, Dec 14: the header stayed on the last segment)
    fetch(to).then(function(r) { return r.ok ? r.text() : null; }).then(function(html) {
      if (!html) return;
      swapSeg(new DOMParser().parseFromString(html, 'text/html'));
    }).catch(function() {});
  }
  function swapSeg(doc) {
    var mine = document.getElementById('segBlocks'), theirs = doc && doc.getElementById('segBlocks');
    if (mine) mine.innerHTML = theirs ? theirs.innerHTML : '';
    if (!doc) return;
    document.title = doc.title;
    var h1 = document.querySelector('h1'), h1b = doc.querySelector('h1');
    if (h1 && h1b) h1.innerHTML = h1b.innerHTML;
    var p = h1 && h1.parentNode.querySelector('h1 ~ p'), pb = h1b && h1b.parentNode.querySelector('h1 ~ p');
    if (p && pb) p.innerHTML = pb.innerHTML;
  }
  var SEG_PATH = location.pathname;   // a hash link (#top-moves) also fires popstate: reload only when the page changed
  window.addEventListener('popstate', function() { if (SECTION === 'odds' && document.getElementById('segBlocks') && location.pathname !== SEG_PATH) location.reload(); });
  function segToggle(id, cur, attr) {
    if (D.segments.length < 2) return '';
    return '<div class="seg-toggle" id="' + id + '">' + D.segments.map(function(s) {
      return '<button class="seg-btn" ' + (attr || 'data-seg') + '="' + s.key + '" aria-pressed="' + (s.key === cur) + '">' + esc(segName(s)) + '</button>';
    }).join('') + '</div>';
  }
  function emptyNote(html) { return '<div class="section-empty">' + html + '</div>'; }
  function allDates() { return Object.keys(D.games || {}).sort(); }

  // -------------------------------------------------------- matchup card
  // Chris's Matchups spec: one compact table per game for every sport, teams
  // on the rows (name per the naming rule: desktop name, phone abbreviation)
  // and the sport's markets across the top. Top-left: the start time, "LIVE
  // · clock · period" or "FINAL · segment". Each team gets its segment score
  // once the game starts; the full game sits under a divider. A finished
  // game shows its results by highlight only (resultCls): the side that won
  // a soft green fill, the side that lost dimmed, a tie or push soft yellow.
  function flipRes(r) { return { W: 'L', L: 'W' }[r] || r; }
  function nameHtml(slug) { return '<span class="tn-full">' + esc(shortName(slug)) + '</span><span class="tn-short">' + esc(tcode(slug)) + '</span>'; }
  // periods in a segment, for the score so far
  function segPeriods(k) { return { '1q': 1, '1p': 1, '1i': 1, f5: 5 }[k] || (k === '1h' ? (D.sport === 'ncaab' ? 1 : 2) : 1); }
  // [away, home] in a segment so far, or null before it starts
  function segScore(g, k) {
    var r = segRes(g, k);
    if (r && r.sc) return r.sc;
    if (!SHOW_LIVE && g.state !== 'final') return null;   // no score in progress
    if (k === 'game') return g.state !== 'pre' && g.as != null && g.hs != null ? [g.as, g.hs] : null;
    if (g.state === 'pre' || !g.als || !g.hls) return null;
    var n = segPeriods(k), a = g.als.slice(0, n).filter(function(x) { return typeof x === 'number'; }), h = g.hls.slice(0, n).filter(function(x) { return typeof x === 'number'; });
    if (!a.length || !h.length) return null;
    return [a.reduce(function(s, x) { return s + x; }, 0), h.reduce(function(s, x) { return s + x; }, 0)];
  }
  // the segment whose score shows next to the names (MLB: First 5)
  function cardSeg(k) { return D.sportType === 'baseball' && k !== 'game' ? 'f5' : k; }
  // "OT", "2OT", "SO" after a final score
  function otTag(g) { return g.ot || ((g.detail || '').split('/')[1] || '').trim(); }
  // One live status everywhere (cards, Odds time rows, hub, Trends): period
  // first, then the clock: "LIVE · 3RD 11:14", "LIVE · HALFTIME", "LIVE · END 1ST"
  function liveText(g) {
    var d = String(g.detail || '').trim();
    if (/\b(AM|PM)\b|\bE[SD]?T\b/.test(d)) d = '';   // still the scheduled start, not a clock
    var p = d.split(' - '), s;
    if (p.length > 1) s = p[p.length - 1].trim() + ' ' + p[0].trim();
    else s = d.replace(/^end of /i, 'End ');
    s = s.replace(/\s+(quarter|period|inning|half)\b/ig, '').trim().toUpperCase();
    return 'LIVE' + (s ? ' \u00b7 ' + s : '');
  }
  // Live games hidden (Chris, Nov 29; scripts/sports.py SHOW_LIVE): a started
  // game reads its start time, and a segment's score shows once it's final
  var SHOW_LIVE = false;
  function liveHtml(g) { return SHOW_LIVE ? '<span class="st-live">' + esc(liveText(g)) + '</span>' : (g.start ? esc(timeET(g.start)) : 'TBD'); }
  function cardStatus(g, k) {
    if (g.state === 'final') return 'FINAL &middot; ' + esc(segTag(cardSeg(k)));
    // a finished segment reads FINAL while the game is still live (not "LIVE · 4TH" on a done 1Q)
    var r = segRes(g, cardSeg(k));
    if (g.state === 'in' && r && r.sc && !r.na) return 'FINAL &middot; ' + esc(segTag(cardSeg(k)));
    if (g.state === 'in') return liveHtml(g);
    return g.start && !timeTbd(g) ? esc(timeET(g.start)) : 'TBD';
  }
  // no start time set yet: ESPN files the game at midnight ET with the detail "TBD"
  function timeTbd(g) { return g.state === 'pre' && g.detail === 'TBD'; }
  // Guests (Chris, Dec 9): Matchups and Odds open today and the last 2 days (football: this week and
  // last); an older day shows a "sign up free" card under the date bar (config/access.json games_guest_days)
  function isGuest() { try { return !!window.RTYBAccess && RTYBAccess.getState() === 'guest'; } catch (e) { return false; } }
  function daysBack(n) { var c = new Date(todayET() + 'T12:00:00Z'); c.setUTCDate(c.getUTCDate() - n); return c.toISOString().slice(0, 10); }
  function guestPastLocked(cur, weeks) {
    if (!isGuest()) return false;
    var n = ((window.RTYBAccess || {}).guestDays) || 2;
    if (weeks) { var w = weeks.filter(function(x) { return x.key === cur; })[0]; return !!(w && w.end && w.end < daysBack(7 + n)); }
    return cur < daysBack(n);
  }
  function lockPast(root, kind) {
    var bar = root.querySelector('.date-bar');
    if (!bar || root.querySelector('.acc-past')) return;
    for (var el = bar.nextElementSibling; el; el = el.nextElementSibling) el.style.display = 'none';
    var c = ((((window.RTYBAccess || {}).copy) || {}).feature || {})[kind] || {}, next = encodeURIComponent(location.pathname + location.search);
    bar.insertAdjacentHTML('afterend', '<div class="st-card acc-past"><p class="acc-past-t">' + esc(c.title || 'See past days free') + '</p>' +
      '<p class="acc-past-b">' + esc((c.body || 'Past days are free with an account.') + ' Today and the last 2 days are open to everyone.') + '</p>' +
      '<a class="acc-b acc-b-free acc-b-lg" rel="nofollow" href="' + ROOT + 'register/?next=' + next + '">Sign up free</a>' +
      '<p class="acc-past-b">Already a member? <a rel="nofollow" href="' + ROOT + 'login/?next=' + next + '">Log in</a></p></div>');
  }
  // College sports (Chris, Dec 9; sports.MIN_BOOKS): a game shows on Odds (Matchups: once it's over) only once
  // 2+ books post a line for it (lower-division games never get one); Game Logs keep every game
  var MIN_BOOKS = { ncaab: 2, ncaaf: 2, ncaabase: 2 };
  function enoughBooks(n) { var need = MIN_BOOKS[D.sport]; return !need || (n || 0) >= need; }
  // Matchups, college (Chris, Dec 28: "it should only show matchups that have odds"): today a game needs its 2+ books, like
  // everywhere. The days ahead keep the schedule built out (Chris, Dec 26), "-" until books post, but only when both teams
  // are ours (a team page, a logo): a smaller school's game waits for its odds. A bracket spot shows once one team is set
  // (ESPN's stand-ins espn--1, espn--2)
  function onSchedule(g) {
    function open(t) { return /^espn--/.test(t); }
    return !!MIN_BOOKS[D.sport] && g.state === 'pre' && etDay(g.start) > todayET() && !(open(g.away) && open(g.home)) &&
      [g.away, g.home].every(function(t) { return open(t) || !!(D.teams || {})[t]; });
  }
  function oddsBookCount(og) {
    var seen = {};
    [og.books || {}, (og.full || {}).books || {}].forEach(function(bs) {
      Object.keys(bs).forEach(function(k) { var mk = bs[k] || {}; Object.keys(mk).forEach(function(m) {
        var by = mk[m] || {}; Object.keys(by).forEach(function(b) { if (by[b]) seen[b] = 1; });
      }); });
    });
    return Object.keys(seen).length;
  }
  // A game with no saved line for any market of the segment shows nowhere
  // (Matchups, Odds, Trends rows, hub); MLB's card covers the 1st inning and F5
  function lined(g, k) {
    var ks = D.sportType === 'baseball' && k !== 'game' ? ['1i', 'f5'] : [k];
    return ks.some(function(x) {
      var o = segOdds(g, x) || {};
      return Object.keys(o).some(function(m) { var v = o[m]; return v != null && (typeof v !== 'object' || Object.keys(v).some(function(s) { return v[s] != null; })); });
    });
  }
  // the same for one segment, the Full Run's included (team Game Log)
  function segLined(g, k) {
    var o = segOdds(g, k) || {};
    return Object.keys(o).some(function(m) { var v = o[m]; return v != null && (typeof v !== 'object' || Object.keys(v).some(function(s) { return v[s] != null; })); });
  }
  // W (won) / L (lost) / P (tie or push) -> the cell's highlight
  function resultCls(r) { return r === 'W' ? ' mc-w' : r === 'L' ? ' mc-l' : r === 'P' ? ' mc-p' : ''; }
  // Total, BTTS and NRFI/YRFI cells are never win/loss colored: the outcome
  // that happened is warm (Over, BTTS Yes, YRFI: row 0) or cool (Under, No,
  // NRFI: row 1); the other row stays plain
  function ouCls(r, row) { return r === 'W' ? (row === 0 ? ' mc-warm' : ' mc-cool') : r === 'P' ? ' mc-p' : ''; }
  // the markets across the top: [market, header]
  function cardCols(k) {
    // the team total last (TT: each team's own Over; Dec 5)
    var tt = ttOn(cardSeg(k)) ? [['tt', D.sportType === 'baseball' && k !== 'game' ? 'F5 TT' : 'TT']] : [];
    // short heads, the same everywhere (Chris, Nov 28); the period family's Game: ML · PL (RL) · O/U
    if (k === 'game' && periodFamily()) return [['ml', 'ML'], ['ats', mktShort(k, 'ats').toUpperCase()], ['total', 'O/U']].concat(tt);
    if (D.sport === 'nhl') return [['ml', 'ML'], ['total', 'O/U'], ['btts', 'BTTS'], ['ml3', 'TIE']].concat(tt);
    if (D.sport === 'ncaabase') return [['ml', 'ML'], ['total', 'O/U'], ['ats', 'RL']].concat(tt);   // Moneyline · Total · Run Line (Chris, Dec 7)
    if (D.sportType === 'baseball') return [['rfi', 'NRFI'], ['ml', 'F5 ML'], ['ats', 'F5 RL'], ['total', 'F5 O/U']].concat(tt);
    return [['ats', runWords() ? 'RL' : 'SPREAD'], ['total', 'O/U']].concat(hasMl(k) ? [['ml', 'ML']] : []).concat(tt);
  }
  // one cell: row 0 = away (Over / Yes / YRFI), 1 = home (Under / No / NRFI),
  // 2 = the tie (NHL 3-way only)
  function cardCell(g, k, m, row) {
    var sk = m === 'rfi' ? '1i' : cardSeg(k), o = segOdds(g, sk) || {}, fin = g.state === 'final';
    // a segment is graded the moment it ends (res is only saved once it's over), live games included
    var r = segRes(g, sk), done = r && r.sc ? r : null, home = row === 1, res = null, line = null, price = null, tip = '';
    function side(x) { if (!done) return null; if (done.na || !x || x === 'NA') return 'P'; x = home ? flipRes(x) : x; return x === 'W' || x === 'L' ? x : 'P'; }
    function yn(x, want) { if (!done) return null; if (done.na || !x || x === 'NA' || x === 'P') return 'P'; return x === want ? 'W' : 'L'; }
    if (m === 'ml') {
      if (row === 2) return '<td class="mc-cell mc-none"></td>';
      price = o.ml ? o.ml[home ? 'home' : 'away'] : null; res = side(done && done.su);
    } else if (m === 'ats') {
      if (row === 2) return '<td class="mc-cell mc-none"></td>';
      var a = o.ats && o.ats[home ? 'home' : 'away'];
      if (a) { line = signed(a.line); price = a.price; }
      res = side(done && done.ats);
    } else if (m === 'total') {
      if (row === 2) return '<td class="mc-cell mc-none"></td>';
      var ln = o.total ? o.total.line : D.sport === 'nhl' ? 1.5 : null;
      if (o.total) { line = ln; price = o.total[home ? 'under' : 'over']; }
      if (ln != null) tip = (home ? 'Under ' : 'Over ') + ln;
      res = yn(done && done.tot, home ? 'U' : 'O');
    } else if (m === 'btts') {
      if (row === 2) return '<td class="mc-cell mc-none"></td>';
      price = o.btts ? o.btts[home ? 'no' : 'yes'] : null; tip = home ? 'BTTS No' : 'BTTS Yes';
      res = yn(done && done.btts, home ? 'N' : 'Y');
    } else if (m === 'rfi') {
      if (row === 2) return '<td class="mc-cell mc-none"></td>';
      price = o.nrfi_yrfi ? o.nrfi_yrfi[home ? 'nrfi' : 'yrfi'] : null; tip = home ? 'NRFI' : 'YRFI';
      res = yn(done && done.rfi, home ? 'N' : 'Y');
    } else if (m === 'tt') {
      // each team's own total: its Over line and price; warm when it went
      // Over, cool when Under (the Total colors), a push yellow
      if (row === 2) return '<td class="mc-cell mc-none"></td>';
      var tq = (o.tt || {})[home ? 'home' : 'away'];
      if (tq && typeof tq.line === 'number') { line = 'o' + num1(tq.line); price = tq.over; tip = tcode(g[home ? 'home' : 'away']) + ' Team Total Over ' + num1(tq.line); }
      var tx = done && !done.na ? (done.tt || [])[row] : null;
      res = tx && tx !== 'NA' ? tx : null;
      var ttHl = res === 'O' ? ' mc-warm' : res === 'U' ? ' mc-cool' : res === 'P' ? ' mc-p' : '';
      var ttNone = line == null && price == null;
      return '<td class="mc-cell' + (ttNone ? '' : ttHl) + '"' + (tip ? ' data-tip="' + esc(tip) + '" data-tap title="' + esc(tip) + '"' : '') + '>' +
        (ttNone ? '<span class="cell"><span class="mc-dash">-</span></span>' : oddsCell(line, price)) + '</td>';
    } else if (m === 'ml3') {
      var want = ['W', 'L', 'T'][row];
      price = o.ml3 ? o.ml3[['away', 'home', 'draw'][row]] : null;
      // only the outcome that hit is green; a tied period is the TIE cell
      if (done) res = done.na || !done.su || done.su === 'NA' ? 'P' : done.su === want ? 'W' : 'L';
    }
    var none = line == null && price == null, body = none ? '<span class="cell"><span class="mc-dash">-</span></span>' : oddsCell(line, price);
    // no price, nothing to highlight
    var hl = m === 'total' || m === 'btts' || m === 'rfi' ? ouCls(res, row) : resultCls(res);
    return '<td class="mc-cell' + (none ? '' : hl) + '"' + (tip ? ' data-tip="' + esc(tip) + '" data-tap title="' + esc(tip) + '"' : '') + '>' + body + '</td>';
  }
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
  // The fallback (Chris, Dec 7): a game still to play with no line yet in
  // the first segment shows its full-game odds (a GAME note over the card);
  // with no line at all, "-" in every cell (Chris, Dec 7).
  // 'game', 'soon' or null (the segment's own card)
  function cardFallback(g, k) {
    if (k === 'game' || k === '2h' || g.state === 'final' || lined(g, k)) return null;
    return segLined(g, 'game') ? 'game' : 'soon';
  }
  function gameCard(g, k, from) {
    var fb = from ? null : cardFallback(g, k);
    if (fb === 'game') return gameCard(g, 'game', k);
    var soon = fb === 'soon', cols = cardCols(k).filter(function(c) { return !from || c[0] !== 'tt' || ((segOdds(g, k) || {}).tt); }), sc = g.state !== 'pre' ? segScore(g, cardSeg(k)) : null;
    function teamRow(slug, i) {
      return '<tr><th scope="row" class="mc-team"><div class="mc-tw"><span class="mc-tn">' + favStar(slug) + teamLink(slug, badge(slug, 22) + nameHtml(slug)) + '</span>' +
        (sc ? '<b class="mc-sc">' + esc(sc[i]) + '</b>' : '') + '</div></th>' +
        (soon ? cols.map(function() { return '<td class="mc-cell"><span class="cell"><span class="mc-dash">-</span></span></td>'; }).join('')   // no line yet: "-" (Chris, Dec 7)
          : cols.map(function(c) { return cardCell(g, k, c[0], i); }).join('')) + '</tr>';
    }
    // NHL: a TIE row under the teams, only the 3-way column filled
    var tie = D.sport === 'nhl' && k !== 'game' && !soon ? '<tr class="mc-tie"><th scope="row" class="mc-team"><span class="mc-tie-lbl">TIE &middot; 3-WAY</span></th>' +
      cols.map(function(c) { return c[0] === 'ml3' ? cardCell(g, k, 'ml3', 2) : '<td class="mc-cell mc-none"></td>'; }).join('') + '</tr>' : '';
    var bowl = bowlName(g, D.sport);
    var note = from ? 'Game odds &middot; ' + (D.sportType === 'baseball' ? 'NRFI &amp; F5' : esc(segTag(from))) + ' lines not posted yet' : '';
    return '<div class="game-card mc" data-game="' + esc(g.id) + '" data-seg="' + esc(cardSeg(k)) + '" data-away="' + esc(g.away) + '" data-home="' + esc(g.home) + '" style="--mc-n:' + cols.length + '">' +
      (bowl ? '<p class="t-label mc-note">' + esc(bowl) + '</p>' : '') + (note ? '<p class="t-label mc-note">' + note + '</p>' : '') +
      '<table class="mc-grid"><thead><tr><th scope="col" class="mc-st">' + cardStatus(g, k) + '</th>' +
      cols.map(function(c) { return '<th scope="col"><span class="mk-h">' + esc(c[1]) + '</span></th>'; }).join('') + '</tr></thead>' +
      '<tbody>' + teamRow(g.away, 0) + teamRow(g.home, 1) + tie + '</tbody></table>' +   // the game's score is next to each team on the Game pill, no GAME line under the others (Chris, Nov 29)
      (h2hUrl(g.away, g.home) && SECTION !== 'h2h' ? '<a class="mc-more mu-link" href="' + h2hUrl(g.away, g.home) + '">Matchup</a>' : '') + '</div>';
  }

  var GAME_INDEX = null, GAME_DAY = {};
  function findGame(id) {
    if (!GAME_INDEX) {
      GAME_INDEX = {};
      Object.keys(D.games).forEach(function(d) { D.games[d].forEach(function(g) { GAME_INDEX[g.id] = g; GAME_DAY[g.id] = d; }); });
    }
    return GAME_INDEX[id];
  }

  // pin an element (position: sticky) just under the site header, which is
  // sticky too; its height changes with the viewport
  function stickBelowNav(el) {
    if (!el) return;
    function place() { var hn = document.querySelector('.hn'); el.style.top = (hn ? hn.getBoundingClientRect().height : 0) + 'px'; }
    place();
    if (!stickBelowNav.wired) { stickBelowNav.wired = true; window.addEventListener('resize', function() { document.querySelectorAll('[data-stick]').forEach(function(x) { x.__place && x.__place(); }); }); }
    el.setAttribute('data-stick', '');
    el.__place = place;
  }

  // ------------------------------------------------------------ date bar
  // cal: add the calendar button (openCalendar, wired by the page)
  // words: "Today · Thu, Nov 12" (Matchups)
  // the center label is always the date itself ("Fri, Nov 13"); the small
  // Today button shows only on another date and jumps back
  function dateBar(cur, dates, cal) {
    var lbl = new Date(cur + 'T12:00:00Z').toLocaleDateString('en-US', { weekday: 'short', month: 'short', day: 'numeric', timeZone: 'UTC' });
    return '<div class="date-bar">' +
      '<button class="date-nav" id="datePrev" aria-label="Previous day"' + (cur <= dates[0] ? ' disabled' : '') + '>&lsaquo;</button>' +
      '<div class="date-label-wrap"><span class="date-label">' + esc(lbl) + '</span>' +
      (cur !== todayET() ? '<button class="date-today-btn" id="dateTodayBtn" type="button">Today</button>' : '') + (cal ? CAL_BTN : '') + '</div>' +
      '<button class="date-nav" id="dateNext" aria-label="Next day"' + (cur >= dates[dates.length - 1] ? ' disabled' : '') + '>&rsaquo;</button>' +
    '</div>';
  }
  function step(dates, cur, dir) {
    if (dir > 0) { for (var i = 0; i < dates.length; i++) if (dates[i] > cur) return dates[i]; return cur; }
    for (var j = dates.length - 1; j >= 0; j--) if (dates[j] < cur) return dates[j];
    return cur;
  }
  // Today, else the next date with games, else the last one.
  // today when it has games, else the next day with games, else (season over)
  // the last one; a day on the schedule with no games is skipped (NHL on Thanksgiving)
  function defaultDate(dates) {
    var t = todayET(), all = dates;
    if (D && D.games) dates = dates.filter(function(d) { return !D.games[d] || D.games[d].length; });
    if (!dates.length) dates = all;
    if (dates.indexOf(t) !== -1) return t;
    var next = dates.filter(function(d) { return d > t; })[0];
    return next || dates[dates.length - 1];
  }
  function wireDateBar(dates, cur, go) {
    var p = document.getElementById('datePrev'), n = document.getElementById('dateNext'), t = document.getElementById('dateTodayBtn');
    if (p) p.onclick = function() { go(step(dates, cur, -1)); };
    if (n) n.onclick = function() { go(step(dates, cur, 1)); };
    if (t) t.onclick = function() { go(defaultDate(dates)); };
  }
  function urlDate() {
    var d = new URLSearchParams(location.search).get('date');
    return /^\d{4}-\d{2}-\d{2}$/.test(d || '') ? d : null;
  }
  function setUrlDate(d) {
    var u = new URL(location.href);
    u.searchParams.set('date', d);
    history.replaceState(null, '', u);
  }

  // ------------------------------------------------------- Results box
  // "[Weekday] [M/D] Results" (football: "Week N Results"): the finished
  // games' record, win % and units for the sport's markets in plain words,
  // in the sport's market order. Ties and pushes stay out of the win %
  // (Favorites 2-0-4 is 100%).
  function resultRows(games, k) {
    var rows = [];
    function acc(label, opts) { var x = { label: label, w: 0, l: 0, t: 0, u: 0, n: 0, ties: !!opts.ties, noTie: !!opts.noTie, always: !!opts.always }; rows.push(x); return x; }
    // only games with a saved line for the market count, so the record and units cover the same games
    function add(x, r, u) {
      if (!r || u == null) return;
      if (r === 'W') x.w++; else if (r === 'L') x.l++; else x.t++;
      if (u != null) { x.u += u; x.n++; }
    }
    function done(g, key) { var r = segRes(g, key); return g.state === 'final' && r && r.sc && !r.na ? r : null; }
    function suSide(r, home) { var x = r.su; if (!x || x === 'NA') return null; x = home ? flipRes(x) : x; return x === 'W' || x === 'L' ? x : 'T'; }
    // Team Total (Chris, Dec 9: every market in every segment): both teams' Overs, at their own price
    function addTT(x, r, u) {
      if (!x || !r.tt || !u.tt) return;
      [0, 1].forEach(function(i) { var t = r.tt[i]; if (t === 'O' || t === 'U' || t === 'P') add(x, { O: 'W', U: 'L', P: 'T' }[t], u.tt[i * 2]); });
    }
    // NHL's 1st Period and MLB's 1st Inning / First 5 have their own rows; their Game pill uses the
    // full game's: Home (ML), Favorites (ML), Favorites (Puck / Run Line), Over/Under (Chris, Dec 9)
    if (D.sport === 'nhl' && k !== 'game') {
      var hm = acc('Home (ML)', { ties: true }), fv = acc('Favorites (ML)', { ties: true }), ov = acc('O/U 1.5', { noTie: true }),
          bt = acc('BTTS Yes', { noTie: true }), m3 = acc('3-way ML (home team)', { noTie: true, always: true }),
          ti = acc('Tie (3-way)', { noTie: true }), nt = acc('Team Total (Over)', {});
      games.forEach(function(g) {
        var r = done(g, '1p'); if (!r) return;
        var u = r.u || {};
        add(hm, suSide(r, true), u.su ? u.su[1] : null);
        var f = segFavSide(g, '1p');
        if (f) add(fv, suSide(r, f === 'home'), u.su ? u.su[f === 'away' ? 0 : 1] : null);
        if (r.tot === 'O' || r.tot === 'U') add(ov, r.tot === 'O' ? 'W' : 'L', u.tot ? u.tot[0] : null);
        if (r.btts === 'Y' || r.btts === 'N') add(bt, r.btts === 'Y' ? 'W' : 'L', u.btts ? u.btts[0] : null);
        if (r.su && r.su !== 'NA') add(m3, r.su === 'L' ? 'W' : 'L', u.ml3 ? u.ml3[1] : null);
        if (r.su && r.su !== 'NA') add(ti, r.su === 'T' || r.su === 'P' ? 'W' : 'L', u.ml3 ? u.ml3[2] : null);
        addTT(nt, r, u);
      });
    } else if (D.sportType === 'baseball' && k !== 'game') {
      var bh = acc('Home (F5 ML)', { ties: true }), bf = acc('Favorites (F5 ML)', { ties: true }), br = acc('Favorites (F5 Run Line)', {}),
          yr = acc('YRFI', { noTie: true }), fo = acc('F5 O/U', {}), bt2 = acc('F5 Team Total (Over)', {});
      games.forEach(function(g) {
        var r = done(g, 'f5'), ri = done(g, '1i');
        if (ri && (ri.rfi === 'Y' || ri.rfi === 'N')) add(yr, ri.rfi === 'Y' ? 'W' : 'L', ri.u && ri.u.rfi ? ri.u.rfi[0] : null);
        if (!r) return;
        var u = r.u || {};
        add(bh, suSide(r, true), u.su ? u.su[1] : null);
        var f = segFavSide(g, 'f5');
        if (f) add(bf, suSide(r, f === 'home'), u.su ? u.su[f === 'away' ? 0 : 1] : null);
        var fl = (((segOdds(g, 'f5') || {}).ats || {}).away || {}).line;
        if (r.ats && r.ats !== 'NA' && typeof fl === 'number' && fl !== 0) {
          var fside = fl < 0 ? 'away' : 'home', fx = fside === 'home' ? flipRes(r.ats) : r.ats;
          add(br, fx === 'W' || fx === 'L' ? fx : 'T', u.ats ? u.ats[fside === 'away' ? 0 : 1] : null);
        }
        if (r.tot && r.tot !== 'NA') add(fo, { O: 'W', U: 'L' }[r.tot] || 'T', u.tot ? u.tot[0] : null);
        addTT(bt2, r, u);
      });
    } else {
      var ml = hasMl(k);
      var sh = ml ? acc('Home (ML)', {}) : null, sf = ml ? acc('Favorites (ML)', {}) : null,   // short labels (Chris, Dec 6)
          sa = acc('Favorites (' + ({ nhl: 'Puck Line', mlb: 'Run Line', ncaabase: 'Run Line' }[D.sport] || 'ATS') + ')', {}), so = acc('Over/Under', {}),   // spelled out (Chris, Dec 7)
          st = acc('Team Total (Over)', {});
      games.forEach(function(g) {
        var r = done(g, k); if (!r) return;
        var u = r.u || {}, o = segOdds(g, k) || {};
        if (ml) {
          add(sh, suSide(r, true), u.su ? u.su[1] : null);
          var f = segFavSide(g, k);
          if (f) add(sf, suSide(r, f === 'home'), u.su ? u.su[f === 'away' ? 0 : 1] : null);
        }
        var line = ((o.ats || {}).away || {}).line;
        if (r.ats && r.ats !== 'NA' && typeof line === 'number' && line !== 0) {
          var fs = line < 0 ? 'away' : 'home', x = fs === 'home' ? flipRes(r.ats) : r.ats;
          add(sa, x === 'W' || x === 'L' ? x : 'T', u.ats ? u.ats[fs === 'away' ? 0 : 1] : null);
        }
        if (r.tot && r.tot !== 'NA') add(so, { O: 'W', U: 'L' }[r.tot] || 'T', u.tot ? u.tot[0] : null);
        addTT(st, r, u);
      });
    }
    rows.forEach(function(x) { var d = x.w + x.l; x.pct = d ? x.w / d : null; x.gp = x.w + x.l + x.t; });
    return rows.filter(function(x) { return x.gp || (x.always && games.some(function(g) { return g.state === 'final'; })); });
  }
  function resultsTitle(d) {
    var dt = new Date(d + 'T12:00:00Z');
    return dt.toLocaleDateString('en-US', { weekday: 'long', timeZone: 'UTC' }) + ' ' + (dt.getUTCMonth() + 1) + '/' + dt.getUTCDate() + ' Results';
  }
  function resultsBox(games, k, title) {
    if (!games.some(function(g) { return g.state === 'final'; })) return '';
    var rows = resultRows(games, k);
    if (!rows.length) return '';
    return '<div class="daily-summary gm-results"><h3>' + esc(title) + '</h3>' +
      '<div class="ds-row ds-head"><span></span><span class="ds-right"><span class="ds-col-rec">Record</span><span class="ds-col-pct">Win %</span><span class="ds-col-units">Units</span></span></div>' +
      rows.map(function(x) {
        return '<div class="ds-row"><span class="ds-label">' + esc(x.label) + '</span><span class="ds-right">' +
          '<span class="ds-record ds-col-rec mono">' + x.w + '-' + x.l + (x.noTie ? '' : '-' + x.t) + '</span>' +
          '<span class="ds-col-pct mono">' + (x.pct == null ? '-' : Math.round(x.pct * 100) + '%') + '</span>' +
          '<span class="ds-col-units">' + (x.n ? unitsPill(x.u, true) : '<span class="u-pill u-none">-</span>') + '</span></span></div>';
      }).join('') + '</div>';
  }

  // ------------------------------------------------------- Matchups page
  // One template for every sport: the date bar (football: the week bar),
  // a pinned segment toggle (spread sports with two segments), the Results
  // box, then the cards, two to a row on desktop. Football weeks list
  // finished games last.
  function weekGames(key) {
    var out = [];
    allDates().forEach(function(d) { D.games[d].forEach(function(g) { if (g.wk === key) out.push(g); }); });
    var rank = function(g) { return g.state === 'final' ? 1 : (g.state === 'pre' || g.state === 'in') ? 0 : 2; };
    return out.sort(function(a, b) { return (rank(a) - rank(b)) || ((a.start || '') < (b.start || '') ? -1 : (a.start || '') > (b.start || '') ? 1 : 0); });
  }
  function shortDay(d) { return new Date(d + 'T12:00:00Z').toLocaleDateString('en-US', { month: 'short', day: 'numeric', timeZone: 'UTC' }); }
  function dayName(d) { return new Date(d + 'T12:00:00Z').toLocaleDateString('en-US', { weekday: 'short', month: 'short', day: 'numeric', timeZone: 'UTC' }); }
  // A day (football: a week) with no games: one card with the game days on
  // either side. keys: the game days (or weeks) in order; name(key) its words.
  function noGamesCard(cur, keys, name, weekly, scheduled, past) {
    var prev = keys.filter(function(x) { return x < cur; }).pop(), next = keys.filter(function(x) { return x > cur; })[0];
    if (weekly) { var i = WEEK_ORDER.indexOf(cur); prev = keys.filter(function(x) { return WEEK_ORDER.indexOf(x) < i; }).pop(); next = keys.filter(function(x) { return WEEK_ORDER.indexOf(x) > i; })[0]; }
    // scheduled: games on the day, none with a saved line yet; past (Odds):
    // a day or week already over with no lines says none were saved
    return '<div class="st-card no-games-card"><p>' + (past ? 'No lines saved for ' : scheduled ? 'No ' + esc(D.label) + ' lines posted yet for ' : 'No ' + esc(D.label) + ' games ' + (weekly ? 'in ' : 'on ')) + esc(name(cur)) + '.</p><div class="ngc-nav">' +
      (prev ? '<button type="button" class="tr-link" data-go="' + esc(prev) + '">&larr; ' + esc(name(prev)) + '</button>' : '<span></span>') +
      (next ? '<button type="button" class="tr-link" data-go="' + esc(next) + '">Next games: ' + esc(name(next)) + ' &rarr;</button>' : '') + '</div></div>';
  }
  var WEEK_ORDER = [];
  function wireNoGames(go) { app.querySelectorAll('.no-games-card [data-go]').forEach(function(b) { b.onclick = function() { go(b.getAttribute('data-go')); }; }); }
  function weekRange(w) { return w.start === w.end ? shortDay(w.start) : shortDay(w.start) + '-' + shortDay(w.end); }
  // This week = the first week that still has a game to play; else the last.
  function currentWeek(weeks) {
    for (var i = 0; i < weeks.length; i++) {
      if (weekGames(weeks[i].key).some(function(g) { return g.state === 'pre' || g.state === 'in'; })) return weeks[i].key;
    }
    return weeks[weeks.length - 1].key;
  }
  // past: a slate before today (a week before this week). Matchups gates Game and 2nd Half for a
  // guest on past slates only (Chris, Dec 3): config "actions" games-segment reads data-past.
  function gmSegBar(k, h2, past, fb) {
    // the period family's card covers its first segments together (MLB: 1st inning and First 5), then Game,
    // then (spread sports, a past slate) the 2nd Half
    var segs = (periodFamily() ? [{ key: D.segments[0].key, label: D.sportType === 'baseball' ? '1st Inning & First 5' : D.segments[0].label }] : D.segments)
      .concat(gameSegOn() && !gameOnly() ? [{ key: 'game', label: 'Game' }] : []).concat(h2 ? [{ key: '2h', label: '2nd Half' }] : []);
    if (segs.length < 2) return '';
    return '<div class="gm-stick" id="gmStick"><div class="sport-seg-row"><div class="seg-toggle" id="pageSeg"' + (past ? ' data-past' : '') + '>' + segs.map(function(s) {
      // fb: some cards show full-game odds in the segment's place: the Game pill's gold outline (Chris, Dec 7)
      return '<button class="seg-btn' + (fb && s.key === 'game' ? ' seg-fb' : '') + '" data-seg="' + s.key + '" aria-pressed="' + (s.key === k) + '">' + esc(segName(s)) + '</button>';
    }).join('') + '</div>' + confSel() + '</div></div>';
  }
  function renderGames() {
    var weeks = D.schedule === 'week' ? D.weeks || [] : null;
    var dates = allDates();
    if (weeks ? !weeks.length : !dates.length) { app.innerHTML = emptyNote('No ' + esc(D.label) + ' matchups loaded yet.'); return; }
    var keys = weeks ? weeks.map(function(w) { return w.key; }) : null;
    var thisWeek = weeks ? currentWeek(weeks) : null, cur;
    if (weeks) { var want = new URLSearchParams(location.search).get('week'); cur = keys.indexOf(want) !== -1 ? want : thisWeek; }
    else cur = urlDate() || defaultDate(dates);
    function go(x) {
      if (weeks) { if (keys.indexOf(x) === -1) { var w = weekFor(weeks, x); if (!w) return; x = w.key; } cur = x; var u = new URL(location.href); u.searchParams.set('week', x); u.searchParams.delete('date'); history.replaceState(null, '', u); }
      else { cur = x; setUrlDate(x); }
      draw();
    }
    function draw() {
      var k = getSeg(), games, title, none;
      if (weeks) {
        var w = weeks[keys.indexOf(cur)];
        games = weekGames(cur); title = w.label + ' Results'; none = 'this week';
      } else {
        games = (D.games[cur] || []).slice().sort(function(a, b) { return (timeTbd(a) - timeTbd(b)) || ((a.start || '') < (b.start || '') ? -1 : (a.start || '') > (b.start || '') ? 1 : 0); });
        title = resultsTitle(cur); none = 'on ' + dateLabel(cur);
      }
      // 2nd Half: the slate's finished games before today with a halftime line
      var h2 = h2SegOn() && games.some(function(g) { return h2Past(g, lined(g, '2h')); });
      if (k === '2h' && !h2) k = 'game';
      // no card on the slate has a line in the segment yet, but some have the full
      // game's: the page is the Game pill, so the pill says what the odds are (Chris, Dec 7)
      var autoGame = null, mine = games.filter(confGame);
      if (k !== 'game' && k !== '2h' && gameSegOn() && mine.length && !mine.some(function(g) { return lined(g, k); })
          && mine.some(function(g) { return g.state !== 'final' && segLined(g, 'game'); })) {
        autoGame = seg(k).label; k = 'game';
      }
      games = games.filter(function(g) { return (k === '2h' ? h2Past(g, lined(g, '2h')) : g.state === 'pre' || (g.state === 'in' && !!MIN_BOOKS[D.sport]) || lined(g, k)) && confGame(g); });
      games = games.filter(function(g) { return enoughBooks(g.nb) || onSchedule(g); });
      games = favFirst(games);
      var fbUsed = k !== 'game' && k !== '2h' && games.some(function(g) { return cardFallback(g, k) === 'game'; });
      var html = (weeks ? weekBar(weeks, cur, thisWeek) : dateBar(cur, dates, true)) + gmSegBar(k, h2, weeks ? keys.indexOf(cur) < keys.indexOf(thisWeek) : cur < todayET(), fbUsed) +
        (autoGame ? '<p class="odds-note odds-fb-note">No ' + esc(autoGame) + ' lines posted yet, so these are the full-game odds.</p>' : '') + resultsBox(games, k, title);
      if (!games.length) {
        if (weeks) WEEK_ORDER = keys;
        html += weeks ? noGamesCard(cur, keys.filter(function(x) { return weekGames(x).length; }), function(x) { return weeks[keys.indexOf(x)].label; }, true, weekGames(cur).length > 0)
          : noGamesCard(cur, dates.filter(function(d) { return D.games[d].length; }), dayName, false, (D.games[cur] || []).length > 0);
      }
      html += '<div class="games-list mc-list">' + games.map(function(g) { return gameCard(g, k); }).join('') + '</div>';
      app.innerHTML = html;
      wireTips(app);
      wireNoGames(go);
      if (guestPastLocked(cur, weeks)) lockPast(app, 'past-matchups');
      stickBelowNav(document.getElementById('gmStick'));
      if (weeks) {
        var i = keys.indexOf(cur), p = document.getElementById('weekPrev'), n = document.getElementById('weekNext'), t = document.getElementById('weekNowBtn');
        if (p) p.onclick = function() { if (i > 0) go(keys[i - 1]); };
        if (n) n.onclick = function() { if (i < keys.length - 1) go(keys[i + 1]); };
        if (t) t.onclick = function() { go(thisWeek); };
      } else wireDateBar(dates, cur, go);
      var cal = document.getElementById('dateCal');
      if (cal) cal.onclick = function() { openCalendar({ days: dayCounts(), cur: cur, weeks: weeks, onPick: go }); };
      var ps = document.getElementById('pageSeg');
      if (ps) ps.onclick = function(e) { var b = e.target.closest('[data-seg]'); if (b) { setSeg(b.getAttribute('data-seg')); draw(); } };
      wireConf(app, draw);
    }
    draw();
  }

  // ------------------------------------------------- per-game aggregation
  // Records from the graded games themselves (res + per-side units on each
  // game), so any side, market or date range can be counted in the browser.
  // res is from the away side: su / ats W-L-T(P); tot O-U-P; rfi Y / N.
  // u[market] = [away units, home units] ([over, under] for totals).
  // Games with any graded period (a live game counts once its 1st quarter /
  // half / inning is final, the same as the build's season stats).
  function finalGames(from, to) {
    var out = [];
    allDates().forEach(function(d) {
      if ((from && d < from) || (to && d > to)) return;
      D.games[d].forEach(function(g) { if (g.res) out.push(g); });
    });
    return out;
  }
  // ------------------------------------------- Teams list + team pages
  // One layout for every sport (Chris's Teams spec). The market pills come
  // from the sport's family config (D.markets: [segment, market, label,
  // kind], scripts/sports.py). A team's result in a market, from res (away
  // side): ml W/L/T, ats W/L/P, total O/U/P, btts Y/N, rfi Y/N, with units
  // u[market] = [away, home] ([over, under] / [yes, no]). NHL and MLB count
  // a tied segment as a tie; the spread family calls it a push.
  function tieSport() { return periodFamily(); }
  // Team totals (Dec 5; data.json `tt`: the segments with team totals): the
  // team's own total, Over = the hit side. withTT adds its pill to a list
  function ttOn(k) { return !!D && (D.tt || []).indexOf(k) !== -1; }
  function withTT(ps, k) { return ttOn(k) && ps.length ? ps.concat([{ k: k, m: 'tt', label: mktName(k, 'tt') }]) : ps; }
  function tmMarkets(k) {
    return (D.markets || []).filter(function(m) { return !k || m[0] === k; }).map(function(m) {
      return { k: m[0], m: m[1], label: mktName(m[0], m[1]) };
    });
  }
  // a Full Run segment's markets: NHL's periods their result (W-L-T) and
  // goals per game; the full game ML / puck line / total (MLB ML / run line /
  // total); the spread family's 2nd half and game Spread / Total / ML
  var FR_MIN = 5;
  var FR_LOCK = '<svg class="fr-lock" width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round" aria-label="Premium"><rect x="4" y="11" width="16" height="10" rx="2"></rect><path d="M8 11V7a4 4 0 0 1 8 0v4"></path></svg>';
  function frMarkets(k) {
    if (k === '2p' || k === '3p') return [{ k: k, m: 'per' }, { k: k, m: 'gpg' }];
    var ms = D.sport === 'ncaabase' ? ['ml', 'total', 'ats'] : periodFamily() ? ['ml', 'ats', 'total'] : ['ats', 'total', 'ml'];   // College Baseball: ML · Total · Run Line (Chris, Dec 7)
    return ms.map(function(m) { return { k: k, m: m }; });
  }
  // the hit / miss / tie letters for runs, records and the game log
  var TM_INFO = {
    ml: { pct: 'Win %', hit: 'W', miss: 'L' }, ml3: { pct: 'Tie %', hit: 'Y', miss: 'N' },
    ats: { pct: 'Cover %', hit: 'W', miss: 'L', tie: 'P' }, total: { pct: 'Over %', hit: 'O', miss: 'U', tie: 'P' },
    btts: { pct: 'Yes %', hit: 'Y', miss: 'N' }, rfi: { pct: 'NRFI %', hit: 'N', miss: 'Y' },
    tt: { pct: 'Over %', hit: 'O', miss: 'U', tie: 'P' },
    // the Full Run's results-only rows: per = won the NHL period (W-L-T, ties
    // count, as the 3-way), su = won the 2nd half (until its lines are in)
    per: { pct: 'Win %', hit: 'W', miss: 'L', tie: 'T' }, su: { pct: 'Win %', hit: 'W', miss: 'L', tie: 'T' }
  };
  function tmTieLetter(m) { return m === 'ml' ? (tieSport() ? 'T' : 'P') : (TM_INFO[m].tie || 'P'); }
  function tmLetter(r, m) { return r === 'W' ? TM_INFO[m].hit : r === 'L' ? TM_INFO[m].miss : tmTieLetter(m); }
  function tmNoPush(m) { return m === 'btts' || m === 'rfi' || m === 'ml3' || (m === 'total' && D.sport === 'nhl'); }
  function fbUnits(r) { return r === 'W' ? 0.9091 : r === 'L' ? -1 : 0; }   // -110 when only the line was saved
  // One team's result in one market: {r: 'W' (the hit side) | 'L' | 'T' (tie / push), u: units or null}
  function tmBet(g, k, m, slug) {
    var r = segRes(g, k);
    if (!r || !r.sc || r.na) return null;
    var home = g.home === slug, i = home ? 1 : 0, u = r.u || {}, o = segOdds(g, k) || {};
    function side(x) { if (!x || x === 'NA') return null; x = home ? flipRes(x) : x; return x === 'P' ? 'T' : x; }
    if (m === 'per' || m === 'su') { var w = side(r.su); return w ? { r: w, u: null } : null; }   // results only: every game
    // the Full Run's records count only the games with a line for the market
    if (m === 'ml' && frSeg(k) && !u.su) return null;
    // Tie · 3-Way: the 3-way's Tie bet (Yes = the period ended tied), its units the Tie price's
    if (m === 'ml3') { var su3 = r.su; if (!su3 || su3 === 'NA') return null; return { r: su3 === 'T' || su3 === 'P' ? 'W' : 'L', u: u.ml3 ? u.ml3[2] : null }; }
    if (m === 'ml') {
      var x = side(r.su);
      if (!x) return null;
      return { r: x, u: u.su ? u.su[i] : null };
    }
    if (m === 'ats') { var a = side(r.ats); return a ? { r: a, u: u.ats ? u.ats[i] : o.ats ? fbUnits(a) : null } : null; }
    if (m === 'total') {
      if (!r.tot || r.tot === 'NA') return null;
      var t = { O: 'W', U: 'L', P: 'T' }[r.tot];
      return { r: t, u: u.tot ? u.tot[0] : o.total ? fbUnits(t) : null };
    }
    if (m === 'btts') return r.btts === 'Y' || r.btts === 'N' ? { r: r.btts === 'Y' ? 'W' : 'L', u: u.btts ? u.btts[0] : null } : null;
    if (m === 'tt') {   // the team's own total: Over = W; units its Over's
      var tx = (r.tt || [])[i];
      if (!tx || tx === 'NA') return null;
      var tr = { O: 'W', U: 'L', P: 'T' }[tx];
      return { r: tr, u: u.tt && u.tt[i * 2] != null ? u.tt[i * 2] : ((o.tt || {})[home ? 'home' : 'away'] ? fbUnits(tr) : null) };
    }
    if (m === 'rfi') return r.rfi === 'Y' || r.rfi === 'N' ? { r: r.rfi === 'N' ? 'W' : 'L', u: u.rfi ? u.rfi[1] : null } : null;
    return null;
  }
  // games: one team's games, oldest first; side: all / home / away
  function tmAgg(slug, k, m, side, games) {
    var a = { w: 0, l: 0, t: 0, gp: 0, units: 0, priced: 0, seq: [] };
    games.forEach(function(g) {
      if ((side === 'home' && g.home !== slug) || (side === 'away' && g.away !== slug)) return;
      var b = tmBet(g, k, m, slug);
      if (!b) return;
      a.gp++; a.seq.push(b.r);
      if (b.r === 'W') a.w++; else if (b.r === 'L') a.l++; else a.t++;
      if (b.u != null) { a.units += b.u; a.priced++; }
    });
    // ties and pushes stay out of the win % (a 3-way bet loses on a tie)
    var d = m === 'ml3' || m === 'per' ? a.w + a.l + a.t : a.w + a.l;
    a.pct = d ? a.w / d : null;
    a.tiePct = m === 'ml3' && a.gp ? a.t / a.gp : null;
    var n = 0, last = a.seq[a.seq.length - 1];
    for (var j = a.seq.length - 1; j >= 0 && a.seq[j] === last; j--) n++;
    a.run = n ? { r: last, n: n } : null;
    return a;
  }
  function tmPct(x) { return x == null ? '-' : Math.round(x * 100) + '%'; }
  // only the number is colored: --good above +0.5u, red below -0.5u, yellow between
  function tmUnits(a) {
    if (!a.priced) return '<span class="tm-u">-</span>';
    var r = Math.round(a.units * 100) / 100;
    return '<span class="tm-u ' + unitCls(r) + '">' + fmtUnits(r) + '</span>';
  }
  function teamGames(slug) {
    var out = [];
    allDates().forEach(function(d) { D.games[d].forEach(function(g) { if (g.away === slug || g.home === slug) out.push(g); }); });
    return out.sort(function(a, b) { return (a.start || '') < (b.start || '') ? -1 : (a.start || '') > (b.start || '') ? 1 : 0; });
  }
  function gameDay(g) { findGame(g.id); return GAME_DAY[g.id]; }
  // "Playing today": today's date only, weekly sports too (not the week)
  function tmSlate() { return D.games[todayET()] || []; }
  // pills: the spread family picks a segment first; NHL / MLB list every market
  function tmPills(k) { return !periodFamily() && D.segments.length > 1 ? tmMarkets(k) : tmMarkets(); }
  function tmPick(st, pills) {
    var p = pills.filter(function(x) { return x.k === st.k && x.m === st.m; })[0] || pills.filter(function(x) { return x.k === st.k; })[0] || pills[0];
    st.k = p.k; st.m = p.m;
    return p;
  }
  function tmControls(st, pills, id) {
    var segRow = !periodFamily() && D.segments.length > 1 ? '<div class="seg-toggle" data-tm-segs>' + D.segments.map(function(s) {
      return '<button class="seg-btn" data-tm-seg="' + s.key + '" aria-pressed="' + (s.key === st.k) + '">' + esc(segName(s)) + '</button>'; }).join('') + '</div>' : '';
    return segRow + '<div class="seg-toggle" id="' + id + '">' + pills.map(function(p) {
      return '<button class="seg-btn" data-tm-pill="' + p.k + '|' + p.m + '" aria-pressed="' + (p.k === st.k && p.m === st.m) + '">' + esc(p.label) + '</button>'; }).join('') + '</div>';
  }
  function wireTmControls(root, st, draw) {
    root.querySelectorAll('[data-tm-seg]').forEach(function(b) { b.onclick = function() { st.k = b.getAttribute('data-tm-seg'); setSeg(st.k); draw(); }; });
    root.querySelectorAll('[data-tm-pill]').forEach(function(b) { b.onclick = function() { var x = b.getAttribute('data-tm-pill').split('|'); st.k = x[0]; st.m = x[1]; draw(); }; });
  }
  // ----------------------------------------------------------- Teams list
  // Chris's Teams index spec (Nov 19): one market at a time; desktop a
  // table (Team · % (record) · Last 10 · Streak · Units) with the Leaders
  // column; phones two-line rows. Every team sorts normally, with no
  // small-sample label; game times only with Today on. College:
  // search, 50 rows at a time (sorting and filters run on every team first).
  var tl = { seg: null, k: null, m: null, side: 'all', q: '', sortKey: 'units', sortDir: -1, today: false, grp: '', shown: 50, fkey: 'pct', fdir: -1 };
  // the free view (Chris, Dec 24; scripts/free_records.py): one segment and market open to everyone, every team, sortable;
  // anything else a guest or free account picks shows 5 rows and the Premium bar. Premium: the full table everywhere
  var TL_FREE = (app && app.getAttribute('data-free') || '').split('|');
  function tlPrem() { var A = window.RTYBAccess; return A && A.getState ? A.getState() === 'premium' : document.documentElement.classList.contains('rtyb-premium'); }
  function tlOpen(k, m) {
    return !!TL_FREE[1] && !tlPrem() && k === TL_FREE[0] && m === TL_FREE[1] && tl.side === 'all' && !tl.today &&
      SP.which === 'this' && (!SP.phase || SP.phase === 'all') && (!CFP || CF_SCOPE === 'all');
  }
  var TL_PAGE = 50;      // college: rows shown at a time
  // the Teams index's segment pills (Chris, Nov 27): the first segments
  // (NHL / MLB: one pill for their markets), then Game, then 2nd Half
  function tlSegs() {
    var out = periodFamily() ? [{ key: 'first', label: D.sportType === 'baseball' ? '1st Inning & First 5' : D.segments[0].label }]
      : D.segments.map(function(x) { return { key: x.key, label: x.label }; });
    ['game', '2h'].forEach(function(k) { if (frSeg(k)) out.push({ key: k, label: k === 'game' ? 'Game' : '2nd Half' }); });
    return out;
  }
  function tlPillsOf(sk) {
    if (sk === 'game' || sk === '2h') return withTT(frMarkets(sk).map(function(p) { return { k: p.k, m: p.m, label: { ats: spreadWord(), total: 'Total', ml: 'Moneyline' }[p.m] }; }), sk);
    if (sk === 'first') { var ps = tmMarkets(); D.segments.forEach(function(s) { ps = withTT(ps, s.key); }); return ps; }
    return withTT(tmMarkets(sk), sk);
  }
  var TL_LEAD_MIN = 10;  // games a team needs for a Leaders card
  // The group dropdown: college groups (Power 4 / Group of 5 /
  // Independents; Power conferences / Mid-majors) then each conference;
  // pro sports each conference, then each division. [{v, label, test}]
  var POWER4 = /^(Southeastern|Big Ten|Big 12|Atlantic Coast) Conference$/;
  var POWER_HOOPS = /^(Southeastern|Big Ten|Big 12|Atlantic Coast|Big East) Conference$/;
  function tlCollege() { return D.sport === 'ncaab' || D.sport === 'ncaaf' || D.sport === 'ncaabase'; }
  function tlGroups() {
    function vals(f) { var o = {}; Object.keys(D.teams).forEach(function(s) { var v = D.teams[s][f]; if (v) o[v] = 1; }); return Object.keys(o).sort(); }
    function conf(s) { return D.teams[s].conference || ''; }
    var out = [{ v: '', label: tlCollege() ? 'All conferences' : 'All teams', test: function() { return true; } }];
    if (D.sport === 'ncaaf') {
      out.push({ v: 'p4', label: 'Power 4', test: function(s) { return POWER4.test(conf(s)); } },
               { v: 'g5', label: 'Group of 5', test: function(s) { return !POWER4.test(conf(s)) && !/Independent/.test(conf(s)); } },
               { v: 'ind', label: 'Independents', test: function(s) { return /Independent/.test(conf(s)); } });
    } else if (D.sport === 'ncaabase') {
      // College Baseball (Chris, Dec 8): every Division I team, the Power 4 by default (P4_DEFAULT)
      out.push({ v: 'p4', label: 'Power 4', test: function(s) { return POWER4.test(conf(s)); } },
               { v: 'other', label: 'Other conferences', test: function(s) { return !POWER4.test(conf(s)); } });
    } else if (D.sport === 'ncaab') {
      out.push({ v: 'power', label: 'Power conferences', test: function(s) { return POWER_HOOPS.test(conf(s)); } },
               { v: 'mid', label: 'Mid-majors', test: function(s) { return !POWER_HOOPS.test(conf(s)); } });
    }
    vals('conference').filter(function(c) { return D.sport !== 'ncaaf' || !/Independent/.test(c); }).forEach(function(c) {
      var label = tlCollege() ? c.replace(/ Conference$/, '') : { East: 'Eastern Conference', West: 'Western Conference' }[c] || c;
      out.push({ v: 'c:' + c, label: label, test: function(s) { return conf(s) === c; } });
    });
    vals('division').forEach(function(d) {
      out.push({ v: 'd:' + d, label: d + (/\s/.test(d) ? '' : ' Division'), test: function(s) { return D.teams[s].division === d; } });
    });
    return out;
  }
  // the college conference dropdown on Matchups, Odds and Streaks (Chris,
  // Nov 26: college only): '' = every game / team; a game shows when either
  // team is in the group. Remembered per sport in this browser.
  var CONF = null;
  // College Baseball opens on the Power 4 (Chris, Dec 8: books post few lines elsewhere), with a footnote
  function p4Default() { return D && D.sport === 'ncaabase' ? 'p4' : ''; }
  function p4Note(v) {
    return p4Default() && v === 'p4' ? '<p class="tl-note p4-note">Showing the Power 4: SEC, ACC, Big 12 and Big Ten. Sportsbooks post few lines for other conferences; pick All conferences for every Division I team.</p>' : '';
  }
  function confOn() { return tlCollege() && !!(D && D.teams); }
  // a conference page's More links: ?conf=big-ten (conferences.py conf_slug's rule)
  function confSlug(name) {
    var short = String(name).replace(/ Conference$/, '');
    return { 'Atlantic Coast': 'acc', 'Southeastern': 'sec', 'Mid-American': 'mac', 'Conference USA': 'cusa' }[short] || short.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '');
  }
  function confCur() {
    if (CONF === null) {
      CONF = p4Default();
      try { var saved = localStorage.getItem('rtyb-conf-' + D.sport); if (saved !== null) CONF = saved; } catch (e) {}
      var want = new URLSearchParams(location.search).get('conf');
      if (want && confOn()) {
        var hit = tlGroups().filter(function(o) { return o.v.indexOf('c:') === 0 && confSlug(o.v.slice(2)) === want; })[0];
        if (hit) confSet(hit.v);
      }
    }
    return CONF;
  }
  function confSet(v) { CONF = v || ''; try { localStorage.setItem('rtyb-conf-' + D.sport, CONF); } catch (e) {} }
  function confSel(extra) {
    if (!confOn()) return '';
    var cur = confCur();
    return '<select class="conf-select' + (extra || '') + '" data-conf aria-label="Conference">' + tlGroups().map(function(o) {
      return '<option value="' + esc(o.v) + '"' + (o.v === cur ? ' selected' : '') + '>' + esc(o.label) + '</option>';
    }).join('') + '</select>' + p4Note(cur);
  }
  function confTeam(t) {
    if (!confOn() || !confCur()) return true;
    var g = tlGroups().filter(function(o) { return o.v === CONF; })[0];
    return !g || (!!D.teams[t] && g.test(t));
  }
  function confGame(g) { return confTeam(g.away) || confTeam(g.home); }
  function wireConf(box, redraw) {
    var el = box.querySelector('[data-conf]');
    if (el) el.onchange = function() { confSet(el.value); redraw(); };
  }
  // the name: desktop the full name (college: the school), phones the short name
  function tlName(s) { return tlCollege() ? shortName(s) : D.teams[s].name; }
  // the record column: "1P ML % (W-L-T)", "1H SPREAD % (W-L-P)", "O/U 1.5 % (O-U)", "BTTS % (Y-N)"
  function tlHead(p) {
    return tpName(p) + ' % (' + tpSides(p.m) + ')';
  }
  function tlRecTxt(a, m) { return a.gp ? tmPct(a.pct) + ' (' + tpRec(a, m) + ')' : '-'; }
  // the last 10: [w, l, t] and its win rate for sorting
  function tlL10(seq) {
    var x = seq.slice(-10), w = 0, l = 0, t = 0;
    x.forEach(function(r) { if (r === 'W') w++; else if (r === 'L') l++; else t++; });
    return { w: w, l: l, t: t, n: x.length, v: w + l ? w / (w + l) : null };
  }
  function tlL10Txt(x, m) { return x.n ? x.w + '-' + x.l + (tmNoPush(m) ? '' : '-' + x.t) : '-'; }
  function tlStreak(run, m) {
    if (!run) return '-';
    return '<span class="tl-streak ' + (run.r === 'W' ? 'good' : run.r === 'L' ? 'bad' : 'flat') + '">' + tmLetter(run.r, m) + run.n + '</span>';
  }
  function tlNote(m) {
    return { ml: tieSport() ? 'Moneyline: win % leaves ties out (a tie is in the record, not the %)' : 'Moneyline: win % leaves pushes out (a tied segment is in the record, not the %)',
             ml3: 'Tie · 3-Way: how often the period ended tied (Yes-No); units at the 3-way Tie price',
             ats: (runWords() ? 'Run line' : 'Spread') + ': cover % leaves pushes out (they count in the record)' }[m] ||
      (tmNoPush(m) ? 'This market can’t push' : 'Total: Over % leaves pushes out (they count in the record)');
  }
  // "@ TB · 7:30 PM" / "vs WPG · 7:00 PM" (Today on only)
  function tlGameTxt(pl) {
    var t = pl.g.start ? new Date(pl.g.start).toLocaleTimeString('en-US', { hour: 'numeric', minute: '2-digit', timeZone: 'America/New_York' }) : '';
    return (pl.at ? '@ ' : 'vs ') + tcode(pl.opp) + (t ? ' · ' + t + ' ET' : '');
  }
  // LEADERS (desktop): a card per market, Hottest / Coldest Last 10, Longest Active Streaks
  function tlLeaders(byTeam, k, pills) {
    var TL_TOP = 5;   // the Teams index Leaders: top 5 a card (Chris, Dec 2: fill the desktop column)
    var cards = pills || (periodFamily() ? tmMarkets() : tmMarkets(k));
    if (D.sportType === 'baseball') {
      var order = { ml: 0, ats: 1, rfi: 2, total: 3 };
      cards = cards.slice().sort(function(a, b) { return order[a.m] - order[b.m]; });
    }
    var slugs = Object.keys(byTeam).filter(function(s) { return D.teams[s]; }), AGG = {}, LEAD_MIN = CFP ? CF_MIN : TL_LEAD_MIN;
    function agg(s, p) { var id = s + '|' + p.k + '|' + p.m; return AGG[id] || (AGG[id] = tmAgg(s, p.k, p.m, 'all', byTeam[s])); }
    function row(i, s, val) {
      return '<li><a class="tll-row" href="' + teamUrl(s) + '"><span class="tll-rank">' + (i + 1) + '</span>' + badge(s, 20) +
        '<span class="tll-name">' + esc(shortName(s)) + '</span><span class="tll-val">' + val + '</span></a></li>';
    }
    function card(title, rows) {
      if (!rows.length) return '';
      return '<div class="st-card tll-card"><div class="st-head"><h4>' + esc(title) + '</h4></div><ol class="tll-list">' + rows.join('') + '</ol></div>';
    }
    var out = cards.map(function(p) {
      var list = slugs.map(function(s) { return { s: s, a: agg(s, p) }; }).filter(function(x) { return x.a.gp >= LEAD_MIN; });
      var side = p.m === 'ml' || p.m === 'ats';
      // by units where most teams have prices (MLB / WNBA saved a handful: by win %)
      var byU = side && list.filter(function(x) { return x.a.priced; }).length * 2 > list.length;
      var title = p.m === 'tt' ? (D.sportType === 'baseball' && p.k !== 'game' ? 'F5' : segTag(p.k)) + ' Team Total Over'
        : frSeg(p.k) ? segTag(p.k) + ' ' + { ml: 'Moneyline', ats: spreadWord(), total: 'Over' }[p.m]
        : D.sportType === 'baseball' ? { ml: 'F5 ML', ats: 'F5 Run Line', rfi: 'NRFI', total: 'F5 Over' }[p.m]
        : D.sport === 'nhl' ? { ml: '1P Moneyline', total: '1P Over 1.5', btts: 'BTTS No', ml3: '1P Tie' }[p.m]
        : seg(p.k).tag + ' ' + { ml: 'Moneyline', ats: spreadWord(), total: 'Over' }[p.m];
      function rate(a) { return p.m === 'btts' ? (a.w + a.l ? a.l / (a.w + a.l) : null) : a.pct; }   // BTTS No
      list = list.filter(function(x) { return byU ? x.a.priced : rate(x.a) != null; });
      list.sort(function(x, y) { return byU ? y.a.units - x.a.units : rate(y.a) - rate(x.a) || y.a.gp - x.a.gp; });
      return card(title, list.slice(0, TL_TOP).map(function(x, i) {
        return row(i, x.s, byU ? tmUnits(x.a) : tmPct(rate(x.a)) + ' <span class="tll-sub">(' + (p.m === 'btts' ? x.a.l + '-' + x.a.w : tpRec(x.a, p.m)) + ')</span>');
      }));
    }).join('');
    // Hottest / Coldest Last 10 and Longest Active Streaks: the Teams index only; a conference page
    // has them in its Standings table (Chris, Dec 10)
    if (!CFP) {
    // Hottest / Coldest Last 10, in the first market
    var p0 = cards[0];
    var l10 = slugs.map(function(s) { var a = agg(s, p0); return { s: s, x: tlL10(a.seq), gp: a.gp }; })
      .filter(function(x) { return x.gp >= LEAD_MIN && x.x.v != null; });
    var hot = l10.slice().sort(function(a, b) { return (b.x.w - b.x.l) - (a.x.w - a.x.l); }).slice(0, TL_TOP);
    var cold = l10.slice().sort(function(a, b) { return (a.x.w - a.x.l) - (b.x.w - b.x.l); }).slice(0, TL_TOP);
    var l10Name = tpName(p0);
    out += card('Hottest Last 10 · ' + l10Name, hot.map(function(x, i) { return row(i, x.s, tlL10Txt(x.x, p0.m)); }));
    out += card('Coldest Last 10 · ' + l10Name, cold.map(function(x, i) { return row(i, x.s, tlL10Txt(x.x, p0.m)); }));
    // Longest Active Streaks, any market (a tie or push ends a run, it doesn't make one)
    var runs = [];
    slugs.forEach(function(s) {
      var best = null;
      tmMarkets().forEach(function(p) {
        var a = agg(s, p);
        if (a.gp < LEAD_MIN || !a.run || a.run.r === 'T') return;
        if (!best || a.run.n > best.run.n) best = { s: s, run: a.run, p: p };
      });
      if (best) runs.push(best);
    });
    runs.sort(function(a, b) { return b.run.n - a.run.n; });
    out += card('Longest Active Streaks', runs.slice(0, TL_TOP).map(function(x, i) {
      return row(i, x.s, tlStreak(x.run, x.p.m) + ' <span class="tll-sub">' + esc(tpName(x.p)) + '</span>');
    }));
    }
    if (!out) out = '<p class="tl-small">A team needs ' + LEAD_MIN + ' games to make a Leaders card.</p>';
    // college Teams index: the conference pages' tiles under Leaders (conferences.teams_index_extra)
    var cfSrc = !CFP && document.getElementById('cfTilesSrc');
    return '<aside class="tll"><h2 class="tll-h">' + esc(CFP ? CF_NAME || CFP.replace(/ Conference$/, '') : D.label) + ' Leaders</h2>' + out +
      '<a class="fr-more tll-all" href="' + statsUrl() + '#leaders">All leaders &rarr;</a>' + (cfSrc ? cfSrc.innerHTML : '') + '</aside>';
  }
  // Conference pages (scripts/conferences.py, Chris, Dec 7): the Teams index
  // for one conference's teams (#sportApp data-conf), its games picked by the
  // #cfScope pills: Conference (regular-season games between two of its
  // teams; the conference tournament is the page's Postseason block), All, or
  // Non-conference. Opens on Conference once a conference game is graded this
  // season, else All.
  var CFP = app && app.getAttribute('data-conf') || '', CF_NAME = app && app.getAttribute('data-conf-name') || '', CF_MIN = 1, CF_SCOPE = null;   // Leaders: whoever leads now (Chris, Dec 7)
  // the conference page's Matchups, Odds, Streaks, Trends and Picks (#cfFeat) sit under the
  // Standings table, beside Leaders, on desktop (Chris, Dec 9: no empty space under the table);
  // parked back in #cfFeatHome before each redraw, and on phones / no Leaders
  var CF_WIDE = window.matchMedia ? window.matchMedia('(min-width: 1100px)') : null;
  function cfFeatPark() {
    var f = document.getElementById('cfFeat'), side = document.getElementById('cfFeatSide'), bar = document.getElementById('spBar');
    if (f && side) { var first = f.firstChild; [].slice.call(side.children).forEach(function(x) { f.insertBefore(x, first); }); }   // back in order
    if (side && side.parentNode) side.parentNode.removeChild(side);
    if (bar && app && bar.parentNode !== app.parentNode) app.parentNode.insertBefore(bar, app.nextSibling);
  }
  // as many blocks as fit beside Leaders move under the table, in order; the rest stay full width
  function cfFeatPlace() {
    cfFeatPark();
    var f = document.getElementById('cfFeat');
    if (!f || !app || !CF_WIDE || !CF_WIDE.matches) return;
    var main = app.querySelector('.tl-layout:not(.tl-solo) > .tl-main'), rail = app.querySelector('.tl-layout > .tll');
    if (!main || !rail) return;
    var bar = document.getElementById('spBar');
    if (bar) main.appendChild(bar);
    var side = document.createElement('div');
    side.id = 'cfFeatSide'; side.className = 'cf-feat cf-feat-side';
    // only under the Standings table (Chris, Dec 10: the Leaders rail is too narrow for the odds
    // cards); Standings taller than the rail, every block stays full width, in order
    var host = main, other = rail;
    host.appendChild(side);
    var room = other.getBoundingClientRect().height + 60;
    [].slice.call(f.children).some(function(x) {
      side.appendChild(x);
      if (host.getBoundingClientRect().height > room) { f.insertBefore(x, f.firstChild); return true; }
      return false;
    });
    if (!side.children.length) side.parentNode.removeChild(side);
  }
  if (CFP && CF_WIDE) {
    var cfT = null, cfw = function() { clearTimeout(cfT); cfT = setTimeout(cfFeatPlace, 150); };
    if (CF_WIDE.addEventListener) CF_WIDE.addEventListener('change', cfw); else if (CF_WIDE.addListener) CF_WIDE.addListener(cfw);
    window.addEventListener('resize', cfw);
    window.addEventListener('load', cfw);
  }
  function cfIn(s) { return !!D.teams[s] && D.teams[s].conference === CFP; }
  // Conference: regular-season games between two of its teams; with Postseason picked (College
  // Baseball, Chris Dec 8) its postseason games between two of its teams (the conference tournament)
  function cfConfGame(g) {
    if (!cfIn(g.away) || !cfIn(g.home)) return false;
    if (SP.phase === 'post') return !!g.post;
    return !g.post && !/(Tournament|Championship) - /.test(g.note || '');
  }
  function cfScopeTest(g) { return CF_SCOPE === 'conf' ? cfConfGame(g) : CF_SCOPE === 'non' ? !cfConfGame(g) : true; }
  function cfScopeBar() {
    var box = document.getElementById('cfScope');
    if (!box) return;
    if (CF_SCOPE === null) {
      CF_SCOPE = 'all';   // every game first (Chris, Dec 24): the free table's numbers, the same as the Teams index
    }
    box.querySelectorAll('[data-cf-scope]').forEach(function(b) {
      b.setAttribute('aria-pressed', String(b.getAttribute('data-cf-scope') === CF_SCOPE));
      b.onclick = function() { CF_SCOPE = b.getAttribute('data-cf-scope'); tl.shown = TL_PAGE; cfScopeBar(); renderTeamsIndex(); };
    });
  }
  var TL_DRAW = null;
  function renderTeamsIndex() {
    if (!D.season) return;   // keep the plain list
    var byTeam = {};
    if (CFP) cfScopeBar();
    Object.keys(D.teams).forEach(function(s) { if (!CFP || cfIn(s)) byTeam[s] = teamGames(s).filter(function(g) { return g.state === 'final' && (!CFP || cfScopeTest(g)); }); });   // finals only (Chris, Dec 24), as the team pages count
    var playing = {};
    tmSlate().forEach(function(g) {
      if (g.state === 'postponed' || g.state === 'canceled') return;
      playing[g.away] = { g: g, opp: g.home, at: true };
      playing[g.home] = { g: g, opp: g.away, at: false };
    });
    var anyPlaying = Object.keys(playing).some(function(s) { return D.teams[s]; });
    var groups = tlGroups(), college = tlCollege(), nTeams = Object.keys(D.teams).length;
    if (tl.grp === '' && !tl.grpSet) { tl.grp = p4Default(); tl.grpSet = true; }
    if (!groups.some(function(x) { return x.v === tl.grp; })) tl.grp = '';
    var segs = tlSegs();
    if (!tl.seg) {   // opens on the free view (Chris, Dec 24); a ?seg= link wins
      var ask = seg(new URLSearchParams(location.search).get('seg'));
      tl.seg = periodFamily() ? 'first' : ask ? ask.key : TL_FREE[1] ? TL_FREE[0] : getSeg();
      if (TL_FREE[1] && !ask) { tl.k = TL_FREE[0]; tl.m = TL_FREE[1]; }
    }
    if (!window.__tlAccess) { window.__tlAccess = true; document.addEventListener('rtyb-access', function() { if (TL_DRAW) TL_DRAW(); }); }
    if (!segs.some(function(x) { return x.key === tl.seg; })) tl.seg = segs[0].key;
    var leadK = null, leadHtml = '';
    function draw() {
      var pills = tlPillsOf(tl.seg);
      if (!pills.some(function(x) { return x.k === tl.k; })) tl.k = pills[0].k;
      var p = tmPick(tl, pills), k = p.k, m = p.m;
      var grp = groups.filter(function(x) { return x.v === tl.grp; })[0];
      // filters and sorting run on every team; only the display is cut to TL_PAGE (college)
      var list = Object.keys(byTeam).filter(function(s) {
        var t = D.teams[s];
        if (tl.today && !playing[s]) return false;
        if (!CFP && !grp.test(s)) return false;
        return !tl.q || (t.name + ' ' + (t.code || '') + ' ' + (t.short || '')).toLowerCase().indexOf(tl.q) !== -1;
      }).map(function(s) {
        var a = tmAgg(s, k, m, tl.side, byTeam[s]);
        a.slug = s; a.name = tlName(s); a.l10 = tlL10(a.seq);
        a.u = a.priced ? a.units : null; a.l10v = a.l10.v; a.runV = a.run ? (a.run.r === 'W' ? a.run.n : a.run.r === 'L' ? -a.run.n : 0) : null;
        return a;
      });
      var key = { units: 'u', streak: 'runV', l10: 'l10v', pct: 'pct' }[tl.sortKey] || tl.sortKey, dir = tl.sortDir, open = tlOpen(k, m);
      if (open) { key = tl.fkey; dir = tl.fdir; }
      list.sort(function(a, b) {
        if (key === 'name') return a.name.localeCompare(b.name) * dir;
        var va = a[key], vb = b[key];
        if (va === vb || (va == null && vb == null)) return b.gp - a.gp || a.name.localeCompare(b.name);
        if (va == null) return 1;
        if (vb == null) return -1;
        return (va - vb) * dir;
      });
      var shown = college && !open ? list.slice(0, tl.shown) : list, nShown = college ? Math.min(tl.shown, list.length) : list.length;
      function today(r) { var pl = tl.today && playing[r.slug]; return pl ? '<span class="tl-game">' + esc(tlGameTxt(pl)) + '</span>' : ''; }
      function rowHtml(r) {
        return '<tr class="tl-row" data-href="' + teamUrl(r.slug) + '"><td class="team-cell"><span class="tl-team">' + badge(r.slug, 24) +
          '<span class="tl-nm"><a class="tl-name" href="' + teamUrl(r.slug) + '">' + esc(r.name) + '</a>' + today(r) + '</span></span></td>' +
          '<td class="num">' + tlRecTxt(r, m) + '</td><td class="num tl-l10">' + tlL10Txt(r.l10, m) + '</td>' +
          '<td class="num">' + tlStreak(r.run, m) + '</td><td class="num">' + tmUnits(r) + '</td></tr>';
      }
      // the free table: Team, record, rate; the same on phones. Past the first 50 the rows are in the page, behind More
      function fth(key2, label) {
        var on = tl.fkey === key2;
        return '<th class="' + (key2 === 'name' ? '' : 'num') + '" data-fsort="' + key2 + '" aria-sort="' + (on ? (tl.fdir < 0 ? 'descending' : 'ascending') : 'none') + '"><button type="button" class="tl-fbtn">' + label + '<span class="arrow">' + (on ? (tl.fdir < 0 ? '▼' : '▲') : '') + '</span></button></th>';
      }
      function freeHtml() {
        if (!list.length) return '<div class="st-card tl-card tl-free"><div class="empty-state">' + empty + '</div></div>';
        return '<div class="st-card tl-card tl-free"><table id="leagueTable" class="tl-table"><thead><tr>' + fth('name', 'Team') +
          fth('w', esc(tpName(p)) + ' <span class="tl-th2">(' + tpSides(m) + ')</span>') + fth('pct', TM_INFO[m].pct) + '</tr></thead><tbody>' + list.map(function(r, i) {
            var full = r.name, sh = shortName(r.slug);
            return '<tr class="tl-row" data-href="' + teamUrl(r.slug) + '"' + (i >= nShown ? ' hidden' : '') + '><td class="team-cell"><span class="tl-team">' + badge(r.slug, 24) +
              '<span class="tl-nm"><a class="tl-name" href="' + teamUrl(r.slug) + '">' + (full === sh ? esc(full) : '<span class="tn-full">' + esc(full) + '</span><span class="tn-short">' + esc(sh) + '</span>') + '</a></span></span></td>' +
              '<td class="num">' + tpRec(r, m) + '</td><td class="num">' + tmPct(r.pct) + '</td></tr>';
          }).join('') + '</tbody></table></div>';
      }
      function mobHtml(r) {
        return '<li><a class="tlm-row" href="' + teamUrl(r.slug) + '">' + badge(r.slug, 28) + '<span class="tlm-l"><span class="tlm-name">' + esc(shortName(r.slug)) + '</span>' +
          today(r) +
          '<span class="tlm-sub">' + (r.l10.n ? 'L10 ' + tlL10Txt(r.l10, m) + (r.run ? ' &middot; ' : '') : '') + (r.run ? tlStreak(r.run, m) : '') + '</span></span>' +
          '<span class="tlm-r"><span class="tlm-rec">' + tlRecTxt(r, m) + '</span>' + tmUnits(r) + '</span></a></li>';
      }
      var empty = tl.q ? 'No teams match &ldquo;' + esc(tl.q) + '&rdquo;.' : tl.today ? 'No teams playing today.' : 'No teams in ' + esc(CFP || grp.label) + '.';
      function th(key2, label) {
        var on = tl.sortKey === key2;
        return '<th class="' + (key2 === 'name' ? '' : 'num') + '" data-sort="' + key2 + '" aria-sort="' + (on ? (tl.sortDir < 0 ? 'descending' : 'ascending') : 'none') + '">' + label + '<span class="arrow">' + (on ? (tl.sortDir < 0 ? '▼' : '▲') : '') + '</span></th>';
      }
      function sidePill(v, label) { return '<button class="seg-btn" data-tl-side="' + v + '"' + (v === 'all' ? ' data-tl-free' : '') + ' aria-pressed="' + (tl.side === v) + '">' + label + '</button>'; }
      var more = CFP && !open ? '' : college && list.length > nShown ? '<div class="tl-more"><button class="seg-btn" id="tlMore" type="button">More</button>' +
        '<span class="tl-count">' + nShown + ' of ' + list.length + '</span></div>' : college && !CFP && list.length ? '<div class="tl-more"><span class="tl-count">' + list.length + ' of ' + list.length + '</span></div>' : '';
      // Leaders follow the group picked (College Baseball opens on the Power 4)
      // no Leaders on the Postseason view (College Baseball, Chris Dec 8: too few games a team)
      if (SP.phase === 'post') { leadK = null; leadHtml = ''; }
      else if (leadK !== tl.seg + '|' + tl.grp) {
        leadK = tl.seg + '|' + tl.grp;
        var lb = {};
        Object.keys(byTeam).forEach(function(s) { if (CFP || !grp || grp.test(s)) lb[s] = byTeam[s]; });
        leadHtml = tlLeaders(lb, k, pills);
      }
      // the free view's pills (config/access.json teams-pills): a guest's tap on any other opens Sign up free
      var freeSeg = TL_FREE[1] && !periodFamily() ? TL_FREE[0] : segs[0].key;
      var segRow = segs.length > 1 ? '<div class="seg-toggle" data-tl-segs>' + segs.map(function(x) {
        return '<button class="seg-btn" data-tl-seg="' + x.key + '"' + (x.key === freeSeg ? ' data-tl-free' : '') + ' aria-pressed="' + (x.key === tl.seg) + '">' + esc(x.label) + '</button>'; }).join('') + '</div>' : '';
      if (CFP) cfFeatPark();
      app.innerHTML = '<div id="teamView"><div class="controls tm-controls">' + segRow + '<div class="seg-toggle" id="tlPills">' + pills.map(function(x) {
        return '<button class="seg-btn" data-tm-pill="' + x.k + '|' + x.m + '"' + ((TL_FREE[1] ? x.k === TL_FREE[0] && x.m === TL_FREE[1] : x === pills[0]) ? ' data-tl-free' : '') + ' aria-pressed="' + (x.k === k && x.m === m) + '">' + esc(x.label) + '</button>'; }).join('') + '</div>' +
        '<div class="seg-toggle">' + sidePill('all', 'All') + sidePill('home', 'Home') + sidePill('away', 'Away') +
        (anyPlaying ? '<button class="seg-btn" id="tlToday" aria-pressed="' + tl.today + '">Today</button>' : '') + '</div>' +
        (groups.length > 1 && !CFP ? '<select class="tm-filter" id="tlGroup" aria-label="Filter teams">' + groups.map(function(x) {
          return '<option value="' + esc(x.v) + '"' + (x.v === tl.grp ? ' selected' : '') + '>' + esc(x.label) + '</option>'; }).join('') + '</select>' : '') +
        (college && !CFP ? '<input class="search-box" id="tlSearch" type="search" placeholder="Search ' + nTeams + ' teams" aria-label="Search teams" value="' + esc(tl.q) + '">' : '') + '</div>' +
        (CFP ? '' : p4Note(tl.grp)) +
        // guests (Chris, Dec 20): ChatGPT sends people here looking for one team; the list shows guests 5, so a box that
        // jumps straight to any team's page (team pages are open to everyone)
        '<div class="tl-find"><label for="tlFind">Find your team</label><input id="tlFind" type="search" list="tlFindList" autocomplete="off" placeholder="Type a team name"' +
        ' aria-label="Find your team"><datalist id="tlFindList">' + Object.keys(D.teams).filter(function(s) { return !CFP || cfIn(s); }).sort(function(a, b) {
          return tlName(a).localeCompare(tlName(b)); }).map(function(s) { return '<option value="' + esc(tlName(s)) + '"></option>'; }).join('') + '</datalist></div>' +
        '<div class="tl-layout' + (leadHtml ? '' : ' tl-solo') + '"><div class="tl-main">' +
        (open ? freeHtml() : '<div class="st-card tl-card tl-desk"><table id="leagueTable" class="tl-table"><thead><tr>' +
        th('name', 'Team') + th('pct', esc(tlHead(p)).replace(/ (\([^)]*\))$/, '<span class="tl-th2">$1</span>')) + th('l10', 'Last 10') + th('streak', 'Streak') + th('units', 'Units') +
        '</tr></thead><tbody data-pm-top="5" data-pm-what="Every team, every segment, sorted your way.">' + (shown.length ? shown.map(rowHtml).join('') : '<tr><td colspan="5"><div class="empty-state">' + empty + '</div></td></tr>') + '</tbody></table></div>' +
        '<div class="tl-mob"><div class="tl-mob-sort"><button type="button" class="tl-mob-dir" id="tlMobDir" title="' + (tl.sortDir < 0 ? 'Worst first' : 'Best first') + '">' + esc(tlHead(p)) +
        ' <span class="arrow">' + (tl.sortDir < 0 ? '▼' : '▲') + '</span></button></div>' +   // phones: tap to flip best / worst first (Chris, Dec 18)
        (shown.length ? '<ul class="tlm-list" data-pm-top="5" data-pm-what="Every team, every segment, sorted your way.">' + shown.map(mobHtml).join('') + '</ul>' : '<div class="empty-state">' + empty + '</div>') + '</div>') + more +
        (CFP ? '' : '<p class="tl-note">' + esc(anySeg(k).label) + ' &middot; ' + esc((SP.which === 'this' ? D.seasonLabel : (tpArchives().filter(function(a) { return a.key === SP.which; })[0] || {}).label) || D.seasonLabel || '') + ' season &middot; ' + (CFP ? esc({ conf: 'Conference games', all: 'All games', non: 'Non-conference games' }[CF_SCOPE] || '') + ' &middot; ' : '') + esc(tlNote(m)) +
        (open ? '.</p>' : ' &middot; Units: 1 unit a game at the closing price, only where prices were saved.</p>')) + '</div>' +
        leadHtml + '</div></div>';
      wireTmControls(app, tl, function() { tl.shown = TL_PAGE; draw(); });
      var tf = document.getElementById('tlFind');
      if (tf) {
        var tfGo = function() {
          var v = tf.value.trim().toLowerCase(); if (!v) return;
          var hit = Object.keys(D.teams).filter(function(s) { return tlName(s).toLowerCase() === v; })[0];
          if (hit && teamUrl(hit)) location.href = teamUrl(hit);
        };
        tf.addEventListener('change', tfGo);
        tf.addEventListener('keydown', function(e) { if (e.key === 'Enter') {
          tfGo();
          var v = tf.value.trim().toLowerCase(), part = Object.keys(D.teams).filter(function(s) { return tlName(s).toLowerCase().indexOf(v) !== -1; });
          if (part.length === 1 && teamUrl(part[0])) location.href = teamUrl(part[0]);
        } });
      }
      if (CFP) cfFeatPlace();
      app.querySelectorAll('[data-tl-seg]').forEach(function(b) { b.onclick = function() {
        tl.seg = b.getAttribute('data-tl-seg'); if (seg(tl.seg)) setSeg(tl.seg); tl.shown = TL_PAGE; draw(); }; });
      app.querySelectorAll('[data-tl-side]').forEach(function(b) { b.onclick = function() { tl.side = b.getAttribute('data-tl-side'); tl.shown = TL_PAGE; draw(); }; });
      var gs = document.getElementById('tlGroup');
      if (gs) gs.onchange = function() { tl.grp = gs.value; tl.shown = TL_PAGE; draw(); };
      var tb = document.getElementById('tlToday');
      if (tb) tb.onclick = function() { tl.today = !tl.today; tl.shown = TL_PAGE; draw(); };
      var mb = document.getElementById('tlMore');
      if (mb) mb.onclick = function() { tl.shown += TL_PAGE; draw(); };
      var md = document.getElementById('tlMobDir');
      if (md) md.onclick = function() { tl.sortDir *= -1; tl.shown = TL_PAGE; draw(); };
      app.querySelectorAll('th[data-sort]').forEach(function(h) {
        h.onclick = function() {
          var key2 = h.getAttribute('data-sort');
          if (tl.sortKey === key2) tl.sortDir *= -1; else { tl.sortKey = key2; tl.sortDir = key2 === 'name' ? 1 : -1; }
          tl.shown = TL_PAGE;
          draw();
        };
      });
      app.querySelectorAll('th[data-fsort]').forEach(function(h) {
        h.onclick = function() {
          var key2 = h.getAttribute('data-fsort');
          if (tl.fkey === key2) tl.fdir *= -1; else { tl.fkey = key2; tl.fdir = key2 === 'name' ? 1 : -1; }
          draw();
          var b = app.querySelector('th[data-fsort="' + key2 + '"] button'); if (b) b.focus({ preventScroll: true });
        };
      });
      app.querySelectorAll('tr[data-href]').forEach(function(tr) {
        tr.onclick = function(e) { if (!e.target.closest('a')) window.location.href = tr.getAttribute('data-href'); };
      });
      var q = document.getElementById('tlSearch');
      if (q) q.oninput = function() {
        tl.q = q.value.trim().toLowerCase(); tl.shown = TL_PAGE; var pos = q.selectionStart; draw();
        var q2 = document.getElementById('tlSearch'); q2.focus(); q2.setSelectionRange(pos, pos);
      };
    }
    TL_DRAW = draw;
    draw();
  }

  // ------------------------------------------------------------ team page
  // Chris's Team page spec (Nov 19), every sport, its own segment and
  // markets: Header (static) · Next game · Last game · Season markets ·
  // Current streaks · Game log · Home / Away · Situational results · Line
  // history · Results history. The build marks the sport's season state on
  // #sportApp (scripts/seasons.py): data-season "off" = between seasons
  // (Next game becomes "[YEAR] SEASON · FINAL", Current streaks the season's
  // longest, every stats section says "[YEAR] season · final"); "early" =
  // the first 21 days (each section gets This season / Last season).
  function tmSection(title, body, id, note) {
    return '<section class="tm-sec"' + (id ? ' id="' + id + '"' : '') + '><div class="tph"><h2 class="team-section-title">' + title + '</h2>' +
      (note || '') + tpSeasonToggle() + '</div>' + body + '</section>';
  }
  function scoreWord() { return D.sport === 'nhl' ? 'goals' : (D.sport === 'mlb' || D.sport === 'ncaabase') ? 'runs' : 'points'; }
  function num1(x) { var r = Math.round(x * 10) / 10; return String(r); }
  function signedLine(x) { var r = Math.round(x * 10) / 10; return (r > 0 ? '+' : '') + r; }
  function priceTxt(p) { return typeof p === 'number' ? (p > 0 ? '+' : '') + Math.round(p) : '-'; }
  function shortDate(g) { return g.start ? new Date(g.start).toLocaleDateString('en-US', { month: 'short', day: 'numeric', timeZone: 'America/New_York' }) : ''; }
  function numDate(g) { return g.start ? new Date(g.start).toLocaleDateString('en-US', { month: 'numeric', day: 'numeric', timeZone: 'America/New_York' }) : ''; }
  function wdDate(g) { return g.start ? new Date(g.start).toLocaleDateString('en-US', { weekday: 'short', month: 'short', day: 'numeric', timeZone: 'America/New_York' }) : ''; }
  function tmScore(g, k, slug) {
    var r = segRes(g, k);
    if (!r || !r.sc) return null;
    return g.home === slug ? r.sc[1] + '-' + r.sc[0] : r.sc[0] + '-' + r.sc[1];
  }
  // the segment the team's headline numbers use: MLB's First Five, else the first
  function tpSeg() { return D.sportType === 'baseball' ? 'f5' : D.segments[0].key; }
  // "1P ML", "1P Over 1.5", "F5 Run Line", "NRFI", "1Q Spread"
  function tpName(p) {
    if (p.m === 'per' || p.m === 'su') return segTag(p.k) + ' Result';
    if (D.sportType === 'baseball' && p.k !== 'game') return mktName(p.k, p.m);
    return segTag(p.k) + ' ' + mktName(p.k, p.m);
  }
  // the sides a record lists, first side = the %: "W-L-T", "O-U", "Y-N", "N-Y"
  function tpSides(m) { return { ml: tieSport() ? 'W-L-T' : 'W-L-P', ml3: 'Y-N', ats: 'W-L-P', total: 'O-U', btts: 'Y-N', rfi: 'N-Y', per: 'W-L-T', su: 'W-L-T', tt: 'O-U' }[m]; }
  // Home / Away and Situational headers: "1P ML (W-L-T)", "O/U 1.5 (O-U)", "BTTS (Y-N)", "1Q TOTAL (O-U)"
  function tpHead(p) {
    var n = tpName(p);
    return n + ' (' + tpSides(p.m) + ')';
  }
  function tpRec(a, m) { return !a.gp ? '-' : a.w + '-' + a.l + (m === 'ml' || m === 'ats' || m === 'per' || m === 'su' ? '-' + a.t : ''); }
  // what each market's % means (2-way ML leaves ties out; 3-way counts them)
  function tpNote(m) {
    return { ml: tieSport() ? 'ML: win % leaves ties out' : 'ML: win % leaves pushes out',
             ml3: 'Tie · 3-Way: how often the period ended tied (Yes-No); units at the 3-way Tie price', ats: (runWords() ? 'Run line' : D.sport === 'nhl' ? 'Puck line' : 'Spread') + ': pushes count in the record, not the %',
             total: D.sport === 'nhl' ? 'Over 1.5 can’t push' : 'Total: pushes leave the record and the %',
             btts: 'BTTS can’t push', rfi: 'NRFI can’t push', per: '2P / 3P: win % counts ties',
             tt: 'TT: the team’s own total (Over %); pushes leave the record and the %' }[m];
  }
  // every market, oldest-first games per team (the league's top 5 per market)
  var TP_TOP = {};
  function tpTop5(p) {
    var key = p.k + '|' + p.m;
    if (TP_TOP[key]) return TP_TOP[key];
    var by = {};
    allDates().forEach(function(d) { D.games[d].forEach(function(g) { if (g.state === 'final' && g.res) { (by[g.away] = by[g.away] || []).push(g); (by[g.home] = by[g.home] || []).push(g); } }); });
    var rows = Object.keys(by).filter(function(s) { return D.teams[s]; }).map(function(s) { return { s: s, a: tmAgg(s, p.k, p.m, 'all', by[s]) }; })
      .filter(function(x) { return x.a.pct != null && x.a.gp >= 5; });
    rows.sort(function(a, b) { return b.a.pct - a.a.pct; });
    var top = {};
    // a top 5 needs a league to rank: 10+ teams with 5+ games in the market
    if (rows.length >= 10) rows.slice(0, 5).forEach(function(x) { top[x.s] = 1; });
    return (TP_TOP[key] = top);
  }
  // one market's result for the team, as the Matchups cell shows it: the
  // outcome in the cell; w = the team's side happened (green), p = tie or
  // push (gold), n = their side didn't (gray). Game markets (O/U, BTTS,
  // NRFI) show what happened, in green.
  function tpResult(g, k, m, slug) {
    var b = tmBet(g, k, m, slug);
    if (!b) return null;
    var home = g.home === slug, me = tcode(slug), opp = tcode(home ? g.away : g.home), o = segOdds(g, k) || {};
    var cls = b.r === 'T' ? 'p' : b.r === 'W' ? 'w' : 'n', txt, short = null;
    if (m === 'ml' || m === 'ml3' || m === 'per' || m === 'su') txt = b.r === 'T' ? 'Tie' : b.r === 'W' ? me : opp;
    else if (m === 'ats') { var ln = ((o.ats || {})[home ? 'home' : 'away'] || {}).line; txt = me + (typeof ln === 'number' ? ' ' + signedLine(ln) : ''); short = typeof ln === 'number' ? signedLine(ln) : me; }
    // game markets: never win / loss; warm = Over, BTTS Yes, YRFI; cool = Under, No, NRFI
    else if (m === 'total') { txt = b.r === 'T' ? 'Push' : b.r === 'W' ? 'Over' : 'Under'; cls = b.r === 'T' ? 'p' : b.r === 'W' ? 'warm' : 'cool'; }
    else if (m === 'btts') { txt = b.r === 'W' ? 'Yes' : 'No'; cls = b.r === 'W' ? 'warm' : 'cool'; }
    else { txt = b.r === 'W' ? 'NRFI' : 'YRFI'; cls = b.r === 'W' ? 'cool' : 'warm'; }
    return { cls: cls, txt: txt, short: short };
  }
  function tpResCell(g, p, slug, label) {
    var x = tpResult(g, p.k, p.m, slug);
    return '<div class="tp-res">' + (label ? '<span class="tp-gl">' + esc(tpName(p)) + '</span>' : '') +
      '<span class="cell tp-rc' + (x ? ' tp-rc-' + x.cls : '') + '">' + (x ? '<span class="ob-ln">' + (x.short && !label ? '<span class="tn-full">' + esc(x.txt) + '</span><span class="tn-short">' + esc(x.short) + '</span>' : esc(x.txt)) + '</span>' : '<span class="mc-dash">-</span>') + '</span></div>';
  }
  // "Next game: @ TB, Thu" (the Situational toggle)
  function tpNextLabel(g, slug) {
    return 'Next game: ' + (g.home === slug ? 'vs ' : '@ ') + tcode(g.home === slug ? g.away : g.home) + ', ' +
      new Date(g.start).toLocaleDateString('en-US', { weekday: 'short', timeZone: 'America/New_York' });
  }
  // the season state from the build, and the early season's Last season data
  var TP = { state: app.getAttribute('data-season') || '', year: app.getAttribute('data-season-year') || '', opening: app.getAttribute('data-opening') || '',
             champ: app.getAttribute('data-champ') || '',
             which: 'this', cur: null, prev: null, prevTried: false, log: 5, sitK: null, haCol: 0, spPrev: null };
  // Season picker (Chris, Dec 6: three seasons kept): one bar at the top of
  // the team page, the current season and each archive (D.archives, newest
  // first: 'last', then 'old1'...); every section redraws from that season.
  function tpArchives() {
    var a = D.archives || (D.history ? [{ season: D.history.season, label: D.history.label, file: D.history.file || 'history.json' }] : []);
    return a.map(function(x, i) { return { key: i === 0 ? 'last' : 'old' + i, label: x.label, file: x.file || 'history.json' }; });
  }
  function tpSeasonToggle() { return ''; }   // per-section toggles gave way to the one bar (tpSeasonBar)
  function tpSeasonBar() {
    var arch = tpArchives();
    if (!arch.length) return '';
    var opts = [{ key: 'this', label: TP.year || D.seasonLabel || 'This season' }].concat(arch);
    return '<div class="seg-toggle tp-season tp-seasonbar" role="group" aria-label="Season">' + opts.map(function(o) {
      return '<button class="seg-btn" data-tp-season="' + o.key + '" aria-pressed="' + (TP.which === o.key) + '">' + esc(o.label) + '</button>';
    }).join('') + '</div>';
  }
  function tpFinalNote() { return TP.state === 'off' ? '<p class="tp-final">' + esc(TP.year || D.seasonLabel || '') + ' season &middot; final</p>' : ''; }

  function renderTeam() {
    // Last season of a moved franchise: the old team (its slug, name and code)
    var slug = TP.which !== 'this' && (D.formerSlugs || {})[TEAM] || TEAM;
    if (!TP.cur) TP.cur = D.games;
    var games = teamGames(slug);
    if (!games.length && TP.which === 'this') return;   // keep the server-rendered empty sections
    var finals = games.filter(function(g) { return g.state === 'final'; });
    var graded = finals.filter(function(g) { return g.res; });
    var off = TP.state === 'off';
    var next = off || TP.which !== 'this' ? null : games.filter(function(g) { return g.state === 'pre' || g.state === 'in'; })[0];
    var last = finals[finals.length - 1];
    var all = tmMarkets();
    D.segments.forEach(function(s) { all = withTT(all, s.key); });   // Home / Away, Longest Streaks: TT too
    var sname = function(s) { return esc(shortName(s)); };

    // NEXT GAME: title bar, both teams, venue + TV, the best price per market
    function nextHtml() {
      if (off) return '';   // between seasons: the one season card (marketsHtml)
      if (!next) return tmSection('Next Game', emptyNote('No upcoming game scheduled.'), 'tp-next');
      var g = next, day = gameDay(g);
      var when = day === todayET() ? 'Today' : wdDate(g);
      var where = [g.ven, (g.tv || []).join(', ')].filter(Boolean).map(esc).join(' &middot; ');
      var teams = '<div class="tp-teams">' + [g.away, g.home].map(function(s, i) {
        return (i ? '<span class="tp-at">@</span>' : '') + '<span class="tp-team">' + badge(s, 32) + teamLink(s, '<span class="tn-full">' + sname(s) + '</span><span class="tn-short">' + esc(tcode(s)) + '</span>') + '</span>';
      }).join('') + '</div>';
      var href = ROOT + SPORT_SLUG + '/odds/' + (D.schedule === 'week' && g.wk ? '?week=' + encodeURIComponent(g.wk) : '?date=' + day) + '#og-' + g.away + '-' + g.home;
      return tmSection('Next Game', '<div class="st-card tp-card"><div class="st-head"><h4>Next game &middot; ' + esc(when) + ' ' +
        esc(new Date(g.start).toLocaleTimeString('en-US', { hour: 'numeric', minute: '2-digit', timeZone: 'America/New_York' })) + ' ET</h4></div>' +
        '<div class="tp-ng">' + teams + (where ? '<p class="tp-where">' + where + '</p>' : '') + startersLine(g, true) + '</div>' +
        '<div id="tpOdds">' + oddsBlocks(g, null, null) + '</div>' +
        '<div class="fr-links">' + (h2hUrl(g.away, g.home) ? '<a class="mu-link" href="' + h2hUrl(g.away, g.home) + '">Matchup</a>' : '') +
        '<a class="fr-more" href="' + href + '">All odds for this game &rarr;</a></div></div>', 'tp-next');
    }
    // the team's side in a market: its own (ML, spread, 3-way), else the
    // side its season leans to (Over / Under, BTTS Yes / No, NRFI / YRFI).
    // The segment is at the row's left, so labels leave it out.
    function oddsSide(p) {
      var home = next.home === slug, side = home ? 'home' : 'away', mine = ' · ' + tcode(slug);
      if (p.m === 'ml3') return { key: 'draw', label: 'Tie · 3-Way' };
      if (p.m === 'tt') {   // the team's own total, the side its season leans to
        var ta = tmAgg(slug, p.k, 'tt', 'all', graded), tov = ta.pct == null || ta.pct >= 0.5;
        return { key: tov ? 'over' : 'under', team: side, label: 'TT ' + (tov ? 'Over' : 'Under') + mine };
      }
      if (p.m === 'ml' || p.m === 'ats') return { key: side, label: { ml: 'ML', ml3: 'Tie · 3-Way', ats: runWords() ? 'Run Line' : D.sport === 'nhl' ? 'Puck Line' : 'Spread' }[p.m] + mine };
      var first = p.k === 'game' ? gameOverLean() : (function(a) { return a.pct == null || a.pct >= 0.5; })(tmAgg(slug, p.k, p.m, 'all', graded));
      if (p.m === 'total') return { key: first ? 'over' : 'under', label: (first ? 'Over' : 'Under') + (D.sport === 'nhl' && p.k !== 'game' ? ' 1.5' : '') };
      if (p.m === 'btts') return { key: first ? 'yes' : 'no', label: 'BTTS ' + (first ? 'Yes' : 'No') };
      return { key: first ? 'nrfi' : 'yrfi', label: first ? 'NRFI' : 'YRFI' };
    }
    // the full game's total: the side the team's finals went to against the
    // closing full-game total (ESPN), else its first segment's lean
    function gameOverLean() {
      var o = 0, u = 0;
      finals.forEach(function(g) { if (typeof g.ft === 'number' && g.as != null && g.hs != null) { if (g.as + g.hs > g.ft) o++; else if (g.as + g.hs < g.ft) u++; } });
      if (o + u) return o >= u;
      var t = all.filter(function(p) { return p.m === 'total'; })[0], a = t ? tmAgg(slug, t.k, 'total', 'all', graded) : {};
      return a.pct == null || a.pct >= 0.5;
    }
    // the full-game line: the backfill's "game" segment once it's on the
    // game, else ESPN's closing line (fs = the home spread, ft, fml)
    function gameLine(g) {
      var o = (g.odds || {}).game;
      if (o) return o;
      o = {};
      if (g.fml && g.fml.away != null) o.ml = { away: g.fml.away, home: g.fml.home };
      if (typeof g.fs === 'number') o.ats = { away: { line: -g.fs, price: null }, home: { line: g.fs, price: null } };
      if (typeof g.ft === 'number') o.total = { line: g.ft, over: null, under: null };
      return Object.keys(o).length ? o : null;
    }
    // one market's block: its label, the book with the best price and the price.
    // The Game row of a game not started reads the Odds page's `full` block
    // (the full game's books and best price, live from both feeds)
    function oddsBlock(p, g, og, sources, gameOdds) {
      var s = oddsSide(p), mk = p.m === 'rfi' ? 'nrfi_yrfi' : p.m;
      og = p.k === 'game' ? (og && og.full) || null : og;
      var best = og ? pickedBest(og, p.k, mk, null, sources) : null;   // the visitor's books (the Books picker)
      var mine = p.k === 'game' ? (gameOdds || {})[p.m] : ((g.odds || {})[p.k] || {})[mk];
      if (p.m === 'tt' && p.k === 'game') mine = ((g.fo || {}).game || {}).tt;
      var o = best || mine, top = null, sub = null, line = null;
      if (o && p.m === 'tt') {
        var tq = o[s.team] || {};
        if (typeof tq.line === 'number' && tq[s.key] != null) { top = (s.key === 'over' ? 'o' : 'u') + num1(tq.line); sub = priceTxt(tq[s.key]); line = tq.line; }
        o = null;
      }
      if (o) {
        if (p.m === 'ats') { var a = o[s.key] || {}; if (typeof a.line === 'number') { top = signedLine(a.line); sub = a.price != null ? priceTxt(a.price) : null; line = a.line; } }
        else if (p.m === 'total') { if (o[s.key] != null || (p.k === 'game' && o.line != null)) { top = (s.key === 'over' ? 'o' : 'u') + (o.line != null ? num1(o.line) : ''); sub = o[s.key] != null ? priceTxt(o[s.key]) : null; line = o.line; } }
        else if (o[s.key] != null) top = priceTxt(o[s.key]);
      }
      var book = '';
      if (best && og && sources && top) {
        var price = p.m === 'tt' ? ((best[s.team] || {})[s.key]) : p.m === 'ats' ? (o[s.key] || {}).price : o[s.key], rows = (((og.books || {})[p.k] || {})[mk]) || {}, id = null;
        // sportsbooks, then exchanges, then the Consensus price (a market only it prices)
        ['book', 'exch', 'consensus'].forEach(function(pass) {
          Object.keys(rows).forEach(function(b) {
            if (id || (sources[b] || {}).nb || (b === 'consensus') !== (pass === 'consensus') || (MB && b !== 'consensus' && !mbPicked(b, null, sources))) return;
            if (pass !== 'consensus' && !!(sources[b] || {}).x !== (pass === 'exch')) return;
            var r = rows[b], v = r && r[s.key], vp = v && typeof v === 'object' ? v.price : v;
            if (p.m === 'tt') { var tv = r && r[s.team]; if (!tv || tv.line !== line || !tv[s.key] || tv[s.key].price !== price) return; id = b; return; }
            if (vp !== price) return;
            if (p.m === 'ats' && v.line !== line) return;
            if (p.m === 'total' && r.line !== line) return;
            id = b;
          });
        });
        var src = id ? sources[id] || {} : null;
        if (src) book = src.logo ? '<img class="sl-book" src="' + ROOT + esc(src.logo) + '" alt="' + esc(src.name || id) + '" title="' + esc(src.name || id) + '" loading="lazy">' : '<span class="sl-bname">' + esc(src.name || id) + '</span>';
      }
      // ESPN's full-game line is DraftKings' close
      if (p.k === 'game' && top && !best && !(g.odds || {}).game && sources && sources['1']) {
        var dk = sources['1'];
        book = dk.logo ? '<img class="sl-book" src="' + ROOT + esc(dk.logo) + '" alt="' + esc(dk.name) + '" title="' + esc(dk.name) + '" loading="lazy">' : '<span class="sl-bname">' + esc(dk.name) + '</span>';
      }
      var cell = top ? '<span class="cell tp-best"><span class="ob-ln">' + esc(top) + '</span>' + (sub ? '<span class="ob-pr">' + esc(sub) + '</span>' : '') + '</span>'
        : '<span class="cell"><span class="mc-dash">-</span></span>';
      return { top: !!top, html: '<div class="tp-ob"><span class="tp-gl">' + esc(s.label) + '</span><span class="tp-ob-row"><span class="tp-book">' + book + '</span>' + cell + '</span></div>' };
    }
    // a row per segment (its label at the left, its markets as columns),
    // then the full game; every row has the same columns so they line up.
    // A market with no line is left out, and a row with none at all
    function oddsBlocks(g, og, sources) {
      var rows = D.segments.filter(function(sg) { return tmMarkets(sg.key).length; }).map(function(sg) {
        return { label: sg.key === '1i' ? '1st Inning' : sg.key === 'f5' ? 'F5' : sg.tag, ps: withTT(tmMarkets(sg.key), sg.key) };
      });
      var shown = function(bs) { return bs.filter(function(b) { return b.top; }).map(function(b) { return b.html; }); };
      var segHtml = rows.map(function(r) {
        return { label: r.label, blocks: shown(r.ps.map(function(p) { return oddsBlock(p, g, og, sources); })) };
      }).filter(function(r) { return r.blocks.length; });
      var gl = gameLine(g) || (og && og.full ? {} : null);
      if (gl) {
        // the full game's markets: NHL and MLB moneyline, puck / run line, total;
        // the spread sports in their segments' order
        var order = D.sport === 'nhl' || D.sportType === 'baseball' ? ['ml', 'ats', 'total'] : rows[0].ps.map(function(p) { return p.m; }).filter(function(m) { return m === 'ml' || m === 'ats' || m === 'total'; });
        if (ttOn('game')) order = order.concat(['tt']);
        var gb = shown(order.map(function(m) { return oddsBlock({ k: 'game', m: m }, g, og, sources, gl); }));
        if (gb.length) segHtml.push({ label: 'Game', blocks: gb });
      }
      if (!segHtml.length) return '<p class="tp-none">Lines not posted yet.</p>';
      var n = Math.max.apply(null, segHtml.map(function(r) { return r.blocks.length; }));
      return '<div class="tp-odds' + (n > 3 ? ' tp-n4' : '') + '" style="--n:' + n + '">' + segHtml.map(function(r) {
        while (r.blocks.length < n) r.blocks.push('<div class="tp-ob tp-ob-empty" aria-hidden="true"></div>');
        return '<div class="tp-orow"><span class="tp-oseg">' + esc(r.label) + '</span><div class="tp-ocols">' + r.blocks.join('') + '</div></div>';
      }).join('') + '</div>';
    }
    function loadOdds() {
      if (!next) return;
      var day = gameDay(next);
      Promise.all([fetch(dataUrl(SPORT_SLUG + '/odds.json')).then(function(r) { return r.ok ? r.json() : {}; }),
                   fetch(dataUrl(SPORT_SLUG + '/odds/' + day + '.json')).then(function(r) { return r.ok ? r.json() : { games: [] }; })]).then(function(x) {
        var og = (x[1].games || []).filter(function(o) { return o.away === next.away && o.home === next.home; })[0], box = document.getElementById('tpOdds');
        if (box) box.innerHTML = oddsBlocks(next, og || null, x[0].sources || {});   // the sources name the Game row's book too
      }).catch(function() {});
    }
    // between seasons: one section, "[YEAR] SEASON MARKETS · FINAL"; its title
    // bar has the champion's trophy on the left (the title winner only) and
    // "NEXT SEASON STARTS · MAR 24 · 125 DAYS" (or "· DATE TBA") on the right
    function finalHtml() {
      var right = 'Next season starts &middot; ';
      if (TP.opening) {
        var d = new Date(TP.opening + 'T12:00:00Z'), n = Math.max(0, Math.round((d - new Date(todayET() + 'T12:00:00Z')) / 864e5));
        right += d.toLocaleDateString('en-US', { month: 'short', day: 'numeric', timeZone: 'UTC' }) + ' &middot; ' + n + ' day' + (n === 1 ? '' : 's');
      } else right += 'date TBA';
      var champ = TP.champ ? '<span aria-hidden="true">\uD83C\uDFC6</span> ' + esc(TP.champ) : '';
      return tmSection(esc(TP.year || D.seasonLabel || '') + ' Season Markets &middot; Final', '<div class="st-card tp-card"><div class="st-head tp-split"><h4>' + champ +
        '</h4><span class="tp-hr">' + right + '</span></div>' + marketCards() + '</div>', 'tpMarkets');
    }
    // LAST GAME: the header row (both logos, names on desktop / codes on
    // phones, the final score: "76ers 121 @ Magic 116 · Final"), then
    // desktop: a row per segment, the segment and its score at the left
    // ("1P 0-0", "1Q BOS 30-24"), then every market with every side, the
    // closing price under the line; phones: only the side that settled each
    // bet, its market label above it (NHL a 2 x 2 grid; the rest a column
    // per segment).
    function lastHtml() {
      if (!last) return tmSection('Last Game', emptyNote('No games played yet.'));
      var g = last, fin = g.as != null && g.hs != null;
      var title = 'Last game &middot; ' + esc(wdDate(g));
      if (g.post && g.note) title = esc(String(g.note).replace(/\s*-\s*/, ' ')) + ' &middot; ' + esc(shortDate(g));
      var ot = g.ot ? ' ' + esc(g.ot) : '';
      var teams = '<div class="tp-teams tp-lg-teams">' + [g.away, g.home].map(function(s, i) {
        return (i ? '<span class="tp-at">@</span>' : '') + '<span class="tp-team">' + badge(s, 32) + teamLink(s, '<span class="tn-full">' + sname(s) + '</span><span class="tn-short">' + esc(tcode(s)) + '</span>') +
          (fin ? ' <span class="tp-lg-pts">' + (i ? g.hs : g.as) + '</span>' : '') + '</span>';
      }).join('') + (fin ? '<span class="tp-at">&middot; Final' + ot + '</span>' : '') + '</div>';
      var segs = D.segments.filter(function(sg) { return tmMarkets(sg.key).length; });
      // the segment and its score, the leader first ("LAL 34-29"); a tie "Tied 28-28"
      function segHead(sg) {
        var r = (g.res || {})[sg.key], lbl = sg.key === '1i' ? '1st Inning' : sg.tag;
        if (!r || !r.sc) return { k: lbl, sc: '-' };
        var a = r.sc[0], h = r.sc[1];
        return { k: lbl, sc: a === h ? 'Tied ' + a + '-' + h : tcode(a > h ? g.away : g.home) + ' ' + Math.max(a, h) + '-' + Math.min(a, h) };
      }
      // phones: the segment's whole name ("1st Quarter", "First Five"), never cut
      function segName(sg) { return sg.key === 'f5' ? 'First Five' : sg.label; }
      var desk = segs.map(function(sg) {
        var h = segHead(sg);
        return '<div class="tp-lg-row"><div class="tp-lg-seg"><span class="tp-gl">' + esc(h.k) + '</span><span class="tp-lg-sc">' + esc(h.sc) + '</span></div>' +
          '<div class="tp-lg-mks">' + withTT(tmMarkets(sg.key), sg.key).map(function(p) {
            var sides = lastSides(g, p);
            return '<div class="tp-lg-mk"><span class="tp-gl">' + esc(lastLabel(p)) + '</span><div class="tp-lg-sides tp-lg-n' + sides.length + '">' +
              sides.map(lastSideCell).join('') + '</div></div>';
          }).join('') + '</div></div>';
      }).join('');
      // phones: the settled side of each bet
      function settled(p) {
        var x = settledSide(lastSides(g, p));
        return '<div class="tp-res"><span class="tp-gl">' + esc(lastLabel(p)) + '</span>' + (x ? lastSideCell(x) : '<span class="cell"><span class="mc-dash">-</span></span>') + '</div>';
      }
      var phone;
      if (D.sport === 'nhl') {
        var h0 = segHead(segs[0]);
        phone = '<div class="tp-lgp-col"><div class="tp-lg-seg"><span class="tp-gl">' + esc(segName(segs[0])) + '</span><span class="tp-lg-sc">' + esc(h0.sc) + '</span></div>' +
          '<div class="tp-lgp-grid">' + withTT(tmMarkets(segs[0].key), segs[0].key).map(settled).join('') + '</div></div>';
      } else {
        phone = segs.map(function(sg) {
          var h = segHead(sg);
          return '<div class="tp-lgp-col"><div class="tp-lg-seg"><span class="tp-gl">' + esc(segName(sg)) + '</span><span class="tp-lg-sc">' + esc(h.sc) + '</span></div>' +
            withTT(tmMarkets(sg.key), sg.key).map(settled).join('') + '</div>';
        }).join('');
      }
      return tmSection('Last Game', '<div class="st-card tp-card"><div class="st-head"><h4>' + title + '</h4></div>' + teams +
        '<div class="tp-lgd">' + desk + '</div><div class="tp-lgp tp-lgp-' + (D.sport === 'nhl' ? 1 : segs.length) + '">' + phone + '</div></div>');
    }
    // the market's label, as the Next Game card names it: "1P ML", "1P O/U 1.5",
    // "1P BTTS", "1P 3-Way"; spread sports "Spread", "Total", "ML" (the
    // segment is at the row's left); MLB "NRFI / YRFI", "F5 ML", "F5 Run Line", "F5 Total"
    function lastLabel(p) {
      if (p.m === 'tt') return (D.sportType === 'baseball' && p.k !== 'game' ? 'F5 ' : D.sport === 'nhl' && p.k !== 'game' ? seg(p.k).tag + ' ' : '') + 'Team Total';
      if (D.sportType === 'baseball') return { rfi: 'NRFI / YRFI', ml: 'F5 ML', ats: 'F5 Run Line', total: 'F5 Total' }[p.m];
      if (D.sport === 'nhl') return seg(p.k).tag + ' ' + { ml: 'ML', ml3: 'Tie · 3-Way', total: 'O/U 1.5', btts: 'BTTS' }[p.m];
      return { ml: 'ML', ats: spreadWord(), total: 'Total', btts: 'BTTS' }[p.m];
    }
    // every side of a market in the last game: the line, its closing price
    // ("-" when none was saved) and how it settled: w won, n lost (dimmed),
    // p push; Total / BTTS / NRFI-YRFI warm or cool for the side that happened
    function lastSides(g, p, bare) {
      var r = segRes(g, p.k) || {}, o = segOdds(g, p.k) || {}, home = g.home === slug;
      if (!r.sc || r.na) r = {};   // not graded: the lines only
      var us = home ? 'home' : 'away', them = home ? 'away' : 'home';
      function sideRes(x, side) {   // a result read from the away side, for `side`
        if (!x || x === 'NA') return null;
        if (x === 'P' || x === 'T') return 'p';
        return (side === 'away') === (x === 'W') ? 'w' : 'n';
      }
      if (p.m === 'ml') {
        return [us, them].map(function(sd) { return { ln: tcode(g[sd]), pr: (o.ml || {})[sd], cls: sideRes(r.su, sd), mine: sd === us }; });
      }
      if (p.m === 'ats') {
        return [us, them].map(function(sd) {
          var a = (o.ats || {})[sd] || {};
          return { ln: tcode(g[sd]) + (typeof a.line === 'number' ? ' ' + signedLine(a.line) : ''), pr: a.price, cls: sideRes(r.ats, sd), mine: sd === us };
        });
      }
      if (p.m === 'ml3') {
        var su = r.su && r.su !== 'NA' ? r.su : null;
        return [[us, tcode(g[us])], ['draw', 'Tie'], [them, tcode(g[them])]].map(function(x) {
          var won = !su ? null : su === 'T' ? x[0] === 'draw' : x[0] !== 'draw' && (x[0] === 'away') === (su === 'W');
          return { ln: x[1], pr: (o.ml3 || {})[x[0]], cls: won == null ? null : won ? 'w' : 'n', mine: x[0] === us };
        });
      }
      if (p.m === 'total') {
        var t = o.total || {}, ln = bare ? '' : typeof t.line === 'number' ? ' ' + num1(t.line) : D.sport === 'nhl' ? ' 1.5' : '';
        return [['over', 'O', 'O', 'warm'], ['under', 'U', 'U', 'cool']].map(function(x) {
          var c = !r.tot || r.tot === 'NA' ? null : r.tot === 'P' ? 'p' : r.tot === x[2] ? x[3] : 'n';
          return { ln: x[1] + ln, pr: t[x[0]], cls: c };
        });
      }
      if (p.m === 'tt') {   // the team's own total: Over warm, Under cool, as Total
        var ti = home ? 1 : 0, tl = ((o.tt || {})[us]) || {}, tr = (r.tt || [])[ti];
        var tln = typeof tl.line === 'number' ? ' ' + num1(tl.line) : '';
        return [['over', 'O', 'O', 'warm'], ['under', 'U', 'U', 'cool']].map(function(x) {
          var c = !tr || tr === 'NA' ? null : tr === 'P' ? 'p' : tr === x[2] ? x[3] : 'n';
          return { ln: x[1] + tln, pr: tl[x[0]], cls: c, mine: true };
        });
      }
      if (p.m === 'btts') {
        return [['yes', 'Yes', 'Y', 'warm'], ['no', 'No', 'N', 'cool']].map(function(x) {
          return { ln: x[1], pr: (o.btts || {})[x[0]], cls: r.btts === 'Y' || r.btts === 'N' ? (r.btts === x[2] ? x[3] : 'n') : null };
        });
      }
      return [['nrfi', 'NRFI', 'N', 'cool'], ['yrfi', 'YRFI', 'Y', 'warm']].map(function(x) {
        return { ln: x[1], pr: (o.nrfi_yrfi || {})[x[0]], cls: r.rfi === 'Y' || r.rfi === 'N' ? (r.rfi === x[2] ? x[3] : 'n') : null };
      });
    }
    // the side that settled a bet: the winner (or what happened); a push, our side
    function settledSide(sides) {
      var won = sides.filter(function(x) { return x.cls === 'w' || x.cls === 'warm' || x.cls === 'cool'; })[0];
      var push = sides.filter(function(x) { return x.cls === 'p'; });
      return won || push.filter(function(x) { return x.mine; })[0] || push[0] || null;
    }
    function lastSideCell(x) {
      return '<span class="cell tp-rc' + (x.cls ? ' tp-rc-' + x.cls : '') + '"><span class="ob-ln">' + esc(x.ln) + '</span><span class="ob-pr">' +
        (typeof x.pr === 'number' ? esc(priceTxt(x.pr)) : '-') + '</span></span>';
    }
    // SEASON MARKETS: a row per segment, its label at the left (as the Next
    // Game card), one card per market (green border: top 5 in the league);
    // phones: each row stacks as its own group. Under the first segments,
    // the Full Run's rows in the Premium style (frMarkets).
    function marketCards() {
      var notes = [], fr = frRows();
      var rows = D.segments.filter(function(sg) { return tmMarkets(sg.key).length; }).map(function(sg) {
        return { label: sg.key === '1i' ? '1st Inning' : sg.key === 'f5' ? 'F5' : sg.tag, ps: withTT(tmMarkets(sg.key), sg.key) };
      }).concat(fr);
      var n = Math.max.apply(null, rows.map(function(r) { return r.ps.length; }));
      var html = rows.map(function(r) {
        var cards = r.ps.map(function(p) {
          if (p.m === 'gpg') return gpgCard(p);
          var a = tmAgg(slug, p.k, p.m, 'all', graded), top = a.gp && p.m !== 'per' && p.m !== 'su' && tpTop5(p)[slug];
          var nt = tpNote(p.m);
          if (nt && notes.indexOf(nt) === -1) notes.push(nt);
          return '<div class="tp-mk' + (top ? ' tp-top' : '') + '"><span class="tp-gl">' + esc(tpMkName(p)) + '</span><span class="tp-big">' + tmPct(a.pct) + '</span>' +
            '<span class="tp-rec">' + tpRec(a, p.m) + '</span>' + (p.m === 'ml' || p.m === 'ml3' || p.m === 'ats' || a.priced ? tmUnits(a) : '') + '</div>';
        });
        while (cards.length < n) cards.push('<div class="tp-mk-empty" aria-hidden="true"></div>');
        return '<div class="tp-mrow' + (r.fr ? ' fr-row' : '') + '"><span class="tp-oseg">' + esc(r.label) + '' + '</span>' +
          '<div class="tp-mks">' + cards.join('') + (r.note ? '<p class="fr-note">' + esc(r.note) + '</p>' : '') + '</div></div>';
      });
      // PREMIUM.fullRun on: free visitors see the first Full Run row, the rest blurred
      html = lockFrom(html, rows.length - fr.length + 1, 'fullRun');
      return '<div class="tp-mrows' + (n > 3 ? ' tp-n4' : '') + '" style="--n:' + n + '">' + html + '</div><p class="tp-foot">' + esc(notes.join(' · ')) + '. Green border: top 5 in ' + esc(leagueIn()) + '.</p>';
    }
    // the Full Run rows: 2nd Half (NHL 2nd and 3rd Period), then the Full
    // Game. A 2nd Half with fewer than FR_MIN graded games for a market
    // shows only won / lost the 2H until the lines backfill fills it.
    function frRows() {
      return (D.fullRun || []).map(function(sg) {
        var ps = frMarkets(sg.key), note = null;
        if (sg.key === '2h' && ps.some(function(p) { return tmAgg(slug, p.k, p.m, 'all', graded).gp < FR_MIN; })) {
          ps = [{ k: '2h', m: 'su' }];
          note = 'Lines from Nov 22';
        }
        if (sg.key === 'game') ps = withTT(ps, 'game');
        return { label: sg.tag, ps: ps, fr: 1, note: note };
      });
    }
    // NHL periods: goals per game, the team's then the opponent's
    function gpgCard(p) {
      var f = 0, a = 0, n = 0;
      graded.forEach(function(g) {
        var r = segRes(g, p.k);
        if (!r || !r.sc) return;
        var home = g.home === slug;
        f += r.sc[home ? 1 : 0]; a += r.sc[home ? 0 : 1]; n++;
      });
      return '<div class="tp-mk"><span class="tp-gl">Goals per game</span><span class="tp-big">' + (n ? (f / n).toFixed(1) : '-') + '</span>' +
        '<span class="tp-rec">' + (n ? 'Allowed ' + (a / n).toFixed(1) : '-') + '</span></div>';
    }
    // a market's name inside its segment's row: "ML", "Over 1.5", "Run Line",
    // "NRFI"; the total box is the Over rate, so it says Over
    function tpMkName(p) {
      if (p.m === 'per' || p.m === 'su') return 'Won the ' + segTag(p.k);
      if (D.sportType === 'baseball') return { rfi: 'NRFI', ml: 'ML', ats: 'Run Line', total: 'Over', tt: 'TT Over' }[p.m];
      if (p.m === 'tt') return 'TT Over';
      return { ml: 'ML', ml3: 'Tie · 3-Way', ats: spreadWord(), total: D.sport === 'nhl' && p.k === '1p' ? 'Over 1.5' : 'Over', btts: 'BTTS' }[p.m];
    }
    function marketsHtml() { return off ? finalHtml() : tmSection('Season Markets', marketCards(), 'tpMarkets', tpFinalNote()); }
    // BY STARTING PITCHER / GOALIE: a row per starter with 3+ starts for this
    // team, most starts first (this season only; Chris, Nov 28: no tag on the
    // next game's starter, no last season rows)
    var SP_MIN = 3;
    function startersHtml() {
      if (!hasStarters()) return '';
      var rows = starterRows(slug, graded, SP_MIN);
      var mlb = D.sportType === 'baseball', title = mlb ? 'By Starting Pitcher' : 'By Starting Goalie';
      if (!rows.length) return tmSection(title, '<p class="tp-none">No ' + (mlb ? 'pitcher' : 'goalie') + ' with ' + SP_MIN + '+ starts yet.</p>', 'tpStarters', tpFinalNote());
      function ou(m, k) { return function(gs) { var a = tmAgg(slug, k, m, 'all', gs); return a.gp ? a.w + '-' + a.l : '-'; }; }
      var cols = mlb ? [['NRFI %', starterCell(slug, '1i', 'rfi')], ['F5 ML %', starterCell(slug, 'f5', 'ml', true)],
                        ['F5 Run Line %', starterCell(slug, 'f5', 'ats', true)], ['F5 O/U (O-U)', ou('total', 'f5')]]
        : [['1P ML % (W-L-T)', starterCell(slug, '1p', 'ml')], ['O/U 1.5 (O-U)', ou('total', '1p')], ['BTTS (Y-N)', ou('btts', '1p')],
           ['1P goals allowed', function(gs) {
             var n = 0, ga = 0;
             gs.forEach(function(g) { var r = segRes(g, '1p'); if (r && r.sc) { ga += r.sc[g.home === slug ? 0 : 1]; n++; } });
             return n ? (ga / n).toFixed(2) : '-';
           }]];
      return tmSection(title, '<div class="st-card tp-card">' + starterList(rows, cols) + '</div>', 'tpStarters', tpFinalNote());
    }
    // CURRENT STREAKS: chips, 3+ only; between seasons, the season's longest per market
    function streakText(m, kind, k) {
      var tag = D.sportType === 'baseball' ? (m === 'rfi' ? '' : 'F5 ') : seg(k).tag + ' ';
      if (m === 'ml') return tag + (kind === 'W' ? 'Win' : 'Loss');
      if (m === 'ats') return tag + atsWord() + ' ' + (kind === 'W' ? 'Win' : 'Loss');
      if (m === 'total') return tag + (kind === 'O' ? 'Over' : 'Under') + (D.sport === 'nhl' ? ' 1.5' : '');
      if (m === 'btts') return 'BTTS ' + (kind === 'Y' ? 'Yes' : 'No');
      if (m === 'tt') return tag + 'TT ' + (kind === 'O' ? 'Over' : 'Under');
      return kind === 'Y' ? 'YRFI' : 'NRFI';
    }
    function chip(n, m, kind, k, dates) {
      return '<div class="tp-chip"><span class="tp-cn ' + heatCls(n) + '">' + n + '</span><span class="tp-ct">' + lineAbbr(esc(streakText(m, kind, k))) + ' &middot; ' + n + ' straight' +
        (dates ? '<small>' + dates + '</small>' : '') + '</span></div>';
    }
    function eachSeq(fn) {
      D.segments.forEach(function(s) {
        var seqs = teamSeqs('9999-12-31', s.key), done = {};
        withTT(tmMarkets(s.key), s.key).forEach(function(p) {
          var m = p.m === 'ml3' ? 'ml' : p.m;
          if (done[m] || !HIT[m]) return;
          done[m] = 1;
          fn(((seqs[slug] || {})[m]) || [], m, s.key);
        });
      });
    }
    function streaksHtml() {
      var rows = [];
      if (off) {
        // the longest run of either side in each market, with its dates
        var seen = {};
        all.forEach(function(p) {
          var m = p.m === 'ml3' ? 'ml' : p.m;
          if (seen[p.k + m]) return;
          seen[p.k + m] = 1;
          var best = null, cur = null;
          graded.forEach(function(g) {
            var b = tmBet(g, p.k, m, slug);
            if (!b) return;
            if (b.r === 'T') { cur = null; return; }
            cur = cur && cur.r === b.r ? { r: b.r, n: cur.n + 1, a: cur.a, b: g } : { r: b.r, n: 1, a: g, b: g };
            if (!best || cur.n > best.n) best = cur;
          });
          if (!best || best.n < 2) return;
          var kind = best.r === 'W' ? HIT[m] : MISS[m];
          if (m === 'rfi') kind = best.r === 'W' ? 'N' : 'Y';   // tmBet: W = NRFI
          rows.push({ n: best.n, html: chip(best.n, m, kind, p.k, esc(shortDate(best.a)) + ' - ' + esc(shortDate(best.b))) });
        });
        rows.sort(function(a, b) { return b.n - a.n; });
        return tmSection('Longest Streaks of ' + esc(TP.year || D.seasonLabel || ''), rows.length ? '<div class="tp-chips">' + rows.map(function(r) { return r.html; }).join('') + '</div>' :
          '<p class="tp-none">No streaks of 2 or more.</p>');
      }
      eachSeq(function(seq, m, k) {
        var st = streakOf(seq);
        if (st && st.n >= 3) rows.push({ n: st.n, html: chip(st.n, m, st.kind, k) });
      });
      rows.sort(function(a, b) { return b.n - a.n; });
      return tmSection('Current Streaks', rows.length ? '<div class="tp-chips">' + rows.map(function(r) { return r.html; }).join('') + '</div>' :
        '<p class="tp-none">No active streaks of 3 or more.</p>');
    }
    // GAME LOG: Date · Opponent · segment score · a result cell per market ·
    // Final; a pill per segment, the Full Run's last (gold dot; a lock while
    // PREMIUM.fullRun keeps them from free visitors)
    function logHtml() {
      var segs = D.segments.filter(function(s) { return tmMarkets(s.key).length; }).concat(D.fullRun || []);
      var k = tm.logK && anySeg(tm.logK) ? tm.logK : segs[0].key;
      var ms = withTT(frSeg(k) ? (k === '2p' || k === '3p' ? [{ k: k, m: 'per' }] : frMarkets(k)) : tmMarkets(k), k), sk = k;
      var locked = !!frSeg(k) && premiumLocked('fullRun');
      // only games with a saved line for the segment (CLAUDE.md); the NHL
      // periods have no lines, and the 2nd Half keeps every game while its
      // row still shows only won / lost the 2H (frRows)
      var all = k === '2p' || k === '3p' || k === '2h' && frMarkets('2h').some(function(p) { return tmAgg(slug, p.k, p.m, 'all', graded).gp < FR_MIN; });
      var list = finals.filter(function(g) { return all || segLined(g, k); }).reverse(), shown = list.slice(0, TP.log);
      var rows = shown.map(function(g) {
        var home = g.home === slug, opp = home ? g.away : g.home;
        var fin = g.as != null && g.hs != null ? (home ? g.hs + '-' + g.as : g.as + '-' + g.hs) + (g.ot ? ' ' + esc(g.ot) : '') : '-';
        var oppHtml = '<span class="tp-vs">' + (home ? 'vs' : '@') + '</span>' + badge(opp, 20) + '<span class="tp-oc">' + esc(tcode(opp)) + '</span>';
        // no "Head to head" / "H2H" link after the opponent (Chris, Nov 27)
        return '<tr><td class="tp-d"><span class="tn-full">' + esc(shortDate(g)) + '</span><span class="tn-short">' + esc(numDate(g)) + '</span></td><td class="tp-o">' + (teamUrl(opp) ? '<a href="' + teamUrl(opp) + '">' + oppHtml + '</a>' : oppHtml) + '</td>' +
          '<td class="num tp-sc">' + (tmScore(g, sk, slug) || '-') + '</td>' + ms.map(function(p) { return '<td class="tp-lc">' + logCell(g, p) + '</td>'; }).join('') +
          '<td class="num tp-fin">' + fin + '</td></tr>';
      }).join('');
      var more = list.length > shown.length ? '<button class="seg-btn tp-more" id="tpLogMore" type="button">' + 'More' + '</button>' : '';
      var segBtns = segs.length > 1 ? '<div class="seg-toggle" id="tmLogSeg">' + segs.map(function(s) { return segPill(s, s.key === k, !!frSeg(s.key), 'data-log-seg'); }).join('') + '</div>' : '';
      var head = '<tr><th>Date</th><th>Opp</th><th class="num tp-sc">' + esc(sk === '1i' ? '1st' : segTag(sk)) + '</th>' + ms.map(function(p) {
        var short = mktShort(p.k, p.m), full = tpName(p);
        return '<th class="tp-lc"><span class="tn-full">' + esc(full) + '</span><span class="tn-short">' + esc(short) + '</span></th>'; }).join('') +
        '<th class="num tp-fin">Final</th></tr>';
      var table = lockFrom(['<div class="st-card tp-card tp-log"><table class="tp-table"><thead>' + head + '</thead><tbody>' + rows + '</tbody></table></div>'], locked ? 0 : 1, 'fullRun');
      return tmSection('Game Log', segBtns + (list.length ? table + (locked ? '' : more)
        : emptyNote(finals.length ? 'No games with a ' + segTag(k) + ' line yet.' : 'No games played yet.')), 'tmLog', tpFinalNote());
    }
    // a game log cell: ML, 3-way and spread / run line show the page team's
    // own side and price, graded from its side; Total, BTTS and NRFI the side
    // that happened. No saved price: "-" in a plain cell, never a result color
    function logCell(g, p) {
      if (p.m === 'per') return tpResCell(g, p, slug, false);
      var sides = lastSides(g, p, D.sport === 'nhl');
      var x = p.m === 'ml3' ? sides.filter(function(y) { return y.ln === 'Tie'; })[0] : p.m === 'ml' || p.m === 'ats' ? sides.filter(function(y) { return y.mine; })[0] : settledSide(sides);
      return '<div class="tp-res">' + (x && x.cls && typeof x.pr === 'number' ? lastSideCell(x) : '<span class="cell tp-rc"><span class="mc-dash">-</span></span>') + '</div>';
    }
    // HOME / AWAY: desktop every market side by side; phones one market (pills)
    function homeAwayHtml() {
      var cols = all;
      if (TP.haCol >= cols.length) TP.haCol = 0;
      function cellOf(p, side) {
        var a = tmAgg(slug, p.k, p.m, side, graded);
        if (!a.gp) return '-';
        // 60%+ / 40% and under with 5+ graded games: side markets green / red,
        // Total, BTTS and NRFI amber / purple (only the %)
        var c = '';
        var pc = a.pct == null ? 50 : Math.round(a.pct * 100);   // the shown number
        if (a.gp >= 5 && (pc >= 60 || pc <= 40)) {
          var hi = pc >= 60, side = p.m === 'ml' || p.m === 'ats';
          c = ' tp-hp-' + (side ? (hi ? 'up' : 'down') : (hi ? 'warm' : 'cool'));
        }
        return '<span class="tp-hp' + c + '">' + tmPct(a.pct) + '</span> <span class="tp-hr2">(' + tpRec(a, p.m) + ')</span>';
      }
      var pills = '<div class="seg-toggle tp-pills-phone" role="group" aria-label="Market">' + cols.map(function(p, i) {
        return '<button class="seg-btn" data-ha-col="' + i + '" aria-pressed="' + (i === TP.haCol) + '">' + esc(tpName(p)) + '</button>'; }).join('') + '</div>';
      var body = [['home', 'Home'], ['away', 'Away']].map(function(sd) {
        return '<tr><th>' + sd[1] + '</th>' + cols.map(function(p, i) { return '<td class="num' + (i === TP.haCol ? ' tp-on' : '') + '">' + cellOf(p, sd[0]) + '</td>'; }).join('') + '</tr>';
      }).join('');
      return tmSection('Home / Away', pills + '<div class="st-card tp-card tp-ha"><table class="tp-table"><thead><tr><th></th>' +
        cols.map(function(p, i) { return '<th class="num' + (i === TP.haCol ? ' tp-on' : '') + '">' + esc(tpHead(p)) + '</th>'; }).join('') + '</tr></thead><tbody>' + body + '</tbody></table></div>',
        'tpHA', tpFinalNote());
    }
    // SITUATIONAL RESULTS (assets/situational.js team view)
    var SID = { ml: 'su', ml3: 'ml3', ats: 'ats', total: 'tot', btts: 'btts', rfi: 'rfi' };
    function sitHtml() {
      if (!splitReg()) return tmSection('Situational Results', emptyNote('Situational Results aren’t set up for ' + esc(D.label) + ' yet.'));
      return tmSection('Situational Results', '<div id="teamSit" class="tp-sit"></div>', 'tpSit', tpFinalNote());
    }
    function drawSit() {
      var e = sitEngine(), box = document.getElementById('teamSit');
      if (!e || !box) return;
      var k = TP.sitK && seg(TP.sitK) ? TP.sitK : D.segments[0].key;
      var cols = (periodFamily() ? all : tmMarkets(k)).filter(function(p) { return SID[p.m]; }).map(function(p) {
        return { k: p.k, id: SID[p.m], head: tpHead(p), short: tpName(p), priced: p.m === 'ml' || p.m === 'ml3' || p.m === 'ats' };
      });
      var nx = next ? { id: next.id, label: tpNextLabel(next, slug), dow: window.RTYBSit.etParts(next.start).dow } : null;
      var tm = team(slug);
      e.team(box, { slug: slug, cols: cols, segs: periodFamily() ? null : D.segments, next: nx, name: { d: shortName(slug), m: tm.code || shortName(slug) },
        onSeg: function(x) { TP.sitK = x; drawSit(); } });
    }
    // LINE HISTORY + RESULTS HISTORY: tiles (label strip, one big value, one muted line)
    function tile(label, big, sub) {
      return '<div class="tp-tile"><span class="tp-tl">' + esc(label) + '</span><span class="tp-tv">' + big + '</span><span class="tp-ts">' + (sub || '&nbsp;') + '</span></div>';
    }
    function avg(xs) { return xs.reduce(function(a, b) { return a + b; }, 0) / xs.length; }
    // prices average through their implied probability (-150 and +130 don't average to -10)
    function avgPrice(xs) {
      var p = avg(xs.map(function(x) { return x < 0 ? -x / (-x + 100) : 100 / (x + 100); }));
      return p >= 0.5 ? -100 * p / (1 - p) : 100 * (1 - p) / p;
    }
    function linesHtml() {
      var k = tpSeg(), tag = D.sportType === 'baseball' ? 'F5' : seg(k).tag;
      function side(g) { return g.home === slug ? 'home' : 'away'; }
      function o(g) { return (g.odds || {})[k] || {}; }
      var useMl = hasMl(k);
      // 1: the segment's moneyline (spread sports without one: the spread)
      function mlv(g) { return useMl ? (o(g).ml || {})[side(g)] : ((o(g).ats || {})[side(g)] || {}).line; }
      function fmt1(v) { return useMl ? priceTxt(v) : signedLine(v); }
      function avgOf(where, f, isPrice) {
        var xs = finals.filter(function(g) { return (g.home === slug) === (where === 'home'); }).map(f).filter(function(v) { return typeof v === 'number'; });
        return xs.length ? (isPrice ? avgPrice(xs) : avg(xs)) : null;
      }
      var mh = avgOf('home', mlv, useMl), ma = avgOf('away', mlv, useMl);
      var t1 = tile('Avg ' + tag + (useMl ? ' ML' : ' spread'), mh == null ? '-' : fmt1(mh), ma == null ? 'Road: -' : 'Road: ' + fmt1(ma));
      // 2: the O/U price (NHL's Over 1.5) or the total line
      var nhl = D.sport === 'nhl';
      function tv(g) { var t = o(g).total || {}; return nhl ? t.over : t.line; }
      var th = avgOf('home', tv, nhl), ta = avgOf('away', tv, nhl);
      var t2 = tile(nhl ? 'Avg O/U price' : 'Avg ' + tag + ' total', th == null ? '-' : nhl ? priceTxt(th) : num1(th), ta == null ? 'Road: -' : 'Road: ' + (nhl ? priceTxt(ta) : num1(ta)));
      // 3: the range, with the opponents
      var xs = finals.filter(function(g) { return typeof mlv(g) === 'number'; });
      var t3;
      if (xs.length >= 2) {
        var lo = xs.reduce(function(a, g) { return mlv(g) < mlv(a) ? g : a; }), hi = xs.reduce(function(a, g) { return mlv(g) > mlv(a) ? g : a; });
        function vs(g) { return (g.home === slug ? 'vs ' : '@ ') + tcode(g.home === slug ? g.away : g.home); }
        t3 = tile(tag + (useMl ? ' ML' : ' spread') + ' range', fmt1(mlv(lo)) + ' to ' + fmt1(mlv(hi)), esc(vs(lo)) + ' &middot; ' + esc(vs(hi)));
      } else t3 = tile(tag + (useMl ? ' ML' : ' spread') + ' range', '-', 'Not enough lines yet');
      // 4: lines vs results: the average actual vs the average total
      var tg = finals.filter(function(g) { var r = (g.res || {})[k]; return r && r.sc && (nhl || (o(g).total && typeof o(g).total.line === 'number')); });
      var t4;
      if (tg.length) {
        var al = nhl ? 1.5 : avg(tg.map(function(g) { return o(g).total.line; })), aa = avg(tg.map(function(g) { return g.res[k].sc[0] + g.res[k].sc[1]; }));
        t4 = tile('Lines vs results', num1(aa) + ' vs ' + num1(al), 'Actual vs total, ' + esc(tag) + ' ' + scoreWord());
      } else t4 = tile('Lines vs results', '-', 'No totals saved yet');
      return '<section class="tm-sec tp-hist"><div class="tph"><h2 class="team-section-title">Line History</h2>' + tpSeasonToggle() + '</div><div class="tp-tiles">' + t1 + t2 + t3 + t4 + '</div></section>';
    }
    function resultsHtml() {
      var k = tpSeg(), tag = D.sportType === 'baseball' ? 'F5' : seg(k).tag;
      var rows = finals.filter(function(g) { return ((g.res || {})[k] || {}).sc; }).map(function(g) {
        var sc = g.res[k].sc, mine = g.home === slug ? sc[1] : sc[0], theirs = g.home === slug ? sc[0] : sc[1];
        return { g: g, mine: mine, theirs: theirs, mg: mine - theirs, r: mine > theirs ? 'W' : mine < theirs ? 'L' : 'T' };
      });
      function vs(g) { return (g.home === slug ? 'vs ' : '@ ') + tcode(g.home === slug ? g.away : g.home); }
      var best = null, cur = null;
      rows.forEach(function(x) {
        if (x.r === 'W') { cur = cur ? { n: cur.n + 1, a: cur.a, b: x.g } : { n: 1, a: x.g, b: x.g }; if (!best || cur.n > best.n) best = cur; }
        else cur = null;
      });
      var wins = rows.filter(function(x) { return x.r === 'W'; }), losses = rows.filter(function(x) { return x.r === 'L'; });
      var bw = wins.length ? wins.reduce(function(a, x) { return x.mg > a.mg ? x : a; }) : null;
      var aw = wins.length ? avg(wins.map(function(x) { return x.mg; })) : null, al = losses.length ? avg(losses.map(function(x) { return -x.mg; })) : null;
      var t1 = tile('Longest ' + tag + ' win run', best ? String(best.n) : '0', best ? esc(shortDate(best.a)) + (best.n > 1 ? ' - ' + esc(shortDate(best.b)) : '') : 'No ' + esc(tag) + ' wins yet');
      var t2 = tile('Best ' + tag + ' win', bw ? bw.mine + '-' + bw.theirs : '-', bw ? esc(vs(bw.g)) + ' &middot; ' + esc(shortDate(bw.g)) : 'No ' + esc(tag) + ' wins yet');
      var t3 = tile('Avg margin', aw != null ? '+' + num1(aw) : '-', 'Losses: ' + (al != null ? '-' + num1(al) : '-'));
      var t4 = tile('Avg ' + tag + ' ' + scoreWord(), rows.length ? num1(avg(rows.map(function(x) { return x.mine; }))) : '-',
        'Against: ' + (rows.length ? num1(avg(rows.map(function(x) { return x.theirs; }))) : '-'));
      return '<section class="tm-sec tp-hist"><div class="tph"><h2 class="team-section-title">Results History</h2>' + tpSeasonToggle() + '</div><div class="tp-tiles">' + t1 + t2 + t3 + t4 + '</div></section>';
    }

    function drawLog() {
      var box = document.getElementById('tmLogBox');
      box.innerHTML = logHtml();
      var mb = document.getElementById('tpLogMore');
      if (mb) mb.onclick = function() { TP.log += 10; drawLog(); };
      box.querySelectorAll('[data-log-seg]').forEach(function(b) { b.onclick = function() { tm.logK = b.getAttribute('data-log-seg'); drawLog(); }; });
      wireSeason(box);
    }
    function drawHA() {
      var box = document.getElementById('tpHABox');
      box.innerHTML = homeAwayHtml();
      box.querySelectorAll('[data-ha-col]').forEach(function(b) { b.onclick = function() { TP.haCol = +b.getAttribute('data-ha-col'); drawHA(); }; });
      wireSeason(box);
    }
    function wireSeason(root) {
      root.querySelectorAll('[data-tp-season]').forEach(function(b) { b.onclick = function() { tpUse(b.getAttribute('data-tp-season')); }; });
    }
    app.innerHTML = tpSeasonBar() + nextHtml() + lastHtml() + marketsHtml() + startersHtml() + streaksHtml() + '<div id="tmLogBox"></div><div id="tpHABox"></div>' + sitHtml() +
      '<div class="tp-hists">' + linesHtml() + resultsHtml() + '</div>';
    drawLog();
    drawHA();
    drawSit();
    wireSeason(app);
    loadOdds();
  }
  // the season picker: every section switches to the picked season (its
  // archive file, the same shape, loaded once); a past season has no Next game
  function tpUse(which) {
    if (which === TP.which) return;
    TP.seasons = TP.seasons || {};
    function go(games) {
      TP.which = which;
      D.games = games;
      TEAM_SEQ = {}; TP_TOP = {}; SIT = null; TP.log = 5;
      renderTeam();
    }
    if (which === 'this') { go(TP.cur); return; }
    if (TP.seasons[which]) { go(TP.seasons[which]); return; }
    var a = tpArchives().filter(function(x) { return x.key === which; })[0];
    if (!a) return;
    fetch(dataUrl(SPORT_SLUG + '/' + a.file)).then(function(r) { return r.ok ? r.json() : {}; }).then(function(h) {
      if (h && h.games && !Array.isArray(h.games) && Object.keys(h.games).length) { TP.seasons[which] = h.games; go(h.games); }
      else document.querySelectorAll('.tp-season').forEach(function(t) { t.insertAdjacentHTML('afterend', '<p class="tp-none">Not tracked in ' + esc(a.label) + '.</p>'); t.remove(); });
    }).catch(function() {});
  }
  var tm = { logK: null };

  // Stats for any set of graded games, in the same shape as the build's
  function favSide(o) {
    var ml = (o || {}).ml || {}, a = ml.away, h = ml.home;
    function imp(p) { return p < 0 ? -p / (-p + 100) : 100 / (p + 100); }
    if (typeof a === 'number' && typeof h === 'number' && imp(a) !== imp(h)) return imp(a) > imp(h) ? 'away' : 'home';
    var line = (((o || {}).ats || {}).away || {}).line;
    if (typeof line === 'number' && line !== 0) return line < 0 ? 'away' : 'home';
    return null;
  }
  // ---- Stats page time filter ----
  // Season / This week / Last week (Overview and Splits). Daily sports' weeks
  // run Monday-Sunday, like NHL's; weekly sports (NFL, NCAAF) use the
  // league's own weeks, plus a Week dropdown for any week so far.
  var tf = { mode: 'all', wk: '' };
  function addDaysStr(d, n) { return new Date(new Date(d + 'T12:00:00Z').getTime() + n * 864e5).toISOString().slice(0, 10); }
  function mondayOf(d) { var day = new Date(d + 'T12:00:00Z').getUTCDay(); return addDaysStr(d, -((day + 6) % 7)); }
  function weeklySport() { return D.schedule === 'week' && (D.weeks || []).length; }
  function startedWeeks() {
    var t = todayET();
    var w = (D.weeks || []).filter(function(x) { return x.start <= t; });
    return w.length ? w : (D.weeks || []).slice(0, 1);
  }
  // Season is the regular season; Postseason (ESPN season type 3, NCAAF's
  // bowls included; NHL: an 03 game id) shows once there are postseason games
  function hasPost() { return finalGames().some(function(g) { return g.post; }); }
  // Postseason by default once the season is there (Chris, Dec 19): this season, and its latest graded day
  // has a postseason game (NCAAF's bowls, the playoffs); a past season opens on Season
  function postNow() {
    if (typeof SP !== 'undefined' && SP.which && SP.which !== 'this') return false;
    var ds = allDates();
    for (var i = ds.length - 1; i >= 0; i--) {
      var fin = D.games[ds[i]].filter(function(g) { return g.res; });
      if (fin.length) return fin.some(function(g) { return g.post; });
    }
    return false;
  }
  function tfDefault() { return postNow() ? 'post' : 'all'; }
  // the selected range: null (everything), {post: true | false} (Season /
  // Postseason), {from, to, label}, or {none: true}
  function tfDates(t) {
    var tf0 = tf; if (t) tf = t;
    try { return tfDatesNow(); } finally { tf = tf0; }
  }
  function tfDatesNow() {
    if (!tf.init) { tf.init = 1; if (tf.mode === 'all') tf.mode = tfDefault(); }
    if (tf.mode === 'all') return hasPost() ? { post: false } : null;
    if (tf.mode === 'post') return { post: true };
    if (weeklySport()) {
      var ws = startedWeeks(), w = null;
      if (tf.mode === 'week') w = ws[ws.length - 1];
      else if (tf.mode === 'lastweek') w = ws[ws.length - 2];
      else if (tf.mode === 'wk') w = (D.weeks || []).filter(function(x) { return x.key === tf.wk; })[0];
      return w ? { from: w.start, to: w.end, wk: w.key, label: esc(w.label) + ' (' + shortDay(w.start) + ' - ' + shortDay(w.end) + ')' } : { none: true };
    }
    var mon = addDaysStr(mondayOf(todayET()), tf.mode === 'week' ? 0 : -7), sun = addDaysStr(mon, 6);
    return { from: mon, to: sun, label: '(' + shortDay(mon) + ' - ' + shortDay(sun) + ')' };
  }
  // {games, line}: the graded games in the selected range, and the range
  function tfRange(t) {
    var r = tfDates(t);
    if (!r) return { games: finalGames(), line: '' };
    if (r.none) return { games: [], line: '<div class="sc-week">No week to show yet</div>' };
    if (r.post != null) return { games: finalGames().filter(function(g) { return !!g.post === r.post; }), line: '' };
    var games = r.wk ? finalGames().filter(function(g) { return g.wk === r.wk; }) : finalGames(r.from, r.to);
    return { games: games, line: '<div class="sc-week">' + r.label + '</div>' };
  }
  function tfControls() {
    if (!tf.init) { tf.init = 1; if (tf.mode === 'all') tf.mode = tfDefault(); }
    function btn(mode, label) { return '<button class="seg-btn" data-tf="' + mode + '" aria-pressed="' + (tf.mode === mode) + '">' + label + '</button>'; }
    var weekly = weeklySport();
    return '<div class="seg-toggle seg-sm" role="group" aria-label="Time range">' + btn('all', 'Season') + btn('week', 'This week') + btn('lastweek', 'Last week') +
      (hasPost() ? btn('post', 'Postseason') : '') + '</div>' +
      (weekly ? '<select class="conf-select tf-week" id="tfWeek" aria-label="Pick a week"><option value="">Week&hellip;</option>' +
        startedWeeks().map(function(w) { return '<option value="' + esc(w.key) + '"' + (tf.mode === 'wk' && tf.wk === w.key ? ' selected' : '') + '>' + esc(w.label) + '</option>'; }).join('') +
        '</select>' : '');
  }
  // before(): return false to keep the old range (Splits: a premium-locked filter combination)
  function wireTf(draw, before) {
    function set(mode, wk) { var was = { mode: tf.mode, wk: tf.wk }; tf.mode = mode; tf.wk = wk; if (before && before() === false) { tf.mode = was.mode; tf.wk = was.wk; } draw(); }
    app.querySelectorAll('[data-tf]').forEach(function(b) { b.onclick = function() { set(b.getAttribute('data-tf'), ''); }; });
    var sel = document.getElementById('tfWeek');
    if (sel) sel.onchange = function() { if (sel.value) set('wk', sel.value); else set('all', ''); };
  }

  // ---- Scoring (Stats Overview; NHL has Goal Stats instead) ----
  // Three cards on the time filter's graded games with a score for the
  // segment the page toggle picks: the averages (and how often the segment
  // ends tied; MLB adds the NRFI rate), Most Common Scores (exact score,
  // higher first) and Scoring Distribution (combined score in buckets,
  // sortable by count or range; ?sort=common|range keeps the view linkable).
  var FB_BUCKETS = {
    '1q': [[0, 0], [1, 3], [4, 7], [8, 10], [11, 14], [15, 17], [18, 21], [22, null]],
    '1h': [[0, 0], [1, 3], [4, 7], [8, 10], [11, 14], [15, 17], [18, 21], [22, 24], [25, 28], [29, 31], [32, 35], [36, null]],
  };
  var MLB_BUCKETS = {
    '1i': [[0, 0], [1, 1], [2, 2], [3, null]],
    'f5': [[0, 0], [1, 1], [2, 2], [3, 3], [4, 4], [5, 5], [6, 6], [7, 7], [8, 9], [10, null]],
  };
  var fbState = null;
  function isFootball() { return D.sport === 'nfl' || D.sport === 'ncaaf'; }
  function fbInit() {
    if (fbState) return;
    var q = {};
    try { new URLSearchParams(window.location.search).forEach(function(v, key) { q[key] = v; }); } catch (e) {}
    fbState = { sort: q.sort === 'range' ? 'range' : 'common', open: false };
  }
  function fbSaveUrl() {
    try {
      var u = new URL(window.location.href);
      u.searchParams.set('sort', fbState.sort);
      history.replaceState(null, '', u.toString());
    } catch (e) {}
  }
  function fbPct(n, of) {
    if (!of) return '0%';
    var p = 100 * n / of;
    return (p > 0 && p < 1 ? p.toFixed(1) : String(Math.round(p))) + '%';
  }
  // one bar row: label, bar (width vs the largest row), "count · %" inside
  // the bar when it fits, else just past its end; no bar for 0 games
  function fbRow(label, n, of, max, key) {
    var w = n && max ? Math.min(100, Math.max(1, Math.round(100 * n / max))) : 0;
    var val = '<b>' + n + '</b> <span class="hd-sub">&middot; ' + fbPct(n, of) + '</span>';
    var inside = w >= 38;
    return '<div class="hd-row"' + (key != null ? ' data-fb-key="' + esc(key) + '"' : '') + '><span class="hd-lbl mono">' + esc(label) + '</span>' +
      '<div class="hd-track">' + (w ? '<div class="hd-bar" style="width:' + w + '%">' + (inside ? '<span class="hd-val in">' + val + '</span>' : '') + '</div>' : '') +
      (inside ? '' : '<span class="hd-val out">' + val + '</span>') + '</div></div>';
  }
  // the distribution's buckets: football and baseball fixed, basketball
  // from the sample (5-point steps for a quarter, 10 for a half; the
  // thinnest 3% at each end pooled into "or fewer" / "+" buckets)
  function scoreBuckets(k, totals) {
    if (isFootball()) return FB_BUCKETS[k] || FB_BUCKETS['1q'];
    if (D.sportType === 'baseball') return MLB_BUCKETS[k] || MLB_BUCKETS.f5;
    if (!totals.length) return [];
    var step = k === '1q' ? 5 : 10, srt = totals.slice().sort(function(a, b) { return a - b; });
    var lo = Math.floor(srt[Math.floor(srt.length * 0.03)] / step) * step, hi = Math.floor(srt[Math.ceil(srt.length * 0.97) - 1] / step) * step;
    var out = [[null, lo - 1]];
    for (var x = lo; x <= hi; x += step) out.push([x, x + step - 1]);
    out.push([hi + step, null]);
    return out.filter(function(b) { return totals.some(function(t) { return (b[0] == null || t >= b[0]) && (b[1] == null || t <= b[1]); }); });
  }
  function bucketLabel(b) { return b[0] == null ? '≤' + b[1] : b[1] == null ? b[0] + '+' : b[0] === b[1] ? String(b[0]) : b[0] + '-' + b[1]; }
  function scoringHtml(games, k) {
    var sample = [], missing = 0, rfiN = 0, rfiY = 0;
    games.forEach(function(g) {
      var r = (g.res || {})[k];
      if (r && r.sc && !r.na) { sample.push(r.sc); if (r.rfi === 'Y' || r.rfi === 'N') { rfiN++; if (r.rfi === 'N') rfiY++; } }
      else if (g.state === 'final') missing++;
    });
    var n = sample.length, s = anySeg(k), unit = scoreUnit();
    var totals = sample.map(function(sc) { return sc[0] + sc[1]; });
    var tied = sample.filter(function(sc) { return sc[0] === sc[1]; }).length;
    var avg = n ? totals.reduce(function(a, b) { return a + b; }, 0) / n : null;
    // card 1: averages
    var segName = isRfi(k) ? '1st-inning' : s.tag;
    var stats = [['Avg ' + segName + ' ' + unit, avg == null ? '-' : avg.toFixed(D.sportType === 'baseball' ? 2 : 1)],
                 ['Avg per team', avg == null ? '-' : (avg / 2).toFixed(D.sportType === 'baseball' ? 2 : 1)]];
    if (isRfi(k)) stats.push(['NRFI rate', rfiN ? fbPct(rfiY, rfiN) : '-']);
    var card0 = stats.map(function(x) { return '<div class="st-row st-stat"><span class="st-lbl">' + x[0] + '</span><span class="st-num mono">' + x[1] + '</span></div>'; }).join('') +
      (n && !isRfi(k) ? '<p class="st-line">' + fbPct(tied, n) + ' of ' + esc(segWords(k)) + ' end tied.</p>' : '');
    // card 2: exact scores, order-agnostic
    var scores = {};
    sample.forEach(function(sc) {
      var hi = Math.max(sc[0], sc[1]), lo = Math.min(sc[0], sc[1]), key = hi + '-' + lo;
      (scores[key] = scores[key] || { label: key, n: 0, tot: hi + lo, hi: hi }).n++;
    });
    var ranked = Object.keys(scores).map(function(x) { return scores[x]; }).sort(function(a, b) {
      return b.n - a.n || a.tot - b.tot || a.hi - b.hi;
    });
    var top = fbState.open ? ranked : ranked.slice(0, 5), rest = ranked.slice(5);
    var other = rest.reduce(function(t, x) { return t + x.n; }, 0);
    // bars scale to the most common score; "Other" (many scores pooled) caps at full width
    var max1 = Math.max.apply(null, top.map(function(x) { return x.n; }).concat([0]));
    var card1 = top.map(function(x) { return fbRow(x.label, x.n, n, max1); }).join('') +
      (!fbState.open && rest.length ? fbRow('Other', other, n, max1) : '') +
      (rest.length ? '<button type="button" class="fb-more" id="fbMore">' + (fbState.open ? 'Less &#9652;' : 'More &#9662;') + '</button>' : '');
    // card 3: combined score in buckets
    var rows = scoreBuckets(k, totals).map(function(b, i) {
      var c = totals.filter(function(t) { return (b[0] == null || t >= b[0]) && (b[1] == null || t <= b[1]); }).length;
      return { i: i, label: bucketLabel(b), n: c };
    });
    if (fbState.sort === 'common') rows.sort(function(a, b) { return b.n - a.n || a.i - b.i; });
    var max2 = Math.max.apply(null, rows.map(function(r) { return r.n; }).concat([0]));
    var card2 = rows.map(function(r) { return fbRow(r.label, r.n, n, max2, r.label); }).join('');
    var sub = n + ' game' + (n === 1 ? '' : 's') + (missing ? ' &middot; ' + missing + ' missing ' + esc(segWord(k)) + ' scores' : '');
    function sortLink(v, label) {
      return '<button type="button" class="seg-btn fb-sort" data-fb-sort="' + v + '" aria-pressed="' + (fbState.sort === v) + '">' + label + '</button>';
    }
    var none = emptyNote('No games with ' + esc(s.label) + ' scores in this range.');
    return '<div class="st-grid">' +
      stCard(s.tag === 'NRFI' ? '1st Inning' : s.tag + ' Scoring', sub, n ? card0 : none) +
      stCard('Most Common Scores', sub, '<div class="hdist">' + (n ? card1 : none) + '</div>') +
      stCard('Scoring Distribution', sub, '<div class="seg-toggle fb-sorts" role="group" aria-label="Sort">' + sortLink('common', 'Common') + sortLink('range', 'Range') + '</div>' +
        '<div class="hdist" id="fbDist">' + (n ? card2 : none) + '</div>') +
      '</div>';
  }
  function renderScoring(games, k) {
    var box = document.getElementById('statsScoringBody');
    if (!box) return;
    fbInit();
    // FLIP: remember where each bucket row was, re-render, then slide rows
    // from their old spots to the new ones (~200ms), unless reduced motion
    var before = {};
    box.querySelectorAll('#fbDist [data-fb-key]').forEach(function(el) { before[el.getAttribute('data-fb-key')] = el.getBoundingClientRect().top; });
    box.innerHTML = scoringHtml(games, k);
    var still = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    if (!still) {
      box.querySelectorAll('#fbDist [data-fb-key]').forEach(function(el) {
        var was = before[el.getAttribute('data-fb-key')];
        if (was == null) return;
        var dy = was - el.getBoundingClientRect().top;
        if (!dy) return;
        el.style.transform = 'translateY(' + dy + 'px)';
        el.style.transition = 'none';
        requestAnimationFrame(function() {
          el.style.transition = 'transform 200ms ease';
          el.style.transform = '';
        });
      });
    }
    box.querySelectorAll('[data-fb-sort]').forEach(function(b) {
      b.onclick = function() { fbState.sort = b.getAttribute('data-fb-sort'); fbSaveUrl(); renderScoring(games, k); };
    });
    var more = document.getElementById('fbMore');
    if (more) more.onclick = function() { fbState.open = !fbState.open; renderScoring(games, k); };
  }

  // ------------------------------------------------------------ Stats pages
  // Three pages for every sport (Chris's spec, the sport-families rule in
  // CLAUDE.md): Overview (/stats/: Season Results, Money Board and
  // Scoring), Splits (/stats/splits/: Situational
  // Results) and Edges (/stats/edges/: what happens after the opening
  // segment, Best Closers and Biggest Faders). Everything is counted here
  // from the graded games: res[k] (from the away side) and u[market] units
  // on each game, the same as the Teams pages.
  //
  // PREMIUM: one flag per section. Off = everyone sees it all. On = free
  // visitors (IS_PREMIUM false, or ?free=1) see each card's first 2 rows
  // and the rest blurred behind "Unlock with Premium". splitCombine: more
  // than one Splits filter at once; edgesPage: the whole Edges page;
  // fullRun: the Full Run (team pages: the first Full Run row of Season
  // Markets, the rest blurred, and a lock on the Game Log's Full Run pills;
  // Stats: the Full Run segment pills).
  var PREMIUM = { board: false, edge1q: false, edge1h: false, edge1p: false, edgef5: false, edge1i: false, tonightOnly: false, splitCombine: false, edgesPage: false, fullRun: false };
  function periodFamily() { return D.sport === 'nhl' || D.sport === 'mlb'; }
  // baseball's words (Run Line, runs) for MLB and College Baseball; College Baseball's pages are the spread family's (Dec 7)
  function runWords() { return D.sport === 'mlb' || D.sport === 'ncaabase'; }
  // a sport whose one segment is the full game (College Baseball): no extra Game pill
  function gameOnly() { return D.segments.length === 1 && D.segments[0].key === 'game'; }
  // the spread's name in streak labels: Puck Line (NHL), Run Line (MLB), ATS elsewhere;
  // lineAbbr turns the name into PL / RL on phones (Chris, Nov 30)
  function atsWord() { return runWords() ? 'Run Line' : D.sport === 'nhl' ? 'Puck Line' : 'ATS'; }
  // phones: "Puck Line Win" -> "PL W", "ATS Loss" -> "ATS L"; desktop keeps the words
  function lineAbbr(h) {
    function ab(w) { return w === 'Puck Line' ? 'PL' : w === 'Run Line' ? 'RL' : w; }
    return String(h).replace(/(Puck Line|Run Line|ATS)( (?:Win|Loss))?/g, function(all, w, r) {
      return '<span class="nm-full">' + all + '</span><span class="nm-abbr">' + ab(w) + (r ? (r === ' Win' ? ' W' : ' L') : '') + '</span>';
    });
  }
  function spreadWord() { return runWords() ? 'Run Line' : D.sport === 'nhl' ? 'Puck Line' : 'Spread'; }   // MLB's spreads are run lines, NHL's (the full game) the puck line
  function totalWord(k) { return D.sport === 'nhl' && k === '1p' ? 'O/U 1.5' : 'O/U'; }
  function scoreUnit() { return D.sport === 'nhl' ? 'goals' : runWords() ? 'runs' : 'points'; }
  function pctOf(n, of) { return of ? Math.round(100 * n / of) : null; }
  function pctCell(n, of) { var p = pctOf(n, of); return p == null ? '-' : p + '%'; }
  function mlFavSide(ml) {
    ml = ml || {};
    if (typeof ml.away !== 'number' || typeof ml.home !== 'number') return null;
    function imp(p) { return p < 0 ? -p / (-p + 100) : 100 / (p + 100); }
    return imp(ml.away) === imp(ml.home) ? null : imp(ml.away) > imp(ml.home) ? 'away' : 'home';
  }
  // the segment's favorite: its own moneyline, else its spread line, else the full game
  function segFavSide(g, k) { return favSide(segOdds(g, k)) || mlFavSide(g.fml) || (g.fs ? (g.fs < 0 ? 'home' : 'away') : null); }
  // the full-game favorite: closing moneyline, else the spread
  function gameFav(g) { return mlFavSide(g.fml) || (g.fs ? (g.fs < 0 ? 'home' : 'away') : null); }
  function graded(games, k) {
    return games.filter(function(g) { var r = (g.res || {})[k]; return r && r.sc && !r.na; });
  }
  function premiumLocked(flag) { return !!PREMIUM[flag] && !IS_PREMIUM; }
  // rows[first..] blurred behind "Unlock with Premium" while `flag` locks them (the Full Run: from its second row)
  function lockFrom(rows, first, flag) { return !premiumLocked(flag) || rows.length <= first ? rows.join('') : rows.slice(0, first).join('') + '<div class="pm-blur" aria-hidden="true">' + rows.slice(first).join('') + '</div><a class="pm-unlock" href="' + ROOT + '#premium">Unlock with Premium</a>'; }
  // a segment pill; the Full Run's carry the gold dot, and a lock while PREMIUM.fullRun keeps them from free visitors
  function segPill(s, on, fr, attr, label) { return '<button class="seg-btn' + (fr ? ' fr-pill' : '') + '" ' + attr + '="' + s.key + '" aria-pressed="' + on + '">' + (fr && premiumLocked('fullRun') ? FR_LOCK : '') + esc(label || segName(s)) + '</button>'; }
  function lockRows(rows, flag) {
    if (!premiumLocked(flag) || rows.length <= 2) return rows.join('');
    return rows.slice(0, 2).join('') + '<div class="pm-blur" aria-hidden="true">' + rows.slice(2).join('') + '</div>' +
      '<a class="pm-unlock" href="' + ROOT + '#premium">Unlock with Premium</a>';
  }
  // every "i" opens the one box (template.html #tipBox); tipBody: its title,
  // a short definition and, on trends only, the comparison line
  // (only Live definitions reach the page: none, and the box shows the title
  // and the comparison line). No link out of the box (Nov 20).
  function infoTip(html, left, label, term) {
    return '<button type="button" class="info-tip"' + ' aria-label="About ' + esc(label || 'this section') + '"' + (term ? ' data-term="' + esc(term) + '"' : '') + '>i<span class="tip-bubble" role="tooltip">' + html + '</span></button>';
  }
  function tipBody(title, def, cmp) {
    // cmp: a line, or lines stacked (Trend / League Average, Chris, Dec 1)
    var c2 = Array.isArray(cmp) ? cmp.map(esc).join('<br>') : cmp ? esc(cmp) : '';
    return '<span class="tip-t">' + esc(title) + '</span>' + (def ? '<span class="tip-d">' + esc(def) + '</span>' : '') + (c2 ? '<span class="tip-c">' + c2 + '</span>' : '');
  }
  // a market's glossary entry (content/definitions.json term:{anchor})
  function termOf(m) {
    if (m === 'ats' || m === 'spread') return (D.sport === 'mlb' || D.sport === 'ncaabase') ? 'run-line' : 'spread';
    return { ml: 'moneyline', su: 'moneyline', ml3: '3-way-moneyline', total: 'total', tot: 'total', btts: 'btts', rfi: 'nrfi' }[m] || null;
  }
  function statsUrl(page) { return ROOT + SPORT_SLUG + '/stats/' + (page ? page + '/' : ''); }
  // the one card style (Part 4): caps title, at most one muted subtitle,
  // chips in a fixed row under the header, rows on the shared grid
  function stCard(title, sub, body, chips, cls) {
    return '<div class="st-card' + (cls ? ' ' + cls : '') + '"><div class="st-head"><h4>' + title + '</h4>' + (sub ? '<div class="st-sub">' + sub + '</div>' : '') + '</div>' +
      (chips ? '<div class="st-chips">' + chips + '</div>' : '') + body + '</div>';
  }
  // a Stats section with its pill rows under the heading (Chris, Nov 29):
  // Segment, Range, % | Units, then the section's own (market) pills
  function stSectionRows(id, title, rows, body, cls) {
    return '<section class="st-sec st-sec-rows' + (cls ? ' ' + cls : '') + '" id="' + id + '"><div class="st-sec-head"><h2>' + title + '</h2></div>' +
      (rows ? '<div class="st-rows">' + rows + '</div>' : '') + body + '</section>';
  }
  function stSection(id, title, controls, body) {
    return '<section class="st-sec" id="' + id + '"><div class="st-sec-head"><h2>' + title + '</h2>' + (controls ? '<div class="st-ctl">' + controls + '</div>' : '') + '</div>' + body + '</section>';
  }
  function stUnits(r) { return r.pr ? '<span class="st-u ' + unitCls(r.u) + '">' + fmtUnits(r.u) + '</span>' : '<span class="st-u st-none">-</span>'; }
  function stPct(w, l) { return w + l ? Math.round(100 * w / (w + l)) + '%' : '-'; }
  // one row: label | record | % | units, the columns lined up across cards
  function stRow(label, recTxt, pctTxt, unitsTxt, cls) {
    return '<div class="st-row' + (cls ? ' ' + cls : '') + '"><span class="st-lbl">' + label + '</span><span class="st-rec mono">' + recTxt + '</span>' +
      '<span class="st-pct mono">' + pctTxt + '</span>' + (unitsTxt == null ? '<span class="st-u"></span>' : unitsTxt) + '</div>';
  }
  function stHead(a, b, c) { return '<div class="st-row st-colhead"><span class="st-lbl"></span><span class="st-rec">' + a + '</span><span class="st-pct">' + b + '</span><span class="st-u">' + c + '</span></div>'; }

  // ---- Season Results ----
  // card = {id, title, gp, rows [{id, label, r {w, l, t, u, pr}, fmt 'T'|'P'|''}], tie (ML: tied games), stat}
  function sRec() { return { w: 0, l: 0, t: 0, u: 0, pr: 0 }; }
  function sAdd(r, res, u) {
    if (res === 'W') r.w++; else if (res === 'L') r.l++; else r.t++;
    if (u != null) { r.u += u; r.pr++; }
  }
  function newCard(id, title, rows, fmt) {
    var c = { id: id, title: title, gp: 0, rows: [], by: {} };
    rows.forEach(function(x) { var row = { id: x[0], label: x[1], r: sRec(), fmt: fmt }; c.rows.push(row); c.by[x[0]] = row; });
    return c;
  }
  function seasonCards(games, k) {
    var list = graded(games, k), t = segTag(k), nhl = D.sport === 'nhl' && k !== 'game';   // NHL's full game: the spread family's cards (puck line)
    var pre = isRfi(k) ? '' : t + ' ';
    if (isRfi(k)) {
      var rf = newCard('rfi', 'NRFI/YRFI', [['YRFI', 'YRFI'], ['NRFI', 'NRFI']], '');
      list.forEach(function(g) {
        var r = g.res[k], u = (r.u || {}).rfi;
        if (r.rfi !== 'Y' && r.rfi !== 'N') return;
        rf.gp++;
        sAdd(rf.by.YRFI.r, r.rfi === 'Y' ? 'W' : 'L', u ? u[0] : null);
        sAdd(rf.by.NRFI.r, r.rfi === 'N' ? 'W' : 'L', u ? u[1] : null);
      });
      return [rf];
    }
    var ml = newCard('ml', pre + 'Moneyline', [['home', 'Home'], ['away', 'Away']], 'T');
    var mlfd = newCard('mlfd', pre + 'Favorites / Underdogs', [['fav', 'Favorite'], ['dog', 'Underdog']], 'T');
    var sp = newCard('ats', pre + spreadWord(), [['home', 'Home'], ['away', 'Away']], 'P');
    var tot = newCard('tot', pre + totalWord(k), [['over', 'Over'], ['under', 'Under']], nhl ? '' : 'P');
    var bt = newCard('btts', pre + 'BTTS', [['yes', 'Yes'], ['no', 'No']], '');
    var m3 = newCard('ml3', pre + 'Tie · 3-Way', [['tie', 'Tie'], ['home', 'Home'], ['away', 'Away']], '');
    var fd = newCard('fd', pre + 'Favorites / Underdogs', [['mlfav', 'ML Fav'], ['mldog', 'ML Dog'], ['spfav', spreadWord() + ' Fav'], ['spdog', spreadWord() + ' Dog']], '');
    fd.rows[0].fmt = fd.rows[1].fmt = 'T'; fd.rows[2].fmt = fd.rows[3].fmt = 'P';
    var ha = newCard('ha', pre + 'Home / Away', [['hfav', 'Home Fav'], ['hdog', 'Home Dog'], ['rfav', 'Road Fav'], ['rdog', 'Road Dog']], 'P');
    // NHL: Home / Away by the segment's moneyline (no 1P spread)
    var haMl = newCard('ha', pre + 'Home / Away', [['hfav', 'Home Fav'], ['hdog', 'Home Dog'], ['rfav', 'Road Fav'], ['rdog', 'Road Dog']], 'T');
    // a tied segment: its own row on the Moneyline card; NHL's tie lives on
    // the 3-way ML card instead (the ML record stays W-L-T)
    if (!nhl) ml.tie = 0;
    var fdSeen = {};
    list.forEach(function(g) {
      var r = g.res[k], u = r.u || {}, o = (g.odds || {})[k] || {};
      if (hasMl(k) && r.su && r.su !== 'NA') {
        var aRes = r.su === 'P' ? 'T' : r.su, hRes = flipRes(aRes), us = u.su;
        ml.gp++; if (aRes === 'T' && !nhl) ml.tie++;
        sAdd(ml.by.home.r, hRes, us ? us[1] : null); sAdd(ml.by.away.r, aRes, us ? us[0] : null);
        var f = segFavSide(g, k);
        if (f) {
          var fi = f === 'away' ? 0 : 1, fRes = f === 'away' ? aRes : hRes;
          mlfd.gp++;
          sAdd(mlfd.by.fav.r, fRes, us ? us[fi] : null); sAdd(mlfd.by.dog.r, flipRes(fRes), us ? us[1 - fi] : null);
          sAdd(fd.by.mlfav.r, fRes, us ? us[fi] : null); sAdd(fd.by.mldog.r, flipRes(fRes), us ? us[1 - fi] : null);
          fdSeen[g.id] = 1;
          haMl.gp++;
          sAdd(haMl.by[f === 'home' ? 'hfav' : 'hdog'].r, hRes, us ? us[1] : null);
          sAdd(haMl.by[f === 'away' ? 'rfav' : 'rdog'].r, aRes, us ? us[0] : null);
        }
        if (u.ml3) {
          m3.gp++;
          sAdd(m3.by.home.r, hRes === 'W' ? 'W' : 'L', u.ml3[1]); sAdd(m3.by.away.r, aRes === 'W' ? 'W' : 'L', u.ml3[0]);
          sAdd(m3.by.tie.r, aRes === 'T' ? 'W' : 'L', u.ml3[2]);
        }
      }
      if (r.ats && r.ats !== 'NA') {
        var aA = r.ats === 'T' ? 'P' : r.ats, hA = flipRes(aA), ua = u.ats;
        sp.gp++; sAdd(sp.by.home.r, hA, ua ? ua[1] : null); sAdd(sp.by.away.r, aA, ua ? ua[0] : null);
        var line = ((o.ats || {}).away || {}).line;
        if (typeof line === 'number' && line !== 0) {
          var sf = line < 0 ? 'away' : 'home', si = sf === 'away' ? 0 : 1, fA = sf === 'away' ? aA : hA;
          fdSeen[g.id] = 1;
          sAdd(fd.by.spfav.r, fA, ua ? ua[si] : null); sAdd(fd.by.spdog.r, flipRes(fA), ua ? ua[1 - si] : null);
          ha.gp++;
          sAdd(ha.by[sf === 'home' ? 'hfav' : 'hdog'].r, hA, ua ? ua[1] : null);
          sAdd(ha.by[sf === 'away' ? 'rfav' : 'rdog'].r, aA, ua ? ua[0] : null);
        }
      }
      if (r.tot && r.tot !== 'NA') {
        tot.gp++;
        var oRes = r.tot === 'O' ? 'W' : r.tot === 'U' ? 'L' : 'P';
        sAdd(tot.by.over.r, oRes, u.tot ? u.tot[0] : null); sAdd(tot.by.under.r, flipRes(oRes), u.tot ? u.tot[1] : null);
      }
      if (r.btts === 'Y' || r.btts === 'N') {
        bt.gp++;
        sAdd(bt.by.yes.r, r.btts === 'Y' ? 'W' : 'L', u.btts ? u.btts[0] : null); sAdd(bt.by.no.r, r.btts === 'N' ? 'W' : 'L', u.btts ? u.btts[1] : null);
      }
    });
    fd.gp = Object.keys(fdSeen).length;
    // NHL: Moneyline, O/U 1.5, BTTS, 3-way ML, Scoring, then Moneyline by
    // favorite and Home / Away. Spread family (and MLB's F5): Moneyline,
    // Spread, O/U, Favorites/Underdogs, Home/Away.
    var cards = nhl ? [ml, tot, bt, m3, scoringCard(list, k), mlfd, haMl] : [ml, sp, tot, fd, ha];
    return cards.filter(function(c) { return c.stat || c.gp; });
  }
  // NHL's Scoring card: the average 1st-period goals, 0-0 and tied rates
  function scoringCard(list, k) {
    var s = anySeg(k), n = list.length, pts = 0, zero = 0, tied = 0;
    list.forEach(function(g) { var sc = g.res[k].sc, t = sc[0] + sc[1]; pts += t; if (!t) zero++; if (sc[0] === sc[1]) tied++; });
    return { id: 'scoring', title: s.tag + ' Scoring', gp: n, stat: [
      ['Avg ' + s.tag + ' goals', n ? (pts / n).toFixed(2) : '-'],
      ['0-0', n ? zero + ' <small>(' + pctCell(zero, n) + ')</small>' : '-'],
      [k === '1p' ? 'Tied after one' : 'Tied ' + s.tag, n ? tied + ' <small>(' + pctCell(tied, n) + ')</small>' : '-']] };
  }
  function recOf(r, fmt) { return r.w + '-' + r.l + (fmt ? '-' + r.t : ''); }
  function cardHtml(c, total) {
    var body;
    if (c.stat) body = c.stat.map(function(x) { return '<div class="st-row st-stat"><span class="st-lbl">' + x[0] + '</span><span class="st-num mono">' + x[1] + '</span></div>'; }).join('');
    else {
      var mark = lineShort(c.gp, total) ? '<sup class="st-mark" title="Some games had no line for this market, so they aren&rsquo;t counted">*</sup>' : '';
      // ties / pushes (Chris, Nov 30): the column only when some row has one
      // in this view (W-L, never 144-151-0); a market that can't tie never shows it
      var anyT = c.rows.some(function(x) { return x.fmt && x.r.t > 0; });
      var fmts = anyT ? c.rows.map(function(x) { return x.fmt; }).filter(Boolean) : [];
      body = stHead(fmts.length ? (fmts.indexOf('T') !== -1 && fmts.indexOf('P') !== -1 ? 'Record' : 'W-L-' + fmts[0]) : 'W-L', '%', 'Units') +
        c.rows.map(function(x) { return stRow(x.label, recOf(x.r, anyT ? x.fmt : '') + mark, stPct(x.r.w, x.r.l), stUnits(x.r)); }).join('');
      // ML only: a tied segment is a tie (0u); its own row, % of every game (only when there were ties)
      if (c.tie) body += stRow('Tie', String(c.tie), pctCell(c.tie, c.gp), null, 'st-tie');
    }
    return stCard(c.title, '', body);
  }
  // the "*": a line on fewer than 98% of the card's graded games (one rainout doesn't trigger it)
  function lineShort(gp, total) { return gp < total * 0.98; }
  function seasonMarked(cards, total) { return cards.some(function(c) { return !c.stat && lineShort(c.gp, total); }); }
  // college: only games between two league teams (D-I / FBS) are part of a card's total
  function leagueOnly(games) { return tlCollege() ? games.filter(function(g) { return !!D.teams[g.home] && !!D.teams[g.away]; }) : games; }

  // ---- NHL Goal Stats: 1st-period goals (from the old NHL page) ----
  function goalStats(games) {
    var list = graded(games, '1p').filter(function(g) { return g.state === 'final'; }), n = list.length;
    function tp(g) { return g.res['1p'].sc[0] + g.res['1p'].sc[1]; }
    function cnt(arr, fn) { return arr.filter(fn).length; }
    function bars(rows, of) {
      return rows.map(function(r) {
        return '<div class="st-row st-stat"><span class="st-lbl">' + r[0] + '</span><span class="st-num mono">' + r[1] + ' <small>(' + pctCell(r[1], of) + ')</small></span></div>' +
          '<div class="adv-bar"><span style="width:' + (pctOf(r[1], of) || 0) + '%"></span></div>';
      }).join('');
    }
    // the game after a team was shut out (full game)
    var byTeam = {}, offShut = [], shutGames = {};
    allDates().forEach(function(d) { D.games[d].forEach(function(g) { ['away', 'home'].forEach(function(s) { (byTeam[g[s]] = byTeam[g[s]] || []).push({ g: g, s: s }); }); }); });
    Object.keys(byTeam).forEach(function(t) {
      var arr = byTeam[t];
      for (var i = 1; i < arr.length; i++) {
        var p = arr[i - 1], e = arr[i];
        if (p.g.state !== 'final' || (p.s === 'away' ? p.g.as : p.g.hs) !== 0) continue;
        var r = (e.g.res || {})['1p'];
        if (!r || !r.sc || e.g.state !== 'final') continue;
        offShut.push(e.s === 'away' ? r.sc[0] : r.sc[1]);
        shutGames[e.g.id] = e.g;
      }
    });
    var sg = Object.keys(shutGames).map(function(id) { return shutGames[id]; }), m = offShut.length;
    var cards = [
      ['Overs Ladder', 'Games over each 1st-period total', n, bars([['Over 0.5', cnt(list, function(g) { return tp(g) > 0; })], ['Over 1.5', cnt(list, function(g) { return tp(g) > 1; })], ['Over 2.5', cnt(list, function(g) { return tp(g) > 2; })]], n)],
      ['1P Goal Split', 'Total goals in the 1st period', n, bars([['0 goals', cnt(list, function(g) { return tp(g) === 0; })], ['1 goal', cnt(list, function(g) { return tp(g) === 1; })], ['2 goals', cnt(list, function(g) { return tp(g) === 2; })], ['3+ goals', cnt(list, function(g) { return tp(g) >= 3; })]], n)],
      ['Off a Shutout: Goals Scored', 'Team&rsquo;s own 1P goals the game after being shut out', m, bars([['0 goals', offShut.filter(function(x) { return x === 0; }).length], ['1 goal', offShut.filter(function(x) { return x === 1; }).length], ['2+ goals', offShut.filter(function(x) { return x >= 2; }).length]], m)],
      ['Off a Shutout: 1P Goals', 'Both teams, the game after a shutout loss', sg.length, bars([['Over 0.5', cnt(sg, function(g) { return tp(g) > 0; })], ['Over 1.5', cnt(sg, function(g) { return tp(g) > 1; })], ['Over 2.5', cnt(sg, function(g) { return tp(g) > 2; })]], sg.length)]
    ];
    return '<div class="st-grid">' + cards.map(function(c) { return stCard(c[0], c[1] + ' &middot; ' + c[2] + ' games', c[3]); }).join('') + '</div>';
  }

  // ---- Money Board: the segment's moneyline by side and price; spread
  // sports add a Moneyline / Spread switch (cover rates by line size) ----
  var boardState = { view: 'pct', market: 'ml' };
  function newRec() { return { w: 0, l: 0, t: 0, u: 0, pr: 0 }; }
  function addRec(a, res, u) {
    if (res === 'W') a.w++; else if (res === 'L') a.l++; else a.t++;
    if (u != null) { a.u += u; a.pr++; }
  }
  function boardRow(label, a, twoWay) {
    return stRow(label, a.w + '-' + a.l + (twoWay ? '' : '-' + a.t), boardState.view === 'pct' ? stPct(a.w, a.l) : '', boardState.view === 'pct' ? null : stUnits(a));
  }
  // a card's rows with the tie / push column only when some row has one (Chris, Nov 30)
  function boardRowsT(list, fmt) {
    var anyT = list.some(function(x) { return x[1].t > 0; });
    return { rows: list.map(function(x) { return boardRow(x[0], x[1], !anyT); }), fmt: anyT ? fmt : 'W-L' };
  }
  function boardCard(title, sub, rows, note, fmt) {
    if (rows && rows.rows) { fmt = rows.fmt; rows = rows.rows; }
    return stCard(title, sub, stHead(fmt, boardState.view === 'pct' ? 'Win %' : '', boardState.view === 'pct' ? '' : 'Units') +
      lockRows(rows, 'board') + (note ? '<div class="st-note">' + note + '</div>' : ''));
  }
  // MLB's 1st inning: NRFI / YRFI by which side was favored, and the NRFI by its closing price
  function rfiBoard(list) {
    var sides = [['NRFI as favorite', 'n', 1], ['NRFI as underdog', 'n', 0], ['YRFI as favorite', 'y', 1], ['YRFI as underdog', 'y', 0]];
    var by = sides.map(newRec), priced = 0;
    var tiers = [['-150 or shorter', function(p) { return p <= -150; }], ['-149 to -101', function(p) { return p > -150 && p <= -101; }],
                 ['+100 to +149', function(p) { return (p >= 100 && p <= 149) || p === -100; }], ['+150 or longer', function(p) { return p >= 150; }]];
    var tr = tiers.map(newRec);
    list.forEach(function(g) {
      var r = g.res['1i'], u = (r.u || {}).rfi, o = ((g.odds || {})['1i'] || {}).nrfi_yrfi || {};
      var f = mlFavSide({ away: o.yrfi, home: o.nrfi });   // 'home' = the NRFI was favored
      if ((r.rfi !== 'Y' && r.rfi !== 'N') || !u || !f) return;
      priced++;
      var nRes = r.rfi === 'N' ? 'W' : 'L', nFav = f === 'home';
      sides.forEach(function(x, i) {
        if ((x[2] === 1) !== (x[1] === 'n' ? nFav : !nFav)) return;
        addRec(by[i], x[1] === 'n' ? nRes : flipRes(nRes), x[1] === 'n' ? u[1] : u[0]);
      });
      for (var i = 0; i < tiers.length; i++) if (tiers[i][1](o.nrfi)) { addRec(tr[i], nRes, u[1]); break; }
    });
    var cards = [boardCard('NRFI / YRFI', 'by the favored side', sides.map(function(x, i) { return boardRow(x[0], by[i], true); }), priced + ' games with a closing NRFI / YRFI price', 'W-L'),
                 boardCard('Odds Tiers', 'NRFI by closing price', tiers.map(function(t, i) { return boardRow(t[0], tr[i], true); }), 'NRFI can&rsquo;t push', 'W-L')];
    var pills = boardState.rows || '';
    return stSectionRows('statsBoard', 'Money Board', pills, '<p class="st-sec-sub">NRFI / YRFI at closing prices</p><div class="st-grid st-grid-2">' + cards.join('') + '</div>');
  }
  function moneyBoard(games, k) {
    var list = graded(games, k), s = anySeg(k);
    if (isRfi(k)) return rfiBoard(list);
    var canMl = hasMl(k) && !isRfi(k), canAts = !periodFamily() || D.sportType === 'baseball' || k === 'game';
    canAts = canAts && list.some(function(g) { var r = g.res[k]; return r.ats && r.ats !== 'NA'; });
    if (!canMl && !canAts) return '';
    // the first pill by default: Spread (the period family: Moneyline)
    var want = boardState.market || (periodFamily() || D.sport === 'ncaabase' ? 'ml' : 'ats');
    var mk = want === 'ats' && canAts ? 'ats' : canMl ? 'ml' : 'ats';
    var cards = [];
    if (mk === 'ml') {
      var groups = { 'Home Fav': newRec(), 'Home Dog': newRec(), 'Road Fav': newRec(), 'Road Dog': newRec() };
      var tiers = [['-150 or shorter', function(p) { return p <= -150; }], ['-149 to -101', function(p) { return p > -150 && p <= -101; }],
                   ['+100 to +149', function(p) { return (p >= 100 && p <= 149) || p === -100; }], ['+150 or longer', function(p) { return p >= 150; }]];
      var tr = tiers.map(newRec), priced = 0;
      list.forEach(function(g) {
        var r = g.res[k], u = (r.u || {}).su, ml = ((g.odds || {})[k] || {}).ml || {};
        if (!r.su || r.su === 'NA' || !u) return;
        var f = mlFavSide(ml);
        if (!f) return;
        priced++;
        var aRes = r.su === 'P' ? 'T' : r.su, hRes = flipRes(aRes);
        addRec(groups[f === 'home' ? 'Home Fav' : 'Home Dog'], hRes, u[1]);
        addRec(groups[f === 'away' ? 'Road Fav' : 'Road Dog'], aRes, u[0]);
        [['away', aRes, u[0]], ['home', hRes, u[1]]].forEach(function(x) {
          for (var i = 0; i < tiers.length; i++) if (tiers[i][1](ml[x[0]])) { addRec(tr[i], x[1], x[2]); break; }
        });
      });
      cards.push(boardCard('Home / Road Fav &amp; Dog', s.tag + ' moneyline by side', boardRowsT(Object.keys(groups).map(function(g) { return [g, groups[g]]; }), 'W-L-T'), priced + ' games with a closing ' + s.tag + ' moneyline', 'W-L-T'));
      cards.push(boardCard('Odds Tiers', s.tag + ' moneyline by closing price', boardRowsT(tiers.map(function(t, i) { return [t[0], tr[i]]; }), 'W-L-T'), 'Ties are 0u, left out of win %', 'W-L-T'));
    } else {
      var B = [['0.5-2.5', 0.5, 2.5], ['3-4.5', 3, 4.5], ['5+', 5, 999]];
      var fav = B.map(newRec), dog = B.map(newRec);
      list.forEach(function(g) {
        var r = g.res[k], u = (r.u || {}).ats, ats = ((g.odds || {})[k] || {}).ats || {};
        var line = (ats.away || {}).line;
        if (!r.ats || r.ats === 'NA' || typeof line !== 'number' || line === 0) return;
        var f = line < 0 ? 'away' : 'home', size = Math.abs(line);
        var aRes = r.ats === 'P' ? 'T' : r.ats, fr = f === 'away' ? aRes : flipRes(aRes), fi = f === 'away' ? 0 : 1;
        for (var i = 0; i < B.length; i++) if (size >= B[i][1] && size <= B[i][2]) {
          addRec(fav[i], fr, u ? u[fi] : fbu(fr));
          addRec(dog[i], flipRes(fr), u ? u[1 - fi] : fbu(flipRes(fr)));
          break;
        }
      });
      cards.push(boardCard('Favorites by line', s.tag + ' ' + spreadWord() + ' cover rate', boardRowsT(B.map(function(b, i) { return ['Favored by ' + b[0], fav[i]]; }), 'W-L-P'), 'Pushes left out of cover %', 'W-L-P'));
      cards.push(boardCard('Underdogs by line', s.tag + ' Spread cover rate', boardRowsT(B.map(function(b, i) { return ['Getting ' + b[0], dog[i]]; }), 'W-L-P'), 'Units at the closing price (-110 when only the line was saved)', 'W-L-P'));
    }
    // the site's market order: Spread · Moneyline (the period family: Moneyline first)
    var mlBtn = '<button class="seg-btn" data-board-mk="ml" aria-pressed="' + (mk === 'ml') + '">Moneyline</button>',
        atsBtn = '<button class="seg-btn" data-board-mk="ats" aria-pressed="' + (mk === 'ats') + '">' + spreadWord() + '</button>';
    var pills = (boardState.rows || '') + (canMl && canAts ? '<div class="seg-toggle" role="group" aria-label="Market">' + (periodFamily() || D.sport === 'ncaabase' ? mlBtn + atsBtn : atsBtn + mlBtn) + '</div>' : '');
    return stSectionRows('statsBoard', 'Money Board', pills, '<p class="st-sec-sub">' + esc(s.tag) + ' ' + (mk === 'ml' ? 'Moneyline' : spreadWord()) + ' at closing prices</p>' +
      '<div class="st-grid st-grid-2">' + cards.join('') + '</div>');
  }

  // ---- Edges: what happens after the opening segment ----
  // Lead-size buckets per sport and segment (Chris's QA spec): [small max,
  // medium max]; bigger = big. MLB's 1st inning: 1 / 2 / 3+.
  var LEAD_CUTS = {
    nhl: { '1p': [1, 2] },
    nba: { '1q': [4, 9], '1h': [6, 12] }, wnba: { '1q': [4, 9], '1h': [6, 12] }, ncaab: { '1h': [6, 14] },
    nfl: { '1q': [3, 7], '1h': [7, 14] }, ncaaf: { '1q': [7, 14], '1h': [7, 16] },
    mlb: { '1i': [1, 2], 'f5': [1, 3] }
  };
  var EDGE_NAME = { '1p': ['Intermission Edge', 'After the 1st period'], '1q': ['Quarter Edge', 'After the 1st quarter'], '1h': ['Halftime Edge', 'At halftime'],
                    'f5': ['F5 Edge', 'After 5 innings'], '1i': ['1st Inning Edge', 'After the 1st inning'] };
  // Best Closers / Biggest Faders need this many games (college plays fewer, against more teams)
  var CLOSER_MIN = { ncaab: 8, ncaaf: 6 };
  // the build sets each bucket to about a third of the games (scripts/lead_cuts.py: D.leadCuts)
  function leadCuts(k) { return (D.leadCuts || {})[k] || (LEAD_CUTS[D.sport] || {})[k]; }
  function edgeSegs() { return D.segments.filter(function(s) { return leadCuts(s.key); }); }
  function fbu(res) { return res === 'W' ? 0.9091 : res === 'L' ? -1 : 0; }   // spreads and totals at -110
  // "in the NBA", "in MLB", "in college basketball"
  function leagueIn() { return { ncaab: 'college basketball', ncaaf: 'college football', mlb: 'MLB', ncaabase: 'college baseball' }[D.sport] || 'the ' + D.label; }
  function segAdj(k) { return k === 'f5' ? 'F5' : seg(k).label.replace(/^1st /, '1st-').toLowerCase(); }
  function brk(k) { return EDGE_NAME[k][1].toLowerCase(); }
  // the break-even American price for a rate: -(p/(1-p))*100 at 50%+, else
  // +((1-p)/p)*100, to the nearest 5; none at 0% or 100%
  function worthAt(p) {
    if (!(p > 0 && p < 1)) return '-';
    var v = Math.round((p >= 0.5 ? -(p / (1 - p)) * 100 : ((1 - p) / p) * 100) / 5) * 5;
    if (Math.abs(v) > 2000) return '-';   // past -2000 / +2000: no price worth quoting
    return (v > 0 ? '+' : '-') + Math.abs(v);
  }
  // {n, cards [{id, title, sub, rows [{label, n, hit}]}], rows (all of them), later {team: rest-of-game {w, l, t, m}}}
  function edgeRows(games, k) {
    var cuts = leadCuts(k);
    var basketball = ['nba', 'wnba', 'ncaab'].indexOf(D.sport) !== -1, football = isFootball(), hockey = D.sport === 'nhl';
    var unit = hockey ? 'goal' : runWords() ? 'run' : 'point';
    function lbl(a, b) { return b === 999 ? a + '+' : a === b ? String(a) : a + '-' + b; }
    var sizes = [[1, cuts[0]], [cuts[0] + 1, cuts[1]], [cuts[1] + 1, 999]];
    var R = {};
    function row(id, label) { return (R[id] = R[id] || { id: id, label: label, n: 0, hit: 0 }); }
    function add(id, label, hit) { var x = row(id, label); x.n++; if (hit) x.hit++; }
    sizes.forEach(function(sz, i) { row('lead' + i, 'Up ' + lbl(sz[0], sz[1]) + ' ' + unit + (sz[0] === 1 && sz[1] === 1 ? '' : 's')); });
    var close = football ? 7 : 5, bigLine = basketball ? 10 : football ? 7 : null;
    var list = graded(games, k).filter(function(g) { return g.state === 'final' && g.as != null && g.hs != null; });
    var later = {};   // team -> rest-of-game record and margin, for the closers lists
    list.forEach(function(g) {
      var r = g.res[k], a = r.sc[0], h = r.sc[1], fa = g.as, fh = g.hs, lead = Math.abs(a - h);
      var leader = a > h ? 'away' : a < h ? 'home' : null, trail = leader === 'away' ? 'home' : 'away';
      var winner = fa > fh ? 'away' : fa < fh ? 'home' : null, fav = gameFav(g);
      var margin = function(side) { return side === 'away' ? fa - fh : fh - fa; };
      var spread = function(side) { return g.fs == null ? null : side === 'home' ? g.fs : -g.fs; };
      if (leader) {
        for (var i = 0; i < sizes.length; i++) if (lead >= sizes[i][0] && lead <= sizes[i][1]) add('lead' + i, null, winner === leader);
        var sp = spread(leader);
        if (sp != null && margin(leader) + sp !== 0) add('cover', 'Leader covers the full-game spread', margin(leader) + sp > 0);
        if (fav && leader !== fav) {
          add('favback', 'Favorite comes back to win', winner === fav);
          var fsp = spread(fav);
          if (fsp != null && margin(fav) + fsp !== 0) add('favcover', 'Favorite still covers the spread', margin(fav) + fsp > 0);
          add('dogwin', 'Underdog holds on to win', winner === leader);
        }
      } else {
        add('tiehome', 'Home team wins', winner === 'home');
        if (fav) add('tiefav', 'Favorite wins', winner === fav);
      }
      // close games at the half (college basketball and football)
      if (k === '1h' && (D.sport === 'ncaab' || football) && lead <= close) {
        add('chome', 'Home team wins', winner === 'home');
        if (fav) {
          add('cfav', 'Favorite wins', winner === fav);
          var csp = spread(fav);
          if (csp != null && margin(fav) + csp !== 0) add('cfavcov', 'Favorite covers the spread', margin(fav) + csp > 0);
        }
        if (bigLine && g.fs != null && Math.abs(g.fs) >= bigLine) {
          var bf = g.fs < 0 ? 'home' : 'away', bm = margin(bf) + spread(bf);
          if (bm !== 0) add('bigfav', 'Big favorite (' + bigLine + '+) covers', bm > 0);
        }
      }
      // does the pace carry: the segment's O/U, then the game's
      if (g.ft != null && fa + fh !== g.ft) {
        var gOver = fa + fh > g.ft;
        if (isRfi(k) && r.rfi) {
          if (r.rfi === 'Y') add('oo', 'Run in the 1st: game goes Over', gOver); else add('uu', 'No run in the 1st: game goes Under', !gOver);
        } else if (r.tot && r.tot !== 'NA' && r.tot !== 'P') {
          if (r.tot === 'O') add('oo', seg(k).tag + ' Over: game goes Over', gOver); else add('uu', seg(k).tag + ' Under: game goes Under', !gOver);
        }
      }
      var tl = (((g.odds || {})[k] || {}).total || {}).line;
      if (k === '1h' && g.ft != null && typeof tl === 'number') {
        var hot = basketball ? (D.sport === 'ncaab' ? 6 : 8) : 7, h1 = a + h, h2 = fa + fh - h1, h2line = g.ft - tl;
        if (h1 >= tl + hot && h2 !== h2line) add('hi', 'Hot 1st half (' + hot + '+ over): 2nd half Under', h2 < h2line);
        if (h1 <= tl - hot && h2 !== h2line) add('lo', 'Cold 1st half (' + hot + '+ under): 2nd half Over', h2 > h2line);
      }
      if (football && k === '1q' && a === 0 && h === 0 && g.ft != null && fa + fh !== g.ft) add('fbq', 'Scoreless 1st quarter: game Under', fa + fh < g.ft);
      var two = g.als && g.hls && g.als.length > 1 && g.hls.length > 1;
      if (hockey && two) {
        var p2 = g.als[1] + g.hls[1];
        if (a + h >= 3) add('hi', '3+ goals in the 1st: 2nd period Under 1.5', p2 < 2);
        if (a + h === 0) add('lo', '0-0 after one: 2nd period Over 1.5', p2 > 1);
      }
      // bounce-back: the segment's loser wins the next stretch
      if (leader) {
        var aN = null, hN = null, next = '';
        if ((k === '1q' || k === '1p') && two) { aN = g.als[1]; hN = g.hls[1]; next = k === '1q' ? '2nd quarter' : '2nd period'; }
        else if (k === '1h' || k === 'f5' || k === '1i') { aN = fa - a; hN = fh - h; next = k === '1h' ? '2nd half' : edgeRest(k); }
        if (aN != null) add('bounce', segAdj(k).replace(/^./, function(c) { return c.toUpperCase(); }) + ' loser wins the ' + next, trail === 'away' ? aN > hN : hN > aN);
      }
      // rest of the game, for the closers lists
      [['away', fa - a, fh - h], ['home', fh - h, fa - a]].forEach(function(x) {
        var t = later[g[x[0]]] = later[g[x[0]]] || { w: 0, l: 0, t: 0, m: 0 };
        if (x[1] > x[2]) t.w++; else if (x[1] < x[2]) t.l++; else t.t++;
        t.m += x[1] - x[2];
      });
    });
    var tied = k === '1h' ? 'Tied at the break' : k === 'f5' ? 'Tied after five' : 'Tied after one';
    var C = [
      { id: 'hold', title: 'Does the ' + segAdj(k) + ' leader hold on?', sub: 'How often the team ahead ' + brk(k) + ' wins the game.', ids: ['lead0', 'lead1', 'lead2', 'cover'] },
      { id: 'trouble', title: 'Favorite in trouble', sub: 'The pregame favorite is behind ' + brk(k) + '.', ids: ['favback', 'favcover', 'dogwin'] },
      { id: 'tied', title: tied, sub: 'Level ' + brk(k) + ': who wins the game?', ids: ['tiehome', 'tiefav'] },
      { id: 'close', title: 'Close games at the half', sub: 'Within ' + close + ' points at halftime.', ids: ['chome', 'cfav', 'cfavcov', 'bigfav'] },
      { id: 'pace', title: 'Does the pace carry?', sub: 'A fast or slow ' + segAdj(k) + ' start, then the rest of the game.', ids: ['oo', 'uu', 'hi', 'lo', 'fbq'] },
      { id: 'bounce', title: 'Bounce-back', sub: 'The team that lost the ' + segAdj(k).replace(/-/g, ' ') + ' wins the next stretch.', ids: ['bounce'] }
    ];
    var cards = C.map(function(c) { return { id: c.id, title: c.title, sub: c.sub, rows: c.ids.filter(function(id) { return R[id] && R[id].n; }).map(function(id) { return R[id]; }) }; })
      .filter(function(c) { return c.rows.length; });
    return { n: list.length, cards: cards, rows: [].concat.apply([], cards.map(function(c) { return c.rows; })), later: later };
  }
  // every finished game's edges per segment, counted once a page load
  var EDGE_CACHE = {};
  function edgeData(k) { return EDGE_CACHE[k] || (EDGE_CACHE[k] = edgeRows(finalGames(), k)); }
  function edgeRest(k) { return k === '1p' ? 'periods 2-3 (and OT)' : k === '1q' ? 'quarters 2-4' : k === 'f5' ? 'innings 6-9' : k === '1i' ? 'innings 2-9' : 'the 2nd half'; }
  // Best Closers / Biggest Faders: each team's record over the rest of the
  // game (after the segment); a minimum of games (college: CLOSER_MIN), win
  // % leaves ties out, ties broken by the average margin
  function closerBoards(k, E, only) {
    E = E || edgeData(k);
    var min = CLOSER_MIN[D.sport] || 3;
    var teams = Object.keys(E.later).filter(function(t) { return D.teams[t] && (!only || only(t)); }).map(function(t) {
      var x = E.later[t], d = x.w + x.l, gp = x.w + x.l + x.t; return { t: t, x: x, p: d ? x.w / d : 0, q: d ? x.l / d : 0, d: d, avg: gp ? x.m / gp : 0 };
    }).filter(function(e) { return e.x.w + e.x.l + e.x.t >= min && e.d; });
    return {
      best: teams.slice().sort(function(a, b) { return b.p - a.p || b.avg - a.avg || (a.t < b.t ? -1 : 1); }),
      worst: teams.slice().sort(function(a, b) { return b.q - a.q || a.avg - b.avg || (a.t < b.t ? -1 : 1); })
    };
  }
  // the games on tonight's slate (football: this week's)
  function slateGames() {
    if (D.schedule === 'week') return (D.weeks || []).length ? weekGames(currentWeek(D.weeks)) : [];
    return (D.games || {})[todayET()] || [];
  }
  function playsNow(slug) { return slateGames().filter(function(g) { return g.away === slug || g.home === slug; })[0] || null; }
  var NOW_WORD = function() { return D.schedule === 'week' ? 'Plays this week' : 'Plays tonight'; };
  function teamCell(slug) { return teamLink(slug, badge(slug, 22) + '<span class="st-abbr">' + esc(tcode(slug)) + '</span>'); }
  function closerRow(e, key) {
    return stRow(teamCell(e.t), e.x.w + '-' + e.x.l + '-' + e.x.t, Math.round(100 * e[key]) + '%',
      '<span class="st-u">' + (playsNow(e.t) ? '<span class="ed-now">' + NOW_WORD() + '</span>' : '') + '</span>', 'st-team');
  }
  // a situation card: rows under 10 games hidden (with a note)
  function edgeCard(c, flag) {
    var shown = c.rows.filter(function(x) { return x.n >= 10; }), hid = c.rows.length - shown.length;
    if (!shown.length) return '';   // nothing to show: no card
    var rows = shown.map(function(x) {
      var p = x.hit / x.n;
      return stRow(x.label, String(x.n), Math.round(100 * p) + '%', '<span class="st-u">' + worthAt(p) + '</span>');
    });
    return stCard(c.title, c.sub, (rows.length ? stHead('Games', 'How often', 'Worth it at') + lockRows(rows, flag) : '') +
      (hid ? '<p class="st-note">' + (rows.length ? hid + ' more row' + (hid === 1 ? '' : 's') + ' under 10 games, hidden for now.' : 'Under 10 games so far, hidden for now.') + '</p>' : ''), '', 'ed-card');
  }
  // Watch tonight (football: this week): the top-5 closers and faders on the slate
  function watchCard(B, flag) {
    var rows = [];
    [['best', 'Closer', 'p'], ['worst', 'Fader', 'q']].forEach(function(x) {
      B[x[0]].slice(0, 5).forEach(function(e, i) {
        var g = playsNow(e.t);
        if (!g) return;
        var opp = g.away === e.t ? g.home : g.away;
        rows.push(stRow(teamCell(e.t), x[1] + ' #' + (i + 1), Math.round(100 * e[x[2]]) + '%',
          '<span class="st-u">' + (g.away === e.t ? '@ ' : 'vs ') + esc(tcode(opp)) + '</span>', 'st-team'));
      });
    });
    if (!rows.length) return '';   // no closer or fader on the slate: no card
    var wk = D.schedule === 'week';
    var title = wk ? 'Watch this week' : 'Watch tonight &middot; ' + new Date(todayET() + 'T12:00:00Z').toLocaleDateString('en-US', { weekday: 'short', month: 'short', day: 'numeric', timeZone: 'UTC' });
    return stCard(title, 'Top-5 closers and faders ' + (wk ? 'playing this week' : 'on tonight&rsquo;s slate') + '.',
      stHead('Rank', 'Rate', 'Game') + lockRows(rows, flag), '', 'st-wide');
  }
  // the hub's Number: how a row reads as a sentence ("71% of teams up 5-9 points after the 1st quarter win the game")
  function edgeSay(x, k) {
    var b = brk(k), m = /^lead/.test(x.id) ? 'of teams ' + x.label.toLowerCase() + ' ' + b + ' win the game' : {
      favback: 'of favorites trailing ' + b + ' come back to win', dogwin: 'of underdogs leading ' + b + ' hold on to win',
      tiehome: 'of games tied ' + b + ' are won by the home team', tiefav: 'of games tied ' + b + ' are won by the favorite'
    }[x.id];
    return m || b + ': ' + x.label.replace(/^./, function(c) { return c.toLowerCase(); });
  }

  // the page's segment toggle, pinned under the header like Matchups / Odds;
  // the Full Run's pills last, in the Premium style
  function statsSegBar(k) {
    // no NHL 2nd / 3rd Period pills (Chris, Nov 28: as on Streaks and Due Factor)
    var segs = D.segments.concat((D.fullRun || []).filter(function(s) { return s.key !== '2p' && s.key !== '3p'; }));
    return segs.length > 1 ? '<div class="ob-stick st-stick" id="stStick"><div class="sport-seg-row odds-controls"><div class="seg-toggle" id="statsSeg">' +
      segs.map(function(s) { return segPill(s, s.key === k, !!frSeg(s.key), 'data-seg'); }).join('') + '</div></div></div>' : '';
  }
  function statsK() { return frSeg(SEG_CUR) ? SEG_CUR : getSeg(); }
  // a Full Run segment's games in the first segments' shape (res[k],
  // odds[k]), so the Overview's cards count them the same way. lined: only
  // the games with a line, the ML only where it was priced (records count
  // only games with a line for the market); NHL's 2nd / 3rd period have no
  // lines, so every game
  function frView(games, k, lined) {
    return games.map(function(g) {
      var r = (g.fr || {})[k], res = {}, odds = {};
      if (!r) return null;
      if (lined && k !== '2p' && k !== '3p') {
        if (!(r.u || {}).su) { r = Object.assign({}, r); delete r.su; }
        if (!r.su && !r.ats && !r.tot) return null;
      }
      res[k] = r; odds[k] = (g.fo || {})[k];
      return Object.assign({}, g, { res: res, odds: odds });
    }).filter(Boolean);
  }
  function wireStatsSeg(draw) {
    var segEl = document.getElementById('statsSeg');
    if (segEl) segEl.onclick = function(e) { var b = e.target.closest('[data-seg]'); if (b) { setSeg(b.getAttribute('data-seg')); draw(); } };
    stickBelowNav(document.getElementById('stStick'));
  }
  function noStats() { app.innerHTML = emptyNote('No ' + esc(D.label) + ' games loaded yet - stats appear once games are played.'); }
  function keepPlace(anchor) {
    var keep = anchor ? { id: anchor.id, top: anchor.getBoundingClientRect().top } : null;
    return function() { if (keep) { var el = document.getElementById(keep.id); if (el) window.scrollBy(0, el.getBoundingClientRect().top - keep.top); } };
  }
  function splitsStandout(k) { var e = leagueSit(); return e && e.standout ? e.standout(k) : null; }
  // /stats/: Season Results, Leaders, Money Board, Scoring. Each section
  // has its own pills under its heading (Chris, Nov 29): Segment, Range
  // (Season · This week · Last week · Postseason), % | Units (the cards show
  // one, % by default), then its market pills; Scoring: Segment only
  var SS = {};
  function statsSegList() {
    // no NHL 2nd / 3rd Period pills (Chris, Nov 28: as on Streaks and Due Factor)
    return D.segments.concat((D.fullRun || []).filter(function(s) { return s.key !== '2p' && s.key !== '3p'; }));
  }
  function ssState(id) {
    var segs = statsSegList(), st = SS[id] || (SS[id] = { k: null, tf: { mode: tfDefault(), wk: '' }, view: 'pct' });
    if (!segs.some(function(x) { return x.key === st.k; })) st.k = (segs[0] || {}).key;
    return st;
  }
  function ssRows(id, st, parts) {
    function row(label, attr, opts, cur) {
      return '<div class="seg-toggle st-row-pills" role="group" aria-label="' + label + '">' + opts.map(function(o) {
        return '<button class="seg-btn" data-ss="' + id + '" ' + attr + '="' + o[0] + '" aria-pressed="' + (o[0] === cur) + '">' + o[1] + '</button>';
      }).join('') + '</div>';
    }
    var segs = statsSegList(), out = '';
    if (segs.length > 1) out += row('Segment', 'data-ss-seg', segs.map(function(x) { return [x.key, esc(segName(x))]; }), st.k);
    if (parts.range) {
      var weekly = weeklySport();
      out += '<div class="st-row-range">' + row('Range', 'data-ss-tf', [['all', 'Season']].concat(SP.which === 'this' ? [['week', 'This week'], ['lastweek', 'Last week']] : []).concat(hasPost() ? [['post', 'Postseason']] : []), st.tf.mode) +
        (weekly && SP.which === 'this' ? '<select class="conf-select tf-week" data-ss="' + id + '" data-ss-wk aria-label="Pick a week"><option value="">Week&hellip;</option>' +
          startedWeeks().map(function(w) { return '<option value="' + esc(w.key) + '"' + (st.tf.mode === 'wk' && st.tf.wk === w.key ? ' selected' : '') + '>' + esc(w.label) + '</option>'; }).join('') + '</select>' : '') + '</div>';
    }
    if (parts.view) out += row('Show', 'data-ss-view', [['pct', '%'], ['units', 'Units']], st.view);
    return out;
  }
  function renderStats() {
    if (!D.season || !allDates().length) { noStats(); return; }
    function draw(anchor) {
      var back = keepPlace(anchor);
      // Season Results
      var a = ssState('statsSeason'), k = a.k, fr = !!frSeg(k), range = tfRange(a.tf), games = leagueOnly(fr ? frView(range.games, k, true) : range.games), N = graded(games, k).length;
      var cards = seasonCards(games, k);
      var season = stSectionRows('statsSeason', 'Season Results <small class="st-count">' + N + ' game' + (N === 1 ? '' : 's') + '</small>', ssRows('statsSeason', a, { range: 1, view: 1 }), range.line +
        (N ? '<div class="st-grid">' + cards.map(function(c) { return cardHtml(c, N); }).join('') + '</div>' +
          (seasonMarked(cards, N) ? '<p class="st-foot"><sup>*</sup> Some games had no line for this market (books don&rsquo;t always post it, e.g. a 1H moneyline on a big favorite), so they aren&rsquo;t counted.</p>' : '')
          : emptyNote('No graded games in this range yet.')), 'st-v-' + a.view);
      // Leaders
      var l = ssState('leaders');
      var leaders = statsLeaders(l.k, l, ssRows('leaders', l, { range: 1, view: 1 }));
      // Money Board
      var m = ssState('statsBoard'), mfr = !!frSeg(m.k), mr = tfRange(m.tf);
      boardState.view = m.view; boardState.rows = ssRows('statsBoard', m, { range: 1, view: 1 });
      var board = moneyBoard(mfr ? frView(mr.games, m.k, true) : mr.games, m.k);
      if (!board) board = stSectionRows('statsBoard', 'Money Board', boardState.rows, emptyNote('No Money Board for this segment.'));
      // Scoring: Segment only (the season)
      var c = ssState('statsScoring'), cfr = !!frSeg(c.k);
      var scoring = stSectionRows('statsScoring', 'Scoring', ssRows('statsScoring', c, {}), D.sport === 'nhl' && c.k === '1p' ? goalStats(finalGames()) : '<div id="statsScoringBody"></div>');
      app.innerHTML = season + leaders + board + scoring;
      var lm = document.getElementById('leadMkt');
      if (lm) lm.onclick = function(e) { var b = e.target.closest('[data-lead]'); if (b) { LEAD_MK = b.getAttribute('data-lead'); draw(document.getElementById('leaders')); } };
      app.querySelectorAll('[data-ss]').forEach(function(b) {
        var id = b.getAttribute('data-ss'), st = SS[id];
        function redraw() { draw(document.getElementById(id)); }
        if (b.hasAttribute('data-ss-wk')) { b.onchange = function() { st.tf = b.value ? { mode: 'wk', wk: b.value } : { mode: 'all', wk: '' }; redraw(); }; return; }
        b.onclick = function() {
          if (b.hasAttribute('data-ss-seg')) st.k = b.getAttribute('data-ss-seg');
          else if (b.hasAttribute('data-ss-tf')) st.tf = { mode: b.getAttribute('data-ss-tf'), wk: '' };
          else if (b.hasAttribute('data-ss-view')) st.view = b.getAttribute('data-ss-view');
          redraw();
        };
      });
      app.querySelectorAll('[data-board-mk]').forEach(function(b) { b.onclick = function() { boardState.market = b.getAttribute('data-board-mk'); draw(document.getElementById('statsBoard')); }; });
      if (!(D.sport === 'nhl' && c.k === '1p')) renderScoring(cfr ? frView(finalGames(), c.k, false) : finalGames(), c.k);
      wireTips(app);
      back();
    }
    draw();
    // the Teams index's "All leaders" link
    if (location.hash === '#leaders') { var lh = document.getElementById('leaders'); if (lh) lh.scrollIntoView({ block: 'start' }); }
  }

  // Stats Overview "Leaders": market pills, then Top 5 / Bottom 5 (10+
  // games), the Teams index Leaders' rows: rank · logo · team · % (record) ·
  // units. Ranked by units where most teams have prices, else by the %.
  var LEAD_MK = null, LEAD_MIN = 10;
  function statsLeaders(k, st, rows) {
    st = st || { tf: { mode: 'all', wk: '' }, view: 'units' };
    var R = tfRange(st.tf), inRange = {};
    R.games.forEach(function(g) { inRange[g.id] = 1; });
    var season = st.tf.mode === 'all', min = season ? LEAD_MIN : 1;
    var ps = frSeg(k) ? frMarkets(k).filter(function(p) { return p.m !== 'gpg'; }).map(function(p) {
      return { k: p.k, m: p.m, label: p.m === 'per' ? 'Result' : p.m === 'ml' ? 'Moneyline' : p.m === 'ats' ? spreadWord() : 'Total' };
    }) : periodFamily() ? tmMarkets() : tmMarkets(k);
    if (!ps.length) return '';
    var p = ps.filter(function(x) { return x.k + '|' + x.m === LEAD_MK; })[0] || ps[0];
    LEAD_MK = p.k + '|' + p.m;
    var list = Object.keys(D.teams).map(function(s) { return { s: s, a: tmAgg(s, p.k, p.m, 'all', teamGames(s).filter(function(g) { return inRange[g.id]; })) }; })
      .filter(function(x) { return x.a.gp >= min && x.a.pct != null; });
    // % | Units (Chris, Nov 29): ranked and shown by the one picked (Units: priced games only)
    var byU = st.view === 'units';
    if (byU) list = list.filter(function(x) { return x.a.priced; });
    list.sort(function(x, y) { return byU ? y.a.units - x.a.units : y.a.pct - x.a.pct || y.a.gp - x.a.gp; });
    function row(x, i) {
      return '<li><a class="tll-row sl-row" href="' + teamUrl(x.s) + '"><span class="tll-rank">' + (i + 1) + '</span>' + badge(x.s, 20) +
        '<span class="tll-name">' + nameHtml(x.s) + '</span>' + (byU ? '<span class="tll-val">' + tmUnits(x.a) + ' <span class="tll-sub">(' + tpRec(x.a, p.m) + ')</span></span>'
          : '<span class="tll-val">' + tmPct(x.a.pct) + ' <span class="tll-sub">(' + tpRec(x.a, p.m) + ')</span></span>') + '</a></li>';
    }
    function card(title, rows) {
      return '<div class="st-card tll-card"><div class="st-head"><h4>' + esc(title) + '</h4></div><ol class="tll-list">' + rows.join('') + '</ol></div>';
    }
    var pills = '<div class="seg-toggle" id="leadMkt">' + ps.map(function(x) {
      return '<button class="seg-btn" data-lead="' + x.k + '|' + x.m + '" aria-pressed="' + (x === p) + '">' + esc((periodFamily() && ps.some(function(y) { return y.k !== x.k; }) && x.label.indexOf(segTag(x.k)) !== 0 ? segTag(x.k) + ' ' : '') + x.label) + '</button>';
    }).join('') + '</div>';
    var n = Math.min(5, Math.floor(list.length / 2)), what = byU ? 'Units' : TM_INFO[p.m].pct;
    var body = list.length < 2 ? emptyNote(season ? 'Leaders show once teams have played ' + LEAD_MIN + ' games.' : 'No games in this range yet.')
      : '<div class="ldr-grid">' + card('Top 5 · ' + what, list.slice(0, n).map(row)) +
        card('Bottom 5 · ' + what, list.slice(-n).reverse().map(row)) + '</div>' +
        '<p class="st-foot">Ranked by ' + what.toLowerCase() + '.' + (season ? ' ' + LEAD_MIN + '+ games.' : '') + '</p>';
    return stSectionRows('leaders', 'Leaders', (rows || '') + pills, body);
  }

  // /stats/day-of-week/ (Chris, Dec 1; Dec 3 cleanup). Two views on one page:
  //   All Games (the default): the league on the picked day, a row per segment and a
  //     column per market, both sides of each market with record · % · units at the
  //     closing price, then a Home / Away block.
  //   Teams: every team ranked on the picked day in one segment and market. No minimum:
  //     teams with 0 decided games at the bottom with "-". No sample tags or footnote (Chris, Dec 3).
  // Daily sports pick Mon-Sun (opens on today). NFL and College Football (Chris, Dec 3
  // pm): every day separately, only the days with a game this season, in game-week
  // order (Tue, Wed, Thu, Fri, Sat, Sun, Mon). ?view=all|teams&day=mon..sun.
  // College Teams: 50 teams, then More (50 at a time), and the conference dropdown.
  // A game's day is its start date in ET. Nothing here grades a game: it tallies the
  // results and units already on each game (res / fr, u).
  var DW_DAYS = [[1, 'mon', 'Mon', 'Monday'], [2, 'tue', 'Tue', 'Tuesday'], [3, 'wed', 'Wed', 'Wednesday'], [4, 'thu', 'Thu', 'Thursday'],
                 [5, 'fri', 'Fri', 'Friday'], [6, 'sat', 'Sat', 'Saturday'], [0, 'sun', 'Sun', 'Sunday']];
  var DW_PAGE = 50;
  var DW = { day: null, mk: null, view: null, q: '', shown: DW_PAGE, dir: 1 };   // dir -1: worst first (Chris, Dec 18)
  function dwDay(d) { return new Date(d + 'T12:00:00Z').getUTCDay(); }
  function dwFootball() { return D.sport === 'nfl' || D.sport === 'ncaaf'; }
  // the picks: [key, pill, words for "on ___", weekday numbers]
  function dwPicks() {
    var days = dwFootball() ? [2, 3, 4, 5, 6, 0, 1].map(function(n) { return DW_DAYS.filter(function(x) { return x[0] === n; })[0]; }) : DW_DAYS;
    return days.map(function(x) { return [x[1], x[2], x[3] + 's', [x[0]]]; });
  }
  function dwGameDate(g, d) { return g.start ? etDay(g.start) : d; }
  // every game in the season with its ET date, once
  function dwAll() {
    var out = [];
    allDates().forEach(function(d) { D.games[d].forEach(function(g) { out.push({ g: g, d: dwGameDate(g, d) }); }); });
    return out;
  }
  // a game was played: some segment graded (postponed / cancelled games never are)
  function dwPlayed(g) {
    return Object.keys(g.res || {}).concat(Object.keys(g.fr || {})).some(function(k) { var r = segRes(g, k); return r && r.sc && !r.na; });
  }
  function dwPick(key) { return dwPicks().filter(function(p) { return p[0] === key; })[0]; }
  function dwIn(pick, d) { return pick[3].indexOf(dwDay(d)) !== -1; }
  function dwUrl() {
    try {
      var u = new URL(location.href);
      u.searchParams.set('view', DW.view === 'teams' ? 'teams' : 'all');
      u.searchParams.set('day', DW.day);
      history.replaceState(history.state, '', u.pathname + u.search + u.hash);
    } catch (e) {}
  }
  // the segments (rows) and markets (columns) of the All Games table: only what the
  // site grades. Fav / Dog: the closing spread (spread sports), the closing moneyline
  // (NHL, MLB); a pick'em is neither (its own PK count)
  function dwSegs() {
    var want = D.sport === 'nhl' ? ['1p', 'game'] : D.sport === 'mlb' ? ['1i', 'f5', 'game'] : ['1q', '1h', '2h', 'game'];
    return want.filter(function(k) { return !!anySeg(k); });
  }
  function dwCols(k) {
    if (isRfi(k)) return [{ m: 'rfi', label: 'NRFI / YRFI' }];
    if (D.sport === 'nhl') return [{ m: 'ml', label: 'Moneyline' }, { m: 'ats', label: 'Puck Line' }, { m: 'tot', label: 'Total' }, { m: 'btts', label: 'BTTS' }];
    if (runWords()) return [{ m: 'ats', label: 'Run Line' }, { m: 'ml', label: 'Moneyline' }, { m: 'tot', label: 'Total' }];
    return [{ m: 'ats', label: 'Spread' }, { m: 'ml', label: 'Moneyline' }, { m: 'tot', label: 'Total' }];
  }
  function dwAllCols() {
    var seen = {}, out = [];
    dwSegs().forEach(function(k) { dwCols(k).forEach(function(c) { if (!seen[c.m]) { seen[c.m] = 1; out.push(c); } }); });
    return out;
  }
  // 'away' | 'home' | 'pk' | null (no line)
  function dwFav(g, k) {
    var o = segOdds(g, k) || {};
    if (periodFamily()) {
      var ml = o.ml || {};
      if (typeof ml.away !== 'number' || typeof ml.home !== 'number') return null;
      return mlFavSide(ml) || 'pk';
    }
    var line = ((o.ats || {}).away || {}).line;
    if (typeof line !== 'number') return null;
    return line === 0 ? 'pk' : line < 0 ? 'away' : 'home';
  }
  function dwRec() { return { w: 0, l: 0, t: 0, u: 0, pr: 0 }; }
  function dwAdd(r, res, u) {
    if (res === 'W') r.w++; else if (res === 'L') r.l++; else r.t++;
    if (u != null) { r.u += u; r.pr++; }
  }
  // one segment x market over a set of games: {sides: [[label, rec]], pk, n (graded, with a line)}
  function dwCell(games, k, m) {
    var c = { n: 0, pk: 0, sides: null };
    var A = dwRec(), B = dwRec(), labels;
    if (m === 'tot') labels = ['Over', 'Under'];
    else if (m === 'btts') labels = ['Yes', 'No'];
    else if (m === 'rfi') labels = ['NRFI', 'YRFI'];
    else labels = ['Fav', 'Dog'];
    var any = false;
    games.forEach(function(g) {
      var r = segRes(g, k);
      if (!r || !r.sc || r.na) return;
      var u = r.u || {}, o = segOdds(g, k) || {};
      if (m === 'ml' || m === 'ats') {
        var x = m === 'ml' ? r.su : r.ats;
        if (!x || x === 'NA') return;
        if (m === 'ml' && frSeg(k) && !u.su) return;   // the Full Run's ML: only where it was priced
        if (m === 'ats' && !u.ats && !o.ats) return;
        var f = dwFav(g, k);
        if (!f) return;
        any = true;
        c.n++;
        if (f === 'pk') { c.pk++; return; }
        var aRes = x === 'P' ? 'T' : x, hRes = flipRes(aRes), fi = f === 'away' ? 0 : 1, fRes = f === 'away' ? aRes : hRes;
        var us = m === 'ml' ? u.su : u.ats, fb = m === 'ats' && !us;
        dwAdd(A, fRes, us ? us[fi] : fb ? fbUnits(fRes) : null);
        dwAdd(B, flipRes(fRes), us ? us[1 - fi] : fb ? fbUnits(flipRes(fRes)) : null);
      } else if (m === 'tot') {
        if (!r.tot || r.tot === 'NA') return;
        var oRes = r.tot === 'O' ? 'W' : r.tot === 'U' ? 'L' : 'T';
        any = true; c.n++;
        dwAdd(A, oRes, u.tot ? u.tot[0] : o.total ? fbUnits(oRes) : null);
        dwAdd(B, flipRes(oRes), u.tot ? u.tot[1] : o.total ? fbUnits(flipRes(oRes)) : null);
      } else if (m === 'btts') {
        if (r.btts !== 'Y' && r.btts !== 'N') return;
        any = true; c.n++;
        dwAdd(A, r.btts === 'Y' ? 'W' : 'L', u.btts ? u.btts[0] : null); dwAdd(B, r.btts === 'N' ? 'W' : 'L', u.btts ? u.btts[1] : null);
      } else if (m === 'rfi') {
        if (r.rfi !== 'Y' && r.rfi !== 'N') return;
        any = true; c.n++;
        dwAdd(A, r.rfi === 'N' ? 'W' : 'L', u.rfi ? u.rfi[1] : null); dwAdd(B, r.rfi === 'Y' ? 'W' : 'L', u.rfi ? u.rfi[0] : null);
      }
    });
    if (any) c.sides = [[labels[0], A], [labels[1], B]];
    return c;
  }
  // Home / Away: who covered and who won, neutral sites left out
  function dwHa(games, k, m) {
    var H = dwRec(), A = dwRec(), n = 0;
    games.forEach(function(g) {
      if (g.neutral) return;
      var r = segRes(g, k);
      if (!r || !r.sc || r.na) return;
      var u = r.u || {}, o = segOdds(g, k) || {}, x = m === 'ml' ? r.su : r.ats;
      if (!x || x === 'NA') return;
      if (m === 'ml' && frSeg(k) && !u.su) return;
      if (m === 'ats' && !u.ats && !o.ats) return;
      var aRes = x === 'P' ? 'T' : x, us = m === 'ml' ? u.su : u.ats, fb = m === 'ats' && !us;
      n++;
      dwAdd(H, flipRes(aRes), us ? us[1] : fb ? fbUnits(flipRes(aRes)) : null);
      dwAdd(A, aRes, us ? us[0] : fb ? fbUnits(aRes) : null);
    });
    return n ? { n: n, sides: [[m === 'ml' ? 'Home won' : 'Home covered', H], [m === 'ml' ? 'Away won' : 'Away covered', A]] } : null;
  }
  function dwPctTxt(r) { return r.w + r.l ? Math.round(100 * r.w / (r.w + r.l)) + '%' : '-'; }
  function dwUnitsTxt(r) { return r.pr ? '<span class="tm-u ' + unitCls(r.u) + '">' + fmtUnits(r.u) + '</span>' : '<span class="tm-u">-</span>'; }
  function dwSide(lbl, r, byU, tieWord) {
    var rec = r.w + '-' + r.l + (tieWord ? '-' + r.t : '');
    return '<div class="dw-side"><span class="dw-sl">' + esc(lbl) + '</span> <span class="mono">' + rec + '</span>' +
      ' &middot; <span class="' + (byU ? 'dw-dim' : 'dw-key') + '">' + dwPctTxt(r) + '</span>' +
      ' &middot; <span class="' + (byU ? 'dw-key' : 'dw-dim') + '">' + dwUnitsTxt(r) + '</span></div>';
  }
  // the table: a row per segment, a column per market. rowsLocked: the segments past the
  // first are Premium (access.json days-segment), blurred with an unlock button
  // the gold Premium bar (Chris, Dec 14: "blurred but doesn't say why"; scripts/toplock_client.js draws the same one)
  function pmBar(txt) {
    var st = window.RTYBAccess && window.RTYBAccess.getState ? window.RTYBAccess.getState() : 'guest', guest = st === 'guest';
    return '<div class="pm-bar"><span class="pm-bar-tag">Premium</span><span class="pm-bar-txt">' + txt + '</span>' +
      '<a class="pm-bar-go" href="' + ROOT + (guest ? 'register/' : 'pricing/') + '?next=' + encodeURIComponent(location.pathname) + '">' + (guest ? 'Join free' : 'Go Premium') + ' &rarr;</a></div>';
  }
  function dwTable(cols, rows, byU, cellFn, locked) {
    var head = '<tr><th scope="col">Segment</th>' + cols.map(function(c) { return '<th scope="col">' + esc(c.label) + '</th>'; }).join('') + '</tr>';
    var body = rows.map(function(k, i) {
      var lock = locked && i > 0;
      return (lock && i === 1 ? '<tr class="pm-bar-row"><td colspan="' + (cols.length + 1) + '">' + pmBar('Every segment, every day, sorted your way.') + '</td></tr>' : '') +
        '<tr' + (lock ? ' class="dw-lock" aria-hidden="true"' : '') + '><th scope="row">' + esc(segName(anySeg(k) || { key: k })) + '</th>' +
        cols.map(function(c) { var h = cellFn(k, c, lock); return '<td data-label="' + esc(c.label) + '"' + (h.indexOf('<span class="dw-na">') === 0 ? ' class="dw-td-na"' : '') + '>' + h + '</td>'; }).join('') + '</tr>';
    }).join('');
    return '<div class="dw-scroll"><table class="dw-table">' + '<thead>' + head + '</thead><tbody>' + body + '</tbody></table></div>';
  }
  function dwLocked() {
    // access.js's state; before it loads, the account itself (locked unless Premium)
    var A = window.RTYBAccess, u = null;
    if (A && A.getState) return A.getState() !== 'premium';
    try { u = window.rtybAccount && window.rtybAccount.get ? window.rtybAccount.get() : JSON.parse(localStorage.getItem('rtyb-user') || 'null'); } catch (e) {}
    return !(u && u.premium);
  }
  var DW_DRAW = null;
  function renderDays() {
    if (!D.season || !allDates().length) { noStats(); return; }
    var picks = dwPicks(), today = todayET(), all = dwAll();
    var counts = {};   // games (any state) per pick: a pick with none this season is disabled (football: left out)
    picks.forEach(function(p) { counts[p[0]] = all.filter(function(x) { return dwIn(p, x.d); }).length; });
    if (dwFootball() && picks.some(function(p) { return counts[p[0]]; })) picks = picks.filter(function(p) { return counts[p[0]]; });
    if (DW.view == null) {
      var q = new URLSearchParams(location.search);
      DW.view = q.get('view') === 'teams' ? 'teams' : 'all';
      var want = (q.get('day') || '').toLowerCase();
      if (dwPick(want) && counts[want]) DW.day = want;
    }
    if (!DW.day) {
      var tn = dwDay(today);
      // today, or the next day of the week that has games this season
      var p0 = null;
      for (var i = 0; i < 7 && !p0; i++) {
        var nn = (tn + i) % 7;
        p0 = picks.filter(function(p) { return p[3][0] === nn && counts[p[0]]; })[0] || null;
      }
      DW.day = (p0 || picks[0])[0];
    }
    DW_DRAW = function() { draw(document.getElementById('dayOfWeek')); };   // the season picker redraws: one listener, the latest draw
    if (!window.__dwAccess) { window.__dwAccess = true; document.addEventListener('rtyb-access', function() { if (DW_DRAW) DW_DRAW(); }); }
    function draw(anchor) {
      var back = keepPlace(anchor);
      var pick = dwPick(DW.day) || picks[0], st = ssState('days'), byU = st.view === 'units';
      var onDay = all.filter(function(x) { return dwIn(pick, x.d); });
      var played = onDay.filter(function(x) { return dwPlayed(x.g); });
      var isToday = dwIn(pick, today), slate = tmSlate().length;
      var dayPills = '<div class="seg-toggle st-row-pills" role="group" aria-label="Day" id="dwDays">' + picks.map(function(p) {
        var off = !counts[p[0]];
        return '<button class="seg-btn" data-dw-day="' + p[0] + '" aria-pressed="' + (p[0] === pick[0]) + '"' + (off ? ' disabled title="No games on this day this season"' : '') + '>' + esc(p[1]) + '</button>';
      }).join('') + '</div>';
      var viewPills = '<div class="seg-toggle st-row-pills" role="group" aria-label="View" id="dwView">' +
        [['all', 'All Games'], ['teams', 'Teams']].map(function(v) { return '<button class="seg-btn" data-dw-view="' + v[0] + '" aria-pressed="' + (DW.view === v[0]) + '">' + v[1] + '</button>'; }).join('') + '</div>';
      var unitPills = '<div class="seg-toggle st-row-pills" role="group" aria-label="Show">' + [['pct', '%'], ['units', 'Units']].map(function(o) {
        return '<button class="seg-btn" data-ss="days" data-ss-view="' + o[0] + '" aria-pressed="' + (o[0] === st.view) + '">' + o[1] + '</button>';
      }).join('') + '</div>';
      var tonightTag = isToday && slate ? ' <span class="dw-tag"><span class="dw-w">Today</span></span>' : '';   // Chris, Dec 14: Today, not Tonight
      var body, rows;
      if (DW.view === 'all') {
        rows = viewPills + dayPills + unitPills;
        var games = leagueOnly(played.map(function(x) { return x.g; }));
        var segsK = dwSegs(), cols = dwAllCols(), locked = dwLocked();
        var n = games.length, word = pick[2];
        var sample = '<p class="dw-sample">' + esc(word) + ' this season: <b>' + n + ' game' + (n === 1 ? '' : 's') + '</b>' + tonightTag + '</p>';
        var pkN = 0, notes = [];
        var table = dwTable(cols, segsK, byU, function(k, c, lock) {
          var ok = dwCols(k).some(function(x) { return x.m === c.m; });
          if (!ok) return '<span class="dw-na">-</span>';
          var cell = dwCell(games, k, c.m);
          if (!cell.sides) return '<span class="dw-na">-</span>';
          if (!lock) pkN += cell.pk;
          var tie = c.m === 'ml' || c.m === 'ats' || c.m === 'tot';
          return cell.sides.map(function(s) { return dwSide(s[0], s[1], byU, tie && cell.sides.some(function(z) { return z[1].t; })); }).join('') +
            (cell.pk ? '<div class="dw-pk">PK: ' + cell.pk + '</div>' : '');
        }, locked);
        // Home / Away: Spread (Run Line / Puck Line) and Moneyline, the same segments
        var haCols = [{ m: 'ats', label: (spreadWord() === 'Spread' ? 'Spread' : spreadWord()) + ': who covered' }, { m: 'ml', label: 'Moneyline: who won' }];
        var neutral = games.filter(function(g) { return g.neutral; }).length;
        var haSegs = segsK.filter(function(k) { return !isRfi(k); });
        var ha = dwTable(haCols, haSegs, byU, function(k, c, lock) {
          if (!dwCols(k).some(function(x) { return x.m === c.m; })) return '<span class="dw-na">-</span>';
          var h = dwHa(games, k, c.m);
          if (!h) return '<span class="dw-na">-</span>';
          return h.sides.map(function(s) { return dwSide(s[0], s[1], byU, s[1].t || h.sides[0][1].t || h.sides[1][1].t); }).join('');
        }, locked);
        if (pkN) notes.push("PK: pick'ems, left out of Fav / Dog.");
        notes.push('Ties and pushes are in the record (the last number) and left out of the %. Units at the closing price; a push is 0u.');
        body = sample +
          (n ? table +
            '<h3 class="dw-h3">Home / Away</h3>' + ha +
            '<p class="st-foot">' + (neutral ? 'Neutral: ' + neutral + ' game' + (neutral === 1 ? '' : 's') + ' at a neutral site, left out of Home / Away. ' : '') + notes.join(' ') + '</p>'
            : emptyNote('No graded games on ' + esc(word.toLowerCase()) + ' yet this season.'));
      } else {
        var k = st.k;
        var ps = frSeg(k) ? frMarkets(k).filter(function(p) { return p.m !== 'gpg' && p.m !== 'per'; }).map(function(p) {
          return { k: p.k, m: p.m, label: p.m === 'ml' ? 'Moneyline' : p.m === 'ats' ? spreadWord() : 'Total' };
        }) : tmMarkets(k);
        var mks = '';
        if (ps.length) {
          var p = ps.filter(function(x) { return x.k + '|' + x.m === DW.mk; })[0] || ps[0];
          DW.mk = p.k + '|' + p.m;
          mks = '<div class="seg-toggle st-row-pills" role="group" aria-label="Market" id="dwMkt">' + ps.map(function(x) {
            return '<button class="seg-btn" data-dw-mk="' + x.k + '|' + x.m + '" aria-pressed="' + (x === p) + '">' + esc(x.label) + (x === p ? ' <span class="arrow">' + (DW.dir < 0 ? '▲' : '▼') + '</span>' : '') + '</button>';
          }).join('') + '</div>';
        }
        rows = viewPills + dayPills + ssRows('days', st, { view: 1 }) + mks;
        if (!ps.length) body = emptyNote('No markets for this segment yet.');
        else {
          var ids = {};
          onDay.forEach(function(x) { ids[x.g.id] = 1; });
          var tonight = {};
          if (isToday) tmSlate().forEach(function(g) { tonight[g.away] = 1; tonight[g.home] = 1; });
          // college: the conference dropdown (shared with Matchups, Odds and Streaks)
          // every market of the segment per team: desktop shows them all as columns (Chris, Dec 3 pm:
          // option A), phones the picked one. The picked market (DW.mk) ranks the list.
          function agg(s, x, gs) {
            var a = tmAgg(s, x.k, x.m, 'all', gs);
            a.dec = x.m === 'ml3' || x.m === 'per' ? a.gp : a.w + a.l;
            return a;
          }
          var list = Object.keys(D.teams).filter(confTeam).map(function(s) {
            var gs = teamGames(s).filter(function(g) { return ids[g.id]; }), all2 = {};
            ps.forEach(function(x) { all2[x.k + '|' + x.m] = x === p ? null : agg(s, x, gs); });
            var a = agg(s, p, gs);
            all2[p.k + '|' + p.m] = a;
            return { s: s, a: a, all: all2 };
          });
          // % (then decided games, then units): a 5-0 team above a 1-0 team. Units: units first.
          list.sort(function(x, y) {
            var X = x.a, Y = y.a;
            if (!X.dec !== !Y.dec) return X.dec ? -1 : 1;
            if (byU && !X.priced !== !Y.priced) return X.priced ? -1 : 1;
            var d = DW.dir;   // the same column again: worst first (Chris, Dec 18: "the best and the worst")
            return byU ? (d * (Y.units - X.units) || d * ((Y.pct || 0) - (X.pct || 0)) || Y.dec - X.dec)
              : (d * ((Y.pct || 0) - (X.pct || 0)) || Y.dec - X.dec || d * (Y.units - X.units));
          });
          var what = byU ? 'Units' : TM_INFO[p.m].pct, q = DW.q.trim().toLowerCase(), rank = 0, paged = tlCollege();
          // college: DW.shown teams (50, then 50 more per More); a search looks through all of them
          var lis = list.map(function(x, i) {
            var a = x.a, ranked = a.dec > 0;
            if (ranked) rank++;
            var hide = q ? (shortName(x.s) + ' ' + (team(x.s).name || '') + ' ' + tcode(x.s)).toLowerCase().indexOf(q) === -1 : paged && i >= DW.shown;
            return '<li data-i="' + i + '"' + (hide ? ' hidden' : '') + '><a class="tll-row sl-row' + (tonight[x.s] ? ' dw-today' : '') + (ranked ? '' : ' dw-none') + '" href="' + teamUrl(x.s) + '">' +
              '<span class="tll-rank">' + (ranked ? rank : '-') + '</span>' + badge(x.s, 20) +
              '<span class="tll-name">' + nameHtml(x.s) + (tonight[x.s] ? ' <span class="dw-dot" title="Plays today" aria-label="Plays today"></span>' : '') + '</span>' +   // a gold dot, not Today on every row (Chris, Dec 14)
              '<span class="tll-val">' + (ranked ? (byU ? tmUnits(a) : tmPct(a.pct)) + ' <span class="tll-sub">(' + tpRec(a, p.m) + ')</span>' + (byU ? '' : ' <span class="dw-u">' + tmUnits(a) + '</span>') : '-') + '</span></a></li>';
          }).join('');
          // desktop: a row per team, a column per market; click a column to rank by it
          rank = 0;
          function cellTxt(a, m) {
            if (!a || !a.dec) return '<span class="dw-na">-</span>';
            return byU ? tmUnits(a) + ' <span class="tll-sub">' + tmPct(a.pct) + ' (' + tpRec(a, m) + ')</span>'
              : tmPct(a.pct) + ' <span class="tll-sub">(' + tpRec(a, m) + ')</span> ' + tmUnits(a);
          }
          var trs = list.map(function(x, i) {
            var ranked = x.a.dec > 0;
            if (ranked) rank++;
            var hide = q ? (shortName(x.s) + ' ' + (team(x.s).name || '') + ' ' + tcode(x.s)).toLowerCase().indexOf(q) === -1 : paged && i >= DW.shown;
            return '<tr data-i="' + i + '"' + (hide ? ' hidden' : '') + (tonight[x.s] ? ' class="dw-today"' : '') + '><td class="dw-rk">' + (ranked ? rank : '-') + '</td>' +
              '<td class="team-cell"><a class="tl-team dw-tn" href="' + teamUrl(x.s) + '">' + badge(x.s, 20) + '<span>' + esc(tlName(x.s)) + '</span>' +
              (tonight[x.s] ? ' <span class="dw-dot" title="Plays today" aria-label="Plays today"></span>' : '') + '</a></td>' +
              ps.map(function(y) { var key = y.k + '|' + y.m; return '<td class="num' + (y === p ? ' dw-on' : '') + '">' + cellTxt(x.all[key], y.m) + '</td>'; }).join('') + '</tr>';
          }).join('');
          var thead = '<tr><th class="dw-rk" scope="col">#</th><th scope="col">Team</th>' + ps.map(function(y) {
            var on = y === p;
            return '<th class="num" scope="col" aria-sort="' + (on ? (DW.dir < 0 ? 'ascending' : 'descending') : 'none') + '"><button type="button" class="dw-sort' + (on ? ' dw-on' : '') + '" data-dw-mk="' + y.k + '|' + y.m + '" title="' + (on ? (DW.dir < 0 ? 'Best first' : 'Worst first') : 'Best first') + '">' +
              esc(y.label) + '<span class="arrow">' + (on ? (DW.dir < 0 ? '▲' : '▼') : '') + '</span></button></th>';
          }).join('') + '</tr>';
          var desk = '<div class="st-card dw-desk"><div class="st-head"><h4>' + esc(pick[2].charAt(0).toUpperCase() + pick[2].slice(1) + ' · ' + segName(anySeg(k) || { key: k }) + ' · ' + (byU ? 'Units' : '%')) + tonightTag + '</h4></div>' +
            '<table class="tl-table dw-ttable"><thead>' + thead + '</thead><tbody data-pm-top="5" data-pm-what="Every team, every day, sorted your way.">' + (trs || '<tr><td colspan="' + (ps.length + 2) + '" class="dw-empty">No teams in this conference.</td></tr>') + '</tbody></table></div>';
          var search = tlCollege() ? '<div class="dw-search"><input type="search" id="dwSearch" placeholder="Find a team" aria-label="Find a team" value="' + esc(DW.q) + '" autocomplete="off">' + confSel(' dw-conf') + '</div>' : '';
          var more = paged && list.length ? '<div class="tl-more dw-more"' + (q ? ' hidden' : '') + '>' + (list.length > DW.shown ? '<button class="seg-btn" type="button" data-dw-more>More</button>' : '') +
            '<span class="tl-count">' + Math.min(DW.shown, list.length) + ' of ' + list.length + '</span></div>' : '';
          body = search + desk + '<div class="st-card tll-card dw-card dw-mob"><div class="st-head"><h4>' + esc(pick[2].charAt(0).toUpperCase() + pick[2].slice(1) + ' · ' + segName(anySeg(k) || { key: k }) + ' · ' + p.label + ' · ' + what) + tonightTag + '</h4></div>' +
            '<ol class="tll-list" data-pm-top="5" data-pm-what="Every team, every day, sorted your way.">' + (lis || '<li class="dw-empty">No teams in this conference.</li>') + '</ol></div>' + more;
        }
      }
      app.innerHTML = stSectionRows('dayOfWeek', 'Day of Week', rows, body, DW.view === 'all' ? 'dw-all' : '');
      app.querySelectorAll('[data-dw-day]').forEach(function(b) { b.onclick = function() { if (b.disabled) return; DW.day = b.getAttribute('data-dw-day'); DW.shown = DW_PAGE; dwUrl(); draw(document.getElementById('dayOfWeek')); }; });
      app.querySelectorAll('[data-dw-more]').forEach(function(b) { b.onclick = function() { DW.shown += DW_PAGE; draw(document.getElementById('dayOfWeek')); }; });
      wireConf(app, function() { DW.shown = DW_PAGE; draw(document.getElementById('dayOfWeek')); });
      app.querySelectorAll('[data-dw-view]').forEach(function(b) { b.onclick = function() { DW.view = b.getAttribute('data-dw-view'); dwUrl(); draw(document.getElementById('dayOfWeek')); }; });
      app.querySelectorAll('[data-dw-mk]').forEach(function(b) { b.onclick = function() { var mk = b.getAttribute('data-dw-mk'); DW.dir = mk === DW.mk ? -DW.dir : 1; DW.mk = mk; DW.shown = DW_PAGE; draw(document.getElementById('dayOfWeek')); }; });
      app.querySelectorAll('[data-ss]').forEach(function(b) {
        b.onclick = function() {
          if (b.hasAttribute('data-ss-seg')) { st.k = b.getAttribute('data-ss-seg'); DW.shown = DW_PAGE; }
          else if (b.hasAttribute('data-ss-view')) st.view = b.getAttribute('data-ss-view');
          draw(document.getElementById('dayOfWeek'));
        };
      });
      var sb = document.getElementById('dwSearch');
      if (sb) sb.oninput = function() {
        DW.q = sb.value;
        var q = DW.q.trim().toLowerCase();
        app.querySelectorAll('.dw-card .tll-list > li[data-i], .dw-ttable tbody tr[data-i]').forEach(function(li) {
          li.hidden = q ? li.textContent.toLowerCase().indexOf(q) === -1 : +li.getAttribute('data-i') >= DW.shown;
        });
        var mo = app.querySelector('.dw-more');
        if (mo) mo.hidden = !!q;
      };
      wireTips(app);
      back();
    }
    dwUrl();
    draw();
  }

  // /stats/combos/ (Chris, Dec 5): how the side and the total landed together.
  // Pills: Pairings | Sides | Totals, then All Games | Teams, then the segment
  // (Pairings), the range and, for college, the conference. Sides: the spread
  // (spread sports) or the moneyline (NHL, MLB, where a segment can end tied:
  // its own Tied row). Results only, no picks: counts and the share of games.
  // The chains use every combo segment: 1Q + 1H + Game, NCAAB 1H + Game,
  // NHL 1P + Game, MLB F5 + Game. Nothing here grades a game.
  var CB_PAGE = 50;
  var CB = { view: null, who: null, shown: CB_PAGE, q: '', sort: null, side: 'ml', pick: { sides: 'w', totals: 'o' } };
  function cbSegs() {
    if (gameOnly()) return ['game'];   // College Baseball (Chris, Dec 10): the game's Pairings, Moneyline | Run Line
    var want = D.sport === 'nhl' ? ['1p', 'game'] : D.sport === 'mlb' ? ['f5', 'game'] : ['1q', '1h', 'game'];
    return want.filter(function(k) { return !!anySeg(k); });
  }
  function cbMl() { return gameOnly() ? CB.side !== 'ats' : periodFamily(); }
  function cbSegName(k) { return segName(anySeg(k) || { key: k, label: k }); }
  // a game's side and total in segment k: {fav: 'away'|'home', away: W/L/T/P, tot: O/U/P} or null
  function cbSeg(g, k) {
    var r = segRes(g, k), o = segOdds(g, k);
    if (!r || !r.sc || r.na || !o) return null;
    var fav, res;
    if (cbMl()) {
      fav = mlFavSide(o.ml); res = r.su;
    } else {
      var line = ((o.ats || {}).away || {}).line;
      if (typeof line !== 'number' || line === 0) return null;
      fav = line < 0 ? 'away' : 'home'; res = r.ats;
    }
    if (!fav || !res || res === 'NA') return null;
    var tot = r.tot && r.tot !== 'NA' ? r.tot : null;
    return { fav: fav, away: res, tot: tot };
  }
  function cbFavRes(x) { return x.fav === 'away' ? x.away : flipRes(x.away); }
  function cbTeamRes(x, home) { return home ? flipRes(x.away) : x.away; }
  function cbWord(res) { return cbMl() ? { W: 'won', L: 'lost', T: 'tied' }[res] : { W: 'covered', L: 'didn’t cover' }[res]; }
  function cbPct(n, d) { return d ? Math.round(100 * n / d) + '%' : '-'; }
  function cbUrl() {
    try {
      var u = new URL(location.href);
      u.searchParams.set('view', CB.view);
      u.searchParams.set('show', CB.who);
      history.replaceState(history.state, '', u.pathname + u.search + u.hash);
    } catch (e) {}
  }
  function cbRows() {   // the boxes: Fav / Dog (+ Tied on a moneyline segment that can tie) x Over / Under
    return ['Fav', 'Dog'];
  }
  function cbPairings(games, k) {
    var c = {}, n = 0, push = 0, tied = false;
    games.forEach(function(g) {
      var x = cbSeg(g, k);
      if (!x) return;
      var f = cbFavRes(x);
      if (f === 'P' || x.tot === 'P' || !x.tot) { push++; return; }
      var row = f === 'W' ? 'Fav' : f === 'L' ? 'Dog' : 'Tied';
      if (row === 'Tied' && k === 'game') { push++; return; }   // a full game can't tie (a suspended one sits out)
      if (row === 'Tied') tied = true;
      var key = row + '/' + (x.tot === 'O' ? 'Over' : 'Under');
      c[key] = (c[key] || 0) + 1; n++;
    });
    return { c: c, n: n, push: push, rows: tied ? ['Fav', 'Dog', 'Tied'] : ['Fav', 'Dog'] };
  }
  function cbGrid(P, k) {
    if (!P.n) return emptyNote('No graded games with a ' + (cbMl() ? 'moneyline' : 'spread') + ' and a total in this range yet.');
    var mx = 0;
    P.rows.forEach(function(r) { ['Over', 'Under'].forEach(function(t) { mx = Math.max(mx, P.c[r + '/' + t] || 0); }); });
    var cells = '<span></span><span class="cb-colh">Over</span><span class="cb-colh">Under</span>';
    P.rows.forEach(function(r) {
      cells += '<span class="cb-rowh">' + r + '</span>';
      ['Over', 'Under'].forEach(function(t) {
        var v = P.c[r + '/' + t] || 0;
        cells += '<div class="cb-box' + (v && v === mx ? ' res-win' : '') + '"><span class="cb-big">' + cbPct(v, P.n) + '</span>' +
          '<span class="cb-sub">' + r + '/' + t + ' &middot; ' + v + ' game' + (v === 1 ? '' : 's') + '</span></div>';
      });
    });
    var fav = cbMl() ? 'Fav = the moneyline favorite won' + (k === 'game' ? '' : ' the ' + esc(cbSegName(k))) : 'Fav = the spread favorite covered';
    return '<div class="st-card cb-card"><div class="st-head"><h4>Pairings &middot; ' + esc(cbSegName(k)) + ' &middot; ' + P.n + ' games</h4></div>' +
      '<div class="cb-grid">' + cells + '</div><p class="st-foot">' + fav + '. Most common box in green.' + (P.push ? ' ' + P.push + ' game' + (P.push === 1 ? '' : 's') + ' with a push (or no total) sit out.' : '') + '</p></div>';
  }
  // the box table: a row per box, a column per segment (or week); the most common per column in green
  function cbBoxTable(title, cols, colLabel) {
    var rows = [];
    cols.forEach(function(c) { c.P.rows.forEach(function(r) { if (rows.indexOf(r) === -1) rows.push(r); }); });
    var boxes = [];
    rows.forEach(function(r) { boxes.push(r + '/Over', r + '/Under'); });
    var mx = cols.map(function(c) { return Math.max.apply(null, boxes.map(function(b) { return c.P.c[b] || 0; })); });
    var head = '<tr><th scope="col">Box</th>' + cols.map(function(c) { return '<th scope="col">' + esc(c.label) + '</th>'; }).join('') + '</tr>';
    var body = boxes.map(function(b) {
      return '<tr><th scope="row">' + esc(b) + '</th>' + cols.map(function(c, i) {
        var v = c.P.c[b] || 0;
        return '<td data-label="' + esc(c.label) + '"><span class="cb-cell' + (v && v === mx[i] ? ' res-win' : '') + '">' + (colLabel === 'pct' ? cbPct(v, c.P.n) + ' <span class="tll-sub">(' + v + ')</span>' : v) + '</span></td>';
      }).join('') + '</tr>';
    }).join('');
    return '<h3 class="dw-h3">' + esc(title) + '</h3><div class="dw-scroll"><table class="dw-table cb-table"><thead>' + head + '</thead><tbody>' + body + '</tbody></table></div>';
  }
  // the last four weeks (football: game weeks; others Mon-Sun)
  function cbWeeks(games) {
    var out = [];
    if (weeklySport()) {
      startedWeeks().slice(-4).forEach(function(w) { out.push({ label: w.label, games: games.filter(function(g) { return g.wk === w.key; }) }); });
    } else {
      var mon = mondayOf(todayET());
      for (var i = 3; i >= 0; i--) {
        var a = addDaysStr(mon, -7 * i), b = addDaysStr(a, 6);
        out.push({ label: shortDay(a) + ' - ' + shortDay(b), games: games.filter(function(g) { var d = g.start ? etDay(g.start) : ''; return d >= a && d <= b; }) });
      }
    }
    return out;
  }
  // each game's results in every chain segment (only games graded in all of them)
  function cbChains(games) {
    var segs = cbSegs();
    return games.map(function(g) {
      var xs = segs.map(function(k) { return cbSeg(g, k); });
      return xs.every(function(x) { return !!x; }) ? { g: g, xs: xs } : null;
    }).filter(Boolean);
  }
  // Wire to Wire: did the early result hold to the final?
  function cbHeld(chains, kind) {
    var segs = cbSegs(), last = segs.length - 1, rows = [];
    segs.slice(0, last).forEach(function(k, i) {
      var name = cbSegName(k);
      (kind === 'tot' ? ['O', 'U'] : ['W', 'L']).forEach(function(v) {
        var h = 0, n = 0;
        chains.forEach(function(c) {
          var a = kind === 'tot' ? c.xs[i].tot : cbFavRes(c.xs[i]), b = kind === 'tot' ? c.xs[last].tot : cbFavRes(c.xs[last]);
          if (a !== v || (b !== 'O' && b !== 'U' && b !== 'W' && b !== 'L')) return;
          n++; if (a === b) h++;
        });
        var when = kind === 'tot' ? name + ' ' + (v === 'O' ? 'Over' : 'Under') : name + ' favorite ' + cbWord(v);
        var then = kind === 'tot' ? 'Game ' + (v === 'O' ? 'Over' : 'Under') : 'Game favorite ' + cbWord(v);
        rows.push({ when: when, then: then, h: h, f: n - h, n: n });
      });
    });
    var body = rows.map(function(r) {
      var p = r.n ? Math.round(100 * r.h / r.n) : 0;
      return '<tr><th scope="row">' + esc(r.when) + '</th><td data-label="Then">' + esc(r.then) + '</td><td data-label="Held" class="num">' + r.h + '</td><td data-label="Flipped" class="num">' + r.f + '</td>' +
        '<td data-label="Held %"><span class="cb-bar" aria-hidden="true"><span style="width:' + p + '%"></span></span> ' + (r.n ? p + '%' : '-') + '</td></tr>';
    }).join('');
    return '<h3 class="dw-h3">Wire to Wire</h3><div class="dw-scroll"><table class="dw-table cb-table"><thead><tr><th scope="col">When</th><th scope="col">Then</th><th scope="col">Held</th><th scope="col">Flipped</th><th scope="col">Held %</th></tr></thead><tbody>' + body + '</tbody></table></div>';
  }
  // per team over the chains (Chris, Dec 10): each segment's side and total, the last two segments
  // together (1H-Game) and every segment (Boat Race / Getting Run, the Over / Under Trifecta)
  function cbTeams(chains) {
    var T = {}, n = cbSegs().length;
    function t(s) { return T[s] || (T[s] = cbBlank(s)); }
    chains.forEach(function(c) {
      var tots = c.xs.map(function(x) { return x.tot; });
      [[c.g.away, false], [c.g.home, true]].forEach(function(p) {
        if (!D.teams[p[0]]) return;
        var a = t(p[0]), res = c.xs.map(function(x) { return cbTeamRes(x, p[1]); });
        a.games++;
        var by = { w: res.map(function(r) { return r === 'W'; }), l: res.map(function(r) { return r === 'L'; }), o: tots.map(function(r) { return r === 'O'; }), u: tots.map(function(r) { return r === 'U'; }) };
        Object.keys(by).forEach(function(p2) {
          var v = by[p2];
          v.forEach(function(hit, i) { if (hit) a.seg[p2][i]++; });
          if (n >= 2 && v[n - 2] && v[n - 1]) a['pair_' + p2]++;
          if (v.every(Boolean)) a['all_' + p2]++;
        });
      });
    });
    return Object.keys(T).map(function(s) { return T[s]; });
  }
  function cbBlank(s) {
    var n = cbSegs().length, a = { s: s, games: 0, seg: {} };
    ['w', 'l', 'o', 'u'].forEach(function(p) { a.seg[p] = []; for (var i = 0; i < n; i++) a.seg[p].push(0); a['pair_' + p] = 0; a['all_' + p] = 0; });
    return a;
  }
  // the words for one side of a view: Won / Lost (spread sports: covered), Over / Under
  function cbWordOf(p) { return { w: 'Won', l: 'Lost', o: 'Over', u: 'Under' }[p]; }
  function cbShortSeg(k) { return { '1q': '1Q', '1h': '1H', '1p': '1P', 'f5': 'F5', game: 'Game' }[k] || cbSegName(k); }
  // the columns of the Sides / Totals team table for one side (Chris, Dec 10: GP first, every
  // segment, then 1H X-Game X, then the trifecta; hockey 1P Over-Game Over)
  function cbChainCols(p) {
    var segs = cbSegs(), n = segs.length, w = cbWordOf(p), sides = p === 'w' || p === 'l';
    var cols = [];
    segs.forEach(function(k, i) {
      cols.push({ id: 'i' + i, h: cbSegName(k) + ' ' + w, short: cbShortSeg(k) + ' ' + w.charAt(0), n: function(a) { return a.seg[p][i]; } });
    });
    var pairH = cbShortSeg(segs[n - 2]) + ' ' + w + '-Game ' + w;
    if (n >= 3) cols.push({ id: 'pair', h: pairH, short: cbShortSeg(segs[n - 2]) + '-G ' + w.charAt(0), n: function(a) { return a['pair_' + p]; } });
    var allH = n === 2 ? pairH
      : sides ? (p === 'w' ? 'Boat Race' : 'Getting Run') : w + ' Trifecta';
    cols.push({ id: 'all', h: allH, short: n === 2 ? cbShortSeg(segs[0]) + '-G ' + w.charAt(0) : sides ? (p === 'w' ? 'Boat Race' : 'Getting Run') : w + ' Trifecta', n: function(a) { return a['all_' + p]; }, all: 1 });
    return cols;
  }
  // a column cell: the count, its share of GP muted beside it; sorts by the share, then the count
  // colors (Chris, Dec 13: the six cells blended): 10+ points above the league's rate for that column
  // (5+ games) in the result colors, 10+ below the other way: Sides green / red, Totals warm / cool
  var CB_TONE = 0.10, CB_TONE_MIN = 5;
  function cbRate(col, base, kind) {
    col.v = function(a) { var x = col.n(a); return a.games ? x / a.games + x / 1e6 : -1; };
    col.html = function(a) {
      var x = col.n(a);
      if (!a.games) return '<span class="dw-dim">-</span>';
      var r = x / a.games, up = base != null && a.games >= CB_TONE_MIN && r >= base + CB_TONE, dn = base != null && a.games >= CB_TONE_MIN && r <= base - CB_TONE;
      var hi = { side: 'res-win', o: 'res-over', u: 'res-under' }[kind], lo = { side: 'res-loss', o: 'res-under', u: 'res-over' }[kind];
      return '<span class="cb-cell' + (up ? ' ' + hi : dn ? ' ' + lo : '') + '">' + x + ' <span class="tll-sub">(' + cbPct(x, a.games) + ')</span></span>';   // 15 (60%) (Chris, Dec 14)
    };
    return col;
  }
  // what each column means, above the table (Chris, Dec 13: "where does it say Boat Race, Getting Run?")
  function cbKey(p) {
    var segs = cbSegs(), n = segs.length, sides = p === 'w' || p === 'l', ml = cbMl();
    var did = sides ? (p === 'w' ? (ml ? 'won' : 'covered') : (ml ? 'lost' : 'didn&rsquo;t cover')) : 'went ' + cbWordOf(p);
    var chain = segs.map(function(x) { return x === 'game' ? 'the game' : cbSegName(x); }).join(', ').replace(/, ([^,]*)$/, ' and $1');
    var items = cbChainCols(p).map(function(c, i) {
      var what = c.id === 'all' ? 'the team ' + did + ' ' + chain + (n === 2 ? '' : ', all of them')
        : c.id === 'pair' ? 'the team ' + did + ' the ' + cbSegName(segs[n - 2]) + ' and the game'
        : 'the team ' + did + ' the ' + (segs[i] === 'game' ? 'game' : cbSegName(segs[i]));
      return '<li><b>' + esc(c.h) + '</b>' + (c.short && c.short !== c.h ? ' (' + esc(c.short) + ')' : '') + ': ' + what + '.</li>';
    });
    return '<ul class="cb-key">' + items.join('') + '<li><b>Colors</b>: 10+ points ' + (sides ? 'above the league&rsquo;s rate in green, 10+ below in red' : 'above the league&rsquo;s rate ' + (p === 'o' ? 'warm, 10+ below purple' : 'purple, 10+ below warm')) + ' (5+ games).</li></ul>';
  }
  // All Games (Chris, Dec 13): how many games went the same way in every segment this season
  function cbEvery(chains, sides) {
    var segs = cbSegs(), n = segs.length, ml = cbMl(), N = chains.length;
    if (!N) return '';
    var chain = segs.map(function(x) { return x === 'game' ? 'the game' : cbSegName(x); }).join(', ').replace(/, ([^,]*)$/, ' and $1');
    function count(f) { return chains.filter(function(c) { return c.xs.every(f); }).length; }
    var rows = sides
      ? [['Favorite ' + (ml ? 'won' : 'covered') + ' all ' + n, count(function(x) { return cbFavRes(x) === 'W'; })],
         ['Underdog ' + (ml ? 'won' : 'covered') + ' all ' + n, count(function(x) { return cbFavRes(x) === 'L'; })]]
      : [['Over in all ' + n + (n >= 3 ? ' (Over Trifecta)' : ''), count(function(x) { return x.tot === 'O'; })],
         ['Under in all ' + n + (n >= 3 ? ' (Under Trifecta)' : ''), count(function(x) { return x.tot === 'U'; })]];
    var cls = sides ? ['res-win', 'res-loss'] : ['res-over', 'res-under'];
    return '<h3 class="dw-h3">Every segment, the same way</h3><p class="cb-help">' + esc(chain.charAt(0).toUpperCase() + chain.slice(1)) + ': how many of this range&rsquo;s ' + N + ' games went the same way in all ' + n + '.' + (sides && !ml ? ' Favorite = the favorite in each segment&rsquo;s line.' : '') + '</p>' +
      '<div class="cb-every">' + rows.map(function(r, i) {
        return '<div class="cb-box ' + cls[i] + '"><span class="cb-sub">' + esc(r[0]) + '</span><span class="cb-big">' + r[1] + '</span><span class="cb-sub">' + cbPct(r[1], N) + ' of ' + N + ' games</span></div>';
      }).join('') + '</div>';
  }
  function cbGp(get) { return { id: 'gp', h: 'GP', short: 'GP', v: get, html: function(a) { return '<span class="dw-dim">' + get(a) + '</span>'; } }; }
  function cbBoard(list, col, title, sub, least) {
    var ok = list.filter(function(a) { return confTeam(a.s) && a.games; });
    var rows = ok.slice().sort(function(x, y) { return col.n(y) - col.n(x) || x.games - y.games || shortName(x.s).localeCompare(shortName(y.s)); }).slice(0, 5);
    var low = ok.slice().sort(function(x, y) { return (col.n(x) / x.games) - (col.n(y) / y.games) || y.games - x.games; })[0];
    return '<div class="st-card cb-board"><div class="st-head"><h4>' + esc(title) + '</h4></div><p class="cb-lead">' + esc(sub) + '</p><ol class="tll-list">' + rows.map(function(a, i) {
      return '<li><a class="tll-row sl-row" href="' + teamUrl(a.s) + '"><span class="tll-rank">' + (i + 1) + '</span>' + badge(a.s, 20) + '<span class="tll-name">' + nameHtml(a.s) + '</span>' +
        '<span class="tll-val">' + col.n(a) + ' of ' + a.games + ' <span class="tll-sub">(' + cbPct(col.n(a), a.games) + ')</span></span></a></li>';
    }).join('') + '</ol>' + (low && rows.length ? '<p class="cb-lead cb-least">' + esc(least) + ': <a href="' + teamUrl(low.s) + '">' + esc(shortName(low.s)) + '</a> ' + col.n(low) + ' of ' + low.games + ' (' + cbPct(col.n(low), low.games) + ')</p>' : '') + '</div>';
  }
  // a team table (Teams view, Chris Dec 10): GP first, every column sorts (desktop: the header;
  // phones: Sort by); college pages 50 at a time with a search
  function cbSortList(list, cols) {
    var s = CB.sort || {}, col = cols.filter(function(c) { return c.id === s.id; })[0];
    if (!col) return list.slice().sort(function(x, y) { return shortName(x.s).localeCompare(shortName(y.s)); });
    return list.slice().sort(function(x, y) { return s.dir * (col.v(x) - col.v(y)) || shortName(x.s).localeCompare(shortName(y.s)); });
  }
  function cbTeamTable(title, cols, list, foot) {
    list = cbSortList(list, cols);
    var q = CB.q.trim().toLowerCase(), paged = tlCollege(), s = CB.sort || {};
    var trs = list.map(function(x, i) {
      var hide = q ? (shortName(x.s) + ' ' + (team(x.s).name || '') + ' ' + tcode(x.s)).toLowerCase().indexOf(q) === -1 : paged && i >= CB.shown;
      return '<tr data-i="' + i + '"' + (hide ? ' hidden' : '') + '><td class="team-cell"><a class="tl-team dw-tn" href="' + teamUrl(x.s) + '">' + badge(x.s, 20) + '<span>' + nameHtml(x.s) + '</span></a></td>' +
        cols.map(function(c) { return '<td class="num' + (c.id === s.id ? ' dw-on' : '') + '" data-label="' + esc(c.short || c.h) + '">' + c.html(x) + '</td>'; }).join('') + '</tr>';
    }).join('');
    function th(id, label, num) {
      var on = s.id === id || (!s.id && id === 'team');
      var dir = on ? (s.id ? s.dir : 1) : 0;
      return '<th' + (num ? ' class="num"' : '') + ' scope="col" aria-sort="' + (dir < 0 ? 'descending' : dir > 0 ? 'ascending' : 'none') + '"><button type="button" class="dw-sort' + (on ? ' dw-on' : '') + '" data-cb-sort="' + id + '">' +
        esc(label) + '<span class="arrow">' + (dir < 0 ? '▼' : dir > 0 ? '▲' : '') + '</span></button></th>';
    }
    var sel = '<label class="cb-sortsel"><select id="cbSortSel" aria-label="Sort by"><option value="team"' + (!s.id ? ' selected' : '') + '>Sort: Team A-Z</option>' +
      cols.map(function(c) { return '<option value="' + c.id + '"' + (s.id === c.id ? ' selected' : '') + '>Sort: ' + esc(c.h) + '</option>'; }).join('') + '</select>' +
      (s.id ? '<button type="button" class="cb-dir" id="cbDir" aria-label="' + (s.dir < 0 ? 'Lowest first' : 'Highest first') + '">' + (s.dir < 0 ? 'High to low ▼' : 'Low to high ▲') + '</button>' : '') + '</label>';   // phones: flip it (Chris, Dec 18)
    var search = '<div class="dw-search cb-tools">' + (tlCollege() ? '<input type="search" id="cbSearch" placeholder="Find a team" aria-label="Find a team" value="' + esc(CB.q) + '" autocomplete="off">' + confSel(' dw-conf') : '') + sel + '</div>';
    var more = paged && list.length ? '<div class="tl-more cb-more"' + (q ? ' hidden' : '') + '>' + (list.length > CB.shown ? '<button class="seg-btn" type="button" data-cb-more>More</button>' : '') +
      '<span class="tl-count">' + Math.min(CB.shown, list.length) + ' of ' + list.length + '</span></div>' : '';
    return search + '<div class="st-card cb-tcard"><div class="st-head"><h4>' + esc(title) + '</h4></div><div class="cb-tscroll"><table class="tl-table cb-ttable"><thead><tr>' + th('team', 'Team') +
      cols.map(function(c) { return th(c.id, c.h, 1); }).join('') + '</tr></thead><tbody data-pm-top="5" data-pm-what="Every team, every combo, sorted your way.">' +
      (trs || '<tr><td colspan="' + (cols.length + 1) + '" class="dw-empty">No teams in this conference.</td></tr>') + '</tbody></table></div></div>' + more + (foot ? '<p class="st-foot">' + foot + '</p>' : '');
  }
  function cbHi(vals) { var mx = Math.max.apply(null, vals); return vals.map(function(v) { return '<span class="cb-cell' + (v && v === mx ? ' res-win' : '') + '">' + v + '</span>'; }); }
  // what the view shows, in plain words, with an example (Chris, Dec 5: "these need explaining")
  function cbHelp(k, P) {
    var ml = cbMl(), fav = ml ? 'won' : 'covered', seg = cbSegName(k), segs = cbSegs(), n = segs.length;
    var chain = segs.map(function(x) { return x === 'game' ? 'the game' : cbSegName(x); }).join(', ').replace(/, ([^,]*)$/, ' and $1');
    var segW = seg.toLowerCase() === 'game' ? 'game' : seg, line = ml ? 'moneyline' : runWords() ? 'run line' : 'spread';
    var t;
    if (CB.view === 'pairings' && CB.who === 'all') {
      t = '<b>Every game lands in one box.</b> Two questions: did the favorite ' + (ml ? 'win' : 'cover') + ' the ' + esc(segW) + (gameOnly() ? ' (' + line + ')' : '') + ', and did it go Over or Under? ' +
        cbExample(P, fav) + ' The green box has hit most: that is the pairing a same-game parlay on the ' + line + ' and the total would have cashed most often.' +
        (ml && k !== 'game' ? ' <b>Tied</b>: the ' + esc(seg) + ' ended level, so neither side won it.' : '');
    } else if (CB.view === 'pairings') {
      t = '<b>Each team&rsquo;s own boxes.</b> Won-Over 6: in 6 of its games the team ' + fav + ' the ' + esc(segW) + (ml ? '' : ' (' + line + ')') + ' and the ' + esc(segW) + ' went Over. ' +
        'The green box is the team&rsquo;s most common one. Click a column to sort.';
    } else {
      var sides = CB.view === 'sides', p = CB.pick[CB.view], w = cbWordOf(p).toLowerCase();
      var verb = sides ? (p === 'w' ? fav : ml ? 'lost' : 'didn&rsquo;t cover') : 'went ' + cbWordOf(p);
      var pair = n >= 3 ? cbShortSeg(segs[n - 2]) : '';
      if (CB.who === 'all') {
        t = sides ? '<b>Did the early ' + (ml ? 'winner' : 'cover') + ' hold?</b> Wire to Wire: when the favorite ' + fav + ' the ' + esc(cbSegName(segs[0])) + ', how often it also ' + fav + ' the game (Held) or not (Flipped).'
          : '<b>Did the early total hold?</b> Wire to Wire: when the ' + esc(cbSegName(segs[0])) + ' went Over, how often the game went Over too (Held) or turned Under (Flipped).';
        t += ' Each team&rsquo;s combos are under Teams, and the leaders under Leaders.';
      } else if (CB.who === 'teams') {
        t = '<b>Each team, every combo.</b> GP: its games graded in ' + esc(chain) + '. Each column: how many of them it ' + verb + ', and the share of its games. ' +
          (n >= 3 ? esc(pair + ' ' + cbWordOf(p) + '-Game ' + cbWordOf(p)) + ': it ' + verb + ' the ' + esc(cbSegName(segs[n - 2])) + ' and the game. ' : '') +
          (sides ? (p === 'w' ? '<b>Boat Race</b>: it ' + fav + ' ' + esc(chain) + '.' : '<b>Getting Run</b>: it lost ' + esc(chain) + (ml ? '.' : ' against the spread.'))
            : (n >= 3 ? '<b>' + cbWordOf(p) + ' Trifecta</b>: the ' + cbWordOf(p) + ' hit in ' + esc(chain) + '.' : esc(cbShortSeg(segs[0]) + ' ' + cbWordOf(p) + '-Game ' + cbWordOf(p)) + ': the ' + cbWordOf(p) + ' hit in both.')) +
          ' Click a column to sort.';
      } else {
        t = '<b>Who does it most.</b> The top 5 teams on each combo (ties go to the team with fewer games), and under each board the team that does it least often.';
      }
    }
    return '<p class="cb-help">' + t + '</p>';
  }
  function cbExample(P, fav) {
    var best = null;
    if (P && P.n) P.rows.forEach(function(r) { ['Over', 'Under'].forEach(function(t) { var v = P.c[r + '/' + t] || 0; if (!best || v > best.v) best = { b: r + '/' + t, v: v, r: r, t: t }; }); });
    if (!best) return 'Fav/Under 30% would mean 3 in 10 games ended with the favorite ' + (fav === 'won' ? 'winning' : 'covering') + ' <i>and</i> the game going Under. ';
    var ing = fav === 'won' ? 'winning' : 'covering';
    var who = best.r === 'Fav' ? 'the favorite ' + ing : best.r === 'Dog' ? 'the underdog ' + ing : 'a tie';
    return esc(best.b) + ' ' + cbPct(best.v, P.n) + ': ' + best.v + ' of ' + P.n + ' games ended with ' + who + ' <i>and</i> the game going ' + best.t + '. ';
  }
  function renderCombos() {
    if (!D.season || !allDates().length) { noStats(); return; }
    var segs = cbSegs(), single = gameOnly();
    if (segs.length < 2 && !single) { app.innerHTML = emptyNote('Combos aren&rsquo;t set up for ' + esc(D.label) + ' yet.'); return; }
    if (CB.view == null) {
      var q0 = new URLSearchParams(location.search);
      CB.view = ['pairings', 'sides', 'totals'].indexOf(q0.get('view')) !== -1 ? q0.get('view') : 'pairings';
      CB.who = ['teams', 'leaders'].indexOf(q0.get('show')) !== -1 ? q0.get('show') : 'all';
    }
    if (single) CB.view = 'pairings';   // one segment (College Baseball): no chain to follow, Pairings only
    if (CB.view === 'pairings' && CB.who === 'leaders') CB.who = 'teams';
    function draw(anchor) {
      var back = keepPlace(anchor);
      var st = ssState('combos');
      if (!CB.seg0) { CB.seg0 = 1; st.k = 'game'; }   // opens on the full game
      if (segs.indexOf(st.k) === -1) st.k = segs[segs.length - 1];
      var range = tfRange(st.tf), games = leagueOnly(range.games);
      function pills(label, attr, opts, cur) {
        return '<div class="seg-toggle st-row-pills" role="group" aria-label="' + label + '">' + opts.map(function(o) {
          return '<button class="seg-btn" ' + attr + '="' + o[0] + '" aria-pressed="' + (o[0] === cur) + '">' + o[1] + '</button>';
        }).join('') + '</div>';
      }
      var chainView = CB.view !== 'pairings';
      var rows = (single ? '' : pills('View', 'data-cb-view', [['pairings', 'Pairings'], ['sides', 'Sides'], ['totals', 'Totals']], CB.view)) +
        pills('Show', 'data-cb-who', [['all', 'All Games'], ['teams', 'Teams']].concat(chainView ? [['leaders', 'Leaders']] : []), CB.who) +
        (single ? pills('Side', 'data-cb-side', [['ml', 'Moneyline'], ['ats', spreadWord()]], CB.side) : '') +
        (CB.view === 'pairings' && !single ? pills('Segment', 'data-cb-seg', segs.map(function(k) { return [k, esc(cbSegName(k))]; }), st.k) : '') +
        (chainView && CB.who === 'teams' ? pills(CB.view === 'sides' ? 'Won or Lost' : 'Over or Under', 'data-cb-pick', CB.view === 'sides' ? [['w', 'Won'], ['l', 'Lost']] : [['o', 'Over'], ['u', 'Under']], CB.pick[CB.view]) : '') +
        ssRows('combos', st, { range: 1 }).replace(/<div class="seg-toggle st-row-pills" role="group" aria-label="Segment">[\s\S]*?<\/div>/, '');
      var chainWord = segs.map(cbSegName).join(', ').replace(/, ([^,]*)$/, ' and $1');
      var body = range.line + cbHelp(st.k, CB.view === 'pairings' && CB.who === 'all' ? cbPairings(games, st.k) : null);
      var covNote = cbMl() ? '' : ' Won = covered the ' + (runWords() ? 'run line' : 'spread') + '.';
      if (CB.view === 'pairings') {
        if (CB.who === 'all') {
          body += cbGrid(cbPairings(games, st.k), st.k) +
            (single ? '' : cbBoxTable('By segment', segs.map(function(k) { return { label: cbSegName(k), P: cbPairings(games, k) }; }), 'pct'));   // no last 4 weeks (Chris, Dec 13)
        } else {
          var tied = cbMl() && st.k !== 'game';
          var keys = ['W/O', 'W/U', 'L/O', 'L/U'].concat(tied ? ['T/O', 'T/U'] : []);
          var word = { W: 'Won', L: 'Lost', T: 'Tied', O: 'Over', U: 'Under' };
          var T = {};
          games.forEach(function(g) {
            var x = cbSeg(g, st.k);
            if (!x || !x.tot || x.tot === 'P') return;
            [[g.away, false], [g.home, true]].forEach(function(p) {
              if (!D.teams[p[0]]) return;
              var r = cbTeamRes(x, p[1]);
              if (r === 'P') return;
              var a = T[p[0]] || (T[p[0]] = { s: p[0], n: 0 });
              a[r + '/' + x.tot] = (a[r + '/' + x.tot] || 0) + 1; a.n++;
            });
          });
          var list = Object.keys(D.teams).filter(confTeam).map(function(s) { var a = T[s] || { s: s, n: 0 }; a.games = a.n; return a; });
          // GP first, then Won-Over, Won-Under, Lost-Over, Lost-Under (Chris, Dec 10; phones W-O, W-U...)
          var cols = [cbGp(function(a) { return a.n; })].concat(keys.map(function(k2) {
            var a2 = k2.split('/');
            return { id: k2.replace('/', ''), h: word[a2[0]] + '-' + word[a2[1]], short: a2[0] + '-' + a2[1], v: function(a) { return a[k2] || 0; },
              html: function(a) { var mx = Math.max.apply(null, keys.map(function(z) { return a[z] || 0; })), v = a[k2] || 0; return '<span class="cb-cell' + (v && v === mx ? ' res-win' : '') + '">' + v + '</span>'; } };
          }));
          body += cbTeamTable('Team Index · ' + (single ? (CB.side === 'ats' ? spreadWord() : 'Moneyline') : cbSegName(st.k)) + ' · each team’s ' + (cbMl() ? 'result' : (runWords() ? 'run line' : 'spread') + ' result') + ' and the total', cols, list,
            'GP: games with a ' + (cbMl() ? 'result' : 'line') + ' and a total. Each team&rsquo;s most common box in green.' + covNote);
        }
      } else {
        var chains = cbChains(games), tlist = cbTeams(chains), sides = CB.view === 'sides';
        var did = cbMl() ? 'won' : 'covered';
        var all = Object.keys(D.teams).filter(confTeam).map(function(s) { return tlist.filter(function(a) { return a.s === s; })[0] || cbBlank(s); });
        if (CB.who === 'all') {
          body += '<p class="dw-sample">' + chains.length + ' games graded in the ' + esc(chainWord) + '</p>' + cbEvery(chains, sides) + cbHeld(chains, sides ? 'side' : 'tot');
        } else if (CB.who === 'teams') {
          var p = CB.pick[CB.view];
          var base = {};   // the league's rate for each column, for the colors
          cbChainCols(p).forEach(function(c) { var x = 0, y = 0; all.forEach(function(a) { x += c.n(a); y += a.games; }); base[c.id] = y ? x / y : 0; });
          var cols2 = [cbGp(function(a) { return a.games; })].concat(cbChainCols(p).map(function(c) { return cbRate(c, base[c.id], sides ? 'side' : p); }));
          body += cbKey(p) + cbTeamTable((sides ? 'Sides' : 'Totals') + ' · ' + cbWordOf(p) + ' · ' + chainWord, cols2, all, 'GP: games graded in the ' + esc(chainWord) + '.' + (sides ? covNote : ''));
        } else {
          // Leaders (Chris, Dec 10): who does each combo most, and who least
          var n = segs.length, pr = n >= 3 ? cbShortSeg(segs[n - 2]) : '';
          var C = {};
          ['w', 'l', 'o', 'u'].forEach(function(p2) { cbChainCols(p2).forEach(function(c) { C[p2 + c.id] = c; }); });
          var boards = sides
            ? cbBoard(all, C.wall, 'Boat Racers', 'Never in doubt: ' + did + ' the ' + chainWord + '.', 'Least often') +
              cbBoard(all, C.lall, 'Getting Run', 'Lost the ' + chainWord + (cbMl() ? '.' : ' against the spread.'), 'Least often') +
              (n >= 3 ? cbBoard(all, C.wpair, pr + ' Won-Game Won', did.charAt(0).toUpperCase() + did.slice(1) + ' the ' + cbSegName(segs[n - 2]) + ' and the game.', 'Least often') +
                cbBoard(all, C.lpair, pr + ' Lost-Game Lost', 'Lost the ' + cbSegName(segs[n - 2]) + ' and the game' + (cbMl() ? '.' : ' against the spread.'), 'Least often') : '')
            : cbBoard(all, C.oall, n >= 3 ? 'Fast Lane: Over Trifecta' : 'Fast Lane', 'Over in the ' + chainWord + '.', 'Least often') +
              cbBoard(all, C.uall, n >= 3 ? 'Slow Lane: Under Trifecta' : 'Slow Lane', 'Under in the ' + chainWord + '.', 'Least often') +
              (n >= 3 ? cbBoard(all, C.opair, pr + ' Over-Game Over', 'Over in the ' + cbSegName(segs[n - 2]) + ' and the game.', 'Least often') +
                cbBoard(all, C.upair, pr + ' Under-Game Under', 'Under in the ' + cbSegName(segs[n - 2]) + ' and the game.', 'Least often') : '');
          body += '<p class="dw-sample">' + chains.length + ' games graded in the ' + esc(chainWord) + '</p><div class="cb-boards">' + boards + '</div>' + (sides ? '<p class="st-foot">' + covNote.trim() + '</p>' : '');
        }
      }
      app.innerHTML = stSectionRows('combos', 'Combos', rows, body, 'cb-sec');
      function redraw() { draw(document.getElementById('combos')); }
      app.querySelectorAll('[data-cb-view]').forEach(function(b) { b.onclick = function() { CB.view = b.getAttribute('data-cb-view'); if (CB.view === 'pairings' && CB.who === 'leaders') CB.who = 'teams'; CB.shown = CB_PAGE; CB.sort = null; cbUrl(); redraw(); }; });
      app.querySelectorAll('[data-cb-who]').forEach(function(b) { b.onclick = function() { CB.who = b.getAttribute('data-cb-who'); CB.shown = CB_PAGE; cbUrl(); redraw(); }; });
      app.querySelectorAll('[data-cb-seg]').forEach(function(b) { b.onclick = function() { st.k = b.getAttribute('data-cb-seg'); redraw(); }; });
      app.querySelectorAll('[data-cb-side]').forEach(function(b) { b.onclick = function() { CB.side = b.getAttribute('data-cb-side'); redraw(); }; });
      app.querySelectorAll('[data-cb-pick]').forEach(function(b) { b.onclick = function() { CB.pick[CB.view] = b.getAttribute('data-cb-pick'); redraw(); }; });
      app.querySelectorAll('[data-cb-more]').forEach(function(b) { b.onclick = function() { CB.shown += CB_PAGE; redraw(); }; });
      // sorting (Chris, Dec 10): a column high to low first, again low to high; Team A-Z first
      function sortBy(id) {
        var s = CB.sort || {};
        if (id === 'team') CB.sort = null;
        else CB.sort = { id: id, dir: s.id === id ? -s.dir : -1 };
        CB.shown = CB_PAGE; redraw();
      }
      app.querySelectorAll('[data-cb-sort]').forEach(function(b) { b.onclick = function() { sortBy(b.getAttribute('data-cb-sort')); }; });
      var ss2 = document.getElementById('cbSortSel');
      if (ss2) ss2.onchange = function() { CB.sort = ss2.value === 'team' ? null : { id: ss2.value, dir: -1 }; CB.shown = CB_PAGE; redraw(); };
      var cd = document.getElementById('cbDir');
      if (cd) cd.onclick = function(e) { e.preventDefault(); if (CB.sort) CB.sort.dir = -CB.sort.dir; CB.shown = CB_PAGE; redraw(); };
      wireConf(app, function() { CB.shown = CB_PAGE; redraw(); });
      app.querySelectorAll('[data-ss]').forEach(function(b) {
        if (b.hasAttribute('data-ss-wk')) { b.onchange = function() { st.tf = b.value ? { mode: 'wk', wk: b.value } : { mode: 'all', wk: '' }; redraw(); }; return; }
        b.onclick = function() { if (b.hasAttribute('data-ss-tf')) st.tf = { mode: b.getAttribute('data-ss-tf'), wk: '' }; redraw(); };
      });
      var sb = document.getElementById('cbSearch');
      if (sb) sb.oninput = function() {
        CB.q = sb.value;
        var q = CB.q.trim().toLowerCase();
        app.querySelectorAll('.cb-ttable tbody tr[data-i]').forEach(function(tr) { tr.hidden = q ? tr.textContent.toLowerCase().indexOf(q) === -1 : +tr.getAttribute('data-i') >= CB.shown; });
        var mo = app.querySelector('.cb-more');
        if (mo) mo.hidden = !!q;
      };
      back();
    }
    cbUrl();
    draw();
  }

  // /stats/splits/: Situational Results, league-wide
  function renderSplits() {
    if (!D.season || !allDates().length) { noStats(); return; }
    var eng = leagueSit();
    if (!eng) { app.innerHTML = emptyNote('Situational Results aren&rsquo;t set up for ' + esc(D.label) + ' yet.'); return; }
    // premium: one filter at a time (the time range here; conference in situational.js)
    function comboOk() { return !(premiumLocked('splitCombine') && tf.mode !== 'all' && eng.state.conf); }
    function draw(anchor) {
      var back = keepPlace(anchor);
      // the board's own segments (Game and the 2nd Half included), else the page's
      var k = (SIT_SEGS || []).some(function(x) { return x.key === SEG_CUR; }) ? SEG_CUR : getSeg(), r = tfDates();
      eng.state.k = k;
      app.innerHTML = '<div id="statsSit"></div>';
      // the shared board (situational.js board, assets/splits/sections.js):
      // Segment, Sides / Totals, time frame, % / Units, then the 5 sections
      eng.board(document.getElementById('statsSit'), { segs: eng.reg && SIT_SEGS, range: r, controls: tfControls(), line: r && r.label ? '<div class="sc-week">' + r.label + '</div>' : '',
        after: function() { wireTf(function() { draw(document.getElementById('statsSit')); }, comboOk); } });
      sitGlossary(k);
      back();
    }
    SIT_ON_SEG = function(k, anchor) { setSeg(k); draw(anchor); };
    draw();
  }

  // /stats/edges/: one segment at a time under one sticky bar (segment,
  // time range, conference for college): Watch tonight, the situation
  // cards two to a row, then Best closers and Biggest faders
  var edgeConf = '';
  function edgeConfs() {
    if (D.sport !== 'ncaab' && D.sport !== 'ncaaf' && D.sport !== 'ncaabase') return [];
    var s = {};
    Object.keys(D.teams).forEach(function(t) { var c = D.teams[t].conference; if (c) s[c] = 1; });
    return Object.keys(s).sort();
  }
  function renderEdges() {
    if (!D.season || !allDates().length) { noStats(); return; }
    var es = edgeSegs();
    if (!es.length) { app.innerHTML = emptyNote('Edges aren&rsquo;t set up for ' + esc(D.label) + ' yet.'); return; }
    function draw(anchor) {
      var back = keepPlace(anchor);
      var k = es.some(function(s) { return s.key === getSeg(); }) ? getSeg() : es[0].key, flag = 'edge' + k;
      var confs = edgeConfs(), inConf = edgeConf ? function(t) { return (D.teams[t] || {}).conference === edgeConf; } : null;
      var range = tfRange(), games = range.games;
      if (inConf) games = games.filter(function(g) { return inConf(g.away) || inConf(g.home); });
      var E = edgeRows(games, k), B = closerBoards(k, E, inConf), min = CLOSER_MIN[D.sport] || 3;
      var bar = '<div class="ob-stick sit-stick" id="edStick"><div class="sit-bar"><div class="sit-row1">' + (es.length > 1 ? segToggle('edSeg', k) : '') + '</div>' +
        '<div class="sit-full">' + tfControls() + (confs.length ? '<select class="conf-select" id="edConf" aria-label="Conference"><option value="">All conferences</option>' +
          confs.map(function(c) { return '<option value="' + esc(c) + '"' + (c === edgeConf ? ' selected' : '') + '>' + esc(c) + '</option>'; }).join('') + '</select>' : '') + '</div></div></div>';
      var body = '<p class="st-sec-sub">' + EDGE_NAME[k][1] + ' &middot; ' + E.n + ' finished game' + (E.n === 1 ? '' : 's') + '</p>' + range.line;
      if (!E.n) body += emptyNote('No finished games with the ' + esc(seg(k).label) + ' graded in this range yet.');
      else {
        body += watchCard(B, flag) +
          '<div class="st-grid st-grid-2 ed-grid">' + E.cards.map(function(c) { return edgeCard(c, flag); }).join('') + '</div>' +
          '<div class="st-grid st-grid-2 ed-grid">' +
            (B.best.length ? stCard('Best closers', 'Win ' + edgeRest(k) + ' most often (' + min + '+ games).', stHead('W-L-T', 'Win %', '') + lockRows(B.best.slice(0, 5).map(function(e) { return closerRow(e, 'p'); }), flag)) : '') +
            (B.worst.length ? stCard('Biggest faders', 'Lose ' + edgeRest(k) + ' most often (' + min + '+ games).', stHead('W-L-T', 'Loss %', '') + lockRows(B.worst.slice(0, 5).map(function(e) { return closerRow(e, 'q'); }), flag)) : '') +
          '</div>';
      }
      if (premiumLocked('edgesPage')) body = '<div class="pm-blur" aria-hidden="true">' + body + '</div><a class="pm-unlock" href="' + ROOT + '#premium">Unlock with Premium</a>';
      app.innerHTML = bar + '<section class="st-sec" id="edBody">' + body + '</section>';
      var segEl = document.getElementById('edSeg');
      if (segEl) segEl.onclick = function(e) { var b = e.target.closest('[data-seg]'); if (b) { setSeg(b.getAttribute('data-seg')); draw(); } };
      var cs = document.getElementById('edConf');
      if (cs) cs.onchange = function() { edgeConf = cs.value; draw(); };
      wireTf(function() { draw(); });
      stickBelowNav(document.getElementById('edStick'));
      wireTips(app);
      back();
    }
    draw();
  }

  // --------------------------------------------------------- Trends page
  // League Trends (cards from {slug}/trends.json, scripts/trends.py: frozen
  // per slate once its first game starts), then Matchup Trends and Streak
  // Trends, worked out here from each team's games before the slate. Copy
  // and tooltips come from content/definitions.json (TR.tips).
  var TR = null;
  // Each section's own filters (League, Streak and Matchup Trends): the
  // segment (sports with more than one), the market, the side. Defaults:
  // the first segment, All markets, All sides.
  var TRF = {};
  var TR_GAME = { key: 'game', tag: 'Game', label: 'Game' };
  var TR_2H = { key: '2h', tag: '2H', label: '2nd Half' };   // spread sports (Chris, Nov 29)
  function trSegs() {
    return D.segments.concat(gameOnly() ? [] : [TR_GAME, TR_2H]).filter(function(s) { return TR.markets.some(function(x) { return x[0] === s.key; }); });
  }
  // the segments a pill covers: All = every segment
  function trKeys(k) { return k === 'all' ? trSegs().map(function(s) { return s.key; }) : [k]; }
  // the markets offered under a segment pill; the period family's Game
  // reads Moneyline · Puck Line (Run Line) · Total (Chris, Nov 28)
  var TR_GAME_ORDER = ['ml', 'ats', 'total'];
  function trMkts(k) {
    var seen = {}, college = D.sport === 'ncaab' || D.sport === 'ncaaf' || D.sport === 'ncaabase';
    // college: no Moneyline on Trends (Chris, Nov 28; Stats keeps it)
    var xs = TR.markets.filter(function(x) { return (k === 'all' || x[0] === k) && !(college && x[1] === 'ml') && !seen[x[1]] && (seen[x[1]] = 1); });
    if (k === 'game' && periodFamily()) xs.sort(function(a, b) { return TR_GAME_ORDER.indexOf(a[1]) - TR_GAME_ORDER.indexOf(b[1]); });
    return xs;
  }
  // a segment and a market are always picked (no All; Chris, Nov 28): the
  // first of each by default; Home / Away keeps its All
  function trState(sec) {
    var st = TRF[sec] || (TRF[sec] = { mode: 'all', seg: null, mkt: null, side: 'all', lbl: 'all', shown: TR_ALL_FIRST });
    var segs = trSegs();
    if (!segs.some(function(s) { return s.key === st.seg; })) st.seg = (segs[0] || {}).key;
    var ms = trMkts(st.seg);
    if (!ms.some(function(x) { return x[1] === st.mkt; })) st.mkt = (ms[0] || [])[1];
    return st;
  }
  // "1st Quarter · 1st Half · Game" on every device; MLB "1st Inning · First 5"
  function trSegLabel(s) {
    // phones too: the pills wrap, so the full name fits (Chris, Nov 27)
    return esc(segName(s));
  }
  // the site's market names: Spread · O/U · Moneyline; NHL Moneyline · O/U 1.5 · BTTS · 3-Way; MLB NRFI/YRFI · F5 ML · F5 Run Line · F5 Total
  function trMktLabel(x) {
    return mktName(x[0], x[1]);
  }
  // the three rows under a section's heading (phones: each scrolls sideways)
  // the filter rows under a section's heading (phones: each scrolls sideways);
  // noSide: Matchup Trends (its labels are about both teams)
  // All | Segment (Chris, Nov 29): All is every trend on the slate, strongest
  // first; Segment opens the Segment · Market · Home / Away rows
  function trFilters(sec, noSide) {
    var st = trState(sec), segs = trSegs();
    function row(f, opts, cur, label) {
      return '<div class="seg-toggle tr-frow" role="group" aria-label="' + label + '">' + opts.map(function(o) {
        return '<button class="seg-btn" data-trf="' + f + '" data-v="' + o[0] + '" aria-pressed="' + (o[0] === cur) + '">' + o[1] + '</button>';
      }).join('') + '</div>';
    }
    var mode = row('mode', [['all', 'All'], ['seg', 'Segment']], st.mode, 'Show');
    // college: the conference dropdown under Matchup Trends' pills (Chris, Dec 7: where Streaks has it)
    // League & Conference Trends gets the same dropdown (Chris, Dec 17: "make sure we have those drop downs"); both stay in step
    var conf = (sec === 'mt' || sec === 'lt') && confOn() ? '<div class="sk-conf">' + confSel() + '</div>' : '';
    // League Trends: Sort by % | Units (Units first, the default)
    if (sec === 'lt') mode = '<div class="tr-frow2">' + mode + '<span class="tr-sortl t-label">Sort</span>' +
      row('sort', [['pct', '%'], ['units', 'Units']], st.sort || 'pct', 'Sort by') + '</div>' +   // % by default (Chris, Dec 1)
      (tlCollege() ? row('scope', [['all', 'All'], ['league', 'League'], ['conf', 'Conference']], st.scope || 'all', 'League or conference') : '');   // Chris, Dec 17
    if (st.mode === 'all') return '<div class="tr-filters">' + mode + conf + '</div>';
    return '<div class="tr-filters">' + mode + conf +
      (segs.length > 1 ? row('seg', segs.map(function(s) { return [s.key, trSegLabel(s)]; }), st.seg, 'Segment') : '') +
      row('mkt', trMkts(st.seg).filter(function(x) { return sec !== 'mt' || x[1] !== 'tt'; }).map(function(x) { return [x[1], esc(trMktLabel(x))]; }), st.mkt, 'Market') +   // no Team Total on Matchup Trends (Chris, Dec 6)
      (noSide ? '' : row('side', [['all', 'All'], ['home', 'Home'], ['away', 'Away']], st.side, 'Side')) + '</div>';
  }
  function tcode(slug) { var t = team(slug); return t.code || String(t.short || slug).slice(0, 4).toUpperCase(); }
  function segWord(k) { return anySeg(k).label.toLowerCase(); }
  function segWords(k) { var w = segWord(k); return /innings$/.test(w) ? w : /half$/.test(w) ? w.replace(/half$/, 'halves') : w + 's'; }
  function flipR(x) { return x === 'W' ? 'L' : x === 'L' ? 'W' : x; }
  // One side's result in a segment: W / L / P (a tie or push), or null.
  // ml3: a tied segment loses a team bet.
  function sideRes(g, k, m, side) {
    var r = (g.res || {})[k];
    if (!r || !r.sc || r.na) return null;
    var x = r[m === 'ats' ? 'ats' : 'su'];
    if (!x || x === 'NA') return null;
    if (side === 'home') x = flipR(x);
    if (m === 'ml3') return x === 'W' ? 'W' : 'L';
    return x === 'T' ? 'P' : x;
  }
  // A game bet's result: over / under, yes / no (BTTS, a 1st-inning run), tie.
  function gameRes(g, k, m, bet) {
    var r = (g.res || {})[k];
    if (!r || !r.sc || r.na) return null;
    if (m === 'ml3') return r.su === 'T' ? 'W' : r.su ? 'L' : null;
    var x = r[{ total: 'tot', btts: 'btts', rfi: 'rfi' }[m]];
    if (!x || x === 'NA') return null;
    if (m === 'total') return x === 'P' ? 'P' : (x === 'O') === (bet === 'over') ? 'W' : 'L';
    return (x === 'Y') === (bet === 'yes') ? 'W' : 'L';
  }
  function started(g) { return g.state === 'in' || g.state === 'final' || (g.start && Date.now() >= Date.parse(g.start)); }
  // a team total bet (Dec 6): that side's own total, over or under
  function ttRes(g, k, side, bet) {
    var r = (g.res || {})[k];
    if (!r || !r.sc || r.na || !r.tt) return null;
    var x = r.tt[side === 'away' ? 0 : 1];
    if (!x || x === 'NA') return null;
    return x === 'P' ? 'P' : (x === 'O') === (bet === 'over') ? 'W' : 'L';
  }
  function betRes(g, c, x) { return c.mk === 'tt' ? ttRes(g, c.seg, x.side, x.bet) : x.side ? sideRes(g, c.seg, c.mk, x.side) : gameRes(g, c.seg, c.mk, x.bet); }
  // A row's status, neutral: the start time, LIVE or FINAL
  function rowStatus(g) { return g.state === 'final' ? 'FINAL' : started(g) && SHOW_LIVE ? 'LIVE' : trTime(g.start); }
  function pct0(x) { return Math.round(x * 100) + '%'; }
  // Start time; football rows say the day ("Sun 1:00 PM")
  function trTime(iso) {
    if (!iso || D.schedule !== 'week') return timeET(iso);
    return new Date(iso).toLocaleString('en-US', { weekday: 'short', hour: 'numeric', minute: '2-digit', timeZone: 'America/New_York' }).replace(',', '');
  }
  function codeLink(slug) { return teamLink(slug, esc(tcode(slug))); }
  // a trend row's "Last time" line: a click or tap opens it (one at a time)
  if (!window.__lastRows) {
    window.__lastRows = true;
    var lastRow = function(r) {
      var open = r.getAttribute('aria-expanded') !== 'true';
      document.querySelectorAll('.tr-has-last[aria-expanded="true"]').forEach(function(x) { x.setAttribute('aria-expanded', 'false'); });
      r.setAttribute('aria-expanded', String(open));
    };
    document.addEventListener('click', function(e) {
      var r = e.target.closest ? e.target.closest('.tr-has-last') : null;
      if (r && !e.target.closest('a, button')) lastRow(r);
    });
    document.addEventListener('keydown', function(e) {
      if ((e.key === 'Enter' || e.key === ' ') && e.target.classList && e.target.classList.contains('tr-has-last')) { e.preventDefault(); lastRow(e.target); }
    });
  }
  var TR_ROWS = 5;   // game rows per card before "More"
  // games not started (soonest first), then live, then finished
  function rowOrder(g) { return g.state === 'final' ? 2 : started(g) ? 1 : 0; }

  // One league card. The "i": the title, what it means and how it compares
  // to the league (nothing else). The "Last time" line under the rows shows
  // only when the trend's show_last switch is on (off by default).
  // the card's market tag: the NHL / MLB spread is the Puck Line / Run Line (Chris, Nov 30)
  function trTag(c) {
    var t = String(c.tag || '');
    return c.mk === 'ats' && atsWord() !== 'ATS' ? t.replace(/\b(Spread|ATS)$/, atsWord()) : t;
  }
  // Line Check (Chris, Dec 9; scripts/linecheck_client.js draws the badge): data-lc for a bet
  function lcAttr(id, seg, m, side, bet) {
    var pick = (m === 'ats' || m === 'ml') && (side === 'home' || side === 'away') ? side
      : m === 'total' && (bet === 'over' || bet === 'under') ? bet
      : m === 'tt' && (side === 'home' || side === 'away') && (bet === 'over' || bet === 'under') ? side + '-' + bet : '';
    return pick && id != null && seg ? ' data-lc="' + esc(SPORT_SLUG + '|' + id + '|' + seg + '|' + m + '|' + pick) + '"' : '';
  }
  // a streak keeps going: a win / cover run backs the team, a loss run its opponent, an Over / Under run that side
  function lcStreak(s, g) {
    if (!g) return '';
    var side = g.home === s.t ? 'home' : 'away', other = side === 'home' ? 'away' : 'home', m = { su: 'ml', ats: 'ats', tot: 'total' }[s.m];
    if ((m === 'ml' || m === 'ats') && (s.kd === 'W' || s.kd === 'L')) return lcAttr(g.id, s.k, m, s.kd === 'W' ? side : other);
    if (m === 'total' && (s.kd === 'O' || s.kd === 'U')) return lcAttr(g.id, s.k, 'total', null, s.kd === 'O' ? 'over' : 'under');
    return '';
  }
  // a Bet row's number (Chris, Nov 30): the team's spread line (-1.5), its
  // moneyline price (+130), the total's line (Over 55.5); none before lines post
  function trBetNum(g, c, x) {
    var o = segOdds(g, c.seg) || {};
    if (x.side && c.mk === 'tt') { var t = (o.tt || {})[x.side]; return t && t.line != null ? (x.bet === 'under' ? 'TT u' : 'TT o') + t.line : (x.bet === 'under' ? 'TT Under' : 'TT Over'); }   // "TT o28.5"
    if (x.side && c.mk === 'ats') { var a = (o.ats || {})[x.side]; return a && a.line != null ? signedLine(a.line) : ''; }
    if (x.side && c.mk === 'ml') { var p = (o.ml || {})[x.side]; return typeof p === 'number' ? priceTxt(p) : ''; }
    if (!x.side && c.mk === 'total' && o.total && o.total.line != null) return String(o.total.line);
    return '';
  }
  // the (i) on every card: the title, what it means, the league average
  function trTip(c) {
    if (c.info && c.info.recent && c.info.recent.length) return infoTip(trInfo(c), false, c.title);
    var cmp = c.mk === 'ml3' && c.avg != null ? '' : c.base != null ? ['Trend: ' + pct0(c.rate) + ' (' + c.w + '-' + c.l + ')', 'League Average: ' + pct0(c.base)] : '';
    return infoTip(tipBody(c.title, c.meaning || '', cmp), false, c.title);
  }
  // The trend's (i) (Chris, Dec 17; canvas "Trend info circle", option C): what counts, where the record comes
  // from (the split), then the last 5 games with a Last 10 toggle. Open to everyone while it's new (Chris, Dec 17).
  // a game's result in the (i): totals and team totals read O / U (warm / purple), the rest W / L / P (Chris, Dec 17)
  function tiRes(c, r) {
    if ((c.mk === 'total' || c.mk === 'tt') && r.r !== 'P') {
      var over = /(^|\s)(o\d|Over)/.test(String(r.b || '')), o = (r.r === 'W') === over;
      return '<span class="ti-r ti-' + (o ? 'o' : 'u') + '">' + (o ? 'O' : 'U') + '</span>';
    }
    return '<span class="ti-r ti-' + esc(String(r.r).toLowerCase()) + '">' + esc(r.r) + '</span>';
  }
  var TI_SPLIT = { nonconf: 'Non-conference', conf: 'Conference games', home: 'Home', road: 'Road', l30: 'Last 30 days', prior: 'Before that' };
  function trInfo(c) {
    var I = c.info, head = (c.conf ? c.conf + ' · ' : '') + c.title + ' · ' + trTag(c);
    var scope = c.scope === 'conf' ? (c.dir ? ' Only games where a ' + c.conf + ' team is in that spot, any opponent.' : ' Games with a ' + c.conf + ' team, any opponent.') : '';
    var split = (I.split || []).map(function(x) {
      var n = x[1] + x[2], lab = x[0] === 'conf' && c.conf ? c.conf + ' games' : TI_SPLIT[x[0]] || x[0];
      var p = n ? x[1] / n : null, tone = p == null ? '' : p > (c.base || 0.5) ? ' ti-up' : ' ti-dn';
      return '<span class="ti-box"><span class="ti-lab">' + esc(lab) + '</span><span class="ti-big' + tone + '">' + (n ? pct0(p) : '-') + '</span><span>' + (n ? x[1] + '-' + x[2] : 'No games') + '</span></span>';
    }).join('');
    var rows = I.recent.map(function(r, i) {
      var sc = r.sc && r.sc.length === 2 ? r.sc[0] + '-' + r.sc[1] : '';
      return '<span class="ti-row"' + (i >= 5 ? ' data-ti-x hidden' : '') + '><span class="ti-d">' + esc(r.d) + '</span><span class="ti-g">' + esc(r.b) +
        '<span class="ti-m">' + esc(r.a + ' @ ' + r.h) + '</span></span><span class="ti-sc">' + esc(sc) + '</span>' + tiRes(c, r) + '</span>';
    }).join('');
    function wl(xs) { var w = 0, l = 0; xs.forEach(function(r) { if (r.r === 'W') w++; else if (r.r === 'L') l++; }); return w + '-' + l; }
    var n10 = I.recent.length, tog = '<span class="ti-tog"><span role="button" tabindex="0" class="ti-pill on" data-ti-n="5">Last ' + Math.min(5, n10) + ' · ' + wl(I.recent.slice(0, 5)) + '</span>' +
      (n10 > 5 ? '<span role="button" tabindex="0" class="ti-pill" data-ti-n="10">Last ' + n10 + ' · ' + wl(I.recent) + '</span>' : '') + '</span>';   // spans: the (i) is a button
    return '<span class="ti"><span class="tip-t">' + esc(head) + '</span><span class="tip-d">' + esc((c.meaning || '') + scope) + '</span>' +
      '<span class="ti-split">' + split + '</span>' + tog + '<span class="ti-rows">' + rows + '</span>' +
      '<span class="tip-c">' + esc('League average: ' + pct0(c.base) + '. Pushes left out. ' + (c.seg === 'game' ? 'Final scores.' : segName(anySeg(c.seg) || { key: c.seg, label: c.seg }) + ' scores.')) + '</span></span>';
  }
  function showLast(c) { return c.last && ((TR.tips || {}).show_last || []).indexOf(c.angle) !== -1 ? c.last : ''; }
  function trendCard(c) {
    // a Premium stand-in (Dec 11): the market tag only; assets/access.js locks it (data-pv)
    if (c.pv) return '<div class="tr-card" data-pv="' + c.pv + '"><div class="tr-top"><span class="lt-tag">' + esc(trTag(c)) + '</span>' + confChip(c) + '</div></div>';
    var last = showLast(c);
    var list = c.games.map(function(x) { return { x: x, g: findGame(x.id) }; })
      .filter(function(o) { return o.g && lined(o.g, c.seg); })
      .sort(function(a, b) { return (rowOrder(a.g) - rowOrder(b.g)) || ((a.g.start || '') < (b.g.start || '') ? -1 : 1); });
    var rows = list.map(function(o, i) {
      var g = o.g, x = o.x;
      // the logo loads right away (a lazy one could stay blank as rows move)
      var num = trBetNum(g, c, x);
      var bet = x.side ? 'Bet ' + badge(g[x.side], 16).replace(/ loading="lazy"/g, '') + ' ' + codeLink(g[x.side]) + (num ? ' <span class="tr-num nw">' + esc(num) + '</span>' : '')
        : num ? esc(String(x.label || '').replace(/\s+\d+(\.\d+)?$/, '')) + ' <span class="tr-num nw">' + esc(num) + '</span>' : esc(x.label);   // the total's current line replaces the saved one
      // the trend's "Last time" line under the row: hover or click (desktop), tap (phones, ▾)
      return '<div class="tr-row' + (last ? ' tr-has-last' : '') + '"' + (i >= TR_ROWS ? ' hidden data-extra' : '') + (last ? ' tabindex="0" aria-expanded="false"' : '') + '><span class="tr-time">' + esc(rowStatus(g)) + '</span>' +
        '<span class="tr-match">' + codeLink(g.away) + ' @ ' + codeLink(g.home) + '</span>' +
        '<span class="tr-bet"' + lcAttr(g.id, c.seg, c.mk, x.side, x.bet || (c.mk === 'total' && /^(over|under)/i.test(String(x.label || '')) ? String(x.label).split(' ')[0].toLowerCase() : null)) + '>' + bet + '</span>' + (last ? '<i class="tr-caret" aria-hidden="true">&#9662;</i></div><p class="tr-last">' + esc(last) + '</p>' : '</div>');
    }).join('');
    var more = list.length > TR_ROWS ? '<button type="button" class="tr-more tr-all">More</button>' : '';
    var rec = c.mk === 'ml3' && c.avg != null
      ? 'Hit ' + c.w + ' of ' + (c.w + c.l) + ' at avg ' + priceTxt(c.avg) + ' · <span class="' + unitCls(c.units) + '">' + fmtUnits(c.units) + '</span>'
      : '<span class="tr-pr">' + pct0(c.rate) + ' (' + c.w + '-' + c.l + ')</span> · <span class="' + unitCls(c.units) + '">' + fmtUnits(c.units) + '</span>';
    // no League average line: it's in the (i) (Chris, Nov 30)
    return '<div class="tr-card"><div class="tr-top"><span class="lt-tag">' + esc(trTag(c)) + '</span>' + confChip(c) + trTip(c) + '</div>' +
      '<h3 class="tr-title">' + esc(c.title) + '</h3><div class="tr-rec" title="' + esc((TR.tips.record_line || {}).tooltip || '') + '">' + rec + '</div>' +
      '<div class="tr-rows">' + rows + '</div>' + more + '</div>';
  }
  // League & Conference Trends (Chris, Dec 17; college): a conference card's chip, its logo and short name, to its page
  function confChip(c) {
    if (c.scope !== 'conf' || !c.conf) return '';
    var img = c.cslug ? '<img class="lt-conf-logo" src="' + ROOT + 'assets/logos/conf/' + esc(c.cslug) + '.png" alt="" loading="lazy" onerror="this.remove()">' : '';
    var inner = img + '<span>' + esc(c.conf) + '</span>';
    return c.cslug ? '<a class="lt-conf" href="' + ROOT + SPORT_SLUG + '/conferences/' + esc(c.cslug) + '/">' + inner + '</a>' : '<span class="lt-conf">' + inner + '</span>';
  }
  function hasBet(c) {
    return (c.games || []).some(function(x) { var g = findGame(x.id); return g && lined(g, c.seg); });
  }
  function ltTitle() { return tlCollege() ? 'League &amp; Conference Trends' : 'League Trends'; }
  // the All · League · Conference pills, and the conference dropdown on a conference card (its conference in the group)
  function scopeOk(c, st) { var v = st.scope || 'all'; return v === 'all' || (v === 'conf') === (c.scope === 'conf'); }
  function confCardOk(c) {
    if (c.scope !== 'conf' || !c.cfull || !confOn() || !confCur()) return true;
    var g = tlGroups().filter(function(o) { return o.v === CONF; })[0];
    if (!g) return true;
    return Object.keys(D.teams).some(function(t) { return D.teams[t].conference === c.cfull && g.test(t); });
  }
  // The "All" view: 3-way ML cards never in the first 8, at most one, never a Tie card
  var ALL_NO_ML3 = 8;
  function allCards(cards) {
    var rest = cards.filter(function(c) { return c.mk !== 'ml3'; });
    var one = cards.filter(function(c) { return c.mk === 'ml3' && c.dir; })[0];   // the best side card ("Tie:" cards have no dir)
    if (one && rest.length >= ALL_NO_ML3) {
      var rank = cards.slice(0, cards.indexOf(one)).filter(function(c) { return c.mk !== 'ml3'; }).length;
      rest.splice(Math.max(ALL_NO_ML3, rank), 0, one);
    }
    return rest;
  }
  // the team page's last-8 dots (Trends pages have none)
  function dots(seq, kind) {
    return '<span class="tr-dots" aria-hidden="true">' + seq.slice(-8).map(function(v) {
      return '<i class="' + (v === kind ? 'on' : v === 'T' || v === 'P' ? 'mid' : '') + '"></i>';
    }).join('') + '</span>';
  }

  // ---- each team's season in one segment, for Matchup and Streak Trends
  // seq per market: [{r, g}] oldest first. ml: W / L / T; ats: W / L / P;
  // total: O / U / P; btts, rfi: Y / N.
  var TEAM_SEQ = {};
  function teamSeqs(before, k) {
    var key = before + '|' + k;
    if (TEAM_SEQ[key]) return TEAM_SEQ[key];
    var out = {};
    allDates().forEach(function(d) {
      if (d >= before) return;
      D.games[d].forEach(function(g) {
        var r = segRes(g, k);
        if (g.state !== 'final' || !r || !r.sc || r.na) return;
        ['away', 'home'].forEach(function(side) {
          function mk() { return { ml: [], ats: [], total: [], btts: [], rfi: [], mlD1: [], tt: [] }; }
          var s = g[side], o = out[s] || (out[s] = mk());
          o.v = o.v || { home: mk(), away: mk() };   // Streak Trends' Home / Away: the team's runs at that venue
          [o, o.v[side]].forEach(function(o) {
            if (r.su && r.su !== 'NA') o.ml.push(side === 'away' ? r.su : flipR(r.su));
            // college Streak Trends: the moneyline against Division I (FBS) teams only
            if (r.su && r.su !== 'NA' && D.teams[g[side === 'away' ? 'home' : 'away']]) o.mlD1.push(side === 'away' ? r.su : flipR(r.su));
            if (r.ats && r.ats !== 'NA') o.ats.push(side === 'away' ? r.ats : flipR(r.ats));
            if (r.tot && r.tot !== 'NA') o.total.push(r.tot);
            if (r.btts === 'Y' || r.btts === 'N') o.btts.push(r.btts);
            if (r.rfi === 'Y' || r.rfi === 'N') o.rfi.push(r.rfi);
            var tx = (r.tt || [])[side === 'away' ? 0 : 1];
            if (tx && tx !== 'NA') o.tt.push(tx);   // the team's own total: O / U / P
          });
        });
      });
    });
    return (TEAM_SEQ[key] = out);
  }
  function streakOf(seq) {
    var n = 0, last = seq[seq.length - 1];
    if (!last || last === 'T' || last === 'P') return null;
    for (var i = seq.length - 1; i >= 0 && seq[i] === last; i--) n++;
    return { kind: last, n: n };
  }
  var HIT = { ml: 'W', ats: 'W', total: 'O', btts: 'Y', rfi: 'Y', tt: 'O' }, MISS = { ml: 'L', ats: 'L', total: 'U', btts: 'N', rfi: 'N', tt: 'U' };
  // The team's lean in one market: {kind, x, y, rate} or null. ml counts
  // ties as games played; ats / total leave pushes out.
  var LEAN_MIN = 5;   // a lean ("usually"): 60%+ of a team's games, this many played
  function leanOf(m, seq) {
    var a = 0, b = 0, t = 0;
    seq.forEach(function(x) { if (x === HIT[m]) a++; else if (x === MISS[m]) b++; else t++; });
    var y = m === 'ml' ? a + b + t : a + b;
    if (y < LEAN_MIN) return null;
    var kind = a >= b ? HIT[m] : MISS[m], x = Math.max(a, b);
    return x / y >= 0.6 ? { kind: kind, x: x, y: y, rate: x / y, a: a } : null;
  }
  function countOf(m, seq, kind) {
    var x = 0, y = 0;
    seq.forEach(function(v) { if (v === kind) x++; if (m === 'ml' || v === HIT[m] || v === MISS[m]) y++; });
    return { x: x, y: y };
  }
  function lineWords(m, kind, k) {
    var s = segWord(k);
    if (m === 'ml') return 'has ' + (kind === 'W' ? 'won' : 'lost') + ' the ' + s;
    if (m === 'ats') return kind === 'W' ? 'has covered the ' + s + ' spread' : 'has failed to cover the ' + s + ' spread';
    if (m === 'total') return 'has gone ' + (kind === 'O' ? 'Over' : 'Under') + (D.sport === 'nhl' && k !== 'game' ? ' 1.5' : ' the ' + s + ' total');
    if (m === 'btts') return 'has gone BTTS ' + (kind === 'Y' ? 'Yes' : 'No');
    return 'has gone ' + (kind === 'Y' ? 'YRFI' : 'NRFI');
  }
  function streakWords(slug, m, s, k) {
    var nm = shortName(slug), sw = segWords(k), n = s.n + ' straight';
    if (m === 'ml') return nm + ' have ' + (s.kind === 'W' ? 'won' : 'lost') + ' the ' + segWord(k) + ' ' + n;
    if (m === 'ats') return nm + ' have ' + (s.kind === 'W' ? 'covered' : 'failed to cover') + ' the ' + segWord(k) + ' spread ' + n;
    var w = m === 'total' ? (s.kind === 'O' ? 'Over' : 'Under') + (D.sport === 'nhl' && k !== 'game' ? ' 1.5' : '') : m === 'btts' ? 'BTTS ' + (s.kind === 'Y' ? 'Yes' : 'No') : (s.kind === 'Y' ? 'YRFI' : 'NRFI');
    return nm + ' ' + sw + ' have gone ' + w + ' ' + n;
  }
  // The markets a pill covers (ml3 reads the moneyline's results)
  function teamMarkets(k, mkt) {
    var ms = TR.markets.filter(function(x) { return x[0] === k; }).map(function(x) { return x[1] === 'ml3' ? 'ml' : x[1]; });
    if (mkt && mkt !== 'all') ms = [mkt === 'ml3' ? 'ml' : mkt];
    return ms.filter(function(m, i) { return ms.indexOf(m) === i && HIT[m]; });
  }
  // Matchup Trends (option A): per market, each team's 60%+ lean (10+
  // games), strongest first, with its current streak of 3+
  var MT_MAX = 4;
  function mktHead(k, m) {
    var t = segTag(k);
    if (m === 'total') return t + (k === 'game' && periodFamily() ? ' Total' : ' O/U' + (D.sport === 'nhl' ? ' 1.5' : ''));
    return t + ' ' + ({ ml: 'ML', ml3: 'Tie · 3-Way', ats: spreadWord(), btts: 'BTTS', rfi: 'NRFI' }[m] || m);
  }
  function sideWord(m, kind, k) {
    var t = segTag(k);
    if (m === 'ml') return t + (kind === 'W' ? ' Win' : ' Loss');
    if (m === 'ats') return t + ' ' + atsWord() + ' ' + (kind === 'W' ? 'Win' : 'Loss');
    if (m === 'total') return kind === 'O' ? 'Over' : 'Under';
    if (m === 'btts') return kind === 'Y' ? 'Yes' : 'No';
    return kind === 'Y' ? 'YRFI' : 'NRFI';
  }
  // streak heat (CLAUDE.md --heat-1..4): 3-4, 5-6, 7-8, 9+, the same in every market
  function heatCls(n) { return 'heat heat-' + (n >= 9 ? 4 : n >= 7 ? 3 : n >= 5 ? 2 : 1); }
  function streakChip(m, st) {
    if (!st || st.n < 3) return '';
    return '<span class="mt-streak ' + heatCls(st.n) + '">' + st.n + ' straight</span>';
  }
  // a market's label from both teams' leans: moneyline and spread
  // Heavyweights (both win / cover), Dumpster Fire (both lose / miss),
  // Mismatch (one of each); totals, BTTS and NRFI Fireworks (both Over / Yes),
  // Lockdown (both Under / No), Tug of War (they disagree)
  // a game on Matchup Trends: a line in the segment; the 2nd Half's is only
  // set at halftime, so before then its Game line counts (Chris, Nov 29)
  function mtLined(g, k) { return lined(g, k) || (k === '2h' && lined(g, 'game')); }
  function mtLabelId(m, x) {
    if (!x || !x.away || !x.home) return null;
    if (m === 'total' || m === 'btts' || m === 'rfi') return x.away !== x.home ? 'tug_of_war' : x.away === HIT[m] ? 'fireworks' : 'lockdown';
    if (m === 'ml' || m === 'ats') return x.away !== x.home ? 'mismatch' : x.away === 'W' ? 'heavyweights' : 'dumpster_fire';
    return null;
  }
  function mtChip(id, m, k) {
    var l = id && (TR.tips.matchup_labels || {})[id];
    return l ? labelChip(l.label, labelText(l, (TR.segments || {})[k] || 'opening segment', m === 'btts')) : '';
  }
  // a matchup label's definition: {segment}s reads "1st periods" (the first
  // five stays "first five"); BTTS labels have their own wording
  function labelText(l, seg, btts) {
    var t = (btts && l.tooltip_btts) || l.tooltip || '';
    return t.replace(/\{segment\}s/g, seg === 'first five' ? seg : seg + 's').replace(/\{segment\}/g, seg);
  }
  // a finished game's result for one team's lean: Hit / Miss / Push, or null
  function leanResult(g, k, m, side, kind) {
    var r = segRes(g, k);
    if (g.state !== 'final' || !r || !r.sc || r.na) return null;
    var v = m === 'ml' ? (r.su && r.su !== 'NA' ? (side === 'away' ? r.su : flipR(r.su)) : null)
      : m === 'ats' ? (r.ats && r.ats !== 'NA' ? (side === 'away' ? r.ats : flipR(r.ats)) : null)
      : m === 'total' ? (r.tot !== 'NA' ? r.tot : null) : m === 'btts' ? r.btts : r.rfi;
    if (!v) return null;
    return v === kind ? 'hit' : v === 'T' || v === 'P' ? 'push' : 'miss';
  }
  var RES_WORD = { hit: 'Hit', miss: 'Miss', push: 'Push' };
  // Stalemate (NHL Tie · 3-Way): both teams' periods ended tied in STALE_MIN+
  // of their games (LEAN_MIN+ played); the league runs about 34% (Chris, Nov 28)
  var STALE_MIN = 0.4;
  function staleOf(seq) {
    var t = 0;
    seq.forEach(function(x) { if (x === 'T' || x === 'P') t++; });
    return seq.length >= LEAN_MIN && t / seq.length >= STALE_MIN ? { kind: 'T', x: t, y: seq.length, rate: t / seq.length } : null;
  }
  function staleItem(g, k, seqs, past) {
    var lines = [];
    ['away', 'home'].forEach(function(side) {
      var slug = g[side], seq = ((seqs[slug] || {}).ml) || [], ln = staleOf(seq);
      if (!ln) return;
      var res = null, r = segRes(g, k);
      if (past && g.state === 'final' && r && r.sc && !r.na && r.su && r.su !== 'NA') res = r.su === 'T' || r.su === 'P' ? 'hit' : 'miss';
      var n = 0;
      for (var i = seq.length - 1; i >= 0 && (seq[i] === 'T' || seq[i] === 'P'); i--) n++;
      var end = past ? (res ? '<span class="mt-res mt-r-' + res + '">' + RES_WORD[res] + '</span>' : '') : (n >= 3 ? '<span class="mt-streak ' + heatCls(n) + '">' + n + ' straight</span>' : '');
      lines.push({ rate: ln.rate, html: '<div class="mt-line">' + teamLink(slug, badge(slug, 18) + '<b>' + esc(tcode(slug)) + '</b>') +
        '<span class="mt-side">' + esc(seg(k).tag + ' Tie') + '</span>' +
        '<span class="mt-pct">' + pct0(ln.rate) + ' <span class="mt-rec">(' + ln.x + '-' + (ln.y - ln.x) + ')</span></span>' +
        '<span class="mt-st">' + end + '</span></div>' });
    });
    if (lines.length < 2) return null;
    lines.sort(function(a, b) { return b.rate - a.rate; });
    return { k: k, m: 'ml3', id: 'stalemate', lines: lines, rate: (lines[0].rate + lines[1].rate) / 2 };
  }
  // One game's labeled markets: [{k, m, id, lines}] (both teams lean in the
  // market; the line per team: NY · 1H Under · 79% (11-3), then on past
  // dates Hit / Miss / Push, today and later its streak of 3+)
  function matchupItems(g, ks, before, past, mkt) {
    var items = [];
    ks.forEach(function(k) {
      var seqs = teamSeqs(before, k);
      if (mkt === 'ml3') {
        var it = D.sport === 'nhl' && (TR.tips.matchup_labels || {}).stalemate ? staleItem(g, k, seqs, past) : null;
        if (it) items.push(it);
        return;
      }
      teamMarkets(k, mkt).forEach(function(m) {
        var leans = {}, lines = [];
        ['away', 'home'].forEach(function(side) {
          var slug = g[side], seq = ((seqs[slug] || {})[m]) || [], ln = leanOf(m, seq);
          if (!ln) return;
          leans[side] = ln.kind;
          var res = past ? leanResult(g, k, m, side, ln.kind) : null;
          var end = past ? (res ? '<span class="mt-res mt-r-' + res + '">' + RES_WORD[res] + '</span>' : '') : streakChip(m, streakOf(seq));
          // moneyline / spread: the team's own record and win (cover) rate,
          // a losing team's too ("Game ML 22% (6-21)"); totals, BTTS and NRFI
          // the side they lean to ("1Q Under 70% (7-3)")
          var side2 = m === 'ml' || m === 'ats', word = side2 ? segTag(k) + (m === 'ml' ? ' ML' : ' ' + atsWord()) : stkWord(m, ln.kind, k);
          var px = side2 ? ln.a : ln.x, pr = side2 ? ln.a / ln.y : ln.rate;
          lines.push({ rate: ln.rate, html: '<div class="mt-line">' + teamLink(slug, badge(slug, 18) + '<b>' + esc(tcode(slug)) + '</b>') +
            '<span class="mt-side">' + esc(word) + '</span>' +
            '<span class="mt-pct">' + pct0(pr) + ' <span class="mt-rec">(' + px + '-' + (ln.y - px) + ')</span></span>' +
            '<span class="mt-st">' + end + '</span></div>' });
        });
        var id = mtLabelId(m, leans);
        if (!id || !(TR.tips.matchup_labels || {})[id]) return;
        lines.sort(function(a, b) { return b.rate - a.rate; });
        items.push({ k: k, m: m, id: id, lines: lines, rate: (lines[0].rate + lines[1].rate) / 2 });
      });
    });
    return items;
  }
  // a game's card for the chosen label (all: every labeled market, each with its label)
  function matchupCard(g, items, lbl, past) {
    var MT_NAME_MAX = 24;   // both names' characters: more than this and the head shows codes
    function nm(slug) { return badge(slug, 22) + '<span class="nm-full">' + esc(shortName(slug)) + '</span><span class="nm-abbr">' + esc(tcode(slug)) + '</span>'; }
    var groups = items.map(function(x) {
      return '<div class="mt-group"><div class="mt-ghead"><span class="t-label">' + esc(mktHead(x.k, x.m)) + '</span></div>' +
        x.lines.map(function(l) { return l.html; }).join('') + '</div>';
    }).join('');
    // the time on its own line, top left; the matchup on one line under it, codes when both names together run long
    // (Chris, Dec 17: "I don't like it... abbreviate... or move Time to top left corner... consistency")
    var long = (shortName(g.away) + shortName(g.home)).length > MT_NAME_MAX;
    // no label badge on the card (Chris, Dec 17: the section heading names it)
    return '<div class="st-card mt-game" id="mt-' + esc(g.id) + '"><div class="mt-head' + (long ? ' mt-head-long' : '') + '"><span class="mt-top"><span class="tr-time">' + esc(past ? 'FINAL' : trTime(g.start)) + '</span></span>' +
      '<span class="mt-vs">' + teamLink(g.away, nm(g.away)) + '<span class="mt-at">@</span>' + teamLink(g.home, nm(g.home)) + '</span></div>' + groups + '</div>';
  }
  // Matchup Trends: the label chips (All · Fireworks · Lockdown · Heavyweights ·
  // Dumpster Fire · Mismatch · Tug of War, each with its count), then the games
  // that earned the chosen label, showing only those markets; a game with
  // several labels shows under each. Games with none aren't here (the
  // Matchups page has every game). Strongest first, MT_GAMES at a time.
  var MT_ORDER = ['fireworks', 'lockdown', 'heavyweights', 'dumpster_fire', 'mismatch', 'tug_of_war', 'stalemate'];
  function mtSection(o) {
    var st = trState('mt'), allMode = st.mode === 'all';
    // until a pill is picked: the first segment and market with a labeled matchup
    if (!allMode && !st.picked) {
      var first = null;
      trSegs().some(function(sg) {
        return trMkts(sg.key).some(function(x) {
          var hit = o.games.some(function(g) { return mtLined(g, sg.key) && matchupItems(g, [sg.key], o.before, o.past, x[1]).length; });
          if (hit) first = [sg.key, x[1]];
          return hit;
        });
      });
      if (first) { st.seg = first[0]; st.mkt = first[1]; }
    }
    var ks = allMode ? trSegs().map(function(x) { return x.key; }) : trKeys(st.seg), lbl = st.lbl || 'all';
    var games = o.games.filter(function(g) { return ks.some(function(k) { return mtLined(g, k); }); });
    var per = games.map(function(g) {
      var gk = ks.filter(function(k) { return mtLined(g, k); });
      if (!allMode) return { g: g, items: matchupItems(g, gk, o.before, o.past, st.mkt) };
      // All: every segment and market (NHL's Stalemate too)
      var its = matchupItems(g, gk, o.before, o.past, 'all');
      if (D.sport === 'nhl') its = its.concat(matchupItems(g, gk, o.before, o.past, 'ml3'));
      return { g: g, items: its };
    });
    var counts = {};
    per.forEach(function(x) { MT_ORDER.forEach(function(id) { if (x.items.some(function(i) { return i.id === id; })) counts[id] = (counts[id] || 0) + 1; }); });
    var labels = TR.tips.matchup_labels || {};
    // the six labels only (no All): the picked one, else the first with matchups
    var ids = MT_ORDER.filter(function(id) { return labels[id] && (id !== 'stalemate' || D.sport === 'nhl'); });
    if (ids.indexOf(lbl) === -1 || !counts[lbl]) lbl = ids.filter(function(id) { return counts[id]; })[0] || ids[0];
    // only the labels with a matchup on the slate (Chris, Nov 29: no 0 pills)
    var live = ids.filter(function(id) { return counts[id]; });
    var chips = live.length ? '<div class="seg-toggle tr-frow mt-lbls" role="group" aria-label="Matchup label">' +
      live.map(function(id) { return [id, labels[id].label, counts[id]]; }).map(function(x) {
        return '<button class="seg-btn" data-mtl="' + x[0] + '" aria-pressed="' + (x[0] === lbl) + '">' + esc(x[1]) + ' <span class="mt-n">' + x[2] + '</span></button>';
      }).join('') + '</div>' : '';
    var shown = per.map(function(x) {
      var its = x.items.filter(function(i) { return i.id === lbl; });
      return its.length ? { g: x.g, items: its, rate: its.reduce(function(a, i) { return a + i.rate; }, 0) / its.length } : null;
    }).filter(Boolean);
    // by start time, the next game first (All: the strongest first)
    shown.sort(allMode ? function(a, b) { return (b.rate - a.rate) || (a.g.start || '').localeCompare(b.g.start || ''); }
      : function(a, b) { return (a.g.start || '').localeCompare(b.g.start || '') || (b.rate - a.rate); });
    var def = labels[lbl] && live.length ? '<h3 class="mt-head">' + esc(labels[lbl].label) + '</h3><p class="tp-sub mt-def">' + defHi(esc(labelText(labels[lbl], allMode || st.seg === 'all' ? 'segment' : ((TR.segments || {})[st.seg] || 'segment'), false))) + '</p>' : '';
    var body = shown.length ? '<div class="mt-grid">' + shown.map(function(x, i) {
      var h = matchupCard(x.g, x.items, lbl, o.past);
      return i >= MT_GAMES ? h.replace('<div class="st-card mt-game"', '<div hidden class="st-card mt-game"') : h;
    }).join('') + '</div>' + (shown.length > MT_GAMES ? '<button type="button" class="tr-more" data-mt-more>More</button>' : '')
      : '<div class="no-games-note">' + (!games.length ? 'No games ' + esc(o.none) + '.' : !live.length ? 'No matchup trends for these games.' : 'No matchups fit this label.') + '</div>';
    return '<section class="trends-page-section" id="matchup-trends"><div class="tph"><div><h2>Matchup Trends</h2></div></div>' + trFilters('mt', true) + chips + def + body + '</section>';
  }
  // ---------------------------------------------------------------- TEAM TRENDS
  // the shared engine and card (assets/team_trends.js): All | Segment, the
  // badge pills, units first; the same on team and matchup pages
  var TT = null;
  function ttEngine() { return TT || (TT = window.RTYBTeamTrends ? window.RTYBTeamTrends.create(D, TR.markets) : null); }
  var TT_H = {
    team: function(slug) { return teamLink(slug, badge(slug, 18) + '<b class="tt-team">' + esc(tcode(slug)) + '</b>'); },
    code: function(slug) { return codeLink(slug); },
    logo: function(slug) { return badge(slug, 16).replace(/ loading="lazy"/g, ''); },
    time: function(g) { return rowStatus(g); }
  };
  function ttSection(o) {
    var html = '<section class="trends-page-section" id="team-trends"><div class="tph"><div><h2>Team Trends</h2></div></div>';
    var e = ttEngine();
    if (!e) return '';
    if (!o.games.length) return html + '<div class="no-games-note">No ' + esc(D.label) + ' games ' + esc(o.none) + '.</div></section>';
    return html + e.box(e.cards({ games: o.games, before: o.before }), TT_H, { past: o.past, none: 'No team on this slate is at 70%+ or 30% or less yet.' }) + '</section>';
  }
  // the label chip with its own "i" next to it
  function labelChip(text, def) {
    return '<span class="lbl-chip"><span class="mt-label">' + esc(text) + '</span>' + infoTip(tipBody(text, def), false, text) + '</span>';
  }

  // Streak Trends: follows the segment and market pills. One group per
  // market (top STK_TOP, longest first, then "+N more teams on N+ streaks"),
  // only teams playing on the slate (football: the week); a group with none
  // says so. Rows: the heat chip (the run's length) · logo · code · streak,
  // then the opponent + time under the code, every device. All / Home / Away:
  // Home is each team's run in its home games, for teams at home on the
  // slate (Away the same on the road). "All active streaks" opens every
  // team's run in place. Runs: 3+ in every sport; college moneyline runs
  // count Division I (FBS) games only.
  var STK_TOP = 5;
  function stkMin() { return 3; }
  function stkCollege() { return D.sport === 'ncaab' || D.sport === 'ncaaf' || D.sport === 'ncaabase'; }
  var STK_ORDER = { nhl: ['ml', 'total', 'btts', 'ml3'], mlb: ['rfi', 'ml', 'ats', 'total'] };
  function stkMarkets(k, mkt) {
    var order = STK_ORDER[D.sport] || ['ats', 'ml', 'total'];
    var ms = TR.markets.filter(function(x) { return x[0] === k && (HIT[x[1]] || x[1] === 'ml3'); });
    if (mkt !== 'all') ms = ms.filter(function(x) { return x[1] === mkt; });
    return ms.sort(function(a, b) { return order.indexOf(a[1]) - order.indexOf(b[1]); });
  }
  function stkWord(m, kind, k) {
    var t = segTag(k);
    if (m === 'ml' || m === 'ml3') return t + (kind === 'W' ? ' Win' : kind === 'T' ? ' Tie' : ' Loss');
    if (m === 'ats') return t + ' ' + atsWord() + ' ' + (kind === 'W' ? 'Win' : 'Loss');
    if (m === 'total') return t + ' ' + (kind === 'O' ? 'Over' : 'Under') + (D.sport === 'nhl' && k !== 'game' ? ' 1.5' : '');
    if (m === 'btts') return t + ' BTTS ' + (kind === 'Y' ? 'Yes' : 'No');
    return kind === 'Y' ? 'YRFI' : 'NRFI';
  }
  // 3-way: the moneyline's results with ties as their own run
  function stkOf(m, seq) {
    if (m !== 'ml3') return streakOf(seq);
    var n = 0, last = seq[seq.length - 1];
    if (!last) return null;
    for (var i = seq.length - 1; i >= 0 && seq[i] === last; i--) n++;
    return { kind: last, n: n };
  }
  function streakSection(games, before, none, all) {
    var st = trState('stk'), k = st.seg;
    var seqs = teamSeqs(before, k), playing = {}, weekly = D.schedule === 'week';
    // a team's next game on the slate (football: the week)
    games.slice().sort(function(a, b) { return (a.start || '') < (b.start || '') ? -1 : 1; }).forEach(function(g) {
      playing[g.away] = playing[g.away] || g; playing[g.home] = playing[g.home] || g;
    });
    var min = stkMin(), ven = st.side;
    var groups = stkMarkets(k, st.mkt).map(function(x) {
      var m = x[1], list = [];
      Object.keys(all ? seqs : playing).forEach(function(slug) {
        var key = m === 'ml3' ? 'ml' : m === 'ml' && stkCollege() ? 'mlD1' : m, g = playing[slug];
        // Home / Away: teams at that venue on the slate (every team's run there when "All active streaks" is open)
        if (ven !== 'all' && g && g[ven] !== slug) return;
        if (ven !== 'all' && !g && !all) return;
        var src = ven === 'all' ? seqs[slug] : ((seqs[slug] || {}).v || {})[ven];
        var seq = ((src || {})[key]) || [], st = stkOf(m, seq);
        if (!st || st.n < min) return;
        list.push({ slug: slug, m: m, s: st, g: g });
      });
      list.sort(function(a, b) { return b.s.n - a.s.n || (((a.g || {}).start || '') < ((b.g || {}).start || '') ? -1 : 1); });
      var more = all ? 0 : Math.max(0, list.length - STK_TOP);
      return { m: m, full: list, label: x[2].replace('Total', 'O/U'), list: all ? list : list.slice(0, STK_TOP), more: more };
    });
    // 3-way: shown only when its list differs from the moneyline's (same teams, same counts = hidden)
    function stkSig(x) { return x.full.map(function(e) { return e.slug + ':' + e.s.n; }).sort().join(','); }
    var stkMl = groups.filter(function(x) { return x.m === 'ml'; })[0];
    if (stkMl) groups = groups.filter(function(x) { return x.m !== 'ml3' || stkSig(x) !== stkSig(stkMl); });
    if (all) groups = groups.filter(function(x) { return x.list.length; });
    var where = ven === 'home' ? ' at home' : ven === 'away' ? ' on the road' : '';
    function row(x) {
      var g = x.g, opp = g ? (g.home === x.slug ? 'vs ' : '@ ') + tcode(g.home === x.slug ? g.away : g.home) : '';
      var when = g ? (g.state === 'final' ? 'FINAL' : weekly ? trTime(g.start) : rowStatus(g)) : '';
      return '<div class="stk-row"><span class="sk-len ' + heatCls(x.s.n) + '">' + x.s.n + '</span>' +
        '<span class="stk-l1">' + teamLink(x.slug, badge(x.slug, 20) + '<span>' + esc(tcode(x.slug)) + '</span>') +
        '<span class="stk-run">' + lineAbbr(esc(stkWord(x.m, x.s.kind, k) + where)) + '</span></span>' +
        '<span class="stk-l2">' + esc([opp, when].filter(Boolean).join(' · ')) + '</span></div>';
    }
    var when = weekly ? 'this week' : 'today';
    var body = !all && !Object.keys(playing).length ? '<div class="no-games-note">No games ' + esc(none) + '.</div>'
      : groups.length ? groups.map(function(x) {
        return '<div class="st-card stk-group"><div class="st-head"><h4>' + esc(x.label) + '</h4></div>' +
          (x.list.length ? x.list.map(row).join('') : '<p class="stk-none">No active streaks of ' + min + ' or more ' + when + '.</p>') +
          (x.more ? '<button type="button" class="tr-link stk-more" data-all-streaks>+' + x.more + ' more team' + (x.more === 1 ? '' : 's') + ' on ' + min + '+ streaks &rarr;</button>' : '') + '</div>';
      }).join('') : '<div class="no-games-note">No team is on a run of ' + min + ' or more.</div>';
    return '<section class="trends-page-section" id="streak-trends"><div class="tph"><div><h2>Streak Trends</h2>' +
      '<p class="tp-sub">' + esc(((TR.tips.streaks || {}).section || '').replace(/run of \d+ or more/, 'run of ' + stkMin() + ' or more')) + '</p></div></div>' + trFilters('stk') +
      '<div class="stk-grid' + (st.mkt !== 'all' ? ' stk-one' : '') + '">' + body + '</div>' +
      (all ? '' : '<button type="button" class="tr-link" data-all-streaks>All active streaks &rarr;</button>') + '</section>';
  }

  // Goalie Trends / Pitcher Trends (Chris, Dec 10): NHL and MLB only, between Team and League
  // Trends. Each starter on the slate: his trend (5+ starts, 70%+ in one market; Chris: 5 for goalies,
  // 3 for pitchers) and his streak (3+ straight starts), the strongest of each, with his team's
  // logo. Today: confirmed starters only (NHL: the league's
  // game sheet; MLB: the probables); a past day: who started, and whether it hit.
  var GT_RATE = 0.7, GT_EDGE = 0.12;   // 70%+ and 12+ points over the league's rate in that market (Chris, Dec 10: tight)
  function gtOn() { return hasStarters(); }
  function gtMin() { return D.sportType === 'baseball' ? 3 : 5; }
  function gtSure(g, p) { return p && p.id != null && (g.state !== 'pre' || D.sportType === 'baseball' || p.status === 'confirmed'); }
  // the markets: per segment, the team's moneyline, the total, BTTS / NRFI, and runs or goals allowed
  function gtMarkets(k) {
    var ms = TR.markets.filter(function(x) { return x[0] === k; }).map(function(x) { return x[1]; });
    var out = [];
    ['ml', 'total', 'btts', 'rfi'].forEach(function(m) { if (ms.indexOf(m) !== -1) out.push(m); });
    if (ms.indexOf('tt') !== -1 && k !== 'game') out.push('ga');
    return out;
  }
  // one start's result in a market, from the starter's side: ml W / L / T, total O / U, btts / rfi Y / N,
  // ga O (the other team scored) / U (held scoreless)
  function gtRes(g, side, k, m) {
    var r = segRes(g, k);
    if (!r || !r.sc || r.na) return null;
    if (m === 'ml') return r.su && r.su !== 'NA' ? (side === 'away' ? r.su : flipR(r.su)) : null;
    if (m === 'total') return r.tot === 'O' || r.tot === 'U' ? r.tot : null;
    if (m === 'btts') return r.btts === 'Y' || r.btts === 'N' ? r.btts : null;
    if (m === 'rfi') return r.rfi === 'Y' || r.rfi === 'N' ? r.rfi : null;
    if (m === 'ga') { var t = (r.tt || [])[side === 'away' ? 1 : 0]; return t === 'O' || t === 'U' ? t : null; }
    return null;
  }
  var GT_HIT = { ml: 'W', total: 'O', btts: 'Y', rfi: 'Y', ga: 'O' }, GT_MISS = { ml: 'L', total: 'U', btts: 'N', rfi: 'N', ga: 'U' };
  function gtWord(m, kind, k) {
    var t = segTag(k);
    if (m === 'ga') return t + ': ' + (kind === 'O' ? 'opponent scored' : 'opponent held scoreless');
    return stkWord(m, kind, k);
  }
  // every start before the day, by starter id: [{g, side}] oldest first
  var GT_STARTS = {};
  function gtStarts(before) {
    if (GT_STARTS[before]) return GT_STARTS[before];
    var out = {};
    allDates().forEach(function(d) {
      if (d >= before) return;
      D.games[d].forEach(function(g) {
        if (g.state !== 'final') return;
        ['away', 'home'].forEach(function(side) {
          var p = starterOf(g, side);
          if (p && p.id != null) (out[p.id] = out[p.id] || []).push({ g: g, side: side });
        });
      });
    });
    return (GT_STARTS[before] = out);
  }
  // the league's rate per market and side before the day: {m|kind: rate}
  var GT_BASE = {};
  function gtBase(before, k) {
    var key = before + '|' + k;
    if (GT_BASE[key]) return GT_BASE[key];
    var all = gtStarts(before), n = {}, hit = {};
    Object.keys(all).forEach(function(id) { all[id].forEach(function(x) {
      gtMarkets(k).forEach(function(m) {
        var v = gtRes(x.g, x.side, k, m);
        if (!v || (m !== 'ml' && v !== GT_HIT[m] && v !== GT_MISS[m])) return;
        n[m] = (n[m] || 0) + 1; hit[m + '|' + v] = (hit[m + '|' + v] || 0) + 1;
      });
    }); });
    var out = {};
    Object.keys(hit).forEach(function(mk) { out[mk] = hit[mk] / n[mk.split('|')[0]]; });
    return (GT_BASE[key] = out);
  }
  // a starter's best trend and longest streak in the segment
  function gtFind(starts, k, base) {
    var best = null, run = null;
    gtMarkets(k).forEach(function(m) {
      var seq = starts.map(function(x) { return gtRes(x.g, x.side, k, m); }).filter(Boolean);
      var a = 0, b = 0;
      seq.forEach(function(v) { if (v === GT_HIT[m]) a++; else if (v === GT_MISS[m]) b++; });
      var y = m === 'ml' ? seq.length : a + b;
      if (y >= gtMin()) {
        var kind = a >= b ? GT_HIT[m] : GT_MISS[m], x = Math.max(a, b), rate = x / y;
        var edge = rate - (base[m + '|' + kind] || 0.5);
        if (rate >= GT_RATE && edge >= GT_EDGE && (!best || edge > best.edge || (edge === best.edge && y > best.y))) best = { m: m, kind: kind, x: x, y: y, rate: rate, edge: edge };
      }
      var st = streakOf(seq);
      if (st && st.n >= 3 && (!run || st.n > run.n)) run = { m: m, kind: st.kind, n: st.n };
    });
    return { trend: best, streak: run };
  }
  // a generic goalie mask (NHL) or ball cap (MLB) in the team's color, the code under it
  // the team's logo and code (Chris, Dec 10: logos, not the stick / baseball)
  function gtArt(slug) {
    return '<span class="gt-mask">' + teamLink(slug, badge(slug, 36)) + '<span class="gt-code">' + esc(tcode(slug)) + '</span></span>';
  }
  // a past start's result for a line: Hit green / Miss red / Push, the same chip as Team and Matchup Trends (Chris, Dec 13)
  function gtOutcome(g, side, k, x) {
    if (g.state !== 'final') return '';
    var v = gtRes(g, side, k, x.m);
    if (!v) return '';
    var res = v === x.kind ? 'hit' : v === 'T' || v === 'P' ? 'push' : 'miss';
    return '<span class="mt-res mt-r-' + res + '">' + RES_WORD[res] + '</span>';
  }
  function gtSection(o) {
    if (!gtOn()) return '';
    var segs = trSegs().filter(function(s) { return gtMarkets(s.key).length; });
    if (!segs.length) return '';
    var st = TRF.gt || (TRF.gt = { seg: segs[0].key });
    if (!segs.some(function(s) { return s.key === st.seg; })) st.seg = segs[0].key;
    var k = st.seg, starts = gtStarts(o.before), base = gtBase(o.before, k), mlb = D.sportType === 'baseball', who = mlb ? 'pitcher' : 'goalie';
    var cards = [], waiting = 0;
    o.games.slice().sort(function(a, b) { return (a.start || '') < (b.start || '') ? -1 : 1; }).forEach(function(g) {
      ['away', 'home'].forEach(function(side) {
        var p = starterOf(g, side);
        if (!gtSure(g, p)) { if (g.state === 'pre') waiting++; return; }
        var f = gtFind(starts[p.id] || [], k, base);
        if (!f.trend && !f.streak) return;
        cards.push({ g: g, side: side, p: p, f: f, score: (f.trend ? f.trend.edge * 40 : 0) + (f.streak ? f.streak.n : 0) });
      });
    });
    cards.sort(function(a, b) { return b.score - a.score; });
    function card(c) {
      var g = c.g, slug = g[c.side], opp = g[c.side === 'home' ? 'away' : 'home'], t = c.f.trend, sk = c.f.streak;
      var status = g.state === 'pre' ? (mlb ? 'Probable' : 'Confirmed') + ' &middot; ' + esc(trTime(g.start)) : esc(rowStatus(g));
      var lines = '';
      if (t) lines += '<div class="gt-line"><span class="t-label">Trend</span><span class="gt-txt">' + esc(gtWord(t.m, t.kind, k)) + ' in ' + t.x + ' of ' + t.y + ' starts <span class="gt-pct">(' + Math.round(t.rate * 100) + '%)</span></span>' + gtOutcome(g, c.side, k, t) + '</div>';
      if (sk) lines += '<div class="gt-line"><span class="t-label">Streak</span><span class="gt-txt"><span class="sk-len ' + heatCls(sk.n) + '">' + sk.n + '</span> ' + esc(gtWord(sk.m, sk.kind, k)) + ' in his last ' + sk.n + ' starts</span>' + gtOutcome(g, c.side, k, sk) + '</div>';
      return '<div class="st-card gt-card">' + gtArt(slug) + '<div class="gt-body"><div class="gt-who"><span class="gt-name">' + esc(c.p.name || starterLast(c.p)) + '</span>' +
        '<span class="gt-game">' + esc(tcode(slug) + (c.side === 'home' ? ' vs ' : ' @ ') + tcode(opp)) + ' &middot; ' + status + '</span></div>' + lines + '</div></div>';
    }
    var name = mlb ? 'Pitcher Trends' : 'Goalie Trends';
    var pills = segs.length > 1 ? '<div class="seg-toggle tr-frow" role="group" aria-label="Segment">' + segs.map(function(s) {
      return '<button class="seg-btn" data-gt-seg="' + s.key + '" aria-pressed="' + (s.key === k) + '">' + trSegLabel(s) + '</button>';
    }).join('') + '</div>' : '';
    var none = !o.games.length ? 'No games ' + esc(o.none) + '.'
      : o.today && waiting && !cards.length ? (mlb ? 'Pitcher trends show once the probable starters are posted.' : 'Goalie trends show once the starters are confirmed, usually about an hour before puck drop.')
      : 'No ' + who + ' trends or streaks ' + esc(o.none) + '.';
    var sub = 'Starting ' + who + 's on a run: a trend is ' + gtMin() + '+ starts at ' + Math.round(GT_RATE * 100) + '% or better and well above the league, a streak 3+ straight starts.' +
      (o.today && !mlb ? ' Only confirmed starters.' : '');
    return '<section class="trends-page-section" id="' + who + '-trends"><div class="tph"><div><h2>' + name + '</h2><p class="tp-sub">' + esc(sub) + '</p></div></div>' + pills +
      (cards.length ? '<div class="tr-cards gt-cards">' + cards.map(card).join('') + '</div>' : '<div class="no-games-note">' + none + '</div>') + '</section>';
  }

  // League Trends: the slate's cards in the section's segment and market.
  // Home / Away: the trends about that side (the rows that bet the home /
  // the away team); trends not about a side (totals, BTTS, NRFI) show under
  // All only.
  // All: every card on the slate, the strongest first (season units, then
  // the rate), TR_ALL_FIRST shown, then TR_ALL_STEP more per "Show more";
  // past TR_OPEN the Running Tab lock still applies
  var TR_ALL_FIRST = 1000, TR_ALL_STEP = 1000;   // all drawn: the shared pager (assets/access.js) shows 3, then More / Less (Chris, Dec 2)
  // League Trends' sort (Chris, Nov 30): Units (season units, then the rate) or % (the rate, then units)
  function trSort(cards) {
    var byPct = (TRF.lt || {}).sort !== 'units';   // % by default (Chris, Dec 1)
    return cards.slice().sort(function(a, b) {
      return byPct ? (b.rate || 0) - (a.rate || 0) || (b.units || 0) - (a.units || 0)
        : (b.units || 0) - (a.units || 0) || (b.rate || 0) - (a.rate || 0);
    });
  }
  function trAllCards(slate) {
    var college = D.sport === 'ncaab' || D.sport === 'ncaaf' || D.sport === 'ncaabase';
    return allCards(trSort(slate.cards.filter(function(c) { return !(college && c.mk === 'ml'); })));
  }
  function ltAll(o, st, slate, hint) {
    var html = '<section class="trends-page-section" id="league-trends"><div class="tph"><div><h2>' + ltTitle() + '</h2></div></div>' + trFilters('lt');
    var cards = trAllCards(slate);
    if (!o.games.length) return html + '<div class="no-games-note">No ' + esc(D.label) + ' games ' + esc(o.none) + '.</div></section>';
    if (!cards.length) return html + noTrendsCard(o, trSegs()[0].key, hint) + '</section>';
    return html.replace('id="league-trends"', 'id="league-trends" data-sort="' + (st.sort || 'pct') + '"') + ltPaged(cards, st) + '</section>';
  }
  // the cards so far (st.shown), then More; past TR_OPEN the Running Tab lock
  function ltPaged(cards, st) {
    // Guest / Free / Premium (Chris, Dec 1): assets/access.js locks past the state's limit
    var open = cards.length;
    var n = Math.min(st.shown, open), html = '<div class="tr-cards">' + cards.slice(0, n).map(function(c) { return trendCard(c); }).join('') + '</div>';
    if (n < open) html += '<button type="button" class="tr-more" data-tr-allmore="lt">More</button>';
    else if (cards.length > open) html += lockedTrends(cards.slice(open));
    return html;
  }
  // the cards the current view shows (mode, segment, market, side), before paging
  function ltView(slate, st) {
    if (st.mode === 'all') return trAllCards(slate);
    var k = st.seg, cards = slate.cards.filter(function(c) { return (k === 'all' || c.seg === k) && (st.mkt === 'all' || c.mk === st.mkt); });
    if (st.side !== 'all') cards = cards.filter(function(c) { return (c.games || []).some(function(x) { return x.side === st.side; }); });
    return cards;
  }
  function ltSection(o) {
    var st = trState('lt'), k = st.seg, slate = (TR.slates || {})[o.key] || { cards: [] };
    // why the view is empty (Chris, Dec 17: "seeing nothing" with Power conferences picked): trends hidden by the
    // conference dropdown, or by the Segment filters, get a line and a button instead of "No trends meet our bar"
    // nothing to bet, no card (Chris, Dec 17): a card needs at least one of its games on the page (lined in its segment)
    slate = Object.assign({}, slate, { cards: (slate.cards || []).filter(function(c) { return scopeOk(c, st) && hasBet(c); }) });
    var full = slate, hint = null;
    if (confOn() && confCur()) {   // the conference dropdown: only its games' rows (a card with none drops)
      var ids = {};
      o.games.forEach(function(g) { ids[String(g.id)] = 1; });
      slate = Object.assign({}, slate, { cards: slate.cards.map(function(c) {
        return Object.assign({}, c, { games: (c.games || []).filter(function(x) { return ids[String(x.id)]; }) });
      }).filter(function(c) { return c.games.length && confCardOk(c); }) });
    }
    if (!ltView(slate, st).length) {
      var g = tlGroups().filter(function(x) { return x.v === confCur(); })[0];
      var byConf = slate !== full ? ltView(full, st).length : 0;
      if (byConf) hint = { conf: g ? g.label : 'this conference', n: byConf };
      else if (st.mode !== 'all' && trAllCards(slate).length) hint = { filt: true, n: trAllCards(slate).length };
    }
    if (st.mode === 'all') return ltAll(o, st, slate, hint);
    var cards = slate.cards.filter(function(c) { return (k === 'all' || c.seg === k) && (st.mkt === 'all' || c.mk === st.mkt); });
    if (st.side !== 'all') cards = cards.map(function(c) {
      return Object.assign({}, c, { games: (c.games || []).filter(function(x) { return x.side === st.side; }) });
    }).filter(function(c) { return c.games.length; });
    cards = trSort(cards);
    if (st.mkt === 'all') cards = allCards(cards);
    var html = '<section class="trends-page-section" id="league-trends" data-sort="' + (st.sort || 'pct') + '"><div class="tph"><div><h2>' + ltTitle() + '</h2></div></div>' + trFilters('lt');
    if (!o.games.length) html += '<div class="no-games-note">No ' + esc(D.label) + ' games ' + esc(o.none) + '.</div>';
    else if (!cards.length) html += noTrendsCard(o, k, hint);
    else html += ltPaged(cards, st);   // 3, then More (Chris, Nov 30)
    return html + '</section>';
  }
  // One slate: a date, or (football) a week; each section has its own filters
  // One slate: the date bar (football: the week bar), "NBA Trends for Friday,
  // Nov 27" (football: "for Week 13"), Matchup Trends, then League Trends
  // (Chris, Nov 28)
  function trendsSlate(o) {
    var name = { ncaab: 'College Basketball', ncaaf: 'College Football' }[D.sport] || D.label;
    if (confOn()) o.games = o.games.filter(confGame);
    return (o.bar || '') + '<h2 class="tr-head">' + esc(name + ' Trends for ' + o.title) + '</h2>' +
      '<div id="mtBox">' + mtSection(o) + '</div>' +
      '<div id="ttBox">' + ttSection(o) + '</div>' +   // Team Trends (Chris, Nov 30)
      (gtOn() ? '<div id="gtBox">' + gtSection(o) + '</div>' : '') +   // Goalie / Pitcher Trends (Chris, Dec 10)
      '<div id="ltBox">' + ltSection(o) + '</div>';
  }
  var TR_OPEN = 6, TR_PHONE = 3, MT_GAMES = 1000;   // all drawn: the shared pager (assets/access.js) shows 3, then More / Less (Chris, Dec 2)
  // No card qualifies: early in the season it says when they start; last
  // season's strongest trends (trends.json lastSeason) open in place
  function noTrendsCard(o, k, hint) {
    var most = 0, seqs = teamSeqs(o.before, k), word = function(n) { return n + ' trend' + (n === 1 ? '' : 's'); };
    if (hint && hint.conf) return '<div class="st-card tr-none"><p>' + esc('No trends for ' + hint.conf + ' games ' + o.none + '. ' +
      word(hint.n) + ' in other conferences.') + '</p><button type="button" class="tr-link" data-conf-all>Show all conferences &rarr;</button></div>';
    if (hint && hint.filt) return '<div class="st-card tr-none"><p>' + esc('No trends for these filters ' + o.none + '. ' +
      word(hint.n) + ' in other segments and markets.') + '</p><button type="button" class="tr-link" data-tr-showall>Show all trends &rarr;</button></div>';
    Object.keys(seqs).forEach(function(t) { most = Math.max(most, seqs[t].ml.length); });
    var msg = most < 10 ? 'League trends start once teams have played 10 games.' : 'No trends meet our bar ' + o.none + '.' + (o.today ? ' Check back tomorrow.' : '');
    var prior = TR.lastSeason;
    return '<div class="st-card tr-none"><p>' + esc(msg) + '</p>' +
      (prior && prior.cards.length ? '<button type="button" class="tr-link" data-last-season>See last season&rsquo;s trends &rarr;</button>' : '') + '</div>' +
      '<div class="tr-cards" id="trLastSeason" hidden></div>';
  }
  function lastSeasonCard(c) {
    var u = c.units == null ? '' : ' · <span class="' + unitCls(c.units) + '">' + fmtUnits(c.units) + '</span>';
    return '<div class="tr-card"><div class="tr-top"><span class="lt-tag">' + esc(trTag(c)) + '</span><span class="lt-season">' + esc(TR.lastSeason.label) + ' season</span>' + trTip(c) + '</div>' +
      '<h3 class="tr-title">' + esc(c.title) + '</h3><div class="tr-rec">' + pct0(c.rate) + ' (' + c.w + '-' + c.l + ')' + u + '</div></div>';
  }
  function lockedTrends(rest) {
    var n = rest.length;
    return '<div class="ht-locked"><div class="ht-blur"' + (document.documentElement.classList.contains('rt-subbed') ? '' : ' aria-hidden="true"') + '><div class="tr-cards">' +
      rest.map(function(c) { return trendCard(c, false); }).join('') + '</div></div>' +
      '<div class="ht-overlay"><div class="ht-lock-card"><div class="ht-lock-title">' + n + ' more trend' + (n === 1 ? '' : 's') + '</div>' +
      '<p>Free with the Running Tab, our newsletter. Sign up once and they unlock on this device.</p>' +
      '<a class="btn-primary" href="#signup-tab">Get the Tab</a></div></div></div>';
  }
  function wireSlate(draw, o) {
    // the conference dropdown (under Matchup Trends' pills, as on Streaks): the whole slate redraws
    app.onchange = function(e) { if (e.target.matches('[data-conf]')) { confSet(e.target.value); draw(); } };
    // a section's filter redraws that section only
    function filters(box, sec, redraw) {
      box.querySelectorAll('[data-trf]').forEach(function(b) {
        b.onclick = function() {
          var st = trState(sec), f = b.getAttribute('data-trf');
          st[f] = b.getAttribute('data-v');
          st.shown = TR_ALL_FIRST;
          if (f !== 'mode') st.picked = true;
          redraw();
        };
      });
    }
    function ltWire() {
      var box = document.getElementById('ltBox');
      if (!box) return;
      filters(box, 'lt', function() { box.innerHTML = ltSection(o); ltWire(); });
      var am = box.querySelector('[data-tr-allmore]');
      if (am) am.onclick = function() { trState('lt').shown += TR_ALL_STEP; box.innerHTML = ltSection(o); ltWire(); };
      var all = box.querySelector('.tr-show-all');
      if (all) all.onclick = function() {
        var sec = document.getElementById('league-trends'), rest = sec.querySelector('.tr-rest');
        sec.classList.add('tr-open');
        if (rest) rest.hidden = false;
        all.remove();
      };
      var ca = box.querySelector('[data-conf-all]');
      if (ca) ca.onclick = function() { confSet(''); draw(); };
      var sa = box.querySelector('[data-tr-showall]');
      if (sa) sa.onclick = function() { var st = trState('lt'); st.mode = 'all'; st.shown = TR_ALL_FIRST; box.innerHTML = ltSection(o); ltWire(); };
      var ls = box.querySelector('[data-last-season]');
      if (ls) ls.onclick = function() {
        var st = trState('lt'), lb = document.getElementById('trLastSeason');
        lb.innerHTML = TR.lastSeason.cards.filter(function(c) { return c.seg === st.seg && (st.mkt === 'all' || c.mk === st.mkt); }).map(lastSeasonCard).join('') ||
          '<div class="no-games-note">No ' + esc(TR.lastSeason.label) + ' trends for this market.</div>';
        lb.hidden = false;
        ls.remove();
      };
      box.querySelectorAll('.tr-all').forEach(function(b) {
        b.onclick = function() { b.parentNode.querySelectorAll('.tr-row[data-extra]').forEach(function(r) { r.hidden = false; }); b.remove(); };
      });
    }
    function mtWire() {
      var box = document.getElementById('mtBox');
      if (!box) return;
      filters(box, 'mt', function() { box.innerHTML = mtSection(o); mtWire(); });
      box.querySelectorAll('[data-mtl]').forEach(function(b) {
        b.onclick = function() { trState('mt').lbl = b.getAttribute('data-mtl'); box.innerHTML = mtSection(o); mtWire(); };
      });
      // "Show more games": per group, MT_GAMES at a time
      box.querySelectorAll('[data-mt-more]').forEach(function(mm) {
        mm.onclick = function() {
          var rest = mm.parentNode.querySelectorAll('.mt-game[hidden]');
          [].slice.call(rest, 0, MT_GAMES).forEach(function(x) { x.hidden = false; });
          if (rest.length <= MT_GAMES) mm.remove();
        };
      });
    }
    // Team Trends: the shared pills filter in place (assets/team_trends.js)
    function ttWire() {
      var box = document.querySelector('#ttBox .tt-box');
      if (box && window.RTYBTeamTrends) window.RTYBTeamTrends.apply(box);
    }
    function gtWire() {
      var box = document.getElementById('gtBox');
      if (!box) return;
      box.querySelectorAll('[data-gt-seg]').forEach(function(btn) {
        btn.onclick = function() { TRF.gt = { seg: btn.getAttribute('data-gt-seg') }; box.innerHTML = gtSection(o); gtWire(); };
      });
    }
    ltWire();
    ttWire();
    mtWire();
    gtWire();
  }
  function dayCounts() { var o = {}; allDates().forEach(function(d) { o[d] = D.games[d].length; }); return o; }
  function longDay(d) { return new Date(d + 'T12:00:00Z').toLocaleDateString('en-US', { weekday: 'long', month: 'short', day: 'numeric', timeZone: 'UTC' }); }

  function renderTrends() {
    // Premium lockdown (Dec 11): the public file has each slate's free cards, the rest stand-ins
    // ({pv}); a Premium member's comes whole from the Worker (the public one if that fails)
    var RA = window.RTYBAccess, pub = function() { return fetch(dataUrl(SPORT_SLUG + '/trends.json')).then(function(r) { return r.json(); }); };
    (RA && RA.premiumFile && RA.getState && RA.getState() === 'premium'
      ? RA.premiumFile(SPORT_SLUG + '/trends.json').then(function(d) { return d || pub(); }) : pub()).then(function(tr) {
      TR = tr;
      if (D.schedule === 'week') renderTrendsByWeek(); else renderTrendsByDay();
      // the hub's "See the full matchup" link: #mt-<game id>
      var hit = /^#mt-/.test(location.hash) && document.getElementById(location.hash.slice(1));
      if (hit) { hit.hidden = false; if (/^#mt-/.test(location.hash)) hit.classList.add('mt-hit'); hit.scrollIntoView({ block: 'start' }); }
    }).catch(function(e) {
      app.innerHTML = emptyNote('Couldn&rsquo;t load the trends. Try reloading.');
      if (window.console) console.error(e);
    });
  }
  function renderTrendsByDay() {
    var dates = allDates();
    if (!dates.length) { app.innerHTML = emptyNote('No ' + esc(D.label) + ' games loaded yet - trends appear once games are played.'); return; }
    // today, or the next day with games
    var cur = urlDate() || dates.filter(function(d) { return d >= todayET() && (D.games[d] || []).length; })[0] || defaultDate(dates);
    function go(d) { cur = d; setUrlDate(d); draw(); }
    function draw() {
      var t = todayET(), today = cur === t;
      var o = {
        key: cur, games: D.games[cur] || [], before: cur, today: today, past: cur < t, title: longDay(cur),
        recLabel: today ? 'Today’s' : shortDay(cur), none: today ? 'today' : 'on ' + shortDay(cur),
        bar: dateBar(cur, dates, true)
      };
      app.innerHTML = trendsSlate(o);
      wireDateBar(dates, cur, go);
      var cal = document.getElementById('dateCal');
      if (cal) cal.onclick = function() { openCalendar({ days: dayCounts(), cur: cur, onPick: go }); };
      wireSlate(draw, o);
    }
    draw();
  }
  // Football: one slate per week, like its Matchups page
  function renderTrendsByWeek() {
    var weeks = D.weeks || [];
    if (!weeks.length) { app.innerHTML = emptyNote('No ' + esc(D.label) + ' games loaded yet - trends appear once games are played.'); return; }
    var keys = weeks.map(function(w) { return w.key; });
    var want = new URLSearchParams(location.search).get('week');
    var thisWeek = currentWeek(weeks);
    var cur = keys.indexOf(want) !== -1 ? want : thisWeek;
    function go(k) {
      cur = k;
      var u = new URL(location.href); u.searchParams.set('week', k); u.searchParams.delete('date');
      history.replaceState(null, '', u);
      draw();
    }
    function draw() {
      var i = keys.indexOf(cur), w = weeks[i], now = cur === thisWeek;
      var o = {
        key: cur, games: weekGames(cur), before: w.start, today: now, past: i < keys.indexOf(thisWeek), title: w.label,
        recLabel: now ? 'This Week’s' : w.label, none: now ? 'this week' : 'in ' + w.label,
        bar: weekBar(weeks, cur, thisWeek)
      };
      app.innerHTML = trendsSlate(o);
      var p = document.getElementById('weekPrev'), n = document.getElementById('weekNext'), nb = document.getElementById('weekNowBtn');
      if (p) p.onclick = function() { if (i > 0) go(keys[i - 1]); };
      if (n) n.onclick = function() { if (i < keys.length - 1) go(keys[i + 1]); };
      if (nb) nb.onclick = function() { go(thisWeek); };
      var cal = document.getElementById('dateCal');
      if (cal) cal.onclick = function() { openCalendar({ days: dayCounts(), cur: cur, weeks: weeks, onPick: go }); };
      wireSlate(draw, o);
    }
    draw();
  }

  // ------------------------------------------------ Situational Results
  // The shared split table (assets/situational.js) with this sport's
  // registry (assets/splits/{sport}.js). "Since last season" loads
  // {slug}/history.json only when picked. Premium: the same lock as NHL's
  // premium sections (everyone is Premium for now; ?free=1 previews it).
  var IS_PREMIUM = !/[?&]free=1\b/.test(window.location.search);
  var LOCK_HTML = '<div class="adv-lock"><div class="adv-lock-card">' +
    '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="4" y="11" width="16" height="10" rx="2"></rect><path d="M8 11V7a4 4 0 0 1 8 0v4"></path></svg>' +
    '<div class="adv-lock-title">Unlock Situational Results</div><div class="adv-lock-desc">Home / road, favorite / underdog, rest, schedule and previous-game splits for every market.</div>' +
    '<a class="adv-lock-btn" href="' + ROOT + '#premium">Go Premium</a></div></div>';
  var SIT = null;
  function splitReg() { return (window.RTYB_SPLITS || {})[D.sport] || null; }
  // Stats page: this season only (no season picker); rows that are real
  // edges and fit a game today link to the Trends page; a segment change in
  // any of its bars redraws the whole page (SIT_ON_SEG, set by renderStats).
  var SIT_ON_SEG = null, SIT_SEGS = null;
  function sitEngine() {
    if (SIT || !splitReg() || !window.RTYBSit) return SIT;
    var seasons = [{ key: 'current', label: D.seasonLabel, games: D.games }];
    // Stats Splits: every segment, Game and (spread sports) the 2nd Half too (Chris, Nov 29)
    var sitSegs = SECTION === 'splits' ? D.segments.concat((D.fullRun || []).filter(function(x) { return x.key === 'game' || (x.key === '2h' && !periodFamily()); })
      .map(function(x) { return { key: x.key, label: x.key === 'game' ? 'Game' : x.label, tag: x.tag }; })) : D.segments;
    SIT_SEGS = sitSegs;
    SIT = window.RTYBSit.create({ sport: D.sport, segments: sitSegs, teams: D.teams, seasons: seasons, conf: D.conf, rivals: D.rivals,
      totalCuts: D.totalCuts, tz: D.tz || null, url: SECTION === 'splits', today: todayET(), comboLocked: function() { return premiumLocked('splitCombine'); },
      onSeg: function(k, anchor) { if (SIT_ON_SEG) SIT_ON_SEG(k, anchor); else return false; },
      ties: periodFamily(), tonightLocked: function() { return premiumLocked('tonightOnly'); },
      locked: function() { return !IS_PREMIUM; }, lockHtml: function() { return LOCK_HTML; } });
    return SIT;
  }
  // the league tables (Stats Splits, the Number): not for a team-pages-only registry (MLB)
  function leagueSit() { var e = sitEngine(); return e && !e.reg.teamOnly ? e : null; }
  // view = {mode: 'league'} or {mode: 'team', slug}
  function renderSit(boxId, view) {
    var e = sitEngine();
    if (e) e.render(document.getElementById(boxId), view);
  }
  // the split definitions, as a glossary in the page's How to read box
  // the Live definitions (assets/definitions.json, from the admin's Definitions tab)
  var DEFS_P = null;
  function defs() { return DEFS_P || (DEFS_P = fetch(dataUrl('assets/definitions.json')).then(function(r) { return r.ok ? r.json() : null; }).catch(function() { return null; })); }
  function sitGlossary(k) {
    defs().then(function(d) { sitGlossaryNow(k, d); });
  }
  function sitGlossaryNow(k, d) {
    var e = sitEngine(), box = document.querySelector('.how-to-read');
    if (!e || !box || !e.boardGlossary) return;
    var old = box.querySelector('.htr-gloss');
    if (old) old.remove();
    var seo = box.querySelector('.htr-seo');
    var div = document.createElement('div');
    // every definition from the sport's own rows (assets/splits/sections.js),
    // never the shared Live text (it keyed one row id across sports: NHL's
    // wording showed on the NBA page)
    div.innerHTML = e.boardGlossary(k);
    box.insertBefore(div.firstChild, seo || null);
  }
  // ------------------------------------------------------- calendar modal
  // A month calendar in a modal (a full-width sheet from the bottom on
  // phones), shared by the Odds and Trends pages. Days with games get a dot.
  // opts: {days: {date: n games}, cur: date, weeks: [{key, label, start, end}]
  // or null (weekly sports pick a week: a day picks the week it falls in, or
  // the next one), onPick(date or week key)}.
  function weekFor(weeks, d) {
    for (var i = 0; i < weeks.length; i++) if (d <= weeks[i].end) return weeks[i];
    return null;
  }
  // "Books 8/16": the visitor's books of the ones the admin shows
  function booksBtn(picker, sources) {
    if (!picker.length) return '';
    var n = picker.filter(function(b) { return mbPicked(b.id, picker, sources); }).length;
    // a gear (Settings): My books lives in it
    return '<button type="button" class="mb-btn mb-gear" id="mbBtn" aria-haspopup="dialog" aria-label="Settings: my books" title="Settings">' +
      '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="3"></circle><path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 1 1-2.83 2.83l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 1 1-4 0v-.09a1.65 1.65 0 0 0-1.08-1.51 1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 1 1-2.83-2.83l.06-.06a1.65 1.65 0 0 0 .33-1.82 1.65 1.65 0 0 0-1.51-1H3a2 2 0 1 1 0-4h.09a1.65 1.65 0 0 0 1.51-1.08 1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 1 1 2.83-2.83l.06.06a1.65 1.65 0 0 0 1.82.33H9a1.65 1.65 0 0 0 1-1.51V3a2 2 0 1 1 4 0v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 1 1 2.83 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82V9a1.65 1.65 0 0 0 1.51 1H21a2 2 0 1 1 0 4h-.09a1.65 1.65 0 0 0-1.51 1z"></path></svg>' + '</button>';
  }
  // the Books picker (Chris, Dec 13: the setup's books step, not a grid of outlined tiles): a modal (a bottom
  // sheet on phones), "Pick and order your books", the picked books in order with arrows and x (Your order),
  // then a block per Books tab group with a checkbox per book, its place number and All / None; every change
  // saves and redraws the table (onChange). Members save to the account (RTYBPrefs), guests in this browser.
  function openBooks(picker, sources, onChange) {
    var wrap = document.createElement('div');
    wrap.className = 'cal-modal';
    wrap.setAttribute('role', 'dialog');
    wrap.setAttribute('aria-modal', 'true');
    wrap.setAttribute('aria-label', 'My books');
    var ids = picker.map(function(b) { return b.id; });
    // the picked books, in the visitor's order
    function current() {
      if (PB) return PB.filter(function(b) { return ids.indexOf(b) !== -1; });
      var on = ids.filter(function(b) { return mbPicked(b, picker, sources); });
      return MB ? on.sort(function(a, c) { return MB.on.indexOf(a) - MB.on.indexOf(c); }) : on;
    }
    var list = current();
    // (a change redraws the table, button too: focus goes back to the new one)
    function close() { document.removeEventListener('keydown', onKey); wrap.remove(); var o = document.getElementById('mbBtn'); if (o) o.focus(); }
    function onKey(e) { if (e.key === 'Escape') close(); }
    function bookName(id) { var b = picker.filter(function(x) { return x.id === id; })[0]; return b ? b.name : id; }
    function orderList() {
      if (!list.length) return '';
      return '<p class="pf-order-h">Your order</p><ol class="pf-order">' + list.map(function(k, i) {
        var nm = bookName(k);
        return '<li><span class="pf-n">' + (i + 1) + '</span><span class="pf-nm">' + esc(nm) + '</span>' +
          '<button type="button" class="pf-mv" data-mv="' + i + '|-1" aria-label="Move ' + esc(nm) + ' up"' + (i ? '' : ' disabled') + '>&#9650;</button>' +
          '<button type="button" class="pf-mv" data-mv="' + i + '|1" aria-label="Move ' + esc(nm) + ' down"' + (i < list.length - 1 ? '' : ' disabled') + '>&#9660;</button>' +
          '<button type="button" class="pf-mv" data-rm="' + i + '" aria-label="Remove ' + esc(nm) + '">&times;</button></li>';
      }).join('') + '</ol>';
    }
    function draw() {
      wrap.innerHTML = '<div class="cal-back" data-close></div><div class="cal-sheet mb-sheet">' +
        '<div class="cal-head"><b>Settings &middot; My books</b><button type="button" class="cal-x" data-close aria-label="Close">&times;</button></div>' +
        '<h3 class="pf-h">Pick and order your books</h3>' +
        '<p class="pf-how"><b>Tap the sportsbooks you have accounts at.</b> They show first on Odds in this order' +
        (PB ? ', the rest after them, and the best price is the best at your books.' : '.') +
        ' The first one you tap is first; use the arrows to change it.</p>' +
        orderList() +
        MB_GROUPS.map(function(gr) {
          var bs = picker.filter(function(b) { return b.g === gr[0]; });
          if (!bs.length) return '';
          return '<div class="mb-group" role="group" aria-label="' + esc(gr[1]) + '"><div class="mb-gh"><span class="t-label">' + esc(gr[1]) + '</span>' +
            '<span class="mb-all"><button type="button" class="adv-link" data-all="' + gr[0] + '">All</button> / <button type="button" class="adv-link" data-none="' + gr[0] + '">None</button></span></div>' +
            '<div class="mb-list">' + bs.map(function(b) {
              var n = list.indexOf(b.id);
              return '<label class="mb-book" title="' + esc(b.name) + '"><input type="checkbox" data-b="' + esc(b.id) + '"' + (n !== -1 ? ' checked' : '') +
                ' aria-label="' + esc(b.name) + '">' + (b.logo ? '<img class="mb-logo" src="' + ROOT + esc(b.logo) + '" alt="" loading="lazy">' : '') +
                '<span class="mb-bname">' + esc(b.name) + '</span>' + (n !== -1 ? '<span class="pf-n">' + (n + 1) + '</span>' : '') + '</label>';
            }).join('') + '</div></div>';
        }).join('') +
        (PB ? '<p class="mb-note">Saved to your account: your books show first on every device.</p>' : '<p class="mb-note">Save your books on every device: <a href="' + ROOT + 'register/">free account</a></p>') + '</div>';
    }
    // saves `list` (the order too); the other sports' books the visitor already set stay
    function save() {
      var known = ids.slice(), on = list.slice();
      (MB ? MB.known : []).forEach(function(b) {
        if (known.indexOf(b) !== -1) return;
        known.push(b);
        if (MB.on.indexOf(b) !== -1) on.push(b);
      });
      mbSave(on, known);
      if (PB && window.RTYBPrefs) {   // a member: the gear edits their books on the account (Chris, Dec 12)
        PB = list.slice();
        var pf = window.RTYBPrefs.get(); if (pf) { pf.books = PB; window.RTYBPrefs.save(pf); }
      }
      onChange();
    }
    function redraw(sel) {
      var sc = (wrap.querySelector('.mb-sheet') || {}).scrollTop || 0;
      draw();
      var sh = wrap.querySelector('.mb-sheet'); if (sh) sh.scrollTop = sc;
      var f = sel && wrap.querySelector(sel); if (f) f.focus();
    }
    wrap.addEventListener('click', function(e) {
      if (e.target.closest('[data-close]')) { close(); return; }
      var mv = e.target.closest('[data-mv]');
      if (mv) {
        var m = mv.getAttribute('data-mv').split('|'), i = +m[0], j = i + (+m[1]);
        if (j >= 0 && j < list.length) { var x = list[i]; list[i] = list[j]; list[j] = x; }
        save(); redraw('[data-mv="' + j + '|' + m[1] + '"]:not(:disabled)'); return;
      }
      var rm = e.target.closest('[data-rm]');
      if (rm) { list.splice(+rm.getAttribute('data-rm'), 1); save(); redraw(); return; }
      var a = e.target.closest('[data-all], [data-none]');
      if (!a) return;
      var all = a.hasAttribute('data-all'), gr = a.getAttribute(all ? 'data-all' : 'data-none');
      picker.forEach(function(b) {
        if (b.g !== gr) return;
        var k = list.indexOf(b.id);
        if (all && k === -1) list.push(b.id);
        if (!all && k !== -1) list.splice(k, 1);
      });
      save();
      redraw('[data-' + (all ? 'all' : 'none') + '="' + gr + '"]');
    });
    wrap.addEventListener('change', function(e) {
      var c = e.target.closest('[data-b]');
      if (!c) return;
      var id = c.getAttribute('data-b'), k = list.indexOf(id);
      if (c.checked && k === -1) list.push(id);
      if (!c.checked && k !== -1) list.splice(k, 1);
      save();
      redraw('[data-b="' + id + '"]');
    });
    document.addEventListener('keydown', onKey);
    draw();
    document.body.appendChild(wrap);
    var first = wrap.querySelector('[data-b]');
    if (first) first.focus();
  }
  function openCalendar(opts) {
    var weeks = opts.weeks || null, days = opts.days || {};
    var curWeek = weeks ? weeks.filter(function(w) { return w.key === opts.cur; })[0] : null;
    var focus = (curWeek ? curWeek.start : opts.cur || todayET()).slice(0, 7);
    var keys = Object.keys(days).sort();
    var first = (keys[0] || focus).slice(0, 7), last = (keys[keys.length - 1] || focus).slice(0, 7);
    var wrap = document.createElement('div');
    wrap.className = 'cal-modal';
    wrap.setAttribute('role', 'dialog');
    wrap.setAttribute('aria-modal', 'true');
    wrap.setAttribute('aria-label', weeks ? 'Pick a week' : 'Pick a date');
    var opener = document.activeElement;
    function close() { document.removeEventListener('keydown', onKey); wrap.remove(); if (opener && opener.focus) opener.focus(); }
    function onKey(e) { if (e.key === 'Escape') close(); }
    function monthAdd(ym, n) { var y = +ym.slice(0, 4), m = +ym.slice(5, 7) - 1 + n; y += Math.floor(m / 12); m = ((m % 12) + 12) % 12; return y + '-' + (m < 9 ? '0' : '') + (m + 1); }
    function draw() {
      var y = +focus.slice(0, 4), mo = +focus.slice(5, 7);
      var lead = new Date(Date.UTC(y, mo - 1, 1)).getUTCDay(), n = new Date(Date.UTC(y, mo, 0)).getUTCDate();
      var title = new Date(Date.UTC(y, mo - 1, 15)).toLocaleDateString('en-US', { month: 'long', year: 'numeric', timeZone: 'UTC' });
      var cells = '';
      for (var i = 0; i < lead; i++) cells += '<span class="cal-pad"></span>';
      for (var dd = 1; dd <= n; dd++) {
        var d = focus + '-' + (dd < 10 ? '0' : '') + dd, w = weeks ? weekFor(weeks, d) : null;
        var on = weeks ? (curWeek && w && w.key === curWeek.key && d >= w.start && d <= w.end) : d === opts.cur;
        var cls = 'cal-day' + (days[d] ? ' has' : '') + (on ? ' on' : '') + (d === todayET() ? ' today' : '');
        cells += '<button type="button" class="' + cls + '" data-d="' + d + '"' + (w ? ' data-w="' + esc(w.key) + '"' : '') +
          (weeks && !w ? ' disabled' : '') + ' aria-label="' + esc(dateLabel(d)) + (days[d] ? ', ' + days[d] + ' game' + (days[d] === 1 ? '' : 's') : '') + '">' + dd + '</button>';
      }
      wrap.innerHTML = '<div class="cal-back" data-close></div><div class="cal-sheet">' +
        '<div class="cal-head"><button type="button" class="date-nav" data-mon="-1" aria-label="Previous month"' + (focus <= first ? ' disabled' : '') + '>&lsaquo;</button>' +
        '<b>' + esc(title) + '</b><button type="button" class="date-nav" data-mon="1" aria-label="Next month"' + (focus >= last ? ' disabled' : '') + '>&rsaquo;</button>' +
        '<button type="button" class="cal-x" data-close aria-label="Close">&times;</button></div>' +
        '<div class="cal-grid">' + ['S', 'M', 'T', 'W', 'T', 'F', 'S'].map(function(x) { return '<span class="cal-dow">' + x + '</span>'; }).join('') + cells + '</div>' +
        '<p class="cal-key"><i></i>' + (weeks ? 'Game days. Pick any day to jump to its week.' : 'Days with games') + '</p></div>';
      var on = wrap.querySelector('.cal-day.on') || wrap.querySelector('.cal-day.has') || wrap.querySelector('.cal-day');
      if (on) on.focus();
    }
    wrap.addEventListener('click', function(e) {
      if (e.target.closest('[data-close]')) { close(); return; }
      var m = e.target.closest('[data-mon]');
      if (m && !m.disabled) { focus = monthAdd(focus, +m.getAttribute('data-mon')); draw(); return; }
      var b = e.target.closest('.cal-day');
      if (b && !b.disabled) { close(); opts.onPick(weeks ? b.getAttribute('data-w') : b.getAttribute('data-d')); }
    });
    document.addEventListener('keydown', onKey);
    document.body.appendChild(wrap);
    draw();
  }
  var CAL_BTN = '<button type="button" class="date-cal" id="dateCal" aria-label="Open calendar">' +
    '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><rect x="3" y="5" width="18" height="16" rx="2"/><path d="M3 10h18M8 3v4M16 3v4"/></svg></button>';
  // The week bar (NFL / NCAAF): ‹ Week 11 › with the dates under it
  function weekBar(weeks, cur, thisWeek) {
    var i = weeks.map(function(w) { return w.key; }).indexOf(cur), w = weeks[i];
    return '<div class="date-bar">' +
      '<button class="date-nav" id="weekPrev" aria-label="Previous week"' + (i <= 0 ? ' disabled' : '') + '>&lsaquo;</button>' +
      '<div class="date-label-wrap"><span class="date-label">' + esc(w.label) + ' <span class="week-range">' + esc(weekRange(w)) + '</span></span>' +
      (cur !== thisWeek ? '<button class="date-today-btn" id="weekNowBtn" type="button">This week</button>' : '') + CAL_BTN + '</div>' +
      '<button class="date-nav" id="weekNext" aria-label="Next week"' + (i >= weeks.length - 1 ? ' disabled' : '') + '>&rsaquo;</button></div>';
  }

  // ------------------------------------------------------------ Odds page
  // Every source's price for every game on the selected date (or week), from
  // {slug}/odds.json (the index) and {slug}/odds/{date}.json (one file per
  // date; sport_build.write_odds_page). One table: Team and Open pinned on
  // the left, then a column per source (major sportsbooks, other sportsbooks,
  // then exchanges and prediction markets). Games that haven't started link
  // each price to its source (Gambly links with the partner code); started
  // and finished games show each source's closing line; Open is always the
  // opening line (a game with only The Odds API's closing lines: Close, the
  // closing line it's graded with). The best price per side gets a green outline (the key at
  // the bottom says so). The controls and the header row stay pinned.
  // ?mkt= opens a market (The Big Numbers' rows link to theirs, #og-away-home: the game)
  var MKT_CUR = new URLSearchParams(location.search).get('mkt');
  // the Team Total pill's Over | Under switch (Chris, Dec 5: one row per team, not four)
  var TT_OU = new URLSearchParams(location.search).get('ou') === 'under' ? 'under' : 'over';
  // Odds cells clicking through to the book (Gambly links): off for now (Chris, Nov 26)
  var ODDS_LINKS = false;
  var OG_HASH = /^#og-/.test(location.hash) ? location.hash.slice(1) : null;
  // the market pills: totals read "O/U" (NHL "O/U 1.5", MLB "F5 O/U")
  function pillLabel(x) { return mktName(x[0], x[1]); }
  // "· FINAL" or "· LIVE · 3RD 11:14" after a game's start time (Odds and Matchups)
  function oddsStatus(g) {
    if (g.state === 'final') return ' &middot; FINAL';
    // a game whose status never came back (off-season, postponed) isn't live
    var stale = g.start && Date.now() - Date.parse(g.start) > 8 * 3600e3;
    if ((g.state === 'live' || g.state === 'in') && !stale && SHOW_LIVE) return ' &middot; ' + liveHtml(g);
    return '';
  }
  // one side's result on a finished game (the Odds page's past dates): W / L
  // / P, from the game's res (away side: su, ats; tot O/U; btts and rfi Y/N)
  function oddsSideRes(g, k, m, s) {
    var r = (g.res || {})[k];   // graded once the segment ends, live or final
    if (!r || !r.sc) return null;
    if (r.na) return 'P';
    function yn(x, yes, flip) { var v = !x || x === 'NA' || x === 'P' ? 'P' : x === yes ? 'W' : 'L'; return flip ? flipRes(v) : v; }
    if (m === 'ml' || m === 'ats') {
      var x = r[m === 'ml' ? 'su' : 'ats'];
      if (!x || x === 'NA') return 'P';
      x = s === 'home' ? flipRes(x) : x;
      return x === 'W' || x === 'L' ? x : 'P';
    }
    if (m === 'ml3') return !r.su || r.su === 'NA' ? 'P' : r.su === { away: 'W', home: 'L', draw: 'T' }[s] ? 'W' : 'L';
    if (m === 'total') return yn(r.tot, 'O', s === 'under');
    if (m === 'btts') return yn(r.btts, 'Y', s === 'no');
    if (m === 'rfi') return yn(r.rfi, 'Y', s === 'nrfi');
    return null;
  }
  // One cell style for Odds and Matchups: the line on top (large, bold), the
  // price under it (small, muted); a moneyline cell shows the price in the
  // line style.
  // one cell (template.html .cell): the line on top, the price under it
  function oddsCell(line, price) {
    if (line == null) return price == null ? '' : '<span class="cell"><span class="ob-ln">' + esc(signed(price)) + '</span></span>';
    return '<span class="cell"><span class="ob-ln">' + esc(line) + '</span>' + (price != null ? '<span class="ob-pr">' + esc(signed(price)) + '</span>' : '') + '</span>';
  }
  // the name behind a logo or cell (data-tip): hover shows the title; a long
  // press (logos) or a tap (cells without a link) shows it on phones
  function wireTips(root) {
    if (root.__tips) return;
    root.__tips = true;
    var tip = null, timer = null;
    function hide() { if (tip) { tip.remove(); tip = null; } }
    function show(el) {
      hide();
      tip = document.createElement('div');
      tip.className = 'rt-tip';
      tip.textContent = el.getAttribute('data-tip');
      document.body.appendChild(tip);
      var r = el.getBoundingClientRect();
      tip.style.left = Math.max(8, Math.min(window.innerWidth - tip.offsetWidth - 8, r.left + r.width / 2 - tip.offsetWidth / 2)) + 'px';
      tip.style.top = (window.scrollY + r.top - tip.offsetHeight - 6) + 'px';
      setTimeout(hide, 1800);
    }
    root.addEventListener('touchstart', function(e) {
      var el = e.target.closest('[data-tip]');
      clearTimeout(timer);
      if (el) timer = setTimeout(function() { show(el); }, 450);
    }, { passive: true });
    root.addEventListener('touchend', function() { clearTimeout(timer); }, { passive: true });
    root.addEventListener('touchmove', function() { clearTimeout(timer); }, { passive: true });
    root.addEventListener('click', function(e) {
      var el = e.target.closest('[data-tip]');
      if (el && el.hasAttribute('data-tap') && !e.target.closest('a')) show(el);
    });
    root.addEventListener('contextmenu', function(e) { if (e.target.closest('img[data-tip]')) e.preventDefault(); });
    window.addEventListener('scroll', hide, { passive: true });
  }
  var MKT_WORD = { ml: 'moneyline', ml3: '3-way moneyline', ats: 'spread', total: 'total', btts: 'BTTS', rfi: 'NRFI / YRFI', tt: 'team totals' };
  var YN_SIDES = { total: ['over', 'under'], btts: ['yes', 'no'], rfi: ['yrfi', 'nrfi'] };
  // one: {box, day, away, home, onBooks} draws one game's table into box (the
  // head to head page): no date bar, the segment and market tabs and the
  // Books picker (onBooks: after a change)
  // past: a slate before today (a week before this week); Odds, like Matchups, gates Game and
  // 2nd Half for a guest on past slates only (Chris, Dec 3; config "actions" games-segment)
  // fb: some games on the slate show full-game odds in the segment's place (the
  // fallback): the Game pill gets the gold outline, like their GAME chips (Chris, Dec 7)
  function oddsSegBar(k, h2, past, fb) {
    var segs = D.segments.concat(gameOnly() ? [] : [{ key: 'game', label: 'Game' }]).concat(h2 ? [{ key: '2h', label: '2nd Half' }] : []);
    return '<div class="seg-toggle" id="pageSeg"' + (past ? ' data-past' : '') + '>' + segs.map(function(s) {
      return '<button class="seg-btn' + (fb && s.key === 'game' ? ' seg-fb' : '') + '" data-seg="' + s.key + '" aria-pressed="' + (s.key === k) + '"' +
        (fb && s.key === 'game' ? ' title="Some games show full-game odds: no ' + esc(segName(seg(k) || { label: '' })) + ' lines yet"' : '') + '>' + esc(segName(s)) + '</button>';
    }).join('') + '</div>';
  }

  function renderOdds(one) {
    var box = one ? one.box : app;
    fetch(dataUrl(SPORT_SLUG + '/odds.json')).then(function(r) { return r.ok ? r.json() : null; }).then(function(O) {
      // NHL's data.json has its own shape: its odds.json carries what this page needs
      if (O && O.segments && !(D && D.segments)) D = { sport: O.sport, label: O.label, sportType: O.sportType, segments: O.segments, teams: O.teams || {}, otherTeams: {} };
      if (!D) return;
      var dates = O ? Object.keys(O.days || {}).sort() : [];
      if (!dates.length) { box.innerHTML = emptyNote('No ' + esc(D.label) + ' games on the schedule yet.'); return; }
      var weeks = !one && O.calendar === 'weekly' && (O.weeks || []).length ? O.weeks : null;
      var sources = O.sources || {}, order = O.order || [], picker = O.picker || [];
      var cache = {};
      function load(ds) {
        return Promise.all(ds.map(function(d) {
          if (cache[d]) return cache[d];
          cache[d] = fetch(dataUrl(SPORT_SLUG + '/odds/' + d + '.json')).then(function(r) { return r.ok ? r.json() : { games: [] }; });
          return cache[d];
        }));
      }
      // the selected date, or week
      var cur, thisWeek = null;
      if (weeks) {
        var t = todayET(), keys = weeks.map(function(w) { return w.key; });
        thisWeek = (weekFor(weeks, t) || weeks[weeks.length - 1]).key;
        var wantW = new URLSearchParams(location.search).get('week');
        cur = keys.indexOf(wantW) !== -1 ? wantW : thisWeek;
      } else {
        var want = one ? one.day : urlDate();
        cur = want || defaultDate(dates.filter(function(d) { return O.days[d]; }).length ? dates.filter(function(d) { return O.days[d]; }) : dates);
      }
      // a week's place in the list (the 2nd Half pill shows on past weeks)
      function wkIdx(x) { return weeks ? weeks.map(function(w) { return w.key; }).indexOf(x) : -1; }
      function slate() {
        if (!weeks) return O.days[cur] ? [cur] : [];
        var w = weeks.filter(function(x) { return x.key === cur; })[0];
        return dates.filter(function(d) { return d >= w.start && d <= w.end; });
      }
      function go(x) {
        cur = x;
        if (weeks) { var u = new URL(location.href); u.searchParams.set('week', x); u.searchParams.delete('date'); history.replaceState(null, '', u); }
        else setUrlDate(x);
        show();
      }
      // the Game pill: the full game's markets (NHL ML / puck line / total, MLB ML / run line / total)
      var GAME_MKTS = D.sport === 'ncaabase' ? [['game', 'ml', 'Moneyline', 'side'], ['game', 'total', 'Total', 'yn'], ['game', 'ats', spreadWord(), 'side']]
        : periodFamily() ? [['game', 'ml', 'Moneyline', 'side'], ['game', 'ats', spreadWord(), 'side'], ['game', 'total', 'Total', 'yn']]
        : [['game', 'ats', 'Spread', 'side'], ['game', 'total', 'Total', 'yn'], ['game', 'ml', 'Moneyline', 'side']];
      // the 2nd Half pill (spread sports, past days): Spread · Total · Moneyline at halftime
      var H2_MKTS = [['2h', 'ats', 'Spread', 'side'], ['2h', 'total', 'Total', 'yn'], ['2h', 'ml', 'Moneyline', 'side']];
      // Team Total (Dec 5): the last pill wherever its lines are saved (odds.json `tt`)
      if ((O.tt || []).indexOf('game') !== -1) GAME_MKTS = GAME_MKTS.concat([['game', 'tt', 'Team Total', 'tt']]);
      function markets(k) { return k === 'game' ? GAME_MKTS : k === '2h' ? H2_MKTS : (O.markets || []).filter(function(x) { return x[0] === k; }); }
      // a game's odds block for a segment: the Game pill reads the day file's `full` block (NHL: the game's own), 2nd Half its `half`
      function gsrc(g, k) { return k === 'game' ? (g.full || g) : k === '2h' ? (g.half || {}) : g; }
      function hasBooks(src, k, m) { var b = ((src.books || {})[k] || {})[m]; return !!b && Object.keys(b).length > 0; }
      // The fallback (Chris, Dec 7): a game still to play with no line in any
      // of the segment's markets shows the full game's line for the market
      // (the whole game, under a GAME chip); one line in the segment and the
      // missing market stays "-". None for the market either: "-" cells.
      // {k, m, src, fb ('game' | 'soon' | null)}
      var GAME_OF = { ml: 'ml', ats: 'ats', total: 'total', tt: 'tt' };
      function eff(g, k, m) {
        var src = gsrc(g, k);
        if (k === 'game' || k === '2h' || g.state === 'final') return { k: k, m: m, src: src, fb: null };
        var seg = (src.books || {})[k] || {};
        if (hasBooks(src, k, m)) return { k: k, m: m, src: src, fb: null };
        // the segment has other markets posted, not this one: it isn't swapped for the game's
        if (Object.keys(seg).some(function(x) { return seg[x] && Object.keys(seg[x]).length; })) return { k: k, m: m, src: src, fb: 'soon' };
        var gm = GAME_OF[m], gs = gsrc(g, 'game');
        if (gm && hasBooks(gs, 'game', gm)) return { k: 'game', m: gm, src: gs, fb: 'game' };
        return { k: k, m: m, src: src, fb: 'soon' };
      }
      // a 2nd Half line saved for a market (each book's halftime price, else the graded line)
      function h2Line(g, m) { var b = ((g.half || {}).best || {})['2h'] || {}; return !!b[m]; }
      function code(x) { return team(x).code || shortName(x); }
      // the rows for one market: [side key, label (null = the team on that row)]
      function sides(m, kind) {
        if (kind === 'ml3') return [['away', null], ['draw', 'Tie'], ['home', null]];
        // team totals: one row per team, the Over or the Under (the switch)
        if (kind === 'tt') return [['away.' + TT_OU, null, 'away'], ['home.' + TT_OU, null, 'home']];
        if (kind === 'yn') return [[(YN_SIDES[m] || ['over', 'under'])[0], null, 'away'], [(YN_SIDES[m] || ['over', 'under'])[1], null, 'home']];
        return [['away', null], ['home', null]];
      }
      // {line, price, link} for one source and side
      function ttSplit(s) { var x = s.split('.'); return { t: x[0], ou: x[1], pre: x[1] === 'over' ? 'o' : 'u' }; }
      function val(row, m, s) {
        if (m === 'tt') {
          var q = ttSplit(s), r = row && row[q.t];
          return r && r[q.ou] ? { line: q.pre + r.line, price: r[q.ou].price, link: r[q.ou].link } : null;
        }
        if (!row || !row[s]) return null;
        if (m === 'total') return { line: row.line, price: row[s].price, link: row[s].link };
        return { line: row[s].line != null ? signed(row[s].line) : null, price: row[s].price, link: row[s].link };
      }
      // the best (or Open) price for a side, from g.best / g.open
      function top(src, m, s) {
        if (!src) return null;
        if (m === 'tt') { var q = ttSplit(s), r = src[q.t]; return r && r[q.ou] != null ? { line: q.pre + r.line, price: r[q.ou] } : null; }
        if (m === 'total') return src[s] != null ? { line: src.line, price: src[s] } : null;
        if (m === 'ats') return src[s] ? { line: signed(src[s].line), price: src[s].price } : null;
        return src[s] != null ? { line: null, price: src[s] } : null;
      }
      function same(a, b) { return !!a && !!b && a.price === b.price && String(a.line) === String(b.line); }
      // nb: the Books tab took it out of the best price, so it's never outlined
      function counts(b, m) { var s = sources[b] || {}; return !s.nb && (m === 'ml3' || m === 'btts' || !s.x); }
      function cellTxt(v) { return oddsCell(v.line, v.price); }
      function name(b) { return (sources[b] || {}).name || 'Source ' + b; }
      // a book's logo (its name on hover, or on a long press on phones)
      function head(b) {
        var s = sources[b] || {};
        var mine = PB && PB.indexOf(b) !== -1 ? ' pf-mine' : '';
        return s.logo ? '<img class="ob-logo' + mine + '" src="' + ROOT + s.logo + '" alt="' + esc(name(b)) + '" title="' + esc(name(b)) + '" data-tip="' + esc(name(b)) + '" loading="lazy">' : '<span class="ob-bname' + mine + '" title="' + esc(name(b)) + '" data-tip="' + esc(name(b)) + '">' + esc(name(b)) + '</span>';
      }
      // the team (and, once the game starts, its score in the segment)
      function teamCell(g, sd, k) {
        if (sd[1]) return '<span class="ob-team"><span class="ob-tie">' + esc(sd[1]) + '</span></span>';
        var side = sd[2] || sd[0], slug = g[side], sc = g.state !== 'pre' && g.score && g.score[k];
        return '<span class="ob-team">' + favStar(slug) + teamLink(slug, badge(slug, 20) + '<span class="tn-full">' + esc(shortName(slug)) + '</span><span class="tn-short">' + esc(code(slug)) + '</span>') +
          (sc ? '<span class="ob-sc mono">' + esc(sc[side === 'away' ? 0 : 1]) + '</span>' : '') + '</span>';
      }
      // Team, Open and one column per source
      function colgroup(cols) { return '<colgroup><col class="ob-w-team"><col class="ob-w-open">' + cols.map(function() { return '<col class="ob-w-src">'; }).join('') + '</colgroup>'; }
      function columns(games, k, m) {
        var ids = {};
        games.forEach(function(g) { var e = eff(g, k, m); Object.keys((((e.src.books || {})[e.k] || {})[e.m]) || {}).forEach(function(b) { ids[b] = 1; }); });
        return mbColumns(order, ids, picker, sources);
      }
      function table(games, k, m, kind, cols, lined) {
        var half = k === '2h';
        var body = games.map(function(g) {
          // the fallback: the full game's line for the market, or "-" cells
          var e = eff(g, k, m), ek = e.k, em = e.m, es = e.src;
          var books = ((es.books || {})[ek] || {})[em] || {};
          // a game with only closing lines (The Odds API backfill): the column shows the close
          // the best price among the visitor's books (the Books picker)
          var best = pickedBest(es, ek, em, picker, sources), open = g.close || half ? ((es.best || {})[ek] || {})[em] : ((es.open || {})[ek] || {})[em];
          var past = g.state !== 'pre';
          var rows = e.fb === 'soon' ? sides(m, kind).map(function(sd, i) {
            return '<tr><th scope="row" class="ob-c-team">' + teamCell(g, sd, k) + '</th>' +
              '<td class="ob-c-open">-</td>' + new Array(cols.length + 1).join('<td class="ob-na">-</td>') + '</tr>';   // no line yet: "-" cells (Chris, Dec 7)
          }).join('') : sides(m, kind).map(function(sd) {
            var s = sd[0], b = top(best, m, s), o = top(open, m, s);
            // a finished game: the side that won green, the loser dimmed, a tie or push yellow
            var rc = '';   // no win / loss fill (Chris, Nov 26): only the best price is outlined
            return '<tr><th scope="row" class="ob-c-team">' + teamCell(g, sd, k) + '</th>' +
              '<td class="ob-c-open' + (o ? rc : '') + '">' + (o ? cellTxt(o) : '') + '</td>' +
              cols.map(function(id) {
                var v = val(books[id], m, s);
                if (!v) return '<td class="ob-na"></td>';
                var cls = 'ob-cell' + rc + (counts(id, m) && same(v, b) ? ' ob-best' : '');
                return '<td class="' + cls + '">' + (ODDS_LINKS && v.link && !past ? '<a href="' + esc(v.link) + '" target="_blank" rel="sponsored noopener" title="' + esc(name(id)) + '">' + cellTxt(v) + '</a>' : cellTxt(v)) + '</td>';
              }).join('') + '</tr>';
          }).join('');
          // timeET already names the day in week view
          var day = weeks && g.start && !(D && D.schedule === 'week') ? new Date(g.start).toLocaleDateString('en-US', { weekday: 'short', timeZone: 'America/New_York' }) + ' ' : '';
          // every game's time row carries Open and the book logos, over their columns
          // the Matchup link: under the second team, bottom left (Chris, Nov 29)
          var pair = one ? null : h2hUrl(g.away, g.home);
          var mu = pair ? '<tr class="ob-mu"><th scope="row" class="ob-c-team"><a class="mu-link" href="' + pair + '">Matchup</a></th><td colspan="' + (cols.length + 1) + '"></td></tr>' : '';
          return '<tbody class="ob-game" id="og-' + esc(g.away) + '-' + esc(g.home) + '"><tr class="ob-ghead"><th scope="col" class="ob-c-team"><span class="ob-time"><span class="ob-clock">' + esc(day) + (g.start ? esc(timeET(g.start)) : 'TBD') + '</span>' + oddsStatus(g) +
            (e.fb === 'game' ? ' <span class="mk-h ob-fb" title="Full-game odds: no ' + esc(segName(seg(k))) + ' lines posted yet">Game</span>' : '') + '</span>' +
            '</th>' +
            '<th scope="col" class="ob-c-open">' + (half ? 'Best' : g.close ? 'Close' : 'Open') + '</th>' + cols.map(function(b) { return '<th scope="col" class="ob-src">' + head(b) + '</th>'; }).join('') + '</tr>' + rows + mu + '</tbody>';
        }).join('');
        return '<div class="ob-scroll" id="obBody"><table class="ob-grid" style="--n:' + cols.length + '">' + colgroup(cols) + body + '</table></div>';
      }
      function draw(docs) {
        var k = getSeg(), ms = markets(k);
        var games = [];
        docs.forEach(function(doc) { (doc.games || []).forEach(function(g) { games.push(g); }); });
        // a finished game with no line in any of the segment's markets doesn't
        // show; a game still to play always does (Chris, Nov 27: the schedule
        // fills every future day and week; lines fill in as books post them)
        var h2 = !periodFamily() && games.some(function(g) { return h2Past(g, g.half); });
        if (k === '2h' && !h2) k = 'game', ms = markets(k);
        // no game on the slate has a line in the segment yet, but some have the
        // full game's: the page is the Game pill, so the pill says what the odds are (Chris, Dec 7)
        var autoGame = null;
        if (k !== 'game' && k !== '2h') {
          var segBooks = function(g, x) { var b = (gsrc(g, x).books || {})[x] || {}; return Object.keys(b).some(function(m) { return b[m] && Object.keys(b[m]).length; }); };
          var mine = one ? games.filter(function(g) { return g.away === one.away && g.home === one.home; }) : games;
          if (mine.length && !mine.some(function(g) { return segBooks(g, k); }) && mine.some(function(g) { return g.state !== 'final' && segBooks(g, 'game'); })) {
            autoGame = segName(seg(k)); k = 'game'; ms = markets(k);
          }
        }
        if (k === '2h') games = games.filter(function(g) { return h2Past(g, g.half); });
        else games = games.filter(function(g) { var s = (gsrc(g, k).books || {})[k] || {}; return g.state === 'pre' || Object.keys(s).some(function(m) { return s[m] && Object.keys(s[m]).length; }); });
        if (one) games = games.filter(function(g) { return g.away === one.away && g.home === one.home; });
        else games = games.filter(confGame);
        if (!one) games = games.filter(function(g) { return enoughBooks(oddsBookCount(g)); });
        if (!one) games = favFirst(games);
        // football weeks: finished games drop to the bottom, in start order
        if (weeks) games = games.filter(function(g) { return g.state !== 'final'; }).concat(games.filter(function(g) { return g.state === 'final'; }));
        if (k === 'game' && !games.some(function(g) { return g.full; })) { /* no full-game lines saved for this slate */ }
        if (!ms.some(function(x) { return x[1] === MKT_CUR; })) {
          // start on the first market with lines on this slate
          var withLines = ms.filter(function(x) { return games.some(function(g) { if (k === '2h') return h2Line(g, x[1]); var e = eff(g, k, x[1]); return e.fb !== 'soon' && hasBooks(e.src, e.k, e.m); }); });
          MKT_CUR = ((withLines[0] || ms[0]) || [])[1] || null;
        }
        var mk = ms.filter(function(x) { return x[1] === MKT_CUR; })[0];
        var m = mk ? mk[1] : null;
        var lined = mk && games.some(function(g) { if (k === '2h') return h2Line(g, m); var e = eff(g, k, m); return e.fb !== 'soon' && hasBooks(e.src, e.k, e.m); });
        var fbUsed = mk && k !== 'game' && k !== '2h' && games.some(function(g) { return eff(g, k, m).fb === 'game'; });
        var cols = games.length ? columns(games, k, m) : [];
        var html = one ? '' : weeks ? weekBar(weeks, cur, thisWeek) : dateBar(cur, dates, true);
        html += '<div class="ob-stick" id="obStick"><div class="sport-seg-row odds-controls">' + oddsSegBar(k, h2, !one && (weeks ? wkIdx(cur) < wkIdx(thisWeek) : cur < todayET()), fbUsed) +
          '<div class="seg-toggle" id="oddsMkt">' + ms.map(function(x) {
            return '<button class="seg-btn" data-mkt="' + x[1] + '" aria-pressed="' + (x[1] === MKT_CUR) + '">' + esc(pillLabel(x)) + '</button>';
          }).join('') + '</div>' + (m === 'tt' ? '<div class="seg-toggle" id="ttOu" role="group" aria-label="Over or Under">' + ['over', 'under'].map(function(x) {
            return '<button class="seg-btn" data-ou="' + x + '" aria-pressed="' + (x === TT_OU) + '">' + (x === 'over' ? 'Over' : 'Under') + '</button>';
          }).join('') + '</div>' : '') + (one ? '' : confSel()) + booksBtn(picker, sources) + '</div></div>';
        var first = slate()[0];
        var segWord = k === 'game' ? 'Game' : k === '2h' ? '2nd Half' : seg(k).label;
        if (autoGame) html += '<p class="odds-note odds-fb-note">No ' + esc(autoGame) + ' lines posted yet' + (one ? ' for this game' : '') + ', so these are the full-game odds.</p>';
        if (!games.length && one) html += '<p class="tp-none">No ' + esc(segWord) + ' lines for this game.</p>';
        else if (!games.length) {
          var days = dates.filter(function(d) { return O.days[d]; }), sched = slate().some(function(d) { return O.days[d]; });
          if (weeks) {
            WEEK_ORDER = weeks.map(function(w) { return w.key; });
            var cw = weeks.filter(function(w) { return w.key === cur; })[0];
            html += noGamesCard(cur, weeks.filter(function(w) { return days.some(function(d) { return d >= w.start && d <= w.end; }); }).map(function(w) { return w.key; }),
              function(x) { return weeks.filter(function(w) { return w.key === x; })[0].label; }, true, sched, !!cw && cw.end < todayET());
          } else html += noGamesCard(cur, days, dayName, false, sched, cur < todayET());
        }
        else {
          if (!lined) html += '<div class="no-games-note">' + (first && first < todayET() ? 'Lines not available.' : 'No ' + esc(segWord) + ' ' + (mk ? MKT_WORD[m] || esc(mk[2]) : 'lines') + ' posted yet.') + '</div>';
          else if (fbUsed) html += '<p class="odds-note">A GAME chip marks a game with no ' + esc(segWord) + ' lines posted yet: its row shows the full-game ' + (MKT_WORD[m] || 'line') + '.</p>';
          html += table(games, k, m, mk ? mk[3] : 'side', cols, lined);
        }
        if (m === 'btts') html += '<p class="odds-note">Both teams to score in the 1st period. BTTS isn&rsquo;t on our odds feed, so our team enters ' + (cols[0] && cols[0] !== 'consensus' ? esc(name(cols[0])) + '&rsquo;s price' : 'a consensus price across the books') + '.</p>';
        box.innerHTML = html;
        if (!one && guestPastLocked(cur, weeks)) lockPast(box, 'past-odds');
        var bn = !one && document.getElementById('big-numbers');
        if (bn) bn.hidden = (bn.getAttribute('data-bn-day') || '') !== (weeks ? cur : first || cur);
        var mbb = box.querySelector('#mbBtn');
        if (mbb) mbb.onclick = function() { openBooks(picker, sources, function() { show(); if (one && one.onBooks) one.onBooks(); if (window.rtybBnPick) window.rtybBnPick(MB); }); };
        if (one) {
          wireTips(box);
          var ops = box.querySelector('#pageSeg');
          if (ops) ops.onclick = function(e) { var b = e.target.closest('[data-seg]'); if (b) { setSeg(b.getAttribute('data-seg')); show(); } };
          box.querySelector('#oddsMkt').onclick = function(e) { var b = e.target.closest('[data-mkt]'); if (b) { MKT_CUR = b.getAttribute('data-mkt'); show(); } };
          wireOu(box);
          return;
        }
        wireNoGames(go);
        stickBelowNav(document.getElementById('obStick'));
        wireTips(app);
        var hit = OG_HASH && document.getElementById(OG_HASH);
        // (instant: the page can redraw while a smooth scroll runs; the next second's redraws land there too)
        if (hit) { hit.scrollIntoView({ block: 'center', behavior: 'instant' }); setTimeout(function() { OG_HASH = null; }, 1500); }
        if (weeks) {
          var wks = weeks.map(function(w) { return w.key; }), i = wks.indexOf(cur);
          var p = document.getElementById('weekPrev'), n = document.getElementById('weekNext'), now = document.getElementById('weekNowBtn');
          if (p) p.onclick = function() { if (i > 0) go(wks[i - 1]); };
          if (n) n.onclick = function() { if (i < wks.length - 1) go(wks[i + 1]); };
          if (now) now.onclick = function() { go(thisWeek); };
        } else wireDateBar(dates, cur, go);
        document.getElementById('dateCal').onclick = function() { openCalendar({ days: O.days, cur: cur, weeks: weeks, onPick: go }); };
        var ps = document.getElementById('pageSeg');
        if (ps) ps.onclick = function(e) { var b = e.target.closest('[data-seg]'); if (b) { setSeg(b.getAttribute('data-seg')); show(); } };
        document.getElementById('oddsMkt').onclick = function(e) { var b = e.target.closest('[data-mkt]'); if (b) { MKT_CUR = b.getAttribute('data-mkt'); show(); } };
        wireOu(box);
        wireConf(box, show);
      }
      function wireOu(root) {
        var t = root.querySelector('#ttOu');
        if (t) t.onclick = function(e) {
          var b = e.target.closest('[data-ou]');
          if (!b) return;
          TT_OU = b.getAttribute('data-ou');
          if (!one) { var u = new URL(location.href); if (TT_OU === 'under') u.searchParams.set('ou', 'under'); else u.searchParams.delete('ou'); history.replaceState(null, '', u); }
          show();
        };
      }
      function show() { load(slate()).then(draw); }
      show();
    }).catch(function(e) {
      box.innerHTML = emptyNote('Couldn&rsquo;t load the odds. Try reloading.');
      if (window.console) console.error(e);
    });
  }

  // ------------------------------------------------- head to head page
  // /{sport}/matchups/{a}-vs-{b}/ (scripts/h2h.py writes the page, its
  // breadcrumb and H1, and last season's meetings as #h2hPrev). Top to
  // bottom: the header (the next meeting, else the last), best lines now
  // (after the game: the closing lines and the result), the angle, side by
  // side in tonight's roles, head to head, streaks and Last 5, scoring,
  // situational spots, the Odds page's table for the game, the Preview link.
  // Phones: a tab row under the header (Overview · Odds · H2H · Trends).
  function h2hUrl(a, b) {
    var ta = D.teams[a], tb = D.teams[b];
    if (!ta || !tb || !ta.mu || !tb.mu || a === b) return null;
    var x = [ta.mu, tb.mu].sort();
    return ROOT + SPORT_SLUG + '/matchups/' + x[0] + '-vs-' + x[1] + '/';
  }
  var H2 = { k: null, gk: null, prev: [], label: '', og: null, sources: {}, data: null };
  // ?seg= (the Streaks page's Ride / Fade buttons) opens that segment; ?mkt= opens the odds box's market
  function h2K() { return H2.k && seg(H2.k) ? H2.k : seg(SEG_CUR) ? SEG_CUR : D.segments[0].key; }
  // the segment's side market: the spread (NHL the ML, MLB's 1st inning NRFI)
  function h2Main(k) {
    var ms = tmMarkets(k).map(function(p) { return p.m; });
    return ms.indexOf('ats') !== -1 ? 'ats' : ms.indexOf('ml') !== -1 ? 'ml' : ms[0];
  }
  function h2Finals(slug) { return teamGames(slug).filter(function(g) { return g.state === 'final'; }); }
  function h2Day(g) { return gameDay(g) || (g.start ? new Date(g.start).toLocaleDateString('en-CA', { timeZone: 'America/New_York' }) : ''); }
  // "Sat, Mar 21, 2026": the head to head log always has the year; the
  // header only for last season's game
  function h2LongDate(g, year) {
    if (!g.start) return '';
    var o = { weekday: 'short', month: 'short', day: 'numeric', timeZone: 'America/New_York' };
    if (year || !findGame(g.id)) o.year = 'numeric';
    return new Date(g.start).toLocaleDateString('en-US', o);
  }
  function h2Rec(a, m) { return !a.gp ? '-' : a.w + '-' + a.l + (a.t ? '-' + a.t : ''); }
  function h2Cell(ln, pr, cls) {
    return '<span class="cell tp-rc' + (cls ? ' tp-rc-' + cls : '') + '"><span class="ob-ln">' + esc(ln) + '</span>' + (pr != null ? '<span class="ob-pr">' + esc(pr) + '</span>' : '') + '</span>';
  }
  var H2_DASH = '<span class="cell tp-rc"><span class="mc-dash">-</span></span>';
  // full-game W-L (OT and shootouts included, as books grade it)
  function h2Record(slug) {
    var w = 0, l = 0, t = 0;
    h2Finals(slug).forEach(function(g) {
      if (g.as == null || g.hs == null) return;
      var mine = g.home === slug ? g.hs : g.as, th = g.home === slug ? g.as : g.hs;
      if (mine > th) w++; else if (mine < th) l++; else t++;
    });
    return w + '-' + l + (t ? '-' + t : '');
  }
  // "Back-to-back · Game 3 of a road trip"
  function h2Rest(G, slug) {
    if (!findGame(G.id)) return '';
    var list = teamGames(slug), i = list.map(function(g) { return g.id; }).indexOf(G.id), out = [];
    if (i < 1) return '';
    var n = Math.round((Date.parse(h2Day(G) + 'T12:00:00Z') - Date.parse(h2Day(list[i - 1]) + 'T12:00:00Z')) / 864e5);
    out.push(n === 0 ? 'Doubleheader' : n === 1 ? 'Back-to-back' : (n - 1) + (n === 2 ? ' day off' : ' days off'));
    if (!G.neutral) {
      var home = G.home === slug, run = 1;
      for (var j = i - 1; j >= 0 && !list[j].neutral && (list[j].home === slug) === home; j--) run++;
      out.push(run > 1 ? 'Game ' + run + ' of a ' + (home ? 'home stand' : 'road trip') : home ? 'Back home' : 'Starts a road trip');
    }
    return out.join(' &middot; ');
  }
  function h2Header(G, which) {
    var fin = G.state === 'final' && G.as != null && G.hs != null;
    var when = which === 'next' ? (h2Day(G) === todayET() ? 'Today' : h2LongDate(G)) + (G.start ? ' ' + timeET(G.start).replace(/^.* · /, '') : '') : h2LongDate(G) + ' &middot; Final' + (G.ot ? ' ' + esc(G.ot) : '');
    var col = function(slug, i) {
      var recs = D.segments.filter(function(s) { return tmMarkets(s.key).length; }).map(function(s) {
        var m = h2Main(s.key);
        return esc(tpName({ k: s.key, m: m })) + ' ' + h2Rec(tmAgg(slug, s.key, m, 'all', h2Finals(slug)), m);
      });
      if (D.sportType === 'baseball') recs = recs.slice(-1);   // F5 run line
      var rest = which === 'next' ? h2Rest(G, slug) : '';
      return '<div class="h2h-team">' + badge(slug, 48) + '<div class="h2h-tw"><span class="h2h-tn">' + teamLink(slug, nameHtml(slug)) +
        (fin ? ' <span class="tp-lg-pts">' + (i ? G.hs : G.as) + '</span>' : '') + '</span>' +
        '<span class="h2h-rec">' + h2Record(slug) + ' &middot; ' + recs.join(' &middot; ') + '</span>' +
        (rest ? '<span class="h2h-rest">' + rest + '</span>' : '') + '</div></div>';
    };
    var where = [G.ven, (G.tv || []).join(', ')].filter(Boolean).map(esc).join(' &middot; ');
    return '<div class="st-card h2h-head"><div class="st-head"><h4>' + (which === 'next' ? (G.state === 'in' ? 'Live' : 'Next meeting') : 'Last meeting') + ' &middot; ' + when + '</h4></div>' +
      '<div class="h2h-teams">' + col(G.away, 0) + '<span class="tp-at">@</span>' + col(G.home, 1) + '</div>' +
      (where ? '<p class="tp-where">' + where + '</p>' : '') + startersLine(G, true) + '</div>' +
      '<nav class="h2h-tabs" aria-label="Sections"><a href="#h2Over">Overview</a><a href="#h2Odds">Odds</a><a href="#h2Meet">H2H</a><a href="#h2Trends">Trends</a></nav>';
  }
  // the best price per segment, market and side and its book (no open: the
  // Odds pages carry it); the first segments, then the full game (the Odds
  // page's `full` block). The 2nd half has no pregame line, so never here.
  function h2BestBlocks(G) {
    var og = H2.og, sources = H2.sources;
    if (!og) return '<p class="tp-none">Lines not posted yet.</p>';
    function book(src, k, mk, s, v, m) {
      var rows = (((src.books || {})[k] || {})[mk]) || {}, id = null;
      ['book', 'exch', 'consensus'].forEach(function(pass) {
        Object.keys(rows).forEach(function(b) {
          if (id || (sources[b] || {}).nb || (b === 'consensus') !== (pass === 'consensus') || (MB && b !== 'consensus' && !mbPicked(b, null, sources))) return;
          if (pass !== 'consensus' && !!(sources[b] || {}).x !== (pass === 'exch')) return;
          var r = rows[b], x = r && r[s], xp = x && typeof x === 'object' ? x.price : x;
          if (xp !== v.price) return;
          if (m === 'ats' && (x || {}).line !== v.line) return;
          if (m === 'total' && r.line !== v.line) return;
          id = b;
        });
      });
      var bs = id ? sources[id] || {} : null;
      if (!bs) return '';
      return bs.logo ? '<img class="sl-book" src="' + ROOT + esc(bs.logo) + '" alt="' + esc(bs.name || id) + '" title="' + esc(bs.name || id) + '" loading="lazy">' : '<span class="sl-bname">' + esc(bs.name || id) + '</span>';
    }
    function val(o, m, s) {
      if (!o) return null;
      if (m === 'ats') return o[s] && typeof o[s] === 'object' && typeof o[s].line === 'number' ? { line: o[s].line, price: o[s].price, ln: signedLine(o[s].line) } : null;
      if (m === 'total') { var t = o[s] && typeof o[s] === 'object' ? o[s].price : o[s]; return t != null ? { line: o.line, price: t, ln: (s === 'over' ? 'o' : 'u') + num1(o.line) } : null; }
      var x = o[s] && typeof o[s] === 'object' ? o[s].price : o[s];
      return x != null ? { line: null, price: x, ln: priceTxt(x) } : null;
    }
    function sideLabel(m, s) {
      if (s === 'away' || s === 'home') return tcode(G[s]);
      return { draw: 'Tie', over: 'Over', under: 'Under', yes: 'Yes', no: 'No', nrfi: 'NRFI', yrfi: 'YRFI' }[s];
    }
    function segRow(src, k, label, markets) {
      var blocks = markets.map(function(p) {
        var m = p.m, mk = m === 'rfi' ? 'nrfi_yrfi' : m;
        var best = pickedBest(src, k, mk, null, sources);
        var sides = m === 'ml3' ? ['away', 'draw', 'home'] : m === 'total' ? ['over', 'under'] : m === 'btts' ? ['yes', 'no'] : m === 'rfi' ? ['nrfi', 'yrfi'] : ['away', 'home'];
        var html = sides.map(function(s) {
          var v = val(best, m, s);
          if (!v) return '';
          return '<div class="h2h-side"><span class="h2h-sl">' + esc(sideLabel(m, s)) + '</span><span class="tp-book">' + book(src, k, mk, s, v, m) + '</span>' +
            '<span class="cell tp-best"><span class="ob-ln">' + esc(v.ln) + '</span>' + (m === 'ats' || m === 'total' ? '<span class="ob-pr">' + esc(priceTxt(v.price)) + '</span>' : '') + '</span></div>';
        }).join('');
        return html ? '<div class="h2h-mk' + (sides.length > 2 ? ' h2h-mk-3' : '') + '"><span class="tp-gl">' + esc(tpName(p)) + '</span>' + html + '</div>' : '';
      }).filter(Boolean);
      return blocks.length ? '<div class="tp-orow"><span class="tp-oseg">' + esc(label) + '</span><div class="h2h-mks h2h-mks' + blocks.length + '">' + blocks.join('') + '</div></div>' : '';
    }
    var rows = D.segments.filter(function(s) { return tmMarkets(s.key).length; }).map(function(sg) {
      return segRow(og, sg.key, sg.key === '1i' ? '1st Inning' : sg.tag, tmMarkets(sg.key));
    });
    if (og.full) rows.push(segRow(og.full, 'game', 'Game', frMarkets('game')));
    rows = rows.filter(Boolean);
    return rows.length ? '<div class="tp-odds">' + rows.join('') + '</div>' : '<p class="tp-none">Lines not posted yet.</p>';
  }
  function h2Lines(G) {
    if (G.state === 'pre') return '<div class="st-card tp-card" id="h2Best">' + h2BestBlocks(G) + '</div>';
    // live or final: the Matchups card (the closing lines, the result by highlight)
    var ks = D.sportType === 'baseball' ? ['f5'] : D.segments.map(function(s) { return s.key; });
    return '<div class="h2h-cards">' + ks.map(function(k) {
      return (ks.length > 1 ? '<p class="tp-gl">' + esc(seg(k).label) + '</p>' : '') + gameCard(G, k);
    }).join('') + '</div>';
  }
  // the angle: the game's trends by bet, the most agreeing first; the
  // RTYB badge when 2+ agree (scripts/h2h.py, the Matchups trends' rules)
  function h2Angle(G) {
    var bets = ((H2.data || {}).angle || {})[String(G.id)];
    if (!bets || !bets.length) return '<p class="tp-none">No trends for this game yet.</p>';
    return '<div class="st-card h2h-angle">' + bets.map(function(b) {
      return '<div class="h2h-bet"><div class="h2h-bh"><span class="t-label">' + esc(b.bet) + '</span>' +
        (b.n >= 2 ? '<span class="h2h-badge">RTYB</span><span class="tr-agree">' + b.n + ' trends agree</span>' : '') + '</div>' +
        '<ul class="h2h-tl">' + b.trends.map(function(t) { return '<li><span>' + esc(t.t) + '</span><span class="h2h-tr">' + esc(t.r) + '</span></li>'; }).join('') + '</ul></div>';
    }).join('') + '</div>';
  }
  // side by side: the away team on the road, the home team at home, in the
  // segment's markets; its fav / dog role; the last 10; units
  // GOALIES (MLB: PITCHERS): every starter each team has used this season, a
  // card per team (away, then home), the game's expected starter first (no
  // tag; Chris, Nov 28); a
  // pill per segment with lines (NHL: 1st Period, Game), a column per market
  function h2GoalieSegs() {
    var out = D.segments.filter(function(s) { return tmMarkets(s.key).length; }).map(function(s) { return { k: s.key, label: s.label }; });
    if (frSeg('game')) out.push({ k: 'game', label: 'Game' });
    return out;
  }
  function h2GK() { var ss = h2GoalieSegs(); return ss.filter(function(x) { return x.k === H2.gk; }).length ? H2.gk : ss[0].k; }
  function h2GoalieBar() {
    var ss = h2GoalieSegs(), cur = h2GK();
    if (ss.length < 2) return '';
    return '<div class="seg-toggle">' + ss.map(function(x) {
      return '<button class="seg-btn" data-h2-gk="' + x.k + '" aria-pressed="' + (x.k === cur) + '">' + esc(segName({ key: x.k, label: x.label })) + '</button>'; }).join('') + '</div>';
  }
  function h2Goalies(G) {
    var k = h2GK(), mlb = D.sportType === 'baseball';
    var ps = k === 'game' ? frMarkets('game') : tmMarkets(k);
    function label(p) {
      return { ml: 'ML', ml3: 'Tie · 3-Way', ats: spreadWord(), total: D.sport === 'nhl' && k === '1p' ? 'Over 1.5' : 'Over', btts: 'BTTS Yes', rfi: 'NRFI' }[p.m] + ' %';
    }
    return '<div class="gl-teams">' + ['away', 'home'].map(function(sd) {
      var slug = G[sd], cur = G.state === 'pre' ? starterOf(G, sd) : null;
      var rows = starterRows(slug, h2Finals(slug), 1);
      if (cur) rows.sort(function(a, b) { return (String(b.p.id) === String(cur.id)) - (String(a.p.id) === String(cur.id)); });
      var cols = ps.map(function(p) { return [label(p), starterCell(slug, p.k, p.m, true)]; });
      var body = rows.length ? starterList(rows, cols) : '<p class="tp-none">No starts yet this season.</p>';
      return '<div class="st-card tp-card"><div class="st-head"><h4>' + badge(slug, 18) + esc(tcode(slug)) + '</h4></div>' + body + '</div>';
    }).join('') + '</div><p class="tp-foot">This season&rsquo;s starts. Records count only games with a line for the market; units at the closing price.</p>';
  }
  function h2Side(G, k) {
    var fav = segFavSide(G, k), main = h2Main(k);
    function role(side) { return (fav ? (fav === side ? (side === 'home' ? 'Home fav' : 'Road fav') : (side === 'home' ? 'Home dog' : 'Road dog')) : (side === 'home' ? 'Home' : 'Road')); }
    function cell(a, m) {
      if (!a.gp) return '-';
      return '<span class="h2h-pct">' + tmPct(a.pct) + '</span> <span class="tp-hr2">(' + h2Rec(a, m) + ')</span>' + (a.priced ? ' ' + tmUnits(a) : '');
    }
    var sides = ['away', 'home'];
    var rows = tmMarkets(k).map(function(p) {
      return '<tr><th scope="row">' + esc(tpName(p)) + '</th>' + sides.map(function(sd) {
        return '<td class="num">' + cell(tmAgg(G[sd], k, p.m, sd, h2Finals(G[sd])), p.m) + '</td>'; }).join('') + '</tr>';
    });
    if (fav) {
      rows.push('<tr><th scope="row">' + esc(tpName({ k: k, m: main })) + ' as ' + '<span class="tn-full">tonight&rsquo;s role</span><span class="tn-short">role</span></th>' + sides.map(function(sd) {
        var slug = G[sd], games = h2Finals(slug).filter(function(g) { return g[sd] === slug && (segFavSide(g, k) === sd) === (fav === sd); });
        return '<td class="num">' + cell(tmAgg(slug, k, main, sd, games), main) + '</td>';
      }).join('') + '</tr>');
    }
    rows.push('<tr><th scope="row">' + esc(tpName({ k: k, m: main })) + ', last 10</th>' + sides.map(function(sd) {
      var slug = G[sd], games = h2Finals(slug).filter(function(g) { return tmBet(g, k, main, slug); }).slice(-10);
      return '<td class="num">' + cell(tmAgg(slug, k, main, 'all', games), main) + '</td>';
    }).join('') + '</tr>');
    var head = '<tr><th></th>' + sides.map(function(sd) {
      return '<th class="num"><span class="h2h-th">' + badge(G[sd], 20) + esc(tcode(G[sd])) + '</span><span class="h2h-role">' + role(sd) + '</span></th>';
    }).join('') + '</tr>';
    return '<div class="st-card tp-card h2h-sbs h2h-x"><table class="tp-table"><thead>' + head + '</thead><tbody>' + rows.join('') + '</tbody></table></div>' +
      '<p class="tp-foot">Records in tonight&rsquo;s spots: ' + esc(tcode(G.away)) + ' on the road, ' + esc(tcode(G.home)) + ' at home' + (fav ? ', the role from the ' + esc(segTag(k)) + ' line' : '') + '.</p>';
  }
  // one graded cell of a meeting: the side that settled the bet ("-" when no line)
  function h2MeetCell(g, k, m) {
    var r = segRes(g, k) || {}, o = segOdds(g, k) || {};
    if (!r.sc || r.na) return H2_DASH;
    if (m === 'ats') {
      if (!r.ats || r.ats === 'NA' || !o.ats) return H2_DASH;
      var s = r.ats === 'L' ? 'home' : 'away', a = o.ats[s] || {};
      return typeof a.line === 'number' ? h2Cell(tcode(g[s]) + ' ' + signedLine(a.line), a.price != null ? priceTxt(a.price) : null, r.ats === 'P' ? 'p' : 'w') : H2_DASH;
    }
    if (m === 'ml' || m === 'ml3') {
      var ml = m === 'ml3' ? o.ml3 : o.ml;
      if (!ml || !r.su || r.su === 'NA') return H2_DASH;
      if (r.su === 'T') return m === 'ml3' ? h2Cell('Tie', priceTxt(ml.draw), 'w') : h2Cell('Tie', null, 'p');
      var w = r.su === 'W' ? 'away' : 'home';
      return h2Cell(tcode(g[w]), priceTxt(ml[w]), 'w');
    }
    if (m === 'total') {
      var t = o.total;
      if (!t || !r.tot || r.tot === 'NA') return H2_DASH;
      var ln = typeof t.line === 'number' ? ' ' + num1(t.line) : '';
      return r.tot === 'P' ? h2Cell('Push' + ln, null, 'p') : h2Cell((r.tot === 'O' ? 'O' : 'U') + ln, priceTxt(t[r.tot === 'O' ? 'over' : 'under']), r.tot === 'O' ? 'warm' : 'cool');
    }
    if (m === 'btts') return o.btts && (r.btts === 'Y' || r.btts === 'N') ? h2Cell(r.btts === 'Y' ? 'Yes' : 'No', priceTxt(o.btts[r.btts === 'Y' ? 'yes' : 'no']), r.btts === 'Y' ? 'warm' : 'cool') : H2_DASH;
    if (m === 'rfi') return o.nrfi_yrfi && (r.rfi === 'Y' || r.rfi === 'N') ? h2Cell(r.rfi === 'Y' ? 'YRFI' : 'NRFI', priceTxt(o.nrfi_yrfi[r.rfi === 'Y' ? 'yrfi' : 'nrfi']), r.rfi === 'Y' ? 'warm' : 'cool') : H2_DASH;
    return H2_DASH;
  }
  // head to head: every meeting this season and last, newest first; the
  // summary from the header's away team ("BOS 1Q ATS 2-2 · 1Q Over 2-2 ·
  // BOS won the 1Q 4 of 4"). Records count only the games with a line.
  function h2Meet(G, k, meets) {
    var list = meets.filter(function(g) { return g.state === 'final' && lined(g, k) && (segRes(g, k) || {}).sc; });
    if (!list.length) return '<p class="tp-none">No meetings with ' + esc(segTag(k)) + ' lines since ' + esc(H2.label || 'last season') + '.</p>';
    var X = G.away, tag = k === '1i' ? '1st inning' : segTag(k), ms = tmMarkets(k);
    var withLine = function(m) { var mk = m === 'rfi' ? 'nrfi_yrfi' : m; return list.filter(function(g) { return (segOdds(g, k) || {})[mk]; }); };
    var sum = [];
    ms.forEach(function(p) {
      var gs = withLine(p.m), n = 0, x = 0, y = 0;
      if (!gs.length) return;
      if (p.m === 'ats') { var a = tmAgg(X, k, 'ats', 'all', gs); if (a.gp) sum.push(esc(tcode(X)) + ' ' + esc(tag) + ' ATS ' + h2Rec(a, 'ats')); }
      else if (p.m === 'total') { gs.forEach(function(g) { var r = segRes(g, k); if (r.tot === 'O') x++; else if (r.tot === 'U') y++; }); if (x + y) sum.push(esc(tag) + ' Over ' + x + '-' + y); }
      else if (p.m === 'btts') { gs.forEach(function(g) { var r = segRes(g, k); if (r.btts === 'Y') x++; else if (r.btts === 'N') y++; }); if (x + y) sum.push(esc(tag) + ' BTTS Yes ' + x + '-' + y); }
      else if (p.m === 'rfi') { gs.forEach(function(g) { var r = segRes(g, k); if (r.rfi === 'N') x++; else if (r.rfi === 'Y') y++; }); if (x + y) sum.push('NRFI ' + x + '-' + y); }
      else if (p.m === 'ml') { gs.forEach(function(g) { var b = tmBet(g, k, 'ml', X); if (b) { n++; if (b.r === 'W') x++; } }); if (n) sum.push(esc(tcode(X)) + ' won the ' + esc(tag) + ' ' + x + ' of ' + n); }
    });
    var head = '<tr><th>Date</th><th>Game</th><th class="num">' + esc(k === '1i' ? '1st' : segTag(k)) + '</th>' + ms.map(function(p) {
      return '<th class="tp-lc"><span class="tn-full">' + esc(tpName(p)) + '</span><span class="tn-short">' + esc(mktShort(p.k, p.m)) + '</span></th>';
    }).join('') + '<th class="num tp-fin">Final</th></tr>';
    var rows = list.slice().reverse().map(function(g) {
      var sc = segRes(g, k).sc, a = sc[0], h = sc[1];
      var segSc = a === h ? 'Tied ' + a + '-' + h : tcode(a > h ? g.away : g.home) + ' ' + Math.max(a, h) + '-' + Math.min(a, h);
      var fin = g.as != null && g.hs != null ? (g.as === g.hs ? 'Tied ' : tcode(g.as > g.hs ? g.away : g.home) + ' ') + Math.max(g.as, g.hs) + '-' + Math.min(g.as, g.hs) + (g.ot ? ' ' + esc(g.ot) : '') : '-';
      return '<tr><td class="tp-d">' + esc(h2LongDate(g, true)) + '</td><td>' + esc(tcode(g.away)) + ' @ ' + esc(tcode(g.home)) + '</td><td class="num">' + esc(segSc) + '</td>' +
        ms.map(function(p) { return '<td class="tp-lc"><div class="tp-res">' + h2MeetCell(g, k, p.m) + '</div></td>'; }).join('') + '<td class="num tp-fin">' + fin + '</td></tr>';
    }).join('');
    return (sum.length ? '<p class="tp-line">' + sum.join(' &middot; ') + '</p>' : '') +
      '<div class="st-card tp-card tp-log h2h-x"><table class="tp-table"><thead>' + head + '</thead><tbody>' + rows + '</tbody></table></div>';
  }
  function h2StreakText(m, kind, k) {
    var tag = D.sportType === 'baseball' ? (m === 'rfi' ? '' : 'F5 ') : seg(k).tag + ' ';
    if (m === 'ml') return tag + (kind === 'W' ? 'Win' : 'Loss');
    if (m === 'ats') return tag + atsWord() + ' ' + (kind === 'W' ? 'Win' : 'Loss');
    if (m === 'total') return tag + (kind === 'O' ? 'Over' : 'Under') + (D.sport === 'nhl' ? ' 1.5' : '');
    if (m === 'btts') return 'BTTS ' + (kind === 'Y' ? 'Yes' : 'No');
    return kind === 'Y' ? 'YRFI' : 'NRFI';
  }
  // current streaks (heat chips, 3+) and the last 5 in the segment's side market
  function h2Form(G, k) {
    var main = h2Main(k);
    return '<div class="h2h-2col">' + [G.away, G.home].map(function(slug) {
      var chips = [];
      D.segments.forEach(function(s) {
        var seqs = teamSeqs('9999-12-31', s.key), done = {};
        tmMarkets(s.key).forEach(function(p) {
          var m = p.m === 'ml3' ? 'ml' : p.m, st = !done[m] && HIT[m] ? streakOf(((seqs[slug] || {})[m]) || []) : null;
          done[m] = 1;
          if (st && st.n >= 3) chips.push({ n: st.n, html: '<div class="tp-chip"><span class="tp-cn ' + heatCls(st.n) + '">' + st.n + '</span><span class="tp-ct">' + lineAbbr(esc(h2StreakText(m, st.kind, s.key))) + ' &middot; ' + st.n + ' straight</span></div>' });
        });
      });
      chips.sort(function(a, b) { return b.n - a.n; });
      var last = h2Finals(slug).map(function(g) { return tmBet(g, k, main, slug); }).filter(Boolean).slice(-5);
      var cells = last.map(function(b) { return h2Cell(tmLetter(b.r, main), null, b.r === 'W' ? 'w' : b.r === 'L' ? 'n' : 'p'); }).join('');
      return '<div class="st-card tp-card"><div class="st-head"><h4>' + badge(slug, 20) + ' ' + esc(shortName(slug)) + '</h4></div>' +
        (chips.length ? '<div class="tp-chips">' + chips.map(function(c) { return c.html; }).join('') + '</div>' : '<p class="tp-none">No active streaks of 3 or more.</p>') +
        '<p class="tp-gl h2h-l5h">Last 5 &middot; ' + esc(tpName({ k: k, m: main })) + '</p>' +
        (cells ? '<div class="h2h-l5">' + cells + '</div>' : '<p class="tp-none">No graded games yet.</p>') + '</div>';
    }).join('') + '</div>';
  }
  // scoring in tonight's roles, and what the two averages add to vs the total
  function h2Scoring(G, k) {
    function avgs(slug, side) {
      var f = 0, a = 0, n = 0, i = side === 'home' ? 1 : 0;
      h2Finals(slug).forEach(function(g) { var r = segRes(g, k); if (g[side] !== slug || !r || !r.sc) return; f += r.sc[i]; a += r.sc[1 - i]; n++; });
      return n ? { f: f / n, a: a / n, n: n } : null;
    }
    var x = avgs(G.away, 'away'), y = avgs(G.home, 'home'), tag = k === '1i' ? '1st inning' : segTag(k);
    var row = function(slug, v, where) {
      return '<tr><th scope="row">' + badge(slug, 20) + ' ' + esc(tcode(slug)) + ' <span class="tp-hr2">' + where + '</span></th><td class="num">' + (v ? num1(v.f) : '-') + '</td><td class="num">' + (v ? num1(v.a) : '-') + '</td><td class="num">' + (v ? v.n : 0) + '</td></tr>';
    };
    var t = ((segOdds(G, k) || {}).total || {}).line;
    if (t == null && H2.og) t = ((((H2.og.best || {})[k] || {}).total) || {}).line;
    if (t == null && D.sport === 'nhl') t = 1.5;
    var line = x && y ? '<p class="tp-line">Their ' + esc(tag) + ' averages add to ' + num1(x.f + y.f) + (typeof t === 'number' ? ' vs the ' + num1(t) + ' total' : '') + '.</p>' : '';
    return line + '<div class="st-card tp-card h2h-x"><table class="tp-table"><thead><tr><th></th><th class="num">' + esc(tag) + ' ' + esc(scoreWord()) + ' for</th><th class="num">Allowed</th><th class="num">Games</th></tr></thead><tbody>' +
      row(G.away, x, 'on the road') + row(G.home, y, 'at home') + '</tbody></table></div>';
  }
  // the 3-5 strongest Situational splits tonight's game fits, both teams
  var H2_SPOTS_PER = 2;
  function h2Spots(G, k) {
    var e = sitEngine();
    if (!e || G.state !== 'pre' || !findGame(G.id)) return '';
    var out = [];
    [G.away, G.home].forEach(function(slug) {
      (e.markets || []).forEach(function(mk) {
        (e.spots(k, slug, G.id, mk.id) || []).forEach(function(x) { if (x.pct != null) out.push({ slug: slug, mk: mk, x: x }); });
      });
    });
    // the strongest spots, at most 2 per team and 2 per market (so both teams show)
    out.sort(function(a, b) { return Math.abs(b.x.pct - 0.5) - Math.abs(a.x.pct - 0.5); });
    var per = {};
    out = out.filter(function(o) {
      var t = 't:' + o.slug, m = 'm:' + o.mk.id;
      if ((per[t] || 0) >= H2_SPOTS_PER || (per[m] || 0) >= H2_SPOTS_PER) return false;
      per[t] = (per[t] || 0) + 1; per[m] = (per[m] || 0) + 1;
      return true;
    });
    if (!out.length) return '<p class="tp-none">No situational edges for tonight&rsquo;s spot.</p>';
    return '<div class="st-card tp-card h2h-x"><table class="tp-table"><thead><tr><th>Team</th><th>Spot</th><th>Market</th><th class="num">Rate</th></tr></thead><tbody>' + out.map(function(o) {
      return '<tr><td>' + badge(o.slug, 20) + ' ' + esc(tcode(o.slug)) + '</td><td>' + esc(o.x.label) + '</td><td>' + esc(segTag(k) + ' ' + o.mk.label) + ' <span class="tp-hr2">' + esc(o.mk.pctHead) + '</span></td>' +
        '<td class="num">' + tmPct(o.x.pct) + ' <span class="tp-hr2">(' + esc(o.x.rec) + ')</span></td></tr>';
    }).join('') + '</tbody></table></div>';
  }
  function h2Preview(G) {
    var days = (H2.data || {}).previewDays || [], d = h2Day(G);
    var hit = days.indexOf(d) !== -1 ? d : null;
    if (!hit && D.schedule === 'week' && G.wk) hit = days.filter(function(x) { return x <= d && (D.weeks || []).some(function(w) { return w.key === G.wk && x >= w.start; }); }).pop() || null;
    return hit ? '<div class="fr-links"><a class="fr-more" href="' + ROOT + SPORT_SLUG + '/preview/' + hit + '/">Read the ' + esc(D.label) + ' Preview &rarr;</a></div>' : '';
  }
  function renderH2H() {
    var A = app.getAttribute('data-a'), B = app.getAttribute('data-b');
    try { var p = JSON.parse((document.getElementById('h2hPrev') || {}).textContent || '{}'); H2.label = p.label || ''; H2.prev = p.games || []; } catch (e) { H2.prev = []; }
    var cur = teamGames(A).filter(function(g) { return g.away === B || g.home === B; });
    var meets = H2.prev.slice().sort(function(a, b) { return (a.start || '') < (b.start || '') ? -1 : 1; }).concat(cur);
    var next = cur.filter(function(g) { return g.state === 'pre' || g.state === 'in'; })[0];
    var done = meets.filter(function(g) { return g.state === 'final'; });
    var G = next || done[done.length - 1];
    if (!G) return;   // never met: the page's own text stays
    var which = next ? 'next' : 'last';
    var segBar = function(id) { return segToggle(id, h2K(), 'data-h2-seg'); };
    function drawSeg() {
      var k = h2K();
      document.getElementById('h2SideBox').innerHTML = h2Side(G, k);
      document.getElementById('h2MeetBox').innerHTML = h2Meet(G, k, meets);
      document.getElementById('h2FormBox').innerHTML = h2Form(G, k);
      document.getElementById('h2ScoreBox').innerHTML = h2Scoring(G, k);
      var sp = document.getElementById('h2SpotBox');
      if (sp) sp.innerHTML = h2Spots(G, k);
      var gb = document.getElementById('h2GoalieBox');
      if (gb) { gb.innerHTML = h2Goalies(G); document.getElementById('h2GoalieBar').innerHTML = h2GoalieBar(); }
      app.querySelectorAll('[data-h2-seg]').forEach(function(b) { b.setAttribute('aria-pressed', String(b.getAttribute('data-h2-seg') === k)); });
    }
    var spots = splitReg() && G.state === 'pre' && findGame(G.id);
    app.innerHTML = h2Header(G, which) +
      '<div id="h2Over">' + tmSection(G.state === 'pre' ? 'Best lines now' : 'Closing lines and result', '<div id="h2LinesBox">' + h2Lines(G) + '</div>') +
      (G.state === 'pre' ? tmSection('The angle', '<div id="h2AngleBox"><p class="tp-none">Loading&hellip;</p></div>') : '') +
      '<div hidden data-h2h-soon="full-run"></div><div hidden data-h2h-soon="due-factor"></div>' +
      tmSection('Side by side', '<div id="h2SideBox"></div>', null, segBar('h2Seg1')) + '</div>' +
      '<div id="h2Meet">' + tmSection('Head to head', '<div id="h2MeetBox"></div>', null, segBar('h2Seg2')) + '</div>' +
      '<div id="h2Trends">' + tmSection('Streaks and last 5', '<div id="h2FormBox"></div>', null, segBar('h2Seg3')) +
      tmSection('Scoring by segment', '<div id="h2ScoreBox"></div>', null, segBar('h2Seg4')) +
      (spots ? tmSection('Situational spots', '<div id="h2SpotBox"></div>', null, segBar('h2Seg5')) : '') + '</div>' +
      '<div hidden data-h2h-soon="injuries"></div>' +
      (hasStarters() ? '<div id="h2Goalies">' + tmSection(D.sportType === 'baseball' ? 'Pitchers' : 'Goalies', '<div id="h2GoalieBox"></div>', null, '<div id="h2GoalieBar">' + h2GoalieBar() + '</div>') + '</div>' : '') +
      '<div id="h2Odds">' + tmSection('Odds', '<div id="h2OddsBox"><p class="tp-none">Loading&hellip;</p></div>') + '</div>' +
      '<div id="h2PrevBox"></div>';
    app.addEventListener('click', function(e) {
      var b = e.target.closest('[data-h2-seg]');
      if (b) { H2.k = b.getAttribute('data-h2-seg'); drawSeg(); }
      var gk = e.target.closest('[data-h2-gk]');
      if (gk) { H2.gk = gk.getAttribute('data-h2-gk'); drawSeg(); }
    });
    drawSeg();
    wireTips(app);
    var day = h2Day(G);
    Promise.all([fetch(dataUrl(SPORT_SLUG + '/odds.json')).then(function(r) { return r.ok ? r.json() : {}; }).catch(function() { return {}; }),
                 fetch(dataUrl(SPORT_SLUG + '/odds/' + day + '.json')).then(function(r) { return r.ok ? r.json() : { games: [] }; }).catch(function() { return { games: [] }; }),
                 fetch(dataUrl(SPORT_SLUG + '/h2h.json')).then(function(r) { return r.ok ? r.json() : {}; }).catch(function() { return {}; })]).then(function(x) {
      H2.sources = x[0].sources || {};
      H2.og = (x[1].games || []).filter(function(o) { return o.away === G.away && o.home === G.home; })[0] || null;
      H2.data = x[2] || {};
      if (G.state === 'pre') document.getElementById('h2LinesBox').innerHTML = h2Lines(G);
      var ab = document.getElementById('h2AngleBox');
      if (ab) ab.innerHTML = h2Angle(G);
      document.getElementById('h2PrevBox').innerHTML = h2Preview(G);
      drawSeg();   // the scoring line's total, from the best line
      // a change in the Books picker redraws the best lines above too
      if (H2.og) renderOdds({ box: document.getElementById('h2OddsBox'), day: day, away: G.away, home: G.home, onBooks: function() {
        var b = document.getElementById('h2Best');
        if (b) b.innerHTML = h2BestBlocks(G);
      } });
      else document.getElementById('h2OddsBox').innerHTML = '<p class="tp-none">Lines not posted yet.</p>';
    });
  }

  // ---------------------------------------------------------------- Due Factor
  // /{sport}/due-factor/ from {slug}/due.json (scripts/due_factor.py). A
  // market's counts are [side A, side B, tie / push] per day; every rate is
  // side A's share of A + B. Controls: View, Season, segment, market.
  var DUE = null, DF = { view: null, s: 0, seg: null, m: null, month: null, wk: 5 };
  var DF_TINT = { win: 'df-win', dim: 'df-dim', warm: 'df-warm', cool: 'df-cool' };
  var DF_MONTHS = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'];
  var DF_DAYS = 5, DF_WEEKS = 5;   // Daily: the last 5 game days (guest 1 open, free 2, Premium all); Weekly: 5, then More (Chris, Dec 7)
  function dfAdd(t, c) { if (c) { t[0] += c[0]; t[1] += c[1]; t[2] += c[2]; } return t; }
  function dfSum(days, keys) { var t = [0, 0, 0]; keys.forEach(function(k) { dfAdd(t, days[k]); }); return t; }
  function dfRate(c) { return c && c[0] + c[1] ? Math.round(100 * c[0] / (c[0] + c[1])) : null; }
  function dfRec(c) { return c[0] + '-' + c[1] + (c[2] ? '-' + c[2] : ''); }
  function dfShift(day, n) { return new Date(Date.parse(day + 'T12:00:00Z') + n * 864e5).toISOString().slice(0, 10); }
  function dfDow(day) { return new Date(day + 'T12:00:00Z').getUTCDay(); }
  function dfShort(day) { return new Date(day + 'T12:00:00Z').toLocaleDateString('en-US', { month: 'short', day: 'numeric', timeZone: 'UTC' }); }
  function dfDayLabel(day) { return new Date(day + 'T12:00:00Z').toLocaleDateString('en-US', { weekday: 'short', month: 'short', day: 'numeric', timeZone: 'UTC' }); }
  // the market's days with a graded game, in order
  function dfGameDays(days) { return Object.keys(days).filter(function(k) { var c = days[k]; return c[0] + c[1] + c[2] > 0; }).sort(); }
  // the tint of side A's rate against the season's: 10+ pts over = side A's, 10+ under = side B's
  function dfTint(p, base, m) { return p == null || base == null ? '' : p - base >= 10 ? DF_TINT[m.ta] : base - p >= 10 ? DF_TINT[m.tb] : ''; }
  // the side that won the day (the calendar): A's tint, B's, or '' when even
  function dfDayTint(c, m) { return !c || c[0] === c[1] ? '' : DF_TINT[c[0] > c[1] ? m.ta : m.tb]; }
  // Daily: the last 10 game days, newest first, and their total
  function dfDaily(days) {
    var rows = dfGameDays(days).slice(-DF_DAYS).reverse().map(function(k) { return { key: k, label: dfDayLabel(k), s: dfShort(k), c: days[k] }; });
    return { rows: rows, total: rows.reduce(function(t, r) { return dfAdd(t, r.c); }, [0, 0, 0]) };
  }
  // Weekly: football's game weeks, else Mon-Sun ET weeks, newest first, and the season total
  function dfWeekly(days, weeks) {
    var list = weeks ? weeks.map(function(w) { return { key: w[0], label: w[1], days: w[2] }; }) : [];
    if (!weeks) {
      var by = {};
      dfGameDays(days).forEach(function(k) { var mon = dfShift(k, -((dfDow(k) + 6) % 7)); (by[mon] = by[mon] || []).push(k); });
      list = Object.keys(by).sort().map(function(mon) {
        var sun = dfShift(mon, 6), a = dfShort(mon), b = dfShort(sun);
        function md(d) { return +d.slice(5, 7) + '/' + +d.slice(8, 10); }
        var same = a.slice(0, 3) === b.slice(0, 3), label = a + '-' + (same ? b.slice(4) : b);
        return { key: mon, label: label, s: same ? label : md(mon) + '-' + md(sun), days: by[mon] };   // phones: "10/26-11/1" across months
      });
    }
    var rows = list.map(function(w) { return { key: w.key, label: w.label, s: w.s, c: dfSum(days, w.days) }; }).filter(function(r) { return r.c[0] + r.c[1] + r.c[2]; }).reverse();
    return { rows: rows, total: dfSum(days, Object.keys(days)) };
  }
  // the season's months 'YYYY-MM', first game month to last
  function dfMonths(s) {
    var out = [], y = +s.first.slice(0, 4), mo = +s.first.slice(5, 7), end = s.last.slice(0, 7);
    for (;;) { var k = y + '-' + (mo < 10 ? '0' : '') + mo; out.push(k); if (k >= end) break; if (++mo > 12) { mo = 1; y++; } }
    return out;
  }
  // Monthly: the Sun-Sat grid of `ym`; each cell {day, c, state: 'games' | 'none' | 'future' | 'today' | 'pad', post}
  function dfMonth(days, ym, today, post) {
    var first = ym + '-01', cells = [], d = first, lead = dfDow(first), i;
    for (i = 0; i < lead; i++) cells.push({ state: 'pad' });
    while (d.slice(0, 7) === ym) {
      var c = days[d] && days[d][0] + days[d][1] + days[d][2] ? days[d] : null;
      cells.push({ day: d, c: c, post: (post || []).indexOf(d) !== -1,
                   state: today && d === today ? 'today' : today && d > today ? 'future' : c ? 'games' : 'none' });
      d = dfShift(d, 1);
    }
    while (cells.length % 7) cells.push({ state: 'pad' });
    return cells;
  }
  // the legend's words for a day won by side A / side B
  function dfWins(side) {
    return { Over: 'More Overs', Under: 'More Unders', Yes: 'More Yes', No: 'More No', NRFI: 'More NRFIs', YRFI: 'More YRFIs',
             Home: 'Home wins', Away: 'Away wins', Fav: 'Favorites', Dog: 'Dogs', Tie: 'More ties', 'No tie': 'No ties',
             OT: 'More OT', 'OT / SO': 'More OT / SO', Regulation: 'Regulation' }[side] || side;
  }
  // the summary line: [period]: [side A] [record] [%] · Season [record] [%] (early season: vs last season [%]) · [+/- pts]
  function dfSummary(o) {
    var p = dfRate(o.c), parts = [o.period + ': ' + o.side + ' ' + dfRec(o.c) + (p == null ? '' : ' ' + p + '%')];
    parts.push(o.prevRate != null ? 'vs last season ' + o.prevRate + '%' : 'Season ' + dfRec(o.season) + (dfRate(o.season) == null ? '' : ' ' + dfRate(o.season) + '%'));
    var base = o.prevRate != null ? o.prevRate : dfRate(o.season);
    if (o.c[0] + o.c[1] < 15) parts.push('Small sample');
    else if (p != null && base != null) parts.push((p - base > 0 ? '+' : '') + (p - base) + ' pts');
    return parts.join(' · ');
  }
  // the view's period: its days and label
  function dfPeriod(view, s, days, today, ym) {
    var end = today && s.cur ? today : s.last;
    if (view === 'monthly') return { label: DF_MONTHS[+ym.slice(5, 7) - 1] + (s.cur ? '' : ' (final)'), keys: Object.keys(days).filter(function(k) { return k.slice(0, 7) === ym; }) };
    if (view === 'daily') return { label: 'Last 7 days', keys: Array.apply(null, Array(7)).map(function(_, i) { return dfShift(end, -i); }) };
    if (s.weeks) return { label: 'Last 3 weeks', keys: [].concat.apply([], s.weeks.slice(-3).map(function(w) { return w[2]; })) };
    var mon = dfShift(end, -((dfDow(end) + 6) % 7));
    return { label: 'This week', keys: Array.apply(null, Array(7)).map(function(_, i) { return dfShift(mon, i); }) };
  }
  // NFL / NCAAF: Weekly only
  function dfViews(weekly) { return weekly ? [{ k: 'weekly', label: 'Weekly' }] : [{ k: 'daily', label: 'Daily' }, { k: 'weekly', label: 'Weekly' }, { k: 'monthly', label: 'Monthly' }]; }
  // the calendar opens on this month in season, else on the season's last month with games
  function dfDefaultMonth(s, today) { var m = dfMonths(s); return s.cur && m.indexOf(today.slice(0, 7)) !== -1 ? today.slice(0, 7) : m[m.length - 1]; }
  function dfSegOf(k) { return DUE.segs.filter(function(x) { return x.k === k; })[0]; }
  // the segmented bar: every option the same width
  function dfBar(name, attr, opts, cur, extra) {
    // the standard pills (Chris, Nov 27: no wide boxed bars anywhere)
    return '<div class="seg-toggle tr-frow' + (extra || '') + '" role="group" aria-label="' + name + '">' + opts.map(function(o) {
      return '<button type="button" class="seg-btn' + (o.fr ? ' fr-pill' : '') + '" ' + attr + '="' + esc(o.k) + '" aria-pressed="' + (o.k === cur) + '">' + (o.fr && premiumLocked('fullRun') ? FR_LOCK : '') +
        (o.s && o.s !== o.label ? '<span class="tn-full">' + esc(o.label) + '</span><span class="tn-short">' + esc(o.s) + '</span>' : esc(o.label)) + '</button>';
    }).join('') + '</div>';
  }

  // the third number: NHL / MLB moneyline ties, else pushes; a column only when some row has one
  function dfTieWord(m) { return /_ml$/.test(m.id) && (DUE.sport === 'nhl' || DUE.sport === 'mlb') ? 'Tie' : 'Push'; }
  // the visitor's state (assets/access.js): guest, free or premium
  function dfState() { try { return window.RTYBAccess && RTYBAccess.getState ? RTYBAccess.getState() : 'premium'; } catch (e) { return 'premium'; } }
  function dfTable(first, m, data, totalLabel, base, o) {
    o = o || {};
    var ties = data.rows.concat([{ c: data.total }]).some(function(r) { return r.c[2]; });
    // phones: the short label ("Nov 25", "Last 10") so nothing is cut off
    function row(label, c, cls, short) {
      var p = dfRate(c);
      return '<tr' + (cls ? ' class="' + cls + '"' : '') + '><th scope="row">' + (short && short !== label ? '<span class="tn-full">' + esc(label) + '</span><span class="tn-short">' + esc(short) + '</span>' : esc(label)) + '</th><td class="df2-n">' + (c[0] + c[1] + c[2]) + '</td>' +
        '<td class="df2-n">' + c[0] + '</td><td class="df2-n">' + c[1] + '</td>' + (ties ? '<td class="df2-n">' + c[2] + '</td>' : '') +
        '<td><span class="df-c ' + dfTint(p, base, m) + '">' + (p == null ? '-' : p + '%') + '</span></td></tr>';
    }
    var open = o.open == null ? data.rows.length : o.open, shown = o.shown == null ? data.rows.length : o.shown;
    var rows = data.rows.slice(0, shown), free = rows.slice(0, open), shut = rows.slice(open);
    var body = free.map(function(r) { return row(r.label, r.c, '', r.s); }).join('') +
      (shut.length ? shut.map(function(r) { return row(r.label, r.c, 'df2-shut', r.s); }).join('') : '') +
      (shut.length || o.noTotal ? '' : row(totalLabel, data.total, 'df-total', totalLabel.replace(/ days$/, '')));
    var head = '<tr><th scope="col">' + first + '</th><th scope="col">GP</th><th scope="col">' + esc(m.a) + '</th><th scope="col">' + esc(m.b) + '</th>' +
      (ties ? '<th scope="col">' + dfTieWord(m) + '</th>' : '') + '<th scope="col"><span class="tn-full">' + esc(m.a) + ' %</span><span class="tn-short">%</span></th></tr>';
    var lock = '';
    if (shut.length) {
      var guest = o.state === 'guest';
      lock = '<div class="df2-lock"><a class="pm-unlock" href="' + ROOT + (guest ? 'register/' : 'pricing/') + '">' +
        (guest ? 'Sign up free to see another day, or go Premium for all ' + DF_DAYS : 'Go Premium for all ' + DF_DAYS + ' days') + '</a></div>';
    }
    var more = data.rows.length > shown ? '<div class="df2-more-row"><button type="button" class="seg-btn df2-more" data-df-more>More</button></div>' : '';
    return '<table class="df-table df2-table' + (ties ? ' df2-ties' : '') + '"><thead>' + head + '</thead><tbody>' + body + '</tbody></table>' + lock + more;
  }
  // the right rail (Chris, Dec 7): the season's best day, week and month for each side
  function dfBest(list, m, min) {
    var ok = list.filter(function(x) { return x.c[0] + x.c[1] >= min; });
    if (!ok.length) return null;
    function rate(x) { return x.c[0] / (x.c[0] + x.c[1]); }
    var a = ok.slice().sort(function(x, y) { return rate(y) - rate(x) || (y.c[0] - x.c[0]); })[0];
    var b = ok.slice().sort(function(x, y) { return rate(x) - rate(y) || (y.c[1] - x.c[1]); })[0];
    return { a: a, b: b };
  }
  function dfRail(s, m, days) {
    var gd = dfGameDays(days);
    var dayList = gd.map(function(k) { return { label: dfDayLabel(k), c: days[k] }; });
    var weeks = dfWeekly(days, s.weeks).rows.map(function(r) { return { label: r.label, c: r.c }; });
    var mon = {};
    gd.forEach(function(k) { dfAdd(mon[k.slice(0, 7)] = mon[k.slice(0, 7)] || [0, 0, 0], days[k]); });
    var months = Object.keys(mon).map(function(k) { return { label: DF_MONTHS[+k.slice(5, 7) - 1], c: mon[k] }; });
    function line(side, x, mine) {
      if (!x) return '';
      var c = mine ? [x.c[0], x.c[1]] : [x.c[1], x.c[0]], p = Math.round(100 * c[0] / (c[0] + c[1]));
      return '<li><span class="df2-rl-s">' + esc(side) + '</span><span class="df2-rl-w">' + esc(x.label) + '</span><span class="df2-rl-v">' + p + '% <span class="tll-sub">(' + c[0] + '-' + c[1] + ')</span></span></li>';
    }
    function card(title, list, min) {
      var b = dfBest(list, m, min);
      if (!b) return '';
      return '<div class="st-card df2-rl"><div class="st-head"><h4>' + esc(title) + '</h4></div><ul class="df2-rl-list">' +
        line(dfWins(m.a), b.a, true) + line(dfWins(m.b), b.b, false) + '</ul></div>';
    }
    // by weekday (daily sports): side A's rate each day of the week
    var dow = '';
    if (!DUE.weekly) {
      var by = [[0, 0, 0], [0, 0, 0], [0, 0, 0], [0, 0, 0], [0, 0, 0], [0, 0, 0], [0, 0, 0]];
      gd.forEach(function(k) { dfAdd(by[dfDow(k)], days[k]); });
      var order = [1, 2, 3, 4, 5, 6, 0], names = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'];
      var base = dfRate(dfSum(days, gd));
      dow = '<div class="st-card df2-rl"><div class="st-head"><h4>' + esc(m.a) + ' % by weekday</h4></div><ul class="df2-rl-list">' + order.map(function(i) {
        var c = by[i], p = dfRate(c);
        return c[0] + c[1] ? '<li class="df2-rl-d"><span class="df2-rl-w">' + names[i] + '</span><span class="df2-rl-v"><span class="df-c df2-rl-c ' + dfTint(p, base, m) + '">' + p + '%</span> <span class="tll-sub">(' + c[0] + '-' + c[1] + ')</span></span></li>' : '';
      }).join('') + '</ul></div>';
    }
    // the lean now (Chris, Dec 7: rail ideas): the current run of days (football: weeks) one side won,
    // this week against the season, today's games, the hottest 7-day stretch
    var units = DUE.weekly ? weeks.slice().reverse() : dayList, unit = DUE.weekly ? 'week' : 'day';
    var run = 0, runSide = null;
    for (var i = units.length - 1; i >= 0; i--) {
      var c0 = units[i].c, w = c0[0] > c0[1] ? 'a' : c0[1] > c0[0] ? 'b' : null;
      if (!w || (runSide && w !== runSide)) break;
      runSide = w; run++;
    }
    var seasonC = dfSum(days, gd), sp = dfRate(seasonC), now = '';
    if (run >= 2) {
      now += '<li class="df2-rl-d"><span class="df2-rl-w">' + esc(dfWins(runSide === 'a' ? m.a : m.b)) + ' ' + run + ' ' + unit + 's in a row</span>' +
        '<span class="df2-rl-v"><span class="sk-len ' + heatCls(run) + '">' + run + '</span></span></li>';
    } else if (units.length) {
      now += '<li class="df2-rl-d"><span class="df2-rl-w">No run of 2+ ' + unit + 's right now</span><span class="df2-rl-v">-</span></li>';
    }
    var wk = dfWeekly(days, s.weeks).rows[0];
    if (wk && sp != null) {
      var wp = dfRate(wk.c), diff = wp == null ? null : wp - sp;
      now += '<li class="df2-rl-d"><span class="df2-rl-w">' + (s.cur ? 'This week' : 'Last week') + ' (' + esc(wk.label) + ')</span><span class="df2-rl-v">' +
        (wp == null ? '-' : '<span class="df-c df2-rl-c ' + dfTint(wp, sp, m) + '">' + wp + '%</span> <span class="tll-sub">' + (diff > 0 ? '+' : '') + diff + ' pts</span>') + '</span></li>';
      now += '<li class="df2-rl-d"><span class="df2-rl-w">Season</span><span class="df2-rl-v">' + sp + '% <span class="tll-sub">(' + dfRec(seasonC) + ')</span></span></li>';
    }
    var lean = now ? '<div class="st-card df2-rl"><div class="st-head"><h4>' + esc(m.a) + ' / ' + esc(m.b) + ' right now</h4></div><ul class="df2-rl-list">' + now + '</ul>' +
      (s.cur ? '<a class="fr-more df2-rl-go" href="' + ROOT + DUE.matchups + '">' + (DUE.weekly ? 'This week&rsquo;s matchups' : 'Today&rsquo;s matchups') + ' &rarr;</a>' : '') + '</div>' : '';
    // the hottest 7-day stretch for each side (daily sports)
    var hot = '';
    if (!DUE.weekly && gd.length) {
      var wins = [];
      gd.forEach(function(k) {
        var end = dfShift(k, 6), c = [0, 0, 0];
        gd.forEach(function(j) { if (j >= k && j <= end) dfAdd(c, days[j]); });
        var a0 = dfShort(k), b0 = dfShort(end);
        wins.push({ label: a0 + '-' + (a0.slice(0, 3) === b0.slice(0, 3) ? b0.slice(4) : b0), c: c });
      });
      hot = card('Hottest 7-day stretch', wins, 10);
    }
    var out = lean + (DUE.weekly ? '' : card('Best day', dayList, 4)) + card('Best week', weeks, 10) + card('Best month', months, 20) + hot + dow;
    return out ? '<aside class="df2-rail">' + out + '</aside>' : '';
  }
  function dfCalendar(s, seg, m, days, ym, today) {
    var months = dfMonths(s), i = months.indexOf(ym), mu = ROOT + DUE.matchups, post = false;
    var cells = dfMonth(days, ym, s.cur ? today : null, s.post).map(function(x) {
      if (x.state === 'pad') return '<div class="df2-day df2-pad" aria-hidden="true"></div>';
      var n = '<span class="df2-dn">' + (+x.day.slice(8)) + '</span>' + (x.post ? '<span class="df2-post" title="Postseason"></span>' : '');
      post = post || x.post;
      if (x.state === 'future') return '<div class="df2-day df2-future">' + n + '</div>';
      if (x.state === 'none') return '<div class="df2-day df2-none">' + n + '<span class="df2-rec">-</span></div>';
      var c = x.c, rec = c ? '<span class="df2-rec">' + dfRec(c) + '</span>' + (dfRate(c) == null ? '' : '<span class="df2-pct">' + dfRate(c) + '%</span>') : '';
      if (x.state === 'today') return '<a class="df2-day df2-today ' + dfDayTint(c, m) + '" href="' + mu + '">' + n + rec +
        '<span class="df2-tl"><span class="df2-wide">Today &middot; Matchups &rarr;</span><span class="df2-narrow">today</span></span></a>';
      return '<a class="df2-day ' + dfDayTint(c, m) + '" href="' + mu + '?date=' + x.day + '" aria-label="' + esc(dfDayLabel(x.day) + ': ' + m.a + ' ' + dfRec(c)) + '">' + n + rec + '<span class="df2-go">Matchups &rarr;</span></a>';
    }).join('');
    var y = ym.slice(0, 4), name = DF_MONTHS[+ym.slice(5, 7) - 1] + ' ' + y;
    return '<div class="df2-cal-head"><button type="button" class="df2-nav" data-df-month="' + (months[i - 1] || '') + '"' + (i > 0 ? '' : ' disabled') + ' aria-label="Previous month">&lsaquo;</button>' +
      '<span class="df2-month">' + name + '</span><button type="button" class="df2-nav" data-df-month="' + (months[i + 1] || '') + '"' + (i < months.length - 1 ? '' : ' disabled') + ' aria-label="Next month">&rsaquo;</button></div>' +
      '<div class="df2-grid">' + ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'].map(function(d) { return '<span class="df2-dow">' + d + '</span>'; }).join('') + cells + '</div>' +
      '<div class="df2-legend"><span><i class="df2-sw ' + DF_TINT[m.ta] + '"></i>' + dfWins(m.a) + '</span><span><i class="df2-sw ' + DF_TINT[m.tb] + '"></i>' + dfWins(m.b) + '</span>' +
      '<span><i class="df2-sw"></i>Even</span>' + (post ? '<span><i class="df2-post"></i>Postseason</span>' : '') + '<span class="df2-hint">Click a day for that day&rsquo;s matchups</span></div>';
  }
  // the Trends pills (small, left-aligned; phones scroll sideways, short labels)
  var DF_SEG_SHORT = {};   // phones show the full segment names too (Chris, Nov 27)
  function dfPills(name, attr, opts, cur) {
    return '<div class="seg-toggle tr-frow" role="group" aria-label="' + name + '">' + opts.map(function(o) {
      return '<button type="button" class="seg-btn" ' + attr + '="' + esc(o.k) + '" aria-pressed="' + (o.k === cur) + '">' +
        (o.s && o.s !== o.label ? '<span class="tn-full">' + esc(o.label) + '</span><span class="tn-short">' + esc(o.s) + '</span>' : esc(o.label)) + '</button>';
    }).join('') + '</div>';
  }
  // Market pills (Chris, Dec 7: shorter): ATS · ML · O/U · BTTS..., then Home / Away · Fav / Dog for ATS and ML
  // the Due Factor page has due.json (DUE), not always data.json (D)
  function dfSport() { return (D && D.sport) || (DUE && DUE.sport) || (document.body.getAttribute('data-sport-slug') === 'college-baseball' ? 'ncaabase' : ''); }
  function dfGroup(id) { return id.replace(/^(home|fav)_/, ''); }
  function dfGroups(seg) {
    var out = [], seen = {};
    seg.m.forEach(function(x) {
      var g = dfGroup(x.id);
      if (!seen[g]) { seen[g] = { k: g, label: { ats: dfSport() === 'mlb' || dfSport() === 'ncaabase' ? 'RL' : 'ATS', ml: 'ML', ou: 'O/U' }[g] || x.label, m: [] }; out.push(seen[g]); }
      seen[g].m.push(x);
    });
    if (dfSport() === 'ncaabase') {   // ML · O/U · RL (Chris, Dec 7)
      var rank = { ml: 0, ou: 1, ats: 2 };
      out.sort(function(a, b) { return (rank[a.k] == null ? 9 : rank[a.k]) - (rank[b.k] == null ? 9 : rank[b.k]); });
    }
    return out;
  }
  function drawDue() {
    var s = DUE.seasons[DF.s], seg = dfSegOf(DF.seg), m = seg.m.filter(function(x) { return x.id === DF.m; })[0] || seg.m[0];
    DF.m = m.id;
    var cm = s.c[seg.k][m.id], days = cm.d, today = todayET(), months = dfMonths(s);
    if (!DF.month || months.indexOf(DF.month) === -1) DF.month = dfDefaultMonth(s, today);
    var per = dfPeriod(DF.view, s, days, today, DF.month), seasonC = dfSum(days, Object.keys(days));
    // early season: this season's rate waits for 100 graded games; until then, last season's
    var prev = DUE.seasons[DF.s + 1], prevRate = null;
    if (s.cur && seasonC[0] + seasonC[1] < 100 && prev) { var pc = prev.c[seg.k] && prev.c[seg.k][m.id]; prevRate = pc ? dfRate(dfSum(pc.d, Object.keys(pc.d))) : null; }
    var base = prevRate != null ? prevRate : dfRate(seasonC);
    var views = dfViews(DUE.weekly);
    var st = dfState(), open = st === 'guest' ? 1 : st === 'free' ? 2 : DF_DAYS;
    var body = DF.view === 'daily' ? dfTable('Day', m, dfDaily(days), 'Last ' + DF_DAYS + ' days', base, { open: open, state: st })
      : DF.view === 'weekly' ? dfTable('Week', m, dfWeekly(days, s.weeks), 'Season', base, { shown: DF.wk })
      : dfCalendar(s, seg, m, days, DF.month, today);
    var title = { daily: 'Day by day', weekly: 'Week by week', monthly: 'Calendar' }[DF.view];
    var card = '<div class="st-card df2-card' + (seg.fr ? ' df2-fr' : '') + '"><div class="st-head"><h4>' + esc(seg.label + ' · ' + m.label + ' · ' + title) +
      '' + '</h4></div>' +
      (seg.fr && premiumLocked('fullRun') ? '<div class="pm-blur" aria-hidden="true">' + body + '</div><a class="pm-unlock" href="' + ROOT + '#premium">Unlock with Premium</a>' : body) + '</div>';
    var grp = dfGroups(seg), g = grp.filter(function(x) { return x.k === dfGroup(m.id); })[0];
    var sides = g.m.length > 1 ? dfPills('Side', 'data-df-m', g.m.map(function(x) { return { k: x.id, label: x.a + ' / ' + x.b }; }), m.id) : '';
    var rail = dfRail(s, m, days);
    app.innerHTML = '<div class="tr-filters df-ctrl">' +
      dfPills('Segment', 'data-df-seg', DUE.segs.map(function(x) { return { k: x.k, label: x.k === 'game' ? 'Game' : x.label, s: DF_SEG_SHORT[x.label] }; }), seg.k) +
      '<div class="df2-mrow">' + dfPills('Market', 'data-df-g', grp.map(function(x) { return { k: x.k, label: x.label }; }), g.k) + sides + '</div>' +
      (views.length > 1 ? dfPills('View', 'data-df-view', views, DF.view) : '') +
      dfPills('Season', 'data-df-season', DUE.seasons.map(function(x, i) { return { k: String(i), label: x.label }; }), String(DF.s)) + '</div>' +
      (seasonC[0] + seasonC[1] + seasonC[2] ? '' : '<p class="df2-sum">No ' + esc(s.label) + ' games with a line for this market</p>') +
      (cm.ro ? '<p class="df2-ro">Results only: no lines for this market</p>' : '') + '<div class="df2-layout' + (rail ? ' df2-has-rail' : '') + '"><div class="df2-main">' + card + '</div>' + rail + '</div>';
  }
  function renderDue() {
    DF.view = DUE.weekly ? 'weekly' : 'daily';
    DF.seg = DUE.segs[0].k;
    DF.m = DUE.segs[0].m[0].id;
    app.addEventListener('click', function(e) {
      var b = e.target.closest('[data-df-view],[data-df-season],[data-df-seg],[data-df-m],[data-df-g],[data-df-month],[data-df-more]');
      if (!b || b.disabled) return;
      if (b.hasAttribute('data-df-more')) DF.wk += DF_WEEKS;
      else if (b.hasAttribute('data-df-g')) {   // a market group: its first side (Home / Away)
        var gk = b.getAttribute('data-df-g'), seg0 = dfSegOf(DF.seg);
        DF.m = (seg0.m.filter(function(x) { return dfGroup(x.id) === gk; })[0] || seg0.m[0]).id;
      }
      else if (b.hasAttribute('data-df-view')) { DF.view = b.getAttribute('data-df-view'); DF.wk = DF_WEEKS; }
      else if (b.hasAttribute('data-df-season')) { DF.s = +b.getAttribute('data-df-season'); DF.month = null; }
      else if (b.hasAttribute('data-df-seg')) DF.seg = b.getAttribute('data-df-seg');
      else if (b.hasAttribute('data-df-m')) DF.m = b.getAttribute('data-df-m');
      else DF.month = b.getAttribute('data-df-month');
      drawDue();
    });
    document.addEventListener('rtyb-access', function() { drawDue(); });
    drawDue();
  }

  // ------------------------------------------------------------- Streaks
  // /{sport}/streaks/ (scripts/streaks.py writes {slug}/streaks.json):
  // "{Sport} Streaks for {day}" (football: the week), Top Streak of the Day,
  // Streaks to Watch: the Segment · Market · Home / Away pills (one segment
  // and one market always picked, Home / Away defaults to All), In Play Today
  // and Still Running (each All / Up Next), then Records (this season / last)
  // for the picked segment's markets. No Run's Over (Chris, Nov 27).
  // /streaks/ (data-multi on #sportApp) shows the same below its own heading,
  // Top Streak and sport pills, one sport at a time (rtybStreaksSport).
  // mode: All (every segment and market, longest first, SK_ALL_FIRST rows then
  // SK_ALL_STEP more per "Show more") or Segment (the Segment · Market · Home /
  // Away rows); Chris, Nov 29
  var SK_ALL_FIRST = 1000, SK_ALL_STEP = 1000;   // all drawn: the shared pager (assets/access.js) shows 3, then More / Less (Chris, Dec 2)
  function skFresh() { return { mode: 'all', seg: null, m: null, v: 'all', rs: 0, rmode: 'all', rseg: null, rm: null, rv: 'all', rsort: 'long', more: false, watchMore: false, sort: 'all', wsort: 'all', wn: SK_ALL_FIRST, rn: SK_ALL_FIRST, recn: SK_ALL_FIRST }; }
  var SK = null, SKF = skFresh(), SK_ODDS = {};
  var SK_SHOWN = 30;   // Still Running rows before "Show more"
  var SK_MULTI = app.hasAttribute('data-multi');
  // ?date=2026-11-22: the page as it stood that day ({slug}/streaks/{day}.json,
  // scripts/streaks.py write_days); today or later: the live page
  var SK_DATE = (function() {
    var d = new URLSearchParams(location.search).get('date') || '';
    return /^\d{4}-\d{2}-\d{2}$/.test(d) && d < todayET() ? d : null;
  })();
  function skSeg(k) { return SK.segs.filter(function(x) { return x.k === k; })[0] || {}; }
  function skMkt(id) { return SK.markets.filter(function(x) { return x.id === id; })[0] || { label: id }; }
  // a market's pill name in a segment, as everywhere else (mktName)
  var SK_M = { su: 'ml', tot: 'total', tie: 'ml3' };
  function skPillName(k, id) { return mktName(k, SK_M[id] || id); }
  // the picks: a segment and a market always (the first of each by default)
  // a segment's markets in the Market bar's order (spread sports: Spread · O/U · Moneyline)
  function skSegMkts(k) { var ms = skSeg(k).m || []; return SK.markets.map(function(x) { return x.id; }).filter(function(id) { return ms.indexOf(id) !== -1; }); }
  function skPicks() {
    if (!SK.segs.some(function(x) { return x.k === SKF.seg; })) SKF.seg = (SK.segs[0] || {}).k;
    var ms = skSegMkts(SKF.seg);
    if (ms.indexOf(SKF.m) === -1) SKF.m = ms[0];
  }
  // All: each team's overall streak (home and road games together); Home /
  // Away: its home-only or road-only streak (Chris, Nov 27: no mixing)
  function skMatch(s) {
    if (!confTeam(s.t)) return false;
    if (SKF.mode === 'all') return s.v === 'all';
    if (s.k !== SKF.seg || s.m !== SKF.m) return false;
    return s.v === SKF.v;
  }
  // the whole name: pro teams' full name (Milwaukee Bucks), college the school
  function skFull(slug) { return tlCollege() ? shortName(slug) : (team(slug).name || shortName(slug)); }
  // Team | Market | Result (Chris, Nov 30): "Game Puck Line L", "1Q Under",
  // "2H Loss", "NRFI" (the chip is the count)
  function skWhat(s) {
    var tag = skSeg(s.k).tag || '', nhl15 = D.sport === 'nhl' && s.k !== 'game';
    if (s.m === 'su') return (tag ? tag + ' ' : '') + (s.kd === 'W' ? 'Win' : 'Loss');
    var w = { ats: { W: atsWord() + ' Win', L: atsWord() + ' Loss' }, tie: { Y: 'Tie Yes', N: 'Tie No' },
      tot: { O: nhl15 ? 'Over 1.5' : 'Over', U: nhl15 ? 'Under 1.5' : 'Under' },
      btts: { Y: 'BTTS Yes', N: 'BTTS No' }, rfi: { Y: 'YRFI', N: 'NRFI' }, tt: { O: 'TT Over', U: 'TT Under' } }[s.m][s.kd];
    return (tag ? tag + ' ' : '') + w;
  }
  function skVenue(s) { return s.v === 'home' ? '<span class="sk-vt">at home</span>' : s.v === 'away' ? '<span class="sk-vt">on the road</span>' : ''; }
  function skLocked(s) { return !!skSeg(s.k).fr && premiumLocked('fullRun'); }
  function skFrTag(s) { return ''; }
  // rows of the Full Run blurred behind "Unlock with Premium" while PREMIUM.fullRun locks them
  function skRows(list, row) {
    var free = list.filter(function(s) { return !skLocked(s); }), locked = list.filter(skLocked);
    return free.map(row).join('') + (locked.length ? '<div class="pm-blur" aria-hidden="true">' + locked.map(row).join('') + '</div><a class="pm-unlock" href="' + ROOT + '#premium">Unlock with Premium</a>' : '');
  }
  function skTeam(slug) { return teamLink(slug, badge(slug, 22) + nameHtml(slug)); }
  function skMatchup(a, b, day) { return h2hUrl(a, b) || ROOT + SK.matchups + (day ? '?date=' + day : ''); }
  // Fixed for the day (football: the week): streaks count games before it,
  // so they don't move as games finish.
  var SK_TOP_SKIP = { '2h': 1, '2p': 1, '3p': 1 };   // never a 2nd half / later period as the Top Streak
  var SK_WATCH = 10, SK_CAP = 100;
  function skDayLabel(day) { return new Date(day + 'T12:00:00Z').toLocaleDateString('en-US', { weekday: 'short', month: 'short', day: 'numeric', timeZone: 'UTC' }); }
  // "vs DET · 7:30 PM ET" (another day: "vs DET · Fri, Nov 28 · 7:30 PM ET")
  function skNextTxt(t, nx, today) {
    if (!nx || !nx.opp) return '';
    var when = nx.start ? timeET(nx.start) : '';
    if (D.schedule !== 'week' && nx.day !== today) when = skDayLabel(nx.day) + (when ? ' · ' + when : '');
    return (nx.ha === 'home' ? 'vs ' : '@ ') + tcode(nx.opp) + (when ? ' · ' + when : '');
  }
  // chip · logo + code (no underline) + streak, the next game under it
  // the name, never cut off: pro teams the nickname (Bruins), college the school; it wraps when it must
  function skLine(s, sub, g) {
    // a Premium stand-in (Dec 11): the segment and market only; assets/access.js locks it (data-pv)
    if (s.pv) return '<div class="stk-row sk-line" data-pv="' + s.pv + '"><span class="stk-l1"><span class="stk-run">' + esc(((skSeg(s.k).tag || '') + ' ' + skPillName(s.k, s.m)).trim()) + '</span></span></div>';
    return '<div class="stk-row sk-line"><span class="sk-len ' + heatCls(s.n) + '">' + s.n + '</span>' +
      '<span class="stk-l1">' + teamLink(s.t, badge(s.t, 20) + '<span class="sk-nm">' + esc(shortName(s.t)) + '</span>') +
      '<span class="stk-run"' + lcStreak(s, g) + '>' + lineAbbr(esc(skWhat(s))) + '</span></span>' +
      (sub ? '<span class="stk-l2">' + esc(sub) + '</span>' : '') + '</div>';
  }
  function skWatchList() {
    var t = SK.tonight, out = [];
    if (!t) return out;
    t.games.forEach(function(g) {
      g.s.forEach(function(s) {
        var opp = g.away === s.t ? g.home : g.away;
        out.push({ s: s, g: g, sub: s.pv ? '' : (g.away === s.t ? '@ ' : 'vs ') + tcode(opp) + (g.start ? ' · ' + timeET(g.start) : '') });
      });
    });
    return out;
  }
  // a team's season record in the streak's market: moneyline / spread its own
  // record ("1H ML 16% (3-16)"); totals, BTTS and NRFI the side it leans to
  var SK_TM = { su: 'ml', ats: 'ats', tot: 'total', btts: 'btts', tie: 'ml3', rfi: 'rfi', tt: 'tt' };
  // the games before the day's card (the page is fixed for the day)
  function skGames(slug) {
    var day = (SK.tonight || {}).day || SK.today, out = [];
    allDates().forEach(function(d) { if (d < day) D.games[d].forEach(function(g) { if (g.away === slug || g.home === slug) out.push(g); }); });
    return out;
  }
  function skRecord(slug, s) {
    var tm = SK_TM[s.m], a = tmAgg(slug, s.k, tm, 'all', skGames(slug));
    if (!a.gp) return '-';
    if (tm === 'ml' || tm === 'ats') return tmPct(a.pct) + ' (' + a.w + '-' + a.l + (a.t ? '-' + a.t : '') + ')';
    var hitSide = { tot: 'O', btts: 'Y', rfi: 'N', tie: 'Y', tt: 'O' }[s.m], mine = s.kd === hitSide;
    var x = mine ? a.w : a.l, y = mine ? a.l : a.w;
    return tmPct(x + y ? x / (x + y) : null) + ' (' + x + '-' + y + ')';
  }
  function skMktName(s) {
    var tag = s.k === 'game' ? 'Game' : skSeg(s.k).tag || '';
    return tag + ' ' + ({ su: 'ML', ats: 'ATS', tie: 'Tie ' + (s.kd === 'Y' ? 'Yes' : 'No'), btts: 'BTTS ' + (s.kd === 'Y' ? 'Yes' : 'No'), rfi: s.kd === 'N' ? 'NRFI' : 'YRFI',
      tot: s.kd === 'O' ? 'Over' : 'Under', tt: s.kd === 'O' ? 'TT Over' : 'TT Under' }[s.m] || '');
  }
  // the price now for the streak's market on the game, from the day's odds file
  function skPrice(s, g) {
    var og = (SK_ODDS[g.day] || {})[g.away + '@' + g.home];
    if (!og) return '';
    var mk = { su: 'ml', ats: 'ats', tot: 'total', btts: 'btts', ml3: 'ml3', rfi: 'rfi', tt: 'tt' }[s.m];
    var src = s.k === 'game' ? ((og.full || {}).best || {}).game : (og.best || {})[s.k];
    var o = (src || {})[mk === 'rfi' ? 'rfi' : mk];
    if (!o) return '';
    function px(v) { return typeof v === 'number' ? priceTxt(v) : ''; }
    if (mk === 'ml') return tcode(g.away) + ' ' + px(o.away) + ' · ' + tcode(g.home) + ' ' + px(o.home);
    if (mk === 'ats') return o.away && o.home ? tcode(g.away) + ' ' + signedLine(o.away.line) + ' ' + px(o.away.price) + ' · ' + tcode(g.home) + ' ' + signedLine(o.home.line) + ' ' + px(o.home.price) : '';
    if (mk === 'total') return typeof o.line === 'number' ? 'O ' + o.line + ' ' + px(o.over) + ' · U ' + o.line + ' ' + px(o.under) : '';
    if (mk === 'btts') return 'Yes ' + px(o.yes) + ' · No ' + px(o.no);
    if (mk === 'ml3') return tcode(g.away) + ' ' + px(o.away) + ' · Tie ' + px(o.draw) + ' · ' + tcode(g.home) + ' ' + px(o.home);
    if (mk === 'rfi') return 'NRFI ' + px(o.nrfi) + ' · YRFI ' + px(o.yrfi);
    if (mk === 'tt') { var me = g.away === s.t ? 'away' : 'home', t = o[me]; return t && typeof t.line === 'number' ? tcode(s.t) + ' TT o' + t.line + ' ' + px(t.over) + ' · u' + t.line + ' ' + px(t.under) : ''; }
    return '';
  }
  // the Top Streak: the longest on the day's card (never a 2nd half); football:
  // from the next game still to play (that game's longest)
  function skTopPick() {
    var list = skWatchList().filter(function(x) { return !x.s.pv && !SK_TOP_SKIP[x.s.k] && x.s.v === 'all' && confTeam(x.s.t); });
    if (SK.weekly) {
      var now = Date.now(), up = list.filter(function(x) { return !x.g.start || Date.parse(x.g.start) > now; });
      if (up.length) {
        var first = up.map(function(x) { return x.g.start || ''; }).sort()[0];
        list = up.filter(function(x) { return (x.g.start || '') === first; });
      }
    }
    var best = null;
    list.forEach(function(x) { if (!best || x.s.n > best.s.n) best = x; });
    return best;
  }
  // the bet that keeps the run going: its side in the odds file
  function skSide(s, g) {
    var mine = g.away === s.t ? 'away' : 'home', other = mine === 'away' ? 'home' : 'away';
    if (s.m === 'su' || s.m === 'ats') return { mk: s.m === 'su' ? 'ml' : 'ats', side: s.kd === 'W' ? mine : other };
    if (s.m === 'tie') return s.kd === 'Y' ? { mk: 'ml3', side: 'draw' } : null;   // No tie: no single bet
    if (s.m === 'tot') return { mk: 'total', side: s.kd === 'O' ? 'over' : 'under' };
    if (s.m === 'btts') return { mk: 'btts', side: s.kd === 'Y' ? 'yes' : 'no' };
    if (s.m === 'rfi') return { mk: 'rfi', side: s.kd === 'Y' ? 'yrfi' : 'nrfi' };
    if (s.m === 'tt') return { mk: 'tt', side: mine, ou: s.kd === 'O' ? 'over' : 'under' };   // the team's own total (Dec 6)
    return null;
  }
  // Best odds: the book with the top price on that side, its logo and the cell
  function skBest(s, g) {
    var og = (SK_ODDS[g.day] || {})[g.away + '@' + g.home], b = skSide(s, g);
    if (!og || !b) return '';
    var src = s.k === 'game' ? (og.full || {}) : og, kk = s.k === 'game' ? 'game' : s.k;
    var best = (((src.best || {})[kk] || {})[b.mk] || {}), books = (((src.books || {})[kk] || {})[b.mk]) || {};
    if (b.mk === 'tt') {   // that team's total: its best side, the books' rows by team
      var tb = best[b.side] || {}, tw = { line: tb.line, price: tb[b.ou] };
      if (tw.price == null) return '';
      var tid = Object.keys(books).filter(function(x) { var r = (books[x] || {})[b.side] || {}; return r.line === tw.line && (r[b.ou] || {}).price === tw.price && !((SK_SRC || {})[x] || {}).nb; })[0];
      var ti = (SK_SRC || {})[tid] || {}, tn = ti.name || '';
      var tl = ti.logo ? '<img class="sl-book" src="' + ROOT + ti.logo + '" alt="' + esc(tn) + '" title="' + esc(tn) + '" loading="lazy">' : (tn ? '<span class="sl-bname">' + esc(tn) + '</span>' : '');
      return '<span class="bn-odds sk-bo"><span class="bn-book">' + tl + '</span><span class="bn-cell"><span class="cell"><span class="ob-ln">' + esc((b.ou === 'over' ? 'o' : 'u') + tw.line) + '</span><span class="ob-pr">' + esc(priceTxt(tw.price)) + '</span></span></span></span>';
    }
    var want = b.mk === 'total' ? { line: best.line, price: best[b.side] } : b.mk === 'ats' ? best[b.side] : { price: best[b.side] };
    if (!want || want.price == null) return '';
    var srcs = SK_SRC || {}, id = Object.keys(books).filter(function(x) {
      var r = books[x] || {}, v = b.mk === 'total' ? { line: r.line, price: (r[b.side] || {}).price } : (r[b.side] || {});
      return v.price === want.price && (want.line == null || v.line === want.line) && !(srcs[x] || {}).nb;
    })[0];
    var info = srcs[id] || {}, nm = info.name || '';
    var logo = info.logo ? '<img class="sl-book" src="' + ROOT + info.logo + '" alt="' + esc(nm) + '" title="' + esc(nm) + '" loading="lazy">' : (nm ? '<span class="sl-bname">' + esc(nm) + '</span>' : '');
    var top = b.mk === 'ml3' ? 'Tie' : b.mk === 'ml' ? tcode(g[b.side]) : b.mk === 'ats' ? signedLine(want.line) : b.mk === 'total' ? (b.side === 'over' ? 'o' : 'u') + want.line
      : b.mk === 'btts' ? (b.side === 'yes' ? 'Yes' : 'No') : b.side.toUpperCase();
    return '<span class="bn-odds sk-bo"><span class="bn-book">' + logo + '</span><span class="bn-cell"><span class="cell"><span class="ob-ln">' + esc(top) + '</span><span class="ob-pr">' + esc(priceTxt(want.price)) + '</span></span></span></span>';
  }
  // Top Streaks of the Day / Week: the home page's cards (front.streak_ix_card):
  // the 3 longest on the card, one per team; football drops a game's once it starts
  var SK_TOP_N = 3;
  function skWhenTxt(g) {
    if (!g.start) return 'TBD';
    var d = new Date(g.start), day = d.toLocaleDateString('en-CA', { timeZone: 'America/New_York' }) === todayET() ? 'Today'
      : d.toLocaleDateString('en-US', { weekday: 'short', month: 'short', day: 'numeric', timeZone: 'America/New_York' });
    return day + ' · ' + d.toLocaleTimeString('en-US', { hour: 'numeric', minute: '2-digit', timeZone: 'America/New_York' }) + ' ET';
  }
  function skTopList() {
    var now = Date.now(), seen = {};
    var list = skWatchList().filter(function(x) {
      if (x.s.pv || SK_TOP_SKIP[x.s.k] || x.s.v !== 'all' || !confTeam(x.s.t)) return false;
      return !SK.weekly || !x.g.start || Date.parse(x.g.start) > now;
    });
    list.sort(function(p, q) { return q.s.n - p.s.n || (p.g.start || '').localeCompare(q.g.start || ''); });
    return list.filter(function(x) { if (seen[x.s.t]) return false; seen[x.s.t] = 1; return true; }).slice(0, SK_TOP_N);
  }
  function skTopCard(x) {
    var s = x.s, g = x.g, opp = g.away === s.t ? g.home : g.away, tu = teamUrl(s.t), ou = teamUrl(opp);
    function a(u, cls, html) { return u ? '<a class="' + cls + '" href="' + u + '">' + html + '</a>' : '<span class="' + cls + '">' + html + '</span>'; }
    return '<div class="st-card tw-card ixs-card"><div class="tw-main">' + a(tu, 'tw-logo', badge(s.t, 56)) + '<div class="tw-copy">' +
      a(tu, 'tw-name', esc(skFull(s.t))) + '<p class="tw-line"' + lcStreak(s, g) + '><span class="sk-len ' + heatCls(s.n) + '">' + s.n + '</span>' + lineAbbr(esc(skWhat(s))) + '</p></div></div>' +
      '<div class="tw-next"><p class="tw-next-l">Next matchup</p><p class="tw-next-g">' + a(ou, 'tw-opp', badge(opp, 24)) +
      '<span>' + (g.away === s.t ? '@ ' : 'vs ') + esc(skFull(opp)) + ' &middot; ' + esc(skWhenTxt(g)) + '</span></p></div></div>';
  }
  function skTop() {
    var list = skTopList();
    return list.length ? '<div class="sl-cards">' + list.map(skTopCard).join('') + '</div>' : '';
  }
  function skSorts(attr, cur) {
    return '<div class="seg-toggle sk-sorts" role="group" aria-label="Sort">' + [['all', 'All'], ['next', 'Up Next']].map(function(o) {
      return '<button class="seg-btn" ' + attr + '="' + o[0] + '" aria-pressed="' + (cur === o[0]) + '">' + o[1] + '</button>';
    }).join('') + '</div>';
  }
  function skHead(title, extra) { return '<div class="tph sk-h"><div><h2>' + title + '</h2></div>' + (extra || '') + '</div>'; }
  function skTonight() {
    var t = SK.tonight;
    if (!t) return '';
    var list = skWatchList().filter(function(x) { return skMatch(x.s); });
    // All: longest first; Up Next: by start time, the soonest game first
    list.sort(SKF.wsort === 'next' ? function(a, b) { return (a.g.start || '').localeCompare(b.g.start || '') || b.s.n - a.s.n; } : function(a, b) { return b.s.n - a.s.n || (a.g.start || '').localeCompare(b.g.start || ''); });
    var shown = list.slice(0, SKF.wn);
    var more = list.length > shown.length ? '<button type="button" class="sk-more" data-sk-step="wn">More</button>' : '';
    var body = list.length ? '<div class="sk-wgrid">' + skRows(shown, function(x) { return skLine(x.s, x.sub, x.g); }) + '</div>' + more
      : '<p class="tp-none">No streaks of ' + (SK.min_tonight || 3) + ' or more on the line for these picks.</p>';
    return skHead('In Play ' + (SK.weekly ? (SK_DATE ? t.label : 'This Week') : t.mode === 'next' || SK_DATE ? skDayLabel(t.day) : 'Today'), skSorts('data-sk-wsort', SKF.wsort)) + '<div class="st-card sk-card sk-plain">' + body + '</div>';
  }
  function skRunning() {
    var playing = {}, today = (SK.tonight || {}).day || SK.today;
    ((SK.tonight || {}).playing || []).forEach(function(t) { playing[t] = 1; });   // every team on the day's (week's) card
    var nxt = SK.next || {}, list = SK.running.filter(skMatch);
    if (SKF.sort === 'next') {
      // teams not on today's (this week's) card, by their next game
      list = list.filter(function(s) { return !playing[s.t] && nxt[s.t]; });
      list.sort(function(a, b) { var x = nxt[a.t], y = nxt[b.t]; return (x.day + (x.start || '')).localeCompare(y.day + (y.start || '')) || b.n - a.n; });
    }
    if (SKF.mode === 'all' && SKF.sort !== 'next') list = list.slice().sort(function(a, b) { return b.n - a.n; });
    var total = Math.min(list.length, SK_CAP);
    list = list.slice(0, SKF.rn);
    var rows = skRows(list, function(s) { return skLine(s, skNextTxt(s.t, nxt[s.t], today)); });
    return skHead('Still Running', skSorts('data-sk-sort', SKF.sort)) + '<div class="st-card sk-card sk-plain">' +
      (list.length ? '<div class="sk-list sk-wgrid">' + rows + '</div>' + (total > list.length ? '<button type="button" class="sk-more" data-sk-step="rn">More</button>' : '')
        : '<p class="tp-none">' + (SKF.sort === 'next' ? 'No streaks for teams waiting on their next game.' : 'No streaks of ' + (SK.min_run || 3) + ' or more for these picks.') + '</p>') + '</div>';
  }
  // Rollover Tracker (Chris, Dec 6): $10 on the bet that keeps a run going,
  // every game of it, at the real closing prices (streaks.py rolls). Who's on
  // a roll tonight (the day's teams first), the season's best rolls, and
  // where rolls died this week. The Streaks pills filter it like the rest.
  var SK_ROLLS = false;   // hidden while Chris decides what rollovers become (Dec 6); streaks.json still has them
  function skMoney(x) {
    var r = x >= 100 ? Math.round(x) : Math.round(x * 100) / 100;
    return '$' + r.toLocaleString('en-US', { minimumFractionDigits: x >= 100 ? 0 : 2, maximumFractionDigits: x >= 100 ? 0 : 2 });
  }
  function skRolls() {
    var R = SK.rolls;
    if (!R || !(R.running || []).length && !(R.best || []).length) return '';
    var stake = '$' + (R.stake || 10), today = (SK.tonight || {}).day || SK.today, nxt = SK.next || {}, playing = {};
    ((SK.tonight || {}).playing || []).forEach(function(t) { playing[t] = 1; });
    function ok(r) { return skMatch(Object.assign({ v: 'all' }, r)); }
    var on = (R.running || []).filter(ok), tonight = on.filter(function(r) { return playing[r.t]; });
    var list = (tonight.length ? tonight : on).slice(0, 10);
    var body = list.length ? '<div class="sk-list">' + list.map(function(r) {
      return skLine(r, stake + ' rolled is ' + skMoney(r.amt) + (playing[r.t] || nxt[r.t] ? ' · ' + skNextTxt(r.t, nxt[r.t], today) : ''));
    }).join('') + '</div>' : '<p class="tp-none">No rolls of 3 or more for these picks.</p>';
    var best = (R.best || []).filter(ok).slice(0, 5).map(function(r) {
      return skLine(r, stake + ' rolled to ' + skMoney(r.amt) + ' · ' + skDayLabel(r.a) + ' to ' + skDayLabel(r.b) + (r.alive ? ' · still going' : ''));
    }).join('');
    var died = (R.died || []).filter(ok).slice(0, 5).map(function(r) {
      return skLine(r, 'Died at ' + skMoney(r.amt) + ' · ' + tcode(r.opp) + ', ' + skDayLabel(r.day));
    }).join('');
    var note = '<p class="tp-none">' + stake + ' on the bet that keeps the run going, every winning ticket rolled into the next game, at the real closing prices.</p>';
    return skHead(SK.weekly ? 'Who&rsquo;s on a Roll This Week?' : 'Who&rsquo;s on a Roll Tonight?') + '<div class="st-card sk-card sk-plain">' + body + note + '</div>' +
      (best ? skHead('Best Rolls This Season') + '<div class="st-card sk-card sk-plain"><div class="sk-list">' + best + '</div></div>' : '') +
      (died ? skHead('Where Rolls Died') + '<div class="st-card sk-card sk-plain"><div class="sk-list">' + died + '</div></div>' : '');
  }
  // the seasons with any record (a season with none loses its pill)
  function skSeasons() { return SK.records.filter(function(x) { return Object.keys(x.list || {}).length; }); }
  // Season's Longest (Chris, Nov 30): the season's longest runs, ended or
  // still going, with their dates. Its own pills: All | Segment and the season
  // (2026-27 | 2025-26) in one row on the left; Segment opens Segment ·
  // Market · Home / Away. All: every segment and market, longest first.
  function skRecRow(r, s) {
    if (r.pv) return '<li class="sk-rrow" data-pv="' + r.pv + '"><span class="sk-rbody"><span class="sk-rwhat">' + esc(((skSeg(s.k).tag || '') + ' ' + skPillName(s.k, s.m)).trim()) + '</span></span></li>';
    return '<li class="sk-rrow"><span class="sk-len ' + heatCls(r.n) + '">' + r.n + '</span><span class="sk-rbody"><span class="sk-who">' + teamLink(r.t, badge(r.t, 22) + '<span>' + esc(skFull(r.t)) + '</span>') + '</span>' +
      '<span class="sk-rwhat">' + lineAbbr(esc(skWhat(s))) + ' <span class="sk-dates nw">' + esc(dfShort(r.a)) + ' - ' + esc(dfShort(r.b)) + '</span>' +
      (r.alive ? ' <span class="sk-alive">Running</span>' : '') + '</span></span></li>';
  }
  function skRecords() {
    var seasons = skSeasons(), season = seasons[SKF.rs] || seasons[0];
    if (!season) return '';
    if (!SK.segs.some(function(x) { return x.k === SKF.rseg; })) SKF.rseg = (SK.segs[0] || {}).k;
    var rms = skSegMkts(SKF.rseg);
    if (rms.indexOf(SKF.rm) === -1) SKF.rm = rms[0];
    function row(attr, opts, cur, label) {
      return '<div class="seg-toggle tr-frow" role="group" aria-label="' + label + '">' + opts.map(function(o) {
        return '<button class="seg-btn" ' + attr + '="' + o[0] + '" aria-pressed="' + (o[0] === cur) + '">' + o[1] + '</button>';
      }).join('') + '</div>';
    }
    var allMode = SKF.rmode !== 'seg';
    // Sort: Longest | Most Recent | Still Running (only when a run in the season is still going)
    var anyAlive = Object.keys(season.list).some(function(key) { return season.list[key].some(function(r) { return r.alive; }); });
    var sorts = [['long', 'Longest'], ['recent', 'Most Recent']].concat(anyAlive ? [['alive', 'Still Running']] : []);
    if (!sorts.some(function(x) { return x[0] === SKF.rsort; })) SKF.rsort = 'long';
    var top = '<div class="tr-frow2">' + row('data-skr-mode', [['all', 'All'], ['seg', 'Segment']], allMode ? 'all' : 'seg', 'Show') +
      row('data-sk-rs', seasons.map(function(x, i) { return [String(i), esc(x.label)]; }), String(SKF.rs), 'Season') +
      '<span class="tr-sortl t-label">Sort</span>' + row('data-skr-sort', sorts, SKF.rsort, 'Sort by') + '</div>';
    var ctrl = '<div class="tr-filters sk-ctrl">' + top + (allMode ? '' :
      (SK.segs.length > 1 ? row('data-skr-seg', SK.segs.map(function(x) { return [x.k, esc(segName({ key: x.k, label: x.label }))]; }), SKF.rseg, 'Segment') : '') +
      row('data-skr-m', rms.map(function(id) { return [id, esc(skPillName(SKF.rseg, id))]; }), SKF.rm, 'Market') +
      row('data-skr-v', [['all', 'All'], ['home', 'Home'], ['away', 'Away']], SKF.rv || 'all', 'Home or away')) + '</div>';
    var list = [];
    if (allMode) {
      Object.keys(season.list).forEach(function(key) {
        var p = key.split('|');
        if (p[2] !== 'all' || (skSeg(p[0]).fr && premiumLocked('fullRun'))) return;
        season.list[key].forEach(function(r) { if (confTeam(r.t)) list.push({ r: r, s: { k: p[0], m: p[1], kd: r.kd } }); });
      });
    } else {
      (season.list[SKF.rseg + '|' + SKF.rm + '|' + (SKF.rv || 'all')] || []).forEach(function(r) {
        if (confTeam(r.t)) list.push({ r: r, s: { k: SKF.rseg, m: SKF.rm, kd: r.kd } });
      });
    }
    function recent(a, b) { return a.r.b < b.r.b ? 1 : a.r.b > b.r.b ? -1 : 0; }
    list.sort(SKF.rsort === 'recent' ? function(a, b) { return recent(a, b) || b.r.n - a.r.n; }
      : SKF.rsort === 'alive' ? function(a, b) { return (b.r.alive || 0) - (a.r.alive || 0) || b.r.n - a.r.n || recent(a, b); }
      : function(a, b) { return b.r.n - a.r.n || recent(a, b); });
    var locked = !allMode && skSeg(SKF.rseg).fr && premiumLocked('fullRun');
    var rows = '<ul class="sk-list">' + list.slice(0, SKF.recn).map(function(x) { return skRecRow(x.r, x.s); }).join('') + '</ul>';
    var body = list.length ? '<div class="st-card sk-card sk-plain">' + (locked ? '<div class="pm-blur" aria-hidden="true">' + rows + '</div><a class="pm-unlock" href="' + ROOT + '#premium">Unlock with Premium</a>' : rows) +
      (list.length > SKF.recn ? '<button type="button" class="sk-more" data-sk-step="recn">More</button>' : '') + '</div>' : emptyNote('No streaks for these picks.');
    return '<section class="st-sec" id="skRecords"><div class="st-sec-head"><h2>Season&rsquo;s Longest</h2></div>' + ctrl + body + '</section>';
  }
  // the date bar (football: the week bar), as on Matchups: today (this week)
  // is the live page, an earlier day its snapshot (?date=); never past today
  function skBarHtml() {
    var t = todayET();
    if (D.schedule === 'week') {
      var weeks = (D.weeks || []).filter(function(w) { return w.start <= t; });
      if (!weeks.length) return null;
      var now = weekFor(weeks, t) || weeks[weeks.length - 1], cur = SK_DATE ? weekFor(weeks, SK_DATE) || now : now;
      return { html: weekBar(weeks, cur.key, now.key), weeks: weeks, cur: cur.key, now: now.key };
    }
    var dates = allDates().filter(function(d) { return d < t && D.games[d].length; }).concat([t]);
    var cur = SK_DATE && dates.indexOf(SK_DATE) !== -1 ? SK_DATE : SK_DATE ? step(dates, SK_DATE, 1) : t;
    return { html: dateBar(cur, dates, true), dates: dates, cur: cur };
  }
  function skGo(d) {
    var t = todayET();
    SK_DATE = d && d < t ? d : null;
    var u = new URL(location.href);
    if (SK_DATE) u.searchParams.set('date', SK_DATE); else u.searchParams.delete('date');
    history.replaceState(null, '', u);
    SKF.more = false; SKF.watchMore = false; SKF.wn = SKF.rn = SKF.recn = SK_ALL_FIRST;
    renderStreaks();
  }
  function wireSkBar(bar) {
    if (!bar) return;
    if (bar.weeks) {
      var keys = bar.weeks.map(function(w) { return w.key; }), i = keys.indexOf(bar.cur);
      var start = function(k) { return bar.weeks[keys.indexOf(k)].start; };
      var p = document.getElementById('weekPrev'), n = document.getElementById('weekNext'), now = document.getElementById('weekNowBtn');
      if (p) p.onclick = function() { if (i > 0) skGo(start(keys[i - 1])); };
      if (n) n.onclick = function() { if (i < keys.length - 1) skGo(keys[i + 1] === bar.now ? null : start(keys[i + 1])); };
      if (now) now.onclick = function() { skGo(null); };
    } else {
      wireDateBar(bar.dates, bar.cur, skGo);
      var tb = document.getElementById('dateTodayBtn');
      if (tb) tb.onclick = function() { skGo(null); };
    }
    var cal = document.getElementById('dateCal');
    if (cal) cal.onclick = function() {
      var days = {}, t = todayET();
      Object.keys(dayCounts()).forEach(function(d) { if (d <= t && D.games[d].length) days[d] = D.games[d].length; });
      openCalendar({ days: days, cur: bar.cur, weeks: bar.weeks || null, onPick: function(x) {
        if (bar.weeks) { var w = bar.weeks.filter(function(y) { return y.key === x; })[0]; skGo(!w || w.key === bar.now ? null : w.start); }
        else skGo(x);
      } });
    };
  }
  function drawStreaks() {
    skPicks();
    // the Trends pills, one always picked (no All) but Home / Away's
    function row(attr, opts, cur, label) {
      return '<div class="seg-toggle tr-frow" role="group" aria-label="' + label + '">' + opts.map(function(o) {
        return '<button class="seg-btn" ' + attr + '="' + o[0] + '" aria-pressed="' + (o[0] === cur) + '">' + o[1] + '</button>';
      }).join('') + '</div>';
    }
    var seg = skSeg(SKF.seg);
    var mode = row('data-sk-mode', [['all', 'All'], ['seg', 'Segment']], SKF.mode, 'Show');
    var ctrl = SKF.mode === 'all' ? '<div class="tr-filters sk-ctrl">' + mode + (confOn() ? '<div class="sk-conf">' + confSel() + '</div>' : '') + '</div>'
      : '<div class="tr-filters sk-ctrl">' + mode +
      (SK.segs.length > 1 ? row('data-sk-seg', SK.segs.map(function(x) { return [x.k, esc(segName({ key: x.k, label: x.label }))]; }), SKF.seg, 'Segment') : '') +
      row('data-sk-m', skSegMkts(SKF.seg).map(function(id) { return [id, esc(skPillName(SKF.seg, id))]; }), SKF.m, 'Market') +
      row('data-sk-v', [['all', 'All'], ['home', 'Home'], ['away', 'Away']], SKF.v, 'Home or away') + (confOn() ? '<div class="sk-conf">' + confSel() + '</div>' : '') + '</div>';
    var name = { ncaab: 'College Basketball', ncaaf: 'College Football' }[D.sport] || D.label;
    var t = SK.tonight, head = t && !SK_MULTI ? '<h2 class="tr-head">' + esc(name + ' Streaks for ' + (SK.weekly ? t.label : longDay(t.day))) + '</h2>' : '';
    var top = SK_MULTI ? '' : skTop();
    var bar = SK.cur && !SK_MULTI ? skBarHtml() : null;
    app.innerHTML = SK.cur ? (bar ? bar.html : '') + head + (top ? skHead('Top Streaks of the ' + (SK.weekly ? 'Week' : 'Day')) + top : '') + (SK_MULTI ? '' : skHead('Streaks to Watch')) + ctrl +
      skTonight() + skRunning() + (SK_ROLLS ? skRolls() : '') + skRecords()
      : ctrl + skRecords();
    wireConf(app, function() { SKF.more = false; SKF.watchMore = false; drawStreaks(); });
    wireSkBar(bar);
  }
  // the day's odds file (the Top Streak's price), once
  var SK_SRC = null;
  function skOdds() {
    var x = null;   // the Top Streaks show no odds (Chris, Nov 30)
    if (!x || SK_ODDS[x.g.day]) return;
    SK_ODDS[x.g.day] = {};
    Promise.all([fetch(dataUrl(SPORT_SLUG + '/odds/' + x.g.day + '.json')).then(function(r) { return r.ok ? r.json() : { games: [] }; }),
                 fetch(dataUrl(SPORT_SLUG + '/odds.json')).then(function(r) { return r.ok ? r.json() : {}; })]).then(function(v) {
      (v[0].games || []).forEach(function(og) { SK_ODDS[x.g.day][og.away + '@' + og.home] = og; });
      SK_SRC = v[1].sources || {};
      drawStreaks();
    }).catch(function() {});
  }
  var SK_WIRED = false;
  function renderStreaks() {
    // Premium lockdown (Dec 11): the public files keep the free streaks, the rest are stand-ins ({pv});
    // a Premium member's come whole from the Worker (the public ones if that fails)
    var RA = window.RTYBAccess, prem = RA && RA.premiumFile && RA.getState && RA.getState() === 'premium';
    function get(path, fallback) {
      var pub = function() { return fetch(dataUrl(path)).then(function(r) { return r.ok ? r.json() : fallback(); }); };
      return prem ? RA.premiumFile(path).then(function(d) { return d || pub(); }) : pub();
    }
    var live = function() { return get(SPORT_SLUG + '/streaks.json', function() { throw new Error('streaks'); }); };
    // a past day's snapshot (none for that day, e.g. before the season: the live page)
    (SK_DATE ? get(SPORT_SLUG + '/streaks/' + SK_DATE + '.json', live).catch(live) : live()).then(function(x) {
      SK = x;
      if (!SK_WIRED) {
        SK_WIRED = true;
        app.addEventListener('click', function(e) {
          var b = e.target.closest('[data-sk-mode],[data-sk-step],[data-sk-seg],[data-sk-m],[data-sk-v],[data-sk-rs],[data-sk-more],[data-sk-wmore],[data-sk-sort],[data-sk-wsort],[data-skr-mode],[data-skr-seg],[data-skr-m],[data-skr-v],[data-skr-sort]');
          if (!b) return;
          // Season's Longest: its own pills
          var rk = ['mode', 'seg', 'm', 'v', 'sort'].filter(function(f) { return b.hasAttribute('data-skr-' + f); })[0];
          if (rk) { SKF[{ mode: 'rmode', seg: 'rseg', m: 'rm', v: 'rv', sort: 'rsort' }[rk]] = b.getAttribute('data-skr-' + rk); SKF.recn = SK_ALL_FIRST; drawStreaks(); return; }
          if (b.hasAttribute('data-sk-step')) { SKF[b.getAttribute('data-sk-step')] += SK_ALL_STEP; drawStreaks(); return; }
          if (b.hasAttribute('data-sk-mode')) { SKF.mode = b.getAttribute('data-sk-mode'); SKF.wn = SKF.rn = SK_ALL_FIRST; SKF.more = false; SKF.watchMore = false; drawStreaks(); return; }
          if (b.hasAttribute('data-sk-more')) { SKF.more = true; drawStreaks(); return; }
          if (b.hasAttribute('data-sk-wmore')) { SKF.watchMore = !SKF.watchMore; drawStreaks(); return; }
          if (b.hasAttribute('data-sk-seg')) SKF.seg = b.getAttribute('data-sk-seg');
          else if (b.hasAttribute('data-sk-m')) SKF.m = b.getAttribute('data-sk-m');
          else if (b.hasAttribute('data-sk-v')) SKF.v = b.getAttribute('data-sk-v');
          else if (b.hasAttribute('data-sk-sort')) SKF.sort = b.getAttribute('data-sk-sort');
          else if (b.hasAttribute('data-sk-wsort')) SKF.wsort = b.getAttribute('data-sk-wsort');
          else SKF.rs = +b.getAttribute('data-sk-rs');
          SKF.more = false; SKF.watchMore = false;
          drawStreaks();
        });
      }
      drawStreaks();
      skOdds();
    }).catch(function(e) {
      app.innerHTML = emptyNote('Couldn&rsquo;t load ' + esc(SPORT_SLUG) + ' streaks. Try reloading.');
      if (window.console) console.error(e);
    });
  }
  // /streaks/: the sport pills above swap the sport below (its data, then its streaks)
  window.rtybStreaksSport = function(slug) {
    if (!slug || slug === SPORT_SLUG) return;
    SPORT_SLUG = slug;
    SKF = skFresh();
    CONF = null;
    app.innerHTML = '<div class="no-games-note">Loading&hellip;</div>';
    fetch(dataUrl(slug + '/' + (slug === 'nhl' ? 'sport.json' : 'data.json'))).then(function(r) { return r.json(); }).then(function(data) {
      D = data; GAME_DAY = {}; GAME_INDEX = null;
      renderStreaks();
    }).catch(function(e) { app.innerHTML = emptyNote('Couldn&rsquo;t load ' + esc(slug) + ' streaks. Try reloading.'); if (window.console) console.error(e); });
  };

  // ------------------------------------------------ page season picker
  // Chris, Dec 6: three seasons kept (the current one and two archives).
  // Stats, Splits, Day of Week, Combos, Edges and the Teams index get one bar
  // above the page: a past season swaps in its archive (D.archives, loaded
  // once) and the page redraws from it; ranges are the whole season (and the
  // postseason), never This week / Last week.
  var SP = { which: 'this', cur: null, cache: {}, render: null };
  // College Baseball (Chris, Dec 7): All · Regular Season · Postseason under the season
  // pills on every results page that has them; the season's games filtered by g.post
  function phaseOn() { return D.sport === 'ncaabase'; }
  function phaseGames(games) {
    if (!phaseOn() || !SP.phase || SP.phase === 'all') return games;
    var want = SP.phase === 'post', rnd = want && SP.rnd && SP.rnd !== 'all' ? SP.rnd : '', out = {};
    Object.keys(games || {}).forEach(function(d) {
      var xs = games[d].filter(function(g) { return !!g.post === want && (!rnd || g.rnd === rnd); });
      if (xs.length) out[d] = xs;
    });
    return out;
  }
  // the rounds the season being shown has: [[key, label]]
  function spRounds() {
    var have = {};
    Object.keys(SP.raw || {}).forEach(function(d) { SP.raw[d].forEach(function(g) { if (g.post && g.rnd) have[g.rnd] = 1; }); });
    return (D.postRounds || []).filter(function(o) { return have[o[0]]; });
  }
  function spMount(render) {
    var arch = tpArchives();
    if ((!arch.length && !phaseOn()) || !app) return;
    SP.render = render;
    if (!SP.cur) SP.cur = D.games;
    if (!SP.raw) SP.raw = D.games;
    var box = document.getElementById('spBar');
    // a conference page: the past seasons under the table (Chris, Dec 7), the
    // All Games · Regular Season · Postseason pills above it (Chris, Dec 8)
    if (!box) { box = document.createElement('div'); box.id = 'spBar'; app.parentNode.insertBefore(box, CFP ? app.nextSibling : app); if (CFP) setTimeout(cfFeatPlace, 0); }
    var pbox = box;
    if (CFP) {
      pbox = document.getElementById('spPhase');
      if (!pbox) { pbox = document.createElement('div'); pbox.id = 'spPhase'; app.parentNode.insertBefore(pbox, app); }
    }
    var opts = [{ key: 'this', label: D.seasonLabel || 'This season' }].concat(arch);
    var seasonsHtml = (arch.length ? '<div class="seg-toggle tp-seasonbar tp-seasons" role="group" aria-label="Season">' + opts.map(function(o) {
      return '<button class="seg-btn" data-sp-season="' + o.key + '" aria-pressed="' + (SP.which === o.key) + '">' + esc(o.label) + '</button>';
    }).join('') + '</div>' : '') +
      (phaseOn() ? '<div class="seg-toggle tp-seasonbar" role="group" aria-label="Regular season or postseason">' + [['all', 'All Games'], ['reg', 'Regular Season'], ['post', 'Postseason']].map(function(o) {
        return '<button class="seg-btn" data-sp-phase="' + o[0] + '" aria-pressed="' + ((SP.phase || 'all') === o[0]) + '">' + o[1] + '</button>';
      }).join('') + '</div>' : '') +
      // the postseason rounds (Chris, Dec 8: All · Conf Tournaments · Regionals · Super Regionals · CWS),
      // the ones this season has (data.json postRounds, sports.POST_ROUNDS)
      (phaseOn() && SP.phase === 'post' && spRounds().length ? '<div class="seg-toggle tp-seasonbar tp-rounds" role="group" aria-label="Postseason round">' +
        [['all', 'All']].concat(spRounds()).map(function(o) {
        return '<button class="seg-btn" data-sp-rnd="' + o[0] + '" aria-pressed="' + ((SP.rnd || 'all') === o[0]) + '">' + esc(o[1]) + '</button>';
      }).join('') + '</div>' : '');
    if (CFP) {
      var cut = seasonsHtml.indexOf('<div class="seg-toggle tp-seasonbar" role="group" aria-label="Regular season');
      box.innerHTML = cut === -1 ? seasonsHtml : seasonsHtml.slice(0, cut);
      pbox.innerHTML = cut === -1 ? '' : seasonsHtml.slice(cut);
    } else box.innerHTML = seasonsHtml;
    spWatch();
    box.querySelectorAll('[data-sp-season]').forEach(function(b) { b.onclick = function() { spUse(b.getAttribute('data-sp-season')); }; });
    pbox.querySelectorAll('[data-sp-rnd]').forEach(function(b) { b.onclick = function() {
      SP.rnd = b.getAttribute('data-sp-rnd');
      D.games = phaseGames(SP.raw); GAME_DAY = {}; GAME_INDEX = null; SIT = null; TEAM_SEQ = {};
      spMount(SP.render);
      SP.render();
    }; });
    pbox.querySelectorAll('[data-sp-phase]').forEach(function(b) { b.onclick = function() {
      SP.phase = b.getAttribute('data-sp-phase'); SP.rnd = 'all';
      D.games = phaseGames(SP.raw); GAME_DAY = {}; GAME_INDEX = null; SIT = null; TEAM_SEQ = {};
      spMount(SP.render);
      SP.render();
    }; });
  }
  // the season picker (Chris, Dec 25) is a dropdown in the page's first filter bar, first on desktop and beside % | Units on
  // phones (template.html .sp-sel). The bar is redrawn with the page, so the picker goes back in
  function spInline() {
    var row = !CFP && app && app.querySelector('.st-rows, #teamView > .tm-controls'), arch = tpArchives();
    document.documentElement.classList.toggle('sp-in', !!(row && arch.length));
    if (!row || !arch.length || row.querySelector('.sp-sel')) return;
    var s = document.createElement('select');
    s.className = 'conf-select sp-sel';
    s.setAttribute('aria-label', 'Season');
    s.innerHTML = [{ key: 'this', label: D.seasonLabel || 'This season' }].concat(arch).map(function(o) {
      return '<option value="' + o.key + '"' + (SP.which === o.key ? ' selected' : '') + '>' + esc(o.label) + '</option>';
    }).join('');
    // a pick presses the season's own pill (hidden here), so the Premium lock on past seasons (config/access.json) is the same one
    s.addEventListener('change', function(e) {
      e.stopPropagation();
      var b = document.querySelector('#spBar [data-sp-season="' + s.value + '"]');
      s.value = SP.which;
      if (b) b.click();
    });
    row.insertBefore(s, row.firstChild);
  }
  function spWatch() {
    spInline();
    if (!SP.obs && window.MutationObserver) { SP.obs = new MutationObserver(spInline); SP.obs.observe(app, { childList: true, subtree: true }); }
  }
  function spUse(which) {
    if (which === SP.which) return;
    function go(games) {
      SP.which = which;
      SP.raw = games;
      D.games = phaseGames(games); GAME_DAY = {}; GAME_INDEX = null; SIT = null; TEAM_SEQ = {};
      tf.mode = tfDefault(); tf.wk = ''; tf.init = 1;
      Object.keys(SS).forEach(function(id) { SS[id].tf = { mode: tfDefault(), wk: '' }; });
      spMount(SP.render);
      SP.render();
    }
    if (which === 'this') { go(SP.cur); return; }
    if (SP.cache[which]) { go(SP.cache[which]); return; }
    var a = tpArchives().filter(function(x) { return x.key === which; })[0];
    if (!a) return;
    fetch(dataUrl(SPORT_SLUG + '/' + a.file)).then(function(r) { return r.ok ? r.json() : {}; }).then(function(h) {
      if (h && h.games && !Array.isArray(h.games)) { SP.cache[which] = h.games; go(h.games); }
    }).catch(function() {});
  }

  // ---------------------------------------------------------------- boot
  // NHL's data.json is its own shape; its Matchups, Stats, Trends and Teams pages read the shared shape (nhl/sport.json)
  var DATA_FILE = SPORT_SLUG === 'nhl' && ['games', 'stats', 'splits', 'days', 'combos', 'edges', 'trends', 'teams', 'team', 'h2h', 'streaks'].indexOf(SECTION) !== -1 ? 'sport.json' : 'data.json';
  // the hub (/{sport}/) is all static HTML (scripts/front.py sections)
  // Premium lockdown, stage 3 (Dec 11): the public due.json has the first segment's numbers only; a
  // Premium member's comes whole from the Worker (the public one if that fails)
  var duePub = function() { return fetch(dataUrl(SPORT_SLUG + '/due.json')).then(function(r) { return r.json(); }); };
  var RA = window.RTYBAccess;
  // ---- Live scores on Odds and Matchups (Chris, Dec 17; canvas "Live scores", option A): no LIVE word. The corner
  // reads the period and clock where the start time was ("2nd · 4:26"; phones "2Q 4:26", "T3", "HT", "OT"), a small red
  // dot; each team's score right after its name, the leader dark; a finished segment's score as one muted line under a
  // Matchups card ("1Q FINAL · POR 29-23"). ESPN's public scoreboard, every 30 seconds from the visitor's browser,
  // only while a game on the page is under way.
  var LV_PATH = { nba: 'basketball/nba', wnba: 'basketball/wnba', ncaab: 'basketball/mens-college-basketball?groups=50&limit=400',
    nhl: 'hockey/nhl', nfl: 'football/nfl', ncaaf: 'football/college-football?groups=80', mlb: 'baseball/mlb', ncaabase: 'baseball/college-baseball?limit=400' };
  var LV_ALIAS = { ANA: 'ANH', UTAH: 'UTA', NJD: 'NJ', TBL: 'TB', SJS: 'SJ', LAK: 'LA', WAS: 'WSH', GS: 'GS', NO: 'NO', NY: 'NY', SA: 'SA', UTA: 'UTA' };
  var LV = { ev: {}, timer: null, busy: false };
  function lvOn() { return (SECTION === 'games' || SECTION === 'odds') && !!LV_PATH[D && D.sport] && !!window.fetch; }
  function lvOrd(n) { return n + (['th', 'st', 'nd', 'rd'][(n % 100 > 10 && n % 100 < 14) ? 0 : n % 10] || 'th'); }
  // [desktop, phone] for an in-progress or finished game
  function lvStatus(e) {
    var st = e.status || {}, ty = st.type || {}, p = st.period || 0, clk = st.displayClock || '', sp = D.sport;
    if (ty.state === 'post') { var ot = /OT|SO/.exec(ty.shortDetail || ''); return ['Final' + (ot ? ' · ' + ot[0] : ''), 'F' + (ot ? '/' + ot[0] : '')]; }
    if (sp === 'mlb' || sp === 'ncaabase') {
      var m = /^(Top|Bot|Bottom|Mid|Middle|End)\w*\s+(?:of\s+)?(\d+)/i.exec(ty.shortDetail || ty.detail || '');
      if (m) { var h = m[1].charAt(0).toUpperCase(); return [{ T: 'Top', B: 'Bot', M: 'Mid', E: 'End' }[h] + ' ' + lvOrd(+m[2]), h + m[2]]; }
      return [lvOrd(p), String(p)];
    }
    var reg = sp === 'ncaab' ? 2 : sp === 'nhl' ? 3 : 4, unit = sp === 'ncaab' ? 'H' : sp === 'nhl' ? 'P' : 'Q';
    var name = p > reg ? (sp === 'nhl' && p > 4 ? 'SO' : (p - reg > 1 ? (p - reg) + 'OT' : 'OT')) : null;
    if (ty.name === 'STATUS_HALFTIME') return ['Halftime', 'HT'];
    if (ty.name === 'STATUS_END_PERIOD') return ['End ' + (name || lvOrd(p)), 'End ' + (name || p + unit)];
    var c = clk && clk !== '0:00' && clk !== '0.0' ? clk : '';
    return [(name || lvOrd(p)) + (c ? ' · ' + c : ''), (name || p + unit) + (c ? ' ' + c : '')];
  }
  function lvCode(x) { x = String(x || '').toUpperCase(); return LV_ALIAS[x] || x; }
  // the event for one of our games: ESPN's id, else (NHL's own ids) the two teams' codes
  function lvFind(id, away, home) {
    if (LV.ev[String(id)]) return LV.ev[String(id)];
    return LV.ev['c:' + lvCode(tcode(away)) + '@' + lvCode(tcode(home))] || null;
  }
  function lvSides(e) {
    var cs = ((e.competitions || [])[0] || {}).competitors || [], a = null, h = null;
    cs.forEach(function(c) { if (c.homeAway === 'home') h = c; else a = c; });
    return a && h ? [a, h] : null;
  }
  function lvSegPeriods(k) { var n = segPeriods(k); return k === 'f5' ? 5 : n; }
  function lvSpan(t) { return '<span class="lv"><i class="lv-dot" aria-hidden="true"></i><span class="lv-d">' + esc(t[0]) + '</span><span class="lv-m">' + esc(t[1]) + '</span></span>'; }
  function lvApply() {
    if (!lvOn()) return;
    document.querySelectorAll('.game-card.mc[data-game]').forEach(function(card) {
      var e = lvFind(card.getAttribute('data-game'), card.getAttribute('data-away'), card.getAttribute('data-home'));
      var ty = e && ((e.status || {}).type || {});
      if (!e || ty.state === 'pre') return;
      var sides = lvSides(e), st = card.querySelector('th.mc-st');
      if (!sides || !st) return;
      var a = +sides[0].score || 0, h = +sides[1].score || 0;
      // the pill's own score next to the names (Chris, Dec 18: on 1st Quarter, the 1st quarter's final, not the game's)
      var k = card.getAttribute('data-seg'), n = lvSegPeriods(cardSeg(k || 'game')), cur = (e.status || {}).period || 0, segDone = false;
      if (k && k !== 'game') {
        var sum = function(c, from, to) { return (c.linescores || []).slice(from, to).reduce(function(t, x) { return t + (+x.value || 0); }, 0); };
        var half = segPeriods('1h');
        if (k === '2h') { if (cur <= half) return; a = sum(sides[0], half); h = sum(sides[1], half); segDone = ty.state === 'post'; }
        else { a = sum(sides[0], 0, n); h = sum(sides[1], 0, n); segDone = cur > n || ty.state === 'post'; }
      }
      st.innerHTML = k && k !== 'game' && segDone ? '<span class="lv lv-fin">' + esc('Final · ' + segTag(cardSeg(k))) + '</span>'
        : ty.state === 'post' ? '<span class="lv lv-fin">' + esc(lvStatus(e)[0]) + '</span>' : lvSpan(lvStatus(e));
      card.querySelectorAll('.mc-tw').forEach(function(tw, i) {
        var b = tw.querySelector('b.mc-sc');
        if (!b) { b = document.createElement('b'); b.className = 'mc-sc'; tw.appendChild(b); }
        var mine = i === 0 ? a : h, theirs = i === 0 ? h : a;
        b.textContent = mine;
        b.classList.toggle('lv-trail', mine < theirs);
      });
      // on a segment pill the names carry that segment's score, so the old "1Q FINAL · POR 29-23" line goes
      var note = card.querySelector('.lv-seg');
      if (note) note.remove();
    });
    document.querySelectorAll('tbody.ob-game[id^="og-"]').forEach(function(tb) {
      var pr = tb.id.slice(3), g = null;
      (D.games && D.games[todayET()] || []).forEach(function(x) { if (x.away + '-' + x.home === pr) g = x; });
      if (!g) return;
      var e = lvFind(g.id, g.away, g.home), ty = e && ((e.status || {}).type || {});
      if (!e || ty.state === 'pre') return;
      var sides = lvSides(e), clock = tb.querySelector('.ob-clock');
      if (!sides || !clock) return;
      clock.innerHTML = ty.state === 'post' ? '<span class="lv lv-fin">' + esc(lvStatus(e)[0]) + '</span>' : lvSpan(lvStatus(e));
      var a = +sides[0].score || 0, h = +sides[1].score || 0, i = 0;
      tb.querySelectorAll('tr:not(.ob-ghead):not(.ob-mu) > th.ob-c-team').forEach(function(th) {
        if (i > 1) return;
        var mine = i === 0 ? a : h, theirs = i === 0 ? h : a, b = th.querySelector('.lv-sc');
        if (!b) { b = document.createElement('b'); b.className = 'lv-sc'; th.appendChild(b); }
        b.textContent = mine;
        b.classList.toggle('lv-trail', mine < theirs);
        i++;
      });
    });
  }
  function lvPoll() {
    if (!lvOn() || LV.busy || document.hidden) return;
    var day = todayET(), now = Date.now();
    var live = (D.games && D.games[day] || []).some(function(g) { return g.state !== 'final' && g.start && Date.parse(g.start) - now < 10 * 60e3 && now - Date.parse(g.start) < 6 * 3600e3; });
    if (!live) return;
    LV.busy = true;
    var parts = LV_PATH[D.sport].split('?'), url = 'https://site.api.espn.com/apis/site/v2/sports/' + parts[0] + '/scoreboard' + (parts[1] ? '?' + parts[1] : '');
    if (D.schedule !== 'week') url += (url.indexOf('?') < 0 ? '?' : '&') + 'dates=' + day.replace(/-/g, '');
    fetch(url).then(function(r) { return r.ok ? r.json() : null; }).then(function(j) {
      LV.busy = false;
      if (!j) return;
      (j.events || []).forEach(function(e) {
        LV.ev[String(e.id)] = e;
        var s = lvSides(e);
        if (s) LV.ev['c:' + lvCode(s[0].team && s[0].team.abbreviation) + '@' + lvCode(s[1].team && s[1].team.abbreviation)] = e;
      });
      lvApply();
    })['catch'](function() { LV.busy = false; });
  }
  function lvStart() {
    if (LV.timer || !lvOn()) return;
    lvPoll();
    LV.timer = setInterval(lvPoll, 30000);
    document.addEventListener('visibilitychange', function() { if (!document.hidden) lvPoll(); });
    // the page redraws on every pill and date: put the scores back on the new cards
    new MutationObserver(function() { if (!LV.applying) { LV.applying = true; setTimeout(function() { lvApply(); LV.applying = false; }, 0); } })
      .observe(app, { childList: true, subtree: true });
  }
  if (SECTION === 'due') (RA && RA.premiumFile && RA.getState && RA.getState() === 'premium'
      ? RA.premiumFile(SPORT_SLUG + '/due.json').then(function(d) { return d || duePub(); }) : duePub()).then(function(data) {
    DUE = data;
    if (DUE.seasons && DUE.seasons.length) renderDue();
    else app.innerHTML = emptyNote('No graded games yet.');
  }).catch(function(e) {
    app.innerHTML = emptyNote('Couldn&rsquo;t load ' + esc(SPORT_SLUG) + ' data. Try reloading.');
    if (window.console) console.error(e);
  });
  else if (SECTION !== 'hub') fetch(dataUrl(SPORT_SLUG + '/' + DATA_FILE)).then(function(r) { return r.json(); }).then(function(data) {
    D = data;
    lvStart();   // live scores on Odds and Matchups (Dec 17)
    if (SECTION === 'odds') { renderOdds(); return; }   // works from odds.json alone for NHL
    if (!D.segments || !D.segments.length) return;
    if (SECTION === 'games') renderGames();
    else if (SECTION === 'stats') { renderStats(); spMount(renderStats); }
    else if (SECTION === 'splits') { renderSplits(); spMount(renderSplits); }
    else if (SECTION === 'days') { renderDays(); spMount(renderDays); }
    else if (SECTION === 'combos') { renderCombos(); spMount(renderCombos); }
    else if (SECTION === 'edges') { renderEdges(); spMount(renderEdges); }
    else if (SECTION === 'trends') renderTrends();
    else if (SECTION === 'team') renderTeam();
    else if (SECTION === 'teams') { renderTeamsIndex(); spMount(renderTeamsIndex); }
    // the matchup pages are built whole (scripts/matchup_render.js); they don't load this file
    else if (SECTION === 'streaks') renderStreaks();
    else if (SECTION === 'odds') renderOdds();
  }).catch(function(e) {
    if (SECTION !== 'team' && SECTION !== 'teams') app.innerHTML = emptyNote('Couldn&rsquo;t load ' + esc(SPORT_SLUG) + ' data. Try reloading.');
    if (window.console) console.error(e);
  });
})();
