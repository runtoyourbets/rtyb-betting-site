
/* Line Check (Chris, Dec 9): part of assets/access.js (scripts/access.py adds it).
 * Any element with data-lc="slug|gameId|seg|market|pick" gets the badge:
 * Line Check · Agree (the line moved the same way as the bet) or Disagree (the
 * other way), from {slug}/linecheck.json; no real move, no badge (Chris, Dec 9)
 * (scripts/linecheck.py). pick: home | away (spread, moneyline), over | under
 * (total), home-over / away-under... (team total). Hover: one line. Click or
 * tap: the popover (phones: a sheet from the bottom). Pages that draw cards
 * later are covered by a watcher; RTYBLineCheck.scan() runs it by hand. */
(function () {
  if (window.RTYBLineCheck) return;
  var SEG = { '1q': '1st Quarter', '2q': '2nd Quarter', '1h': '1st Half', '2h': '2nd Half', '1p': '1st Period',
              '1i': '1st Inning', 'f5': 'First 5', 'f3': 'First 3', 'game': 'Game' };
  var LINE_WORD = { nhl: 'Puck Line', mlb: 'Run Line', 'college-baseball': 'Run Line' };
  var VERDICT = { agree: 'Agree', disagree: 'Disagree', steady: 'Steady' };
  var cache = {}, pop = null, openChip = null;
  // icons (Chris, Dec 9): a moving line for Line Check, a check (Agree) or an X (Disagree); words only where there's room
  var IC_LINE = '<svg class="lc-ic lc-ic-line" viewBox="0 0 16 16" aria-hidden="true"><path d="M2 12l4-4 3 3 5-6" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/><path d="M10.5 5H14v3.5" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg>';
  var IC_MARK = {
    agree: '<svg class="lc-ic lc-mark" viewBox="0 0 16 16" aria-hidden="true"><circle cx="8" cy="8" r="6.5" fill="none" stroke="currentColor" stroke-width="1.5"/><path d="M5 8.2l2 2 4-4.4" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg>',
    disagree: '<svg class="lc-ic lc-mark" viewBox="0 0 16 16" aria-hidden="true"><circle cx="8" cy="8" r="6.5" fill="none" stroke="currentColor" stroke-width="1.5"/><path d="M5.6 5.6l4.8 4.8M10.4 5.6l-4.8 4.8" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/></svg>'
  };
  function chipInner(v) { return IC_LINE + (IC_MARK[v] || '') + '<span class="lc-v">' + VERDICT[v] + '</span>'; }

  function root() { return (window.RTYBAccess && window.RTYBAccess.root) || '/'; }
  function guest() { try { return window.RTYBAccess && window.RTYBAccess.getState() === 'guest'; } catch (e) { return false; } }
  function esc(s) { return String(s == null ? '' : s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }
  function load(slug) {
    if (!cache[slug]) {
      cache[slug] = fetch(root() + slug + '/linecheck.json', { cache: 'no-cache' })
        .then(function (r) { return r.ok ? r.json() : null; }).catch(function () { return null; });
    }
    return cache[slug];
  }
  function num(n) { return n > 0 ? '+' + n : String(n); }
  function price(p) { return typeof p === 'number' ? num(p) : ''; }
  function pts(n) { return n + (n === 1 ? ' point' : ' points'); }
  function market(slug, m) { return m === 'ats' ? (LINE_WORD[slug] || 'Spread') : m === 'ml' ? 'Moneyline' : m === 'total' ? 'Total' : 'Team Total'; }

  // the card's bet in the file: {g, x (the market's move), pick, side}
  function find(doc, id, seg, m, pick) {
    var g = doc && doc.games && doc.games[id], s = g && g.m[seg], x = s && s[m], side = null;
    if (!x) return null;
    if (m === 'tt') {
      var p = String(pick).split('-'); side = p[0]; pick = p[1]; x = x[side];
      if (!x || (pick !== 'over' && pick !== 'under')) return null;
    }
    return { g: g, x: x, pick: pick, side: side };
  }
  function verdict(m, pick, d) {
    if (!d) return 'steady';
    var want = (m === 'ats' || m === 'ml') ? (pick === 'home' ? 1 : -1) : (pick === 'over' ? 1 : -1);
    return d === want ? 'agree' : 'disagree';
  }
  // the line from the bet's side: [open, now] strings
  function lines(m, e) {
    var x = e.x, p = e.pick;
    if (m === 'ats') {
      var sgn = p === 'home' ? 1 : -1;
      var f = function (r) { return num(r[0] * sgn) + (p === 'home' && r[1] != null ? ' ' + price(r[1]) : ''); };
      return [f(x.o), f(x.n)];
    }
    if (m === 'ml') { var i = p === 'home' ? 1 : 0; return [price(x.o[i]), price(x.n[i])]; }
    var j = p === 'over' ? 1 : 2, w = p === 'over' ? 'o' : 'u';
    var t = function (r) { return w + r[0] + (r[j] != null ? ' ' + price(r[j]) : ''); };
    return [t(x.o), t(x.n)];
  }
  function moveText(m, e) {
    var x = e.x, g = e.g, team = x.d > 0 ? g.h : g.a;
    if (!x.d) return 'No real move yet';
    if (m === 'ats') return x.kind === 'line' ? pts(x.pts) + ' toward ' + team : x.pct + '% in price toward ' + team;
    if (m === 'ml') return x.pct + '% toward ' + team;
    var who = m === 'tt' ? (e.side === 'home' ? g.h : g.a) + ' ' : '';
    if (x.kind === 'line') return who + (x.d > 0 ? 'Up ' : 'Down ') + pts(x.pts);
    return who + x.pct + '% in price to the ' + (x.d > 0 ? 'Over' : 'Under');
  }
  function oneLine(v, what, mv) {
    if (v === 'steady') return 'Line Check: ' + what + ', no real move since it opened.';
    return 'Line Check: ' + what + ' moved ' + mv.charAt(0).toLowerCase() + mv.slice(1) +
      (v === 'agree' ? ', the same way as this bet.' : ', the other way from this bet.');
  }
  function unitsHtml(u) {
    var r = Math.round(u * 100) / 100, t = r > 0.5 ? 'pos' : r < -0.5 ? 'neg' : 'mid';
    return '<span class="lc-u ' + t + '">' + (r > 0 ? '+' : '') + r.toFixed(2) + 'u</span>';
  }

  function chipFor(el, doc) {
    var a = (el.getAttribute('data-lc') || '').split('|');
    if (a.length < 5) return;
    var slug = a[0], id = a[1], seg = a[2], m = a[3], e = find(doc, id, seg, m, a[4]);
    if (!e) return;
    if (!e.x.d) return;   // no real move: no badge (Chris, Dec 9: no Steady)
    var v = verdict(m, e.pick, e.x.d), what = (SEG[seg] || seg) + ' ' + market(slug, m), mv = moveText(m, e);
    var b = document.createElement('button');
    b.type = 'button';
    b.className = 'lc-chip lc-' + v;
    b.setAttribute('aria-haspopup', 'dialog');
    b.setAttribute('aria-expanded', 'false');
    b.title = oneLine(v, what, mv);
    b.setAttribute('aria-label', 'Line Check: ' + VERDICT[v] + '. ' + b.title);
    b.innerHTML = chipInner(v);
    b._lc = { slug: slug, seg: seg, m: m, e: e, v: v, what: what, mv: mv };
    el.appendChild(b);
  }

  function scan(scope) {
    var els = (scope || document).querySelectorAll('[data-lc]:not([data-lc-done])');
    var by = {};
    for (var i = 0; i < els.length; i++) {
      els[i].setAttribute('data-lc-done', '');
      var slug = (els[i].getAttribute('data-lc') || '').split('|')[0];
      if (slug) (by[slug] = by[slug] || []).push(els[i]);
    }
    Object.keys(by).forEach(function (slug) {
      load(slug).then(function (doc) {
        if (!doc) return;
        by[slug].forEach(function (el) { chipFor(el, doc); });
      });
    });
  }

  // ---- the popover
  function close() {
    if (!pop || pop.hidden) return;
    pop.hidden = true;
    if (openChip) { openChip.setAttribute('aria-expanded', 'false'); openChip.focus(); openChip = null; }
  }
  function show(chip) {
    var c = chip._lc, x = c.e.x, ln = lines(c.m, c.e);
    if (!pop) {
      pop = document.createElement('div');
      pop.className = 'lc-pop';
      pop.setAttribute('role', 'dialog');
      pop.hidden = true;
      document.body.appendChild(pop);
      pop.addEventListener('click', function (ev) { if (ev.target.closest('[data-lc-x]')) close(); });
    }
    var rec = '';
    if (x.r) {
      rec = '<div class="lc-row lc-rec"><span>Moves like this</span><span class="nw">' + x.r[0] + '-' + x.r[1] +
            (x.r[2] ? '-' + x.r[2] : '') + (guest() ? '' : ' &middot; ' + unitsHtml(x.r[3])) + '</span></div>';
    }
    pop.innerHTML =
      '<div class="lc-head"><span>Line Check &middot; ' + esc(c.e.g.a + ' @ ' + c.e.g.h) + '</span>' +
      '<button type="button" class="lc-x" data-lc-x aria-label="Close">&times;</button></div>' +
      '<div class="lc-body">' +
      '<p class="lc-verdict"><span class="lc-chip lc-' + c.v + ' lc-static">' + chipInner(c.v) + '</span>' +
      '<span class="lc-what">' + esc(c.what) + '</span></p>' +
      '<p class="lc-def">Line Check compares the line now with where it opened. Agree: it moved the same way as this bet. Disagree: the other way. No real move, no badge.</p>' +
      '<div class="lc-row"><span>Open</span><span class="nw">' + esc(ln[0]) + '</span></div>' +
      '<div class="lc-row"><span>Now</span><span class="nw">' + esc(ln[1]) + '</span></div>' +
      '<div class="lc-row"><span>Move</span><span class="lc-mv lc-mv-' + c.v + '">' + esc(c.mv) + '</span></div>' +
      rec +
      '<p class="lc-note">A move isn\'t a guarantee. A record shows once a kind of move has 30 or more bets.</p>' +
      '<a class="lc-more" href="' + root() + 'betting-guides/glossary/#line-check">What Line Check means</a>' +
      '</div>';
    pop.setAttribute('aria-label', 'Line Check, ' + c.what);
    pop.hidden = false;
    if (openChip) openChip.setAttribute('aria-expanded', 'false');
    openChip = chip;
    chip.setAttribute('aria-expanded', 'true');
    var phone = window.matchMedia('(max-width: 720px)').matches;
    pop.classList.toggle('lc-sheet', phone);
    if (phone) { pop.style.left = pop.style.top = ''; }
    else {
      var r = chip.getBoundingClientRect(), w = pop.offsetWidth, h = pop.offsetHeight;
      var left = Math.max(8, Math.min(r.left, document.documentElement.clientWidth - w - 8));
      var top = r.bottom + 8 + h > window.innerHeight && r.top - h - 8 > 0 ? r.top - h - 8 : r.bottom + 8;
      pop.style.left = (left + window.scrollX) + 'px';
      pop.style.top = (top + window.scrollY) + 'px';
    }
    var x0 = pop.querySelector('.lc-x');
    if (x0) x0.focus();
  }

  document.addEventListener('click', function (ev) {
    var chip = ev.target.closest && ev.target.closest('.lc-chip:not(.lc-static)');
    if (chip && chip._lc) {
      ev.preventDefault(); ev.stopPropagation();
      if (openChip === chip && pop && !pop.hidden) close(); else show(chip);
      return;
    }
    if (pop && !pop.hidden && !pop.contains(ev.target)) close();
  }, true);
  document.addEventListener('keydown', function (ev) { if (ev.key === 'Escape') close(); });
  window.addEventListener('resize', close);

  var queued = false;
  function soon() {
    if (queued) return;
    queued = true;
    (window.requestAnimationFrame || setTimeout)(function () { queued = false; scan(); });
  }
  function start() {
    scan();
    if (window.MutationObserver) new MutationObserver(soon).observe(document.body, { childList: true, subtree: true });
  }
  window.RTYBLineCheck = { scan: scan };
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start); else start();
})();
