/* Top 5, then Premium (Chris, Dec 14): the ranked boards (Teams index, Conference Leaders, Day of Week
 * Teams, Combos Teams, the league Splits board) show Guest and Free the first 5 rows of whatever sort or
 * filter is on, then a gold Premium bar and a few blurred rows; the rest stay off the page. Premium and
 * Comp see everything. The team pages keep every number open.
 *
 * Mark a list's row holder (a <tbody> or a <ul>) with data-pm-top="5" and data-pm-what="Every team, every day, sorted your way." (the bar's whole line). This script watches for them, and again after every sort, filter
 * or redraw (a MutationObserver), so the page code never has to count rows itself.
 * A display lock: the numbers come from the free data.json, like the team pages.
 */
(function() {
  'use strict';
  var BLURRED = 6;   // blurred rows under the bar; the rest hidden
  var busy = false, OBS = null;

  function state() {
    var A = window.RTYBAccess;
    if (A && A.getState) return A.getState();
    var h = document.documentElement.classList;
    return h.contains('rtyb-premium') ? 'premium' : h.contains('rtyb-signed-in') ? 'free' : 'guest';
  }
  function root() {
    var s = document.querySelector('script[src*="assets/access.js"]');
    try { return new URL(s.src, location.href).pathname.replace(/assets\/access\.js$/, ''); } catch (e) { return '/'; }
  }
  function esc(s) { return String(s).replace(/[&<>"]/g, function(c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }

  function bar(box, st) {
    var guest = st === 'guest', what = box.getAttribute('data-pm-what') || 'Every row, sorted your way.';
    var href = root() + (guest ? 'register/' : 'pricing/') + '?next=' + encodeURIComponent(location.pathname);
    var html = '<div class="pm-bar"><span class="pm-bar-tag">Premium</span>' +
      '<span class="pm-bar-txt">' + esc(what) + '</span>'   // the whole line (Chris, Dec 14: option 7, "Every team, every segment, sorted your way.") +
      '<a class="pm-bar-go" href="' + href + '">' + (guest ? 'Join free' : 'Go Premium') + ' &rarr;</a></div>';
    if (box.tagName === 'TBODY') {
      var t = box.closest('table'), n = 0;
      var hr = t && t.tHead && t.tHead.rows[0];
      if (hr) [].forEach.call(hr.cells, function(c) { n += c.colSpan || 1; });
      var tr = document.createElement('tr');
      tr.className = 'pm-bar-row';
      tr.innerHTML = '<td colspan="' + (n || 20) + '">' + html + '</td>';
      return tr;
    }
    var li = document.createElement(box.tagName === 'UL' || box.tagName === 'OL' ? 'li' : 'div');
    li.className = 'pm-bar-row';
    li.innerHTML = html;
    return li;
  }

  function gate(box) {
    var st = state(), top = +box.getAttribute('data-pm-top') || 5;
    var old = box.querySelectorAll(':scope > .pm-bar-row');
    for (var i = 0; i < old.length; i++) old[i].remove();
    var kids = [].filter.call(box.children, function(x) { return !x.hidden || x.classList.contains('pm-cut'); });
    if (st === 'premium') {
      kids.forEach(function(x) { x.classList.remove('pm-lockrow'); if (x.classList.contains('pm-cut')) { x.classList.remove('pm-cut'); x.hidden = false; } x.removeAttribute('aria-hidden'); });
      return;
    }
    kids.forEach(function(x, i) {
      var lock = i >= top, cut = i >= top + BLURRED;
      x.classList.toggle('pm-lockrow', lock && !cut);
      if (lock) x.setAttribute('aria-hidden', 'true'); else x.removeAttribute('aria-hidden');
      if (cut) { x.classList.add('pm-cut'); x.hidden = true; }
      else if (x.classList.contains('pm-cut')) { x.classList.remove('pm-cut'); x.hidden = false; }
    });
    if (kids.length > top) box.insertBefore(bar(box, st), kids[top]);
  }

  function run() {
    if (busy) return;
    busy = true;
    try { [].forEach.call(document.querySelectorAll('[data-pm-top]'), gate); }
    finally { if (OBS) OBS.takeRecords(); busy = false; }   // our own changes never queue another pass
  }
  var queued = false;
  function soon() { if (queued || busy) return; queued = true; setTimeout(function() { queued = false; run(); }, 0); }   // not requestAnimationFrame: it never fires in a background tab

  function start() {
    run();
    if (window.MutationObserver) {
      OBS = new MutationObserver(function(ms) {
        if (busy) return;
        for (var i = 0; i < ms.length; i++) {
          var t = ms[i].target;
          if (t.nodeType === 1 && (t.hasAttribute('data-pm-top') || t.querySelector && t.querySelector('[data-pm-top]') || t.closest && t.closest('[data-pm-top]'))) { soon(); return; }
        }
      });
      OBS.observe(document.body, { childList: true, subtree: true, attributes: true, attributeFilter: ['hidden'] });
      new MutationObserver(soon).observe(document.documentElement, { attributes: true, attributeFilter: ['class'] });
    }
    document.addEventListener('rtyb-access', soon);
    // Google Analytics (Chris, Dec 14): which board's Premium bar gets the click (content/analytics.html rtybTrack)
    document.addEventListener('click', function(e) {
      var a = e.target.closest && e.target.closest('.pm-bar-go');
      if (!a || !window.rtybTrack) return;
      var box = a.closest('[data-pm-top]');
      window.rtybTrack('premium_bar_click', { page: location.pathname, board: (box && box.getAttribute('data-pm-what')) || 'Day of Week segments', state: state() });
    });
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start); else start();
})();
