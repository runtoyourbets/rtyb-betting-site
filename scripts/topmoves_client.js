/* Line Check: Top Moves (Chris, Dec 10): part of assets/access.js (scripts/access.py adds it).
 * Draws into any <section data-top-moves data-tm-sports='[[slug, label], ...]'>: the biggest line moves
 * since the open, one per game (its biggest), games still to start first (a game drops off at its start,
 * the next slides up; fewer than 5 to come: the most recent started games fill the row, marked Started,
 * Chris Dec 13), the soonest day with a move to come (football: the week's), 5 at most (phones 3, no arrows; Chris Dec 10), ranked
 * by size (spreads and totals: points x2; moneylines and price-only moves: no-vig % / 2), the earlier
 * start on a tie. Pills: the sports (Home, when 2+ have moves), then All + each segment with a move.
 * 5 at a time on a computer, 3 on phones, arrows for the rest. data-tm-link: an "All {sport} moves"
 * link to the Odds page's #top-moves (Home, hubs). No move anywhere: the section stays hidden, and so
 * does the Odds page's chip (a[data-tm-chip]). From {slug}/linecheck.json (scripts/linecheck.py). */
(function () {
  if (window.RTYBTopMoves) return;
  window.RTYBTopMoves = true;
  var SEG = { '1q': '1Q', '2q': '2Q', '1h': '1H', '2h': '2H', '1p': '1P', '1i': '1ST INN', 'f5': 'F5', 'f3': 'F3', 'game': 'GAME' };
  var SEG_NAME = { '1q': '1st Quarter', '1h': '1st Half', '2h': '2nd Half', '1p': '1st Period', '1i': '1st Inning', 'f5': 'First 5', 'f3': 'First 3', 'game': 'Game' };
  var SEG_ORDER = ['1p', '1i', 'f3', 'f5', '1q', '1h', '2q', '2h', 'game'];
  var WEEKLY = { nfl: 1, ncaaf: 1 };
  var NEED_BOOKS = { ncaab: 2, ncaaf: 2, ncaabase: 2 };
  var cache = {};

  function root() { return (window.RTYBAccess && window.RTYBAccess.root) || '/'; }
  function esc(s) { return String(s == null ? '' : s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }
  function sgn(x) { var r = Math.round(x * 10) / 10; return r === 0 ? 'PK' : (r > 0 ? '+' : '') + r; }
  function price(p) { return typeof p === 'number' ? (p > 0 ? '+' : '') + Math.round(p) : ''; }
  function load(slug) {
    if (!cache[slug]) {
      cache[slug] = fetch(root() + slug + '/linecheck.json', { cache: 'no-cache' })
        .then(function (r) { return r.ok ? r.json() : null; }).catch(function () { return null; });
    }
    return cache[slug];
  }
  function logo(L, slug, code, size) {
    var info = (L.logos || {})[slug] || ['', ''], kind = info[0], st = ' style="width:' + size + 'px;height:' + size + 'px"';
    if (kind === 'svg') {
      var b = root() + 'assets/logos/' + slug + '_';
      return '<span class="tlogo"' + st + '><img class="tl-light" src="' + b + 'light.svg" alt="" loading="lazy"><img class="tl-dark" src="' + b + 'dark.svg" alt="" loading="lazy"></span>';
    }
    if (kind === 'd' || kind === 'l') {
      var p = root() + 'assets/logos/' + L.sport + '/' + slug;
      return kind === 'd'
        ? '<span class="tlogo"' + st + '><img class="tl-light" src="' + p + '.png" alt="" loading="lazy"><img class="tl-dark" src="' + p + '-dark.png" alt="" loading="lazy"></span>'
        : '<span class="tlogo"' + st + '><img src="' + p + '.png" alt="" loading="lazy"></span>';
    }
    var hex = (info[1] || '5B6674').replace('#', '');
    var r = parseInt(hex.slice(0, 2), 16), g = parseInt(hex.slice(2, 4), 16), bl = parseInt(hex.slice(4, 6), 16);
    var fg = (0.299 * r + 0.587 * g + 0.114 * bl) > 150 ? '#111' : '#FFF';
    return '<span class="team-badge" style="width:' + size + 'px;height:' + size + 'px;background:#' + hex + ';color:' + fg + '">' + esc(code) + '</span>';
  }
  function when(st) {
    if (!st) return '';
    var d = new Date(st), opts = { timeZone: 'America/New_York' };
    var day = d.toLocaleDateString('en-US', Object.assign({ weekday: 'short' }, opts));
    var today = new Date().toLocaleDateString('en-US', Object.assign({ weekday: 'short' }, opts));
    var t = d.toLocaleTimeString('en-US', Object.assign({ hour: 'numeric', minute: '2-digit' }, opts));
    return (day === today ? '' : day + ' ') + t + ' ET';
  }

  // every game's biggest move per segment, still to start; {seg: [rows]} plus 'all'
  function moves(L) {
    var now = Date.now(), bySeg = {}, all = [], pastSeg = {}, pastAll = [];
    Object.keys(L.games || {}).forEach(function (id) {
      var g = L.games[id], past = !!(g.st && Date.parse(g.st) <= now);
      if (NEED_BOOKS[L.sport] && g.nb != null && g.nb < NEED_BOOKS[L.sport]) return;
      var bestAll = null;
      Object.keys(g.m || {}).forEach(function (seg) {
        var ms = g.m[seg], best = null;
        ['ats', 'ml', 'total'].forEach(function (m) {
          var x = ms[m];
          if (!x || !x.d) return;
          var size = x.kind === 'line' ? x.pts * 2 : (x.pct || 0) / 2;
          if (!best || size > best.size) best = { id: id, g: g, seg: seg, m: m, x: x, size: size, past: past };
        });
        if (best) {
          var bs = past ? pastSeg : bySeg;
          (bs[seg] = bs[seg] || []).push(best);
          if (!bestAll || best.size > bestAll.size) bestAll = best;
        }
      });
      if (bestAll) (past ? pastAll : all).push(bestAll);
    });
    // games still to start first; fewer than 5: the most recent games that already started fill the row
    // (Chris, Dec 13: keep it filled), the latest day first, biggest move first
    function trim(list, past) {
      if (list.length && !WEEKLY[L.sport]) {   // the soonest day with a move to come
        var first = list.map(function (r) { return r.g.day || ''; }).sort()[0];
        list = list.filter(function (r) { return (r.g.day || '') === first; });
      }
      list.sort(function (a, b) { return b.size - a.size || ((a.g.st || '') < (b.g.st || '') ? -1 : 1); });
      list = list.slice(0, 5);
      if (list.length < 5 && past && past.length) {
        past = past.slice().sort(function (a, b) { return (b.g.day || '') < (a.g.day || '') ? -1 : (b.g.day || '') > (a.g.day || '') ? 1 : b.size - a.size; });
        list = list.concat(past.slice(0, 5 - list.length));
      }
      return list;
    }
    var out = { all: trim(all, pastAll) };
    Object.keys(bySeg).concat(Object.keys(pastSeg)).forEach(function (s) { if (!out[s]) out[s] = trim(bySeg[s] || [], pastSeg[s]); });
    return out;
  }

  function card(L, r) {
    var g = r.g, x = r.x, m = r.m, up = x.d > 0, sp = L.sport;
    var word = m === 'ml' ? 'ML' : m === 'total' ? 'O/U' : (sp === 'nhl' ? 'PL' : (sp === 'mlb' || sp === 'ncaabase') ? 'RL' : 'ATS');
    var who, from, to, tone = '', say;
    if (m === 'total') {
      who = '<span class="tm-logos">' + logo(L, g.as, g.a, 22) + logo(L, g.hs, g.h, 22) + '</span><span class="tm-who">' + esc(g.a) + ' / ' + esc(g.h) + '</span>';
      from = x.kind === 'line' ? String(x.o[0]) : x.o[0] + ' ' + price(x.o[up ? 1 : 2]);
      to = x.kind === 'line' ? String(x.n[0]) : x.n[0] + ' ' + price(x.n[up ? 1 : 2]);
      tone = up ? ' tm-over' : ' tm-under';
      say = up ? 'Over' : 'Under';   // the arrow + the word (Chris, Dec 10)
    } else {
      var home = x.d > 0, slug = home ? g.hs : g.as, code = home ? g.h : g.a, opp = home ? g.a : g.h;
      who = '<span class="tm-logos">' + logo(L, slug, code, 24) + '</span><span class="tm-who">' + esc(code) + '</span><span class="tm-opp">' + (home ? 'vs ' : '@ ') + esc(opp) + '</span>';
      if (m === 'ml') { from = price(x.o[home ? 1 : 0]); to = price(x.n[home ? 1 : 0]); }
      else {
        var s = home ? 1 : -1;
        from = sgn(s * x.o[0]); to = sgn(s * x.n[0]);
        if (x.kind !== 'line') { from += ' ' + price(x.o[1]); to += ' ' + price(x.n[1]); }
      }
      say = nm(L, slug, code);   // +1.5 -> -3 Midshipmen: the nickname of the side it moved to (Chris, Dec 10)
    }
    var arrow = m === 'total' ? '<svg class="tm-ar' + tone + '" viewBox="0 0 24 24" width="14" height="14" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round">' +
      (up ? '<path d="M12 19V5M6 11l6-6 6 6"/>' : '<path d="M12 5v14M6 13l6 6 6-6"/>') + '</svg>' : '';
    var tip = m === 'total' ? 'Moved to the ' + say + ' since the open' : 'Moved toward ' + nm(L, slug, code) + ' since the open';
    return '<div class="st-card tm-card" role="group" aria-label="' + esc(tip) + '" title="' + esc(tip) + '">' +
      '<span class="tm-top"><span class="bn-label">' + (SEG[r.seg] || esc(r.seg.toUpperCase())) + ' ' + word + '</span><span class="tm-when">' + esc(r.past ? 'Started' : when(g.st)) + '</span></span>' +
      '<span class="tm-team">' + who + '</span>' +
      '<span class="tm-mv"><span class="tm-from">' + esc(from) + '</span><span class="tm-to">&rarr; ' + esc(to) + '</span>' + arrow + (say ? '<span class="tm-say' + tone + '">' + esc(say) + '</span>' : '') + '</span></div>';
  }

  // every team's nickname, college too (linecheck.json names; Chris, Dec 10: the code sits by the logo on top)
  function nm(L, slug, code) { return (L.names && L.names[slug]) || code; }

  function pills(name, items, cur, attr) {
    return '<div class="fr-pills tm-pills" role="group" aria-label="' + esc(name) + '">' + items.map(function (it) {
      return '<button type="button" class="seg-btn" ' + attr + '="' + esc(it[0]) + '" aria-pressed="' + (it[0] === cur) + '">' + esc(it[1]) + '</button>';
    }).join('') + '</div>';
  }

  function mount(sec) {
    if (sec.getAttribute('data-tm-done')) return;
    sec.setAttribute('data-tm-done', '1');
    var sports = [];
    try { sports = JSON.parse(sec.getAttribute('data-tm-sports') || '[]'); } catch (e) {}
    var link = sec.hasAttribute('data-tm-link'), body = sec.querySelector('.tm-body');
    if (!sports.length || !body) return;
    Promise.all(sports.map(function (s) { return load(s[0]); })).then(function (docs) {
      var have = [];
      docs.forEach(function (L, i) {
        if (!L) return;
        var mv = moves(L);
        if (mv.all.length) have.push({ slug: sports[i][0], label: sports[i][1], L: L, mv: mv });
      });
      if (!have.length) return;
      var chip = document.querySelector('a[data-tm-chip]');
      if (chip) chip.hidden = false;
      var S = have[0], seg = 'all';
      function per() { return window.matchMedia('(min-width: 900px)').matches ? 5 : 3; }
      function draw() {
        var segs = SEG_ORDER.filter(function (k) { return (S.mv[k] || []).length; });
        if (seg !== 'all' && segs.indexOf(seg) === -1) seg = 'all';
        var list = (S.mv[seg] || []).slice(0, per());
        var head = (have.length > 1 ? pills('Sport', have.map(function (h) { return [h.slug, h.label]; }), S.slug, 'data-tm-sport') : '') +
          (segs.length > 1 ? pills('Segment', [['all', 'All']].concat(segs.map(function (k) { return [k, SEG_NAME[k] || k]; })), seg, 'data-tm-seg') : '');
        var more = link ? '<div class="fr-links"><a class="fr-more" href="' + root() + S.slug + '/odds/#top-moves">All ' + esc(S.label) + ' moves &rarr;</a></div>' : '';
        body.innerHTML = '<div class="tm-bar">' + head + '</div>' +
          '<div class="tm-cards">' + list.map(function (r) { return card(S.L, r); }).join('') + '</div>' +
          '<p class="tm-note">The biggest line moves since the open, one per game. Games still to come first; when there are fewer than 5, earlier games fill in, marked Started.</p>' + more;
      }
      body.onclick = function (e) {
        var t = e.target.closest('[data-tm-seg],[data-tm-sport]');
        if (!t || t.disabled) return;
        if (t.hasAttribute('data-tm-seg')) seg = t.getAttribute('data-tm-seg');
        else { S = have.filter(function (h) { return h.slug === t.getAttribute('data-tm-sport'); })[0] || S; seg = 'all'; }
        draw();
      };
      draw();
      sec.hidden = false;
      window.matchMedia('(min-width: 900px)').addEventListener('change', draw);
    });
  }
  function scan() { document.querySelectorAll('section[data-top-moves]').forEach(mount); }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', scan); else scan();
})();
