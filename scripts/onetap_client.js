/* Google One Tap (Chris, Dec 18): part of assets/access.js (scripts/access.py adds it).
 * A guest signed in to Google in their browser gets Google's own "Continue as ..." box, one tap to
 * a free Run To Your Bets account (or back into theirs). Shown only to guests, never on Register /
 * Log in / Pricing / Account (they have the Google button), never in admin; only on a page with a
 * lock on it (a locked card, the Top 5 bar, a Premium panel) or from a guest's 3rd page view.
 * Google rations the prompt itself (closing it hides it for hours, then days).
 * The token goes to Supabase (grant_type=id_token, with a nonce), the session is saved where
 * supabase-js and access_client look for it, then the page reloads signed in.
 * Needs config/access.json google_one_tap.client_id (the Google OAuth client Supabase's Google
 * provider uses) with https://runtoyourbets.com in its Authorized JavaScript origins. No id: off. */
(function () {
  if (window.RTYBOneTap) return;
  window.RTYBOneTap = true;
  var SB_URL = 'https://hctywjnsetqknxnysfpk.supabase.co', SB_KEY = 'sb_publishable_DjQxzM3l5Niikxe6EUY9tA_5I1DvsAs';
  var SB_TOKEN = 'sb-hctywjnsetqknxnysfpk-auth-token';
  function ls(k, v) { try { if (v === undefined) return localStorage.getItem(k); localStorage.setItem(k, v); } catch (e) {} return null; }
  function signedIn() { try { var s = JSON.parse(ls(SB_TOKEN) || 'null'); return !!(s && s.user); } catch (e) { return false; } }
  function track(n, p) { try { if (window.rtybTrack) window.rtybTrack(n, p); } catch (e) {} }
  function rand() {
    var a = new Uint8Array(24); crypto.getRandomValues(a);
    return Array.prototype.map.call(a, function(b) { return ('0' + b.toString(16)).slice(-2); }).join('');
  }
  function sha256(s) {
    return crypto.subtle.digest('SHA-256', new TextEncoder().encode(s)).then(function(buf) {
      return Array.prototype.map.call(new Uint8Array(buf), function(b) { return ('0' + b.toString(16)).slice(-2); }).join('');
    });
  }
  function eligible() {
    var A = window.RTYBAccess, cfg = A && A.onetap;
    if (!cfg || !cfg.client_id || !window.fetch || !window.crypto || !crypto.subtle) return null;
    if (signedIn() || (A.getState && A.getState() !== 'guest')) return null;
    if (document.querySelector('[data-plans-page]') || /\/ops-[a-z0-9]+\//.test(location.pathname)) return null;
    if (/[?&]rtyb_dev=/.test(location.search)) return null;
    return cfg;
  }
  // page views as a guest (one per browser tab session)
  var views = 0;
  try {
    if (!sessionStorage.getItem('rtyb-ot-seen')) {
      sessionStorage.setItem('rtyb-ot-seen', '1');
      ls('rtyb-ot-views', String((+ls('rtyb-ot-views') || 0) + 1));
    }
    views = +ls('rtyb-ot-views') || 0;
  } catch (e) {}
  function locked() { return !!document.querySelector('.acc-lock, .pm-bar, .acc-cnt, .acc-panel, [data-pv]'); }

  var started = false;
  function start(cfg) {
    if (started) return;
    started = true;
    var raw = rand();
    sha256(raw).then(function(hashed) {
      var sc = document.createElement('script');
      sc.src = 'https://accounts.google.com/gsi/client';
      sc.async = true;
      sc.onload = function() {
        if (!window.google || !google.accounts || !google.accounts.id) return;
        google.accounts.id.initialize({
          client_id: cfg.client_id,
          nonce: hashed,                    // Google signs the hash; Supabase checks it against the raw nonce
          auto_select: false,
          cancel_on_tap_outside: true,
          context: 'signup',
          itp_support: true,
          use_fedcm_for_prompt: true,
          callback: function(res) { finish(res && res.credential, raw); }
        });
        google.accounts.id.prompt();
        track('one_tap_shown', { page: location.pathname });
      };
      document.head.appendChild(sc);
    })['catch'](function() {});
  }
  function finish(idToken, raw) {
    if (!idToken) return;
    fetch(SB_URL + '/auth/v1/token?grant_type=id_token', {
      method: 'POST', headers: { apikey: SB_KEY, 'Content-Type': 'application/json' },
      body: JSON.stringify({ provider: 'google', id_token: idToken, nonce: raw })
    }).then(function(r) { return r.ok ? r.json() : null; }).then(function(s) {
      if (!s || !s.access_token || !s.user) { track('one_tap_error', {}); return; }
      if (!s.expires_at && s.expires_in) s.expires_at = Math.floor(Date.now() / 1000) + s.expires_in;
      ls(SB_TOKEN, JSON.stringify(s));
      var fresh = s.user.created_at && Date.now() - new Date(s.user.created_at).getTime() < 9e5;
      if (fresh) { ls('rtyb-su-' + s.user.id, '1'); track('sign_up', { method: 'google_one_tap' }); }
      else track('login', { method: 'google_one_tap' });
      setTimeout(function() { location.reload(); }, 300);   // every script picks up the account (plan, setup, Running Tab card)
    })['catch'](function() { track('one_tap_error', {}); });
  }
  function check() {
    var cfg = eligible();
    if (!cfg) return;
    if (views >= 3 || locked()) start(cfg);
  }
  function go() {
    setTimeout(check, 4000);    // the locks are drawn after load
    setTimeout(check, 12000);   // a lock that shows up later (scrolling, More)
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', go); else go();
})();
