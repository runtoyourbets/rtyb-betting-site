/* RTYB 101 (Chris, Dec 10): part of assets/access.js (scripts/access.py adds it).
 * The site's learning mark: a teal "RTYB 101" pill with the logo's stopwatch in a graduation cap,
 * next to the page title, opens a short how-to for the page (a window on a computer, a sheet from
 * the bottom on phones): the title, up to 6 steps, tips, Got it, and a link down to the page's
 * own About block. The words come from assets/rtyb101.json (scripts/rtyb101.py, written in admin):
 * the published copy only, or the draft with ?rtyb101=draft. {sport}, {seg} and {line} fill in
 * per sport. A sport's own pages follow `show`; the all-sports index pages show the pill only when
 * listed in on_index (Chris, Dec 11: Picks yes; Trends, Streaks, Matchups, Odds, Stats no). NEW shows until the visitor has opened that page's RTYB 101 once (localStorage).
 * Styles: template.html .r101-* with the --learn tokens (teal: learning only). */
(function () {
  if (window.RTYB101) return;
  window.RTYB101 = true;
  var ICON = '<svg viewBox="0 0 28 28" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">' +
    '<circle cx="14" cy="17" r="8"/><path d="M14 17l3-3"/><path d="M12 7.5h4"/><path d="M6 6.5L14 3l8 3.5L14 10z"/><path d="M22 6.5v3"/></svg>';
  var SPORT = { nba: 'NBA', nhl: 'NHL', nfl: 'NFL', ncaab: 'College Basketball', ncaaf: 'College Football', mlb: 'MLB', wnba: 'WNBA', ncaabase: 'College Baseball' };
  var SEG = { nba: '1st Quarter', wnba: '1st Quarter', nfl: '1st Quarter', ncaaf: '1st Quarter', ncaab: '1st Half', nhl: '1st Period', mlb: 'First 5', ncaabase: 'full game' };
  var LINE = { nhl: 'puck line', mlb: 'run line', ncaabase: 'run line' };
  var SECTION = { hub: 'hub', odds: 'odds', games: 'matchups', trends: 'trends', streaks: 'streaks', due: 'due', stats: 'stats',
                  splits: 'splits', days: 'days', combos: 'combos', teams: 'teams' };

  function root() { return (window.RTYBAccess && window.RTYBAccess.root) || '/'; }
  function sport() { return (document.body && document.body.getAttribute('data-sport')) || ''; }
  var onIndex = false;   // an all-sports index page (/picks/, /trends/...): shows only when listed in on_index (Chris, Dec 11)
  function pageKey() {
    if (document.querySelector('[data-plans-page]')) return '';
    if (document.querySelector('[data-fu-hub]')) return 'futures';
    if (document.querySelector('.lm-page') || /\/line-moves\/(?:index\.html)?$/.test(location.pathname)) return 'linemoves';   // /line-moves/ and each sport's (Chris, Dec 21)
    if (document.querySelector('.pwr-page')) return 'power';   // Power Ratings: the index and each sport's (Chris, Dec 30)
    var lt = document.querySelector('[data-lr-tool]');
    if (lt) return lt.getAttribute('data-lr-tool');   // the betting tools (Chris, Dec 28)
    if (document.querySelector('.pl-page')) return 'parlays';   // every parlay page and the calculators (Chris, Dec 18)   // the /futures/ index only (Chris, Dec 15)
    var path = location.pathname;
    if (document.getElementById('mx-h2h') || document.getElementById('mx-about')) return 'matchup';
    if (document.querySelector('.pk[data-pk-step], .bbs-bar[data-pk-on="picks"]')) return 'picks';   // every Picks page, picks or not (Chris, Dec 21)
    if (/\/teams\/[^\/]+\/$/.test(path)) return 'team';
    if (/\/conferences\//.test(path)) return 'conferences';
    var app = document.getElementById('sportApp');
    if (app) return SECTION[app.getAttribute('data-section')] || '';
    if (document.querySelector('.ix')) {
      var ix = (path.match(/\/(picks|trends|streaks|matchups|odds|stats)\/(?:index\.html)?$/) || [])[1];
      onIndex = !!ix;
      return ix || '';
    }
    return '';
  }
  function fill(s) {
    var sp = sport();
    return String(s || '').replace(/\{sport\}/g, SPORT[sp] || 'every sport').replace(/\{seg\}/g, SEG[sp] || 'first segment')
      .replace(/\{line\}/g, LINE[sp] || 'spread');
  }
  function el(tag, cls, text) {
    var e = document.createElement(tag);
    if (cls) e.className = cls;
    if (text != null) e.textContent = text;
    return e;
  }
  function seenKey(key) { return 'rtyb101-seen-' + key; }
  function seen(key) { try { return localStorage.getItem(seenKey(key)) === '1'; } catch (e) { return false; } }
  function markSeen(key) { try { localStorage.setItem(seenKey(key), '1'); } catch (e) {} }

  function buildDialog(key, P) {
    var dlg = el('dialog', 'r101-dlg');
    dlg.setAttribute('aria-labelledby', 'r101-title');
    var box = el('div', 'r101-box');
    var hd = el('div', 'r101-hd');
    var ic = el('span', 'r101-ic');
    ic.innerHTML = ICON;
    var h = el('h2', 'r101-h');
    h.id = 'r101-title';
    h.appendChild(el('span', 'r101-brand', 'RTYB 101'));
    if (P.title) h.appendChild(el('span', 'r101-of', fill(P.title)));
    var x = el('button', 'r101-x', '×');
    x.type = 'button';
    x.setAttribute('aria-label', 'Close');
    hd.appendChild(ic); hd.appendChild(h); hd.appendChild(x);
    box.appendChild(hd);
    var ol = el('ol', 'r101-steps');
    var sp0 = sport();   // a step can be for some sports only (Chris, Dec 15: no conference tournaments in football)
    (P.steps || []).filter(function (s) { return !s.sports || !s.sports.length || s.sports.indexOf(sp0) !== -1; }).forEach(function (s, i) {
      var li = el('li');
      li.appendChild(el('span', 'r101-n', String(i + 1)));
      var d = el('div');
      if (s.title) d.appendChild(el('div', 'r101-st', fill(s.title)));
      if (s.text) d.appendChild(el('div', 'r101-sx', fill(s.text)));
      li.appendChild(d);
      ol.appendChild(li);
    });
    box.appendChild(ol);
    var sp = sport();
    var tips = (P.tips || []).filter(function (t) { return !t.sports || !t.sports.length || t.sports.indexOf(sp) !== -1; });
    if (tips.length) {
      var tw = el('div', 'r101-tips');
      tw.appendChild(el('div', 'r101-th', 'Tips'));
      var ul = el('ul');
      tips.forEach(function (t) { ul.appendChild(el('li', null, fill(t.text))); });
      tw.appendChild(ul);
      box.appendChild(tw);
    }
    var ft = el('div', 'r101-ft');
    var about = document.querySelector('.seo-about, #mx-about');
    if (about) {
      var a = el('a', 'r101-more', 'Read the full guide ↓');
      a.href = '#';
      a.onclick = function (e) {
        e.preventDefault();
        close();
        if (about.tagName === 'DETAILS') about.open = true;
        about.scrollIntoView({ behavior: 'smooth', block: 'start' });
      };
      ft.appendChild(a);
    }
    var ok = el('button', 'r101-ok', 'Got it');
    ok.type = 'button';
    ft.appendChild(ok);
    box.appendChild(ft);
    dlg.appendChild(box);
    function close() { if (dlg.open) dlg.close(); }
    x.onclick = close;
    ok.onclick = close;
    dlg.addEventListener('click', function (e) { if (e.target === dlg) close(); });   // a click outside the box
    document.body.appendChild(dlg);
    return dlg;
  }

  function mount(key, P) {
    var h1 = document.querySelector('h1.page-title') || document.querySelector('main h1, h1');
    if (!h1 || document.querySelector('.r101-pill')) return;
    // Under the title and its description (Chris, Dec 10): title, the line under it, then the pill.
    var at = h1, sib = h1.nextElementSibling;
    for (var i = 0; sib && i < 3; i++, sib = sib.nextElementSibling) {
      if (sib.tagName === 'P') { at = sib; break; }
    }
    var row = el('div', 'r101-row');
    at.parentNode.insertBefore(row, at.nextSibling);
    var b = el('button', 'r101-pill');
    b.type = 'button';
    b.setAttribute('aria-haspopup', 'dialog');
    b.setAttribute('aria-label', 'RTYB 101: how to use this page');
    var ic = el('span', 'r101-ic');
    ic.innerHTML = ICON;
    b.appendChild(ic);
    b.appendChild(el('span', 'r101-brand', 'RTYB 101'));
    b.appendChild(el('span', 'r101-sub', 'How this page works'));
    if (P.new && !seen(key)) b.appendChild(el('span', 'r101-new', 'NEW'));
    row.appendChild(b);
    var dlg = null;
    b.onclick = function () {
      dlg = dlg || buildDialog(key, P);
      if (dlg.showModal) dlg.showModal(); else dlg.setAttribute('open', '');
      markSeen(key);
      var nw = b.querySelector('.r101-new');
      if (nw) nw.remove();
      if (window.gtag) window.gtag('event', 'rtyb101_open', { page_key: key, sport: sport() });
    };
  }

  function start() {
    var key = pageKey();
    if (!key) return;
    var draft = /[?&]rtyb101=draft\b/.test(location.search);
    fetch(root() + 'assets/rtyb101.json', { cache: 'no-cache' }).then(function (r) { return r.ok ? r.json() : {}; }).then(function (all) {
      var p = (all || {})[key];
      if (!p) return;
      if (onIndex && (all._on_index || []).indexOf(key) === -1) return;
      var P = draft ? p.draft : p.live;
      if (!P || !P.show || !(P.steps || []).length) return;
      mount(key, P);
    }).catch(function () {});
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start); else start();
})();
