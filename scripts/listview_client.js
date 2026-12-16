/* Cards | List (Chris, Dec 9): part of assets/access.js (scripts/access.py adds it).
 * On a sport's own Picks, Streaks and Trends pages only (Chris, Dec 9: never Home, the arenas,
 * the index or conference pages), every card grid gets a Cards | List switch at the right of
 * its section's header (Picks: its filters). The choice is
 * one site-wide setting, remembered in this browser (localStorage rtyb-view), Cards
 * by default. List is the same cards drawn as rows by template.html's .lv-list rules,
 * so every lock (assets/access.js), Line Check badge and link works the same in both.
 * A trend row shows its first game and "+2 more"; a click on the row opens the rest.
 * The sport chip shows only where a grid mixes sports (the All pills). List pages 5 at a time
 * (config pager list_first / list_step), Cards 3. Matchup Trends (.mt-grid) too. */
(function () {
  if (window.RTYBListView) return;
  var KEY = 'rtyb-view', html = document.documentElement;
  var IC_CARDS = '<svg viewBox="0 0 14 14" aria-hidden="true"><rect x="1" y="1" width="5" height="5" rx="1" fill="currentColor"/><rect x="8" y="1" width="5" height="5" rx="1" fill="currentColor"/><rect x="1" y="8" width="5" height="5" rx="1" fill="currentColor"/><rect x="8" y="8" width="5" height="5" rx="1" fill="currentColor"/></svg>';
  var IC_LIST = '<svg viewBox="0 0 14 14" aria-hidden="true"><rect x="1" y="2" width="12" height="2" rx="1" fill="currentColor"/><rect x="1" y="6" width="12" height="2" rx="1" fill="currentColor"/><rect x="1" y="10" width="12" height="2" rx="1" fill="currentColor"/></svg>';
  function get() { try { return localStorage.getItem(KEY) === 'list' ? 'list' : 'cards'; } catch (e) { return 'cards'; } }
  // only a sport's own Picks, Streaks and Trends pages (Chris, Dec 9): never Home, the arenas,
  // the index pages or the conference pages, which keep their cards
  function allowed() {
    return !!document.querySelector('#sportApp[data-section="trends"], #sportApp[data-section="streaks"], .pk[data-pk-src]');
  }
  function apply(v) {
    html.classList.toggle('lv-list', v === 'list' && allowed());
    document.querySelectorAll('.lv-sw [data-lv]').forEach(function (b) { b.setAttribute('aria-pressed', String(b.getAttribute('data-lv') === v)); });
  }
  function set(v) {
    try { localStorage.setItem(KEY, v); } catch (e) {}
    apply(v);
    if (window.RTYBAccess && window.RTYBAccess.apply) window.RTYBAccess.apply();   // the pager: 5 at a time in List, 3 in Cards
  }
  function kind(g) {
    if (g.querySelector(':scope > .pk-card')) return 'picks';
    if (g.querySelector(':scope > .tr-card')) return 'trends';
    if (g.querySelector(':scope > .gt-card')) return 'goalies';   // Goalie / Pitcher Trends (Chris, Dec 10)
    if (g.querySelector(':scope > .ixs-card')) return 'streaks';
    if (g.querySelector(':scope > .mt-game')) return 'matchups';
    return '';
  }
  function sw() {
    return '<div class="lv-sw" role="group" aria-label="View">' +
      '<button type="button" class="seg-btn" data-lv="cards" aria-pressed="false">' + IC_CARDS + '<span>Cards</span></button>' +
      '<button type="button" class="seg-btn" data-lv="list" aria-pressed="false">' + IC_LIST + '<span>List</span></button></div>';
  }
  // where the switch goes: the page head on index pages, the Picks filters on a sport's Picks page,
  // else the section's own header (or a bar right above the grid)
  function home(g) {
    var ix = g.closest('.ix');
    if (ix) return { scope: ix, head: ix.querySelector('.ix-head') };
    var pk = g.closest('.pk');
    if (pk) return { scope: pk, head: pk.querySelector('.pk-filters') };
    var sec = g.closest('section') || g.parentNode;
    return { scope: sec, head: sec.querySelector(':scope > .fr-head, :scope > .tph, :scope > h2') };
  }
  function place(g) {
    if (g.closest('.ht-blur')) return;   // the locked rest under a grid: styled, no switch of its own
    var h = home(g);
    if (!h.scope || h.scope.querySelector('.lv-sw')) return;
    // Picks: on the All | Segment row, at its right (Chris, Dec 15: it sat alone on its own row)
    var pkRow = h.head && h.head.querySelector('[data-pkf="mode"]');
    if (pkRow) { h.head.classList.add('lv-head'); pkRow.classList.add('pk-moderow'); pkRow.insertAdjacentHTML('beforeend', sw()); }
    else if (h.head) { h.head.classList.add('lv-head'); h.head.insertAdjacentHTML('beforeend', sw()); }
    else g.insertAdjacentHTML('beforebegin', '<div class="lv-bar">' + sw() + '</div>');
    apply(get());
  }
  function sportOf(c) {
    var s = c.getAttribute('data-sp');
    if (s) return s;
    var l = c.querySelector('[data-lc]');
    return l ? l.getAttribute('data-lc').split('|')[0] : '';
  }
  function scan() {
    if (!allowed()) return;
    document.querySelectorAll('.tr-cards, .sl-cards, .mt-grid').forEach(function (g) {
      var k = kind(g);
      if (!k) return;
      g.setAttribute('data-lv-kind', k);
      place(g);
      var cards = [].slice.call(g.children), seen = {};
      cards.forEach(function (c) { var s = sportOf(c); if (s) seen[s] = 1; });
      var mixed = Object.keys(seen).length > 1;
      g.classList.toggle('lv-mixed', mixed);
      cards.forEach(function (c) {
        if (k === 'picks' && c.getAttribute('data-sp') && !c.querySelector(':scope > .lv-sp'))
          c.insertAdjacentHTML('afterbegin', '<span class="lv-sp">' + c.getAttribute('data-sp') + '</span>');
        if (k !== 'trends') return;
        var rows = c.querySelector('.tr-rows');
        if (!rows) return;
        var n = rows.querySelectorAll(':scope > .tr-row:not([hidden])').length - 1;
        if (n > 0) rows.setAttribute('data-lv-n', '+' + n + ' more'); else rows.removeAttribute('data-lv-n');
      });
    });
  }
  document.addEventListener('click', function (e) {
    var b = e.target.closest && e.target.closest('.lv-sw [data-lv]');
    if (b) { set(b.getAttribute('data-lv')); return; }
    if (!html.classList.contains('lv-list')) return;
    var c = e.target.closest && e.target.closest('[data-lv-kind="trends"] > .tr-card');
    if (!c || c.classList.contains('acc-lock') || e.target.closest('a, button, .lc-chip, .lc-pop')) return;
    c.classList.toggle('lv-open');
  });
  var t = null;
  function soon() { if (!t) t = setTimeout(function () { t = null; scan(); }, 60); }
  function start() {
    apply(get());
    if (window.RTYBAccess && window.RTYBAccess.apply && html.classList.contains('lv-list')) window.RTYBAccess.apply();
    scan();
    if (window.MutationObserver) new MutationObserver(soon).observe(document.body, { childList: true, subtree: true });
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start); else start();
  window.RTYBListView = { scan: scan, set: set, get: get };
})();
