/* Bet it or fade it (Chris, Dec 13; scripts/best_bets.py): why bet / fade each team and why the
 * Over / Under, from {slug}/betfade.json (the free lines of each box and the count of the rest).
 * Premium members get every line (premium/{slug}/betfade.json through the Worker's /premium/file).
 * Team pages: that team's two boxes after Games. Matchup pages: Team | Team | Total pills after Odds.
 * Best Bets articles: the section is written into the page; Premium members get the full boxes.
 * Part of assets/access.js (scripts/access.py). */
(function() {
  'use strict';
  if (!document.querySelector || !window.fetch) return;
  var MARK = { up: '+', down: '-', over: 'O', under: 'U' };
  function esc(s) { return String(s == null ? '' : s).replace(/[&<>"']/g, function(c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]; }); }
  function root() { var RA = window.RTYBAccess; return (RA && RA.root) || '/'; }
  function rel(path) { return root() + String(path || '').replace(/^\//, ''); }
  function premium() { var RA = window.RTYBAccess; return !!(RA && RA.getState && RA.getState() === 'premium' && RA.premiumFile); }
  function track(name, extra) { if (window.gtag) window.gtag('event', name, extra || {}); }

  function box(title, items, more) {
    var rows = (items || []).map(function(it) {
      return '<li class="bf-li"><span class="bf-mk bf-' + esc(it.k) + '" aria-hidden="true">' + (MARK[it.k] || '+') + '</span><span class="bf-t">' + esc(it.t) +
        (it.href ? ' <a class="bf-go" href="' + esc(rel(it.href)) + '">' + esc(it.link) + ' &rarr;</a>' : '') + '</span></li>';
    }).join('') || '<li class="bf-li bf-none">Nothing in the numbers for this one yet.</li>';
    return '<div class="bf-box"><h3 class="bf-h">' + esc(title) + '</h3><ul class="bf-ul">' + rows + '</ul>' +
      (more ? '<p class="bf-lock"><b>+' + more + ' more</b> for Premium members</p>' : '') + '</div>';
  }
  // pub: {boxes: {b: {free, more}}}; full: {boxes: {b: [items]}} (Premium)
  function items(g, b, full) { return full ? (full.boxes[b] || []) : ((g.boxes[b] || {}).free || []); }
  function more(g, b, full) { return full ? 0 : ((g.boxes[b] || {}).more || 0); }
  function titles(g) {
    return { bet_a: 'Why bet the ' + g.an + '?', fade_a: 'Why fade the ' + g.an + '?', bet_h: 'Why bet the ' + g.hn + '?',
      fade_h: 'Why fade the ' + g.hn + '?', over: 'Why bet the Over?', under: 'Why bet the Under?' };
  }
  function pair(g, full, a, b) {
    var T = titles(g);
    return '<div class="bf-row">' + box(T[a], items(g, a, full), more(g, a, full)) + box(T[b], items(g, b, full), more(g, b, full)) + '</div>';
  }
  function day(iso) {
    try { return new Date(iso).toLocaleDateString('en-US', { weekday: 'long', timeZone: 'America/New_York' }); } catch (e) { return ''; }
  }

  function load(slug) {
    var pub = fetch(rel(slug + '/betfade.json'), { cache: 'no-cache' }).then(function(r) { return r.ok ? r.json() : null; })['catch'](function() { return null; });
    var prem = premium() ? window.RTYBAccess.premiumFile(slug + '/betfade.json') : Promise.resolve(null);
    return Promise.all([pub, prem]).then(function(x) { return { pub: (x[0] && x[0].games) || {}, full: (x[1] && x[1].games) || null }; });
  }
  function soonest(games, test) {
    var best = null, bid = null;
    Object.keys(games).forEach(function(id) {
      var g = games[id];
      if (test(g) && (!best || String(g.start) < String(best.start))) { best = g; bid = id; }
    });
    return best ? { id: bid, g: best } : null;
  }
  function here(path) { var p = location.pathname; return !!path && p.slice(-path.length) === path; }

  function article(el) {
    var parts = (el.getAttribute('data-betfade') || '').split('|');
    if (!premium()) return;
    load(parts[0]).then(function(d) {
      var full = d.full && d.full[parts[1]], g = d.pub[parts[1]];
      if (!full || !g) return;
      el.querySelectorAll('.bf-row').forEach(function(r) { r.remove(); });
      el.insertAdjacentHTML('beforeend', pair(g, full, 'bet_a', 'fade_a') + pair(g, full, 'bet_h', 'fade_h') + pair(g, full, 'over', 'under'));
    });
  }

  function teamPage(slug) {
    var after = document.getElementById('tp-games');
    if (!after) return;
    load(slug).then(function(d) {
      var hit = soonest(d.pub, function(g) { return here(g.at) || here(g.ht); });
      if (!hit) return;
      var g = hit.g, full = d.full && d.full[hit.id], home = here(g.ht);
      var name = home ? g.hn : g.an, a = home ? 'bet_h' : 'bet_a', b = home ? 'fade_h' : 'fade_a';
      var html = '<section class="mx-sec bf" id="bet-or-fade"><h2 class="bf-title">Bet or fade the ' + esc(name) + ' ' + esc(day(g.start)) + '?</h2>' +
        '<p class="bf-sub">' + esc(g.ac) + ' @ ' + esc(g.hc) + '. The case for and against, from our numbers.</p>' + pair(g, full, a, b) +
        (g.art ? '<a class="bf-link" href="' + esc(rel(g.art)) + '" data-bf-art>Read CD&rsquo;s Best Bets for this game &rarr;</a>' : (g.mu ? '<a class="bf-link" href="' + esc(rel(g.mu)) + '">The full matchup &rarr;</a>' : '')) + '</section>';
      after.insertAdjacentHTML('afterend', html);
    });
  }

  function matchupPage(slug) {
    var after = document.getElementById('mx-odds') || document.getElementById('mx-game');
    if (!after) return;
    load(slug).then(function(d) {
      var hit = soonest(d.pub, function(g) { return here(g.mu); });
      if (!hit) return;
      var g = hit.g, full = d.full && d.full[hit.id];
      var panes = { a: pair(g, full, 'bet_a', 'fade_a'), h: pair(g, full, 'bet_h', 'fade_h'), t: pair(g, full, 'over', 'under') };
      var html = '<section class="mx-sec bf" id="bet-or-fade"><h2 class="bf-title">Bet it or fade it</h2>' +
        '<p class="bf-sub">The case for and against each side and the total, from our numbers. Every line links to where the number lives.</p>' +
        '<div class="bf-pills" role="group" aria-label="Side"><button type="button" data-bf="a" aria-pressed="true">' + esc(g.an) + '</button>' +
        '<button type="button" data-bf="h" aria-pressed="false">' + esc(g.hn) + '</button><button type="button" data-bf="t" aria-pressed="false">Total</button></div>' +
        '<div data-bf-pane>' + panes.a + '</div>' +
        (g.art ? '<a class="bf-link" href="' + esc(rel(g.art)) + '" data-bf-art>Read CD&rsquo;s Best Bets for this game &rarr;</a>' : '') + '</section>';
      after.insertAdjacentHTML('afterend', html);
      var sec = document.getElementById('bet-or-fade');
      sec.addEventListener('click', function(e) {
        var b = e.target.closest('[data-bf]');
        if (!b) return;
        sec.querySelectorAll('[data-bf]').forEach(function(x) { x.setAttribute('aria-pressed', String(x === b)); });
        sec.querySelector('[data-bf-pane]').innerHTML = panes[b.getAttribute('data-bf')];
      });
    });
  }

  function start() {
    var art = document.querySelector('[data-betfade][data-bf-static]');
    if (art) article(art);
    var m = location.pathname.match(/\/([a-z-]+)\/(teams|matchups)\/[^\/]+\/$/);
    if (m && !art) {
      if (m[2] === 'teams') teamPage(m[1]); else matchupPage(m[1]);
    }
    // what readers click on Best Bets articles (Google Analytics)
    document.addEventListener('click', function(e) {
      var a = e.target.closest && e.target.closest('a');
      if (!a) return;
      var bb = a.closest('[data-bb]'), card = a.closest('.bb-card, .bb-feat');
      if (bb) track('best_bets_click', { article: bb.getAttribute('data-bb'), link: (a.textContent || '').trim().slice(0, 60), href: a.getAttribute('href') });
      else if (card) track('best_bets_card', { href: a.getAttribute('href'), sport: card.getAttribute('data-sp') || '' });
      else if (a.hasAttribute('data-bf-art')) track('best_bets_from', { page: location.pathname });
    }, true);
    var self = document.querySelector('[data-bb]');
    if (self) track('best_bets_view', { article: self.getAttribute('data-bb') });
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start); else start();
})();
