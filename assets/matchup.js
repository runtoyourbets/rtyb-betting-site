/*
 * Matchup pages (/{sport}/matchups/{a}-vs-{b}/): every section is in the
 * HTML (scripts/matchup_render.js at build time). This only drives the
 * pills (each section's own: changing one never changes another), the
 * price cells that open every book, and the phones' "Jump to" menu.
 * Nothing is fetched.
 */
(function() {
  'use strict';
  function wire(doc) {
    doc.addEventListener('click', function(e) {
      // a price cell: open (or close) every book on that market, one at a time per pane
      var o = e.target.closest && e.target.closest('[data-mx-open]');
      if (o) {
        var id = o.getAttribute('data-mx-open'), box = doc.getElementById(id), host = o.closest('[data-mx-pane]') || doc;
        if (!box) return;
        var show = box.hidden;
        host.querySelectorAll('.mx-books').forEach(function(x) { x.hidden = true; });
        host.querySelectorAll('[data-mx-open]').forEach(function(x) { x.setAttribute('aria-expanded', String(show && x.getAttribute('data-mx-open') === id)); });
        box.hidden = !show;
        return;
      }
      // "Show more": the hidden rows in its section; with data-mx-step, that
      // many more per table (the team page's Game Log: 10 at a time)
      var mo = e.target.closest && e.target.closest('[data-mx-more]');
      if (mo) {
        var sec = mo.closest('.mx-sec') || doc, cls = mo.getAttribute('data-mx-more'), step = +mo.getAttribute('data-mx-step') || 0;
        if (!step) {
          sec.querySelectorAll('.' + cls).forEach(function(r) { r.hidden = false; });
          mo.remove();
          return;
        }
        var left = 0;
        sec.querySelectorAll('tbody').forEach(function(tb) {
          var rows = Array.prototype.filter.call(tb.querySelectorAll('.' + cls), function(r) { return r.hidden; });
          rows.slice(0, step).forEach(function(r) { r.hidden = false; });
          left = Math.max(left, rows.length - step);
        });
        if (left > 0) mo.textContent = 'Show ' + Math.min(step, left) + ' more';
        else mo.remove();
        return;
      }
      var b = e.target.closest && e.target.closest('[data-mx-pills] [data-v]');
      if (!b) return;
      var row = b.parentNode, group = row.getAttribute('data-mx-pills'), v = b.getAttribute('data-v');
      row.querySelectorAll('[data-v]').forEach(function(x) { x.setAttribute('aria-pressed', String(x === b)); });
      var scope = row.closest('.mx-sec') || doc;
      if (scope.setAttribute) scope.setAttribute('data-' + group, v);   // filters read it (Situational: Next game)
      scope.querySelectorAll('[data-mx-pane^="' + group + ':"]').forEach(function(p) { p.hidden = p.getAttribute('data-mx-pane') !== group + ':' + v; });
    });
    var j = doc.querySelector('[data-mx-jump]');
    if (j) j.addEventListener('change', function() {
      var t = j.value && doc.getElementById(j.value);
      if (t) t.scrollIntoView({ behavior: 'smooth', block: 'start' });
      j.value = '';
    });
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', function() { wire(document); });
  else wire(document);
})();
