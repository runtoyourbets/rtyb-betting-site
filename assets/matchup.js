/*
 * Matchup pages (/{sport}/matchups/{a}-vs-{b}/): every section is in the
 * HTML (scripts/matchup_render.js at build time). This only drives the
 * pills (each section's own: changing one never changes another) and the
 * phones' "Jump to" menu. Nothing is fetched.
 */
(function() {
  'use strict';
  function wire(doc) {
    doc.addEventListener('click', function(e) {
      var b = e.target.closest && e.target.closest('[data-mx-pills] [data-v]');
      if (!b) return;
      var row = b.parentNode, group = row.getAttribute('data-mx-pills'), v = b.getAttribute('data-v');
      row.querySelectorAll('[data-v]').forEach(function(x) { x.setAttribute('aria-pressed', String(x === b)); });
      var scope = row.closest('.mx-sec') || doc;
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
