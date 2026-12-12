/*
 * Matchup pages (/{sport}/matchups/{a}-vs-{b}/): every section is in the
 * HTML (scripts/matchup_render.js at build time). This only drives the
 * pills (each section's own: changing one never changes another), the
 * price cells that open every book, and the phones' "Jump to" menu.
 * Nothing is fetched.
 */
(function() {
  'use strict';
  var SEASONS = {};   // a past season's file, fetched once (the team pages' season pills)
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
      // League Trends (the Trends index's controls): All | Segment, Segment ·
      // Market · Home / Away, Sort Units | %
      var lb = e.target.closest && e.target.closest('.mx-ltbox [data-ltf] [data-v]');
      if (lb) {
        var lbox = lb.closest('.mx-ltbox');
        lbox.setAttribute('data-lt-' + lb.parentNode.getAttribute('data-ltf'), lb.getAttribute('data-v'));
        ltApply(lbox);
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
        if (left > 0) mo.textContent = 'More';
        else mo.remove();
        return;
      }
      // the team page's season pills, one row under each section's header (Chris,
      // Dec 7): this season is in the page; a past one comes from its own small
      // file (season-{season}.html, fetched once), and only that section's body changes
      var tb = e.target.closest && e.target.closest('[data-tps-file]');
      if (tb && !e.defaultPrevented) {
        var tbar = tb.parentNode, tsec = tbar.closest('.mx-sec'), sid = tbar.getAttribute('data-tps');
        var tnow = tsec && tsec.querySelector('[data-tps-body="this"]'), tpast = tsec && tsec.querySelector('[data-tps-body="past"]');
        if (!tnow || !tpast) return;
        tbar.querySelectorAll('[data-tps-file]').forEach(function(x) { x.setAttribute('aria-pressed', String(x === tb)); });
        var tfile = tb.getAttribute('data-tps-file'), tlabel = tb.textContent;
        if (!tfile) { tnow.hidden = false; tpast.hidden = true; return; }
        tnow.hidden = true; tpast.hidden = false;
        if (tpast.getAttribute('data-file') === tfile) return;
        tpast.setAttribute('data-file', tfile);
        tpast.innerHTML = '<p class="mx-none">Loading ' + tlabel + '&hellip;</p>';
        // Premium lockdown, stage 3 (Dec 11): a past season's sections come from the Worker for a
        // Premium member (the private repo); the public file is gone
        var tm = location.pathname.match(/([a-z0-9-]+\/teams\/[a-z0-9-]+)\/?(?:index\.html)?$/), ty = (tfile.match(/season-(\d{4})\.html/) || [])[1];
        SEASONS[tfile] = SEASONS[tfile] || (tm && ty && window.RTYBAccess && window.RTYBAccess.premiumBundle
          ? window.RTYBAccess.premiumBundle(tm[1] + '/season-' + ty).then(function(j) { return (j && j.ok && j.html) || ''; })
          : fetch(tfile).then(function(r) { return r.ok ? r.text() : ''; }));
        SEASONS[tfile].then(function(h) {
          if (tpast.getAttribute('data-file') !== tfile) return;
          var tmp = doc.createElement('div');
          tmp.innerHTML = h || '';
          var src = tmp.querySelector('#' + sid);
          if (!src) { tpast.innerHTML = '<p class="mx-none">Not tracked in ' + tlabel + '.</p>'; return; }
          var hd = src.querySelector('.mx-head');
          if (hd) hd.remove();
          tpast.innerHTML = src.innerHTML;
        }).catch(function() { delete SEASONS[tfile]; tpast.removeAttribute('data-file'); tpast.innerHTML = '<p class="mx-none">Couldn&rsquo;t load ' + tlabel + '. Try again.</p>'; });
        return;
      }
      // the team page's season picker (Dec 6): this season is in the page; a
      // past one loads its own small file (season-{season}.html) once
      var sb = e.target.closest && e.target.closest('[data-tp-season]');
      if (sb && !e.defaultPrevented) {
        var bar = sb.parentNode, now = doc.querySelector('[data-tp-pane="this"]'), past = doc.querySelector('[data-tp-pane="past"]');
        if (!now || !past) return;
        bar.querySelectorAll('[data-tp-season]').forEach(function(x) { x.setAttribute('aria-pressed', String(x === sb)); });
        var file = sb.getAttribute('data-tp-file');
        if (!file) { now.hidden = false; past.hidden = true; return; }
        now.hidden = true; past.hidden = false;
        if (past.getAttribute('data-file') === file) return;
        past.setAttribute('data-file', file);
        past.innerHTML = '<p class="mx-none">Loading ' + sb.textContent + '&hellip;</p>';
        fetch(file).then(function(r) { return r.ok ? r.text() : ''; }).then(function(h) {
          if (past.getAttribute('data-file') === file) past.innerHTML = h || '<p class="mx-none">Not tracked in ' + sb.textContent + '.</p>';
        }).catch(function() { past.innerHTML = '<p class="mx-none">Couldn&rsquo;t load ' + sb.textContent + '. Try again.</p>'; });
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
  // League Trends boxes start sorted by % (the default; Chris, Dec 1)
  function ltInit() { document.querySelectorAll('.mx-ltbox').forEach(ltApply); }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', ltInit); else ltInit();
  document.addEventListener('rtyb-premium-filled', ltInit);   // a Premium member's cards came in (Dec 11 lockdown)
  function ltApply(box) {
    function at(f) { return box.getAttribute('data-lt-' + f); }
    var mode = at('mode'), seg = at('seg'), side = at('side'), byPct = at('sort') === 'pct';
    box.querySelector('.mx-ltseg').hidden = mode !== 'seg';
    // the markets this segment has; the picked one, or its first
    var mbs = box.querySelectorAll('[data-ltf="mkt"] [data-v]'), first = null, keep = false;
    mbs.forEach(function(b) {
      var on = (' ' + b.getAttribute('data-segs') + ' ').indexOf(' ' + seg + ' ') !== -1;
      b.hidden = !on;
      if (on && !first) first = b.getAttribute('data-v');
      if (on && b.getAttribute('data-v') === at('mkt')) keep = true;
    });
    if (!keep && first) box.setAttribute('data-lt-mkt', first);
    var mkt = at('mkt');
    box.querySelectorAll('[data-ltf]').forEach(function(row) {
      var cur = at(row.getAttribute('data-ltf'));
      row.querySelectorAll('[data-v]').forEach(function(b) { b.setAttribute('aria-pressed', String(b.getAttribute('data-v') === cur)); });
    });
    var grid = box.querySelector('.mx-ltgrid'), cards = Array.prototype.slice.call(grid.children), shown = 0;
    cards.sort(function(p, q) {
      var u = (+q.getAttribute('data-u')) - (+p.getAttribute('data-u')), r = (+q.getAttribute('data-r')) - (+p.getAttribute('data-r'));
      return byPct ? r || u : u || r;
    }).forEach(function(c) {
      var on = mode === 'all' || (c.getAttribute('data-seg') === seg && c.getAttribute('data-mk') === mkt && (side === 'all' || c.getAttribute('data-side') === side));
      c.hidden = !on;
      if (on) shown++;
      grid.appendChild(c);
    });
    box.querySelector('.mx-ltnone').hidden = shown > 0;
  }
})();
