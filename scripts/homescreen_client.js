/*
 * Add RTYB to your home screen (Chris, Dec 11; part of assets/access.js, styles template.html .hs-*).
 *
 * Phones only, never inside the home-screen app itself. Counts visits (one per browser session, localStorage
 * rtyb-hs-visits); from the 3rd visit on, a small card sits above the bottom bar until the visitor adds the
 * app or closes the card (rtyb-hs-done, never again). Never on the same page view as the RTYB 101 first-visit
 * card. Android / Chrome: "Add to home screen" opens the browser's own install prompt (beforeinstallprompt);
 * no prompt (other browsers): the menu steps. iPhone / iPad: the two taps, Share then Add to Home Screen.
 * The app itself: site.webmanifest (display standalone, shortcuts to Picks, Odds and Trends).
 */
(function () {
  'use strict';
  var K_VISITS = 'rtyb-hs-visits', K_DONE = 'rtyb-hs-done', K_SESSION = 'rtyb-hs-s', AFTER = 3;
  var deferred = null;
  var LEAD = 'One tap to tonight&rsquo;s odds, picks and trends, full screen like an app.';
  function store(k, v) { try { if (v === undefined) return localStorage.getItem(k); localStorage.setItem(k, v); } catch (e) { return null; } }
  function standalone() {
    return (window.matchMedia && matchMedia('(display-mode: standalone)').matches) || window.navigator.standalone === true;
  }
  function phone() {
    return window.matchMedia && matchMedia('(max-width: 720px)').matches && ('ontouchstart' in window || navigator.maxTouchPoints > 0);
  }
  function ios() { return /iPhone|iPad|iPod/i.test(navigator.userAgent) || (navigator.platform === 'MacIntel' && navigator.maxTouchPoints > 1); }
  function done() { store(K_DONE, '1'); var c = document.getElementById('hsCard'); if (c) c.remove(); }

  window.addEventListener('beforeinstallprompt', function (e) {
    e.preventDefault();          // the card offers it instead of the browser's banner
    deferred = e;
    var b = document.getElementById('hsAdd'), h = document.getElementById('hsHow');
    if (b) b.hidden = false;
    if (h) h.innerHTML = LEAD;
  });
  window.addEventListener('appinstalled', done);

  // one visit per browser session
  try {
    if (!sessionStorage.getItem(K_SESSION)) {
      sessionStorage.setItem(K_SESSION, '1');
      store(K_VISITS, String((parseInt(store(K_VISITS), 10) || 0) + 1));
    }
  } catch (e) {}

  function card() {
    if (standalone()) { store(K_DONE, '1'); return; }
    if (!phone() || store(K_DONE) || (parseInt(store(K_VISITS), 10) || 0) < AFTER) return;
    var intro = document.getElementById('r101Intro');
    if (intro && !intro.hidden) return;                 // the RTYB 101 card has this page view
    if (document.getElementById('hsCard') || /\/ops-|\/login\//.test(location.pathname)) return;
    var root = (document.querySelector('link[rel="manifest"]') || {}).href || '';
    var icon = root.replace(/site\.webmanifest.*$/, '') + 'assets/icons/apple-touch-icon.png';
    var how = ios()
      ? 'Tap <b>Share</b> <span class="hs-share" aria-hidden="true"><svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3v12M8 7l4-4 4 4"/><path d="M5 12v7a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2v-7"/></svg></span>, then <b>Add to Home Screen</b>.'
      : 'Open your browser menu <b>&#8942;</b>, then <b>Add to Home screen</b> or <b>Install app</b>.';
    var el = document.createElement('div');
    el.className = 'hs-card';
    el.id = 'hsCard';
    el.setAttribute('role', 'dialog');
    el.setAttribute('aria-label', 'Add Run To Your Bets to your home screen');
    el.innerHTML = '<img class="hs-icon" src="' + icon + '" alt="" width="44" height="44">' +
      '<div class="hs-body"><p class="hs-title">Add RTYB to your home screen</p>' +
      '<p class="hs-how" id="hsHow">' + LEAD + (deferred && !ios() ? '' : ' ' + how) + '</p>' +
      '<button type="button" class="btn-gold hs-add" id="hsAdd"' + (deferred ? '' : ' hidden') + '>Add to home screen</button></div>' +
      '<button type="button" class="hs-x" id="hsX" aria-label="Close">&times;</button>';
    document.body.appendChild(el);
    document.getElementById('hsX').addEventListener('click', done);
    document.getElementById('hsAdd').addEventListener('click', function () {
      if (!deferred) return;
      deferred.prompt();
      deferred.userChoice.then(function (c) { if (c && c.outcome === 'accepted') done(); }).catch(function () {});
      deferred = null;
    });
  }
  // a moment after load, so it never jumps in while the page draws
  if (document.readyState === 'complete') setTimeout(card, 3000);
  else window.addEventListener('load', function () { setTimeout(card, 3000); });
})();
