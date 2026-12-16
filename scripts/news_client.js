/* The Running Tab for members (Chris, Dec 15): part of assets/access.js (scripts/access.py adds it).
 * Site accounts and the newsletter (Beehiiv) were separate lists. Now:
 *  - Sign up free: a "Send me the Running Tab" box (ticked) on the register page; the choice is saved
 *    on the account as Supabase user metadata `rtyb_news`: 'want' | 'on' | 'no'.
 *  - 'want': the Worker's /news/join adds the member's email to Beehiiv (the member's own sign-in,
 *    the Worker's BEEHIIV_API_KEY); then 'on'. Until the key is set the Worker answers 503 and the
 *    choice stays 'want', so nobody is lost: they join on a later visit.
 *  - No choice yet (members from before, Google sign-ups): a one-time "Get the Running Tab?" card on
 *    the home page (never while the setup card shows): Yes -> 'want' (then joined), No thanks -> 'no'.
 *  Nobody is added without saying yes. Styles: the setup card's .pf-card (template.html). */
(function () {
  if (window.RTYBNews) return;
  var SB_URL = 'https://hctywjnsetqknxnysfpk.supabase.co', SB_KEY = 'sb_publishable_DjQxzM3l5Niikxe6EUY9tA_5I1DvsAs';
  var SB_TOKEN = 'sb-hctywjnsetqknxnysfpk-auth-token', WORKER = 'https://rtyb-admin.cdavid1919.workers.dev';
  function ls(k, v) { try { if (v === undefined) return localStorage.getItem(k); localStorage.setItem(k, v); } catch (e) {} return null; }
  function ss(k, v) { try { if (v === undefined) return sessionStorage.getItem(k); sessionStorage.setItem(k, v); } catch (e) {} return null; }
  function sess() { try { var s = JSON.parse(ls(SB_TOKEN) || 'null'); return s && s.user && s.access_token && s.expires_at * 1000 > Date.now() + 60000 ? s : null; } catch (e) { return null; } }
  function state() { var s = sess(); return s ? ((s.user.user_metadata || {}).rtyb_news || '') : null; }
  function setState(v) {
    var s = sess();
    if (!s) return Promise.resolve(false);
    return fetch(SB_URL + '/auth/v1/user', {
      method: 'PUT', headers: { apikey: SB_KEY, Authorization: 'Bearer ' + s.access_token, 'Content-Type': 'application/json' },
      body: JSON.stringify({ data: { rtyb_news: v } })
    }).then(function(r) { return r.ok ? r.json() : null; }).then(function(u) {
      if (!u || !u.id) return false;
      var cur = sess(); if (cur) { cur.user = u; ls(SB_TOKEN, JSON.stringify(cur)); }
      return true;
    })['catch'](function() { return false; });
  }
  // 'want' -> Beehiiv, once per visit
  function join(from) {
    var s = sess();
    if (!s || ss('rtyb-news-try')) return Promise.resolve(false);
    ss('rtyb-news-try', '1');
    return fetch(WORKER + '/news/join', {
      method: 'POST', headers: { Authorization: 'Bearer ' + s.access_token, 'Content-Type': 'application/json' },
      body: JSON.stringify({ from: from || 'signup', page: location.pathname })
    }).then(function(r) { return r.ok ? r.json() : null; }).then(function(d) {
      if (d && d.ok) {
        try { if (window.rtybTrack) window.rtybTrack('newsletter_signup', { method: 'account_' + (from || 'signup'), page: location.pathname }); } catch (x) {}
        return setState('on');
      }
      return false;
    })['catch'](function() { return false; });
  }
  function isHome() {
    return /\/(index\.html)?$/.test(location.pathname) && !document.querySelector('[data-plans-page], #sportApp') && !!document.querySelector('.fv-home, #r101Intro, .hero');
  }
  function card() {
    if (!isHome() || document.getElementById('pfCard') || document.getElementById('nwCard')) return;
    var c = document.createElement('div');
    c.className = 'pf-card'; c.id = 'nwCard';
    c.innerHTML = '<p><b>Get the Running Tab?</b> The free Run To Your Bets newsletter, in your inbox. Unsubscribe anytime.</p>' +
      '<button type="button" class="pf-card-go" data-nw="yes">Yes, send it</button><button type="button" class="pf-card-x" data-nw="no" aria-label="No thanks">&times;</button>';
    var at = document.getElementById('r101Intro') || (document.querySelector('h1') || {}).parentNode;
    if (!at || !at.parentNode) return;
    at.parentNode.insertBefore(c, at.nextSibling);
    c.addEventListener('click', function(e) {
      var b = e.target.closest('[data-nw]'); if (!b) return;
      if (b.getAttribute('data-nw') === 'no') { setState('no'); c.remove(); return; }
      c.innerHTML = '<p><b>You&rsquo;re on the list.</b> Watch your inbox for the Running Tab.</p>';
      setState('want').then(function() { ss('rtyb-news-try', ''); join('card'); });
      setTimeout(function() { c.remove(); }, 6000);
    });
  }
  function run() {
    var st = state();
    if (st === null) return;               // a guest: nothing
    if (st === 'want') { join('signup'); return; }
    if (st === '') setTimeout(card, 400);  // after the setup card has had its turn
  }
  window.RTYBNews = { join: join, state: state, set: setState };
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', run); else run();
})();
